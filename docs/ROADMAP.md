# Roadmap

The roadmap uses approval gates. Dates are intentionally omitted until scope decisions and contributor capacity are known.

Execution progress is maintained separately in [STATUS.md](STATUS.md). The roadmap defines intended outcomes; the status page records what has actually happened.

## Phase 0 — Architecture and compliance review (current)

**Outcomes**

- Agree on MVP boundaries, target language support, repository structure, and operating model. Geographic scope is worldwide, EU, and Greece, including remote, hybrid, and onsite roles.
- Record Apache-2.0 as the project license.
- Review current official terms, quotas, attribution, and retention rules for candidate providers.
- Record the approved Phase 1 scope of local Supabase PostgreSQL and Studio.
- Record accepted decisions as ADRs and define a provider compliance register template.

**Exit gate:** open decisions in the PRD are answered; ADRs 0001–0004 are accepted or superseded; implementation is explicitly approved.

## Phase 1 — Local data foundation

**Outcomes**

- Python workspace, configuration, lint/type/test tooling, and CI.
- Reproducible local Supabase PostgreSQL and Studio Compose environment and migrations. Auth and Storage are planned for later phases.
- Canonical job, source record, ingestion run, provenance, provider, and duplicate-candidate schema.
- Synthetic seed dataset and database repository integration tests.
- Structured logging, health checks, and safe secret templates.

**Exit gate:** empty-database bootstrap is reproducible; schema and retention review passes; CI runs without external credentials.

## Phase 2 — Provider ingestion and normalization

**Outcomes**

- Provider port, capability descriptors, deterministic fake, and two approved adapters.
- Optional Jooble Greece adapter with user-supplied credentials and contract fixtures.
- Bounded paging, checkpointing, retries, rate limiting, partial-failure handling, and idempotent upserts.
- On-demand ingestion via CLI and a shared application operation that later API and scheduler triggers can reuse.
- Versioned deterministic normalization with original values and provenance.
- Adapter contract tests and legally safe fixtures.

**Exit gate:** repeated ingestion is idempotent; outage and malformed data scenarios pass; provider attribution and policy metadata are visible.

## Phase 3 — Deduplication and data quality

**Outcomes**

- Exact/strong-key rules, fingerprints, candidate generation, veto evidence, and reversible decisions.
- Labeled synthetic duplicate dataset and baseline precision/recall report.
- SQL/Python quality report for completeness, freshness, validity, source mix, and duplicates.
- Minimal read API/CLI for jobs, provenance, ingestion runs, and quality results.

**Exit gate (Milestone 1 complete):** all MVP acceptance criteria in the PRD pass and a demo can be reproduced from clean checkout without a paid service.

## Phase 4 — Market intelligence

**Outcomes**

- Refactor the Vue dashboard before adding market breakdowns and refresh controls. Make `App.vue` the page shell and organize job browsing (filters, results, and source evidence), market views, and provider coverage into feature folders and focused components. Move typed API requests and response types into a shared API module. Keep view-local state with the component that owns it and verify existing behavior with browser smoke tests.
- Deterministic aggregate tables/queries using canonical job counts.
- Vue shell and dashboard for skills, roles, seniority, work policy, companies, freshness, and source coverage.
- Salary views only when sample size and normalization quality meet defined thresholds.
- Dataset limitations, time windows, missingness, and source mix displayed with every view.
- Visual provider status panel using the Milestone 1 health data, including exclusions, retry timing when known, and coverage impact.
- Read stored results on page load. Add simple scheduled refreshes before the live demo runs unattended. Later n8n workflows can trigger the same ingestion API.
- Search and filter interface for title, skills, company, location, seniority, salary, employment type, work policy, geographic eligibility, source, and freshness.
- Company watchlists with scheduled/on-demand refresh, and drill-down from every aggregate or chart to the contributing canonical jobs and source records.
- Ranked horizontal charts for Top 10 companies, role groups, and skills. Vertical charts for work policy and seniority, with accessible tables for each breakdown. Advanced Stats shows packed bubbles, skill co-occurrence, a categorized skill treemap, a role-by-skill heatmap, and a radar comparison using a temporary skill set. Skill views use titles and available Jobicy descriptions. Heatmap and radar group related titles and disclose description coverage. Time-series charts are planned once sufficient historical evidence is available.

**Exit gate:** API contract and browser tests pass; every chart traces to tested aggregate logic; no LLM-generated statistics.

### Planned backend refactor after Phase 4 verification

