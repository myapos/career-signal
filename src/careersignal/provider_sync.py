"""Persist provider cooldowns and publish only complete runs."""

import logging
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from psycopg import Connection

from careersignal.ingestion import PageLimitReached, collect_jobs, ingest
from careersignal.ingestion_repository import PostgresIngestionStore
from careersignal.provider_http import (
    ProviderHttpError,
    ProviderTransportError,
)
from careersignal.providers import (
    JobProvider,
    ProviderError,
    ProviderRateLimited,
)

logger = logging.getLogger("uvicorn.error")

_SAFE_FAILURE_DETAILS = {
    "Invalid provider response format": "invalid_response_format",
    "Unsupported provider response encoding": "unsupported_encoding",
    "Provider response is too large": "response_too_large",
    "Invalid provider JSON": "invalid_json",
    "Invalid Jobicy response format": "invalid_response_format",
    "Invalid Jobicy JSON response": "invalid_json",
    "Invalid Jobicy response": "invalid_response",
    "Invalid Jobicy page": "invalid_page",
    "Invalid Jobicy listing": "invalid_listing",
    "Invalid Jobicy listing link": "invalid_listing_url",
    "Remote OK does not support pagination": "invalid_pagination",
    "Invalid Remote OK feed": "invalid_response",
    "Invalid Remote OK record": "invalid_listing",
    "Invalid Remote OK listing": "invalid_listing",
    "Invalid Remote OK listing URL": "invalid_listing_url",
    "Invalid Jooble response": "invalid_response",
    "Invalid Jooble page metadata": "invalid_page_metadata",
    "Incomplete Jooble page": "incomplete_page",
    "Invalid Jooble listing": "invalid_listing",
    "Invalid Jooble Greece listing URL": "invalid_listing_url",
    "Invalid provider observation": "invalid_observation",
    "Invalid provider pagination": "invalid_pagination",
}


@dataclass(frozen=True)
class SyncResult:
    """The status, observation count, and retry details of a sync."""

    status: str
    observations: int = 0
    retry_at: datetime | None = None
    reason: str | None = None


def synchronize(
    connection: Connection[tuple[object, ...]],
    provider: JobProvider,
    run_id: UUID,
    *,
    max_pages: int = 20,
    page_interval: float = 0,
    preview: bool = False,
) -> SyncResult:
    """Enforce the provider cooldown and publish a complete snapshot."""
    store = PostgresIngestionStore(connection)
    provider_id = provider.provider_id
    with connection.transaction():
        lock = connection.execute(
            "SELECT pg_try_advisory_xact_lock(75433, hashtext(%s))",
            (provider_id,),
        ).fetchone()
        if not lock or not lock[0]:
            return SyncResult("busy")
        existing = (
            None if preview else store.completed_run(run_id, provider_id)
        )
        if existing is not None:
            return SyncResult("already_completed", existing)

        row = connection.execute("SELECT clock_timestamp()").fetchone()
        assert row and isinstance(row[0], datetime)
        now = row[0]
        previous = connection.execute(
            """
            SELECT status, retry_at, reason
            FROM careersignal.provider_sync WHERE provider_id = %s
            """,
            (provider_id,),
        ).fetchone()
        if previous:
            status, retry_at, previous_reason = previous
            if (
                status == "rate_limited"
                and previous_reason in (None, "http_429")
                and isinstance(retry_at, datetime)
                and now < retry_at
            ):
                return SyncResult(
                    "rate_limited",
                    retry_at=retry_at,
                    reason=previous_reason
                    if isinstance(previous_reason, str)
                    else None,
                )

        reason: str | None
        try:
            if preview:
                jobs = collect_jobs(
                    provider, max_pages=max_pages, page_interval=page_interval
                )
                return SyncResult("preview", len(jobs))
            result = ingest(
                provider,
                store,
                run_id,
                max_pages=max_pages,
                page_interval=page_interval,
            )
        except ProviderRateLimited as error:
            result_status = "rate_limited"
            reason = "http_429"
            retry_at = error.retry_at
            observations = 0
            success_run_id = None
        except (ProviderError, ValueError) as error:
            if isinstance(error, PageLimitReached):
                reason = "page_limit_reached"
            elif isinstance(error, ProviderHttpError):
                reason = f"http_{error.status}"
            else:
                reason = "request_or_response_failed"
            if isinstance(error, ProviderTransportError):
                detail = error.category
            else:
                detail = _SAFE_FAILURE_DETAILS.get(str(error), "other")
            logger.warning(
                "provider_sync_error provider=%s run=%s reason=%s "
                "detail=%s exception_type=%s",
                provider_id,
                run_id,
                reason,
                detail,
                type(error).__name__,
            )
            if preview:
                return SyncResult("preview_failed", reason=reason)
            result_status = (
                "rate_limited"
                if previous and previous[0] == "rate_limited"
                else "degraded"
            )
            retry_at = None
            observations = 0
            success_run_id = None
        else:
            result_status = "healthy"
            retry_at = None
            reason = None
            observations = result.observations
            success_run_id = run_id

        connection.execute(
            "INSERT INTO careersignal.providers (id) VALUES (%s) "
            "ON CONFLICT DO NOTHING",
            (provider_id,),
        )
        connection.execute(
            """
            INSERT INTO careersignal.provider_sync
                (provider_id, status, last_attempt_at, retry_at,
                 last_success_run_id, reason)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (provider_id) DO UPDATE SET
                status = excluded.status,
                last_attempt_at = excluded.last_attempt_at,
                retry_at = excluded.retry_at,
                reason = excluded.reason,
                last_success_run_id = COALESCE(excluded.last_success_run_id,
                    provider_sync.last_success_run_id)
            """,
            (
                provider_id,
                result_status,
                now,
                retry_at,
                success_run_id,
                reason,
            ),
        )
        return SyncResult(result_status, observations, retry_at, reason)
