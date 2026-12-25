"""Verify that candidate evidence and merge history survive reversals."""

import os
from dataclasses import replace
from uuid import UUID, uuid4

import psycopg
import pytest

from careersignal.dedup_repository import (
    list_candidates,
    materialize_current_jobs,
    merge_pair,
    record_verified_identity,
    reverse_merge,
    scan_candidates,
)
from careersignal.ingestion import ingest
from careersignal.ingestion_repository import PostgresIngestionStore
from careersignal.provider_sync import synchronize
from careersignal.providers import FictionalProvider, ProviderPage
from careersignal.read_models import (
    JobFilters,
    count_current_jobs,
    current_jobs,
    job_detail,
    recent_runs,
)


class _AlternateTitleProvider(FictionalProvider):
    def fetch_page(self, cursor: str | None) -> ProviderPage:
        page = super().fetch_page(cursor)
        return replace(
            page,
            jobs=tuple(
                replace(job, title=f"Alternate {job.title}")
                for job in page.jobs
            ),
        )


def test_title_alternatives_match_any_title_once() -> None:
    url = os.getenv("CAREERSIGNAL_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set CAREERSIGNAL_TEST_DATABASE_URL for PostgreSQL")

    class TitleProvider(FictionalProvider):
        def fetch_page(self, cursor: str | None) -> ProviderPage:
            page = super().fetch_page(cursor)
            title = (
                "Python Developer and Software Engineer"
                if cursor is None
                else "Software Engineer"
            )
            return replace(
                page,
                jobs=tuple(
                    replace(job, title=title, description_skills=("Python",))
                    for job in page.jobs
                ),
            )

    provider = TitleProvider()
    provider.provider_id = f"title-test-{uuid4()}"
    with (
        psycopg.connect(url) as connection,
        connection.transaction(force_rollback=True),
    ):
        assert synchronize(connection, provider, uuid4()).status == "healthy"
        materialize_current_jobs(connection)
        filters = JobFilters(
            provider=provider.provider_id,
            skill="Python",
            title_terms=["python developer", "SOFTWARE ENGINEER"],
        )
        results = current_jobs(connection, filters=filters)
        assert count_current_jobs(connection, filters) == len(results) == 2
        assert (
            count_current_jobs(
                connection, replace(filters, title_terms=["observatory"])
            )
            == 0
        )
        assert (
            count_current_jobs(
                connection,
                replace(filters, title_terms=[], search="observatory"),
            )
            == 2
        )
        assert (
            count_current_jobs(connection, replace(filters, skill="React"))
            == 0
        )


def test_persist_merge_and_reverse_with_provenance() -> None:
    """Replay the scan and restore the original job and source evidence."""
    url = os.getenv("CAREERSIGNAL_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set CAREERSIGNAL_TEST_DATABASE_URL for PostgreSQL")
    provider = FictionalProvider()
    provider.provider_id = f"dedup-fixture-{uuid4()}"
    with (
        psycopg.connect(url) as connection,
        connection.transaction(force_rollback=True),
    ):
        store = PostgresIngestionStore(connection)
        for _ in range(2):
            ingest(provider, store, uuid4())

        assert scan_candidates(connection) >= 2
        assert scan_candidates(connection) == 0
        first_page = list_candidates(connection, limit=1, pending_only=True)
        next_page = list_candidates(
            connection, limit=1, offset=1, pending_only=True
        )
        assert first_page["next_offset"] == 1
        assert first_page["candidates"] != next_page["candidates"]
        rows = connection.execute(
            """
            SELECT s.id
            FROM careersignal.source_records s
            WHERE provider_id = %s AND external_id = 'demo-platform'
            ORDER BY id
            """,
            (provider.provider_id,),
        ).fetchall()
        first, second = (row[0] for row in rows)
        assert isinstance(first, UUID) and isinstance(second, UUID)
        event = merge_pair(connection, first, second)
        pending = list_candidates(connection, pending_only=True)["candidates"]
        assert isinstance(pending, list)
        assert all(candidate["decision"] == "pending" for candidate in pending)
        linked = connection.execute(
            """
            SELECT count(DISTINCT canonical_job_id), count(canonical_job_id)
            FROM careersignal.source_records WHERE id IN (%s, %s)
            """,
            (first, second),
        ).fetchone()
        assert linked == (1, 2)

        reverse_merge(connection, event)
        linked = connection.execute(
            """
            SELECT count(DISTINCT canonical_job_id)
            FROM careersignal.source_records WHERE id IN (%s, %s)
            """,
            (first, second),
        ).fetchone()
        assert linked == (2,)
        restored = connection.execute(
            """
            SELECT count(*) FROM careersignal.job_field_provenance p
            JOIN careersignal.source_records s ON s.id = p.source_record_id
            WHERE s.id = %s AND p.canonical_job_id = s.canonical_job_id
            """,
            (second,),
        ).fetchone()
        assert restored == (2,)
        with pytest.raises(ValueError, match="Active merge event not found"):
            reverse_merge(connection, event)


