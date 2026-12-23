"""Bounded ingestion independent of CLI and PostgreSQL."""

from dataclasses import dataclass, replace
from time import sleep
from typing import Protocol
from urllib.parse import urlsplit
from uuid import UUID

from careersignal.providers import JobProvider, ProviderJob


@dataclass(frozen=True)
class IngestionResult:
    """Observation count and replay status for a completed run."""

    observations: int
    already_completed: bool = False


class IngestionStore(Protocol):
    """Persistence operations used by the ingestion workflow."""

    def completed_run(self, run_id: UUID, provider_id: str) -> int | None:
        """Return the completed observation count if this run exists."""
        ...

    def save_run(
        self, run_id: UUID, provider_id: str, jobs: tuple[ProviderJob, ...]
    ) -> IngestionResult:
        """Atomically persist all observations for a completed run."""
        ...


class PageLimitReached(ValueError):
    """The provider traversal did not finish within its page budget."""


def ingest(
    provider: JobProvider,
    store: IngestionStore,
    run_id: UUID,
    *,
    max_pages: int = 20,
    page_interval: float = 0,
) -> IngestionResult:
    """Validate and normalize bounded pages before publishing a run."""
    existing_count = store.completed_run(run_id, provider.provider_id)
    if existing_count is not None:
        return IngestionResult(existing_count, already_completed=True)

    jobs = collect_jobs(
        provider, max_pages=max_pages, page_interval=page_interval
    )
    return store.save_run(run_id, provider.provider_id, jobs)


def collect_jobs(
    provider: JobProvider, *, max_pages: int, page_interval: float
) -> tuple[ProviderJob, ...]:
    """Read and normalize a complete bounded traversal without saving it."""
    cursor: str | None = None
    seen_cursors: set[str] = set()
    jobs: dict[str, ProviderJob] = {}
    for _ in range(max_pages):
        if cursor is not None and page_interval > 0:
            sleep(page_interval)
        page = provider.fetch_page(cursor)
        for job in page.jobs:
            title = " ".join(job.title.split())
            company = " ".join(job.company.split())
            url = urlsplit(job.source_url)
            if not (
                job.external_id.strip()
                and title
                and company
                and url.scheme in {"http", "https"}
                and url.hostname
                and url.username is None
            ):
                raise ValueError("Invalid provider observation")
            jobs.setdefault(
                job.external_id,
                replace(
                    job,
                    title=title,
                    company=company,
                    original_title=job.title,
                    original_company=job.company,
                    location=" ".join(job.location.split())
                    if job.location
                    else None,
                    eligibility=(
                        " ".join((job.eligibility or "").split()) or None
                    ),
                ),
            )
        cursor = page.next_cursor
        if cursor is None:
            return tuple(jobs.values())
        if not provider.capabilities.paginated or cursor in seen_cursors:
            raise ValueError("Invalid provider pagination")
        seen_cursors.add(cursor)
    raise PageLimitReached("Provider page limit reached")
