"""Read canonical jobs, their evidence, and completed ingestion runs."""

from dataclasses import asdict, dataclass
from decimal import Decimal
from uuid import UUID

from psycopg import Connection, sql
from psycopg.rows import dict_row

from careersignal.job_repository import (
    get_canonical_job,
    list_field_provenance,
    list_source_observations,
)

Database = Connection[tuple[object, ...]]


@dataclass(frozen=True)
class JobFilters:
    """Filters for eligible observations and their selected display fields."""

    search: str = ""
    company: str = ""
    role: str = ""
    skill: str = ""
    provider: str = ""
    location: str = ""
    eligibility: str = ""
    work_policy: str = ""
    seniority: str = ""
    employment_type: str = ""
    observed_within_days: int | None = None
    salary_minimum: Decimal | None = None
    salary_currency: str = ""
    salary_period: str = ""


_RANKED_CURRENT_JOBS = sql.SQL("""
WITH ranked AS (
    SELECT canonical_job_id AS id, normalized_title AS title,
           normalized_company AS company,
           nullif(lower(btrim(normalized_title)), '') AS role_key,
           nullif(lower(btrim(normalized_company)), '') AS company_key,
           o.id AS display_source_id,
           provider_id AS display_provider_id,
           source_url AS display_source_url, normalization_version,
           location_text, eligibility_text, work_policy, seniority,
           coalesce(lower(seniority), 'unknown') AS seniority_key,
           employment_type,
           observed_at, salary_min, salary_max, salary_currency, salary_period,
           bool_or(provider_id = %(provider)s)
               OVER job AS has_provider,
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
      AND (%(job_id)s::uuid IS NULL
           OR canonical_job_id = %(job_id)s)
    WINDOW job AS (PARTITION BY canonical_job_id)
)
""")


# Title skill rules v1. Keep this table shared by counts and drill-downs.
_TITLE_SKILLS = sql.SQL(r"""
, title_skills(label, pattern) AS (
    VALUES ('AWS', 'aws|amazon web services'),
           ('Azure', 'azure'),
           ('C#', 'c#'),
           ('C++', 'c[+][+]'),
           ('Docker', 'docker'),
           ('GCP', 'gcp|google cloud platform'),
           ('Java', 'java'),
           ('JavaScript', 'javascript'),
           ('Kubernetes', 'kubernetes|k8s'),
           ('.NET', '[.]net|dotnet'),
           ('Node.js', 'node[.]js|nodejs'),
           ('Python', 'python'),
           ('React', 'react[.]js|reactjs|react'),
           ('SQL', 'sql'),
           ('TypeScript', 'typescript'),
           ('Vue', 'vue[.]js|vuejs|vue')
), skill_patterns AS (
    SELECT label, '(^|[^[:alnum:]_])(' || pattern || ')($|[^[:alnum:]_])'
                  AS pattern
    FROM title_skills
)
""")


SALARY_SAMPLE_MINIMUM = 5
_COMPARABLE_PAY = sql.SQL("""
salary_min > 0 AND salary_min < 'Infinity'::numeric
AND salary_currency IS NOT NULL AND salary_period IS NOT NULL
""")


