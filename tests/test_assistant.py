"""Assistant contracts use synthetic data and fake model calls."""

import json
from collections.abc import Iterator
from typing import Any
from uuid import uuid4

import pytest
from fastapi import HTTPException, Request
from pydantic import ValidationError

from careersignal import api
from careersignal.llm_gateway import (
    CloudflareSettings,
    GenerationUnavailable,
    ToolResult,
)
from careersignal.read_models import JobFilters

ORIGIN = "http://127.0.0.1:5173"


def request(origin: str = ORIGIN) -> Request:
    return Request({"type": "http", "headers": [(b"origin", origin.encode())]})


def test_search_uses_validated_filters_and_prevents_replay(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "fake")
    monkeypatch.setenv("CAREERSIGNAL_WEB_ORIGIN", ORIGIN)
    monkeypatch.setattr(
        api,
        "plan_job_search",
        lambda *_args, **_kwargs: ToolResult(
            '{"skill":"Python","work_policy":"remote"}', "example:free"
        ),
    )
    captured: list[JobFilters] = []

    def database() -> Iterator[Any]:
        yield object()

    def count(_database: object, filters: JobFilters) -> int:
        captured.append(filters)
        return 12

    monkeypatch.setattr(api, "read_database", database)
    monkeypatch.setattr(api, "count_current_jobs", count)
    monkeypatch.setattr(
        api,
        "current_jobs",
        lambda *_a, **_kw: [
            {
                "title": "Engineer",
                "display_source_url": "https://example.test/job",
            }
        ],
    )
    key = uuid4()
    payload = api.AssistantSearchRequest(
        questions=["remote Python jobs"], cloud_approved=True
    )
    result = api.assistant_search(payload, request(), key)
    with pytest.raises(HTTPException) as repeated:
        api.assistant_search(payload, request(), key)
    assert result["total"] == 12
    assert captured[0].skill == "Python"
    assert captured[0].work_policy == "remote"
    assert repeated.value.status_code == 409


def test_search_keeps_applicant_eligibility_separate_from_location(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "fake")
    monkeypatch.setattr(
        api,
        "plan_job_search",
        lambda *_args, **_kwargs: ToolResult(
            '{"skill":"Python","eligibility":"Greece","work_policy":"remote"}',
            "example:free",
        ),
    )
    captured: list[JobFilters] = []

    def database() -> Iterator[Any]:
        yield object()

    def count(_database: object, filters: JobFilters) -> int:
        captured.append(filters)
        return 1

    monkeypatch.setattr(api, "read_database", database)
    monkeypatch.setattr(api, "count_current_jobs", count)
    monkeypatch.setattr(api, "current_jobs", lambda *_a, **_kw: [])
    result = api.assistant_search(
        api.AssistantSearchRequest(
            questions=["remote Python jobs in Greece"], cloud_approved=True
        ),
        request(),
        uuid4(),
    )
    assert captured[0].eligibility == "Greece"
    assert captured[0].location == ""
    assert result["filters"] == {
        "query": "",
        "skill": "Python",
        "location": "",
        "role_family": "",
        "eligibility": "Greece",
        "work_policy": "remote",
        "unsupported": [],
    }


def test_search_applies_model_selected_role_family(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "fake")
    arguments = json.dumps(
        {
            "query": "",
            "skill": "",
            "location": "",
            "role_family": "family:frontend-engineer",
            "eligibility": "",
            "work_policy": "remote",
            "unsupported": [],
        }
    )
    monkeypatch.setattr(
        api,
        "plan_job_search",
        lambda *_args, **_kwargs: ToolResult(arguments, "example:free"),
    )

    def database() -> Iterator[Any]:
        yield object()

    captured: list[JobFilters] = []
    monkeypatch.setattr(api, "read_database", database)

    def count(_database: object, filters: JobFilters) -> int:
        captured.append(filters)
        return 4

    monkeypatch.setattr(api, "count_current_jobs", count)
    monkeypatch.setattr(api, "current_jobs", lambda *_args, **_kwargs: [])

    result = api.assistant_search(
        api.AssistantSearchRequest(
            questions=["Find remote frontend engineering jobs"],
            cloud_approved=True,
        ),
        request(),
        uuid4(),
    )

    assert captured[0].role_family == "family:frontend-engineer"
    assert captured[0].work_policy == "remote"
    assert isinstance(result["filters"], dict)
    assert result["filters"]["role_family"] == "family:frontend-engineer"
    assert result["total"] == 4


