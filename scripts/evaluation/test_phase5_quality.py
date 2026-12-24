"""Reproducible Phase 5 evaluation against a disposable migrated database.

The fictional listings and labels below are hand-authored, not predictions made
by the matching implementation. Set CAREERSIGNAL_EVALUATION_DATABASE_URL only
for an empty disposable database; the entire fixture is rolled back.
"""

import json
import os
from uuid import UUID

import psycopg
import pytest
from psycopg.types.json import Jsonb

from careersignal.read_models import (
    current_career_guidance,
    current_skill_matches,
)

# Role and skill labels are deliberately authored independently of the SQL.
# Each sequence represents one fictional listing, not a provider dataset.
ROLE_JOBS = {
    "Data Engineer": [
        ("Python", "SQL"),
        ("Python", "AWS"),
        ("SQL", "AWS"),
        ("Python",),
        ("SQL",),
        ("Python", "SQL", "AWS"),
        ("Python", "Docker"),
        ("SQL", "Docker"),
        ("Python", "SQL"),
        ("AWS", "Docker"),
        ("Python", "AWS"),
        ("SQL", "AWS"),
    ],
    "Frontend Engineer": [
        ("JavaScript", "React"),
        ("TypeScript", "React"),
        ("JavaScript", "TypeScript"),
        ("React",),
        ("JavaScript",),
        ("TypeScript",),
        ("JavaScript", "React", "TypeScript"),
        ("JavaScript", "CSS"),
        ("TypeScript", "CSS"),
        ("React", "CSS"),
        ("JavaScript", "React"),
        ("TypeScript", "React"),
    ],
    "Platform Engineer": [
        ("Docker", "Kubernetes"),
        ("AWS", "Docker"),
        ("Kubernetes", "AWS"),
        ("Docker",),
        ("AWS",),
        ("Kubernetes",),
        ("Docker", "Kubernetes", "AWS"),
        ("Python", "Docker"),
        ("SQL", "AWS"),
        ("Python", "AWS"),
        ("Docker", "AWS"),
        ("Kubernetes", "Docker"),
    ],
    "AI/ML Engineer": [
        ("Python", "PyTorch"),
        ("Python", "SQL"),
        ("PyTorch", "AWS"),
        ("Python",),
        ("PyTorch",),
        ("Python", "PyTorch", "AWS"),
        ("Python", "Docker"),
        ("SQL", "AWS"),
        ("Python", "SQL"),
        ("PyTorch", "Docker"),
        ("Python", "AWS"),
        ("SQL", "PyTorch"),
    ],
}

# Target roles are separately labeled for comparison with and without ranking.
PROFILES = [
    ("data-python", "Data Engineer", ["Python", "SQL"], None, None),
    ("data-cloud", "Data Engineer", ["SQL", "AWS"], "Germany", "full_time"),
    (
        "frontend-react",
        "Frontend Engineer",
        ["JavaScript", "React"],
        None,
        None,
    ),
    (
        "frontend-typescript",
        "Frontend Engineer",
        ["TypeScript", "React"],
        "Greece",
        None,
    ),
    (
        "platform-cloud",
        "Platform Engineer",
        ["Docker", "AWS"],
        None,
        "full_time",
    ),
    (
        "platform-k8s",
        "Platform Engineer",
        ["Kubernetes", "Docker"],
        "Germany",
        None,
    ),
    ("ml-python", "AI/ML Engineer", ["Python", "PyTorch"], None, None),
    ("ml-cloud", "AI/ML Engineer", ["Python", "AWS"], "Greece", "contract"),
    (
        "career-change",
        "Frontend Engineer",
        ["Python", "JavaScript"],
        None,
        None,
    ),
    (
        "data-contract",
        "Data Engineer",
        ["Python", "SQL"],
        "Germany",
        "contract",
    ),
]


