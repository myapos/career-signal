"""Bounded HTTP transport shared by job adapters."""

import json
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from careersignal.providers import ProviderError

MAX_RESPONSE_BYTES = 8 * 1024 * 1024


class ProviderHttpError(ProviderError):
    """An unsuccessful HTTP status from a provider."""

    def __init__(self, status: int) -> None:
        """Keep the HTTP status available for safe diagnostics."""
        super().__init__(f"Provider returned HTTP {status}")
        self.status = status


@dataclass(frozen=True)
class HttpResponse:
    """A bounded HTTP response and the headers used by adapters."""

    status: int
    content_type: str
    body: bytes
    retry_after: str | None = None


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(
        self,
        req: Request,
        fp: object,
        code: int,
        msg: str,
        headers: object,
        newurl: str,
    ) -> None:
        return None


def request_json(url: str, data: bytes | None = None) -> HttpResponse:
    """Request JSON with a timeout and without following redirects."""
    headers = {"Accept": "application/json", "User-Agent": "CareerSignal/0.1"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    request = Request(url, data=data, headers=headers)
    try:
        with build_opener(_NoRedirect()).open(request, timeout=10) as response:
            return HttpResponse(
                response.status,
                response.headers.get_content_type(),
                response.read(MAX_RESPONSE_BYTES + 1),
            )
    except HTTPError as error:
        with error:
            return HttpResponse(
                error.code, "", b"", error.headers.get("Retry-After")
            )
    except (URLError, OSError):
        raise ProviderError("Provider request failed") from None


def parse_json(response: HttpResponse) -> object:
    """Validate a successful response and decode its JSON body."""
    if response.status != 200:
        raise ProviderHttpError(response.status)
    if (
        response.content_type != "application/json"
        or len(response.body) > MAX_RESPONSE_BYTES
    ):
        raise ProviderError("Invalid provider response format")
    try:
        return json.loads(response.body)
    except (ValueError, RecursionError):
        raise ProviderError("Invalid provider JSON") from None


def retry_boundary(header: str | None, now: datetime) -> datetime | None:
    """Resolve a Retry-After value to a UTC boundary when valid."""
    if not header:
        return None
    try:
        value = header.strip()
        if value.isascii() and value.isdigit():
            return now + timedelta(seconds=int(value))
        date = parsedate_to_datetime(value)
        if date.tzinfo is None:
            date = date.replace(tzinfo=UTC)
        return max(now, date.astimezone(UTC))
    except (ValueError, TypeError, OverflowError):
        return None
