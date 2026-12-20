"""Adapter for the documented Remote OK public JSON feed."""

from collections.abc import Callable
from datetime import UTC, datetime
from urllib.parse import urlsplit

from careersignal.job_metadata import (
    normalize_employment_type,
    normalize_seniority,
)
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


# pylint: disable=too-few-public-methods
class RemoteOKProvider:
    """Fetch job listings from the Remote OK public JSON feed."""

    provider_id = "remote-ok"
    capabilities = ProviderCapabilities(
        paginated=False, requires_credentials=False
    )

    def __init__(
        self, get: Callable[[str], HttpResponse] = request_json
    ) -> None:
        """Configure the transport for the public feed."""
        self._get = get

    def fetch_page(self, cursor: str | None) -> ProviderPage:
        """Fetch a page of Remote OK listings.

        Pagination is not supported, so only an initial fetch is allowed.
        """
        if cursor is not None:
            raise ProviderError("Remote OK does not support pagination")
        response = self._get("https://remoteok.com/api")
        if response.status == 429:
            raise ProviderRateLimited(
                retry_boundary(response.retry_after, datetime.now(UTC))
            )
        data = parse_json(response)
        if not isinstance(data, list):
            raise ProviderError("Invalid Remote OK feed")
        jobs = []
        for index, value in enumerate(data):
            if not isinstance(value, dict):
                raise ProviderError("Invalid Remote OK record")
            if index == 0 and "legal" in value and "id" not in value:
                continue
            identifier = value.get("id")
            title = value.get("position")
            company = value.get("company")
            link = value.get("url")
            location = value.get("location")
            if not (
                isinstance(identifier, str) or type(identifier) is int
            ) or not (
                isinstance(title, str)
                and isinstance(company, str)
                and isinstance(link, str)
            ):
                raise ProviderError("Invalid Remote OK listing")
            address = urlsplit(link)
            if (
                address.scheme != "https"
                or address.netloc.casefold()
                not in {"remoteok.com", "www.remoteok.com", "remoteok.io"}
                or not address.path.startswith(("/remote-jobs/", "/l/"))
            ):
                raise ProviderError("Invalid Remote OK listing URL")
            jobs.append(
                ProviderJob(
                    str(identifier),
                    title,
                    company,
                    link,
                    location=location if isinstance(location, str) else None,
                    work_policy="remote",
                    employment_type=normalize_employment_type(
                        value.get("tags")
                    ),
                    seniority=normalize_seniority(value.get("tags")),
                )
            )
        return ProviderPage(tuple(jobs))
