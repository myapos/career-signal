"""Verify optional job fields keep uncertainty visible."""

import pytest

from careersignal.job_metadata import (
    normalize_employment_type,
    normalize_published_salary,
    normalize_seniority,
)


def test_ambiguous_labels_remain_unknown() -> None:
    """Keep unknown labels and conflicting values out of normalized fields."""
    assert normalize_employment_type(["Full Time", "full-time"]) == "full_time"
    assert normalize_employment_type(["Part-Time", "Full-Time"]) is None
    assert normalize_seniority(["Python", "Senior"]) == "senior"
    assert normalize_seniority(["Senior", "Junior"]) is None


@pytest.mark.parametrize(
    ("lower", "upper", "currency", "period"),
    [
        (50, 80, None, "hourly"),
        (50, 80, "EUR", None),
        (80, 50, "EUR", "hourly"),
        (0, 0, "USD", "yearly"),
        (True, float("inf"), "EUR", "monthly"),
    ],
)
def test_invalid_or_incomparable_salary_is_unknown(
    lower: object, upper: object, currency: object, period: object
) -> None:
    """Reject inverted, invalid, or unitless compensation ranges."""
    assert normalize_published_salary(lower, upper, currency, period) is None
