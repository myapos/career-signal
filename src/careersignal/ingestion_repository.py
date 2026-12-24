"""PostgreSQL storage for complete provider runs."""

from uuid import UUID

from psycopg import Connection
from psycopg.types.json import Jsonb

from careersignal.ingestion import IngestionResult
from careersignal.providers import ProviderJob
from careersignal.skill_evidence import DESCRIPTION_SKILL_VERSION


class PostgresIngestionStore:
    """Persist complete provider runs in PostgreSQL."""

    def __init__(self, connection: Connection[tuple[object, ...]]) -> None:
        """Use the caller's PostgreSQL connection."""
        self.connection = connection

    def completed_run(self, run_id: UUID, provider_id: str) -> int | None:
        """Return the count for a completed run belonging to the provider."""
        with self.connection.transaction():
            return self._completed_run(run_id, provider_id)

    def _completed_run(self, run_id: UUID, provider_id: str) -> int | None:
        row = self.connection.execute(
            """
            SELECT run.provider_id, run.finished_at,
                   (SELECT count(*) FROM careersignal.source_records
                    WHERE run_id = run.id)
            FROM careersignal.ingestion_runs AS run
            WHERE run.id = %s
            """,
            (run_id,),
        ).fetchone()
        if row is None:
            return None
        stored_provider, finished_at, count = row
        if stored_provider != provider_id or finished_at is None:
            raise ValueError("Run ID already reserved")
        assert isinstance(count, int)
        return count

    def save_run(
        self, run_id: UUID, provider_id: str, jobs: tuple[ProviderJob, ...]
    ) -> IngestionResult:
        """Store the run and observations atomically with replay protection."""
        with self.connection.transaction(), self.connection.cursor() as cursor:
            cursor.execute(
                "INSERT INTO careersignal.providers (id) VALUES (%s) "
                "ON CONFLICT DO NOTHING",
                (provider_id,),
            )
            cursor.execute(
                """
                INSERT INTO careersignal.ingestion_runs
                    (id, provider_id, started_at)
                VALUES (%s, %s, clock_timestamp())
                ON CONFLICT (id) DO NOTHING RETURNING id
                """,
                (run_id, provider_id),
            )
            if cursor.fetchone() is None:
                count = self._completed_run(run_id, provider_id)
                assert count is not None
                return IngestionResult(count, already_completed=True)

            cursor.executemany(
                """
                INSERT INTO careersignal.source_records
                    (provider_id, run_id, external_id, source_url,
                     normalized_title, normalized_company, original_title,
                     original_company, location_text, work_policy,
                     employment_type, seniority, salary_min, salary_max,
                     salary_currency, salary_period, eligibility_text,
                     normalization_version, description_skills,
                     description_skill_version, description_skill_priorities)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s, %s, %s, 'v2', %s, %s, %s)
                """,
                [
                    (
                        provider_id,
                        run_id,
                        job.external_id,
                        job.source_url,
                        job.title,
                        job.company,
                        job.original_title,
                        job.original_company,
                        job.location,
                        job.work_policy,
                        job.employment_type,
                        job.seniority,
                        job.salary.minimum if job.salary else None,
                        job.salary.maximum if job.salary else None,
                        job.salary.currency if job.salary else None,
                        job.salary.period if job.salary else None,
                        job.eligibility,
                        list(job.description_skills)
                        if job.description_skills is not None
                        else None,
                        DESCRIPTION_SKILL_VERSION
                        if job.description_skills is not None
                        else None,
                        Jsonb(job.description_skill_priorities)
                        if job.description_skill_priorities is not None
                        else None,
                    )
                    for job in jobs
                ],
            )
            cursor.execute(
                "UPDATE careersignal.ingestion_runs "
                "SET finished_at = clock_timestamp() WHERE id = %s",
                (run_id,),
            )
            return IngestionResult(len(jobs))
