"""Contract tests for the local market read API."""

import os
from decimal import Decimal

import psycopg
import pytest
from fastapi.testclient import TestClient

from careersignal.api import app, read_database


def test_jobs_requires_database_configuration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Return a service error without exposing database settings."""
    monkeypatch.delenv("CAREERSIGNAL_DATABASE_URL", raising=False)
    response = TestClient(app).get("/api/v1/jobs")
    assert response.status_code == 503
    assert response.json() == {"detail": "Database configuration is missing"}


def test_read_market_data(monkeypatch: pytest.MonkeyPatch) -> None:
    """Exercise all read routes against the fictional PostgreSQL seed."""
    url = os.getenv("CAREERSIGNAL_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set CAREERSIGNAL_TEST_DATABASE_URL for seeded PostgreSQL")
    monkeypatch.setenv("CAREERSIGNAL_DATABASE_URL", url)

    with TestClient(app) as client:
        jobs = client.get("/api/v1/jobs", params={"limit": 1})
        assert jobs.status_code == 200
        assert len(jobs.json()["jobs"]) <= 1

        job = client.get("/api/v1/jobs/00000000-0000-4000-8000-000000000002")
        assert job.status_code == 200
        assert job.json()["job"]["title"] == "Backend Engineer"
        assert job.json()["sources"][0]["provider_id"] == "fictional"

        missing = client.get(
            "/api/v1/jobs/00000000-0000-0000-0000-000000000000"
        )
        assert missing.status_code == 404
        assert client.get("/api/v1/jobs?limit=101").status_code == 422
        invalid = client.get("/api/v1/jobs?location=Athens%00")
        assert invalid.status_code == 422
        assert invalid.json() == {
            "detail": "Job filters must not contain null characters"
        }

        providers = client.get("/api/v1/providers")
        assert providers.status_code == 200
        assert {item["provider"] for item in providers.json()} == {
            "jobicy",
            "remote-ok",
            "jooble-gr",
        }
        assert all(item["provider_url"] for item in providers.json())

        summary = client.get("/api/v1/market/summary")
        assert summary.status_code == 200
        assert isinstance(summary.json(), dict)


def test_search_current_jobs() -> None:
    """Search the current snapshot before paginating canonical jobs."""
    url = os.getenv("CAREERSIGNAL_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set CAREERSIGNAL_TEST_DATABASE_URL for seeded PostgreSQL")

    with psycopg.connect(url) as connection:
        connection.execute(
            """
            INSERT INTO careersignal.provider_sync (
                provider_id, status, last_attempt_at, last_success_run_id
            ) VALUES ('fictional', 'healthy', now(),
                      '00000000-0000-4000-8000-000000000001')
            ON CONFLICT (provider_id) DO UPDATE SET
                status = EXCLUDED.status,
                last_success_run_id = EXCLUDED.last_success_run_id
            """
        )
        connection.execute(
            """
            INSERT INTO careersignal.source_records (
                provider_id, run_id, external_id, canonical_job_id,
                source_url, observed_at, normalized_title, normalized_company,
                location_text, work_policy, seniority, employment_type,
                salary_min, salary_max, salary_currency, salary_period,
                eligibility_text
            ) VALUES (
                'fictional', '00000000-0000-4000-8000-000000000001',
                'api-search', '00000000-0000-4000-8000-000000000002',
                'https://example.invalid/search', now(),
                'AI Engineer', 'Example Observatory',
                'Αθήνα, Athens', 'hybrid', 'senior', 'full_time',
                60000, 80000, 'EUR', 'year', 'Germany, France'
            )
            """
        )
        app.dependency_overrides[read_database] = lambda: connection
        try:
            with TestClient(app) as client:
                for query in (
                    "ENGINEER",
                    "observatory",
                    "ai engineer",
                    "ΑΙ Engineer",
                ):
                    response = client.get(
                        "/api/v1/jobs", params={"q": query, "limit": 1}
                    )
                    assert response.status_code == 200
                    assert response.json()["jobs"][0]["title"] == (
                        "AI Engineer"
                    )
                response = client.get("/api/v1/jobs", params={"q": "%"})
                assert response.json() == {
                    "jobs": [],
                    "next_offset": None,
                    "total": 0,
                }
                summary = client.get("/api/v1/market/summary")
                assert summary.status_code == 200
                data = summary.json()
                assert data["eligibility_options"] == ["France", "Germany"]
                eligible = client.get(
                    "/api/v1/jobs", params={"eligibility": "germany"}
                )
                assert eligible.status_code == 200
                assert eligible.json()["total"] == 1
                assert eligible.json()["jobs"][0]["eligibility_text"] == (
                    "Germany, France"
                )
                for value in ("Athens", "Europe", "German"):
                    no_match = client.get(
                        "/api/v1/jobs", params={"eligibility": value}
                    )
                    assert no_match.json()["total"] == 0
                for dimension, expected in {
                    "work_policy": "hybrid",
                    "seniority": "senior",
                }.items():
                    buckets = [
                        bucket
                        for bucket in data["breakdowns"]
                        if bucket["dimension"] == dimension
                    ]
                    assert (
                        sum(bucket["jobs"] for bucket in buckets)
                        == (data["current_totals"]["canonical_jobs"])
                    )
                    bucket = next(b for b in buckets if b["value"] == expected)
                    drill = client.get(
                        "/api/v1/jobs",
                        params={dimension: expected, "limit": 100},
                    )
                    assert drill.status_code == 200
                    assert (
                        len(drill.json()["jobs"])
                        == drill.json()["total"]
                        == bucket["jobs"]
                        == 1
                    )
                company = next(
                    bucket
                    for bucket in data["breakdowns"]
                    if bucket["dimension"] == "company"
                    and bucket["label"] == "Example Observatory"
                )
                company_jobs = client.get(
                    "/api/v1/jobs", params={"company": "EXAMPLE OBSERVATORY"}
                )
                assert company_jobs.status_code == 200
                assert company_jobs.json()["total"] == company["jobs"] == 1
                substring = client.get(
                    "/api/v1/jobs", params={"company": "Observatory"}
                )
                assert substring.json()["total"] == 0
                params = {
                    "q": "engineer",
                    "provider": "fictional",
                    "location": "ATHENS",
                    "work_policy": "hybrid",
                    "seniority": "senior",
                    "employment_type": "full_time",
                    "observed_within_days": "7",
                }
                filtered = client.get("/api/v1/jobs", params=params)
                assert filtered.status_code == 200
                assert len(filtered.json()["jobs"]) == 1
                past_end = client.get(
                    "/api/v1/jobs", params={**params, "offset": 1}
                )
                assert past_end.json() == {
                    "jobs": [],
                    "next_offset": None,
                    "total": 1,
                }
                for spelling in ("Αθηνα", "Αθήνα", "ΑΘΗΝΑ", "Αθη\u0301να"):
                    accented = client.get(
                        "/api/v1/jobs", params={**params, "location": spelling}
                    )
                    assert accented.status_code == 200
                    assert accented.json() == filtered.json()
                assert (
                    filtered.json()["jobs"][0]["location_text"]
                    == "Αθήνα, Athens"
                )
                for field, value in {
                    "provider": "different",
                    "location": "Thessaloniki",
                    "work_policy": "onsite",
                    "seniority": "junior",
                    "employment_type": "contract",
                }.items():
                    excluded = client.get(
                        "/api/v1/jobs", params={**params, field: value}
                    )
                    assert excluded.status_code == 200
                    assert excluded.json()["jobs"] == []
                assert (
                    client.get(
                        "/api/v1/jobs?observed_within_days=0"
                    ).status_code
                    == 422
                )
                salary = {
                    "salary_minimum": "60000",
                    "salary_currency": "eur",
                    "salary_period": "year",
                }
                pay_match = client.get("/api/v1/jobs", params=salary)
                assert pay_match.status_code == 200
                assert pay_match.json()["total"] == 1
                assert pay_match.json()["jobs"][0]["salary_min"] == "60000"
                for field, value in {
                    "salary_minimum": "60001",
                    "salary_currency": "USD",
                    "salary_period": "month",
                }.items():
                    no_match = client.get(
                        "/api/v1/jobs", params={**salary, field: value}
                    )
                    assert no_match.status_code == 200
                    assert no_match.json()["total"] == 0
                incomplete = client.get(
                    "/api/v1/jobs", params={"salary_minimum": "60000"}
                )
                assert incomplete.status_code == 422
                title_levels = {
                    "Junior Developer": "junior",
                    "Developer [Jr.]": "junior",
                    "Mid-Level Developer": "mid",
                    "Developer (Mid)": "mid",
                    "Sr. Engineer": "senior",
                    "Lead Engineer": "lead",
                    "Engineer (Tech Lead)": "lead",
                    "Principal Engineer": "principal",
                    "Engineer [Principal]": "principal",
                    "Entry-Level Analyst": "entry",
                    "VP of Engineering": "executive",
                    "Chief Technology Officer": "executive",
                    "Mid/Senior Engineer": "unknown",
                    "Junior to Senior Engineer": "unknown",
                    "Senior or Lead Engineer": "unknown",
                    "Junior/Senior Engineer [Senior]": "unknown",
                    "Junior Engineer [Senior]": "unknown",
                    "Product Leader": "unknown",
                    "Engineer II": "unknown",
                    "Executive Assistant": "unknown",
                    "Lead Generation Specialist": "unknown",
                }
                connection.execute(
                    """
                    WITH new_jobs AS (
                        INSERT INTO careersignal.canonical_jobs
                            (title, company)
                        SELECT CASE series
                                   WHEN 1 THEN 'Python Python / TypeScript'
                                   WHEN 2 THEN 'JavaScript & C++ Engineer'
                                   WHEN 3 THEN '(Senior) Designer'
                                   WHEN 4 THEN 'Designer [ SENIOR ]'
                                   WHEN 5 THEN '[Senior] Analyst'
                                   WHEN 6 THEN '(Mid/Senior) Designer'
                                   ELSE 'Engineer'
                               END,
                               'Fixture Company ' || series
                        FROM generate_series(1, 11) AS series
                        UNION ALL
                        SELECT fixture.title, 'Seniority Fixture ' || ordinal
                        FROM unnest(%s::text[]) WITH ORDINALITY
                             AS fixture(title, ordinal)
                        UNION ALL
                        SELECT 'Engineer', '  EXAMPLE OBSERVATORY  '
                        RETURNING id, title, company
                    )
                    INSERT INTO careersignal.source_records (
                        provider_id, run_id, external_id, canonical_job_id,
                        source_url, observed_at,
                        normalized_title, normalized_company, seniority
                    )
                    SELECT 'fictional',
                           '00000000-0000-4000-8000-000000000001',
                           id::text, id, 'https://example.invalid/rank',
                           now(), title, company,
                           CASE WHEN title IN (
                                    'Engineer', 'Designer [ SENIOR ]'
                                ) THEN 'unknown'
                                WHEN title = '[Senior] Analyst' THEN 'junior'
                           END
                    FROM new_jobs
                    """,
                    (list(title_levels),),
                )
                ranked = client.get("/api/v1/market/summary")
                assert ranked.status_code == 200
                top = [
                    row
                    for row in ranked.json()["breakdowns"]
                    if row["dimension"] == "company"
                ]
                assert len(top) == 10
                assert top[0]["value"] == "example observatory"
                assert top[0]["jobs"] == 2
                repeat = client.get(
                    "/api/v1/jobs", params={"company": top[0]["label"]}
                )
                assert repeat.json()["total"] == top[0]["jobs"]
                breakdowns = ranked.json()["breakdowns"]
                unknown_seniority = [
                    row["jobs"]
                    for row in breakdowns
                    if row["dimension"] == "seniority"
                    and row["value"] == "unknown"
                ]
                unknown_jobs = client.get(
                    "/api/v1/jobs", params={"seniority": "unknown"}
                )
                assert unknown_seniority == [unknown_jobs.json()["total"]]
                assert any(
                    job["title"] == "(Mid/Senior) Designer"
                    for job in unknown_jobs.json()["jobs"]
                )
                senior_jobs = client.get(
                    "/api/v1/jobs", params={"seniority": "senior"}
                ).json()
                seniors = {
                    job["title"]: job["seniority_basis"]
                    for job in senior_jobs["jobs"]
                }
                assert seniors == {
                    "(Senior) Designer": "title",
                    "Designer [ SENIOR ]": "title",
                    "Sr. Engineer": "title",
                    "AI Engineer": "provider",
                }
                assert senior_jobs["total"] == next(
                    row["jobs"]
                    for row in breakdowns
                    if row["dimension"] == "seniority"
                    and row["value"] == "senior"
                )
                analyst = client.get(
                    "/api/v1/jobs", params={"q": "[Senior] Analyst"}
                ).json()["jobs"][0]
                assert analyst["seniority"] == "junior"
                assert analyst["seniority_basis"] == "provider"
                for level in set(title_levels.values()):
                    filtered = client.get(
                        "/api/v1/jobs", params={"seniority": level}
                    ).json()
                    bucket = next(
                        row
                        for row in breakdowns
                        if row["dimension"] == "seniority"
                        and row["value"] == level
                    )
                    assert filtered["total"] == bucket["jobs"]
                    matches = {
                        job["title"]: job["seniority_basis"]
                        for job in filtered["jobs"]
                        if job["title"] in title_levels
                    }
                    assert matches == {
                        title: None if level == "unknown" else "title"
                        for title, expected in title_levels.items()
                        if expected == level
                    }
                for dimension, value in (
                    ("skill", "Python"),
                    ("skill", "TypeScript"),
                    ("skill", "JavaScript"),
                    ("skill", "C++"),
                ):
                    bucket = next(
                        row
                        for row in breakdowns
                        if row["dimension"] == dimension
                        and row["label"] == value
                    )
                    drill_down = client.get(
                        "/api/v1/jobs",
                        params={dimension: value},
                    )
                    assert drill_down.status_code == 200
                    assert drill_down.json()["total"] == bucket["jobs"]
                    if dimension == "skill":
                        assert bucket["jobs"] == 1
                relationships = ranked.json()["skill_relationships"]
                assert {"SQLAlchemy", "Terraform"} <= set(
                    relationships["skill_catalog"]
                )
                assert all(
                    skill["label"] != "SQLAlchemy"
                    for skill in relationships["skills"]
                )
                assert relationships["matched_jobs"] == 2
                assert (
                    relationships["sample"]
                    == ranked.json()["current_totals"]["canonical_jobs"]
                )
                assert len(relationships["pairs"]) == 2
                for pair in relationships["pairs"]:
                    matching = client.get(
                        "/api/v1/jobs",
                        params={
                            "skill": pair["first"],
                            "skill_with": pair["second"],
                        },
                    )
                    assert matching.json()["total"] == pair["jobs"] == 1
                assert relationships["covered_jobs"] == 0
                assert relationships["roles"] == []
                unrelated = client.get(
                    "/api/v1/jobs",
                    params={"skill": "Python", "skill_with": "JavaScript"},
                )
                assert unrelated.json()["total"] == 0
                java = client.get("/api/v1/jobs", params={"skill": "Java"})
                assert java.json()["total"] == 0
                connection.execute(
                    """
                    WITH new_jobs AS (
                        INSERT INTO careersignal.canonical_jobs
                            (title, company)
                        VALUES ('Junior AI/ML Engineer', 'Fixture AI'),
                               ('Machine Learning Engineer', 'Fixture AI'),
                               ('AI Engineer - FastAPI, SQL Alchemy',
                                'Fixture AI')
                        RETURNING id, title
                    )
                    INSERT INTO careersignal.source_records (
                        provider_id, run_id, external_id, canonical_job_id,
                        source_url, normalized_title, description_skills,
                        description_skill_version
                    )
                    SELECT 'fictional',
                           '00000000-0000-4000-8000-000000000001',
                           id::text, id, 'https://example.invalid/ai', title,
                           CASE title WHEN 'Junior AI/ML Engineer'
                               THEN ARRAY['FastAPI', 'PyTorch']
                               WHEN 'Machine Learning Engineer'
                               THEN ARRAY[]::text[] END,
                           CASE WHEN title NOT LIKE '%FastAPI%'
                               THEN 'fixture/v1' END
                    FROM new_jobs
                    """
                )
                evidence = client.get("/api/v1/market/summary").json()[
                    "skill_relationships"
                ]
                assert evidence["covered_jobs"] == 2
                assert evidence["roles"] == [
                    {
                        "value": "family:ai-ml-engineer",
                        "label": "AI/ML Engineer",
                        "jobs": 4,
                        "covered_jobs": 2,
                        "skills": {"FastAPI": 1, "PyTorch": 1},
                    }
                ]
                for filters, total in (
                    ({"skill": "FastAPI"}, 2),
                    ({"skill": "SQL"}, 0),
                    ({"skill": "SQLAlchemy"}, 1),
                    ({"skill": "FastAPI", "skill_with": "PyTorch"}, 1),
                    ({"role_family": "family:ai-ml-engineer"}, 4),
                    (
                        {
                            "role_family": "family:ai-ml-engineer",
                            "skill_with": "FastAPI",
                        },
                        1,
                    ),
                    (
                        {
                            "role_family": "family:ai-ml-engineer",
                            "skill": "FastAPI",
                        },
                        1,
                    ),
                ):
                    response = client.get("/api/v1/jobs", params=filters)
                    assert response.status_code == 200
                    assert response.json()["total"] == total
                connection.execute(
                    """
                    WITH new_jobs AS (
                        INSERT INTO careersignal.canonical_jobs
                            (title, company)
                        SELECT 'Pay Fixture ' || series, 'Pay Fixture Co.'
                        FROM generate_series(1, 8) AS series
                        RETURNING id, title
                    )
                    INSERT INTO careersignal.source_records (
                        provider_id, run_id, external_id, canonical_job_id,
                        source_url, observed_at, normalized_title,
                        salary_min, salary_max, salary_currency, salary_period
                    )
                    SELECT 'fictional',
                           '00000000-0000-4000-8000-000000000001',
                           id::text, id, 'https://example.invalid/pay',
                           now(), title,
                           CASE WHEN n <= 5 THEN n * 10000
                                WHEN n <= 7 THEN 25 END,
                           CASE WHEN n = 8 THEN 90000 END,
                           CASE WHEN n = 7 THEN 'USD' ELSE 'EUR' END,
                           CASE WHEN n IN (6, 7) THEN 'hour' ELSE 'year' END
                    FROM new_jobs
                    CROSS JOIN LATERAL (
                        SELECT right(title, 1)::int AS n
                    ) AS series
                    """
                )
                summary = client.get("/api/v1/market/summary")
                assert summary.status_code == 200
                pay = summary.json()["salary"]
                assert pay["minimum_sample"] == 5
                groups = {
                    (group["currency"], group["period"]): group
                    for group in pay["groups"]
                }
                assert set(groups) == {
                    ("EUR", "year"),
                    ("EUR", "hour"),
                    ("USD", "hour"),
                }
                annual = groups["EUR", "year"]
                assert annual["jobs"] == 6
                assert annual["sources"] == {"fictional": 6}
                assert Decimal(annual["median_minimum"]) == 35000
                assert Decimal(annual["lowest_minimum"]) == 10000
                assert Decimal(annual["highest_minimum"]) == 60000
                for (currency, period), group in groups.items():
                    drill_down = client.get(
                        "/api/v1/jobs",
                        params={
                            "salary_currency": currency,
                            "salary_period": period,
                        },
                    )
                    assert drill_down.status_code == 200
                    assert drill_down.json()["total"] == group["jobs"]
                    if period == "hour":
                        assert group["jobs"] == 1
                        assert group["median_minimum"] is None
                        assert group["lowest_minimum"] is None
                        assert group["highest_minimum"] is None
                assert (
                    client.get(
                        "/api/v1/jobs", params={"salary_currency": "EUR"}
                    ).status_code
                    == 422
                )
                connection.execute(
                    """
                    WITH new_jobs AS (
                        INSERT INTO careersignal.canonical_jobs
                            (title, company)
                        SELECT 'Covered Role ' || series, 'Fixture Company'
                        FROM generate_series(1, 11) AS series
                        UNION ALL
                        SELECT title, 'Fixture Company'
                        FROM (VALUES ('Senior Frontend Software Engineer'),
                                     ('Front-End Developer'),
                                     ('Frontend Engineer')) AS t(title)
                        RETURNING id, title
                    )
                    INSERT INTO careersignal.source_records (
                        provider_id, run_id, external_id, canonical_job_id,
                        source_url, normalized_title, description_skills,
                        description_skill_version
                    )
                    SELECT 'fictional',
                           '00000000-0000-4000-8000-000000000001',
                           id::text, id, 'https://example.invalid/role', title,
                           CASE WHEN title <> 'Frontend Engineer'
                                THEN ARRAY['TypeScript'] END,
                           CASE WHEN title <> 'Frontend Engineer'
                                THEN 'fixture/v1' END
                    FROM new_jobs
                    """
                )
                summary = client.get("/api/v1/market/summary")
                assert summary.status_code == 200
                frontend = next(
                    row
                    for row in summary.json()["breakdowns"]
                    if row["dimension"] == "role"
                    and row["value"] == "family:frontend-engineer"
                )
                assert frontend["label"] == "Frontend Engineer"
                assert frontend["jobs"] == 3
                drill_down = client.get(
                    "/api/v1/jobs",
                    params={"role_family": frontend["value"]},
                )
                assert drill_down.status_code == 200
                assert drill_down.json()["total"] == frontend["jobs"]
                roles = summary.json()["skill_relationships"]["roles"]
                assert len(roles) == 13
                role_buckets = {
                    bucket["value"]: bucket["jobs"]
                    for bucket in summary.json()["breakdowns"]
                    if bucket["dimension"] == "role"
                }
                assert role_buckets == {
                    role["value"]: role["jobs"] for role in roles[:10]
                }
                assert roles[1] == {
                    "value": "family:frontend-engineer",
                    "label": "Frontend Engineer",
                    "jobs": 3,
                    "covered_jobs": 2,
                    "skills": {"TypeScript": 2},
                }
                matching = client.get(
                    "/api/v1/jobs",
                    params={
                        "role_family": "family:frontend-engineer",
                        "skill": "TypeScript",
                    },
                )
                assert matching.status_code == 200
                assert matching.json()["total"] == 2
        finally:
            del app.dependency_overrides[read_database]
            connection.rollback()
