"""Read canonical jobs, their evidence, and completed ingestion runs."""

from dataclasses import asdict, dataclass, field
from decimal import Decimal
from uuid import UUID

from psycopg import Connection, sql
from psycopg.rows import dict_row

from careersignal.candidate_skill_catalog import CANDIDATE_SKILL_CATALOG
from careersignal.job_repository import (
    get_canonical_job,
    list_field_provenance,
    list_source_observations,
)
from careersignal.skill_evidence import SKILL_TERMS

Database = Connection[tuple[object, ...]]


@dataclass(frozen=True)
class JobFilters:
    """Filters for eligible observations and their selected display fields."""

    search: str = ""
    company_query: str = ""
    company: str = ""
    role: str = ""
    role_family: str = ""
    title_terms: list[str] = field(default_factory=list)
    selected_titles: list[str] | None = None
    skill: str = ""
    skill_with: str = ""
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


_SENIORITY_RULES = sql.SQL(r"""
WITH seniority_rules(level, marker, prefix, excluded_prefix) AS (
    VALUES ('entry', 'entry([ -]level)?', 'entry[ -]level', NULL),
           ('junior', 'junior|jr\.?', 'junior|jr\.?', NULL),
           ('mid', 'mid([ -]level)?', 'mid[ -]level', NULL),
           ('senior', 'senior|sr\.?', 'senior|sr\.?', NULL),
           ('lead', 'lead|tech lead', 'lead', 'lead[[:space:]]+generation'),
           ('principal', 'principal', 'principal', NULL),
           ('executive', 'executive', NULL, NULL)
), seniority_patterns AS (
    SELECT level,
           '\([[:space:]]*(' || marker || ')[[:space:]]*\)' ||
           '|\[[[:space:]]*(' || marker || ')[[:space:]]*\]' AS marker,
           '^[[:space:]]*(' || prefix || ')[[:space:]]+[[:alpha:]]' AS prefix,
           '^[[:space:]]*' || excluded_prefix || '\y' AS excluded_prefix
    FROM seniority_rules
), seniority_range AS (
    SELECT '\m(' || string_agg(marker, '|') || ')' ||
           '([[:space:]]*[/&-][[:space:]]*|' ||
           '[[:space:]]+(to|or|and)[[:space:]]+)' ||
           '(' || string_agg(marker, '|') || ')\y' AS pattern
    FROM seniority_rules
)
""")

_SENIORITY_KEY = sql.SQL(r"""
coalesce(
               nullif(nullif(lower(btrim(seniority)), ''), 'unknown'),
               (SELECT CASE WHEN count(*) = 1 AND normalized_title !~*
                               (SELECT pattern FROM seniority_range)
                            THEN min(level) END
                FROM seniority_patterns p
                WHERE normalized_title ~* p.marker
                   OR (normalized_title ~* p.prefix
                       AND NOT coalesce(
                           normalized_title ~* p.excluded_prefix, false
                       ))
                   OR (p.level = 'executive' AND normalized_title ~* (
                       '^[[:space:]]*(vp[[:space:]]+of[[:space:]]+[[:alpha:]]'
                       || '|chief[[:space:]]+[[:alpha:]][[:alpha:] -]*'
                       || '[[:space:]]+officer\y)'
                   ))),
               'unknown'
           )
""")

_ROLE_GROUP = sql.SQL(r"""
CASE
    WHEN normalized_title ~* (
        '\m(ai/ml|ai|ml|machine learning)[ -]+engineer\M'
    ) THEN 'family:ai-ml-engineer'
    WHEN normalized_title ~* '\mdata[ -]+engineer\M'
        THEN 'family:data-engineer'
    WHEN normalized_title ~* '\mplatform[ -]+engineer\M'
        THEN 'family:platform-engineer'
    WHEN normalized_title ~* (
        '\mfront[ -]?end[ -]+(software[ -]+)?'
        || '(engineer|developer)\M'
    ) THEN 'family:frontend-engineer'
    ELSE 'title:' || lower(btrim(normalized_title))
END
""")

