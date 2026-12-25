"""Contract tests for the local market read API."""

import os
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from typing import cast
from uuid import UUID, uuid4
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

import psycopg
import pytest
from fastapi.testclient import TestClient

from careersignal import api, read_models
from careersignal.api import app, read_database
from careersignal.candidate_profile_repository import (
    account_exists,
    create_or_get_account,
    delete_account,
    get_profile,
    save_profile,
)
from careersignal.cv_worker import MAX_FILE


def _odt_document() -> bytes:
    data = BytesIO()
    xml = (
        b"<office:document-content "
        b'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
        b'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0">'
        b"<office:body><office:text><text:p>Python</text:p>"
        b"</office:text></office:body></office:document-content>"
    )
    with ZipFile(data, "w") as archive:
        archive.writestr(
            "mimetype",
            b"application/vnd.oasis.opendocument.text",
            ZIP_STORED,
        )
        archive.writestr("content.xml", xml, ZIP_DEFLATED)
    return data.getvalue()


class FakeGoogleClient:
    def __init__(self, userinfo: dict[str, object]) -> None:
        self.userinfo = userinfo

    async def authorize_access_token(
        self, _request: object
    ) -> dict[str, object]:
        return {"userinfo": self.userinfo}


class FakeGoogleOAuth:
    def __init__(self, client: FakeGoogleClient) -> None:
        self.client = client

    def create_client(self, _name: str) -> FakeGoogleClient:
        return self.client


