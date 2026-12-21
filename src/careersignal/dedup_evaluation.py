"""Reproducible baseline evaluation on labeled fictional vacancy pairs."""

from dataclasses import replace

from careersignal.deduplication import (
    RULE_VERSION,
    VacancyEvidence,
    assess_pair,
)

_BASE = VacancyEvidence(
    "fixture-a",
    "101",
    "Platform Engineer",
    "Fictional Labs",
    "Athens",
    employer_id="fictional-labs",
    requisition_id="REQ-21",
)
_OTHER = replace(_BASE, provider_id="fixture-b", external_id="22")
_URL = "https://example.invalid/careers/req-21"
_CASES = (
    (
        "same_listing_update",
        True,
        _BASE,
        replace(_BASE, title="Staff Engineer"),
    ),
    ("shared_requisition", True, _BASE, _OTHER),
    (
        "verified_vacancy_url",
        True,
        replace(_BASE, requisition_id=None, verified_employer_job_url=_URL),
        replace(_OTHER, requisition_id=None, verified_employer_job_url=_URL),
    ),
    (
        "same_job_identity_missing",
        True,
        _BASE,
        replace(_OTHER, requisition_id=None),
    ),
    (
        "different_requisitions",
        False,
        _BASE,
        replace(_OTHER, requisition_id="REQ-22"),
    ),
    (
        "different_locations",
        False,
        _BASE,
        replace(_OTHER, location="Thessaloniki"),
    ),
    (
        "different_employers",
        False,
        _BASE,
        replace(_OTHER, employer_id="other-labs"),
    ),
    (
        "identical_metadata_distinct_jobs",
        False,
        replace(_BASE, requisition_id=None),
        replace(_OTHER, requisition_id=None),
    ),
)


def evaluate_deduplication() -> dict[str, object]:
    """Score only strong match decisions as positive predictions."""
    rows = []
    tp = fp = tn = fn = 0
    for label, same_job, left, right in _CASES:
        assessment = assess_pair(left, right)
        predicted = assessment.decision == "match"
        tp += int(same_job and predicted)
        fp += int(not same_job and predicted)
        tn += int(not same_job and not predicted)
        fn += int(same_job and not predicted)
        rows.append(
            {
                "case": label,
                "same_job": same_job,
                "decision": assessment.decision,
            }
        )
    return {
        "dataset": "fictional-v1",
        "rule_version": RULE_VERSION,
        "true_positive": tp,
        "false_positive": fp,
        "true_negative": tn,
        "false_negative": fn,
        "precision": tp / (tp + fp) if tp + fp else None,
        "recall": tp / (tp + fn) if tp + fn else None,
        "cases": rows,
    }
