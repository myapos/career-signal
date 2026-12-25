"""Refresh contract tests using controlled provider and database doubles."""

import asyncio
import logging
from threading import Event
from time import monotonic, sleep
from uuid import UUID, uuid4, uuid5

import pytest
from fastapi.testclient import TestClient

from careersignal import refresh
from careersignal.api import app, scheduled_refresh
from careersignal.provider_sync import SyncResult

PATH = "/api/v1/refresh"


def test_refresh_requires_local_database_configuration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Report missing database configuration and reject remote callers."""
    monkeypatch.delenv("CAREERSIGNAL_DATABASE_URL", raising=False)
    with TestClient(
        app, base_url="http://localhost", client=("127.0.0.1", 50000)
    ) as client:
        assert client.get(PATH).status_code == 503
        assert (
            client.post(
                PATH, headers={"Idempotency-Key": str(uuid4())}
            ).status_code
            == 503
        )
        assert client.get("http://example.test" + PATH).status_code == 403
    with TestClient(app, base_url="http://localhost") as client:
        assert client.get(PATH).status_code == 403


def test_refresh_tracks_progress_and_replays_idempotent_request(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """Report partial progress, prevent overlap, and link after providers."""
    release = Event()
    calls: list[tuple[str, UUID]] = []
    linked: list[str] = []

    def sync(
        url: str,
        provider: str,
        run_id: UUID,
        *,
        keywords: str,
    ) -> SyncResult:
        assert url == "unused" and keywords == "fixture"
        calls.append((provider, run_id))
        if provider == "jobicy":
            assert release.wait(5)
            return SyncResult("healthy", 3)
        if provider == "remote-ok":
            return SyncResult("rate_limited", reason="http_429")
        return SyncResult("misconfigured")

    monkeypatch.setattr(refresh, "sync_provider", sync)
    monkeypatch.setattr(refresh, "link_current_jobs", linked.append)
    monkeypatch.setenv("CAREERSIGNAL_DATABASE_URL", "unused")
    monkeypatch.setenv("CAREERSIGNAL_REFRESH_INTERVAL_SECONDS", "0")
    monkeypatch.setenv("CAREERSIGNAL_JOOBLE_KEYWORDS", "fixture")
    key = str(uuid4())
    headers = {"Idempotency-Key": key}
    with TestClient(
        app, base_url="http://localhost", client=("127.0.0.1", 50000)
    ) as client:
        try:
            assert client.get(PATH).json() == {"run": None}
            assert client.post(PATH).status_code == 422
            plan = client.post(f"{PATH}?dry_run=true", headers=headers)
            assert plan.status_code == 202
            assert plan.json()["dry_run"] is True
            assert calls == []
            result = client.post(f"{PATH}?first_run=true", headers=headers)
            assert result.status_code == 202
            assert result.json()["id"] == key
            assert client.post(PATH, headers=headers).json()["id"] == key
            assert (
                client.post(
                    PATH, headers={"Idempotency-Key": str(uuid4())}
                ).status_code
                == 409
            )
            deadline = monotonic() + 3
            while monotonic() < deadline:
                run = client.get(PATH).json()["run"]
                if run["providers"]["remote-ok"]["status"] == "rate_limited":
                    break
                sleep(0.01)
            assert run["providers"]["remote-ok"]["status"] == "rate_limited"
            assert run["providers"]["jobicy"]["status"] == "running"
            assert linked == []
        finally:
            release.set()
        deadline = monotonic() + 3
        while monotonic() < deadline:
            run = client.get(PATH).json()["run"]
            if run["status"] == "partial":
                break
            sleep(0.01)
        assert run["status"] == "partial"
        assert client.post(PATH, headers=headers).json() == run
        repeated = client.post(
            f"{PATH}?first_run=true",
            headers={"Idempotency-Key": str(uuid4())},
        )
        assert repeated.json() == run
        assert len({run_id for _, run_id in calls}) == len(calls) == 3
        assert linked == ["unused"]
        assert (
            "status=rate_limited reason=http_429 observations=0" in caplog.text
        )


def test_scheduler_uses_refresh_coordinator(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Forward each timer tick through the same refresh entry point."""
    coordinator = refresh.RefreshCoordinator("unused", "fixture")
    intervals: list[int] = []
    triggers: list[UUID] = []

    async def tick(interval: int) -> None:
        intervals.append(interval)
        if len(intervals) > 1:
            raise asyncio.CancelledError

    monkeypatch.setattr(asyncio, "sleep", tick)
    monkeypatch.setattr(coordinator, "start", triggers.append)
    try:
        with pytest.raises(asyncio.CancelledError):
            asyncio.run(scheduled_refresh(coordinator, 60))
    finally:
        coordinator.close()
    assert intervals == [60, 60]
    assert len(triggers) == 1


def test_refresh_logs_correlated_outcomes_without_exception_contents(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """Log successful, failed, and optional providers for a partial batch."""

    def sync(
        url: str, provider: str, run_id: UUID, *, keywords: str
    ) -> SyncResult:
        if provider == "jobicy":
            return SyncResult("healthy", 3)
        if provider == "remote-ok":
            raise RuntimeError("private URL or credential")
        return SyncResult("misconfigured", reason="missing_jooble_settings")

    monkeypatch.setattr(refresh, "sync_provider", sync)
    monkeypatch.setattr(refresh, "link_current_jobs", lambda _: None)
    key = uuid4()
    coordinator = refresh.RefreshCoordinator("unused", "fixture")
    with caplog.at_level(logging.INFO, logger="uvicorn.error"):
        coordinator.start(key)
        coordinator.close()

    run = coordinator.latest()
    assert run is not None and run.status == "partial"
    assert f"refresh_started run={key}" in caplog.text
    assert f"provider_run={uuid5(key, 'remote-ok')}" in caplog.text
    assert "status=healthy reason=None observations=3" in caplog.text
    assert "status=misconfigured reason=missing_jooble_settings" in caplog.text
    assert "status=failed reason=operation_failed" in caplog.text
    assert "exception_type=RuntimeError" in caplog.text
    assert f"refresh_finished run={key} status=partial" in caplog.text
    assert "private URL or credential" not in caplog.text


def test_refresh_logs_linking_failure_stage(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """Distinguish linking failures from provider failures."""
    monkeypatch.setattr(
        refresh, "sync_provider", lambda *args, **kwargs: SyncResult("healthy")
    )

    def fail_linking(url: str) -> None:
        raise RuntimeError("sensitive database URL")

    monkeypatch.setattr(refresh, "link_current_jobs", fail_linking)
    key = uuid4()
    coordinator = refresh.RefreshCoordinator("unused", "fixture")
    with caplog.at_level(logging.WARNING, logger="uvicorn.error"):
        coordinator.start(key)
        coordinator.close()

    run = coordinator.latest()
    assert run is not None and run.status == "failed"
    assert f"refresh_batch_failed run={key} stage=linking" in caplog.text
    assert "exception_type=RuntimeError" in caplog.text
    assert "sensitive database URL" not in caplog.text
