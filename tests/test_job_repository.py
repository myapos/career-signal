"""Tests for PostgreSQL reads and the database readiness check."""

import os
from unittest.mock import patch
from uuid import UUID

import psycopg
import pytest

from careersignal.__main__ import database_readiness
from careersignal.job_repository import (
    CanonicalJob,
    FieldProvenance,
    get_canonical_job,
    list_field_provenance,
    list_source_observations,
)


def test_read_seeded_canonical_job() -> None:
    """Read the seeded job, observation, and field provenance."""
    database_url = os.getenv("CAREERSIGNAL_TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("Set CAREERSIGNAL_TEST_DATABASE_URL for seeded PostgreSQL")

    job_id = UUID("00000000-0000-4000-8000-000000000002")
    with psycopg.connect(database_url) as connection:
        assert get_canonical_job(connection, job_id) == CanonicalJob(
            job_id, "Backend Engineer", "Example Observatory"
        )
        assert get_canonical_job(connection, UUID(int=0)) is None
        observations = list_source_observations(connection, job_id)
        assert len(observations) == 1
        assert observations[0].provider_id == "fictional"
        expected_link = "https://example.invalid/jobs/backend"
        assert observations[0].source_url == expected_link
        assert list_field_provenance(connection, job_id) == [
            FieldProvenance("company", observations[0].id, "seed-v1"),
            FieldProvenance("title", observations[0].id, "seed-v1"),
        ]
        assert list_source_observations(connection, UUID(int=0)) == []
        assert list_field_provenance(connection, UUID(int=0)) == []
    assert database_readiness(database_url) == "ready"


def test_readiness_requires_database_configuration() -> None:
    """Report missing configuration when no database URL is supplied."""
    assert database_readiness(None) == "missing_configuration"


@pytest.mark.parametrize(
    ("error", "status"),
    [
        (psycopg.errors.UndefinedTable, "schema_not_ready"),
        (psycopg.errors.InsufficientPrivilege, "database_permissions_missing"),
    ],
)
def test_readiness_checks_schema_access_after_migration(
    error: type[psycopg.Error], status: str
) -> None:
    """Reject ready status when a required relation cannot be read."""
    with patch("careersignal.__main__.psycopg.connect") as connect:
        connection = connect.return_value.__enter__.return_value
        connection.execute.return_value.fetchone.return_value = (True,)
        connection.execute.side_effect = [
            None,
            connection.execute.return_value,
            error(),
        ]
        assert database_readiness("postgresql://example.invalid/db") == status


def test_application_role_has_no_schema_ddl_or_admin_privileges() -> None:
    """Verify that the runtime role lacks administration privileges."""
    database_url = os.getenv("CAREERSIGNAL_TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("Set CAREERSIGNAL_TEST_DATABASE_URL for seeded PostgreSQL")
    with psycopg.connect(database_url) as connection:
        row = connection.execute(
            """
            SELECT rolsuper, rolcreatedb, rolcreaterole, rolbypassrls,
                   has_schema_privilege(rolname, 'careersignal', 'CREATE'),
                   has_table_privilege(
                       rolname, 'careersignal.source_records', 'DELETE'
                   )
            FROM pg_roles WHERE rolname = 'careersignal_app'
            """
        ).fetchone()
        assert row == (False, False, False, False, False, False)
