"""Persist candidate evidence and reversible source links."""

from dataclasses import dataclass
from urllib.parse import urlsplit, urlunsplit
from uuid import UUID

from psycopg import Connection
from psycopg.rows import class_row, dict_row
from psycopg.types.json import Jsonb

from careersignal.deduplication import (
    RULE_VERSION,
    DuplicateAssessment,
    VacancyEvidence,
    assess_pair,
)


@dataclass(frozen=True)
class _Observation:
    id: UUID
    canonical_job_id: UUID | None
    provider_id: str
    external_id: str
    title: str
    company: str
    location: str | None
    employer_id: str | None
    requisition_id: str | None
    employer_job_url: str | None
    evidence_url: str | None

    def evidence(self) -> VacancyEvidence:
        """Return the vacancy evidence represented by this observation."""
        return VacancyEvidence(
            self.provider_id,
            self.external_id,
            self.title,
            self.company,
            self.location,
            self.employer_id,
            self.requisition_id,
            self.employer_job_url,
        )


_OBSERVATIONS = """
    SELECT s.id, s.canonical_job_id, s.provider_id, s.external_id,
           coalesce(s.normalized_title, j.title) AS title,
           coalesce(s.normalized_company, j.company) AS company,
           s.location_text AS location, v.employer_id, v.requisition_id,
           v.employer_job_url, v.evidence_url
    FROM careersignal.source_records s
    LEFT JOIN careersignal.canonical_jobs j ON j.id = s.canonical_job_id
    LEFT JOIN careersignal.verified_vacancy_identity v
        ON v.source_record_id = s.id
"""

Database = Connection[tuple[object, ...]]


def _lock(connection: Database) -> None:
    connection.execute("SELECT pg_advisory_xact_lock(75434)")


def _load(
    connection: Database, ids: tuple[UUID, UUID]
) -> tuple[_Observation, _Observation]:
    with connection.cursor(row_factory=class_row(_Observation)) as cursor:
        cursor.execute(
            _OBSERVATIONS + " WHERE s.id IN (%s, %s) ORDER BY s.id", ids
        )
        rows = cursor.fetchall()
    if len(rows) != 2 or any(not row.title or not row.company for row in rows):
        raise ValueError("Both observations must have a title and company")
    return rows[0], rows[1]


def _record(
    connection: Database,
    first: UUID,
    second: UUID,
    result: DuplicateAssessment,
    identity_sources: tuple[str, ...],
) -> None:
    connection.execute(
        """
        INSERT INTO careersignal.duplicate_candidates
            (first_source_id, second_source_id, rule_version,
             evidence, decision)
        VALUES (%s, %s, %s, %s, %s)
        ON CONFLICT (first_source_id, second_source_id, rule_version)
        DO UPDATE SET evidence = excluded.evidence,
                      decision = excluded.decision,
                      assessed_at = clock_timestamp()
        WHERE duplicate_candidates.decision IN ('pending', 'rejected')
        """,
        (
            first,
            second,
            result.rule_version,
            Jsonb(
                {
                    "assessment": result.decision,
                    "signals": result.evidence,
                    "vetoes": result.vetoes,
                    "identity_sources": identity_sources,
                }
            ),
            "rejected" if result.decision == "distinct" else "pending",
        ),
    )


def scan_candidates(connection: Database, *, limit: int = 100) -> int:
    """Assess one bounded batch of unseen source-ID or metadata pairs."""
    if not 1 <= limit <= 1000:
        raise ValueError("Candidate batch limit must be between 1 and 1000")
    with connection.transaction():
        _lock(connection)
        pairs = connection.execute(
            """
            SELECT a.id, b.id
            FROM careersignal.source_records a
            LEFT JOIN careersignal.verified_vacancy_identity va
                ON va.source_record_id = a.id
            JOIN careersignal.source_records b ON a.id < b.id
            LEFT JOIN careersignal.verified_vacancy_identity vb
                ON vb.source_record_id = b.id
            WHERE (
                (a.provider_id = b.provider_id
                    AND a.external_id = b.external_id)
                OR (lower(a.normalized_title) = lower(b.normalized_title)
                    AND lower(a.normalized_company)
                        = lower(b.normalized_company)
                    AND lower(a.location_text) = lower(b.location_text))
                OR (va.employer_id = vb.employer_id
                    AND va.requisition_id = vb.requisition_id)
                OR va.employer_job_url = vb.employer_job_url
            )
            AND NOT EXISTS (
                SELECT 1 FROM careersignal.duplicate_candidates c
                WHERE c.first_source_id = a.id AND c.second_source_id = b.id
                  AND c.rule_version = %s
                  AND (c.decision IN ('accepted', 'reversed')
                       OR c.assessed_at >= greatest(va.recorded_at,
                                                   vb.recorded_at)
                       OR (va.recorded_at IS NULL AND vb.recorded_at IS NULL))
            )
            ORDER BY a.id, b.id
            LIMIT %s
            """,
            (RULE_VERSION, limit),
        ).fetchall()
        for first, second in pairs:
            assert isinstance(first, UUID) and isinstance(second, UUID)
            left, right = _load(connection, (first, second))
            _record(
                connection,
                first,
                second,
                assess_pair(left.evidence(), right.evidence()),
                _identity_sources(left, right),
            )
        return len(pairs)


