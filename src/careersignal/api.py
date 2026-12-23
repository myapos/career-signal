"""Local market API with optional operator-controlled refresh."""

import asyncio
import logging
import os
import re
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager, suppress
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID, uuid4

import psycopg
from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from psycopg import Connection

from careersignal.data_quality import quality_report
from careersignal.provider_status import ATTRIBUTION, provider_status
from careersignal.read_models import (
    SALARY_SAMPLE_MINIMUM,
    JobFilters,
    count_current_jobs,
    current_jobs,
    eligibility_options,
    job_detail,
    market_breakdowns,
    market_salary_groups,
    market_skill_relationships,
)
from careersignal.refresh import RefreshCoordinator, RefreshRun


async def scheduled_refresh(
    coordinator: RefreshCoordinator,
    interval: int,
) -> None:
    """Start a batch each interval and skip ticks while a batch is active."""
    while True:
        await asyncio.sleep(interval)
        coordinator.start(uuid4())


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    """Start local refresh state and stop scheduling on shutdown."""
    url = os.getenv("CAREERSIGNAL_DATABASE_URL")
    keywords = os.getenv("CAREERSIGNAL_JOOBLE_KEYWORDS", "FastAPI")
    interval = (
        int(os.getenv("CAREERSIGNAL_REFRESH_INTERVAL_SECONDS", "0"))
        if url
        else 0
    )
    if interval < 0:
        raise ValueError("Refresh interval must be zero or positive")
    coordinator = RefreshCoordinator(url, keywords) if url else None
    application.state.refresh = coordinator
    scheduler = (
        asyncio.create_task(scheduled_refresh(coordinator, interval))
        if coordinator and interval
        else None
    )
    try:
        yield
    finally:
        if scheduler:
            scheduler.cancel()
            with suppress(asyncio.CancelledError):
                await scheduler
        if coordinator:
            await asyncio.to_thread(coordinator.close)


app = FastAPI(title="CareerSignal", lifespan=lifespan)
logger = logging.getLogger("uvicorn.error")
Database = Connection[tuple[object, ...]]


def read_database() -> Iterator[Database]:
    """Open one read-only database transaction for a request."""
    url = os.getenv("CAREERSIGNAL_DATABASE_URL")
    if not url:
        raise HTTPException(503, "Database configuration is missing")
    try:
        with psycopg.connect(url, connect_timeout=3) as connection:
            connection.execute(
                "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY"
            )
            connection.execute("SET LOCAL statement_timeout = '5s'")
            yield connection
    except psycopg.Error as error:
        logger.warning(
            "Database read failed (sqlstate=%s)",
            error.sqlstate or "unavailable",
        )
        detail = "Database read unavailable"
        if error.sqlstate in {"42P01", "42703"}:
            detail = "Database schema is outdated. Apply the local migrations."
        elif error.sqlstate == "42501":
            detail = "Database role is missing read access."
        raise HTTPException(503, detail) from None


ReadDatabase = Annotated[Database, Depends(read_database)]


