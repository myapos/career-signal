"""Provider contract and deterministic fixture adapter."""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from careersignal.job_metadata import PublishedSalary


@dataclass(frozen=True)
class ProviderCapabilities:
    """Describe the capabilities supported by a job provider."""

    paginated: bool
    requires_credentials: bool


@dataclass(frozen=True)
class ProviderJob:
    """A normalized job record returned by a provider."""

    # Providers can expose optional original-title and company metadata.
    # pylint: disable=too-many-instance-attributes
    external_id: str
    title: str
    company: str
    source_url: str
    location: str | None = None
    work_policy: str = "unknown"
    original_title: str | None = None
    original_company: str | None = None
    employment_type: str | None = None
    seniority: str | None = None
    salary: PublishedSalary | None = None
    eligibility: str | None = None
    description_skills: tuple[str, ...] | None = None
    description_skill_priorities: dict[str, dict[str, str]] | None = None


class ProviderError(RuntimeError):
    """A provider fetch could not be completed."""


class ProviderRateLimited(ProviderError):
    """The provider rejected a request because its rate limit was reached."""

    def __init__(self, retry_at: datetime | None) -> None:
        """Carry the earliest known retry time, if supplied."""
        super().__init__("Provider rate limit reached")
        self.retry_at = retry_at


@dataclass(frozen=True)
class ProviderPage:
    """A page of provider jobs and its optional pagination cursor."""

    jobs: tuple[ProviderJob, ...]
    next_cursor: str | None = None


class JobProvider(Protocol):
    """Capability and paging contract shared by job adapters."""

    @property
    def provider_id(self) -> str:
        """Return the stable provider identifier."""
        ...

    @property
    def capabilities(self) -> ProviderCapabilities:
        """Describe how the adapter fetches job pages."""
        ...

    def fetch_page(self, cursor: str | None) -> ProviderPage:
        """Fetch one page for the supplied cursor."""
        ...


class FictionalProvider:
    """Deterministic fixture provider for local development and tests."""

    # pylint: disable=too-few-public-methods
    provider_id = "fictional"
    capabilities = ProviderCapabilities(
        paginated=True, requires_credentials=False
    )

    def fetch_page(self, cursor: str | None) -> ProviderPage:
        """Fetch one page for the supplied cursor."""
        if cursor is None:
            return ProviderPage(
                (
                    ProviderJob(
                        "demo-platform",
                        "  Platform   Engineer ",
                        "Example Observatory",
                        "https://example.invalid/jobs/platform",
                    ),
                ),
                next_cursor="second",
            )
        if cursor == "second":
            return ProviderPage(
                (
                    ProviderJob(
                        "demo-data",
                        "Data Engineer",
                        "Example Observatory",
                        "https://example.invalid/jobs/data",
                    ),
                )
            )
        raise ValueError("Unknown fictional provider cursor")
