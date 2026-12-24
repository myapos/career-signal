"""Offline, non-publishable skill-opportunity forecast experiment."""

from dataclasses import dataclass
from datetime import date
from typing import Literal

MODEL_VERSION = "increment-persistence-v1"
HORIZONS = (1, 2)


@dataclass(frozen=True)
class Cohort:
    """Caller-supplied identity for an otherwise identical comparison."""

    comparison_id: str
    geography: str
    role_family: str
    skill_maturity: str
    matching_version: str
    taxonomy_version: str

    def __post_init__(self) -> None:
        if not all(
            value.strip()
            for value in (
                self.comparison_id,
                self.geography,
                self.role_family,
                self.skill_maturity,
                self.matching_version,
                self.taxonomy_version,
            )
        ):
            raise ValueError("cohort metadata must not be empty")


@dataclass(frozen=True)
class ProviderRun:
    """Provider coverage asserted by the snapshot producer."""

    provider_id: str
    run_id: str
    status: str
    retention_permitted: bool

    def __post_init__(self) -> None:
        if not self.provider_id.strip() or not self.run_id.strip():
            raise ValueError("provider and run identifiers must not be empty")
        if self.status != "healthy" or self.retention_permitted is not True:
            raise ValueError("provider evidence is unhealthy or not permitted")


@dataclass(frozen=True)
class Snapshot:
    """An externally supplied aggregate; not a persisted dataset snapshot."""

    snapshot_id: str
    observed_on: date
    cohort: Cohort
    providers: tuple[ProviderRun, ...]
    total_jobs: int
    baseline_matches: int
    counterfactual_matches: int

    def __post_init__(self) -> None:
        if not self.snapshot_id.strip():
            raise ValueError("snapshot identifier must not be empty")
        counts = (
            self.total_jobs,
            self.baseline_matches,
            self.counterfactual_matches,
        )
        if any(type(value) is not int for value in counts):
            raise ValueError("job counts must be integers")
        if not 0 <= self.baseline_matches <= self.counterfactual_matches:
            raise ValueError("counterfactual must include the baseline")
        if self.counterfactual_matches > self.total_jobs:
            raise ValueError("matches cannot exceed distinct jobs")
        providers = [provider.provider_id for provider in self.providers]
        if not providers or len(providers) != len(set(providers)):
            raise ValueError("snapshot must identify distinct providers")

    @property
    def increment(self) -> int:
        """Distinct additional jobs matched by the proposed skills."""
        return self.counterfactual_matches - self.baseline_matches


@dataclass(frozen=True)
class Scenario:
    """Experimental interval, not a calibrated or publishable forecast."""

    horizon_years: int
    origin_snapshot_id: str
    target_on: date
    low: int
    base: int
    high: int
    error_snapshot_pairs: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class BacktestCase:
    origin_snapshot_id: str
    outcome_snapshot_id: str
    origin_on: date
    outcome_on: date
    predicted: int
    actual: int
    scenario: Scenario | None

    @property
    def error(self) -> int:
        return self.actual - self.predicted


@dataclass(frozen=True)
class HorizonEvaluation:
    horizon_years: int
    cases: tuple[BacktestCase, ...]
    mean_absolute_error: float | None
    interval_cases: int
    interval_coverage: float | None
    scenario: Scenario | None


@dataclass(frozen=True)
class Experiment:
    model_version: str
    cohort: Cohort
    as_of: date
    snapshot_ids: tuple[str, ...]
    evaluations: tuple[HorizonEvaluation, ...]
    publication: Literal["unavailable"] = "unavailable"


def _anniversary(day: date, years: int) -> date:
    try:
        return day.replace(year=day.year + years)
    except ValueError:
        # February 29 has no anniversary in a non-leap year.
        return day.replace(year=day.year + years, day=28)


def _scenario(
    origin: Snapshot, horizon: int, known_cases: tuple[BacktestCase, ...]
) -> Scenario | None:
    if not known_cases:
        return None
    errors = [case.error for case in known_cases]
    base = origin.increment
    return Scenario(
        horizon_years=horizon,
        origin_snapshot_id=origin.snapshot_id,
        target_on=_anniversary(origin.observed_on, horizon),
        low=max(0, base + min(0, *errors)),
        base=base,
        high=max(0, base + max(0, *errors)),
        error_snapshot_pairs=tuple(
            (case.origin_snapshot_id, case.outcome_snapshot_id)
            for case in known_cases
        ),
    )


def evaluate_scenarios(
    snapshots: tuple[Snapshot, ...], *, as_of: date
) -> Experiment:
    """Backtest each horizon without using outcomes after an origin date.

    Inputs must represent the same cohort and provider set. The caller is
    responsible for their provenance, retention and canonical-job accounting.
    No output of this function is approved for candidate decision support.
    """
    available = tuple(
        sorted(
            (item for item in snapshots if item.observed_on <= as_of),
            key=lambda item: item.observed_on,
        )
    )
    if not available:
        raise ValueError("no snapshots available as of the requested date")
    if len({item.snapshot_id for item in available}) != len(available):
        raise ValueError("snapshot identifiers must be unique")
    by_date = {item.observed_on: item for item in available}
    if len(by_date) != len(available):
        raise ValueError("only one snapshot per date is supported")
    cohort = available[0].cohort
    providers = {item.provider_id for item in available[0].providers}
    if any(item.cohort != cohort for item in available):
        raise ValueError("snapshots must have the same cohort and versions")
    if any(
        {provider.provider_id for provider in item.providers} != providers
        for item in available
    ):
        raise ValueError("snapshots must have the same provider set")

    evaluations = []
    for horizon in HORIZONS:
        cases: list[BacktestCase] = []
        for origin in available:
            outcome = by_date.get(_anniversary(origin.observed_on, horizon))
            if outcome is None:
                continue
            known_cases = tuple(
                case for case in cases if case.outcome_on <= origin.observed_on
            )
            cases.append(
                BacktestCase(
                    origin_snapshot_id=origin.snapshot_id,
                    outcome_snapshot_id=outcome.snapshot_id,
                    origin_on=origin.observed_on,
                    outcome_on=outcome.observed_on,
                    predicted=origin.increment,
                    actual=outcome.increment,
                    scenario=_scenario(origin, horizon, known_cases),
                )
            )
        interval_cases = [case for case in cases if case.scenario is not None]
        covered = sum(
            1
            for case in interval_cases
            if case.scenario is not None
            and case.scenario.low <= case.actual <= case.scenario.high
        )
        evaluations.append(
            HorizonEvaluation(
                horizon_years=horizon,
                cases=tuple(cases),
                mean_absolute_error=(
                    sum(abs(case.error) for case in cases) / len(cases)
                    if cases
                    else None
                ),
                interval_cases=len(interval_cases),
                interval_coverage=(
                    covered / len(interval_cases) if interval_cases else None
                ),
                scenario=_scenario(available[-1], horizon, tuple(cases)),
            )
        )
    return Experiment(
        model_version=MODEL_VERSION,
        cohort=cohort,
        as_of=as_of,
        snapshot_ids=tuple(item.snapshot_id for item in available),
        evaluations=tuple(evaluations),
    )
