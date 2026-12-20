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