def test_phase5_quality_evaluation() -> None:
    """Measure skill relevance, hard filters, role baseline, and evidence."""
    url = os.getenv("CAREERSIGNAL_EVALUATION_DATABASE_URL")
    if not url:
        pytest.skip(
            "Set CAREERSIGNAL_EVALUATION_DATABASE_URL to an empty "
            "disposable database"
        )

    with psycopg.connect(url) as conn:
        # Never combine this evaluation with real or previously seeded data.
        for table in ("providers", "canonical_jobs", "source_records"):
            count = conn.execute(
                f"SELECT count(*) FROM careersignal.{table}"
            ).fetchone()[0]
            if count:
                pytest.fail(f"Evaluation database is not empty: {table}")
        run = UUID("00000000-0000-4000-8000-000000000001")
        conn.execute(
            "INSERT INTO careersignal.providers (id, enabled) "
            "VALUES ('fictional', true)"
        )
        conn.execute(
            "INSERT INTO careersignal.ingestion_runs (id, provider_id) "
            "VALUES (%s, 'fictional')",
            (run,),
        )
        conn.execute(
            "INSERT INTO careersignal.provider_sync "
            "(provider_id, status, last_attempt_at, last_success_run_id) "
            "VALUES ('fictional', 'healthy', now(), %s)",
            (run,),
        )
        jobs = {}
        for role, listings in ROLE_JOBS.items():
            for repetition in range(12):
                for i, skills in enumerate(listings):
                    job_id = UUID(int=len(jobs) + 2)
                    eligibility = ("Germany", "Greece", "USA")[i % 3]
                    employment = ("full_time", "contract")[i % 2]
                    required = list(skills[:1])
                    preferred = list(skills[1:])
                    source = f"https://example.invalid/{job_id}"
                    jobs[str(job_id)] = {
                        "role": role,
                        "skills": set(skills),
                        "eligibility": eligibility,
                        "employment": employment,
                        "required": required,
                        "preferred": preferred,
                        "source": source,
                    }
                    conn.execute(
                        "INSERT INTO careersignal.canonical_jobs "
                        "(id, title, company) "
                        "VALUES (%s, %s, 'Fictional Company')",
                        (job_id, role),
                    )
                    conn.execute(
                        """INSERT INTO careersignal.source_records
                        (provider_id, run_id, external_id, canonical_job_id,
                         source_url, normalized_title, normalized_company,
                         description_skills, description_skill_version,
                         description_skill_priorities, eligibility_text,
                         employment_type, work_policy)
                        VALUES ('fictional', %s, %s, %s, %s, %s,
                                'Fictional Company',
                                %s, 'fixture/v1', %s, %s, %s, 'remote')""",
                        (
                            run,
                            str(job_id),
                            job_id,
                            source,
                            role,
                            list(skills),
                            Jsonb(
                                {"required": required, "preferred": preferred}
                            ),
                            eligibility,
                            employment,
                        ),
                    )
        # A listing with no skill evidence must never be treated as a match.
        missing_id = UUID(int=10000)
        conn.execute(
            "INSERT INTO careersignal.canonical_jobs (id, title, company) "
            "VALUES (%s, 'Unknown Analyst', 'Fictional Company')",
            (missing_id,),
        )
        conn.execute(
            """INSERT INTO careersignal.source_records
               (provider_id, run_id, external_id, canonical_job_id,
                source_url, normalized_title, normalized_company)
               VALUES ('fictional', %s, 'missing-evidence', %s,
                       'https://example.invalid/missing', 'Unknown Analyst',
                       'Fictional Company')""",
            (run, missing_id),
        )
        profiles = []
        violations = []
        for name, target, skills, eligibility, employment in PROFILES:
            role_ids_by_label = {
                "Data Engineer": "family:data-engineer",
                "Frontend Engineer": "family:frontend-engineer",
                "Platform Engineer": "family:platform-engineer",
                "AI/ML Engineer": "family:ai-ml-engineer",
            }
            baseline = current_skill_matches(
                conn,
                skills,
                eligibility=eligibility,
                employment_type=employment,
            )
            rows = current_skill_matches(
                conn,
                skills,
                eligibility=eligibility,
                employment_type=employment,
                target_role=role_ids_by_label[target],
            )
            top = rows[:10]
            relevant = 0
            role_relevant = 0
            for row in rows:
                label = jobs[str(row["id"])]
                if (
                    eligibility
                    and label["eligibility"] != eligibility
                    or employment
                    and label["employment"] != employment
                ):
                    violations.append(f"{name}: {row['id']}")
            for row in top:
                label = jobs[str(row["id"])]
                match = bool(set(skills) & label["skills"])
                relevant += match
                role_relevant += match and label["role"] == target
            profiles.append(
                {
                    "profile": name,
                    "returned": len(rows),
                    "top": len(top),
                    "skill_relevant": relevant,
                    "role_relevant": role_relevant,
                    "baseline_role_relevant": sum(
                        jobs[str(row["id"])]["role"] == target
                        for row in baseline[:10]
                    ),
                    "result": "pass"
                    if len(top) == 10 and relevant >= 8
                    else "fail"
                    if len(top) == 10
                    else "inconclusive",
                }
            )

        assert (
            current_skill_matches(conn, ["Scala"], eligibility="Germany") == []
        )
        # A target is a preference, even if it has no matching jobs.
        other_roles = current_skill_matches(
            conn, ["Python"], target_role="family:no-such-role"
        )
        assert other_roles
        assert all(row["target_role_match"] is False for row in other_roles)
        role_ids = [
            "family:data-engineer",
            "family:frontend-engineer",
            "family:platform-engineer",
            "family:ai-ml-engineer",
        ]
        guidance = current_career_guidance(conn, ["Python", "SQL"], role_ids)
        checked = 0
        unsupported = []
        for row in guidance:
            relevant_jobs = [
                j for j in jobs.values() if j["role"] == row["label"]
            ]
            expected_labels = set().union(
                *(job["skills"] for job in relevant_jobs)
            )
            checked += 1
            if {skill["label"] for skill in row["skills"]} != expected_labels:
                unsupported.append(f"{row['label']}: skill coverage")
            for field, expected in (
                ("jobs", len(relevant_jobs)),
                ("covered_jobs", len(relevant_jobs)),
            ):
                checked += 1
                if row[field] != expected:
                    unsupported.append(f"{row['label']}: {field}")
            for skill in row["skills"]:
                label = skill["label"]
                for field, expected in (
                    ("jobs", sum(label in j["skills"] for j in relevant_jobs)),
                    (
                        "required_jobs",
                        sum(label in j["required"] for j in relevant_jobs),
                    ),
                    (
                        "preferred_jobs",
                        sum(label in j["preferred"] for j in relevant_jobs),
                    ),
                    ("selected", label in {"Python", "SQL"}),
                ):
                    checked += 1
                    if skill[field] != expected:
                        unsupported.append(f"{row['label']}: {label} {field}")
                for example in skill["examples"]:
                    checked += 1
                    if not any(
                        j["source"] == example["source_url"]
                        and label in j["skills"]
                        for j in relevant_jobs
                    ):
                        unsupported.append(f"{row['label']}: {label} source")
        report = {
            "profiles": profiles,
            "hard_filter_jobs_checked": sum(
                p["returned"]
                for p in profiles
                if next(x for x in PROFILES if x[0] == p["profile"])[3]
                or next(x for x in PROFILES if x[0] == p["profile"])[4]
            ),
            "hard_filter_violations": violations,
            "guidance_claims_checked": checked,
            "guidance_unsupported": unsupported,
            "guidance_uncheckable": (
                "Open-ended learning, portfolio and interview suggestions "
                "are not factual listing claims and were not graded."
            ),
        }
        print("\nPHASE5_EVALUATION=" + json.dumps(report, sort_keys=True))
        conn.rollback()
        assert not violations
        assert not unsupported
        assert len(guidance) == 4
        assert all(p["result"] == "pass" for p in profiles)
        assert all(p["role_relevant"] >= 8 for p in profiles)
