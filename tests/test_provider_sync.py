"""Integration tests for provider cooldowns and snapshot recovery."""

import logging
import os
from datetime import UTC, datetime, timedelta
from unittest.mock import MagicMock
from uuid import uuid4

import psycopg
import pytest

from careersignal import provider_sync
from careersignal.provider_http import ProviderTransportError
from careersignal.provider_sync import synchronize
from careersignal.providers import (
    FictionalProvider,
    ProviderError,
    ProviderPage,
    ProviderRateLimited,
)


class FixtureProvider(FictionalProvider):
    """A fictional adapter that can inject provider failures."""

    failure: Exception | None = None
    empty: bool = False

    def fetch_page(self, cursor: str | None) -> ProviderPage:
        """Return a fictional page or raise the configured failure."""
        if self.failure:
            raise self.failure
        if self.empty:
            return ProviderPage(())
        return super().fetch_page(cursor)


@pytest.mark.parametrize(
    ("error", "detail"),
    [
        (ProviderTransportError("timeout"), "timeout"),
        (ProviderError("Incomplete Jooble page"), "incomplete_page"),
        (ProviderError("private payload or secret"), "other"),
    ],
)
def test_sync_logs_safe_failure_diagnostics(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    error: ProviderError,
    detail: str,
) -> None:
    """Diagnose handled failures without logging provider-supplied content."""
    connection = MagicMock()
    connection.execute.return_value.fetchone.side_effect = [
        (True,),
        (datetime.now(UTC),),
        None,
    ]
    store = MagicMock()
    store.completed_run.return_value = None
    monkeypatch.setattr(
        provider_sync, "PostgresIngestionStore", lambda _: store
    )

    def fail(*args: object, **kwargs: object) -> None:
        raise error

    monkeypatch.setattr(provider_sync, "ingest", fail)
    provider = FixtureProvider()
    run_id = uuid4()
    with caplog.at_level(logging.WARNING, logger="uvicorn.error"):
        result = synchronize(connection, provider, run_id)

    assert result.status == "degraded"
    assert result.reason == "request_or_response_failed"
    assert f"provider=fictional run={run_id}" in caplog.text
    assert f"detail={detail}" in caplog.text
    assert "private payload or secret" not in caplog.text


def test_rate_limit_excludes_one_provider_until_successful_sync() -> None:
    """Test provider exclusion after rate limits until a successful sync."""
    url = os.getenv("CAREERSIGNAL_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set CAREERSIGNAL_TEST_DATABASE_URL for PostgreSQL")
    provider, other = FixtureProvider(), FixtureProvider()
    provider.provider_id = f"sync-{uuid4()}"
    other.provider_id = f"sync-{uuid4()}"

    with (
        psycopg.connect(url) as connection,
        connection.transaction(force_rollback=True),
    ):

        def expire_cooldown() -> None:
            connection.execute(
                "UPDATE careersignal.provider_sync "
                "SET last_attempt_at = now() - interval '2 hours', "
                "retry_at = now() - interval '1 minute' "
                "WHERE provider_id = %s",
                (provider.provider_id,),
            )

        def current_count(provider_id: str) -> object:
            row = connection.execute(
                "SELECT count(*) "
                "FROM careersignal.current_provider_observations "
                "WHERE provider_id = %s",
                (provider_id,),
            ).fetchone()
            assert row
            return row[0]

        first_id = uuid4()
        assert (
            synchronize(connection, provider, first_id, page_interval=0).status
            == "healthy"
        )
        assert (
            synchronize(connection, other, uuid4(), page_interval=0).status
            == "healthy"
        )
        assert (
            synchronize(connection, provider, first_id).status
            == "already_completed"
        )
        provider.empty = True
        preview = synchronize(
            connection, provider, uuid4(), preview=True, page_interval=0
        )
        assert preview.status == "preview"
        assert preview.observations == 0
        assert current_count(provider.provider_id) == 2
        provider.empty = False
        provider.failure = ProviderError("Malformed preview response")
        failed_preview = synchronize(
            connection, provider, uuid4(), preview=True
        )
        assert failed_preview.status == "preview_failed"
        assert connection.execute(
            "SELECT status FROM careersignal.provider_sync "
            "WHERE provider_id = %s",
            (provider.provider_id,),
        ).fetchone() == ("healthy",)
        provider.failure = None

        bounded = synchronize(connection, provider, uuid4(), max_pages=1)
        assert bounded.status == "degraded"
        assert bounded.reason == "page_limit_reached"
        assert current_count(provider.provider_id) == 2

        provider.failure = ProviderError("Malformed response")
        failed = synchronize(connection, provider, uuid4())
        assert failed.status == "degraded"
        assert failed.retry_at is None
        assert current_count(provider.provider_id) == 2
        stale = connection.execute(
            "SELECT DISTINCT provider_status "
            "FROM careersignal.current_provider_observations "
            "WHERE provider_id = %s",
            (provider.provider_id,),
        ).fetchone()
        assert stale == ("degraded",)

        retry_at = datetime.now(UTC) + timedelta(hours=2)
        provider.failure = ProviderRateLimited(retry_at)
        limited = synchronize(connection, provider, uuid4(), preview=True)
        assert limited.status == "rate_limited"
        assert limited.reason == "http_429"
        assert limited.retry_at == retry_at
        assert current_count(provider.provider_id) == 0
        assert current_count(other.provider_id) == 2
        assert (
            synchronize(connection, provider, uuid4()).status == "rate_limited"
        )

        expire_cooldown()
        provider.failure = ProviderError("Malformed response")
        assert (
            synchronize(connection, provider, uuid4()).status == "rate_limited"
        )
        assert current_count(provider.provider_id) == 0
        provider.failure = None
        assert (
            synchronize(connection, provider, uuid4(), page_interval=0).status
            == "healthy"
        )
        assert current_count(provider.provider_id) == 2
        history = connection.execute(
            "SELECT count(*) FROM careersignal.source_records "
            "WHERE provider_id = %s",
            (provider.provider_id,),
        ).fetchone()
        assert history == (4,)
