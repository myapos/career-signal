# 0025 — Disclose retained degraded-provider evidence in career guidance

- Status: Accepted
- Date: 2026-12-25

## Context

The current provider observation view retains the last successful run while a
provider is degraded. Jobs and market counts can therefore include those
observations, marked as stale, while career guidance previously excluded them
by requiring every selected source to be healthy. During a provider outage,
this produced an empty role picker even when the retained observations had
usable skill evidence.

## Decision

Career-role search and comparison may use observations exposed by the current
provider view with `healthy` or `degraded` status. Select one source per
canonical job, preferring healthy sources; use a degraded source only when no
healthy source is selected for that job. Do not include observations excluded
from the current provider view.

Return a distinct-job `degraded_jobs` count for role options and comparison
results. The candidate UI must identify retained degraded-source counts and
describe this evidence as current or last-successful; it must not present all
selected observations as healthy or silently imply a fresh provider sync.

## Consequences

Career guidance remains useful during ordinary provider failures when retained
source records still provide evidence. The provider status and observation
window remain visible to help users judge recency. Healthy observations retain
selection priority, and excluded provider states remain excluded.

## Alternatives considered

- Keep excluding degraded observations: rejected because it hides usable
  last-successful evidence and can make the role picker empty during an outage.
- Include degraded observations without separate counts or UI disclosure:
  rejected because users could mistake retained evidence for a fresh sync.