def _configure_google_auth(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CAREERSIGNAL_GOOGLE_CLIENT_ID", "test-client")
    monkeypatch.setenv("CAREERSIGNAL_GOOGLE_CLIENT_SECRET", "test-secret")
    monkeypatch.setenv(
        "CAREERSIGNAL_GOOGLE_ALLOWED_EMAIL", "candidate@example.test"
    )
    monkeypatch.setenv(
        "CAREERSIGNAL_SESSION_SECRET",
        "test-session-secret-long-enough-123",
    )


@pytest.mark.parametrize(
    ("path", "payload"),
    [
        ("/matches", {"skills": ["Python"], "target_role": "title:a\x00b"}),
        ("/matches", {"skills": ["Python"], "eligibility": "A\x00B"}),
        (
            "/skill-investment",
            {
                "skills": ["Python"],
                "proposed_skill": "SQL",
                "roles": ["title:a\x00b"],
            },
        ),
    ],
)
def test_candidate_filters_reject_null_characters(
    monkeypatch: pytest.MonkeyPatch, path: str, payload: dict[str, object]
) -> None:
    queries: list[str] = []

    def unexpected_query(*_args: object, **_kwargs: object) -> list[object]:
        queries.append("unexpected")
        return []

    monkeypatch.setattr(api, "current_skill_matches", unexpected_query)
    monkeypatch.setattr(api, "current_career_guidance", unexpected_query)
    app.dependency_overrides[read_database] = lambda: object()
    try:
        with TestClient(app) as client:
            response = client.post(
                f"/api/v1/candidate/fictional{path}", json=payload
            )
        assert response.status_code == 422
        assert not queries
    finally:
        del app.dependency_overrides[read_database]


def test_skill_investment_validates_gap_and_returns_attribution(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Keep proposed skills read-only and evidence-backed across roles."""
    role_row = {
        "value": "family:ai-ml-engineer",
        "label": "AI/ML Engineer",
        "jobs": 1,
        "covered_jobs": 1,
        "degraded_jobs": 0,
        "oldest_observation": "2026-01-01T00:00:00Z",
        "latest_observation": "2026-01-01T00:00:00Z",
        "skills": [
            {
                "label": "PyTorch",
                "jobs": 1,
                "required_jobs": 0,
                "preferred_jobs": 0,
                "selected": False,
                "examples": [],
            }
        ],
    }
    second_role = {
        **role_row,
        "value": "family:data-engineer",
        "label": "Data Engineer",
        "skills": [
            {
                "label": "SQL",
                "jobs": 1,
                "required_jobs": 0,
                "preferred_jobs": 0,
                "selected": False,
                "examples": [],
            }
        ],
    }
    monkeypatch.setattr(
        api,
        "current_career_guidance",
        lambda _db, _skills, roles: [
            row for row in (role_row, second_role) if row["value"] in roles
        ],
    )
    received: list[object] = []

    def investment(*args: object) -> dict[str, object]:
        received.append(args[2])
        return {
            "baseline_matches": 1,
            "after_matches": 2,
            "newly_matching": 1,
            "examples": [
                {
                    "title": "AI Engineer",
                    "company": "Fixture",
                    "source_url": "https://example.invalid/job",
                    "provider_id": "fictional",
                    "observed_at": "2026-01-01T00:00:00Z",
                }
            ],
        }

    monkeypatch.setattr(
        api,
        "current_skill_investment",
        investment,
    )
    app.dependency_overrides[read_database] = lambda: object()
    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/candidate/fictional/skill-investment",
                json={
                    "skills": ["FastAPI"],
                    "proposed_skill": "PyTorch",
                    "roles": ["family:ai-ml-engineer"],
                },
            )
            assert response.status_code == 200
            assert response.json()["newly_matching"] == 1
            assert response.json()["proposed_skill"] == "PyTorch"
            assert response.json()["proposed_skills"] == ["PyTorch"]
            assert response.json()["examples"][0]["attribution"] == "fictional"

            combined = client.post(
                "/api/v1/candidate/fictional/skill-investment",
                json={
                    "skills": ["FastAPI"],
                    "proposed_skills": ["PyTorch", "SQL", "PyTorch"],
                    "roles": ["family:ai-ml-engineer", "family:data-engineer"],
                },
            )
            assert combined.status_code == 200
            assert combined.json()["proposed_skills"] == ["PyTorch", "SQL"]
            assert combined.json()["proposed_skill"] is None
            assert received[-1] == ["PyTorch", "SQL"]

            already_selected = client.post(
                "/api/v1/candidate/fictional/skill-investment",
                json={
                    "skills": ["FastAPI"],
                    "proposed_skill": "FastAPI",
                    "roles": ["family:ai-ml-engineer"],
                },
            )
            assert already_selected.status_code == 422
            unsupported = client.post(
                "/api/v1/candidate/fictional/skill-investment",
                json={
                    "skills": ["FastAPI"],
                    "proposed_skill": "Not a catalog skill",
                    "roles": ["family:ai-ml-engineer"],
                },
            )
            assert unsupported.status_code == 422
            not_a_role_gap = client.post(
                "/api/v1/candidate/fictional/skill-investment",
                json={
                    "skills": ["FastAPI"],
                    "proposed_skill": "SQL",
                    "roles": ["family:ai-ml-engineer"],
                },
            )
            assert not_a_role_gap.status_code == 422
            for proposed in (
                [],
                ["PyTorch", "FastAPI"],
                ["PyTorch", "SQL"],
                ["PyTorch", "Not a catalog skill"],
            ):
                invalid = client.post(
                    "/api/v1/candidate/fictional/skill-investment",
                    json={
                        "skills": ["FastAPI"],
                        "proposed_skills": proposed,
                        "roles": ["family:ai-ml-engineer"],
                    },
                )
                assert invalid.status_code == 422
            conflicting = client.post(
                "/api/v1/candidate/fictional/skill-investment",
                json={
                    "skills": ["FastAPI"],
                    "proposed_skill": "PyTorch",
                    "proposed_skills": ["PyTorch"],
                    "roles": ["family:ai-ml-engineer"],
                },
            )
            assert conflicting.status_code == 422
    finally:
        del app.dependency_overrides[read_database]


def test_skill_investment_uses_exact_counts_and_limits_examples(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Keep exact totals independent from the match query's top-20 page."""
    calls: list[dict[str, object]] = []

    def matches(
        _connection: object,
        skills: list[str],
        _work_policy: str | None = None,
        _target_seniority: str | None = None,
        _eligibility: str | None = None,
        _experience_years: int | None = None,
        _employment_type: str | None = None,
        *,
        role_groups: list[str] | None = None,
        only_skills: list[str] | None = None,
        baseline_skills: list[str] | None = None,
        include_total: bool = False,
    ) -> list[dict[str, object]]:
        calls.append(
            {
                "skills": skills,
                "role_groups": role_groups,
                "only_skills": only_skills,
                "baseline_skills": baseline_skills,
                "include_total": include_total,
            }
        )
        if only_skills:
            return [
                {
                    "total_matches": 4,
                    "title": f"New listing {index}",
                    "company": "Fixture",
                    "display_source_url": (f"https://example.invalid/{index}"),
                    "display_provider_id": "fictional",
                    "observed_at": "2026-01-01T00:00:00Z",
                }
                for index in range(3)
            ]
        return [{"total_matches": 21 if len(skills) == 1 else 25}]

    monkeypatch.setattr(read_models, "current_skill_matches", matches)
    result = read_models.current_skill_investment(
        cast(read_models.Database, object()),
        ["FastAPI"],
        ["PyTorch", "SQL"],
        ["family:ai-ml-engineer"],
    )

    assert result["baseline_matches"] == 21
    assert result["after_matches"] == 25
    assert result["newly_matching"] == 4
    examples = result["examples"]
    assert isinstance(examples, list)
    assert len(examples) == 3
    assert calls[-1] == {
        "skills": ["FastAPI", "PyTorch", "SQL"],
        "role_groups": ["family:ai-ml-engineer"],
        "only_skills": ["PyTorch", "SQL"],
        "baseline_skills": ["FastAPI"],
        "include_total": True,
    }


def test_candidate_profile_requires_authentication(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Reject anonymous profile access before requiring database settings."""
    monkeypatch.delenv("CAREERSIGNAL_DATABASE_URL", raising=False)
    with TestClient(app) as client:
        response = client.get("/api/v1/candidate/profile")
        assert client.post("/api/v1/candidate/cv/pdf").status_code == 401
        assert response.status_code == 401


def test_google_auth_rejects_partial_or_insecure_configuration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Keep broken or non-loopback HTTP OAuth configuration disabled."""
    for name in (
        "CAREERSIGNAL_GOOGLE_CLIENT_SECRET",
        "CAREERSIGNAL_GOOGLE_ALLOWED_EMAIL",
        "CAREERSIGNAL_SESSION_SECRET",
    ):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("CAREERSIGNAL_GOOGLE_CLIENT_ID", "partial-client")
    with TestClient(app) as client:
        partial = client.get("/api/v1/auth/session")
        assert partial.status_code == 503

        _configure_google_auth(monkeypatch)
        monkeypatch.setenv(
            "CAREERSIGNAL_GOOGLE_REDIRECT_URI",
            "http://example.test/api/v1/auth/google/callback",
        )
        insecure = client.get("/api/v1/auth/session")
        assert insecure.status_code == 503

        monkeypatch.setenv(
            "CAREERSIGNAL_GOOGLE_REDIRECT_URI",
            "http://127.0.0.1:8000/api/v1/auth/google/callback",
        )
        monkeypatch.setenv("CAREERSIGNAL_WEB_ORIGIN", "http://localhost:5173")
        mismatched_host = client.get("/api/v1/auth/session")
        assert mismatched_host.status_code == 503


def test_google_callback_verifies_allowlisted_identity(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Accept only verified allowlisted identities in the local session."""
    _configure_google_auth(monkeypatch)
    account_id = UUID("00000000-0000-4000-8000-000000000001")
    create_calls: list[str] = []
    userinfo: dict[str, object] = {
        "sub": "google-subject-123",
        "email": "candidate@example.test",
        "email_verified": False,
    }

    monkeypatch.setattr(
        api,
        "google_oauth",
        lambda _settings: FakeGoogleOAuth(FakeGoogleClient(userinfo)),
    )

    def create_account(_database: object, subject: str) -> UUID:
        create_calls.append(subject)
        return account_id

    monkeypatch.setattr(api, "create_or_get_account", create_account)
    app.dependency_overrides[api.write_database] = lambda: object()
    try:
        with TestClient(app) as client:
            unverified = client.get(
                "/api/v1/auth/google/callback", follow_redirects=False
            )
            assert unverified.status_code == 403
            assert create_calls == []

            userinfo["email_verified"] = True
            accepted = client.get(
                "/api/v1/auth/google/callback", follow_redirects=False
            )
            assert accepted.status_code == 303
            assert accepted.headers["location"] == (
                "http://127.0.0.1:5173/candidate"
            )
            session = client.get("/api/v1/auth/session")
            assert session.status_code == 200
            assert session.headers["cache-control"] == "no-store"
            assert session.json()["enabled"] is True
            assert session.json()["authenticated"] is True
            assert session.json()["email"] == "candidate@example.test"
            assert isinstance(session.json()["csrf_token"], str)
            assert create_calls == ["google-subject-123"]
            monkeypatch.setenv(
                "CAREERSIGNAL_GOOGLE_ALLOWED_EMAIL", "other@example.test"
            )
            assert client.get("/api/v1/candidate/profile").status_code == 401
            revoked = client.get("/api/v1/auth/session").json()
            assert revoked["authenticated"] is False
            assert revoked["email"] is None
            _configure_google_auth(monkeypatch)
            assert (
                client.get(
                    "/api/v1/auth/google/callback", follow_redirects=False
                ).status_code
                == 303
            )
            monkeypatch.setattr(api, "configured_google_auth", lambda: None)
            assert client.get("/api/v1/candidate/profile").status_code == 401
            assert client.get("/api/v1/auth/session").json() == {
                "enabled": False,
                "authenticated": False,
                "email": None,
                "csrf_token": None,
            }
    finally:
        app.dependency_overrides.pop(api.write_database, None)


def test_candidate_profile_is_owned_and_csrf_protected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Scope profile writes and deletion to the authenticated session."""
    _configure_google_auth(monkeypatch)
    account_id = UUID("00000000-0000-4000-8000-000000000002")
    userinfo: dict[str, object] = {
        "sub": "google-subject-456",
        "email": "candidate@example.test",
        "email_verified": True,
    }
    saved_accounts: list[UUID] = []
    deleted_accounts: list[UUID] = []
    saved_profiles: list[dict[str, object]] = []
    monkeypatch.setattr(
        api,
        "google_oauth",
        lambda _settings: FakeGoogleOAuth(FakeGoogleClient(userinfo)),
    )
    monkeypatch.setattr(
        api, "create_or_get_account", lambda _database, _subject: account_id
    )
    monkeypatch.setattr(api, "account_exists", lambda _database, _id: True)
    monkeypatch.setattr(api, "get_profile", lambda _database, _id: None)

    def save(
        _database: object, owner: UUID, profile: dict[str, object]
    ) -> dict[str, object]:
        saved_accounts.append(owner)
        saved_profiles.append(profile)
        return profile

    def delete(_database: object, owner: UUID) -> None:
        deleted_accounts.append(owner)

    monkeypatch.setattr(api, "save_profile", save)
    monkeypatch.setattr(api, "delete_account", delete)
    app.dependency_overrides[api.write_database] = lambda: object()
    app.dependency_overrides[api.authenticated_read_database] = (
        lambda: object()
    )
    app.dependency_overrides[api.authenticated_write_database] = (
        lambda: object()
    )
    try:
        with TestClient(app) as client:
            signed_in = client.get(
                "/api/v1/auth/google/callback", follow_redirects=False
            )
            assert signed_in.status_code == 303
            session = client.get("/api/v1/auth/session").json()
            csrf_token = session["csrf_token"]
            empty_profile = client.get("/api/v1/candidate/profile")
            assert empty_profile.json() is None
            assert empty_profile.headers["cache-control"] == "no-store"

            url = "/api/v1/candidate/cv/docx"
            headers = {
                "X-CSRF-Token": csrf_token,
                "Content-Type": (
                    "application/vnd.openxmlformats-officedocument."
                    "wordprocessingml.document"
                ),
            }
            assert client.post(url).status_code == 403
            assert (
                client.post(
                    url, headers={"X-CSRF-Token": csrf_token}
                ).status_code
                == 415
            )
            invalid = client.post(url, headers=headers, content=b"private")
            assert invalid.status_code == 422
            assert "private" not in invalid.text
            oversized = client.post(
                url, headers=headers, content=b"x" * (MAX_FILE + 1)
            )
            assert oversized.status_code == 413
            sample = Path(api.__file__).parent / "fixtures/alex-demo.docx"
            preview = client.post(
                url, headers=headers, content=sample.read_bytes()
            )
            assert preview.status_code == 200
            assert preview.headers["cache-control"] == "no-store"
            assert "Python" in {s["skill"] for s in preview.json()["skills"]}
            odt_preview = client.post(
                "/api/v1/candidate/cv/odt",
                headers={
                    "X-CSRF-Token": csrf_token,
                    "Content-Type": "application/vnd.oasis.opendocument.text",
                },
                content=_odt_document(),
            )
            assert odt_preview.status_code == 200
            assert "Python" in {
                s["skill"] for s in odt_preview.json()["skills"]
            }
            assert not saved_profiles

            reviewed = next(
                item["skill"]
                for item in preview.json()["skills"]
                if item["skill"] == "Python"
            )
            profile = {
                "skills": [reviewed],
                "experience": "Reviewed experience",
                "experience_years": 5,
                "seniority": "mid",
                "domain": "Data",
                "goals": "Grow into data engineering",
                "location": "Germany",
                "work_policy": "remote",
                "employment_type": "full_time",
            }
            missing_csrf = client.put(
                "/api/v1/candidate/profile", json=profile
            )
            assert missing_csrf.status_code == 403
            malformed_csrf = client.put(
                "/api/v1/candidate/profile",
                json=profile,
                headers=[(b"x-csrf-token", b"\xff")],
            )
            assert malformed_csrf.status_code == 403
            invalid_skill = client.put(
                "/api/v1/candidate/profile",
                json={**profile, "skills": ["Not in catalog"]},
                headers={"X-CSRF-Token": csrf_token},
            )
            assert invalid_skill.status_code == 422
            saved = client.put(
                "/api/v1/candidate/profile",
                json=profile,
                headers={"X-CSRF-Token": csrf_token},
            )
            assert saved.status_code == 200
            assert saved.headers["cache-control"] == "no-store"
            assert saved.json() == profile
            assert saved_accounts == [account_id]
            monkeypatch.setattr(
                api, "get_profile", lambda _db, _id: saved_profiles[-1]
            )
            assert client.get("/api/v1/candidate/profile").json() == profile
            assert saved_profiles == [profile]

            no_csrf_logout = client.post("/api/v1/auth/logout")
            assert no_csrf_logout.status_code == 403
            logged_out = client.post(
                "/api/v1/auth/logout",
                headers={"X-CSRF-Token": csrf_token},
            )
            assert logged_out.status_code == 204
            assert logged_out.headers["cache-control"] == "no-store"
            assert (
                client.get("/api/v1/auth/session").json()["authenticated"]
                is False
            )

            reauthenticated = client.get(
                "/api/v1/auth/google/callback", follow_redirects=False
            )
            assert reauthenticated.status_code == 303
            csrf_token = client.get("/api/v1/auth/session").json()[
                "csrf_token"
            ]
            deleted = client.delete(
                "/api/v1/candidate/profile",
                headers={"X-CSRF-Token": csrf_token},
            )
            assert deleted.status_code == 204
            assert deleted_accounts == [account_id]
            assert (
                client.get("/api/v1/auth/session").json()["authenticated"]
                is False
            )
    finally:
        app.dependency_overrides.pop(api.write_database, None)
        app.dependency_overrides.pop(api.authenticated_read_database, None)
        app.dependency_overrides.pop(api.authenticated_write_database, None)


def test_candidate_profile_repository_roundtrip() -> None:
    """Exercise local profile SQL with the restricted PostgreSQL role."""
    url = os.getenv("CAREERSIGNAL_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set CAREERSIGNAL_TEST_DATABASE_URL for seeded PostgreSQL")
    subject = f"profile-test-{uuid4()}"
    profile = {
        "skills": ["Python"],
        "experience": "Reviewed experience",
        "experience_years": 5,
        "seniority": "mid",
        "domain": "Data",
        "goals": "Grow into data engineering",
        "location": "Germany",
        "work_policy": "remote",
        "employment_type": "full_time",
    }

    with psycopg.connect(url) as connection:
        account_id = create_or_get_account(connection, subject)
        assert create_or_get_account(connection, subject) == account_id
        assert account_exists(connection, account_id)
        assert save_profile(connection, account_id, profile) == profile
        updated = {**profile, "goals": "Explore data platforms"}
        assert save_profile(connection, account_id, updated) == updated
        assert get_profile(connection, account_id) == updated
        delete_account(connection, account_id)
        assert not account_exists(connection, account_id)
        connection.rollback()


def test_candidate_profile_http_roundtrip_with_test_database(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify profile routes, sessions, and writes against PostgreSQL."""
    url = os.getenv("CAREERSIGNAL_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set CAREERSIGNAL_TEST_DATABASE_URL for seeded PostgreSQL")
    _configure_google_auth(monkeypatch)
    monkeypatch.setenv("CAREERSIGNAL_DATABASE_URL", url)
    monkeypatch.setenv(
        "CAREERSIGNAL_GOOGLE_REDIRECT_URI",
        "http://127.0.0.1:8000/api/v1/auth/google/callback",
    )
    monkeypatch.setenv("CAREERSIGNAL_WEB_ORIGIN", "http://127.0.0.1:5173")
    monkeypatch.setenv("CAREERSIGNAL_SESSION_COOKIE_SECURE", "false")
    subject = f"profile-http-test-{uuid4()}"
    userinfo: dict[str, object] = {
        "sub": subject,
        "email": "candidate@example.test",
        "email_verified": True,
    }
    monkeypatch.setattr(
        api,
        "google_oauth",
        lambda _settings: FakeGoogleOAuth(FakeGoogleClient(userinfo)),
    )
    profile = {
        "skills": ["Python"],
        "experience": "Reviewed experience",
        "experience_years": 5,
        "seniority": "mid",
        "domain": "Data",
        "goals": "Grow into data engineering",
        "location": "Germany",
        "work_policy": "remote",
        "employment_type": "full_time",
    }

    try:
        with TestClient(app, base_url="https://127.0.0.1") as client:
            signed_in = client.get(
                "/api/v1/auth/google/callback", follow_redirects=False
            )
            assert signed_in.status_code == 303
            session = client.get("/api/v1/auth/session").json()
            assert session["authenticated"] is True
            csrf_token = session["csrf_token"]

            empty_profile = client.get("/api/v1/candidate/profile")
            assert empty_profile.status_code == 200
            assert empty_profile.json() is None
            saved = client.put(
                "/api/v1/candidate/profile",
                json=profile,
                headers={"X-CSRF-Token": csrf_token},
            )
            assert saved.status_code == 200
            assert saved.json() == profile
            assert client.get("/api/v1/candidate/profile").json() == profile

            deleted = client.delete(
                "/api/v1/candidate/profile",
                headers={"X-CSRF-Token": csrf_token},
            )
            assert deleted.status_code == 204
            assert (
                client.get("/api/v1/auth/session").json()["authenticated"]
                is False
            )
    finally:
        with psycopg.connect(url) as connection:
            connection.execute(
                """
                DELETE FROM careersignal.candidate_accounts
                WHERE google_subject = %s
                """,
                (subject,),
            )


def test_candidate_career_roles_list_all_and_filter(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Allow the picker to browse every role before title filtering."""
    role = {
        "value": "family:data-engineer",
        "label": "Data Engineer",
        "jobs": 10,
        "covered_jobs": 8,
        "degraded_jobs": 3,
        "oldest_observation": "2026-01-01T00:00:00Z",
        "latest_observation": "2026-12-01T00:00:00Z",
    }
    queries: list[str] = []

    def role_search(_database: object, query: str) -> list[dict[str, object]]:
        queries.append(query)
        return [role]

    monkeypatch.setattr(api, "current_career_roles", role_search)
    app.dependency_overrides[read_database] = lambda: None
    try:
        with TestClient(app) as client:
            all_roles = client.get("/api/v1/candidate/fictional/career-roles")
            filtered = client.get(
                "/api/v1/candidate/fictional/career-roles",
                params={"q": "Data"},
            )
            too_short = client.get(
                "/api/v1/candidate/fictional/career-roles",
                params={"q": "A"},
            )
    finally:
        del app.dependency_overrides[read_database]

    assert all_roles.status_code == 200
    assert all_roles.json() == [role]
    assert filtered.status_code == 200
    assert filtered.json() == [role]
    assert too_short.status_code == 422
    assert queries == ["", "Data"]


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
                        description_skill_version,
                        description_skill_priorities
                    )
                    SELECT 'fictional',
                           '00000000-0000-4000-8000-000000000001',
                           id::text, id, 'https://example.invalid/ai', title,
                           CASE title WHEN 'Junior AI/ML Engineer'
                               THEN ARRAY['FastAPI', 'PyTorch']
                               WHEN 'Machine Learning Engineer'
                               THEN ARRAY[]::text[] END,
                           CASE WHEN title NOT LIKE '%FastAPI%'
                               THEN 'fixture/v1' END,
                           CASE title WHEN 'Junior AI/ML Engineer' THEN
                               jsonb_build_object(
                                   'required', jsonb_build_object(
                                       'FastAPI', 'requirements'
                                   ),
                                   'preferred', jsonb_build_object(
                                       'PyTorch', 'nice to have'
                                   )
                               )
                           END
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
                connection.execute(
                    """
                    WITH vacancies AS (
                        INSERT INTO careersignal.canonical_jobs
                            (title, company)
                        SELECT title, 'Fixture Company' FROM (VALUES
                            ('Exact on-site'), ('Remote'), ('Unspecified'),
                            ('(Senior) Hybrid')
                        ) AS names(title)
                        RETURNING id, title
                    )
                    INSERT INTO careersignal.source_records (
                        provider_id, run_id, external_id, canonical_job_id,
                        source_url, normalized_title, work_policy, seniority,
                        description_skills, description_skill_version,
                        eligibility_text, location_text, employment_type
                    )
                    SELECT 'fictional',
                           '00000000-0000-4000-8000-000000000001',
                           id::text, id, 'https://example.invalid/preference',
                           title,
                           CASE title WHEN 'Exact on-site' THEN 'onsite'
                                      WHEN 'Unspecified' THEN 'unknown'
                                      WHEN '(Senior) Hybrid' THEN 'hybrid'
                                      ELSE lower(title) END,
                           CASE WHEN title = 'Remote' THEN 'junior' END,
                           CASE WHEN title = 'Exact on-site'
                               THEN ARRAY['Terraform']
                               ELSE ARRAY['Terraform', 'Kubernetes'] END,
                           'fixture/v1',
                           CASE title WHEN 'Remote' THEN 'Europe, Greece'
                                      WHEN '(Senior) Hybrid' THEN 'Germany'
                                      WHEN 'Unspecified' THEN ' , Unknown'
                           END,
                           'Greece',
                           CASE title WHEN 'Exact on-site' THEN 'full_time'
                                      WHEN 'Remote' THEN 'contract'
                                      WHEN '(Senior) Hybrid' THEN 'full_time'
                                      ELSE NULL END
                    FROM vacancies
                    """
                )
                response = client.post(
                    "/api/v1/candidate/fictional/matches",
                    json={"skills": ["Terraform"], "work_policy": "remote"},
                )
                assert response.status_code == 200
                assert [
                    (row["title"], row["work_policy_fit"])
                    for row in response.json()["matches"]
                ] == [
                    ("Exact on-site", "different"),
                    ("Remote", "preferred"),
                    ("Unspecified", "unspecified"),
                    ("(Senior) Hybrid", "different"),
                ]
                assert all(
                    row["description_skill_priorities"] is None
                    for row in response.json()["matches"]
                )
                invalid = client.post(
                    "/api/v1/candidate/fictional/matches",
                    json={"skills": ["Terraform"], "work_policy": "unknown"},
                )
                assert invalid.status_code == 422

                for work_policy, expected_titles in (
                    (
                        None,
                        [
                            "Exact on-site",
                            "(Senior) Hybrid",
                            "Unspecified",
                            "Remote",
                        ],
                    ),
                    (
                        "remote",
                        [
                            "Exact on-site",
                            "Remote",
                            "Unspecified",
                            "(Senior) Hybrid",
                        ],
                    ),
                ):
                    response = client.post(
                        "/api/v1/candidate/fictional/matches",
                        json={
                            "skills": ["Terraform"],
                            "work_policy": work_policy,
                            "target_seniority": "senior",
                        },
                    )
                    assert response.status_code == 200
                    matches = response.json()["matches"]
                    assert [row["title"] for row in matches] == expected_titles
                    assert {
                        row["title"]: (
                            row["seniority"],
                            row["seniority_source"],
                            row["seniority_fit"],
                        )
                        for row in matches
                    } == {
                        "Exact on-site": ("unknown", None, "unspecified"),
                        "(Senior) Hybrid": ("senior", "title", "preferred"),
                        "Unspecified": ("unknown", None, "unspecified"),
                        "Remote": ("junior", "provider", "different"),
                    }
                for years, fit in ((0, "below_floor"), (1, "meets_floor")):
                    response = client.post(
                        "/api/v1/candidate/fictional/matches",
                        json={
                            "skills": ["Terraform"],
                            "experience_years": years,
                            "employment_type": "contract",
                        },
                    )
                    assert response.status_code == 200
                    matches = response.json()["matches"]
                    assert [row["title"] for row in matches] == ["Remote"]
                    assert matches[0]["experience_fit"] == fit
                    assert matches[0]["employment_type_fit"] == "preferred"
                response = client.post(
                    "/api/v1/candidate/fictional/matches",
                    json={
                        "skills": ["Terraform"],
                        "employment_type": "full_time",
                    },
                )
                assert response.status_code == 200
                assert {
                    row["title"] for row in response.json()["matches"]
                } == {"Exact on-site", "(Senior) Hybrid"}
                invalid = client.post(
                    "/api/v1/candidate/fictional/matches",
                    json={"skills": ["Terraform"], "experience_years": 61},
                )
                assert invalid.status_code == 422
                invalid = client.post(
                    "/api/v1/candidate/fictional/matches",
                    json={
                        "skills": ["Terraform"],
                        "employment_type": "unknown",
                    },
                )
                assert invalid.status_code == 422
                connection.execute(
                    """
                    INSERT INTO careersignal.source_records (
                        provider_id, run_id, external_id, canonical_job_id,
                        source_url, observed_at, normalized_title,
                        description_skills, description_skill_version,
                        eligibility_text
                    )
                    SELECT provider_id, run_id, 'remote-new-region',
                           canonical_job_id, 'https://example.invalid/new',
                           observed_at + interval '1 minute', normalized_title,
                           description_skills, description_skill_version, 'USA'
                    FROM careersignal.source_records
                    WHERE normalized_title = 'Remote'
                    """
                )
                response = client.post(
                    "/api/v1/candidate/fictional/matches",
                    json={"skills": ["Terraform"], "eligibility": " gReEcE "},
                )
                assert response.status_code == 200
                rows = response.json()["matches"]
                assert [row["title"] for row in rows] == ["Remote"]
                assert rows[0]["eligibility_text"] == "Europe, Greece"
                assert rows[0]["display_source_url"] == (
                    "https://example.invalid/preference"
                )
                response = client.post(
                    "/api/v1/candidate/fictional/matches",
                    json={
                        "skills": ["Terraform"],
                        "employment_type": "contract",
                    },
                )
                assert response.status_code == 200
                rows = response.json()["matches"]
                assert [row["title"] for row in rows] == ["Remote"]
                assert rows[0]["display_source_url"] == (
                    "https://example.invalid/preference"
                )
                response = client.post(
                    "/api/v1/candidate/fictional/matches",
                    json={"skills": ["Terraform"], "eligibility": "France"},
                )
                assert response.status_code == 200
                assert response.json()["matches"] == []
                connection.execute(
                    """
                    INSERT INTO careersignal.source_records (
                        provider_id, run_id, external_id, canonical_job_id,
                        source_url, observed_at, normalized_title
                    )
                    SELECT provider_id, run_id, 'ai-title-only',
                           canonical_job_id, 'https://example.invalid/title',
                           observed_at + interval '1 minute', normalized_title
                    FROM careersignal.source_records
                    WHERE normalized_title = 'Junior AI/ML Engineer'
                    """
                )
                skill_matches = client.post(
                    "/api/v1/candidate/fictional/matches",
                    json=["FastAPI", "FastAPI"],
                )
                assert skill_matches.status_code == 200
                rows = skill_matches.json()["matches"]
                assert [row["title"] for row in rows] == [
                    "Junior AI/ML Engineer"
                ]
                assert rows[0]["matched_skills"] == ["FastAPI"]
                assert rows[0]["unselected_skills"] == ["PyTorch"]
                assert rows[0]["description_skill_priorities"] == {
                    "required": {"FastAPI": "requirements"},
                    "preferred": {"PyTorch": "nice to have"},
                }
                assert rows[0]["display_source_url"] == (
                    "https://example.invalid/ai"
                )
                connection.execute(
                    """
                    UPDATE careersignal.provider_sync
                    SET status = 'degraded'
                    WHERE provider_id = 'fictional'
                    """
                )
                career_roles = client.get(
                    "/api/v1/candidate/fictional/career-roles",
                    params={"q": "AI/ML"},
                )
                assert career_roles.status_code == 200
                ai_role = next(
                    role
                    for role in career_roles.json()
                    if role["value"] == "family:ai-ml-engineer"
                )
                assert ai_role["covered_jobs"] >= 1
                assert ai_role["degraded_jobs"] >= 1
                all_career_roles = client.get(
                    "/api/v1/candidate/fictional/career-roles"
                )
                assert all_career_roles.status_code == 200
                assert {role["value"] for role in all_career_roles.json()} >= {
                    "family:ai-ml-engineer"
                }
                assert (
                    client.get(
                        "/api/v1/candidate/fictional/career-roles",
                        params={"q": "A"},
                    ).status_code
                    == 422
                )
                guidance = client.post(
                    "/api/v1/candidate/fictional/career-guidance",
                    json={
                        "skills": ["FastAPI"],
                        "roles": ["family:ai-ml-engineer"],
                    },
                )
                assert guidance.status_code == 200
                ai_path = guidance.json()["roles"][0]
                assert ai_path["label"] == "AI/ML Engineer"
                assert ai_path["jobs"] >= ai_path["covered_jobs"] == 1
                assert ai_path["degraded_jobs"] == ai_path["jobs"]
                fastapi = next(
                    skill
                    for skill in ai_path["skills"]
                    if skill["label"] == "FastAPI"
                )
                assert fastapi["selected"] is True
                assert fastapi["jobs"] == fastapi["required_jobs"] == 1
                assert len(fastapi["examples"]) == 1
                example = fastapi["examples"][0]
                assert example["title"] == "Junior AI/ML Engineer"
                assert example["source_url"] == "https://example.invalid/ai"
                assert example["provider_id"] == "fictional"
                assert example["attribution"] == "fictional"
                assert example["observed_at"]
                connection.execute(
                    """
                    WITH vacancy AS (
                        INSERT INTO careersignal.canonical_jobs
                            (title, company)
                        VALUES ('AI Engineer', 'Simulator Fixture')
                        RETURNING id
                    )
                    INSERT INTO careersignal.source_records (
                        provider_id, run_id, external_id, canonical_job_id,
                        source_url, normalized_title, normalized_company,
                        description_skills, description_skill_version
                    )
                    SELECT 'fictional',
                           '00000000-0000-4000-8000-000000000001',
                           id::text, id, 'https://example.invalid/pytorch',
                           'AI Engineer', 'Simulator Fixture',
                           ARRAY['PyTorch'], 'fixture/v1'
                    FROM vacancy
                    """
                )
                investment = client.post(
                    "/api/v1/candidate/fictional/skill-investment",
                    json={
                        "skills": ["FastAPI"],
                        "proposed_skill": "PyTorch",
                        "roles": ["family:ai-ml-engineer"],
                    },
                )
                assert investment.status_code == 200
                assert investment.json()["baseline_matches"] == 1
                assert investment.json()["after_matches"] == 2
                assert investment.json()["newly_matching"] == 1
                assert investment.json()["basis"] == "current_listings"
                example = investment.json()["examples"][0]
                assert example["title"] == "AI Engineer"
                assert example["company"] == "Simulator Fixture"
                assert example["source_url"] == (
                    "https://example.invalid/pytorch"
                )
                assert example["provider_id"] == "fictional"
                assert example["attribution"] == "fictional"
                assert example["observed_at"]
                connection.execute(
                    """
                    WITH vacancy AS (
                        INSERT INTO careersignal.canonical_jobs
                            (title, company)
                        VALUES ('AI Engineer', 'Combined Fixture')
                        RETURNING id
                    )
                    INSERT INTO careersignal.source_records (
                        provider_id, run_id, external_id, canonical_job_id,
                        source_url, normalized_title, normalized_company,
                        description_skills, description_skill_version
                    )
                    SELECT 'fictional',
                           '00000000-0000-4000-8000-000000000001',
                           id::text, id, 'https://example.invalid/combined',
                           'AI Engineer', 'Combined Fixture',
                           ARRAY['PyTorch', 'TypeScript'], 'fixture/v1'
                    FROM vacancy
                    """
                )
                connection.execute(
                    """
                    INSERT INTO careersignal.source_records (
                        provider_id, run_id, external_id, canonical_job_id,
                        source_url, normalized_title, normalized_company,
                        description_skills, description_skill_version
                    )
                    SELECT provider_id, run_id, external_id || '-duplicate',
                           canonical_job_id, 'https://example.invalid/duplicate',
                           normalized_title, normalized_company,
                           description_skills, description_skill_version
                    FROM careersignal.source_records
                    WHERE normalized_company = 'Combined Fixture'
                    """
                )
                combined = client.post(
                    "/api/v1/candidate/fictional/skill-investment",
                    json={
                        "skills": ["FastAPI"],
                        "proposed_skills": ["PyTorch", "TypeScript"],
                        "roles": [
                            "family:ai-ml-engineer",
                            "family:frontend-engineer",
                        ],
                    },
                )
                assert combined.status_code == 200
                assert combined.json()["baseline_matches"] == 1
                assert combined.json()["after_matches"] == 5
                assert combined.json()["newly_matching"] == 4
                assert combined.json()["proposed_skills"] == [
                    "PyTorch",
                    "TypeScript",
                ]
                assert len(combined.json()["examples"]) == 3
                invalid_investment = client.post(
                    "/api/v1/candidate/fictional/skill-investment",
                    json={
                        "skills": ["FastAPI"],
                        "proposed_skill": "FastAPI",
                        "roles": ["family:ai-ml-engineer"],
                    },
                )
                assert invalid_investment.status_code == 422
                invalid_guidance = client.post(
                    "/api/v1/candidate/fictional/career-guidance",
                    json={"skills": ["FastAPI"], "roles": ["unknown-role"]},
                )
                assert invalid_guidance.status_code == 422
        finally:
            del app.dependency_overrides[read_database]
            connection.rollback()


def test_market_summary_with_full_snapshot() -> None:
    """Keep summary reads within the API statement budget at demo size."""
    url = os.getenv("CAREERSIGNAL_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set CAREERSIGNAL_TEST_DATABASE_URL for seeded PostgreSQL")

    with psycopg.connect(url) as connection:
        connection.execute(
            """
            INSERT INTO careersignal.provider_sync
                (provider_id, status, last_attempt_at, last_success_run_id)
            VALUES ('fictional', 'healthy', now(),
                    '00000000-0000-4000-8000-000000000001')
            ON CONFLICT (provider_id) DO UPDATE SET
                status = EXCLUDED.status,
                last_success_run_id = EXCLUDED.last_success_run_id
            """
        )
        connection.execute(
            """
            WITH vacancies AS (
                INSERT INTO careersignal.canonical_jobs (title, company)
                SELECT 'Python Engineer ' || n, 'Fixture Company'
                FROM generate_series(1, 2000) AS n
                RETURNING id, title, company
            )
            INSERT INTO careersignal.source_records (
                provider_id, run_id, external_id, canonical_job_id,
                source_url, normalized_title, normalized_company,
                description_skills, description_skill_version
            )
            SELECT 'fictional', '00000000-0000-4000-8000-000000000001',
                   id::text, id, 'https://example.invalid/job',
                   title, company, ARRAY['Python', 'Terraform'], 'fixture/v1'
            FROM vacancies
            """
        )
        connection.execute("SET LOCAL statement_timeout = '5s'")
        app.dependency_overrides[read_database] = lambda: connection
        try:
            with TestClient(app) as client:
                response = client.get("/api/v1/market/summary")
                assert response.status_code == 200
                summary = response.json()
                breakdown_skills = {
                    bucket["label"]: bucket["jobs"]
                    for bucket in summary["breakdowns"]
                    if bucket["dimension"] == "skill"
                }
                relationships = summary["skill_relationships"]
                assert relationships["matched_jobs"] == 2000
                assert breakdown_skills == {"Python": 2000, "Terraform": 2000}
                assert relationships["pairs"] == [
                    {"first": "Python", "second": "Terraform", "jobs": 2000}
                ]
                connection.execute(
                    """
                    WITH extra AS (
                        INSERT INTO careersignal.canonical_jobs
                            (title, company)
                        VALUES ('Go Developer', 'Fixture Company'),
                               ('R Engineer', 'Fixture Company'),
                               ('Go to Market', 'Fixture Company')
                        RETURNING id, title, company
                    )
                    INSERT INTO careersignal.source_records (
                        provider_id, run_id, external_id, canonical_job_id,
                        source_url, normalized_title, normalized_company
                    )
                    SELECT 'fictional', '00000000-0000-4000-8000-000000000001',
                           id::text, id, 'https://example.invalid/job',
                           title, company FROM extra
                    """
                )
                for skill, title in (
                    ("Go", "Go Developer"),
                    ("R", "R Engineer"),
                ):
                    result = client.get(
                        "/api/v1/jobs", params={"skill": skill}
                    ).json()
                    assert result["total"] == 1
                    assert result["jobs"][0]["title"] == title
        finally:
            del app.dependency_overrides[read_database]
            connection.rollback()