@app.get("/api/v1/jobs")
def jobs(
    database: ReadDatabase,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0, le=2**31 - 1)] = 0,
    q: Annotated[str, Query(max_length=120)] = "",
    company: str = "",
    role: str = "",
    role_family: str = "",
    skill: Annotated[str, Query(max_length=80)] = "",
    skill_with: Annotated[str, Query(max_length=80)] = "",
    provider: Annotated[str, Query(max_length=80)] = "",
    location: Annotated[str, Query(max_length=120)] = "",
    eligibility: str = "",
    work_policy: Literal["", "remote", "hybrid", "onsite", "unknown"] = "",
    seniority: Annotated[str, Query(max_length=80)] = "",
    employment_type: Annotated[str, Query(max_length=80)] = "",
    observed_within_days: Annotated[int | None, Query(ge=1, le=365)] = None,
    salary_minimum: Annotated[
        Decimal | None, Query(gt=0, max_digits=16, decimal_places=2)
    ] = None,
    salary_currency: Annotated[str, Query(pattern=r"^([A-Za-z]{3})?$")] = "",
    salary_period: Literal["", "hour", "day", "week", "month", "year"] = "",
) -> dict[str, object]:
    """List current canonical jobs with bounded pagination."""
    if any(
        "\x00" in value
        for value in (
            q,
            company,
            role,
            role_family,
            skill,
            skill_with,
            provider,
            location,
            eligibility,
            seniority,
            employment_type,
        )
    ):
        raise HTTPException(
            422, "Job filters must not contain null characters"
        )
    if bool(salary_currency) != bool(salary_period) or (
        salary_minimum is not None and not salary_currency
    ):
        raise HTTPException(
            422, "Set currency and pay period when filtering published pay."
        )
    search = q.strip()
    # A Greek keyboard can produce ΑΙ in an otherwise Latin keyword query.
    if re.search(r"[A-Za-z]", search):
        search = re.sub(r"(?<!\w)[Αα][Ιι](?!\w)", "AI", search)
    filters = JobFilters(
        search=search,
        company=company.strip(),
        role=role.strip(),
        role_family=role_family.strip(),
        skill=skill.strip(),
        skill_with=skill_with.strip(),
        provider=provider.strip(),
        location=location.strip(),
        eligibility=eligibility.strip(),
        work_policy=work_policy,
        seniority=seniority.strip().lower(),
        employment_type=employment_type.strip().lower(),
        observed_within_days=observed_within_days,
        salary_minimum=salary_minimum,
        salary_currency=salary_currency.upper(),
        salary_period=salary_period,
    )
    total = count_current_jobs(database, filters)
    rows = current_jobs(database, limit=limit, offset=offset, filters=filters)
    return {
        "jobs": rows,
        "total": total,
        "next_offset": offset + limit if offset + limit < total else None,
    }


@app.get("/api/v1/jobs/{job_id}")
def job(job_id: UUID, database: ReadDatabase) -> dict[str, object]:
    """Return the job and its stored source evidence."""
    try:
        return job_detail(database, job_id)
    except ValueError:
        raise HTTPException(404, "Canonical job not found") from None


@app.get("/api/v1/providers")
def providers(database: ReadDatabase) -> list[dict[str, object]]:
    """Show provider health, exclusions, retry times, and attribution."""
    return provider_status(database)


@app.get("/api/v1/market/summary")
def market_summary(database: ReadDatabase) -> dict[str, object]:
    """Show deterministic counts, coverage, freshness, and missing fields."""
    return {
        **quality_report(database),
        "breakdowns": market_breakdowns(database),
        "skill_relationships": market_skill_relationships(database),
        "salary": {
            "minimum_sample": SALARY_SAMPLE_MINIMUM,
            "groups": market_salary_groups(database),
        },
        "eligibility_options": eligibility_options(database),
    }


def local_refresh(request: Request) -> RefreshCoordinator:
    """Expose the operator controls only through the local host."""
    hosts = {"localhost", "127.0.0.1", "::1"}
    if (
        request.url.hostname not in hosts
        or not request.client
        or request.client.host not in hosts
    ):
        raise HTTPException(403, "Refresh is available on localhost only.")
    coordinator: RefreshCoordinator | None = getattr(
        request.app.state, "refresh", None
    )
    if coordinator is None:
        raise HTTPException(503, "Database configuration is missing.")
    return coordinator


LocalRefresh = Annotated[RefreshCoordinator, Depends(local_refresh)]


@app.get("/api/v1/refresh")
def refresh_status(coordinator: LocalRefresh) -> dict[str, object]:
    """Return the latest refresh progress."""
    return {"run": coordinator.latest()}


@app.post("/api/v1/refresh", status_code=202)
def start_refresh(
    coordinator: LocalRefresh,
    idempotency_key: Annotated[UUID, Header()],
    dry_run: bool = False,
    first_run: bool = False,
) -> RefreshRun | dict[str, object]:
    """Queue an explicit refresh or preview its scope without provider I/O."""
    if dry_run:
        return {"dry_run": True, "providers": list(ATTRIBUTION)}
    run = coordinator.start(idempotency_key, first_run=first_run)
    if run is None:
        raise HTTPException(409, "A refresh is already running.")
    return run
