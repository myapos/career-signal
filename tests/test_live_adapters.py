"""Fixture-based contract tests for Remote OK and Jooble Greece."""

import json

import pytest

from careersignal.jooble import JoobleGreeceProvider
from careersignal.provider_http import HttpResponse
from careersignal.providers import ProviderError
from careersignal.remote_ok import RemoteOKProvider


def test_remote_ok_keeps_original_links_and_skips_feed_notice() -> None:
    """Skip the feed notice and retain the original Remote OK URL."""
    link = "https://remoteOK.com/remote-jobs/123-fictional"
    payload = [
        {"legal": "Fictional feed notice"},
        {
            "id": "123",
            "position": "Engineer",
            "company": "Fictional",
            "url": link,
            "location": "Europe",
        },
    ]
    provider = RemoteOKProvider(
        get=lambda _: HttpResponse(
            200, "application/json", json.dumps(payload).encode()
        )
    )
    page = provider.fetch_page(None)
    assert len(page.jobs) == 1
    assert page.jobs[0].source_url == link
    assert page.jobs[0].work_policy == "remote"
    assert page.next_cursor is None


def test_jooble_uses_greek_endpoint_and_search_and_follows_pages() -> None:
    """Verify the Greek Jooble endpoint, search request, and pagination."""
    calls: list[int] = []

    def post(url: str, data: bytes) -> HttpResponse:
        assert url == "https://gr.jooble.org/api/fictional%2Fkey"
        request = json.loads(data)
        assert request["location"] == "Greece"
        assert request["keywords"] == "engineer"
        calls.append(request["page"])
        ids = range(1, 21) if request["page"] == 1 else [21]
        jobs = [
            {
                "id": identifier,
                "title": "Engineer",
                "company": None if identifier == 1 else "Fictional",
                "link": f"https://gr.jooble.org/jdp/{identifier}",
                "location": "Athens",
                "snippet": "Fictional text",
            }
            for identifier in ids
        ]
        return HttpResponse(
            200,
            "application/json",
            json.dumps({"jobs": jobs, "totalCount": 21}).encode(),
        )

    provider = JoobleGreeceProvider("fictional/key", "engineer", post=post)
    first = provider.fetch_page(None)
    assert len(first.jobs) == 19
    assert first.next_cursor == "2"
    second = provider.fetch_page(first.next_cursor)
    assert second.next_cursor is None
    assert second.jobs[0].location == "Athens"
    assert second.jobs[0].work_policy == "unknown"
    assert calls == [1, 2]


def test_jooble_http_error_does_not_expose_key_or_body() -> None:
    """Verify HTTP errors do not expose provider credentials or response
    bodies.
    """
    provider = JoobleGreeceProvider(
        "fictional-key",
        "engineer",
        post=lambda *_: HttpResponse(
            403, "application/json", b"fictional-key"
        ),
    )
    with pytest.raises(ProviderError, match="^Provider returned HTTP 403$"):
        provider.fetch_page(None)


def test_jooble_rejects_truncated_final_page() -> None:
    """Reject an incomplete final page before replacing a good snapshot."""

    def post(url: str, data: bytes) -> HttpResponse:
        return HttpResponse(
            200, "application/json", b'{"jobs": [], "totalCount": 21}'
        )

    provider = JoobleGreeceProvider("fictional", "engineer", post=post)
    with pytest.raises(ProviderError, match="Incomplete Jooble page"):
        provider.fetch_page("2")