_FILTER_CURRENT_JOBS = sql.SQL(r"""
FROM ranked WHERE rank = 1
  AND (%(search)s = ''
       OR strpos(lower(title), lower(%(search)s)) > 0
       OR strpos(lower(company), lower(%(search)s)) > 0)
  AND (%(company)s = '' OR company_key = lower(%(company)s))
  AND (%(role)s = '' OR role_key = lower(%(role)s))
  AND (%(skill)s = '' OR EXISTS (
      SELECT 1 FROM skill_patterns
      WHERE lower(label) = lower(%(skill)s) AND title ~* pattern
  ))
  AND (%(provider)s = '' OR has_provider)
  AND (%(location)s = ''
       OR strpos(
           regexp_replace(normalize(lower(location_text), NFD),
                          U&'[\0300-\036F]', '', 'g'),
           regexp_replace(normalize(lower(%(location)s), NFD),
                          U&'[\0300-\036F]', '', 'g')
       ) > 0)
  AND (%(eligibility)s = '' OR EXISTS (
      SELECT 1
      FROM unnest(string_to_array(eligibility_text, ',')) AS labels(label)
      WHERE lower(btrim(label)) = lower(%(eligibility)s)
        AND lower(btrim(label)) <> 'unknown'
  ))
  AND (%(work_policy)s = '' OR work_policy = %(work_policy)s)
  AND (%(seniority)s = '' OR seniority_key = %(seniority)s)
  AND (%(employment_type)s = ''
       OR lower(employment_type) = %(employment_type)s)
  AND (%(salary_currency)s = ''
       OR ({comparable_pay}
           AND salary_currency = %(salary_currency)s
           AND salary_period = %(salary_period)s
           AND (%(salary_minimum)s::numeric IS NULL
                OR salary_min >= %(salary_minimum)s::numeric)))
  AND (%(observed_within_days)s::int IS NULL
       OR observed_at >= now() -
          make_interval(days => %(observed_within_days)s::int))
""").format(comparable_pay=_COMPARABLE_PAY)


def _current_jobs(
    connection: Database,
    job_id: UUID | None = None,
    *,
    limit: int = 100,
    offset: int = 0,
    filters: JobFilters = JobFilters(),
) -> list[dict[str, object]]:
    with connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            _RANKED_CURRENT_JOBS
            + _TITLE_SKILLS
            + sql.SQL("""
            SELECT id, title, company, observations, stale, display_source_id,
                   display_provider_id, display_source_url,
                   normalization_version, location_text, eligibility_text,
                   work_policy,
                   seniority, employment_type, observed_at,
                   salary_min, salary_max, salary_currency, salary_period
            """)
            + _FILTER_CURRENT_JOBS
            + sql.SQL("""
            ORDER BY title, id
            LIMIT %(limit)s OFFSET %(offset)s
            """),
            {
                **asdict(filters),
                "job_id": job_id,
                "limit": limit,
                "offset": offset,
            },
        )
        return cursor.fetchall()


def current_jobs(
    connection: Database,
    *,
    limit: int = 100,
    offset: int = 0,
    search: str = "",
    filters: JobFilters | None = None,
) -> list[dict[str, object]]:
    """Return distinct jobs with fields from eligible observations."""
    return _current_jobs(
        connection,
        limit=limit,
        offset=offset,
        filters=filters if filters is not None else JobFilters(search=search),
    )


def count_current_jobs(connection: Database, filters: JobFilters) -> int:
    """Count all matching canonical jobs, including beyond the current page."""
    row = connection.execute(
        _RANKED_CURRENT_JOBS
        + _TITLE_SKILLS
        + sql.SQL("SELECT count(*)")
        + _FILTER_CURRENT_JOBS,
        {**asdict(filters), "job_id": None},
    ).fetchone()
    assert row is not None and isinstance(row[0], int)
    return row[0]


def eligibility_options(connection: Database) -> list[str]:
    """Return applicant-region labels from current canonical observations."""
    rows = connection.execute(
        _RANKED_CURRENT_JOBS
        + sql.SQL("""
        SELECT min(btrim(label))
        FROM ranked
        CROSS JOIN LATERAL
            unnest(string_to_array(eligibility_text, ',')) AS labels(label)
        WHERE rank = 1 AND lower(btrim(label)) NOT IN ('', 'unknown')
        GROUP BY lower(btrim(label))
        ORDER BY lower(btrim(label))
        """),
        {"provider": "", "job_id": None},
    ).fetchall()
    return [label for (label,) in rows if isinstance(label, str)]


