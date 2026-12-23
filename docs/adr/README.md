# Architecture Decision Records

ADRs capture consequential decisions and their trade-offs. Proposed records are not implementation authorization; they become binding only after review changes their status to `Accepted`.

## Index

| ADR | Status | Decision |
|---|---|---|
| [0001](0001-modular-monolith.md) | Accepted | Start with a modular monolith |
| [0002](0002-postgresql-persistence-boundary.md) | Accepted | Treat PostgreSQL as the persistence boundary |
| [0003](0003-source-records-and-canonical-jobs.md) | Accepted | Separate source observations from canonical jobs |
| [0004](0004-deterministic-conservative-deduplication.md) | Accepted | Use staged, conservative, explainable deduplication |
| [0005](0005-job-provider-access.md) | Accepted | Allow operator-managed provider credentials and evaluate EuroJobs for broader EU coverage |
| [0006](0006-market-breakdown-title-evidence.md) | Accepted | Use canonical job title evidence for Phase 4 role and skill breakdowns |
| [0007](0007-provider-reported-geographic-eligibility.md) | Accepted | Keep provider-reported applicant eligibility separate from location |
| [0008](0008-comparable-published-pay.md) | Accepted | Compare published salary minimums within currency and pay period |
| [0009](0009-description-skill-evidence.md) | Accepted | Extract skill evidence from approved API descriptions |

## Template

```markdown
# NNNN — Title

- Status: Proposed
- Date: YYYY-MM-DD

## Context

## Decision

## Consequences

## Alternatives considered
```