def test_search_preserves_distinct_listing_location_and_eligibility(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "fake")
    arguments = json.dumps(
        {
            "query": "",
            "skill": "Python",
            "location": "France",
            "role_family": "",
            "eligibility": "Greece",
            "work_policy": "remote",
            "unsupported": [],
        }
    )
    monkeypatch.setattr(
        api,
        "plan_job_search",
        lambda *_args, **_kwargs: ToolResult(arguments, "example:free"),
    )

    def database() -> Iterator[Any]:
        yield object()

    captured: list[JobFilters] = []
    monkeypatch.setattr(api, "read_database", database)

    def count(_database: object, filters: JobFilters) -> int:
        captured.append(filters)
        return 0

    monkeypatch.setattr(api, "count_current_jobs", count)
    monkeypatch.setattr(api, "current_jobs", lambda *_args, **_kwargs: [])

    result = api.assistant_search(
        api.AssistantSearchRequest(
            questions=[
                "Find remote Python jobs in France. "
                "Can I work from Greece? Explain your decisions."
            ],
            cloud_approved=True,
        ),
        request(),
        uuid4(),
    )

    assert captured[0].location == "France"
    assert captured[0].eligibility == "Greece"
    assert isinstance(result["filters"], dict)
    assert result["filters"]["location"] == "France"
    assert result["filters"]["eligibility"] == "Greece"


def test_search_does_not_treat_employer_country_as_listing_location(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "fake")
    arguments = json.dumps(
        {
            "query": "",
            "skill": "",
            "location": "",
            "role_family": "",
            "eligibility": "Greece",
            "work_policy": "remote",
            "unsupported": ["employer country: Spain"],
        }
    )
    monkeypatch.setattr(
        api,
        "plan_job_search",
        lambda *_args, **_kwargs: ToolResult(arguments, "example:free"),
    )

    def database() -> Iterator[Any]:
        yield object()

    captured: list[JobFilters] = []
    monkeypatch.setattr(api, "read_database", database)

    def count(_database: object, filters: JobFilters) -> int:
        captured.append(filters)
        return 7

    monkeypatch.setattr(api, "count_current_jobs", count)
    monkeypatch.setattr(api, "current_jobs", lambda *_args, **_kwargs: [])

    result = api.assistant_search(
        api.AssistantSearchRequest(
            questions=[
                "I want to work from Greece to Spain. Find remote jobs"
            ],
            cloud_approved=True,
        ),
        request(),
        uuid4(),
    )

    assert captured[0].location == ""
    assert captured[0].eligibility == "Greece"
    assert captured[0].work_policy == "remote"
    assert isinstance(result["filters"], dict)
    assert result["filters"]["unsupported"] == ["employer country: Spain"]
    assert result["total"] == 7


@pytest.mark.parametrize(
    ("questions", "model_filters"),
    [
        (
            ["Find remote Python jobs in Spain"],
            {
                "query": "Python",
                "skill": "Python",
                "location": "Spain",
                "role_family": "",
                "eligibility": "Spain",
                "work_policy": "remote",
                "unsupported": [],
            },
        ),
        (
            ["Find remote Python jobs in France"],
            {
                "query": "",
                "skill": "Python",
                "location": "",
                "role_family": "",
                "eligibility": "",
                "work_policy": "remote",
                "unsupported": [],
            },
        ),
    ],
)
def test_search_does_not_rewrite_model_filters(
    monkeypatch: pytest.MonkeyPatch,
    questions: list[str],
    model_filters: dict[str, object],
) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "fake")
    arguments = json.dumps(model_filters)
    planned_questions: list[list[str]] = []

    def planner(
        _settings: object,
        received_questions: list[str],
        **_kwargs: object,
    ) -> ToolResult:
        planned_questions.append(received_questions)
        return ToolResult(arguments, "example:free")

    monkeypatch.setattr(api, "plan_job_search", planner)

    def database() -> Iterator[Any]:
        yield object()

    captured: list[JobFilters] = []
    monkeypatch.setattr(api, "read_database", database)

    def count(_database: object, filters: JobFilters) -> int:
        captured.append(filters)
        return 2

    monkeypatch.setattr(api, "count_current_jobs", count)
    monkeypatch.setattr(api, "current_jobs", lambda *_args, **_kwargs: [])

    result = api.assistant_search(
        api.AssistantSearchRequest(questions=questions, cloud_approved=True),
        request(),
        uuid4(),
    )

    expected = api.AssistantSearchFilters.model_validate(model_filters)
    assert planned_questions == [questions]
    assert captured[0] == JobFilters(
        search=expected.query,
        skill=expected.skill,
        role_family=expected.role_family,
        location=expected.location,
        eligibility=expected.eligibility,
        work_policy=expected.work_policy,
    )
    assert isinstance(result["filters"], dict)
    assert result["filters"] == expected.model_dump()


