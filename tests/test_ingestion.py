"""Integration coverage for bounded, idempotent ingestion."""

import os
from uuid import uuid4

import psycopg
import pytest

from careersignal.ingestion import ingest
from careersignal.ingestion_repository import PostgresIngestionStore
from careersignal.providers import FictionalProvider


def test_ingestion_retries_and_later_observations() -> None:
    """Verify incomplete runs, same-run retries, and later observations."""
    database_url = os.getenv("CAREERSIGNAL_TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("Set CAREERSIGNAL_TEST_DATABASE_URL for PostgreSQL")

    provider = FictionalProvider()
    run_id = uuid4()
    later_run = uuid4()
    with (
        psycopg.connect(database_url) as connection,
        connection.transaction(force_rollback=True),
    ):
        store = PostgresIngestionStore(connection)
        with pytest.raises(ValueError, match="page limit"):
            ingest(provider, store, run_id, max_pages=1)
        assert store.completed_run(run_id, provider.provider_id) is None

        assert ingest(provider, store, run_id).observations == 2
        retry = ingest(provider, store, run_id)
        assert retry.already_completed
        assert retry.observations == 2
        assert ingest(provider, store, later_run).observations == 2

        rows = connection.execute(
            """
            SELECT normalized_title, count(*)
            FROM careersignal.source_records
            WHERE run_id IN (%s, %s)
            GROUP BY normalized_title
            ORDER BY normalized_title
            """,
            (run_id, later_run),
        ).fetchall()
        assert rows == [("Data Engineer", 2), ("Platform Engineer", 2)]
