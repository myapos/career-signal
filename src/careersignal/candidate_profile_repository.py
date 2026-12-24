"""Persistence operations for locally stored candidate profiles."""

from uuid import UUID

from psycopg import Connection
from psycopg.rows import dict_row

Database = Connection[tuple[object, ...]]


def create_or_get_account(database: Database, google_subject: str) -> UUID:
    """Create the local account mapping once and return its stable id."""
    database.execute(
        """
        INSERT INTO careersignal.candidate_accounts (google_subject)
        VALUES (%s)
        ON CONFLICT (google_subject) DO NOTHING
        """,
        (google_subject,),
    )
    with database.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            """
            SELECT id FROM careersignal.candidate_accounts
            WHERE google_subject = %s
            """,
            (google_subject,),
        )
        row = cursor.fetchone()
    if row is None:
        raise RuntimeError("Candidate account creation returned no account.")
    account_id = row["id"]
    if not isinstance(account_id, UUID):
        raise RuntimeError(
            "Candidate account id has an invalid database type."
        )
    return account_id


def account_exists(database: Database, account_id: UUID) -> bool:
    """Check that the signed-in local account still exists."""
    row = database.execute(
        """
        SELECT 1 FROM careersignal.candidate_accounts WHERE id = %s
        """,
        (account_id,),
    ).fetchone()
    return row is not None


def get_profile(
    database: Database, account_id: UUID
) -> dict[str, object] | None:
    """Return one account's structured profile if it has been saved."""
    with database.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            """
            SELECT skills, experience, experience_years, seniority,
                   domain, goals, location, work_policy, employment_type
            FROM careersignal.candidate_profiles
            WHERE account_id = %s
            """,
            (account_id,),
        )
        row = cursor.fetchone()
    return dict(row) if row is not None else None


def save_profile(
    database: Database, account_id: UUID, profile: dict[str, object]
) -> dict[str, object]:
    """Insert or update only the authenticated account's profile."""
    with database.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            """
            INSERT INTO careersignal.candidate_profiles (
                account_id, skills, experience, experience_years,
                seniority, domain, goals, location, work_policy,
                employment_type, updated_at
            ) VALUES (
                %(account_id)s, %(skills)s, %(experience)s,
                %(experience_years)s, %(seniority)s, %(domain)s,
                %(goals)s, %(location)s, %(work_policy)s,
                %(employment_type)s, now()
            )
            ON CONFLICT (account_id) DO UPDATE SET
                skills = EXCLUDED.skills,
                experience = EXCLUDED.experience,
                experience_years = EXCLUDED.experience_years,
                seniority = EXCLUDED.seniority,
                domain = EXCLUDED.domain,
                goals = EXCLUDED.goals,
                location = EXCLUDED.location,
                work_policy = EXCLUDED.work_policy,
                employment_type = EXCLUDED.employment_type,
                updated_at = now()
            RETURNING
                skills, experience, experience_years, seniority,
                domain, goals, location, work_policy, employment_type
            """,
            {"account_id": account_id, **profile},
        )
        row = cursor.fetchone()
    if row is None:
        raise RuntimeError("Candidate profile save returned no profile.")
    return dict(row)


def delete_account(database: Database, account_id: UUID) -> None:
    """Delete an account and let the profile foreign key cascade."""
    database.execute(
        "DELETE FROM careersignal.candidate_accounts WHERE id = %s",
        (account_id,),
    )
