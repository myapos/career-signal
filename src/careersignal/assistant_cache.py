"""Bounded process-local caches for validated assistant decisions."""

import hmac
import json
import secrets
import threading
import time
from dataclasses import dataclass
from typing import TypeVar

from careersignal.llm_gateway import (
    CLOUDFLARE_MODEL,
    CloudflareSettings,
    OpenRouterSettings,
)

CACHE_SECONDS = 900
_CACHE_SIZE = 64


@dataclass(frozen=True)
class TitleCacheEntry:
    """Validated batch-local title selections and their attribution."""

    expires: float
    indices: tuple[int, ...]
    provider: str
    model: str
    fallback_reason: str | None


@dataclass(frozen=True)
class PlanCacheEntry:
    """Validated filter plan and its attribution."""

    expires: float
    filters_json: str
    provider: str
    model: str
    fallback_reason: str | None


title_cache: dict[bytes, TitleCacheEntry] = {}
plan_cache: dict[bytes, PlanCacheEntry] = {}
_lock = threading.Lock()
_secret = secrets.token_bytes(32)
_CacheEntry = TypeVar("_CacheEntry", TitleCacheEntry, PlanCacheEntry)


def expires_at() -> float:
    """Return the expiration time for a newly validated entry."""
    return time.monotonic() + CACHE_SECONDS


def cache_key(
    questions: list[str],
    titles: list[str] | None,
    settings: OpenRouterSettings,
    cloudflare: CloudflareSettings,
) -> bytes:
    """Key a plan or title batch without retaining its raw inputs."""
    data = json.dumps(
        [
            questions,
            titles,
            settings.api_key,
            settings.model,
            settings.cloud_enabled,
            cloudflare.account_id,
            cloudflare.api_token,
            cloudflare.free_plan_confirmed,
            CLOUDFLARE_MODEL,
        ],
        ensure_ascii=True,
        separators=(",", ":"),
    ).encode("ascii")
    return hmac.digest(_secret, data, "sha256")


def get(cache: dict[bytes, _CacheEntry], key: bytes) -> _CacheEntry | None:
    """Return a live entry, removing expired entries on access."""
    with _lock:
        now = time.monotonic()
        for old_key, entry in list(cache.items()):
            if entry.expires <= now:
                del cache[old_key]
        return cache.get(key)


def put(
    cache: dict[bytes, _CacheEntry], key: bytes, entry: _CacheEntry
) -> None:
    """Store an entry, evicting the oldest when the cache is full."""
    with _lock:
        now = time.monotonic()
        for old_key, old_entry in list(cache.items()):
            if old_entry.expires <= now:
                del cache[old_key]
        if key not in cache and len(cache) >= _CACHE_SIZE:
            del cache[next(iter(cache))]
        cache[key] = entry
