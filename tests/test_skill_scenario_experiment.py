"""Synthetic-only tests for the gated scenario experiment."""

from dataclasses import replace
from datetime import date

import pytest

from careersignal.skill_scenario_experiment import (
    Cohort,
    ProviderRun,
    Snapshot,
    evaluate_scenarios,
)

_COHORT = Cohort(
    comparison_id="fictional-profile-and-filters-v1",
    geography="fictional-region",
    role_family="fictional-engineer",
    skill_maturity="established",
    matching_version="matching-v1",
    taxonomy_version="taxonomy-v1",
)
_PROVIDER = ProviderRun("fictional", "run-1", "healthy", True)


def _snapshot(day: date, increment: int) -> Snapshot:
    return Snapshot(
        snapshot_id=day.isoformat(),
        observed_on=day,
        cohort=_COHORT,
        providers=(_PROVIDER,),
        total_jobs=100,
        baseline_matches=30,
        counterfactual_matches=30 + increment,
    )


def test_backtests_are_horizon_specific_and_use_only_observed_errors() -> None:
    snapshots = tuple(
        _snapshot(date.fromisoformat(day), increment)
        for day, increment in (
            ("2020-01-01", 10),
            ("2020-07-01", 20),
            ("2021-01-01", 14),
            ("2021-07-01", 18),
            ("2022-01-01", 11),
            ("2022-07-01", 24),
            ("2023-01-01", 16),
        )
    )
    experiment = evaluate_scenarios(snapshots, as_of=date(2023, 1, 1))
    one, two = experiment.evaluations

    assert experiment.publication == "unavailable"
    assert [one.horizon_years, two.horizon_years] == [1, 2]
    assert one.cases[0].scenario is None
    assert one.cases[1].scenario is None
    assert one.cases[2].scenario is not None
    assert one.cases[2].scenario.error_snapshot_pairs == (
        ("2020-01-01", "2021-01-01"),
    )
    assert one.mean_absolute_error == 4.0
    assert one.interval_cases == 3
    assert one.interval_coverage == 0
    assert one.scenario is not None
    assert (one.scenario.low, one.scenario.base, one.scenario.high) == (
        13,
        16,
        22,
    )
    assert two.scenario is not None
    assert (two.scenario.low, two.scenario.base, two.scenario.high) == (
        16,
        16,
        20,
    )
    assert two.cases[-1].scenario is None


def test_as_of_excludes_future_data_and_missing_history_has_no_range() -> None:
    snapshots = (
        _snapshot(date(2020, 1, 1), 4),
        _snapshot(date(2021, 1, 1), 1),
        _snapshot(date(2022, 1, 1), 8),
    )
    result = evaluate_scenarios(snapshots, as_of=date(2021, 1, 1))
    one, two = result.evaluations
    assert result.snapshot_ids == ("2020-01-01", "2021-01-01")
    assert one.scenario is not None
    assert (one.scenario.low, one.scenario.base, one.scenario.high) == (
        0,
        1,
        1,
    )
    assert one.interval_coverage is None
    assert two.cases == ()
    assert two.scenario is None
    assert two.mean_absolute_error is None


def test_interval_coverage_counts_only_evaluable_outcomes() -> None:
    snapshots = (
        _snapshot(date(2020, 1, 1), 10),
        _snapshot(date(2021, 1, 1), 12),
        _snapshot(date(2022, 1, 1), 13),
    )
    one = evaluate_scenarios(snapshots, as_of=date(2022, 1, 1)).evaluations[0]
    assert len(one.cases) == 2
    assert one.interval_cases == 1
    assert one.interval_coverage == 1


def test_incompatible_coverage_or_versions_are_rejected() -> None:
    first = _snapshot(date(2020, 1, 1), 5)
    second = _snapshot(date(2021, 1, 1), 6)
    with pytest.raises(ValueError, match="same provider set"):
        evaluate_scenarios(
            (
                first,
                replace(
                    second, providers=(replace(_PROVIDER, provider_id="b"),)
                ),
            ),
            as_of=date(2021, 1, 1),
        )
    with pytest.raises(ValueError, match="same cohort"):
        evaluate_scenarios(
            (
                first,
                replace(
                    second,
                    cohort=replace(_COHORT, taxonomy_version="taxonomy-v2"),
                ),
            ),
            as_of=date(2021, 1, 1),
        )
    with pytest.raises(ValueError, match="unhealthy or not permitted"):
        replace(_PROVIDER, status="degraded")
    with pytest.raises(ValueError, match="unhealthy or not permitted"):
        replace(_PROVIDER, retention_permitted=False)


def test_invalid_or_duplicate_snapshot_data_is_not_silently_accepted() -> None:
    first = _snapshot(date(2020, 1, 1), 5)
    with pytest.raises(ValueError, match="counterfactual"):
        replace(first, counterfactual_matches=29)
    with pytest.raises(ValueError, match="exceed"):
        replace(first, counterfactual_matches=101)
    with pytest.raises(ValueError, match="integers"):
        replace(first, total_jobs=True)
    with pytest.raises(ValueError, match="identifiers must be unique"):
        evaluate_scenarios((first, first), as_of=date(2021, 1, 1))
    with pytest.raises(ValueError, match="one snapshot per date"):
        evaluate_scenarios(
            (first, replace(first, snapshot_id="another")),
            as_of=date(2021, 1, 1),
        )
    with pytest.raises(ValueError, match="no snapshots"):
        evaluate_scenarios((first,), as_of=date(2019, 1, 1))


def test_leap_day_uses_february_28_for_non_leap_anniversaries() -> None:
    result = evaluate_scenarios(
        (
            _snapshot(date(2020, 2, 29), 3),
            _snapshot(date(2021, 2, 28), 4),
        ),
        as_of=date(2021, 2, 28),
    )
    assert result.evaluations[0].cases[0].actual == 4
    assert result.evaluations[0].scenario is not None
    assert result.evaluations[0].scenario.target_on == date(2022, 2, 28)
