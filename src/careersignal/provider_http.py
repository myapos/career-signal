"""Bounded HTTP transport shared by job adapters."""

import asyncio
import json
import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime

import httpx

from careersignal.providers import ProviderError

MAX_RESPONSE_BYTES = 8 * 1024 * 1024


class ProviderHttpError(ProviderError):
    """An unsuccessful HTTP status from a provider."""

    def __init__(self, status: int) -> None:
        """Keep the HTTP status available for safe diagnostics."""
        super().__init__(f"Provider returned HTTP {status}")
        self.status = status


class ProviderTransportError(ProviderError):
    """A transport failure with a non-sensitive diagnostic category."""

    def __init__(self, category: str) -> None:
        """Retain the category without retaining a URL or error message."""
        super().__init__("Provider request failed")
        self.category = category


@dataclass(frozen=True)
class HttpResponse:
    """A bounded HTTP response and the headers used by adapters."""

    status: int
    content_type: str
    body: bytes
    retry_after: str | None = None


# HTTPX's informational request log includes the URL, which may contain a key.
logging.getLogger("httpx").setLevel(logging.WARNING)


def request_json(url: str, data: bytes | None = None) -> HttpResponse:
    """Request JSON with fast address fallback and an overall deadline."""
    try:
        return asyncio.run(_request_json(url, data))
    except (httpx.HTTPError, TimeoutError, OSError) as error:
        if isinstance(error, (httpx.TimeoutException, TimeoutError)):
            category = "timeout"
        elif isinstance(error, (httpx.ConnectError, OSError)):
            category = "connection"
        else:
            category = "http_transport"
        raise ProviderTransportError(category) from None


async def _request_json(url: str, data: bytes | None) -> HttpResponse:
    headers = {
        "Accept": "application/json",
        "Accept-Encoding": "identity",
        "User-Agent": "CareerSignal/0.1",
    }
    if data is not None:
        headers["Content-Type"] = "application/json"
    async with (
        asyncio.timeout(10),
        httpx.AsyncClient(follow_redirects=False) as client,
    ):
        async with client.stream(
            "GET" if data is None else "POST",
            url,
            content=data,
            headers=headers,
        ) as response:
            content_type = response.headers.get("content-type", "")
            body = bytearray()
            if response.status_code == 200:
                encoding = response.headers.get("content-encoding", "identity")
                if encoding.strip().lower() != "identity":
                    raise ProviderError(
                        "Unsupported provider response encoding"
                    )
                async for chunk in response.aiter_raw(chunk_size=65536):
                    body.extend(chunk)
                    if len(body) > MAX_RESPONSE_BYTES:
                        raise ProviderError("Provider response is too large")
            return HttpResponse(
                response.status_code,
                content_type.partition(";")[0].strip().lower(),
                bytes(body),
                response.headers.get("retry-after"),
            )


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
