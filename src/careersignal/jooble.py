"""Optional Greece-scoped Jooble REST API adapter."""

import json
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from urllib.parse import quote, urlsplit

from careersignal.job_metadata import normalize_employment_type
from careersignal.provider_http import (
    HttpResponse,
    parse_json,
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


class JoobleGreeceProvider:
    """Fetch Greece-scoped search results from Jooble."""

    provider_id = "jooble-gr"
    capabilities = ProviderCapabilities(
        paginated=True, requires_credentials=True
    )

    def __init__(
        self,
        key: str,
        keywords: str,
        post: Callable[[str, bytes], HttpResponse] = request_json,
    ) -> None:
        """Configure the Greek API key, search keywords, and transport."""
        if not key.strip() or not keywords.strip():
            raise ValueError("Jooble Greece requires credentials and keywords")
        self._key = key.strip()
        self._keywords = keywords.strip()
        self._post = post

    def fetch_page(self, cursor: str | None) -> ProviderPage:
        """Fetch one result page and calculate the next page cursor."""
        page = int(cursor) if cursor is not None else 1
        url = f"https://gr.jooble.org/api/{quote(self._key, safe='')}"
        page_size = 20
        request = {
            "keywords": self._keywords,
            "location": "Greece",
            "page": page,
            "ResultOnPage": page_size,
        }
        response = self._post(url, json.dumps(request).encode())
        if response.status == 429:
            now = datetime.now(UTC)
            midnight = (now + timedelta(days=1)).replace(
                hour=0, minute=0, second=0, microsecond=0
            )
            raise ProviderRateLimited(
                max(midnight, retry_boundary(response.retry_after, now) or now)
            )
        data = parse_json(response)
        if not isinstance(data, dict):
            raise ProviderError("Invalid Jooble response")
        records, total = data.get("jobs"), data.get("totalCount")
        if (
            not isinstance(records, list)
            or type(total) is not int
            or total < 0
        ):
            raise ProviderError("Invalid Jooble page metadata")
        expected = max(0, min(page_size, total - (page - 1) * page_size))
        if len(records) != expected:
            raise ProviderError("Incomplete Jooble page")
        jobs = []
        for value in records:
            if not isinstance(value, dict):
                raise ProviderError("Invalid Jooble listing")
            identifier, title, company, link = (
                value.get("id"),
                value.get("title"),
                value.get("company"),
                value.get("link"),
            )
            if type(identifier) is not int or not (
                isinstance(title, str)
                and (company is None or isinstance(company, str))
                and isinstance(link, str)
            ):
                raise ProviderError("Invalid Jooble listing")
            address = urlsplit(link)
            if address.scheme != "https" or address.netloc != "gr.jooble.org":
                raise ProviderError("Invalid Jooble Greece listing URL")
            # The canonical job model requires an identified employer.
            if company is None or not company.strip():
                continue
            location = value.get("location")
            jobs.append(
                ProviderJob(
                    str(identifier),
                    title,
                    company,
                    link,
                    location=location if isinstance(location, str) else None,
                    employment_type=normalize_employment_type(
                        value.get("type")
                    ),
                )
            )
        has_more = page * page_size < total
        return ProviderPage(tuple(jobs), str(page + 1) if has_more else None)
