"""Shared production provider entry point for CLI and dashboard refresh."""

import os
from uuid import UUID

import psycopg

from careersignal.jobicy import JobicyProvider
from careersignal.jooble import JoobleGreeceProvider
from careersignal.provider_sync import SyncResult, synchronize
from careersignal.providers import JobProvider
from careersignal.remote_ok import RemoteOKProvider


def sync_provider(
    database_url: str,
    provider_id: str,
    run_id: UUID,
    *,
    keywords: str = "",
    tag: str | None = None,
) -> SyncResult:
    """Run one provider within its request limits and publication rules."""
    provider: JobProvider
    if provider_id == "jobicy":
        provider = JobicyProvider(tag=tag)
    elif provider_id == "remote-ok":
        provider = RemoteOKProvider()
    elif provider_id == "jooble-gr":
        key = os.getenv("JOOBLE_GR_API_KEY", "").strip()
        if not key or not keywords.strip():
            return SyncResult(
                "misconfigured", reason="missing_jooble_settings"
            )
        provider = JoobleGreeceProvider(key, keywords)
    else:
        raise ValueError("Unknown provider")
    with psycopg.connect(database_url, connect_timeout=3) as connection:
        return synchronize(
            connection,
            provider,
            run_id,
            page_interval=1.0 if provider_id == "jobicy" else 0,
            preview=provider_id == "jobicy" and bool(tag),
        )