def _identity_sources(
    left: _Observation, right: _Observation
) -> tuple[str, ...]:
    return tuple(
        sorted(
            {item for item in (left.evidence_url, right.evidence_url) if item}
        )
    )


def list_candidates(
    connection: Database,
    *,
    limit: int = 100,
    offset: int = 0,
    pending_only: bool = False,
) -> dict[str, object]:
    """Return a deterministic page and the offset for any remaining rows."""
    if not 1 <= limit <= 1000 or not 0 <= offset < 2**63:
        raise ValueError("Use a limit between 1 and 1000 and a valid offset")
    with connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            """
            SELECT first_source_id, second_source_id, rule_version,
                   evidence, decision
            FROM careersignal.duplicate_candidates
            WHERE NOT %s OR decision = 'pending'
            ORDER BY first_source_id, second_source_id, rule_version
            LIMIT %s OFFSET %s
            """,
            (pending_only, limit + 1, offset),
        )
        rows = cursor.fetchall()
    return {
        "candidates": rows[:limit],
        "next_offset": offset + limit if len(rows) > limit else None,
    }


def _identity_url(value: str) -> str:
    url = urlsplit(value.strip())
    if url.scheme != "https" or not url.hostname or url.username is not None:
        raise ValueError(
            "Verified identity URLs must use HTTPS without credentials"
        )
    return urlunsplit(
        (url.scheme, url.netloc.lower(), url.path, url.query, "")
    )