def test_current_jobs_and_verified_cross_provider_merge() -> None:
    """Create singleton jobs and merge only after attested evidence exists."""
    url = os.getenv("CAREERSIGNAL_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set CAREERSIGNAL_TEST_DATABASE_URL for PostgreSQL")
    left, right = FictionalProvider(), _AlternateTitleProvider()
    left.provider_id = f"verified-a-{uuid4()}"
    right.provider_id = f"verified-b-{uuid4()}"
    with (
        psycopg.connect(url) as connection,
        connection.transaction(force_rollback=True),
    ):
        for _ in range(2):
            for provider in (left, right):
                assert (
                    synchronize(connection, provider, uuid4()).status
                    == "healthy"
                )
            assert materialize_current_jobs(connection) == 4
        assert materialize_current_jobs(connection) == 0
        assert len(current_jobs(connection)) == 4
        assert len(recent_runs(connection)) >= 2

        rows = connection.execute(
            """
            SELECT s.id, s.provider_id, s.normalized_title, s.canonical_job_id
            FROM careersignal.current_provider_observations s
            WHERE provider_id IN (%s, %s)
              AND external_id = 'demo-platform'
            ORDER BY id
            """,
            (left.provider_id, right.provider_id),
        ).fetchall()
        (
            (first, excluded_provider, old_title, first_job),
            (second, survivor, survivor_title, second_job),
        ) = rows
        assert isinstance(first, UUID) and isinstance(second, UUID)
        with pytest.raises(ValueError, match="requires strong evidence"):
            merge_pair(connection, first, second)
        official_link = "https://example.invalid/careers/req-42"
        for source_id in (first, second):
            record_verified_identity(
                connection,
                source_id,
                "fictional-observatory",
                official_link,
                requisition_id="REQ-42",
            )
        assert scan_candidates(connection) >= 1
        evidence = connection.execute(
            """
            SELECT evidence -> 'identity_sources'
            FROM careersignal.duplicate_candidates
            WHERE first_source_id = %s AND second_source_id = %s
            """,
            (first, second),
        ).fetchone()
        assert evidence == ([official_link],)
        event = merge_pair(connection, first, second)
        jobs = current_jobs(connection)
        assert len(jobs) == 3
        merged = next(job for job in jobs if job["observations"] == 2)
        assert isinstance(merged["id"], UUID)
        detail = job_detail(connection, merged["id"])
        sources = detail["sources"]
        assert isinstance(sources, list)
        assert {source["provider_id"] for source in sources} == {
            left.provider_id,
            right.provider_id,
        }
        assert old_title != survivor_title
        connection.execute(
            """
            UPDATE careersignal.provider_sync SET status = 'rate_limited'
            WHERE provider_id = %s
            """,
            (excluded_provider,),
        )
        current = next(
            job
            for job in current_jobs(connection)
            if job["id"] == merged["id"]
        )
        assert current["title"] == survivor_title
        assert current["display_provider_id"] == survivor
        detail = job_detail(connection, merged["id"])
        assert isinstance(detail["job"], dict)
        assert detail["job"]["title"] == survivor_title
        fields = detail["field_provenance"]
        assert isinstance(fields, list)
        assert {field["source_record_id"] for field in fields} == {second}
        connection.execute(
            """
            UPDATE careersignal.provider_sync SET status = 'healthy'
            WHERE provider_id = %s
            """,
            (excluded_provider,),
        )
        for provider in (left, right):
            assert (
                synchronize(connection, provider, uuid4()).status == "healthy"
            )
        assert materialize_current_jobs(connection) == 4
        assert len(current_jobs(connection)) == 3
        reverse_merge(connection, event)
        assert len(current_jobs(connection)) == 4
        restored = connection.execute(
            """
            SELECT provider_id, canonical_job_id
            FROM careersignal.current_provider_observations
            WHERE provider_id IN (%s, %s)
              AND external_id = 'demo-platform'
            """,
            (left.provider_id, right.provider_id),
        ).fetchall()
        assert dict(restored) == {
            excluded_provider: first_job,
            survivor: second_job,
        }


def test_refresh_reuses_canonical_job_ids() -> None:
    """Keep canonical IDs across separate syncs of unchanged listings."""
    url = os.getenv("CAREERSIGNAL_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set CAREERSIGNAL_TEST_DATABASE_URL for PostgreSQL")
    provider = FictionalProvider()
    provider.provider_id = f"refresh-{uuid4()}"
    with (
        psycopg.connect(url) as connection,
        connection.transaction(force_rollback=True),
    ):
        snapshots = []
        for _ in range(2):
            assert (
                synchronize(connection, provider, uuid4()).status == "healthy"
            )
            assert materialize_current_jobs(connection) == 2
            snapshots.append(
                connection.execute(
                    """
                SELECT external_id, canonical_job_id
                FROM careersignal.current_provider_observations
                WHERE provider_id = %s ORDER BY external_id
                """,
                    (provider.provider_id,),
                ).fetchall()
            )
        assert len(snapshots[0]) == 2
        assert snapshots[0] == snapshots[1]