- Split [the read model](../src/careersignal/read_models.py) by responsibility, starting with job browsing and details, market analytics, and ingestion history. Give each module a clear owner for its queries and keep the API and CLI as thin callers.
- Share current-job selection and skill matching between aggregate and drill-down queries. Keep database access in the read layer and introduce wrappers only where they simplify a boundary or preserve an existing interface.
- Keep psycopg and explicit SQL for analytics queries, including salary statistics and skill evidence. After splitting the read model, evaluate SQLAlchemy ORM when candidate profiles, saved skills, or preferences introduce related records that would benefit from ORM mapping. Evaluate SQLAlchemy Core if composing optional filters becomes difficult to maintain.
- Preserve API and CLI contracts, source provenance, filters, and aggregate counts. Keep existing backend tests and their assertions as code moves. Run the full suite against disposable PostgreSQL with the restricted application role, including API contracts, pagination, and aggregate-to-drill-down checks.

## Phase 5 — Candidate profile and matching

**Outcomes**

- Build and demonstrate PDF/DOCX/ODT import with fictional CV templates and generated candidate details. Require OAuth 2.0-based sign-in and authorization before enabling real CV uploads or persistent candidate profiles. Keep CV processing local by default, with reviewed structured profiles and deletion controls.
- Enable signed-in candidates to upload a text-based PDF, DOCX, or ODT, review detected skills alongside supporting excerpts, and save confirmed skills locally. Keep manual entry and fictional previews available. See [ADR 0017](adr/0017-local-cv-import.md).
- Candidate editor covering experience, seniority, domain knowledge, career goals, preferred employment conditions, location/remote preferences, and evidence for extracted facts.
- Versioned skill taxonomy and evidence-bound extraction evaluation.
- Explainable deterministic matching with configurable criteria, required/preferred distinctions, experience relevance, seniority/eligibility checks, unknown handling, component evidence, personalized ranking, and an optional semantic signal experiment.
- Career intelligence for target roles, transitions, learning priorities and roadmaps, portfolio projects, interview preparation, and comparison of alternative career paths grounded in collected evidence.
- Skill-investment simulator that compares the reviewed baseline profile with a proposed-skill counterfactual, recomputes complete job matches, and estimates one-year and two-year low/base/high scenarios using demand trends, optional salary evidence, learning effort, coverage caveats, and backtested uncertainty.

**Exit gate:** unsupported-claim rate and match relevance meet thresholds set on anonymized/synthetic evaluation data; forecasts pass documented backtesting and minimum-evidence gates; cloud transmission is off by default.

## Phase 6 — Agentic workflows and evaluation

**Outcomes**

- Provider-agnostic LLM gateway with Ollama default, structured outputs, capability policy, and usage tracking.
- Bounded LangGraph workflows for research/advice where stateful reasoning is justified.
- Grounded conversational assistant with natural-language job/market queries, contextual follow-ups, references to underlying records, privacy-aware conversation history, and streaming responses.
- Typed tools, conditional/parallel routing, persistent checkpoints, resumability, bounded loops, verification, error recovery, SSE progress, approval interrupts, and an execution view for debugging.
- Langfuse deployment/configuration, prompt versioning, golden datasets, model/provider comparison, latency benchmarks, and regression evaluation harness.

**Exit gate:** workflows recover from tool/model failure, remain useful without a model for non-AI tasks, and cannot authorize their own external actions.

## Phase 7 — Applications and automation

**Outcomes**

- Saved jobs and application status history.
- Kanban application pipeline, status history, response tracking, and response/success analytics.
- Evidence-grounded cover-letter/CV-tailoring/email drafts with versioned attachments.
- n8n schedules for ingestion, company monitoring, personalized alerts, weekly reports, notifications, email integrations, and follow-up reminders through stable APIs; exported workflows remain version controlled.
- Approval-gated, idempotent email or other external integrations with dry-run defaults.
- User settings for notification preferences, schedules, watchlists, provider/model configuration (including ingestion page budgets), privacy/fallback policy, and data retention.

**Exit gate:** duplicate execution tests, approval audit trail, and simulated failure recovery pass.

## Cross-cutting work in every phase

- Threat modeling, dependency review, privacy/retention checks, and secret scanning.
- Architecture and schema documentation kept alongside code.
- Unit, integration, contract, and regression tests appropriate to the phase.
- Operability: logs, metrics, backups/migrations, failure runbooks, and demo documentation.
- Portfolio evidence: decision rationale, evaluation results, screenshots, and reproducible demo steps.

## Planned experiments requiring evidence

- Automatic AI duplicate merges.
- Multilingual normalization and broad non-technology job coverage.
- Embeddings, semantic retrieval, and a dedicated vector extension/database.

These are planned experiments, not guaranteed implementation choices. Activation requires evaluation evidence and an explicit phase decision.

## Outside the approved product scope

- Microservices, Kafka, and Kubernetes without demonstrated scale or isolation needs.
- Direct browser-to-database access in the initial architecture.
- Cloud deployment, multi-tenancy, billing, and autonomous application submission.

These remain rejected or non-goals unless a later architectural decision explicitly changes the product scope.