def test_search_passes_explicit_cloudflare_consent_and_configuration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.setenv("CLOUDFLARE_ACCOUNT_ID", "cf-test-account")
    monkeypatch.setenv("CLOUDFLARE_API_TOKEN", "cf-test-token")
    monkeypatch.setenv("CAREERSIGNAL_CLOUDFLARE_FREE_PLAN_CONFIRMED", "true")
    captured: list[dict[str, object]] = []

    def planner(*_args: object, **kwargs: object) -> ToolResult:
        captured.append(kwargs)
        return ToolResult(
            "{}",
            "@cf/google/gemma-4-26b-a4b-it",
            provider="cloudflare_workers_ai",
        )

    monkeypatch.setattr(api, "plan_job_search", planner)

    def database() -> Iterator[Any]:
        yield object()

    monkeypatch.setattr(api, "read_database", database)
    monkeypatch.setattr(api, "count_current_jobs", lambda *_args: 0)
    monkeypatch.setattr(api, "current_jobs", lambda *_args, **_kwargs: [])
    result = api.assistant_search(
        api.AssistantSearchRequest(
            questions=["Python jobs"],
            cloud_approved=True,
        ),
        request(),
        uuid4(),
    )

    assert captured[0]["cloud_approved"] is True
    settings = captured[0]["cloudflare_settings"]
    assert isinstance(settings, CloudflareSettings)
    assert settings.enabled is True
    assert result["provider"] == "cloudflare_workers_ai"


@pytest.mark.parametrize("value", ["Greece\x00", "x" * 121])
def test_search_rejects_invalid_eligibility(value: str) -> None:
    with pytest.raises(ValidationError):
        api.AssistantSearchFilters(eligibility=value)


def test_search_rejects_unsupported_role_family() -> None:
    with pytest.raises(ValidationError):
        api.AssistantSearchFilters.model_validate(
            {"role_family": "family:frontend"}
        )


def test_search_requires_origin_consent_and_supports_dry_run(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("CAREERSIGNAL_WEB_ORIGIN", ORIGIN)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("CLOUDFLARE_ACCOUNT_ID", raising=False)
    monkeypatch.delenv("CLOUDFLARE_API_TOKEN", raising=False)
    monkeypatch.delenv(
        "CAREERSIGNAL_CLOUDFLARE_FREE_PLAN_CONFIRMED", raising=False
    )
    with pytest.raises(ValidationError):
        api.AssistantSearchRequest.model_validate(
            {"questions": ["jobs"], "cloud_approved": False}
        )
    payload = api.AssistantSearchRequest(
        questions=["jobs"], cloud_approved=True, dry_run=True
    )
    with pytest.raises(HTTPException) as denied:
        api.assistant_search(payload, request("https://evil.example"), uuid4())
    assert denied.value.status_code == 403
    assert api.assistant_search(payload, request(), uuid4()) == {
        "dry_run": True,
        "provider": "openrouter",
    }


def test_search_rejects_unknown_tool_arguments(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "fake")
    monkeypatch.setenv("CAREERSIGNAL_WEB_ORIGIN", ORIGIN)
    monkeypatch.setattr(
        api,
        "plan_job_search",
        lambda *_args, **_kwargs: ToolResult(
            '{"sql":"DROP TABLE jobs"}', "fake:free"
        ),
    )
    payload = api.AssistantSearchRequest(
        questions=["jobs"], cloud_approved=True
    )
    with pytest.raises(HTTPException) as error:
        api.assistant_search(payload, request(), uuid4())
    assert error.value.status_code == 503
    assert "DROP" not in str(error.value.detail)


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("OpenRouter rate limit reached; try again later", "rate limit"),
        (
            "Cloudflare Workers AI did not return the required "
            "search tool call",
            "required search tool call",
        ),
        (
            "Cloudflare Workers AI did not return the required search tool "
            "call; OpenRouter backup is rate-limited; wait and retry.",
            "OpenRouter backup is rate-limited",
        ),
        ("secret provider body", "could not plan"),
    ],
)
def test_search_exposes_only_safe_provider_errors(
    monkeypatch: pytest.MonkeyPatch, message: str, expected: str
) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "fake")
    monkeypatch.setenv("CAREERSIGNAL_WEB_ORIGIN", ORIGIN)

    def fail(*_args: object, **_kwargs: object) -> ToolResult:
        raise GenerationUnavailable(message)

    monkeypatch.setattr(api, "plan_job_search", fail)
    payload = api.AssistantSearchRequest(
        questions=["jobs"], cloud_approved=True
    )
    with pytest.raises(HTTPException) as error:
        api.assistant_search(payload, request(), uuid4())
    assert expected in str(error.value.detail)
    assert "secret provider body" not in str(error.value.detail)
