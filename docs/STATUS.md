# Project Status

This is the living execution record for CareerSignal. [ROADMAP.md](ROADMAP.md) defines the plan; this page records progress against it.

## Status conventions

| State | Meaning |
|---|---|
| `Not started` | No implementation work has begun |
| `In progress` | Work is actively underway |
| `Blocked` | Progress requires a recorded decision or external dependency |
| `In review` | Outcomes are complete enough to evaluate against the exit gate |
| `Complete` | The exit gate has passed and supporting evidence is linked |
| `Planned` | Approved product scope assigned to a current or future phase; the phase identifies when work should begin |

Percentages are avoided because they imply precision that the milestone gates do not provide. A phase is complete only when its exit gate passes.

CareerSignal does not use `Deferred` as a feature status. Features intentionally assigned to later phases are `Planned`. `Rejected` is reserved for capabilities or integrations intentionally excluded with a recorded reason.

## Current snapshot

- **Latest completed phase:** Phase 3 — Deduplication and data quality
- **Next phase:** Phase 4 — Market intelligence
- **Last updated:** 2026-12-21
- **Next gate:** Verify the market dashboard against deterministic aggregates and source coverage disclosures.

## Phase summary

| Phase | State | Started | Completed | Exit-gate evidence |
|---|---|---:|---:|---|
| 0 — Architecture and compliance review | Complete | 2026-12-20 | 2026-12-20 | ADRs accepted and implementation explicitly approved |
| 1 — Local data foundation | Complete | 2026-12-20 | 2026-12-21 | [Bootstrap, schema review, and CI evidence](#phase-1--local-data-foundation) |
| 2 — Provider ingestion and normalization | Complete | 2026-12-21 | 2026-12-21 | [Live baseline syncs, regression tests, and CI](#phase-2--provider-ingestion-and-normalization) |
| 3 — Deduplication and data quality | Complete | 2026-12-21 | 2026-12-21 | [MVP demo, local regression tests, and CI](#phase-3--deduplication-and-data-quality) |
| 4 — Market intelligence | Not started | — | — | — |
| 5 — Candidate profile and matching | Not started | — | — | — |
| 6 — Agentic workflows and evaluation | Not started | — | — | — |
| 7 — Applications and automation | Not started | — | — | — |

## Phase details

### Phase 0 — Architecture and compliance review

**State:** In progress

**Exit gate:** Open decisions in the PRD are answered; ADRs 0001–0004 are accepted or superseded; implementation is explicitly approved.

**Completed**

- [x] Initial product requirements documented.
- [x] High-level architecture and proposed repository structure documented.
- [x] Phased roadmap and milestone gates documented.
- [x] Repository-wide agent and engineering guidance documented.
- [x] Initial architectural decisions written as proposed ADRs.
- [x] Living project status record created.

**Remaining**

- [x] Choose the initial geographic and work-policy scope: worldwide, EU, and Greece; remote, hybrid, onsite, and unknown policies.
- [x] Choose the initial languages: English primary; Greek accepted with best-effort normalization in Milestone 1.
- [x] Define the provider portfolio and rollout tiers, subject to a fresh official-terms review before each adapter is implemented.
- [x] Select local Supabase PostgreSQL and Studio for Phase 1. Auth and Storage are planned for later phases.
- [x] Approve temporary full-description caching and retention of permitted normalized fields for historical trends.
- [x] Approve real listings from permitted sources for the live public demo and fictional fixtures for tests and reproducible setup. See the [PRD demo data policy](PRD.md#demo-data-policy).
- [x] Approve transient raw responses by default and a 24-hour maximum description cache where permitted. Shorter provider limits apply.
- [x] Select [Apache-2.0](../LICENSE) as the repository license.
- [x] Approve host-only access initially and require sign-in for CV uploads and candidate profiles. Run the public demo separately with job data.
- [x] Accept ADRs 0001–0004.
- [x] Explicitly approve the start of implementation.

**Evidence**

- [Product requirements](PRD.md)
- [Architecture](ARCHITECTURE.md)
- [Roadmap](ROADMAP.md)
- [ADR index](adr/README.md)
- [Repository guidance](../AGENTS.md)

### Phase 1 — Local data foundation

**State:** Complete

**Exit gate:** Empty-database bootstrap is reproducible; schema and retention review passes; CI runs without external credentials.

**Planned outcomes:** Python workspace and quality tooling; local Supabase PostgreSQL and Studio; migrations; canonical/source/provenance schema; synthetic seed data; repository integration tests; logging and health checks.

**Evidence:** The [Compose setup](../compose.yaml) bootstrapped a fresh PostgreSQL volume. Running the migration and fictional seed twice passed the [SQL smoke check](../db/smoke.sql). Studio profile and database metadata endpoints both returned HTTP 200. The [CI workflow](../.github/workflows/database.yml) passed on both push and pull request for commit `d282a7f`, as shown in the PR #1 checks. GitGuardian was marked as a false positive for the Compose password environment reference.

The [Python workspace](../pyproject.toml) adds Ruff, strict mypy, and pytest. Lint, formatting, and type checks passed locally. The [repository integration test](../tests/test_job_repository.py) passed against the seeded local PostgreSQL instance. CI also runs these checks.

The repository reads provider observations and field provenance. The database readiness CLI reports migration readiness in a structured event without logging the connection URL. Ruff, mypy, both pytest checks, and the readiness command passed locally.

The Phase 1 review follow-up added the restricted `careersignal_app` role, checks for readable relations in the readiness command, and company provenance in the fictional fixture. On a disposable PostgreSQL instance, migration and seed replay passed, the provisioning script enabled the restricted login, readiness returned `ready`, and all 26 tests passed using the application credentials. The updated GitHub workflow provisions the same role for its integration tests.

**Schema and retention review:** The [initial migration](../db/migrations/0001_job_records.sql) separates canonical jobs and provider observations. Foreign keys tie each observation to a run from the same provider and each field provenance link to an observation for that canonical job. The schema persists normalized job fields, source and run metadata, provenance, and duplicate-decision evidence. Raw API bodies and full descriptions have no storage in this phase. Before live ingestion in Phase 2, enforce idempotency for retries while allowing observations from later runs, and verify provider permission for retained fields. Any future description cache must observe the approved 24-hour ceiling and stricter provider terms.

### Phase 2 — Provider ingestion and normalization

**State:** Complete

**Exit gate:** Repeated ingestion is idempotent; outage and malformed-data scenarios pass; provider attribution and policy metadata are visible.

**Planned outcomes:** Provider port and capability descriptors; deterministic fake and two approved adapters; paging and checkpointing; retry/rate-limit policy; deterministic normalization; contract fixtures and tests.

**Evidence:** The [provider contract](../src/careersignal/providers.py), fictional adapter, and CLI exercise bounded paging and title/company normalization. [Migration 0002](../db/migrations/0002_ingestion_observations.sql) enforces one observation per external ID within a run. The [integration test](../tests/test_ingestion.py) passed against local PostgreSQL and verified that an incomplete fetch writes nothing, retrying a completed run keeps the same observations, and a later run can record new observations. Migration replay and the SQL smoke check also passed.

The [provider sync](../src/careersignal/provider_sync.py) serializes syncs per provider, enforces cooldowns, and checkpoints complete runs. A rate-limited provider is excluded from current observations until a recovery sync succeeds. A failed traversal leaves historical observations intact and starts from the first page on retry. The CLI reports attribution, last success, cooldowns, and current listing links.

The [Jobicy adapter](../src/careersignal/jobicy.py) completed a live `fastapi` sync with 14 observations and verified Jobicy links. The [Remote OK adapter](../src/careersignal/remote_ok.py) passed fixture tests, but its first live sync remained degraded with no observations published. The [Jooble Greece adapter](../src/careersignal/jooble.py) passed fixture tests. A live Jooble sync requires an operator's own key and review of their accepted terms.

**GitHub verification:** The PR #2 screenshots show green bootstrap checks for push and pull request events and a passing GitGuardian check on both `113eab8` and `0b94a9c`. Both baseline providers passed live checks. A successful Jooble Greece live sync remains an optional follow-up.

PR #2 review fixes: Jobicy tag runs preview the count without publishing or replacing the baseline. Traversals that exceed the page budget report `page_limit_reached`. Ordinary failures retain the last complete snapshot with a stale marker, while rate-limited providers stay excluded until a successful full sync.

Remote OK's live feed returned mixed-case `remoteOK.com` listing URLs. The adapter now validates the hostname case-insensitively and preserves the original link. A live sync published 99 observations and reported healthy. All 23 tests passed, including the mixed-case URL fixture.

The blanket one-hour wait was removed. The sync path honors provider-specified retry deadlines and Jooble's documented quota reset. Ordinary failures can be retried on demand. A Remote OK retry reached the provider code path immediately, but the result remained degraded with no observations published.

[Migration 0005](../db/migrations/0005_optional_job_metadata.sql) adds employment type, seniority, and published salary with explicit currency and pay interval. Jobicy supplies structured compensation. Remote OK and Jooble fields without comparable units remain unknown. Provider listing output displays the normalized values. Migration replay, the expanded 23-test suite, Ruff, and mypy passed locally.

**Local verification:** Migration and seed replay and all 26 tests passed, including ingestion, provider isolation and recovery, and restricted database role checks. Ruff formatting, lint, and mypy passed.

### Phase 3 — Deduplication and data quality

**State:** Complete

**Exit gate:** Every MVP acceptance criterion in the PRD passes and the demonstration is reproducible from a clean checkout without a paid service.

**Planned outcomes:** Staged duplicate detection; reversible decisions; labeled synthetic evaluation set; quality reporting; minimal read API or CLI.

**Evidence:** [Versioned pairwise rules](../src/careersignal/deduplication.py) separate strong identity, review-only metadata matches, and vetoes. [Labeled fictional cases](../tests/test_deduplication.py) cover shared identities, ambiguous matches, and distinct vacancies.

The [deduplication repository](../src/careersignal/dedup_repository.py) persists evidence and records reversible merge events. The CLI can scan and list candidates, merge or reverse a confirmed pair, and show [initial quality counts](../src/careersignal/data_quality.py). Migration 8 and all 34 tests passed locally using the restricted application role.

The CLI now materializes canonical jobs for unlinked current observations, stores operator-verified employer identity with its evidence URL, and reads current jobs, provenance, run history, and quality results. The [baseline evaluation](EVALUATION.md) measured 100% precision and 75% recall on eight fictional pairs.

**MVP demo evidence:** A fresh source copy without local credentials or a virtual environment used a new Compose database and locked uv install. All nine migrations and the fictional seed replayed successfully. Readiness passed using the restricted role, all 36 tests passed, and the CLI demonstrated replay-safe ingestion, two canonical jobs, duplicate candidates, and quality reporting. No paid services or live provider credentials were used.

**GitHub verification:** The Phase 3 pull request shows passing Database foundation checks for push and pull request events and a passing GitGuardian check for commit `50b4b3f`. Together with the local MVP demo and regression tests, this closes the Phase 3 exit gate.

The staged review identified canonical IDs changing after an unchanged refresh and display fields surviving the exclusion of their provider. Both now have regression tests. Canonicalization reuses a compatible stable listing identity. Current list and detail fields and their provenance come from eligible observations. All 37 tests passed as the restricted database role.

The follow-up review added [merge lineage tracking](../db/migrations/0010_merge_lineage.sql) and candidate pagination. Verified identity can be recorded after a listing refresh. A merge moves one provider listing's observation history together, and reversal restores its recorded members plus subsequent linked observations. Migration 10 imports the original member of older events. Refresh links created before lineage tracking have no recorded anchor. The local migration replay and 37 tests passed with the restricted role.

### Phase 4 — Market intelligence

**State:** Not started

**Exit gate:** API contract and browser tests pass; every chart traces to tested aggregate logic; no statistic is generated by an LLM.

**Planned outcomes:** Deterministic aggregates; searchable/filterable Vue job and market dashboard; company watchlists; accessible and justified visualizations; drill-down to canonical jobs and source records; coverage, freshness, missingness, sample size, and source-mix disclosures.

**Evidence:** None yet.

### Phase 5 — Candidate profile and matching

**State:** Not started

**Exit gate:** Unsupported-claim and matching-quality thresholds pass on synthetic or anonymized evaluation data; cloud transmission remains disabled by default.

**Planned outcomes:** Secure local CV import; editable evidence-grounded profiles including goals and work preferences; skill taxonomy; configurable explainable matching; skill gaps; career planning; and a reproducible skill-investment simulation comparing baseline versus proposed-skill outcomes at one-year and two-year horizons with uncertainty and backtesting.

**Evidence:** None yet.

### Phase 6 — Agentic workflows and evaluation

**State:** Not started

**Exit gate:** Workflows recover from tool/model failures, non-AI operations remain available without a model, and agents cannot authorize external actions.

**Planned outcomes:** LLM gateway; grounded conversational assistant; justified LangGraph workflows; typed tools; conditional/parallel routing; checkpoints and resumability; verification and approval interrupts; streaming progress; execution debugging; Langfuse, prompt versioning, golden datasets, model comparisons, and regression evaluations.

**Evidence:** None yet.

### Phase 7 — Applications and automation

**State:** Not started

**Exit gate:** Duplicate-execution tests, approval audit trails, dry runs, and simulated failure recovery pass.

**Planned outcomes:** Saved jobs; Kanban application history and response analytics; grounded document/email drafts and attachments; version-controlled n8n workflows for monitoring, reports, alerts, email and reminders; settings and notification preferences; approval-gated idempotent integrations.

**Evidence:** None yet.

## Decision register

| Decision | State | Owner | Target date | Record |
|---|---|---|---|---|
| Geographic and work-policy scope | Decided: worldwide, EU, and Greece; all work policies | Project owner | 2026-12-20 | [PRD §3](PRD.md#3-users-and-primary-journeys) |
| Initial language scope | Decided: English primary; Greek accepted, best-effort initially | Project owner | 2026-12-20 | [PRD §3](PRD.md#3-users-and-primary-journeys) |
| Initial provider portfolio | Decided; implementation order recorded | Project owner | 2026-12-20 | [Provider portfolio](PROVIDERS.md) |
| Supabase services required in Phase 1 | Decided (PostgreSQL and Studio) | Project owner | 2026-12-20 | [ADR 0002](adr/0002-postgresql-persistence-boundary.md) |
| Provider/data retention policy | Decided. Transient raw responses and a 24-hour maximum description cache where permitted. | Project owner | — | [PRD §10](PRD.md#10-open-decisions-for-review) |
| Repository license | Decided (Apache-2.0) | Project owner | — | [License](../LICENSE) |
| Authentication and network exposure | Decided (host-only initially, sign-in for CV and profile features) | Project owner | — | [PRD access policy](PRD.md#access-policy) |

## Progress log

Append meaningful changes in reverse chronological order. Keep entries factual and link evidence such as tests, reports, pull requests, commits, or ADRs.

### 2026-12-20

- Accepted [ADR 0003](adr/0003-source-records-and-canonical-jobs.md). Canonical jobs represent distinct vacancy announcements and retain links to their individual provider observations.

- Accepted [ADR 0001](adr/0001-modular-monolith.md). A modular monolith fits the maintenance capacity of a single developer.

- Accepted [ADR 0004](adr/0004-deterministic-conservative-deduplication.md). Automatic merges require strong deterministic evidence and stay reversible. Ambiguous matches remain separate for review.

- Approved on-demand CLI ingestion for Milestone 1. Dashboard page loads read stored data. Scheduled runs and later n8n orchestration reuse the shared ingestion operation.

- Approved API or CLI provider-health reporting for Milestone 1 and the visual provider status panel for Phase 4.

- Accepted [ADR 0005](adr/0005-job-provider-access.md). Operator-managed provider accounts and keys are allowed. EuroJobs is the first candidate for broader EU onsite and hybrid coverage.

- Approved the initial provider portfolio for Milestone 1. Broader EU onsite and hybrid coverage will be addressed through later provider expansion as needed.

- Selected optional Jooble Greece support for Milestone 1. Operators supply their own key in an ignored local environment file or inject it at deployment manually or through Jenkins credentials.

- Unified feature terminology: all approved current and future scope is `Planned`; phase placement communicates timing. `Rejected` remains distinct and applies only to intentionally excluded capabilities or integrations.
- Added the future skill-investment simulation: estimate the incremental one-year and two-year career benefit of learning a specific skill using baseline/counterfactual matching, demand trends, optional salary evidence, learning effort, scenario ranges, cold-start handling, and backtested uncertainty. It must not produce an opaque candidate-worth score or promise an outcome.
- Separated removed and blocked sources into dedicated rejected tables. Removed providers no longer appear in selected or conditional provider summaries; historical progress entries remain for auditability.
- Re-audited the provider portfolio against current official documentation. Milestone 1 now has two approved no-account feeds: Jobicy and Remote OK. Greece/EU general-market and non-remote coverage remain explicit gaps.
- Removed Remotive from the active candidate set because its API sharing language conflicts with newer general restrictions on automated extraction and third-party redistribution; written clarification is required.
- Planned SmartRecruiters for a later phase because current Posting API documentation requires API-key or OAuth credentials and aggregation permission remains unclear.
- Excluded automated Glassdoor reputation ingestion under ordinary access: scraping/mining and content reuse are restricted, while API use requires Glassdoor review and approval. Users may consult Glassdoor manually; CareerSignal will not copy its ratings or reviews without permission.
- Approved Layoffs.fyi conditionally as an attributed research seed for candidate company names, not as a job provider or Greenhouse directory. Each company/board requires official-site verification, and automated scraping is disallowed without supported access.
- Confirmed that recovered providers rejoin current results and future trends after a successful synchronization; affected historical windows retain a visible coverage gap.
- Confirmed universal provider attribution/link-back, implemented according to each provider's current terms.
- Defined the Greenhouse registry as a reviewed list backed by official company career pages, company-published board links, user configuration, or reviewed contributions; automated scraping-based discovery is prohibited.
- Set the initial provider policy to no-account sources only. Jooble, Adzuna, The Muse, and USAJOBS are planned for later activation if the user explicitly opts into account creation and supplies credentials.
- Required rate-limited or quota-exhausted providers to be visibly excluded from the current dataset until a successful recovery sync, while retaining lawful historical provenance outside current results.
- Excluded Welcome to the Jungle: its official terms limit content use to personal use, and no public aggregation API/RSS license was identified.
- Removed Arbeitnow and We Work Remotely because their official terms conflict with the intended service. Added Adzuna, The Muse, and USAJOBS as replacement candidates; EURES remains excluded until public third-party API access is confirmed.
- Initial review identified Arbeitnow and We Work Remotely as blocked. A later re-audit also removed Remotive pending clarification. ATS adapters remain conditional; Jooble is technically approvable but planned for later account-backed activation; Remote OK and Jobicy are the approved no-account feeds.
- The original candidate portfolio included Arbeitnow and We Work Remotely; the later terms review superseded that list. See the current provider portfolio for the authoritative selection.
- Excluded Workearly as a job-ingestion provider because no supported public jobs API/RSS feed or aggregation permission was identified; it may be reconsidered if Workearly offers documented partner access.
- Selected Jooble as an optional authenticated provider using user-supplied, country-specific API keys. Excluded FlexJobs and Ergazomenos.gr from ingestion unless supported access and written permission become available.
- Set English as the primary language and Greek as accepted but best-effort for initial normalization; require preservation of original and mixed-language content.
- Set initial market scope to worldwide, EU, and Greece-specific technology jobs across remote, hybrid, onsite, and unknown work policies; require at least one approved source per area and target two to three where justified.
- Recorded the intended inference routing policy: remote Ollama first, explicitly enabled and privacy-gated OpenRouter free-model fallback second, with safe non-AI degradation.
- Created the initial PRD, architecture, roadmap, repository guidance, and four proposed ADRs.
- Established Phase 0 as in progress and recorded the remaining implementation gates.
- No implementation, dependency installation, or infrastructure initialization has started.

## Update procedure

Whenever project work changes state:

1. Update the snapshot and the affected phase state.
2. Check only outcomes supported by repository evidence.
3. Link the evidence and record exit-gate results.
4. Add or resolve blockers and decisions.
5. Append a dated progress-log entry.
6. Update the `Last updated` date.

Do not rewrite historical log entries to make progress appear cleaner; add a correction or later decision instead.
