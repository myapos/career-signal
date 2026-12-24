# 0019 - Evaluate skill scenarios offline before publication

> Product decision: one- and two-year forecasts are no longer a product requirement or Phase 5 exit gate. This ADR records an offline experiment only; it does not authorize user-facing predictions or historical collection.

- Status: Accepted for offline experimentation only
- Date: 2026-12-24

## Context

ADR 0018 deliberately excludes forecasts. Historical provider health is not
stored as an immutable sequence of dataset snapshots, and no minimum coverage
or forecast accuracy thresholds have been approved. The current source
records alone do not establish which providers and canonical jobs formed a
comparable historical market snapshot. Provider retention must also permit
any historical evidence that is retained.

## Decision

Add a local, deterministic experimental backtest for one- and two-year
changes in the distinct-job opportunity increment. Its input consists of
externally supplied, time-bounded aggregate snapshots, each identifying its
dataset, candidate/filter cohort, matching and taxonomy versions, and the
healthy provider runs contributing to it. A snapshot is not a forecast and
must use the same canonical jobs, filters, and matching rules for baseline
and counterfactual counts. Only explicitly retention-permitted inputs can be
used. Experiments compare identical cohorts and provider sets; they do not
reconstruct snapshots from current provider status.

The reference model, `increment-persistence-v1`, predicts that the additional
number of matching jobs will remain unchanged. For each horizon, historical
forecast errors from earlier fully observed origins yield an experimental
low/high range: add the smallest and largest errors, respectively, including
zero, and clamp to zero. This is a simple baseline, not a calibrated
confidence interval. Expanding-window backtests must use only errors whose
outcomes were observable at the forecast origin. Report absolute errors,
interval coverage and sample counts separately by horizon and cohort; cohort
metadata includes skill maturity, geography and role family.

This experiment is not exposed through the candidate API or UI. Forecasts
remain unavailable regardless of synthetic test outcomes. Enabling them
requires an approved snapshot and retention design, actual historical
coverage and provider outage safeguards, minimum sample and accuracy gates,
taxonomy and employer-concentration checks, and backtesting and calibration
by horizon and relevant cohorts. Candidate-facing results must also meet the
remaining FR-SIM requirements, including learning effort and reproducibility.
No automatic collection of historical snapshots is authorized by this ADR.

## Consequences

- Synthetic fixtures verify arithmetic and leakage prevention, not real-world
  forecast quality. Sparse or unobserved cohorts do not produce intervals.
- The experiment does not save candidate data or provider content, connect to
  providers, infer skill maturity, predict salaries, or approve any threshold.
- In-memory experiment inputs are not a persisted, auditable dataset snapshot.
  Their producer and storage require a separate reviewed design.

## Alternatives considered

- Publish an extrapolation from current listings: rejected because neither
  historical coverage nor predictive quality has been established.
- Make current provider state stand in for past coverage: rejected because it
  would conceal outages and change the historical dataset.