def record_verified_identity(
    connection: Database,
    source_id: UUID,
    employer_id: str,
    evidence_url: str,
    *,
    requisition_id: str | None = None,
    employer_job_url: str | None = None,
) -> None:
    """Record operator-verified evidence from an employer's official source."""
    employer = employer_id.strip()
    requisition = requisition_id.strip() if requisition_id else None
    vacancy_url = _identity_url(employer_job_url) if employer_job_url else None
    if not employer or not (requisition or vacancy_url):
        raise ValueError("Supply an employer ID and a requisition or job URL")
    with connection.transaction():
        _lock(connection)
        source = connection.execute(
            """
            SELECT s.canonical_job_id,
                   EXISTS (
                       SELECT 1 FROM careersignal.source_records other
                       WHERE other.canonical_job_id = s.canonical_job_id
                         AND (other.provider_id, other.external_id)
                             <> (s.provider_id, s.external_id)
                   )
            FROM careersignal.source_records s WHERE s.id = %s
            """,
            (source_id,),
        ).fetchone()
        if source is None or source[1]:
            raise ValueError("Use an observation from an unmerged listing")
        connection.execute(
            """
            INSERT INTO careersignal.verified_vacancy_identity
                (source_record_id, employer_id, requisition_id,
                 employer_job_url, evidence_url)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                source_id,
                employer,
                requisition or None,
                vacancy_url,
                _identity_url(evidence_url),
            ),
        )


def _link(
    connection: Database, observation: _Observation, job_id: UUID
) -> None:
    connection.execute(
        "DELETE FROM careersignal.job_field_provenance "
        "WHERE source_record_id = %s",
        (observation.id,),
    )
    connection.execute(
        "UPDATE careersignal.source_records SET canonical_job_id = %s "
        "WHERE id = %s",
        (job_id, observation.id),
    )
    connection.execute(
        """
        INSERT INTO careersignal.job_field_provenance
            (canonical_job_id, field_name, source_record_id,
             transformation_version)
        SELECT j.id, fields.name, s.id,
               coalesce(s.normalization_version, %s)
        FROM careersignal.canonical_jobs j
        JOIN careersignal.source_records s ON s.id = %s
        CROSS JOIN LATERAL (
            VALUES ('title', %s, j.title), ('company', %s, j.company)
        ) AS fields(name, source_value, canonical_value)
        WHERE j.id = %s AND fields.source_value = fields.canonical_value
        """,
        (
            RULE_VERSION,
            observation.id,
            observation.title,
            observation.company,
            job_id,
        ),
    )


def _job(connection: Database, observation: _Observation) -> UUID:
    if observation.canonical_job_id is not None:
        return observation.canonical_job_id
    row = connection.execute(
        "INSERT INTO careersignal.canonical_jobs (title, company) "
        "VALUES (%s, %s) RETURNING id",
        (observation.title, observation.company),
    ).fetchone()
    assert row and isinstance(row[0], UUID)
    _link(connection, observation, row[0])
    return row[0]


def _existing_job(
    connection: Database, observation: _Observation
) -> tuple[UUID, UUID] | None:
    """Find a compatible job and the observation that supports the link."""
    with connection.cursor(row_factory=class_row(_Observation)) as cursor:
        cursor.execute(
            _OBSERVATIONS
            + """
            WHERE s.canonical_job_id IN (
                SELECT canonical_job_id
                FROM careersignal.source_records anchor
                WHERE anchor.provider_id = %s AND anchor.external_id = %s
                  AND anchor.canonical_job_id IS NOT NULL
            ) ORDER BY s.observed_at, s.id
            """,
            (observation.provider_id, observation.external_id),
        )
        compatible: dict[UUID, UUID] = {}
        vetoed: set[UUID] = set()
        evidence = observation.evidence()
        for member in cursor:
            assert member.canonical_job_id is not None
            assessment = assess_pair(evidence, member.evidence())
            if assessment.vetoes:
                vetoed.add(member.canonical_job_id)
            elif (
                member.provider_id == observation.provider_id
                and member.external_id == observation.external_id
                and assessment.decision == "match"
            ):
                compatible.setdefault(member.canonical_job_id, member.id)
        eligible = compatible.keys() - vetoed
        if len(eligible) != 1:
            return None
        job_id = next(iter(eligible))
        return job_id, compatible[job_id]


def materialize_current_jobs(connection: Database, *, limit: int = 100) -> int:
    """Link current observations to compatible jobs or create singletons."""
    if not 1 <= limit <= 1000:
        raise ValueError("Canonicalization limit must be between 1 and 1000")
    with (
        connection.transaction(),
        connection.cursor(row_factory=class_row(_Observation)) as cursor,
    ):
        _lock(connection)
        cursor.execute(
            _OBSERVATIONS
            + """
            JOIN careersignal.current_provider_observations c ON c.id = s.id
            WHERE s.canonical_job_id IS NULL AND s.normalized_title IS NOT NULL
              AND s.normalized_company IS NOT NULL
            ORDER BY s.id LIMIT %s
            """,
            (limit,),
        )
        observations = cursor.fetchall()
        for observation in observations:
            existing = _existing_job(connection, observation)
            if existing is None:
                _job(connection, observation)
            else:
                job_id, anchor_id = existing
                _link(connection, observation, job_id)
                connection.execute(
                    "UPDATE careersignal.source_records "
                    "SET canonical_anchor_source_id = %s WHERE id = %s",
                    (anchor_id, observation.id),
                )
        return len(observations)


def merge_pair(connection: Database, first: UUID, second: UUID) -> int:
    """Move one stable provider lineage when the target evidence permits it."""
    with connection.transaction():
        _lock(connection)
        source, moved = _load(connection, (first, second))
        assessment = assess_pair(source.evidence(), moved.evidence())
        if assessment.decision != "match":
            raise ValueError("Merge requires strong evidence without vetoes")
        target_job = _job(connection, source)
        previous_job = _job(connection, moved)
        if target_job == previous_job:
            raise ValueError("Both observations are already linked")
        with connection.cursor(row_factory=class_row(_Observation)) as cursor:
            cursor.execute(
                _OBSERVATIONS + " WHERE s.canonical_job_id IN (%s, %s)",
                (target_job, previous_job),
            )
            members = cursor.fetchall()
        moving = [
            member
            for member in members
            if member.canonical_job_id == previous_job
        ]
        target = [
            member
            for member in members
            if member.canonical_job_id == target_job
        ]
        for member in moving:
            if (member.provider_id, member.external_id) != (
                moved.provider_id,
                moved.external_id,
            ) or assess_pair(member.evidence(), moved.evidence()).vetoes:
                raise ValueError("Reverse the existing source group first")
            if any(
                assess_pair(member.evidence(), other.evidence()).vetoes
                for other in target
            ):
                raise ValueError("A source observation vetoes this merge")

        _record(
            connection,
            source.id,
            moved.id,
            assessment,
            _identity_sources(source, moved),
        )
        connection.execute(
            "UPDATE careersignal.duplicate_candidates "
            "SET decision = 'accepted' "
            "WHERE first_source_id = %s AND second_source_id = %s "
            "AND rule_version = %s",
            (source.id, moved.id, RULE_VERSION),
        )
        event = connection.execute(
            """
            INSERT INTO careersignal.merge_events
                (first_source_id, second_source_id, rule_version,
                 previous_job_id, target_job_id, previous_provenance)
            VALUES (%s, %s, %s, %s, %s, (
                SELECT coalesce(jsonb_object_agg(
                    field_name, transformation_version
                ), '{}'::jsonb)
                FROM careersignal.job_field_provenance
                WHERE source_record_id = %s
            )) RETURNING id
            """,
            (
                source.id,
                moved.id,
                RULE_VERSION,
                previous_job,
                target_job,
                moved.id,
            ),
        ).fetchone()
        assert event and isinstance(event[0], int)
        connection.execute(
            """
            INSERT INTO careersignal.merge_event_sources
                (event_id, source_record_id, previous_provenance)
            SELECT %s, s.id, coalesce(
                jsonb_object_agg(p.field_name, p.transformation_version)
                    FILTER (WHERE p.field_name IS NOT NULL),
                '{}'::jsonb
            )
            FROM careersignal.source_records s
            LEFT JOIN careersignal.job_field_provenance p
                ON p.source_record_id = s.id
            WHERE s.canonical_job_id = %s
            GROUP BY s.id
            """,
            (event[0], previous_job),
        )
        for member in moving:
            _link(connection, member, target_job)
        return event[0]


def reverse_merge(connection: Database, event_id: int) -> None:
    """Restore the old source link after dependent merges are undone."""
    with connection.transaction():
        _lock(connection)
        event = connection.execute(
            """
            SELECT first_source_id, second_source_id, rule_version,
                   previous_job_id, target_job_id
            FROM careersignal.merge_events
            WHERE id = %s AND reversed_at IS NULL
            """,
            (event_id,),
        ).fetchone()
        if event is None:
            raise ValueError("Active merge event not found")
        first, second, rule_version, previous, target = event
        assert isinstance(first, UUID) and isinstance(second, UUID)
        assert isinstance(previous, UUID) and isinstance(target, UUID)
        dependency = connection.execute(
            """
            SELECT 1 FROM careersignal.merge_events
            WHERE id > %s AND reversed_at IS NULL
              AND (previous_job_id IN (%s, %s) OR target_job_id IN (%s, %s))
            LIMIT 1
            """,
            (event_id, previous, target, previous, target),
        ).fetchone()
        if dependency:
            raise ValueError("Reverse newer merges affecting these jobs first")
        with connection.cursor(row_factory=class_row(_Observation)) as cursor:
            cursor.execute(
                _OBSERVATIONS
                + """
                WHERE s.id IN (
                    WITH RECURSIVE affected(id) AS (
                        SELECT source_record_id
                        FROM careersignal.merge_event_sources
                        WHERE event_id = %s
                        UNION
                        SELECT child.id FROM careersignal.source_records child
                        JOIN affected
                            ON affected.id = child.canonical_anchor_source_id
                        WHERE child.canonical_job_id = %s
                    )
                    SELECT id FROM affected
                )
                """,
                (event_id, target),
            )
            affected = cursor.fetchall()
        if not affected or any(
            row.canonical_job_id != target for row in affected
        ):
            raise ValueError("A source link has changed since this merge")
        for row in affected:
            _link(connection, row, previous)
        connection.execute(
            """
            DELETE FROM careersignal.job_field_provenance p
            USING careersignal.merge_event_sources member
            WHERE member.event_id = %s
              AND member.source_record_id = p.source_record_id
            """,
            (event_id,),
        )
        connection.execute(
            """
            INSERT INTO careersignal.job_field_provenance
                (canonical_job_id, field_name, source_record_id,
                 transformation_version)
            SELECT event.previous_job_id, evidence.key,
                   member.source_record_id, evidence.value
            FROM careersignal.merge_events event
            JOIN careersignal.merge_event_sources member
                ON member.event_id = event.id
            CROSS JOIN LATERAL jsonb_each_text(member.previous_provenance)
                AS evidence
            WHERE event.id = %s
            """,
            (event_id,),
        )
        connection.execute(
            "UPDATE careersignal.merge_events "
            "SET reversed_at = clock_timestamp() "
            "WHERE id = %s",
            (event_id,),
        )
        connection.execute(
            "UPDATE careersignal.duplicate_candidates "
            "SET decision = 'reversed' "
            "WHERE first_source_id = %s AND second_source_id = %s "
            "AND rule_version = %s",
            (first, second, rule_version),
        )
