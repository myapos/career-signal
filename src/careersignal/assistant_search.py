"""Stages for a consented, read-only assistant job search."""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, replace
from typing import Annotated, Literal, Protocol

import httpx
from psycopg import Connection
from pydantic import BaseModel, ConfigDict, Field, field_validator

from careersignal import assistant_cache
from careersignal.llm_gateway import (
    CloudflareSettings,
    OpenRouterSettings,
    ToolResult,
)
from careersignal.read_models import JobFilters

TITLE_LIMIT = 200
_TITLE_BATCH_BYTES = 12_000
Database = Connection[tuple[object, ...]]


class AssistantSearchFilters(BaseModel):
    """Validate the model's untrusted proposed tool arguments."""

    model_config = ConfigDict(extra="forbid", strict=True)
    query: str = Field(default="", max_length=120)
    role_search: bool
    title_terms: list[Annotated[str, Field(min_length=1, max_length=80)]] = (
        Field(default_factory=list, max_length=5)
    )
    skill: str = Field(default="", max_length=80)
    location: str = Field(default="", max_length=120)
    role_family: Literal[
        "",
        "family:ai-ml-engineer",
        "family:data-engineer",
        "family:frontend-engineer",
        "family:platform-engineer",
    ] = ""
    eligibility: str = Field(default="", max_length=120)
    work_policy: Literal["", "remote", "hybrid", "onsite"] = ""
    unsupported: list[Annotated[str, Field(max_length=120)]] = Field(
        default_factory=list, max_length=5
    )

    @field_validator("query", "skill", "location", "eligibility")
    @classmethod
    def valid_filter(cls, value: str) -> str:
        if "\x00" in value:
            raise ValueError("Invalid filter")
        return value.strip()

    @field_validator("title_terms")
    @classmethod
    def valid_title_terms(cls, values: list[str]) -> list[str]:
        if any(not value.strip() or "\x00" in value for value in values):
            raise ValueError("Invalid title alternative")
        return [value.strip() for value in values]

    @field_validator("unsupported")
    @classmethod
    def valid_unsupported(cls, values: list[str]) -> list[str]:
        if any("\x00" in value for value in values):
            raise ValueError("Invalid filter")
        return [value.strip() for value in values if value.strip()]


class AssistantTitleSelection(BaseModel):
    """Validate untrusted model-selected indices for one title batch."""

    model_config = ConfigDict(extra="forbid", strict=True)
    selected: list[int] = Field(max_length=TITLE_LIMIT)


class TitleConsentRequired(Exception):
    """A role search requires separate title-sharing consent."""


class CloudConsentRequired(Exception):
    """Assistant model decisions require explicit cloud consent."""


class InvalidModelResponse(Exception):
    """The model proposed invalid search filters or title selections."""


class TooManyTitles(Exception):
    """The candidate title set exceeds the supported search bound."""


class InvalidCandidateTitle(Exception):
    """A title cannot safely be sent for matching."""


class CandidateTitlesChanged(Exception):
    """The candidate title set changed during matching."""


class Planner(Protocol):
    """Provider gateway needed by the search stages."""

    def __call__(
        self,
        settings: OpenRouterSettings,
        questions: list[str],
        /,
        *,
        client: httpx.Client,
        cloudflare_settings: CloudflareSettings | None = None,
        cloud_approved: bool = False,
        titles: list[str] | None = None,
    ) -> ToolResult: ...


class CandidateTitles(Protocol):
    def __call__(
        self, connection: Database, filters: JobFilters, /, *, limit: int
    ) -> list[str]: ...


class CurrentJobs(Protocol):
    def __call__(
        self,
        connection: Database,
        /,
        *,
        limit: int = 100,
        offset: int = 0,
        search: str = "",
        filters: JobFilters | None = None,
    ) -> list[dict[str, object]]: ...


@dataclass(frozen=True)
class SearchDependencies:
    """Explicit gateway and read-only persistence boundaries."""

    read_database: Callable[[], Iterator[Database]]
    candidate_titles: CandidateTitles
    count_jobs: Callable[[Database, JobFilters], int]
    current_jobs: CurrentJobs
    plan: Planner


@dataclass(frozen=True)
class SearchContext:
    """Inputs shared by the model-backed search stages."""

    questions: list[str]
    cloud_approved: bool
    title_cloud_approved: bool
    settings: OpenRouterSettings
    cloudflare: CloudflareSettings
    client: httpx.Client


@dataclass(frozen=True)
class FilterPlan:
    """Validated filter plan, including cache and model attribution."""

    filters: AssistantSearchFilters
    attribution: assistant_cache.PlanCacheEntry
    cached: bool


def interpret_filters(
    context: SearchContext, dependencies: SearchDependencies
) -> FilterPlan:
    """Obtain, validate, and cache the model's proposed filters."""
    if not context.cloud_approved:
        raise CloudConsentRequired
    key = assistant_cache.cache_key(
        context.questions, None, context.settings, context.cloudflare
    )
    entry = assistant_cache.get(assistant_cache.plan_cache, key)
    cached = entry is not None
    if entry is None:
        plan = dependencies.plan(
            context.settings,
            context.questions,
            client=context.client,
            cloudflare_settings=context.cloudflare,
            cloud_approved=context.cloud_approved,
        )
        filters = AssistantSearchFilters.model_validate_json(plan.arguments)
    else:
        filters = AssistantSearchFilters.model_validate_json(
            entry.filters_json
        )
    if not filters.role_search and (
        filters.title_terms or filters.role_family
    ):
        raise ValueError("Inconsistent role proposal")
    if filters.role_search and not context.title_cloud_approved:
        raise TitleConsentRequired
    if entry is None:
        entry = assistant_cache.PlanCacheEntry(
            expires=assistant_cache.expires_at(),
            filters_json=filters.model_dump_json(),
            provider=plan.provider,
            model=plan.model,
            fallback_reason=plan.fallback_reason,
        )
        assistant_cache.put(assistant_cache.plan_cache, key, entry)
    return FilterPlan(filters, entry, cached)


