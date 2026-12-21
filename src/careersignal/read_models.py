"""Read canonical jobs, their evidence, and completed ingestion runs."""

from dataclasses import asdict
from uuid import UUID

from psycopg import Connection
from psycopg.rows import dict_row

from careersignal.job_repository import (
    get_canonical_job,
    list_field_provenance,
    list_source_observations,
)

Database = Connection[tuple[object, ...]]


def _current_jobs(
    connection: Database, job_id: UUID | None = None
) -> list[dict[str, object]]:
    with connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            """
            WITH ranked AS (
                SELECT canonical_job_id AS id, normalized_title AS title,
                       normalized_company AS company,
                       o.id AS display_source_id,
                       provider_id AS display_provider_id,
                       source_url AS display_source_url, normalization_version,
                       count(*) OVER job AS observations,
                       bool_and(provider_status = 'degraded')
                           OVER job AS stale,
                       row_number() OVER (
                           PARTITION BY canonical_job_id
                           ORDER BY (provider_status = 'healthy') DESC,
                                    observed_at DESC, o.id
                       ) AS rank
                FROM careersignal.current_provider_observations o
                WHERE canonical_job_id IS NOT NULL
                  AND (%s::uuid IS NULL OR canonical_job_id = %s)
                WINDOW job AS (PARTITION BY canonical_job_id)
            )
            SELECT id, title, company, observations, stale, display_source_id,
                   display_provider_id, display_source_url,
                   normalization_version
            FROM ranked WHERE rank = 1
            ORDER BY title, id
            LIMIT 100
            """,
            (job_id, job_id),
        )
        return cursor.fetchall()


def current_jobs(connection: Database) -> list[dict[str, object]]:
    """Return distinct jobs with fields from eligible observations."""
    return _current_jobs(connection)


def job_detail(connection: Database, job_id: UUID) -> dict[str, object]:
    """Read a canonical job and all its stored source and field evidence."""
    job = get_canonical_job(connection, job_id)
    if job is None:
        raise ValueError("Canonical job not found")
    current = _current_jobs(connection, job_id)
    display = current[0] if current else None
    with connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            """
            SELECT v.source_record_id, v.employer_id, v.requisition_id,
                   v.employer_job_url, v.evidence_url, v.recorded_at
            FROM careersignal.verified_vacancy_identity v
            JOIN careersignal.source_records s ON s.id = v.source_record_id
            WHERE s.canonical_job_id = %s
            ORDER BY v.source_record_id
            """,
            (job_id,),
        )
        identity = cursor.fetchall()
    return {
        "job": asdict(job)
        if display is None
        else {key: display[key] for key in ("id", "title", "company")},
        "current_display": display,
        "verified_identity": identity,
        "sources": [
            asdict(source)
            for source in list_source_observations(connection, job_id)
        ],
        "field_provenance": (
            [
                asdict(field)
                for field in list_field_provenance(connection, job_id)
            ]
            if display is None
            else [
                {
                    "field_name": field,
                    "source_record_id": display["display_source_id"],
                    "transformation_version": display["normalization_version"],
                }
                for field in ("title", "company")
                if display[field] is not None
            ]
        ),
    }


def recent_runs(connection: Database) -> list[dict[str, object]]:
    """List completed runs and observation counts, newest first."""
    with connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            """
            SELECT r.id, r.provider_id, r.started_at, r.finished_at,
                   count(s.id) AS observations
            FROM careersignal.ingestion_runs r
            LEFT JOIN careersignal.source_records s ON s.run_id = r.id
            WHERE r.finished_at IS NOT NULL
            GROUP BY r.id ORDER BY r.finished_at DESC, r.id LIMIT 100
            """
        )
        return cursor.fetchall()
