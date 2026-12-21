"""Labeled fictional cases for the conservative pairwise rules."""

from dataclasses import replace

import pytest

from careersignal.dedup_evaluation import evaluate_deduplication
from careersignal.deduplication import (
    VacancyEvidence,
    assess_pair,
)

_BASE = VacancyEvidence(
    "source-a",
    "101",
    "Platform Engineer",
    "Fictional Labs",
    "Athens",
    employer_id="fictional-labs",
    requisition_id="REQ-21",
)


@pytest.mark.parametrize(
    ("other", "expected", "reason"),
    [
        (
            replace(_BASE, title="Staff Platform Engineer"),
            "match",
            "same_provider_listing_id",
        ),
        (
            replace(_BASE, provider_id="source-b", external_id="22"),
            "match",
            "same_employer_requisition",
        ),
        (
            replace(_BASE, provider_id="source-b", requisition_id=None),
            "review",
            "same_title_company_location",
        ),
        (
            replace(_BASE, provider_id="source-b", requisition_id="REQ-22"),
            "distinct",
            "different_employer_requisitions",
        ),
        (
            replace(_BASE, provider_id="source-b", location="Thessaloniki"),
            "distinct",
            "different_locations",
        ),
        (
            replace(
                _BASE, provider_id="source-b", employer_id="other-employer"
            ),
            "distinct",
            "different_verified_employers",
        ),
    ],
)
def test_labeled_vacancy_pairs(
    other: VacancyEvidence, expected: str, reason: str
) -> None:
    """Verify strong identity, ambiguity, and explicit conflicts."""
    assessment = assess_pair(_BASE, other)
    assert assessment.decision == expected
    assert reason in assessment.evidence + assessment.vetoes
    assert assessment == assess_pair(other, _BASE)


def test_verified_employer_url_can_match_across_providers() -> None:
    """Merge a pair when both observations share a verified vacancy URL."""
    url = "https://example.invalid/careers/req-21"
    left = replace(_BASE, verified_employer_job_url=url, requisition_id=None)
    right = replace(left, provider_id="source-b", external_id="22")
    assert assess_pair(left, right).decision == "match"


def test_fictional_baseline_scores_only_strong_matches() -> None:
    """Keep ambiguous pairs out of positive predictions."""
    report = evaluate_deduplication()
    assert report["true_positive"] == 3
    assert report["false_positive"] == 0
    assert report["true_negative"] == 4
    assert report["false_negative"] == 1
    assert report["precision"] == 1.0
    assert report["recall"] == 0.75
