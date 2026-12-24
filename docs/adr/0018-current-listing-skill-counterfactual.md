# 0018 — Compare proposed skills against current target-role listings

- Status: Accepted
- Date: 2026-12-24

## Context

Candidates can compare reviewed skills with current skill evidence for selected
target roles. They need a small, explainable way to explore whether adding one
or more role-gap skills changes job matches, without treating current listing counts as
a promise about future demand or hiring outcomes.

## Decision

Provide a read-only counterfactual for one or more distinct recognized catalog
skills, each not already selected and evidenced as a gap in at least one
selected target role. Restrict results to the selected role groups and the
existing candidate eligibility and employment-type filters.

The API accepts `proposed_skills` for a combined comparison and continues to
accept the legacy `proposed_skill` for a single skill. Proposed skills are
deduplicated; each must be a valid role gap. A request must use exactly one of
the two fields.

Count distinct canonical jobs using the existing candidate-match rule: a job
matches when its current description evidence overlaps at least one selected
skill. Report exact baseline and combined after-addition counts, the exact number
of newly matching jobs, and up to three attributed listing examples. A newly
matching job has at least one proposed skill and none of the baseline selected
skills; a job mentioning multiple proposed skills is counted only once.
Work setup, seniority, and experience remain ranking signals, not hard filters.

Do not save the proposed skills, change the profile, use an LLM, or extrapolate
future demand. Label the results as current-listing evidence, not a forecast.
One- and two-year scenarios, learning effort, salary evidence, and forecast
backtesting remain deferred until their coverage and evaluation gates pass.

## Consequences

- The existing deterministic matcher and current healthy listing evidence
  remain the source of truth.
- Counts cover all qualifying canonical jobs and do not rely on the current
  top-20 match examples.
- Listings without usable description-skill evidence cannot support this
  counterfactual.
- The result is a market comparison, not a qualification assessment, hiring
  probability, or personalized learning plan.

## Alternatives considered

- Forecast future job demand immediately: rejected because the historical
  coverage and backtesting gates are not yet met.
- Persist a learning plan or update the candidate profile: rejected because a
  what-if comparison should not create a profile side effect.
- Use an LLM to infer matches: rejected because the existing deterministic
  evidence is sufficient and reproducible.