def find_candidate_titles(
    filters: JobFilters, dependencies: SearchDependencies
) -> list[str]:
    """Read and validate the bounded candidate title set."""
    with contextmanager(dependencies.read_database)() as database:
        titles = dependencies.candidate_titles(
            database, filters, limit=TITLE_LIMIT + 1
        )
    if len(titles) > TITLE_LIMIT:
        raise TooManyTitles
    if any(not title or len(title) > 300 for title in titles):
        raise InvalidCandidateTitle
    return titles


def title_batches(titles: list[str]) -> Iterator[list[str]]:
    """Split titles into bounded, ordered batches."""
    batch: list[str] = []
    size = 0
    for title in titles:
        title_size = len(title.encode("utf-8"))
        if batch and (
            len(batch) == TITLE_LIMIT or size + title_size > _TITLE_BATCH_BYTES
        ):
            yield batch
            batch = []
            size = 0
        batch.append(title)
        size += title_size
    if batch:
        yield batch


def select_titles(
    titles: list[str], context: SearchContext, dependencies: SearchDependencies
) -> tuple[list[str], list[dict[str, str | bool | None]]]:
    """Select and aggregate validated titles across sequential batches."""
    if not context.cloud_approved:
        raise CloudConsentRequired
    if not context.title_cloud_approved:
        raise TitleConsentRequired
    selected_titles: list[str] = []
    models: list[dict[str, str | bool | None]] = []
    for batch in title_batches(titles):
        key = assistant_cache.cache_key(
            context.questions, batch, context.settings, context.cloudflare
        )
        entry = assistant_cache.get(assistant_cache.title_cache, key)
        cached = entry is not None
        if entry is None:
            selection = dependencies.plan(
                context.settings,
                context.questions,
                client=context.client,
                cloudflare_settings=context.cloudflare,
                cloud_approved=context.cloud_approved,
                titles=batch,
            )
            indices = AssistantTitleSelection.model_validate_json(
                selection.arguments
            ).selected
            if len(set(indices)) != len(indices) or any(
                index < 0 or index >= len(batch) for index in indices
            ):
                raise ValueError("Invalid selected title indices")
            entry = assistant_cache.TitleCacheEntry(
                expires=assistant_cache.expires_at(),
                indices=tuple(indices),
                provider=selection.provider,
                model=selection.model,
                fallback_reason=selection.fallback_reason,
            )
            assistant_cache.put(assistant_cache.title_cache, key, entry)
        selected_titles.extend(batch[index] for index in entry.indices)
        models.append(
            {
                "provider": entry.provider,
                "model": entry.model,
                "fallback_reason": entry.fallback_reason,
                "cached": cached,
            }
        )
    return selected_titles, models


def query_current_jobs(
    filters: JobFilters,
    selected_titles: list[str] | None,
    candidate_titles: list[str] | None,
    dependencies: SearchDependencies,
) -> tuple[int, list[dict[str, object]]]:
    """Recheck candidate titles, then count and fetch current jobs."""
    with contextmanager(dependencies.read_database)() as database:
        if candidate_titles is not None:
            current_titles = dependencies.candidate_titles(
                database, filters, limit=TITLE_LIMIT + 1
            )
            if current_titles != candidate_titles:
                raise CandidateTitlesChanged
        applied_filters = replace(filters, selected_titles=selected_titles)
        total = dependencies.count_jobs(database, applied_filters)
        jobs = dependencies.current_jobs(
            database, limit=10, filters=applied_filters
        )
    return total, jobs


def search_jobs(
    context: SearchContext, dependencies: SearchDependencies
) -> dict[str, object]:
    """Run the search stages in order and return the API result."""
    try:
        plan = interpret_filters(context, dependencies)
        filters = plan.filters
        job_filters = JobFilters(
            company_query=filters.query,
            skill=filters.skill,
            location=filters.location,
            eligibility=filters.eligibility,
            work_policy=filters.work_policy,
        )
        titles: list[str] | None = None
        selected_titles: list[str] | None = None
        role_matching: dict[str, object] | None = None
        if filters.role_search:
            titles = find_candidate_titles(job_filters, dependencies)
            selected_titles, models = select_titles(
                titles, context, dependencies
            )
            role_matching = {
                "candidate_count": len(titles),
                "selected_titles": selected_titles,
                "models": models,
            }
    except ValueError as error:
        raise InvalidModelResponse from error
    total, jobs = query_current_jobs(
        job_filters, selected_titles, titles, dependencies
    )
    return {
        "filters": filters.model_dump(),
        "role_matching": role_matching,
        "jobs": jobs,
        "total": total,
        "provider": plan.attribution.provider,
        "model": plan.attribution.model,
        "fallback_reason": plan.attribution.fallback_reason,
        "planning_cached": plan.cached,
    }
