"""Jobicy public API adapter."""

import json
from collections.abc import Callable
from datetime import UTC, datetime
from decimal import Decimal
from urllib.parse import urlencode, urlsplit

from careersignal.job_metadata import (
    normalize_employment_type,
    normalize_published_salary,
    normalize_seniority,
)
from careersignal.provider_http import (
    MAX_RESPONSE_BYTES,
    HttpResponse,
    ProviderHttpError,
    request_json,
    retry_boundary,
)
from careersignal.providers import (
    ProviderCapabilities,
    ProviderError,
    ProviderJob,
    ProviderPage,
    ProviderRateLimited,
)
from careersignal.skill_evidence import extract_description_evidence

_ENDPOINT = "https://jobicy.com/api/jobs"


class JobicyError(ProviderError):
    """The provider request or response could not be used."""


class JobicyRateLimited(ProviderRateLimited, JobicyError):
    """Jobicy asked the caller to wait before retrying."""


def _parse_job(value: object) -> ProviderJob:
    if not isinstance(value, dict):
        raise JobicyError("Invalid Jobicy listing")

    identifier = value.get("id")
    title = value.get("jobTitle")
    company = value.get("companyName")
    link = value.get("url")
    if (
        type(identifier) is not int
        or identifier <= 0
        or not isinstance(title, str)
        or not title.strip()
        or not isinstance(company, str)
        or not company.strip()
        or not isinstance(link, str)
    ):
        raise JobicyError("Invalid Jobicy listing")
    try:
        url = urlsplit(link)
        if (
            url.scheme != "https"
            or url.netloc not in {"jobicy.com", "www.jobicy.com"}
            or not url.path.startswith("/jobs/")
        ):
            raise JobicyError("Invalid Jobicy listing link")
    except ValueError:
        raise JobicyError("Invalid Jobicy listing link") from None
    eligibility = value.get("jobGeo")
    evidence = extract_description_evidence(value.get("jobDescription"))
    return ProviderJob(
        str(identifier),
        title,
        company,
        link,
        eligibility=eligibility if isinstance(eligibility, str) else None,
        work_policy="remote",
        description_skills=evidence.skills if evidence else None,
        description_skill_priorities=(
            {"required": evidence.required, "preferred": evidence.preferred}
            if evidence and (evidence.required or evidence.preferred)
            else None
        ),
        employment_type=normalize_employment_type(value.get("jobType")),
        seniority=normalize_seniority(value.get("jobLevel")),
        salary=normalize_published_salary(
            value.get("salaryMin"),
            value.get("salaryMax"),
            value.get("salaryCurrency"),
            value.get("salaryPeriod"),
        ),
    )


class JobicyProvider:  # pylint: disable=too-few-public-methods
    """Fetch paginated job listings from the Jobicy public API."""

    provider_id = "jobicy"
    capabilities = ProviderCapabilities(
        paginated=True, requires_credentials=False
    )

    def __init__(
        self,
        *,
        get: Callable[[str], HttpResponse] = request_json,
        now: Callable[[], datetime] = lambda: datetime.now(UTC),
        tag: str | None = None,
    ) -> None:
        """Configure the public feed, optional tag, transport, and clock."""
        self._get = get
        self._now = now
        self._tag = tag

    def fetch_page(self, cursor: str | None) -> ProviderPage:
        """Fetch one page of Jobicy listings, optionally from a cursor."""
        params = {"count": "100"}
        if self._tag:
            params["tag"] = self._tag
        if cursor is not None:
            params["cursor"] = cursor
        response = self._get(f"{_ENDPOINT}?{urlencode(params)}")
        if response.status == 429:
            raise JobicyRateLimited(
                retry_boundary(response.retry_after, self._now())
            )
        if response.status != 200:
            raise ProviderHttpError(response.status)
        if (
            response.content_type != "application/json"
            or len(response.body) > MAX_RESPONSE_BYTES
        ):
            raise JobicyError("Invalid Jobicy response format")
        try:
            payload = json.loads(response.body, parse_float=Decimal)
        except (ValueError, RecursionError):
            raise JobicyError("Invalid Jobicy JSON response") from None

        if not isinstance(payload, dict) or payload.get("success") is not True:
            raise JobicyError("Invalid Jobicy response")
        jobs = payload.get("jobs")
        next_cursor = payload.get("nextCursor")
        if (
            not isinstance(jobs, list)
            or "nextCursor" not in payload
            or (
                next_cursor is not None
                and (not isinstance(next_cursor, str) or not next_cursor)
            )
            or payload.get("hasMore") is not (next_cursor is not None)
        ):
            raise JobicyError("Invalid Jobicy page")
        return ProviderPage(
            tuple(_parse_job(job) for job in jobs), next_cursor
        )
