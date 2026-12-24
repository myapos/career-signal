"""Integration coverage for bounded, idempotent ingestion."""

import os
from uuid import uuid4

import psycopg
import pytest

from careersignal.ingestion import ingest
from careersignal.ingestion_repository import PostgresIngestionStore
from careersignal.providers import FictionalProvider, ProviderJob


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


def test_store_description_skill_priorities() -> None:
    """Persist classification alongside versioned observation evidence."""
    database_url = os.getenv("CAREERSIGNAL_TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("Set CAREERSIGNAL_TEST_DATABASE_URL for PostgreSQL")

    run_id = uuid4()
    priorities = {"required": {"Python": "requirements"}, "preferred": {}}
    job = ProviderJob(
        "priority-listing",
        "Engineer",
        "Fictional Labs",
        "https://example.invalid/priority",
        description_skills=("Python",),
        description_skill_priorities=priorities,
    )
    with (
        psycopg.connect(database_url) as connection,
        connection.transaction(force_rollback=True),
    ):
        PostgresIngestionStore(connection).save_run(
            run_id, "fictional", (job,)
        )
        row = connection.execute(
            """
            SELECT description_skills, description_skill_version,
                   description_skill_priorities
            FROM careersignal.source_records WHERE run_id = %s
            """,
            (run_id,),
        ).fetchone()
        assert row == (["Python"], "jobicy.jobDescription/v7", priorities)