def market_salary_groups(connection: Database) -> list[dict[str, object]]:
    """Summarize published minimums without mixing currencies or periods."""
    with connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            _RANKED_CURRENT_JOBS
            + sql.SQL("""
            , comparable AS (
                SELECT salary_currency AS currency, salary_period AS period,
                       salary_min, observed_at, display_provider_id,
                       row_number() OVER (pay ORDER BY salary_min) AS position,
                       count(*) OVER pay AS sample_size
                FROM ranked
                WHERE rank = 1 AND {comparable_pay}
                WINDOW pay AS (PARTITION BY salary_currency, salary_period)
            ), source_counts AS (
                SELECT currency, period,
                       jsonb_object_agg(display_provider_id, jobs) AS sources
                FROM (
                    SELECT currency, period, display_provider_id,
                           count(*) AS jobs
                    FROM comparable
                    GROUP BY currency, period, display_provider_id
                ) provider_counts
                GROUP BY currency, period
            )
            SELECT currency, period, sample_size AS jobs, sources,
                   min(observed_at) AS oldest_observation,
                   max(observed_at) AS latest_observation,
                   CASE WHEN sample_size >= %(minimum)s
                        THEN min(salary_min)::text END AS lowest_minimum,
                   CASE WHEN sample_size >= %(minimum)s
                        THEN max(salary_min)::text END AS highest_minimum,
                   CASE WHEN sample_size >= %(minimum)s THEN
                       (avg(salary_min) FILTER (
                           WHERE position BETWEEN (sample_size + 1) / 2
                                              AND (sample_size + 2) / 2
                       ))::text END AS median_minimum
            FROM comparable JOIN source_counts USING (currency, period)
            GROUP BY currency, period, sample_size, sources
            ORDER BY currency, period
            """).format(comparable_pay=_COMPARABLE_PAY),
            {"provider": "", "job_id": None, "minimum": SALARY_SAMPLE_MINIMUM},
        )
        return cursor.fetchall()


def market_breakdowns(connection: Database) -> list[dict[str, object]]:
    """Count each current canonical job once in each market breakdown."""
    with connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            _RANKED_CURRENT_JOBS
            + _TITLE_SKILLS
            + sql.SQL("""
            , buckets AS (
                SELECT CASE
                           WHEN grouping(work_policy) = 0 THEN 'work_policy'
                           WHEN grouping(company_key) = 0 THEN 'company'
                           WHEN grouping(role_key) = 0 THEN 'role'
                           ELSE 'seniority'
                       END AS dimension,
                       CASE
                           WHEN grouping(work_policy) = 0 THEN work_policy
                           WHEN grouping(company_key) = 0
                               THEN company_key
                           WHEN grouping(role_key) = 0 THEN role_key
                           ELSE seniority_key
                       END AS value,
                       CASE WHEN grouping(company_key) = 0
                            THEN min(btrim(company))
                            WHEN grouping(role_key) = 0
                            THEN min(btrim(title)) END AS label,
                       count(*) AS jobs,
                       min(observed_at) AS oldest_observation,
                       max(observed_at) AS latest_observation
                FROM ranked
                WHERE rank = 1
                GROUP BY GROUPING SETS (
                    (work_policy), (seniority_key),
                    (company_key), (role_key)
                )
                HAVING (grouping(company_key) <> 0 OR company_key IS NOT NULL)
                   AND (grouping(role_key) <> 0 OR role_key IS NOT NULL)
                UNION ALL
                SELECT 'skill', lower(skill.label), skill.label, count(*),
                       min(ranked.observed_at), max(ranked.observed_at)
                FROM ranked
                JOIN skill_patterns skill ON ranked.title ~* skill.pattern
                WHERE ranked.rank = 1
                GROUP BY skill.label
            ), ordered AS (
                SELECT *, row_number() OVER (
                    PARTITION BY dimension ORDER BY jobs DESC, value
                ) AS position
                FROM buckets
            )
            SELECT dimension, value, label, jobs,
                   oldest_observation, latest_observation
            FROM ordered
            WHERE dimension NOT IN ('company', 'role', 'skill')
               OR position <= 10
            ORDER BY dimension, position
            """),
            {"provider": "", "job_id": None},
        )
        return cursor.fetchall()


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
