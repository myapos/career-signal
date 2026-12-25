"""Tests for the shared provider HTTP transport."""

from unittest.mock import patch

import httpx
import pytest

from careersignal.provider_http import ProviderTransportError, request_json
from careersignal.providers import ProviderError


def test_provider_transport_preserves_rate_limit_headers() -> None:
    """Return HTTP 429 and its retry deadline without reading the body."""
    client = httpx.AsyncClient(
        transport=httpx.MockTransport(
            lambda request: httpx.Response(429, headers={"Retry-After": "30"})
        )
    )
    with patch(
        "careersignal.provider_http.httpx.AsyncClient", return_value=client
    ):
        result = request_json("https://example.invalid/jobs")

    assert result.status == 429
    assert result.retry_after == "30"
    assert result.body == b""


def test_provider_transport_rejects_oversized_responses() -> None:
    """Enforce the response limit while streaming."""
    client = httpx.AsyncClient(
        transport=httpx.MockTransport(
            lambda request: httpx.Response(
                200, stream=httpx.ByteStream(b"too large")
            )
        )
    )
    with (
        patch(
            "careersignal.provider_http.httpx.AsyncClient", return_value=client
        ),
        patch("careersignal.provider_http.MAX_RESPONSE_BYTES", 4),
        pytest.raises(ProviderError, match="too large"),
    ):
        request_json("https://example.invalid/jobs")


def test_provider_transport_rejects_encoded_success_body() -> None:
    """Request identity encoding and reject unexpected compressed bodies."""

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["accept-encoding"] == "identity"
        return httpx.Response(200, headers={"Content-Encoding": "gzip"})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    with (
        patch(
            "careersignal.provider_http.httpx.AsyncClient", return_value=client
        ),
        pytest.raises(ProviderError, match="Unsupported.*encoding"),
    ):
        request_json("https://example.invalid/jobs")


def test_provider_transport_categorizes_timeout_without_request_details() -> (
    None
):
    """Keep useful transport context without retaining the request URL."""

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("secret request details", request=request)

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    with (
        patch(
            "careersignal.provider_http.httpx.AsyncClient", return_value=client
        ),
        pytest.raises(ProviderTransportError) as caught,
    ):
        request_json("https://example.invalid/secret-key")

    assert caught.value.category == "timeout"
    assert "secret" not in str(caught.value)