_RANKED_CURRENT_JOBS = _SENIORITY_RULES + sql.SQL(r""", ranked AS (
    SELECT canonical_job_id AS id, normalized_title AS title,
           normalized_company AS company,
           nullif(lower(btrim(normalized_title)), '') AS role_key,
           nullif(lower(btrim(normalized_company)), '') AS company_key,
           {role_group} AS role_group,
           description_skills,
           o.id AS display_source_id,
           provider_id AS display_provider_id,
           source_url AS display_source_url, normalization_version,
           location_text, eligibility_text, work_policy, seniority,
           {seniority_key} AS seniority_key,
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
    WHERE o.canonical_job_id IS NOT NULL
      AND (%(job_id)s::uuid IS NULL
           OR canonical_job_id = %(job_id)s)
    WINDOW job AS (PARTITION BY canonical_job_id)
)
""").format(seniority_key=_SENIORITY_KEY, role_group=_ROLE_GROUP)


# Title and description counts share the Jobs drill-down vocabulary.
_SKILL_MATCHES = sql.SQL(r"""
, title_skills(label, pattern) AS (VALUES {terms}), skill_patterns AS (
    SELECT label, '(^|[^[:alnum:]_])(' || pattern || ')($|[^[:alnum:]_])'
                  AS pattern
    FROM title_skills
)
""").format(
    terms=sql.SQL(", ").join(
        sql.SQL("({}, {})").format(
            sql.Literal(label),
            sql.Literal(
                terms
                + {
                    "Angular": "|angular",
                    "Go": (
                        r"|go(?=[[:space:]]+(developer|engineer|"
                        r"programming|language|services))"
                    ),
                    "R": (
                        r"|r(?=[[:space:]]+(programming|language|"
                        r"developer|engineer|analytics))"
                    ),
                    "React": "|react",
                    "Vue": "|vue",
                }.get(label, "")
            ),
        )
        for label, terms in SKILL_TERMS.items()
    )
)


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
  AND (%(company_query)s = ''
       OR strpos(lower(company), lower(%(company_query)s)) > 0)
  AND (cardinality(%(title_terms)s::text[]) = 0 OR EXISTS (
      SELECT 1 FROM unnest(%(title_terms)s::text[]) AS terms(term)
      WHERE strpos(lower(title), lower(term)) > 0
  ))
  AND (%(selected_titles)s::text[] IS NULL
       OR lower(title) = ANY(%(selected_titles)s::text[]))
  AND (%(company)s = '' OR company_key = lower(%(company)s))
  AND (%(role)s = '' OR role_key = lower(%(role)s))
  AND (%(role_family)s = '' OR (
      role_group = lower(%(role_family)s)
      AND (
          (%(skill)s = '' AND %(skill_with)s = '')
          OR description_skills IS NOT NULL
      )
  ))
  AND (%(skill)s = '' OR EXISTS (
      SELECT 1 FROM skill_patterns
      WHERE lower(label) = lower(%(skill)s)
        AND (title ~* pattern OR label = ANY(description_skills))
  ))
  AND (%(skill_with)s = '' OR EXISTS (
      SELECT 1 FROM skill_patterns
      WHERE lower(label) = lower(%(skill_with)s)
        AND (title ~* pattern OR label = ANY(description_skills))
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


def candidate_job_titles(
    connection: Database, filters: JobFilters, *, limit: int
) -> list[str]:
    """Return bounded distinct titles from the same current-job selection."""
    with connection.cursor() as cursor:
        cursor.execute(
            _RANKED_CURRENT_JOBS
            + _SKILL_MATCHES
            + sql.SQL(" SELECT DISTINCT lower(title) AS title ")
            + _FILTER_CURRENT_JOBS
            + sql.SQL(" ORDER BY title LIMIT %(limit)s "),
            {**asdict(filters), "job_id": None, "limit": limit},
        )
        titles: list[str] = []
        for row in cursor.fetchall():
            if not isinstance(row[0], str):
                raise ValueError("Invalid stored job title")
            titles.append(row[0])
        return titles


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
            + _SKILL_MATCHES
            + sql.SQL("""
            SELECT id, title, company, observations, stale, display_source_id,
                   display_provider_id, display_source_url,
                   normalization_version, location_text, eligibility_text,
                   work_policy,
                   seniority_key AS seniority,
                   CASE
                       WHEN lower(btrim(seniority)) NOT IN ('', 'unknown')
                           THEN 'provider'
                       WHEN seniority_key <> 'unknown' THEN 'title'
                   END AS seniority_basis,
                   employment_type, observed_at,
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


def current_skill_matches(
    connection: Database,
    skills: list[str],
    work_policy: str | None = None,
    target_seniority: str | None = None,
    eligibility: str | None = None,
    experience_years: int | None = None,
    employment_type: str | None = None,
    *,
    role_groups: list[str] | None = None,
    only_skills: list[str] | None = None,
    baseline_skills: list[str] | None = None,
    include_total: bool = False,
    target_role: str | None = None,
) -> list[dict[str, object]]:
    """Filter eligible jobs and rank them by skill overlap and preferences."""
    with connection.cursor(row_factory=dict_row) as cursor:
        extra_columns = (
            sql.SQL(", observed_at, count(*) OVER() AS total_matches")
            if include_total
            else sql.SQL("")
        )
        query = (
            _SENIORITY_RULES
            + sql.SQL("""
            , evidence_sources AS (
                SELECT DISTINCT ON (canonical_job_id)
                       canonical_job_id AS id, normalized_title AS title,
                       {role_group} AS role_group,
                       normalized_company AS company, observed_at,
                       source_url AS display_source_url,
                       provider_id AS display_provider_id, description_skills,
                       work_policy, description_skill_priorities, seniority,
                       eligibility_text, employment_type,
                       {seniority_key} AS seniority_key
                FROM careersignal.current_provider_observations o
                WHERE canonical_job_id IS NOT NULL
                  AND provider_status = 'healthy'
                  AND description_skills IS NOT NULL
                  AND (%(employment_type)s::text IS NULL
                       OR employment_type = %(employment_type)s)
                  AND (%(eligibility)s::text IS NULL OR EXISTS (
                      SELECT 1
                      FROM unnest(string_to_array(eligibility_text, ','))
                          AS labels(label)
                      WHERE lower(btrim(label)) = lower(%(eligibility)s)
                        AND lower(btrim(label)) NOT IN ('', 'unknown')
                  ))
                ORDER BY canonical_job_id, observed_at DESC, o.id
            ), evidence AS (
                SELECT id, title, role_group, company, observed_at,
                       display_source_url,
                       display_provider_id, work_policy,
                       description_skill_priorities, seniority_key,
                       eligibility_text, employment_type,
                       CASE
                           WHEN seniority_key = 'unknown' THEN NULL
                           WHEN nullif(nullif(lower(btrim(seniority)),
                                             ''), 'unknown') IS NOT NULL
                               THEN 'provider'
                           ELSE 'title'
                       END AS seniority_source,
                       ARRAY(
                           SELECT DISTINCT skill
                           FROM unnest(description_skills) AS skill
                           ORDER BY skill
                       ) AS observed_skills
                FROM evidence_sources
                WHERE cardinality(description_skills) > 0
            ), matches AS (
                SELECT id, title, company, observed_at, display_source_url,
                       role_group, observed_skills, display_provider_id,
                       work_policy,
                       description_skill_priorities,
                       CASE
                           WHEN %(work_policy)s::text IS NULL THEN NULL
                           WHEN work_policy = %(work_policy)s THEN 'preferred'
                           WHEN work_policy = 'unknown' THEN 'unspecified'
                           ELSE 'different'
                       END AS work_policy_fit,
                       seniority_key, seniority_source,
                       employment_type,
                       CASE
                           WHEN %(target_seniority)s::text IS NULL THEN NULL
                           WHEN seniority_key = %(target_seniority)s
                               THEN 'preferred'
                           WHEN seniority_key NOT IN (
                               'entry', 'junior', 'mid', 'senior',
                               'lead', 'principal', 'executive'
                           ) THEN 'unspecified'
                           ELSE 'different'
                       END AS seniority_fit,
                       CASE
                           WHEN %(experience_years)s::integer IS NULL
                               THEN NULL
                           WHEN seniority_key NOT IN (
                               'entry', 'junior', 'mid', 'senior',
                               'lead', 'principal', 'executive'
                           ) THEN 'unspecified'
                           WHEN %(experience_years)s >= CASE seniority_key
                               WHEN 'entry' THEN 0
                               WHEN 'junior' THEN 1
                               WHEN 'mid' THEN 3
                               WHEN 'senior' THEN 5
                               WHEN 'lead' THEN 7
                               WHEN 'principal' THEN 10
                               WHEN 'executive' THEN 12
                           END THEN 'meets_floor'
                           ELSE 'below_floor'
                       END AS experience_fit,
                       CASE
                           WHEN %(employment_type)s::text IS NULL THEN NULL
                           WHEN employment_type = %(employment_type)s
                               THEN 'preferred'
                           WHEN employment_type IS NULL
                               OR employment_type = 'unknown'
                               THEN 'unspecified'
                           ELSE 'different'
                       END AS employment_type_fit,
                       eligibility_text,
                       ARRAY(
                           SELECT skill FROM unnest(observed_skills) AS skill
                           WHERE skill = ANY(%(skills)s) ORDER BY skill
                       ) AS matched_skills,
                       ARRAY(
                           SELECT skill FROM unnest(observed_skills) AS skill
                           WHERE NOT (skill = ANY(%(skills)s)) ORDER BY skill
                       ) AS unselected_skills
                FROM evidence
            )
            SELECT id, title, company, display_source_url, display_provider_id,
                   CASE WHEN %(target_role)s::text IS NULL THEN NULL
                        ELSE role_group = %(target_role)s
                   END AS target_role_match,
                   matched_skills, unselected_skills, work_policy,
                   work_policy_fit, description_skill_priorities,
                   seniority_key AS seniority, seniority_source, seniority_fit,
                   employment_type, employment_type_fit,
                   experience_fit, eligibility_text
            """).format(
                seniority_key=_SENIORITY_KEY,
                role_group=_ROLE_GROUP,
            )
            + extra_columns
            + sql.SQL("""
            FROM matches
            WHERE cardinality(matched_skills) > 0
              AND (%(role_groups)s::text[] IS NULL
                   OR role_group = ANY(%(role_groups)s))
              AND (%(only_skills)s::text[] IS NULL
                   OR observed_skills && %(only_skills)s::text[])
              AND (%(only_skills)s::text[] IS NULL
                   OR NOT (
                       observed_skills && %(baseline_skills)s::text[]
                   ))
            ORDER BY CASE WHEN %(target_role)s::text IS NOT NULL
                               AND role_group = %(target_role)s THEN 1
                          ELSE 0 END DESC,
                     cardinality(matched_skills)::numeric
                     / cardinality(observed_skills) DESC,
                     CASE work_policy_fit
                         WHEN 'preferred' THEN 1
                         WHEN 'different' THEN -1
                         ELSE 0
                     END DESC,
                     CASE seniority_fit
                         WHEN 'preferred' THEN 1
                         WHEN 'different' THEN -1
                         ELSE 0
                     END DESC,
                     CASE experience_fit
                         WHEN 'meets_floor' THEN 1
                         WHEN 'below_floor' THEN -1
                         ELSE 0
                     END DESC,
                     cardinality(matched_skills) DESC, observed_at DESC, id
            LIMIT 20
            """)
        )
        cursor.execute(
            query,
            {
                "skills": skills,
                "work_policy": work_policy,
                "target_seniority": target_seniority,
                "eligibility": eligibility,
                "experience_years": experience_years,
                "employment_type": employment_type,
                "role_groups": role_groups,
                "only_skills": only_skills,
                "baseline_skills": baseline_skills or [],
                "target_role": target_role,
            },
        )
        return cursor.fetchall()


def current_skill_investment(
    connection: Database,
    skills: list[str],
    proposed_skills: list[str],
    role_groups: list[str],
    work_policy: str | None = None,
    target_seniority: str | None = None,
    eligibility: str | None = None,
    experience_years: int | None = None,
    employment_type: str | None = None,
) -> dict[str, object]:
    """Compare current-job match counts before and after proposed skills."""
    baseline = current_skill_matches(
        connection,
        skills,
        work_policy,
        target_seniority,
        eligibility,
        experience_years,
        employment_type,
        role_groups=role_groups,
        include_total=True,
    )
    after = current_skill_matches(
        connection,
        [*skills, *proposed_skills],
        work_policy,
        target_seniority,
        eligibility,
        experience_years,
        employment_type,
        role_groups=role_groups,
        include_total=True,
    )
    newly_matching = current_skill_matches(
        connection,
        [*skills, *proposed_skills],
        work_policy,
        target_seniority,
        eligibility,
        experience_years,
        employment_type,
        role_groups=role_groups,
        only_skills=proposed_skills,
        baseline_skills=skills,
        include_total=True,
    )

    def total(rows: list[dict[str, object]]) -> int:
        if not rows:
            return 0
        count = rows[0]["total_matches"]
        assert isinstance(count, int)
        return count

    return {
        "baseline_matches": total(baseline),
        "after_matches": total(after),
        "newly_matching": total(newly_matching),
        "examples": [
            {
                "title": row["title"],
                "company": row["company"],
                "source_url": row["display_source_url"],
                "provider_id": row["display_provider_id"],
                "observed_at": row["observed_at"],
            }
            for row in newly_matching[:3]
        ],
    }


_ROLE_LABEL = sql.SQL("""
CASE role_group
    WHEN 'family:ai-ml-engineer' THEN 'AI/ML Engineer'
    WHEN 'family:data-engineer' THEN 'Data Engineer'
    WHEN 'family:platform-engineer' THEN 'Platform Engineer'
    WHEN 'family:frontend-engineer' THEN 'Frontend Engineer'
    ELSE min(btrim(title))
END
""")

_CAREER_SOURCES = sql.SQL(r"""
WITH selected AS (
    SELECT DISTINCT ON (canonical_job_id)
           canonical_job_id AS id, normalized_title AS title,
           {role_group} AS role_group, observed_at,
           source_url AS display_source_url,
           provider_id AS display_provider_id, provider_status,
           description_skills, description_skill_priorities
    FROM careersignal.current_provider_observations o
    WHERE canonical_job_id IS NOT NULL
    ORDER BY canonical_job_id,
             (provider_status = 'healthy') DESC,
             coalesce(cardinality(description_skills) > 0, false) DESC,
             observed_at DESC, o.id
)
""").format(role_group=_ROLE_GROUP)


def current_career_roles(
    connection: Database, query: str
) -> list[dict[str, object]]:
    """Search role titles with evidence from healthy or degraded sources."""
    with connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            _CAREER_SOURCES
            + sql.SQL("""
            , role_options AS (
                SELECT role_group AS value, {role_label} AS label,
                       count(*) AS jobs,
                       count(*) FILTER (
                           WHERE cardinality(description_skills) > 0
                       ) AS covered_jobs,
                       count(*) FILTER (
                           WHERE provider_status = 'degraded'
                       ) AS degraded_jobs,
                       min(observed_at) AS oldest_observation,
                       max(observed_at) AS latest_observation
                FROM selected
                WHERE provider_status IN ('healthy', 'degraded')
                GROUP BY role_group
                HAVING count(*) FILTER (
                    WHERE cardinality(description_skills) > 0
                ) > 0
            )
            SELECT value, label, jobs, covered_jobs, degraded_jobs,
                   oldest_observation, latest_observation
            FROM role_options
            WHERE position(lower(%(query)s) in lower(label)) > 0
            ORDER BY covered_jobs DESC, jobs DESC, value
            """).format(role_label=_ROLE_LABEL),
            {"query": query},
        )
        return cursor.fetchall()


def current_career_guidance(
    connection: Database,
    skills: list[str],
    roles: list[str],
) -> list[dict[str, object]]:
    """Compare selected role groups using current, attributed job evidence."""
    with connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            _CAREER_SOURCES
            + sql.SQL("""
            , target_jobs AS (
                SELECT id, role_group, title, observed_at,
                       display_source_url, display_provider_id,
                       provider_status,
                       description_skills, description_skill_priorities
                FROM selected
                WHERE provider_status IN ('healthy', 'degraded')
                  AND role_group = ANY(%(roles)s)
            ), role_summaries AS (
                SELECT role_group AS value, {role_label} AS label,
                       count(*) AS jobs,
                       count(*) FILTER (
                           WHERE cardinality(description_skills) > 0
                       ) AS covered_jobs,
                       count(*) FILTER (
                           WHERE provider_status = 'degraded'
                       ) AS degraded_jobs,
                       min(observed_at) AS oldest_observation,
                       max(observed_at) AS latest_observation
                FROM target_jobs
                GROUP BY role_group
            ), skill_rows AS (
                SELECT job.id, job.role_group, job.title, job.observed_at,
                       job.display_source_url, job.display_provider_id,
                       skill.label,
                       bool_or(coalesce(
                           job.description_skill_priorities -> 'required'
                               ? skill.label,
                           false
                       )) AS required,
                       bool_or(coalesce(
                           job.description_skill_priorities -> 'preferred'
                               ? skill.label,
                           false
                       )) AS preferred
                FROM target_jobs job
                CROSS JOIN LATERAL
                    unnest(job.description_skills) AS skill(label)
                WHERE cardinality(job.description_skills) > 0
                GROUP BY job.id, job.role_group, job.title, job.observed_at,
                         job.display_source_url, job.display_provider_id,
                         skill.label
            ), ranked_skill_rows AS (
                SELECT *, row_number() OVER (
                    PARTITION BY role_group, label
                    ORDER BY observed_at DESC, id
                ) AS sample_position
                FROM skill_rows
            ), skill_summaries AS (
                SELECT role_group, label, count(*) AS jobs,
                       count(*) FILTER (WHERE required) AS required_jobs,
                       count(*) FILTER (WHERE preferred) AS preferred_jobs,
                       jsonb_agg(
                           jsonb_build_object(
                               'title', title,
                               'source_url', display_source_url,
                               'provider_id', display_provider_id,
                               'observed_at', observed_at
                           )
                           ORDER BY observed_at DESC, id
                       ) FILTER (WHERE sample_position <= 3) AS examples
                FROM ranked_skill_rows
                GROUP BY role_group, label
            )
            SELECT role.value, role.label, role.jobs, role.covered_jobs,
                   role.degraded_jobs,
                   role.oldest_observation, role.latest_observation,
                   coalesce(
                       jsonb_agg(
                           jsonb_build_object(
                               'label', skill.label,
                               'jobs', skill.jobs,
                               'required_jobs', skill.required_jobs,
                               'preferred_jobs', skill.preferred_jobs,
                               'selected', skill.label = ANY(%(skills)s),
                               'examples', skill.examples
                           )
                           ORDER BY skill.required_jobs DESC,
                                    skill.jobs DESC, skill.label
                       ) FILTER (WHERE skill.label IS NOT NULL),
                       '[]'::jsonb
                   ) AS skills
            FROM role_summaries role
            LEFT JOIN skill_summaries skill
                ON skill.role_group = role.value
            GROUP BY role.value, role.label, role.jobs, role.covered_jobs,
                     role.degraded_jobs,
                     role.oldest_observation, role.latest_observation
            ORDER BY role.covered_jobs DESC, role.jobs DESC, role.value
            """).format(role_label=_ROLE_LABEL),
            {"roles": roles, "skills": skills},
        )
        return cursor.fetchall()


def count_current_jobs(connection: Database, filters: JobFilters) -> int:
    """Count all matching canonical jobs, including beyond the current page."""
    row = connection.execute(
        _RANKED_CURRENT_JOBS
        + _SKILL_MATCHES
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


_MARKET_ROLE_EVIDENCE = sql.SQL("""
    , current_skill_jobs AS MATERIALIZED (
        SELECT id, role_group, title, observed_at, description_skills
        FROM ranked WHERE rank = 1
    ), matches AS MATERIALIZED (
        SELECT job.id, job.role_group, job.observed_at, skill.label,
               job.description_skills IS NOT NULL AS covered
        FROM skill_patterns skill
        CROSS JOIN LATERAL (
            SELECT id, role_group, observed_at, description_skills
            FROM current_skill_jobs
            WHERE skill.label = ANY(description_skills)
               OR title ~* skill.pattern
            -- Keep each regex constant while scanning titles so PostgreSQL
            -- can reuse its compiled pattern across the whole snapshot.
            OFFSET 0
        ) job
    ), roles AS (
        SELECT role_group AS value,
               CASE role_group
                   WHEN 'family:ai-ml-engineer' THEN 'AI/ML Engineer'
                   WHEN 'family:data-engineer' THEN 'Data Engineer'
                   WHEN 'family:platform-engineer' THEN 'Platform Engineer'
                   WHEN 'family:frontend-engineer' THEN 'Frontend Engineer'
                   ELSE min(btrim(title))
               END AS label,
               count(*) AS jobs,
               count(description_skills) AS covered_jobs,
               min(observed_at) AS oldest_observation,
               max(observed_at) AS latest_observation
        FROM ranked
        WHERE rank = 1 AND role_group IN (
            SELECT role_group FROM matches WHERE covered
        )
        GROUP BY role_group
    )
""")

_ROLE_COVERAGE_ORDER = sql.SQL("covered_jobs DESC, value")


def market_breakdowns(connection: Database) -> list[dict[str, object]]:
    """Count each current canonical job once in each market breakdown."""
    with connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            _RANKED_CURRENT_JOBS
            + _SKILL_MATCHES
            + _MARKET_ROLE_EVIDENCE
            + sql.SQL("""
            , buckets AS (
                SELECT CASE
                           WHEN grouping(work_policy) = 0 THEN 'work_policy'
                           WHEN grouping(company_key) = 0 THEN 'company'
                           ELSE 'seniority'
                       END AS dimension,
                       CASE
                           WHEN grouping(work_policy) = 0 THEN work_policy
                           WHEN grouping(company_key) = 0
                               THEN company_key
                           ELSE seniority_key
                       END AS value,
                       CASE WHEN grouping(company_key) = 0
                            THEN min(btrim(company)) END AS label,
                       count(*) AS jobs,
                       min(observed_at) AS oldest_observation,
                       max(observed_at) AS latest_observation
                FROM ranked
                WHERE rank = 1
                GROUP BY GROUPING SETS (
                    (work_policy), (seniority_key),
                    (company_key)
                )
                HAVING (grouping(company_key) <> 0 OR company_key IS NOT NULL)
                UNION ALL
                SELECT 'role', value, label, jobs,
                       oldest_observation, latest_observation
                FROM (
                    SELECT * FROM roles ORDER BY {coverage_order} LIMIT 10
                ) AS default_roles
                UNION ALL
                SELECT 'skill', lower(label), label, count(*),
                       min(observed_at), max(observed_at)
                FROM matches
                GROUP BY label
            ), ordered AS (
                SELECT *, row_number() OVER (
                    PARTITION BY dimension ORDER BY jobs DESC, value
                ) AS position
                FROM buckets
            )
            SELECT dimension, value, label, jobs,
                   oldest_observation, latest_observation
            FROM ordered
            WHERE dimension NOT IN ('company', 'skill')
               OR position <= 10
            ORDER BY dimension, position
            """).format(coverage_order=_ROLE_COVERAGE_ORDER),
            {"provider": "", "job_id": None},
        )
        return cursor.fetchall()


def market_skill_relationships(connection: Database) -> dict[str, object]:
    """Count skill mentions, pairs, and covered shares by role group."""
    with connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            _RANKED_CURRENT_JOBS
            + _SKILL_MATCHES
            + _MARKET_ROLE_EVIDENCE
            + sql.SQL("""
            , skills AS (
                SELECT label, count(*) AS jobs FROM matches GROUP BY label
            ), pairs AS (
                SELECT a.label AS first, b.label AS second, count(*) AS jobs
                FROM matches a JOIN matches b
                  ON a.id = b.id AND a.label < b.label
                GROUP BY a.label, b.label
            ), role_skills AS (
                SELECT role_group, matches.label, count(*) AS jobs
                FROM matches JOIN roles ON matches.role_group = roles.value
                WHERE covered
                GROUP BY role_group, matches.label
            ), role_skill_maps AS (
                SELECT role_group, json_object_agg(label, jobs) AS skills
                FROM role_skills
                GROUP BY role_group
            )
            SELECT (SELECT count(*) FROM ranked WHERE rank = 1) AS sample,
                   (SELECT count(DISTINCT id) FROM matches) AS matched_jobs,
                   (SELECT count(description_skills) FROM ranked
                    WHERE rank = 1) AS covered_jobs,
                   coalesce((SELECT json_agg(skills ORDER BY jobs DESC, label)
                             FROM skills), '[]') AS skills,
                   coalesce((SELECT json_agg(pairs ORDER BY jobs DESC,
                                             first, second)
                             FROM pairs), '[]') AS pairs,
                   coalesce((
                       SELECT json_agg(row_to_json(result)
                                       ORDER BY {coverage_order})
                       FROM (
                           SELECT roles.value, roles.label, roles.jobs,
                                  roles.covered_jobs, role_skill_maps.skills
                           FROM roles JOIN role_skill_maps
                             ON role_skill_maps.role_group = roles.value
                       ) AS result
                   ), '[]') AS roles
            """).format(coverage_order=_ROLE_COVERAGE_ORDER),
            {"provider": "", "job_id": None},
        )
        return {
            **(cursor.fetchone() or {}),
            "skill_catalog": CANDIDATE_SKILL_CATALOG,
        }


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
