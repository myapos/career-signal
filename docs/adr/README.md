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
| [0010](0010-candidate-work-preference-ranking.md) | Accepted | Use work setup as a candidate matching preference |
| [0011](0011-description-skill-priorities.md) | Accepted | Track skills from explicit priority sections |
| [0012](0012-candidate-target-seniority.md) | Accepted | Use target seniority to break candidate match ties |
| [0013](0013-candidate-geographic-eligibility.md) | Accepted | Compare candidate location with listed eligibility |
| [0014](0014-candidate-experience-and-employment-ranking.md) | Accepted | Use experience relevance and strict employment filtering |
| [0015](0015-evidence-backed-career-guidance.md) | Accepted | Derive career path guidance from current job evidence |
| [0016](0016-google-oidc-local-candidate-profiles.md) | Accepted | Use Google OIDC and local structured candidate profiles |
| [0017](0017-local-cv-import.md) | Accepted | Review skills from locally parsed CVs before saving |
| [0018](0018-current-listing-skill-counterfactual.md) | Accepted | Compare proposed skills against current target-role listings |
| [0019](0019-experimental-skill-scenarios.md) | Accepted for offline experimentation | Backtest gated skill scenarios without publishing forecasts |
| [0020](0020-phase-6-inference-and-workflow-order.md) | Accepted | Keep Phase 6 inference opt-in and order workflows by evidence |
| [0021](0021-cloudflare-workers-ai-fallback.md) | Superseded | Originally use Cloudflare Workers AI as an OpenRouter fallback |
| [0022](0022-cloudflare-first-assistant-routing.md) | Accepted | Prefer configured Cloudflare Workers AI for assistant search |
| [0023](0023-openrouter-backup-on-missing-tool-call.md) | Accepted | Use OpenRouter if Cloudflare omits its required search tool call |
| [0024](0024-cloud-title-matching.md) | Accepted | Match bounded candidate job titles using consented cloud AI |
| [0025](0025-degraded-source-career-evidence.md) | Accepted | Include retained degraded-provider evidence with explicit disclosure in career guidance |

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
