"""Single-process refresh coordinator for the local dashboard."""

import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, replace
from threading import Lock
from time import monotonic
from uuid import UUID, uuid5

import psycopg

from careersignal.dedup_repository import materialize_current_jobs
from careersignal.live_sync import sync_provider
from careersignal.provider_status import ATTRIBUTION
from careersignal.provider_sync import SyncResult

logger = logging.getLogger("uvicorn.error")
SUCCESS = {"healthy", "already_completed"}


@dataclass(frozen=True)
class RefreshRun:
    """A snapshot of one refresh and its provider outcomes."""

    id: UUID
    status: str
    providers: dict[str, SyncResult]


def link_current_jobs(database_url: str) -> None:
    """Link the current snapshot in bounded transactions."""
    with psycopg.connect(database_url, connect_timeout=3) as connection:
        while True:
            with connection.transaction():
                linked = materialize_current_jobs(connection, limit=1000)
            if linked < 1000:
                return


class RefreshCoordinator:
    """Coalesce concurrent triggers and retain recent idempotent results."""

    def __init__(self, database_url: str, keywords: str) -> None:
        self.database_url = database_url
        self.keywords = keywords
        self._lock = Lock()
        self._executor = ThreadPoolExecutor(max_workers=1)
        self._runs: dict[UUID, RefreshRun] = {}
        self._latest: UUID | None = None

    def latest(self) -> RefreshRun | None:
        """Return the latest batch snapshot, if any."""
        with self._lock:
            return self._runs.get(self._latest) if self._latest else None

    def start(
        self, key: UUID, *, first_run: bool = False
    ) -> RefreshRun | None:
        """Start a batch, replay a key, or reuse the latest for startup."""
        with self._lock:
            if first_run and self._latest:
                return self._runs[self._latest]
            if key in self._runs:
                return self._runs[key]
            if self._latest and self._runs[self._latest].status in {
                "running",
                "linking",
            }:
                return None
            if len(self._runs) >= 128:
                del self._runs[next(iter(self._runs))]
            batch = RefreshRun(
                key,
                "running",
                {provider: SyncResult("running") for provider in ATTRIBUTION},
            )
            self._runs[key] = batch
            self._latest = key
            self._executor.submit(self._run, key)
            return batch

    def close(self) -> None:
        """Wait for an active refresh to finish publishing."""
        self._executor.shutdown(wait=True)

    def _run(self, key: UUID) -> None:
        started = monotonic()
        stage = "providers"
        logger.info("refresh_started run=%s", key)
        try:
            with ThreadPoolExecutor(max_workers=len(ATTRIBUTION)) as pool:
                tasks = {
                    pool.submit(
                        sync_provider,
                        self.database_url,
                        provider,
                        uuid5(key, provider),
                        keywords=self.keywords,
                    ): provider
                    for provider in ATTRIBUTION
                }
                for task in as_completed(tasks):
                    provider = tasks[task]
                    try:
                        result = task.result()
                    except Exception as error:
                        logger.warning(
                            "refresh_provider_failed run=%s provider=%s "
                            "provider_run=%s exception_type=%s",
                            key,
                            provider,
                            uuid5(key, provider),
                            type(error).__name__,
                        )
                        result = SyncResult(
                            "failed", reason="operation_failed"
                        )
                    log = (
                        logger.info
                        if result.status in SUCCESS
                        or result.status == "misconfigured"
                        else logger.warning
                    )
                    log(
                        "refresh_provider_finished run=%s provider=%s "
                        "provider_run=%s status=%s reason=%s observations=%s "
                        "retry_at=%s elapsed_ms=%d",
                        key,
                        provider,
                        uuid5(key, provider),
                        result.status,
                        result.reason,
                        result.observations,
                        result.retry_at,
                        (monotonic() - started) * 1000,
                    )
                    with self._lock:
                        run = self._runs[key]
                        self._runs[key] = replace(
                            run,
                            providers={**run.providers, provider: result},
                        )
            self._finish(key, "linking")
            stage = "linking"
            link_current_jobs(self.database_url)
            with self._lock:
                run = self._runs[key]
                outcomes = [item.status for item in run.providers.values()]
                if all(
                    status in SUCCESS or status == "misconfigured"
                    for status in outcomes
                ) and any(status in SUCCESS for status in outcomes):
                    status = "completed"
                elif any(status in SUCCESS for status in outcomes):
                    status = "partial"
                else:
                    status = "failed"
                self._runs[key] = replace(run, status=status)
            logger.info(
                "refresh_finished run=%s status=%s elapsed_ms=%d",
                key,
                status,
                (monotonic() - started) * 1000,
            )
        except Exception as error:
            logger.warning(
                "refresh_batch_failed run=%s stage=%s exception_type=%s "
                "elapsed_ms=%d",
                key,
                stage,
                type(error).__name__,
                (monotonic() - started) * 1000,
            )
            self._finish(key, "failed")

    def _finish(self, key: UUID, status: str) -> None:
        with self._lock:
            self._runs[key] = replace(self._runs[key], status=status)
