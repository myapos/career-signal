"""Compare job observations using conservative, versioned rules."""

from dataclasses import dataclass
from typing import Literal
from unicodedata import normalize

RULE_VERSION = "deterministic-v1"

Decision = Literal["match", "review", "distinct"]


@dataclass(frozen=True)
class VacancyEvidence:
    """Source identity and optional independently verified vacancy facts."""

    provider_id: str
    external_id: str
    title: str
    company: str
    location: str | None = None
    employer_id: str | None = None
    requisition_id: str | None = None
    verified_employer_job_url: str | None = None


@dataclass(frozen=True)
class DuplicateAssessment:
    """A pairwise decision with evidence and vetoes for later audit."""

    decision: Decision
    evidence: tuple[str, ...]
    vetoes: tuple[str, ...]
    rule_version: str = RULE_VERSION


def _label(value: str) -> str:
    return " ".join(normalize("NFKC", value).casefold().split())


def _fingerprint(job: VacancyEvidence) -> tuple[str, str, str] | None:
    labels = (
        _label(job.title),
        _label(job.company),
        _label(job.location or ""),
    )
    return labels if all(labels) else None


def assess_pair(
    left: VacancyEvidence, right: VacancyEvidence
) -> DuplicateAssessment:
    """Return a match only when strong identity agrees and no veto applies."""
    evidence: list[str] = []
    vetoes: list[str] = []
    same_employer = (
        bool(left.employer_id) and left.employer_id == right.employer_id
    )

    if (
        left.provider_id
        and left.external_id
        and (left.provider_id, left.external_id)
        == (right.provider_id, right.external_id)
    ):
        evidence.append("same_provider_listing_id")
    if same_employer and left.requisition_id and right.requisition_id:
        if left.requisition_id == right.requisition_id:
            evidence.append("same_employer_requisition")
        else:
            vetoes.append("different_employer_requisitions")
    if (
        left.verified_employer_job_url
        and left.verified_employer_job_url == right.verified_employer_job_url
    ):
        evidence.append("same_verified_employer_job_url")
    if left.employer_id and right.employer_id and not same_employer:
        vetoes.append("different_verified_employers")
    left_location, right_location = (
        _label(left.location or ""),
        _label(right.location or ""),
    )
    if left_location and right_location and left_location != right_location:
        vetoes.append("different_locations")

    strong_match = bool(evidence)
    fingerprint = _fingerprint(left)
    if fingerprint is not None and fingerprint == _fingerprint(right):
        evidence.append("same_title_company_location")

    decision: Decision = "distinct"
    if evidence and not vetoes:
        decision = "match" if strong_match else "review"
    return DuplicateAssessment(decision, tuple(evidence), tuple(vetoes))
