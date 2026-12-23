"""Deterministic counts for current observations and duplicate decisions."""

from psycopg import Connection
from psycopg.rows import dict_row


def quality_report(
    connection: Connection[tuple[object, ...]],
) -> dict[str, object]:
    """Report source coverage, missing fields, and canonical job counts."""
    with connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            """
            SELECT provider_id, provider_status, count(*) AS observations,
                   count(*) FILTER (WHERE location_text IS NULL)
                       AS missing_location,
                   count(*) FILTER (WHERE eligibility_text IS NULL
                       OR lower(btrim(eligibility_text)) IN ('', 'unknown'))
                       AS missing_eligibility,
                   count(*) FILTER (WHERE salary_currency IS NULL)
                       AS missing_salary,
                   max(observed_at) AS latest_observation
            FROM careersignal.current_provider_observations
            GROUP BY provider_id, provider_status ORDER BY provider_id
            """
        )
        coverage = cursor.fetchall()
        cursor.execute(
            """
            SELECT count(DISTINCT canonical_job_id) AS canonical_jobs,
                   count(*) FILTER (WHERE canonical_job_id IS NULL)
                       AS unlinked_observations
            FROM careersignal.current_provider_observations
            """
        )
        totals = cursor.fetchone()
        cursor.execute(
            """
            SELECT decision, count(*) AS candidates
            FROM careersignal.duplicate_candidates
            GROUP BY decision ORDER BY decision
            """
        )
        return {
            "current_totals": totals,
            "current_source_coverage": coverage,
            "historical_candidate_decisions": cursor.fetchall(),
        }
