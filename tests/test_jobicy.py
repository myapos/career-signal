"""Contract tests for the Jobicy public feed adapter."""

import json
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from urllib.parse import parse_qs, urlsplit

import pytest

from careersignal.job_metadata import PublishedSalary
from careersignal.jobicy import (
    JobicyError,
    JobicyProvider,
    JobicyRateLimited,
)
from careersignal.provider_http import HttpResponse, ProviderHttpError
from careersignal.providers import ProviderJob


def test_jobicy_paging_preserves_listing_link() -> None:
    """Verify paging, attribution, and extraction from the API description."""
    queries: list[dict[str, list[str]]] = []
    link = "https://jobicy.com/jobs/123-fictional-platform"
    cursor = "opaque+/="

    def get(url: str) -> HttpResponse:
        parsed = urlsplit(url)
        assert parsed.netloc == "jobicy.com"
        assert parsed.path == "/api/jobs"
        queries.append(parse_qs(parsed.query))
        first = len(queries) == 1
        return HttpResponse(
            200,
            "application/json",
            json.dumps(
                {
                    "success": True,
                    "jobs": [
                        {
                            "id": 123,
                            "jobTitle": "Platform Engineer",
                            "jobGeo": "Greece, Europe",
                            "companyName": "Fictional Labs",
                            "url": link,
                            "jobDescription": (
                                "<p>FastAPI, PyTorch &amp; Python, FastAPI</p>"
                                "<h2>Required skills</h2>"
                                "<ul><li>SQL Alchemy</li></ul>"
                                "<script>Java</script>"
                            ),
                            "jobType": ["Full-Time"],
                            "jobLevel": "Senior",
                            "salaryMin": 50.25,
                            "salaryMax": 65,
                            "salaryCurrency": "EUR",
                            "salaryPeriod": "hourly",
                        }
                    ]
                    if first
                    else [],
                    "nextCursor": cursor if first else None,
                    "hasMore": first,
                }
            ).encode(),
        )

    provider = JobicyProvider(get=get)
    first_page = provider.fetch_page(None)
    assert first_page.jobs == (
        ProviderJob(
            "123",
            "Platform Engineer",
            "Fictional Labs",
            link,
            work_policy="remote",
            eligibility="Greece, Europe",
            description_skills=("FastAPI", "Python", "PyTorch", "SQLAlchemy"),
            description_skill_priorities={
                "required": {"SQLAlchemy": "required skills"},
                "preferred": {},
            },
            employment_type="full_time",
            seniority="senior",
            salary=PublishedSalary(
                Decimal("50.25"), Decimal(65), "EUR", "hour"
            ),
        ),
    )
    assert first_page.next_cursor == cursor
    assert provider.fetch_page(first_page.next_cursor).next_cursor is None
    assert queries == [
        {"count": ["100"]},
        {"count": ["100"], "cursor": [cursor]},
    ]


@pytest.mark.parametrize(
    ("header", "seconds"),
    [
        ("60", 60),
        ("Mon, 21 Dec 2026 12:01:00 GMT", 60),
        (None, None),
        ("bad", None),
    ],
)
def test_rate_limit_exposes_retry_time(
    header: str | None, seconds: int | None
) -> None:
    """Read both forms of Retry-After and handle missing values."""
    now = datetime(2026, 12, 21, 12, tzinfo=UTC)
    provider = JobicyProvider(
        get=lambda _: HttpResponse(429, "text/html", b"<html>", header),
        now=lambda: now,
    )
    with pytest.raises(JobicyRateLimited) as error:
        provider.fetch_page(None)
    assert error.value.retry_at == (
        None if seconds is None else now + timedelta(seconds=seconds)
    )


@pytest.mark.parametrize(
    "response",
    [
        HttpResponse(200, "text/html", b"<html>"),
        HttpResponse(200, "application/json", b"{broken"),
        HttpResponse(200, "application/json", b'{"success":true,"jobs":[]}'),
        HttpResponse(
            200,
            "application/json",
            b'{"success":true,"jobs":[{}],"nextCursor":null,"hasMore":false}',
        ),
    ],
)
def test_rejects_failed_or_malformed_pages(response: HttpResponse) -> None:
    """Reject unusable HTTP responses and incomplete page data."""
    with pytest.raises(JobicyError):
        JobicyProvider(get=lambda _: response).fetch_page(None)


def test_jobicy_preserves_provider_http_status() -> None:
    """Expose the upstream status without returning its body."""
    provider = JobicyProvider(
        get=lambda _: HttpResponse(503, "text/html", b"private response")
    )
    with pytest.raises(ProviderHttpError) as error:
        provider.fetch_page(None)
    assert error.value.status == 503
    assert "private response" not in str(error.value)
