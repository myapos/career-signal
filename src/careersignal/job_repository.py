"""Read-side access to canonical jobs in PostgreSQL."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from psycopg import Connection
from psycopg.rows import class_row


@dataclass(frozen=True)
class CanonicalJob:
    """The stored identity and display fields of a canonical job."""

    id: UUID
    title: str
    company: str


@dataclass(frozen=True)
class SourceObservation:
    """One provider observation linked to a canonical job."""

    id: UUID
    provider_id: str
    external_id: str
    source_url: str
    observed_at: datetime


@dataclass(frozen=True)
class FieldProvenance:
    """The source observation and transform version behind a job field."""

    field_name: str
    source_record_id: UUID
    transformation_version: str


def get_canonical_job(
    connection: Connection[tuple[object, ...]], job_id: UUID
) -> CanonicalJob | None:
    """Return a canonical job by ID using the caller's connection."""
    with connection.cursor(row_factory=class_row(CanonicalJob)) as cursor:
        cursor.execute(
            "SELECT id, title, company FROM careersignal.canonical_jobs "
            "WHERE id = %s",
            (job_id,),
        )
        return cursor.fetchone()


def list_source_observations(
    connection: Connection[tuple[object, ...]], job_id: UUID
) -> list[SourceObservation]:
    """Return stored observations for a job, newest first."""
    with connection.cursor(row_factory=class_row(SourceObservation)) as cursor:
        cursor.execute(
            """
            SELECT id, provider_id, external_id, source_url, observed_at
            FROM careersignal.source_records
            WHERE canonical_job_id = %s
            ORDER BY observed_at DESC, id
            """,
            (job_id,),
        )
        return cursor.fetchall()


def list_field_provenance(
    connection: Connection[tuple[object, ...]], job_id: UUID
) -> list[FieldProvenance]:
    """Return the evidence links for the stored canonical fields."""
    with connection.cursor(row_factory=class_row(FieldProvenance)) as cursor:
        cursor.execute(
            """
            SELECT field_name, source_record_id, transformation_version
            FROM careersignal.job_field_provenance
            WHERE canonical_job_id = %s
            ORDER BY field_name, source_record_id
            """,
            (job_id,),
        )
        return cursor.fetchall()
