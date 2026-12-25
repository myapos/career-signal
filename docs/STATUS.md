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

- **Latest completed phase:** Phase 5 — Candidate profile and matching
- **Current phase:** Phase 6 — Agentic workflows and evaluation
- **Last updated:** 2026-12-25
- **Next gate:** Identify a Phase 6 use case that genuinely needs stateful workflow orchestration; document its state, recovery, privacy, and approval boundaries before adding LangGraph or persistent checkpoints. The Phase 5 CI PDF preview issue remains separately tracked below.
- **Local development:** [Concurrent startup](../scripts/start-dev.sh) and [database recovery guidance](../README.md#returning-to-an-existing-database) added; [launcher tests](../tests/test_start_dev.py) cover project selection, shutdown, and startup failures.
- **Refresh diagnostics:** Correlated provider and batch outcomes and sanitized failure categories are covered by [refresh](../tests/test_refresh.py), [provider sync](../tests/test_provider_sync.py), and [transport](../tests/test_provider_http.py) tests.

## Phase summary

| Phase | State | Started | Completed | Exit-gate evidence |
|---|---|---:|---:|---|
| 0 — Architecture and compliance review | Complete | 2026-12-20 | 2026-12-20 | ADRs accepted and implementation explicitly approved |
| 1 — Local data foundation | Complete | 2026-12-20 | 2026-12-21 | [Bootstrap, schema review, and CI evidence](#phase-1--local-data-foundation) |
| 2 — Provider ingestion and normalization | Complete | 2026-12-21 | 2026-12-21 | [Live baseline syncs, regression tests, and CI](#phase-2--provider-ingestion-and-normalization) |
| 3 — Deduplication and data quality | Complete | 2026-12-21 | 2026-12-21 | [MVP demo, local regression tests, and CI](#phase-3--deduplication-and-data-quality) |
| 4 — Market intelligence | Complete | 2026-12-22 | 2026-12-23 | [Read API and contract tests](#phase-4--market-intelligence) |
| 5 — Candidate profile and matching | Complete | 2026-12-23 | 2026-12-24 | [Evaluation and privacy](EVALUATION.md#phase-5-exit-verification) |
| 6 — Agentic workflows and evaluation | In progress | 2026-12-24 | — | [Assistant-search slice and remaining outcomes](#phase-6--agentic-workflows-and-evaluation) |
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

**State:** Complete. [PR #4](https://github.com/myapos/career-signal/pull/4) merged after the database, frontend, and secret-scanning checks passed.

**Exit gate:** API contract and browser tests pass; every chart traces to tested aggregate logic; no statistic is generated by an LLM.

**Planned outcomes:** Deterministic aggregates; searchable/filterable Vue job and market dashboard; company watchlists; accessible and justified visualizations; drill-down to canonical jobs and source records; coverage, freshness, missingness, sample size, and source-mix disclosures.

#### Built so far

- **Frontend imports.** Vue components, TypeScript modules, and specs use `@/` for paths rooted at `web/src`. The 44 Vitest cases and type-checked production build passed with the alias configured in [Vite](../web/vite.config.ts) and [TypeScript](../web/tsconfig.json).

- **Typography.** The [dashboard](../web/src/style.css) uses self-hosted Inter across pages and form controls. The Vue production build and Chrome smoke check verified local English and Greek font loading and the 320 px layout.

- **Provider refresh.** The [sync script](../scripts/sync-providers.sh) runs Jobicy, Remote OK, and Jooble Greece in parallel, reports status and elapsed time, and then links current observations to canonical jobs in batches.
- **Jobs.** The [read API](../src/careersignal/api.py) and [Jobs page](../web/src/features/jobs/JobBrowser.vue) support paginated keyword search, applied-filter labels, matching totals, and filters for company, role title, skill mention, provider, location, work policy, seniority, employment type, observation age, and published minimum pay. Location matching ignores accents. Published-pay filters compare amounts in the same currency and pay period.
- **Market.** The [Market page](../web/src/features/market/MarketBreakdowns.vue) shows deterministic counts for work policy, seniority, companies, role groups, and skills explicitly mentioned in titles and available Jobicy descriptions. Categories link to the matching jobs. [Provider coverage](../web/src/features/market/ProviderCoverage.vue) shows health, retry timing when available, freshness, and missing-field counts.
- **Source evidence and UI.** The [job details modal](../web/src/features/jobs/JobEvidence.vue) groups listings by provider and listing ID and preserves earlier observations in history. The [Vue app](../web/src/App.vue) has separate Jobs and Market pages, a responsive layout, and a persistent light/dark setting. Browse jobs fills the page container and its right edge aligns with the sync control at desktop and 320 px widths in Chrome.
- **Icon controls.** [Shared Lucide buttons](../web/src/shared/IconButton.vue) provide consistent action icons, accessible names, and tooltips on hover and keyboard focus. The Vue production build and a fixture-backed Chrome check verified keyboard tooltip dismissal, job search, watchlist actions, and a 320 px viewport.
- **Verification.** The [PostgreSQL-backed API tests](../tests/test_api.py), Vue production build, and Chrome walkthroughs have passed. Detailed results and the behaviors checked are recorded below.
- **Frontend unit tests.** Each frontend utility has a colocated spec. The 46 Vitest cases cover job search and evidence, filter drafts, dialog and pagination focus, market data and drill-downs, watchlist actions, theme preferences, and tooltip keyboard handling. Tests also cover [filter descriptions](../web/src/features/jobs/utils/jobFilterDescription.spec.ts), [URL query parsing](../web/src/features/jobs/utils/jobQuery.spec.ts), [shared display helpers](../web/src/shared/utils/display.spec.ts), and [watchlist storage](../web/src/features/watchlist/utils/companyWatchlist.spec.ts). Tests use fictional API responses and jsdom where behavior needs a DOM. The [Frontend workflow](../.github/workflows/frontend.yml) runs Vitest and the type-checked production build on pushes and pull requests.
- **Geographic eligibility.** The [Jobs filter](../web/src/features/jobs/JobFilters.vue) uses explicit provider eligibility labels, separately from listing location. [Migration 11](../db/migrations/0011_geographic_eligibility.sql) retained existing Jobicy labels and moved them into the eligibility field. The local API returned nine listings tagged Greece after migration. Providers reporting only location remain unknown for eligibility.
- **Salary analytics.** Select **Published pay** in [Market](../web/src/features/market/MarketSalary.vue) to see coverage, source mix, and median and range of published minimums by currency and pay period. Groups below five jobs show counts and drill-downs. [ADR 0008](adr/0008-comparable-published-pay.md) records the sample rules. The [API tests](../tests/test_api.py) verified the grouped statistics and matching drill-down counts. Chrome verified the checkbox, mobile layout, and prefilled Jobs filters.

The [frontend type-check script](../web/package.json) runs on its own and during the production build. The [pre-commit hook](../.githooks/pre-commit) runs the same check in clones that enable it. The hook and production build both passed locally.

- **Frontend lint.** [ESLint](../web/eslint.config.js) checks Vue essentials and recommended TypeScript rules. The [frontend workflow](../.github/workflows/frontend.yml) and [pre-commit hook](../.githooks/pre-commit) run the same lint command. The first run passed, and temporary invalid fixtures verified that lint rejects a missing Vue loop key and an unused TypeScript variable.

- **Advanced Stats.** The [skill charts](../web/src/features/market/MarketSkillRelationships.vue) add pair counts, a categorized treemap, an exact-title heatmap, and a [candidate radar](../web/src/features/market/MarketSkillRadar.vue) using a temporary skill checklist. The [API contract test](../tests/test_api.py) verifies distinct-job counts and pair and role drill-downs. All 47 PostgreSQL-backed tests and 60 frontend tests passed, along with the type-checked production build. Fixture-backed Chrome checks at 500 and 1280 px covered chart expansion, heatmap focus, radar selection, and page overflow. Phase 5 will use fictional CV templates until OAuth 2.0-based sign-in and authorization are ready for real CV uploads.

**Description-backed skills:** [ADR 0009](adr/0009-description-skill-evidence.md)
extends skill counts and Jobs drill-downs to Jobicy descriptions. Heatmap
and radar group related engineering titles and use the covered sample for
percentages. Current observations need a successful resync to gain
description evidence. Jooble search snippets and Remote OK descriptions
are pending provider-specific evidence review. The [API contract test](../tests/test_api.py)
verifies shared counts and description coverage, and the [Jobicy adapter
fixture](../tests/test_jobicy.py) verifies extraction. All 47 tests passed
against disposable PostgreSQL. All 60 frontend tests, lint, and the
type-checked production build passed.

**Heatmap navigation:** The [heatmap](../web/src/features/market/MarketSkillRelationships.vue)
supports sideways mouse dragging and pins role names and skill headers while scrolling within the table.
The [component regression test](../web/src/features/market/MarketSkillRelationships.spec.ts)
covers drag distance, click suppression, and coverage tooltips with direct Jobs links.

**Disclosure animation.** Filters, Advanced Stats, the individual skill charts, and chart reading guides use a shared [180 ms fade-in](../web/src/style.css) when opened. The animation attaches to the native disclosure content so it resets on close. Reduced-motion preferences disable the fade. Fixture-backed Chrome verified the Market disclosures and checked four consecutive Filters toggles, focus retention, and reduced-motion behavior. All 62 frontend tests, lint, and the production build passed.

**Dropdown spacing.** [Shared select styles](../web/src/style.css) inset the chevron in both themes and preserve native styling in forced-colors mode. All 62 frontend tests and the production build passed.

**Candidate skill selection.** The [candidate radar](../web/src/features/market/MarketSkillRadar.vue) uses a searchable catalog delivered by the market API with the full tracked vocabulary and additional profile skills. Temporary selections carry across roles on the Market page. The comparison counts selected skills against the chosen role’s observed skills and lists all of them below the eight-axis chart. CV-based population remains planned.

**Role search.** The [market read model](../src/careersignal/read_models.py) groups Frontend Engineer and Frontend Developer title variants. The radar’s [searchable role dropdown](../web/src/features/market/MarketRoleSelect.vue) covers every eligible role group and supports keyboard selection. The heatmap shows the first ten by usable-description count.

**Frontend skill evidence.** The [Jobicy extractor](../src/careersignal/skill_evidence.py) recognizes plain React and additional frontend frameworks, web standards, and testing tools. Version 2 labels are populated on the next successful Jobicy sync. The frontend role family includes Frontend Software Engineer, and the role dropdown can clear its search while keeping the current comparison until a new role is chosen.

**Staged changes review.** The [role-group filter](../web/src/features/jobs/JobFilters.spec.ts) stays editable when its draft is cleared. The [Jobs API](../tests/test_api.py) applies description coverage to role drill-downs using either skill field. Migrations and seed replay passed twice on a disposable database, followed by 47 tests under the restricted application role. All 68 frontend tests, lint, and the production build passed.

#### Phase 4 checklist

- [x] **Company watchlist.** Save a company from [job details](../web/src/features/jobs/JobEvidence.vue), reopen its current jobs with the company filter, or remove it from the [watchlist](../web/src/features/watchlist/CompanyWatchlist.vue). The list persists in browser storage. The Vue production build and a fixture-backed headless Chrome check passed for saving, reloading, company drill-down, removing, and keyboard focus after removal.
- Jobs and Market distinguish an empty snapshot from filtered results and request failures. Failed reads offer a retry and preserve loaded results. Refresh issues surface in dismissible toasts with predefined messages. The sync details dialog shows provider outcomes and retry times.
- **Market charts.** [Market breakdowns](../web/src/features/market/MarketBreakdowns.vue) offer vertical bars for work policy and seniority, ranked horizontal bars for companies, roles, and skills, and table views for each. Published pay remains tabular. [Advanced Stats](../web/src/features/market/MarketAdvancedStats.vue) shows packed bubbles for tracked skills mentioned in titles and available Jobicy descriptions. [Component tests](../web/src/features/market/MarketCharts.spec.ts) verify counts, area scaling, and shared drill-down links. Fixture-backed Chrome checks passed at 500 px and 1280 px for switching views, focusing SVG links, and fitting the page without horizontal overflow.
- [x] **Refresh controls.** The [dashboard control](../web/src/features/refresh/RefreshControls.vue) shows per-provider progress, observations, and reported retry times. [Local API and scheduler](../src/careersignal/api.py) use the same refresh coordinator, which calls the shared provider operation and links current jobs before reloading the dashboard. The [setup guide](../README.md#provider-refresh) covers the schedule, local-only operation, idempotency, and dry run. All 47 Python tests against isolated PostgreSQL, 46 Vitest tests, and the production build passed. Jobs and Market check refresh status on mount and automatically start the first sync when the local API process has no run. The dashboard shows a first-sync message, keeps stored results visible, and uses placeholder rows during the initial data fetch. It polls during active runs and stops when the run finishes. First-sync behavior passed 48 Vitest tests, the production build, and three fixture-backed refresh API tests. The control uses a tooltip icon beside the page title and a separate icon that opens provider details in the [shared dialog](../web/src/shared/DetailsDialog.vue) used by Job details. Fixture-backed Chrome verified manual sync, the keyboard tooltip, rate-limit progress, automatic job-result reload, Escape dismissal, and the 320 px dark layout.
- [x] **Local exit checks.** The maintainer confirmed the UI works in a manual walkthrough. Fixture-backed Chrome checks covered keyboard interaction, focus, responsive layout, and reduced motion. The [API contract tests](../tests/test_api.py) verify aggregate and drill-down agreement using deterministic SQL. Final local verification passed with 47 PostgreSQL-backed tests, 68 frontend tests, lint, type checks, and the production build.
- [x] **Pull request checks and merge.** Include the final review fixes, verify CI on the final commit, and merge Phase 4.

Record progress and verification links under the relevant item as work lands.

**Final review.** Replayed migrations and fixtures twice on disposable PostgreSQL, ran the SQL smoke checks, and passed all 49 Python tests with the restricted application role. The [role picker regression](../web/src/features/market/utils/useMarketRoleSelect.spec.ts) covers keyboard focus moving to Clear, clearing the search, and closing the popup when focus leaves the control.


**Planned follow-up after Phase 4 verification.** The [backend refactor](ROADMAP.md#planned-backend-refactor-after-phase-4-verification) will split the read model into focused modules, keep API and CLI callers thin, and preserve the existing backend tests. The Phase 4 exit gate stays as documented above.

**Staged changes review.** SQLAlchemy aliases no longer create a separate SQL match unless SQL is also mentioned independently. The [Jobicy contract test](../tests/test_jobicy.py) and [Jobs API regression](../tests/test_api.py) cover description and title matching. The [skill evidence decision](adr/0009-description-skill-evidence.md) now has its own ADR number. All 47 Python tests passed with the restricted role on disposable PostgreSQL. All 62 frontend tests, frontend lint, and the production build passed.

**Seniority classification:** The [market read model](../src/careersignal/read_models.py) uses conservative title patterns for entry, junior, mid, senior, lead, principal, and executive when provider seniority is missing or unknown. Jobs filters and Market counts share the classification, and current job output identifies whether seniority came from the provider or the title. The [API regression](../tests/test_api.py) verifies common abbreviations, bracketed markers, conflicting matches, misleading titles, provider precedence, and drill-down counts. All 47 Python tests passed against disposable PostgreSQL.

**Chart and seniority review:** The [API regression](../tests/test_api.py) also checks explicit title ranges such as Junior to Senior and Senior or Lead. These remain unknown when the provider supplies no level. All 47 PostgreSQL-backed tests, 57 frontend tests, the production build, and the fixture-backed Chrome chart checks passed.


**Evidence:** The [local read API](../src/careersignal/api.py) and [contract tests](../tests/test_api.py) cover canonical job browsing, source evidence, provider health, and deterministic market counts. The [Vue dashboard](../web/src/App.vue) adds server-side title and company search, job source links, and provider coverage with freshness and missing-field counts. Local verification passed with 40 PostgreSQL-backed tests, a Vue production build, and a headless Chrome smoke check for market counts, Remote OK attribution, and an empty search.

**Local upgrade:** The dashboard requires the current schema. Applying pending migrations through version 10 restored the job and market-summary endpoints on the local database. That database still had no published provider snapshot. See the [dashboard setup and troubleshooting instructions](../README.md#vue-dashboard).

**Local live data:** Published 99 Remote OK observations and 1,570 Jobicy observations, then verified 1,669 canonical jobs and zero unlinked observations in the market API. The standard Jobicy transport timed out locally. The successful run used a one-off curl transport with the same adapter validation and snapshot publication rules. The CLI now follows the interval in the [Jobicy fair-use documentation](https://jobicy.com/jobs-rss-feed).

**Jooble Greece live check:** The [adapter](../src/careersignal/jooble.py) omits listings without a company name and still validates page completeness against the provider's raw listing count. A live FastAPI search published 39 Greece observations and linked all 39 to canonical jobs. The broader Python developer search exceeded the original four-page budget. The [ingestion CLI](../src/careersignal/__main__.py) now uses a shared 20-page budget for paginated providers. UI configuration is planned in the [roadmap](ROADMAP.md#phase-7--applications-and-automation).

**Local refresh command:** The [provider sync script](../scripts/sync-providers.sh) runs provider ingestion in parallel and canonicalizes in batches after all providers finish. Stub-based checks verified concurrent startup, canonicalization after all providers finish, and a nonzero exit status when one provider fails.

**Provider transport:** On the local host, the previous Jobicy process spent several minutes retrying unreachable IPv6 addresses. The [shared HTTP transport](../src/careersignal/provider_http.py) now falls back promptly to reachable addresses and enforces a ten-second request deadline. A live run of the normal script finished in 27 seconds. Jobicy published 1,616 observations in 25 seconds, Remote OK 99 in 2 seconds, and Jooble Greece 36 in 1 second. Canonicalization took 2 seconds. All 42 tests passed against isolated PostgreSQL.

**Dashboard design:** The current layout is accepted for Phase 4. A broader visual and UX redesign is planned for later. Functional controls, accessibility, and browser validation remain part of the Phase 4 exit gate.

**Job filters:** The [job API](../src/careersignal/api.py) and [dashboard](../web/src/App.vue) support location, provider, work policy, seniority, employment type, and observation age before pagination. Provider filters match any eligible source for the canonical job. Other filters use its selected display observation. The [API contract tests](../tests/test_api.py), full 42-test PostgreSQL suite, Vue build, and Chrome filter query check passed.

**Frontend refactor:** The [page shell](../web/src/App.vue) composes feature components for job filters, browsing, source evidence, and market coverage over a shared [typed API client](../web/src/api/client.ts). The dashboard follows the system theme until the user chooses a mode, then remembers the choice locally. Chrome verified search, filters, pagination, source evidence, theme persistence, and a single-column layout at 320 pixels. The Vue production build and all 42 PostgreSQL-backed tests passed.

**Market breakdowns:** The [market dashboard](../web/src/features/market/MarketBreakdowns.vue) shows work policy and seniority counts, sample size, observation windows, and unknown categories. Counts and drill-downs use the same [canonical display observation](../src/careersignal/read_models.py). PostgreSQL contract tests verified matching counts and a single count per job. Chrome verified both drill-downs, focus movement, and the 320-pixel layout.

**Phase 4 review:** Two passes fixed truncated Jooble final-page acceptance, bounded HTTP response handling before decoding, hidden drill-down filters, and missing provider failure details. The [provider contract tests](../tests/test_live_adapters.py) and [transport tests](../tests/test_provider_http.py) cover the backend regressions. All 44 tests passed with the restricted database role. The Vue build and Chrome checks passed for drill-down, narrow layout, and provider error display.

**Phase 4 follow-up review:** The [job API](../src/careersignal/api.py) rejects null characters in filters with HTTP 422. [Jobicy](../src/careersignal/jobicy.py) preserves upstream HTTP status for status reporting. The [job browser](../web/src/features/jobs/JobBrowser.vue) keeps modal focus restoration working when a pending search removes the original job row. All 44 tests passed with the restricted database role, and Chrome verified both focus destinations.

**Staged Phase 4 review:** The [market read model](../src/careersignal/read_models.py) groups missing and explicit unknown seniority together so the bucket count matches its drill-down. [Jobs filters](../web/src/features/jobs/JobFilters.vue) keep active provider and category values visible and open the filter panel when validation blocks submission. All 44 PostgreSQL-backed tests, the Vue build, and Chrome filter checks passed.

**Phase 4 refresh and tooltip review:** The dashboard reloads results and clears the in-progress message when a competing sync finishes before the next status check. Tap-enabled tooltips close when keyboard focus moves away. The [refresh tests](../web/src/features/refresh/utils/useRefresh.spec.ts) and [icon button tests](../web/src/shared/IconButton.spec.ts) cover both cases. All 55 Vitest tests and the production build passed. Python lint, formatting, and type checks passed, with 38 tests passed and 9 PostgreSQL-dependent tests skipped in this run.

**Provider links:** External links in [Provider coverage](../web/src/features/market/ProviderCoverage.vue) and [Job details](../web/src/features/jobs/JobEvidence.vue) open in new tabs. The production build passed, and Chrome verified a separate provider tab and same-tab Market drill-down.

**Frontend styles:** [Shared CSS](../web/src/style.css) holds theme tokens, base styles, and shared UI patterns. Feature styles are scoped in their Vue components. The production build passed, and Chrome matched sampled computed styles before and after the split on desktop Market, 320-pixel dark Market, and mobile Jobs with an open details dialog.

**Dashboard usability refactor:** The [page shell](../web/src/App.vue) places job browsing above market breakdowns and moves unlinked observations into provider coverage. The [job browser](../web/src/features/jobs/JobBrowser.vue) shows applied filters, a clear action, matching counts, and page ranges. [Job details](../web/src/features/jobs/JobEvidence.vue) group each provider listing and retain its observation history. The [API contract tests](../tests/test_api.py), Vue production build, and Chrome walkthrough passed, including a 390-pixel viewport.

**Location and evidence refinements:** The [job read model](../src/careersignal/read_models.py) matches Greek location labels with or without accents. The [job modal](../web/src/features/jobs/JobEvidence.vue) groups observations by provider and external listing ID, keeping earlier URLs and timestamps in history. PostgreSQL contract tests and a live-data Chrome check passed.

**Jobs and Market pages:** The [Vue app](../web/src/App.vue) separates job browsing at `/` from market breakdowns and provider coverage at `/market`. Market categories link to a filtered Jobs URL. Chrome verified direct navigation, filters after reload, browser Back, and the 390-pixel layout.

**Mixed-script search:** The [job API](../src/careersignal/api.py) recognizes a standalone Greek-keyboard `ΑΙ` token in queries containing Latin text. The [API contract test](../tests/test_api.py) verifies that `ΑΙ Engineer` and `ai engineer` return the same job.

**Company breakdown:** [Market](../web/src/features/market/MarketBreakdowns.vue) ranks the top ten companies by current canonical job count and links to matching jobs through an exact, case-insensitive company filter. The [aggregate query](../src/careersignal/read_models.py) uses the selected observation’s company name. It groups case variants without inferring aliases. PostgreSQL contract tests and a 390-pixel Chrome check verified that the drill-down count matches the displayed bucket.

**Company breakdown review:** Four passes covered aggregation, frontend interaction, layout and accessibility, and end-to-end regression. Company ranking and filtering now share the same case-insensitive, trimmed key. Clear filters restores focus to Browse jobs, and a shared observation window is programmatically associated with its table. All 44 tests passed with the restricted PostgreSQL role. Chrome verified matching counts, reload and Back, clear-filter focus, and reflow at 320 pixels.

**Role-group breakdown:** [Market charts and tables](../web/src/features/market/MarketBreakdowns.vue) show the heatmap's default role groups in alphabetical order and count all current jobs in each group. Drill-downs use the role group key. [Frontend regression checks](../web/src/features/market/MarketCharts.spec.ts) passed for chart and table links. [The PostgreSQL regression](../tests/test_api.py) covers grouping title variants and keeping the drill-down count aligned.

**Role and skill breakdowns:** [Market](../web/src/features/market/MarketBreakdowns.vue) shows the ten most frequent role titles and explicit technology mentions in titles. [ADR 0006](adr/0006-market-breakdown-title-evidence.md) records the evidence boundary. PostgreSQL tests verified exact role drill-downs, Java and JavaScript separation, punctuation in C++, and one count per job per skill. Chrome confirmed matching drill-down totals and reflow at 390 pixels.

**Market comparisons:** [Market checkboxes](../web/src/features/market/MarketBreakdowns.vue) show multiple breakdown tables together and keep the selection in the URL. The Vue production build and fixture-backed Chrome checks passed for keyboard selection, desktop and 320-pixel layouts, reload, drill-down, Back, and clearing all selections.

**Published pay filters:** [Jobs](../web/src/features/jobs/JobFilters.vue) filters by a published minimum amount, currency, and pay period, and shows provider-published ranges in the results. The [API filter](../src/careersignal/api.py) requires currency and pay period and accepts an optional minimum threshold. It excludes listings without a published minimum, and makes no currency or period conversions. The staged review also fixed loss of unsubmitted filter edits when clearing the search field. All 44 PostgreSQL-backed tests, the Vue build, and the Chrome check passed.

**Eligibility verification:** [ADR 0007](adr/0007-provider-reported-geographic-eligibility.md) records the source semantics. Restricted-role tests verified exact country-label matching, independent location and eligibility fields, and exclusion of unknown eligibility when filtering. The review added eligibility to the CLI listing output and provider attribution to the job details display. Fresh bootstrap and migration replay passed. Chrome verified the dropdown, provider evidence, reload, and mobile reflow.

**Vue component refactor.** Extracted stateful chart, role picker, and dashboard behavior into composables and applied the same boundary to job browsing, refresh controls, and shared inputs. Direct [chart state tests](../web/src/features/market/utils/useSkillRelationships.spec.ts) and [component tests](../web/src/features/market/MarketSkillRelationships.spec.ts) cover calculations and rendered interactions. All 79 Vitest tests, ESLint, TypeScript, and the production build passed.

**Live search.** The heatmap and radar role pickers and the radar skill search debounce filtering by 500 ms. Clearing resets results immediately. Enter applies the pending role query before selecting. Jobs title or company search also debounces typing by 500 ms and uses the applied filters. Submitting the form applies the latest input immediately. The [debounce tests](../web/src/shared/utils/useDebouncedSearch.spec.ts) cover typing, immediate reset, and timer cleanup.

**Role-by-skill heatmap.** The default view shows the first ten role groups by description coverage. Find or add a role searches every eligible group. Visible rows are alphabetical. Selecting a role adds it if needed, scrolls to it, and highlights its row. Every explicitly selected role gets a remove chip, including roles already visible by default. Removing a role updates the visible skill columns. Find or add a role can restore it. The [heatmap component tests](../web/src/features/market/MarketSkillRelationships.spec.ts) cover searches inside and outside the first ten. Fixture-backed Chrome checks at 500 and 1280 px verified row focus, appending, and dropdown layering above sticky headers.

### Phase 5 — Candidate profile and matching

- [x] [Session regression tests](../tests/test_api.py) verify that changing the allowed Google address invalidates previous sessions and malformed CSRF headers return 403.

**State:** Complete

**Exit gate:** Unsupported-claim and matching-quality thresholds pass on synthetic or anonymized evaluation data; cloud transmission remains disabled by default.

**Completed**

- [x] Preview bundled fictional CVs from plain text, PDF, and DOCX locally. The CLI defaults to text and accepts `--format pdf` or `--format docx`. See [document tests](../tests/test_candidate_documents.py).
- [x] Extract recognized skills from the sample CV with source lines and excerpts. See [extraction tests](../tests/test_candidate_profile.py).
- [x] Add an in-memory [Candidate editor](../web/src/features/candidate/CandidateProfile.vue) to review skills and edit experience, seniority, domain knowledge, goals, location, and work preferences.
- [x] Rank up to 20 current jobs by the share of tracked skills the candidate selected. Show matched skills, other mentions, and an attributed link to the latest healthy observation with usable description evidence.
- [x] Use preferred work setup to break skill-overlap ties and explain when the listed setup matches, differs, or is unspecified. See [ADR 0010](adr/0010-candidate-work-preference-ranking.md).
- [x] Verify baseline ranking and the work setup tie-breaker with [fictional PostgreSQL API fixtures](../tests/test_api.py). The user ran the Candidate page checks, including the work setup preference.
- [x] Show required and preferred skill mentions from explicitly labeled Jobicy lists, alongside their source headings. Apply migration 0013 and refresh Jobicy to classify current observations. See [ADR 0011](adr/0011-description-skill-priorities.md) and [extraction tests](../tests/test_skill_evidence.py).
- [x] Expand the versioned vocabulary with 19 technologies and check extraction on eight labeled fictional descriptions. See the [v4 evaluation](EVALUATION.md#skill-vocabulary-v4). Refresh Jobicy to apply v4 to stored description evidence.
- [x] Fix the market summary timeout after expanding the skill vocabulary. On 2,000 fictional jobs, the breakdown query fell from 6.89 s to 0.25 s and skill relationships from 4.14 s to 1.06 s, with identical results. The [API regression](../tests/test_api.py) checks a 2,000-job snapshot under the existing five-second statement limit.

- [x] Add an optional target seniority tie-breaker after skill overlap and work setup. Results explain the fit and identify whether the level came from the provider or job title. See [ADR 0012](adr/0012-candidate-target-seniority.md), the [API fixtures](../tests/test_api.py), and the [frontend spec](../web/src/features/candidate/utils/useCandidateMatches.spec.ts).

- [x] Verify target seniority in the browser. The Phase 5 review also corrected inline HTML matching and stopped skill priorities at list boundaries. Refresh Jobicy to apply v5 extraction to existing observations. See the [extraction regressions](../tests/test_skill_evidence.py).

- [x] Compare the candidate's optional location with the provider's applicant-location labels. When set, filter results to listings that explicitly name that location. The user verified the Germany filter in the browser. See [ADR 0013](adr/0013-candidate-geographic-eligibility.md) and the [API fixtures](../tests/test_api.py).

- [x] Apply the location filter before choosing a source observation and preserve alternatives across line breaks in skill priority lists. Refresh Jobicy to apply v6 extraction to existing listings. See the [API fixtures](../tests/test_api.py) and [extraction regression](../tests/test_skill_evidence.py).
- [x] Review fixes expanded description evidence to cover all 24 additional candidate-profile skills, so every selectable skill can participate in matching and role comparisons. Refresh Jobicy observations to apply v7 to current listings. See the [v7 evaluation](EVALUATION.md#candidate-skill-vocabulary-v7) and [extraction regression](../tests/test_skill_evidence.py).

**Remaining**

- [x] Implement [local CV import](adr/0017-local-cv-import.md) for signed-in candidates before expanding career guidance.
  - [x] Require an authorized session and CSRF token. Validate PDF/DOCX/ODT content and enforce parser resource limits.
  - [x] Extract skills with supporting excerpts using the existing catalog. Show a clear fallback for scans and unreadable files.
  - [x] Let candidates accept selected skills, add all skills or dismiss suggestions, preserve manual skills, and save only after review.
  - CV review actions use borderless add and dismiss icons with accessible labels and tooltips, including on hover; their behavior is covered in the [CV import UI tests](../web/src/features/candidate/CvImport.spec.ts).
  - [x] Test invalid files, access denial, cancellation, cleanup, and save/reload using synthetic documents.
  - [Parser tests](../tests/test_cv_import.py) cover PDF, DOCX, and synthetic ODT documents, malformed files, expansion limits and timeouts. [HTTP tests](../tests/test_api.py) exercise preview and explicit save/reload with a fake repository. [UI tests](../web/src/features/candidate/CvImport.spec.ts) and [cancellation tests](../web/src/features/candidate/utils/useCvImport.spec.ts) cover review and cleanup. The full backend suite passed (91 passed, 13 skipped); all 127 frontend tests passed. Frontend build and lint, plus Python Ruff and mypy checks, passed.
  - [x] Verify the signed-in CV upload flow in a browser. The user confirmed manual verification with a disposable signed-in profile.

- [x] Extend ranking with configurable work, seniority, and experience criteria, plus exact employment-type filtering. The API retains unknown seniority and experience as unspecified, while a selected employment type excludes listings without that exact label. Candidate-focused Vitest, Vue type checking, frontend lint, and focused Python regressions pass.
- [x] Complete evidence-backed career guidance for target roles, transitions, learning priorities, portfolio projects, interview prep, and career-path comparisons.
  - Added spacing between the transition ideas heading and its description in the [career action plan](../web/src/features/candidate/CareerActionPlan.vue).
  - Added a deterministic, session-only transition roadmap for each compared role: evidence-ranked skills that the candidate can select and reorder, and portfolio and interview exercises. The guidance links to attributed listing examples and flags small samples. See [career action plan](../web/src/features/candidate/CareerActionPlan.vue) and its [tests](../web/src/features/candidate/utils/useCareerRoadmap.spec.ts). Persistence and richer personalization are future work; AI-assisted guidance belongs to Phase 6.
  - Implemented the first role-path comparison slice: compare up to three role groups, show unselected skills with distinct-job counts, required/preferred evidence counts, and attributed listing examples. Comparisons prefer healthy sources and also use retained last-successful observations when a provider is degraded; the UI discloses the degraded-source count. This does not yet apply candidate location or work preferences. See [ADR 0025](adr/0025-degraded-source-career-evidence.md), the [PostgreSQL API regression](../tests/test_api.py), and the [candidate UI regression](../web/src/features/candidate/CandidateProfile.spec.ts).
  - The local role-search API now returns retained Data Engineer evidence from the degraded provider, and career guidance returns its attributed skills. All 160 frontend tests, production build/type-check, frontend lint, Python Ruff, and mypy passed. The focused seeded-PostgreSQL regression was skipped because `CAREERSIGNAL_TEST_DATABASE_URL` was not configured; the running local API provided the database-backed smoke check.
  - The Candidate page opens a searchable role picker with all eligible role groups; typing filters the list. Selected roles appear as removable labels. The help disclosure explains that this is aggregated role evidence, separate from the Job matches list. See the [candidate UI spec](../web/src/features/candidate/CandidateProfile.spec.ts).
  - Job matching and path comparison use inline, borderless icon actions with tooltips; the role clear-all action sits beside compare when three roles are selected. See the [candidate UI spec](../web/src/features/candidate/CandidateProfile.spec.ts).
- [x] Implement Google OIDC sign-in, allowlisted server-side authorization, CSRF-protected local profile persistence, and profile deletion. Store only structured fields and the Google subject; see ADR 0017 for the subsequent upload flow. See [ADR 0016](adr/0016-google-oidc-local-candidate-profiles.md), [migration 0014](../db/migrations/0014_candidate_profiles.sql), the [API regressions](../tests/test_api.py), and the [Candidate account UI](../web/src/features/candidate/CandidateProfile.vue).
  - Migration 14, restricted-role CRUD, and the authenticated profile HTTP round-trip passed against disposable PostgreSQL 17 with fake OIDC claims. The configured local database and live Google credentials were not used.
- [x] Review Phase 5 profile changes. [Account tests](../web/src/features/candidate/utils/useCandidateAccount.spec.ts) cover edits during saves and serialized sign-out. [API tests](../tests/test_api.py) cover disabled sign-in, junior experience boundaries, and PostgreSQL Go and R title filtering. The [smoke check](../db/smoke.sql) expects migration 14.
- [x] Share the padded skill and role picker. See [composable tests](../web/src/shared/utils/useChipSelect.spec.ts) and [shared selection tests](../web/src/shared/ChipSelect.spec.ts).
- [x] Use a searchable skill dropdown with removable chips, keyboard navigation and a chevron. See [component tests](../web/src/features/candidate/CandidateProfile.spec.ts).
- [x] Display selected titles as removable chips inside the candidate role search and clear the query after selection. See [component tests](../web/src/features/candidate/CandidateProfile.spec.ts).
- [x] Accept Enter during candidate role search for a single incoming match. See the [role picker regression](../web/src/features/candidate/CandidateProfile.spec.ts).
- [x] Support Enter for a unique skill suggestion or exact match. See the [keyboard regression](../web/src/features/candidate/CandidateProfile.spec.ts).
- [ ] [PR #5](https://github.com/myapos/career-signal/pull/5) PDF preview failed in CI because its Python build lacks `os.memfd_create`. The worker now uses an anonymous file in Linux shared memory, and the local CV suite passes, including extraction without `memfd_create`. The next CI run must verify the fix.
- [x] User confirmed live Google sign-in in both regular and private browser windows. See the [local OAuth setup and verification guide](google-sign-in.md).
- [x] Verify profile save, sign-out, reload after sign-in, and deletion with a disposable signed-in profile. The user confirmed these steps manually. Automated tests use fake identity claims. Google MFA is not enforced or verified by the application; any required second-factor guarantee needs an enforced Google policy or a separate MFA design.
- [x] Implement the deterministic current-listing skill-investment slice: compare exact distinct-job baseline and proposed-skill matches across selected target roles, show up to three attributed examples, and keep the profile unchanged. See [ADR 0018](adr/0018-current-listing-skill-counterfactual.md), the [read model](../src/careersignal/read_models.py), [API contract](../src/careersignal/api.py), [candidate UI](../web/src/features/candidate/CandidateProfile.vue), and [API/UI regressions](../tests/test_api.py).
  - Combined role-gap selections count each matching job once; the legacy single-skill request remains supported. The [API regression](../tests/test_api.py), [selection tests](../web/src/features/candidate/utils/useCandidateSkillInvestment.spec.ts), and [component regression](../web/src/features/candidate/CandidateProfile.spec.ts) cover the extension. All 106 backend tests passed against an isolated seeded PostgreSQL instance; 138 frontend tests passed, with fixture-backed browser checks for multi-role selection and removal.
  - The role skill lists and current-listing comparison use a responsive side-by-side layout, with a sticky result panel on wider screens. See the [candidate UI regression](../web/src/features/candidate/CandidateProfile.spec.ts). A fixture-backed browser check covered wide and narrow layouts, keyboard retry, and dark mode.
- [x] Paginate candidate job matches and each role's skills to explore in groups of five; pagination resets when results change. See the [pagination tests](../web/src/shared/PaginatedList.spec.ts).
- [x] Search the loaded job matches by title, company, or tracked skill, and search each role's skills to explore. See the [search tests](../web/src/shared/utils/useListSearch.spec.ts).
  - Final local review verification: 99 backend tests passed and 13 skipped; all 146 frontend tests, the production build, frontend lint, Ruff, and mypy passed. PostgreSQL-backed API and Phase 5 evaluation cases were skipped because their disposable database URLs were not configured for this run.
- [x] Review the staged Phase 5 changes: restore role-skill search, disclose that job search covers at most 20 loaded matches, and reject null characters in candidate filters before querying PostgreSQL. See the [candidate UI regression](../web/src/features/candidate/CandidateProfile.spec.ts) and [API regression](../tests/test_api.py). Review verification passed 115 backend tests against disposable PostgreSQL with the restricted app role, the separate Phase 5 evaluation, 146 frontend tests, the frontend build and lint, Ruff, and mypy. Browser interaction was not repeated for these fixes.
- [x] Decide to replace candidate-facing one- and two-year forecasts with evidence-based skill exploration. The existing current-listing comparison remains available; historical trends are future work subject to coverage, comparability and provider terms. Past trends must not be presented as reliable predictions. The [offline experiment](adr/0019-experimental-skill-scenarios.md) remains research only. See the [historical data investigation](historical-data-sources.md).
- [x] The [Phase 5 evaluation](EVALUATION.md#phase-5-exit-verification) passed. All ten fictional profiles met both top-ten targets. All 120 filtered results respected hard filters. The SQL evaluation checked 138 structured claims against fixture evidence; seven browser assertions checked the displayed fixture facts. Chrome verified target-role selection and removal. Local processing checks found zero outbound model requests. The synthetic listings reuse patterns across four roles.

The [Phase 5 roadmap](ROADMAP.md#phase-5--candidate-profile-and-matching) also tracks an optional semantic ranking experiment.

### Phase 6 — Agentic workflows and evaluation

**State:** In progress

**Exit gate:** Workflows recover from tool/model failures, non-AI operations remain available without a model, and agents cannot authorize external actions.

**Planned outcomes:** LLM gateway; grounded conversational assistant; justified LangGraph workflows; typed tools; conditional/parallel routing; checkpoints and resumability; verification and approval interrupts; streaming progress; execution debugging; Langfuse, prompt versioning, golden datasets, model comparisons, and regression evaluations.

**Completed initial slice**

- [x] The assistant sends question context and a typed filter schema to the configured LLM provider. Consented role searches also send bounded candidate job titles; other job fields and candidate profiles stay local.
- [x] The API validates model filters and selected title identifiers, then searches with local SQL; keyword-based interpretation post-processing has been removed.
- [x] Search results disclose applied filters and unsupported criteria, including the distinction between listing location and exact applicant eligibility.
- [x] Offline tests cover the gateway, filter contract, local application, and UI. An opt-in live interpretation evaluator is available.
- [x] Candidate match cards explain their deterministic role, skill, requirement, and preference evidence locally; no profile or listing data is sent to an LLM for these explanations.

**Verification and remaining work**

- The opt-in assistant interpretation evaluation ran against Cloudflare Workers AI (`@cf/google/gemma-4-26b-a4b-it`): after prompt refinement it scored 10/10 exact cases and 90/90 exact fields on two reported runs. This is evidence for the synthetic interpretation cases, not a guarantee of provider accuracy.
- The backend suite passed (188 passed, 15 skipped); the frontend suite passed (155 tests), as did build, lint, and Python typing checks. The synthetic title-selection SQL test passed separately against PostgreSQL in a read-only transaction.
- A CI failure exposed an incorrect expectation in the [synthetic PostgreSQL title-filter test](../tests/test_assistant.py): an observatory title should match, while a company-only phrase should not. The corrected test passed against local PostgreSQL in a read-only transaction; the backend suite passed 201 tests with 15 database-dependent tests skipped, and Ruff and mypy passed.
- Per-case live interpretation output and the score are documented in [EVALUATION.md](EVALUATION.md#phase-6-assistant-interpretation-evaluation); repeat runs remain opt-in because provider results may vary.
- The local [match explanation helper](../web/src/features/candidate/utils/explainCandidateMatch.ts) derives its text only from the existing match response and labels it as evidence, not a qualification assessment. Its unit and component tests passed (4 tests), and the frontend build and lint passed. A stateful AI workflow has not been added; first select a use case that warrants persistence or resumability.
- Cloud title matching is implemented under [ADR 0024](adr/0024-cloud-title-matching.md); it changes the previous question-only data boundary. Offline verification covers consent, bounded batches, invalid selections, and changed datasets; live evaluation of title selection and end-to-end search remains outstanding.
- Assistant-search recovery now preserves failed questions and offers an explicit retry only for network errors, server errors, and the candidate-set-changed response. It does not retry automatically; each retry uses a fresh idempotency key. Focused composable and component tests cover successful retry, retained input, non-retryable client errors, and retryable candidate/network failures.
- LangGraph workflows, persistent checkpoints/resumability, SSE progress, approval interrupts, and the execution view remain outstanding. Langfuse deployment/tracing, prompt versioning, model comparison, latency benchmarks, and the Phase 6 exit gate also remain outstanding.

**Exploration:** The [Phase 6 roadmap](ROADMAP.md#phase-6--agentic-workflows-and-evaluation) lists possible candidate-assistant use cases, including on-demand company research and draft previews. These ideas do not change the exit gate. Phase 7 owns saved, versioned application documents and recurring monitoring.

**Evidence:** [ADR 0020](adr/0020-phase-6-inference-and-workflow-order.md) records the initial provider decision and workflow order. The [LLM gateway](../src/careersignal/llm_gateway.py), [search API](../src/careersignal/api.py), [assistant UI](../web/src/features/assistant/JobAssistant.vue), and [interpretation evaluation cases](../scripts/evaluation/assistant_interpretation_cases.json) support the initial slice. [Gateway tests](../tests/test_llm_gateway.py), [search tests](../tests/test_assistant.py), and [UI tests](../web/src/features/assistant/JobAssistant.spec.ts) cover provider contracts, filter validation/application, consent, and attributed display. [ADR 0022](adr/0022-cloudflare-first-assistant-routing.md) records Cloudflare-first routing; [ADR 0023](adr/0023-openrouter-backup-on-missing-tool-call.md) records its narrow OpenRouter fallback.

- **Search-stage extraction:** The [assistant search service](../src/careersignal/assistant_search.py) now names the filter interpretation, candidate retrieval, title selection, and current-job query stages; [cache handling](../src/careersignal/assistant_cache.py) is separate. The [assistant tests](../tests/test_assistant.py) exercise stage order without FastAPI, consent checks, cache behavior, and existing HTTP outcomes. The backend suite passed 201 tests with 15 skipped; focused assistant and gateway tests, lint, formatting, and typing also passed. The live interpretation evaluation is reported above; end-to-end title-selection verification remains outstanding.
- **Filter-plan cache:** Validated plans are cached for 15 minutes by exact question context and provider configuration, while candidate titles, counts, and listings are read again. The [assistant search order and examples](../README.md#search-order) and [architecture sequence](ARCHITECTURE.md#10-llm-gateway-and-assistant-search) explain both API-local caches. [Assistant tests](../tests/test_assistant.py) cover cache hits, expiry, input/configuration changes, consent, invalid plans, provider failure, and fresh results; [UI tests](../web/src/features/assistant/JobAssistant.spec.ts) cover cached-interpretation attribution. The backend suite passed 198 tests with 15 skipped; frontend tests passed 155, and the build, lint, and Python checks passed. Browser and end-to-end live-provider verification remain outstanding. See [ADR 0024](adr/0024-cloud-title-matching.md).
- **Title-matching request reduction:** [ADR 0024](adr/0024-cloud-title-matching.md) records larger bounded batches, sequential aggregation into one exact local filter, and a 15-minute process-local cache. [Assistant tests](../tests/test_assistant.py) cover the 200-title boundary, byte limits, cache reuse, expiry, invalidation, consent, invalid selections, and changed listings; [gateway tests](../tests/test_llm_gateway.py) cover the output budget and truncation. The backend suite passed 194 tests with 15 skipped; frontend tests passed 155, and the build, lint, and Python checks passed. Live model accuracy and browser verification remain outstanding.
- [ADR 0021](adr/0021-cloudflare-workers-ai-fallback.md) recorded the initial OpenRouter-first fallback and is superseded by [ADR 0022](adr/0022-cloudflare-first-assistant-routing.md). Configured Cloudflare Workers AI is preferred for consented assistant searches; OpenRouter is used when Cloudflare is rate-limited or omits its required search tool call. The API can use Cloudflare without an OpenRouter key; OpenRouter backup requires that key. Focused offline tests cover Cloudflare-first routing, both backup triggers, consent/configuration gating, tool validation, and sanitized errors; live provider verification remains outstanding.
- Cloudflare search requests require all filter fields and use Workers AI's documented `tool_choice: "required"` form with parallel calls disabled. Missing tool calls trigger one OpenRouter attempt if configured, as recorded in [ADR 0023](adr/0023-openrouter-backup-on-missing-tool-call.md); other Cloudflare errors remain visible. If both providers fail, the safe error describes both failures without provider response content. [Gateway tests](../tests/test_llm_gateway.py) cover request shape and fallback behavior; live Cloudflare verification remains outstanding.
- A live Cloudflare diagnostic reported `finish_reason=length`, reasoning present, and no content or tool call. The gateway now requests thinking disabled for filter extraction, as recorded in [ADR 0022](adr/0022-cloudflare-first-assistant-routing.md). It logs only an allowlisted finish reason and response-structure flags with a diagnostic ID, without prompts, model output, or credentials. [Gateway tests](../tests/test_llm_gateway.py) cover the request and redaction; the fix still requires live verification.
- After a reported OpenRouter rate limit, the gateway now attempts one additional verified free model only for a recognized upstream shared-pool limit without a retry delay. It reports a fallback and does not automatically retry account-wide or unidentified limits. Deterministic [gateway tests](../tests/test_llm_gateway.py) cover those cases; live verification remains outstanding.
- Automatic model selection uses OpenRouter's free-model router and validates the actual returned model against the eligible catalog; the bounded fallback and rate-limit safeguards still apply. The assistant search and clear actions are grouped on the right, with the shared delete styling; frontend tests and build passed.
- Assistant consent remains selected for manually submitted searches until unchecked or the page is left; it is not stored. [Frontend tests](../web/src/features/assistant/utils/useJobAssistant.spec.ts) cover persistence, revocation, and failure.
- The assistant input supports Up/Down navigation through the current conversation's submitted questions, restoring the unsent draft and preserving multiline cursor movement. [Component](../web/src/features/assistant/JobAssistant.spec.ts) and [composable tests](../web/src/features/assistant/utils/useJobAssistant.spec.ts) cover keyboard behavior and history state.
- Repeated prior questions are deduplicated before sending assistant context, retaining the five most recent distinct questions. The [composable test](../web/src/features/assistant/utils/useJobAssistant.spec.ts) covers duplicate history and its limit; the targeted test and frontend build passed.
- For automatic selection, a model request returning 404 can fall back once to a catalog-verified free model when no retry delay is specified; pinned models and catalog failures are not retried. [Gateway tests](../tests/test_llm_gateway.py) cover the fallback and its bounds; live verification remains outstanding.
- When a model returns no search tool call, automatic selection can try a catalog-verified free model within the same two-attempt limit. Refusals and multiple tool calls do not trigger fallback; [gateway tests](../tests/test_llm_gateway.py) cover these cases. Live model verification remains outstanding.
- The assistant tool contract now includes the existing supported role-family filters and gives the model semantic descriptions for role, geography, and work-policy interpretation. Employer country is not treated as physical listing location and is disclosed as unsupported; the UI distinguishes applied role family, listing location, applicant eligibility, and explicitly unsupported criteria. [Backend regressions](../tests/test_assistant.py) and [assistant UI tests](../web/src/features/assistant/JobAssistant.spec.ts) cover the contracts. Added a seven-case, explicit-opt-in live evaluation for free-form interpretation at [the evaluation cases](../scripts/evaluation/assistant_interpretation_cases.json) and [runner](../scripts/evaluation/evaluate_assistant_interpretation.py). Provider interpretation remains variable and the live evaluation has not been run.
- Corrected the assistant boundary: the gateway passes each original question unchanged to the model, and the API now validates then applies its structured filters without keyword-based interpretation post-processing. Database rows stay local; only the model's typed filters reach deterministic SQL. [Gateway contract tests](../tests/test_llm_gateway.py) and [API pass-through tests](../tests/test_assistant.py) cover this behavior.

### Phase 7 — Applications and automation

**State:** Not started

**Exit gate:** Duplicate-execution tests, approval audit trails, dry runs, and simulated failure recovery pass.

**Planned outcomes:** Saved jobs; Kanban application history and response analytics; creation, review, saving, and versioning of grounded document/email drafts and attachments; version-controlled n8n workflows for recurring monitoring, reports, alerts, email and reminders; settings and notification preferences; approval-gated idempotent integrations.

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

### 2026-12-25

- The opt-in live assistant interpretation evaluation initially scored 5/10 exact cases (50%) and 81/90 fields; after clarifying role, geography, and unsupported-criteria instructions and disambiguating an employer-country fixture, the same Cloudflare model scored 10/10 exact cases and 90/90 fields in one rerun. This is a successful single run, not a provider reliability guarantee. See [evaluation notes](EVALUATION.md#phase-6-assistant-interpretation-evaluation) and the [gateway prompt contract tests](../tests/test_llm_gateway.py).
- Added a local-only [skill-extraction evaluation runner](../scripts/evaluation/evaluate_skill_extraction.py) for human-labeled, rights-cleared JSONL. It reports overall, per-source, and per-skill precision/recall/F1 without printing or transmitting descriptions. A broader real-description dataset has not yet been assembled or evaluated; the existing synthetic Phase 5 gate remains complete.
- With explicit consent, sampled 20 current Jobicy descriptions, generated draft labels with Cloudflare Workers AI, then assistant-reviewed disagreements and reran the extractor evaluation: 17/20 exact sets, 24 TP, 3 FP, 0 FN (precision 88.9%, recall 100%, micro F1 94.1%). This is exploratory assistant-reviewed evidence, not human-verified ground truth or a representative estimate; descriptions and labels remain mode-restricted and user-local. See [sample, results, and limitations](EVALUATION.md#assistant-reviewed-jobicy-description-sample--2026-12-25).
- Improved Phase 6 assistant interpretation without adding phrase-specific role or geography rules. The structured tool exposes the existing role-family filters, the prompt defines distinct listing-location and applicant-eligibility semantics, and results explain which filters were applied. Employer-country filtering is explicitly unsupported rather than being confused with listing location. The API now applies validated model filters without keyword-based interpretation post-processing. Added a synthetic, opt-in live evaluation; it was not run against a provider during this change.
- The user previously reported that live interpretation worked much better after the API stopped rewriting model filters. This is qualitative confirmation only and is distinct from the manual evaluation run noted above.
- Assistant search supports bounded alternative title substrings, matched with OR against the selected stored title and combined with other filters using AND. Results disclose the literal matching limitation; recent questions are again sent for follow-ups. See [assistant contracts](../tests/test_assistant.py), [database regression](../tests/test_dedup_repository.py), and [interpretation cases](../scripts/evaluation/assistant_interpretation_cases.json). The opt-in provider evaluation was later run manually, but no report or quantitative reliability result was recorded.
- A Sweden search showed that literal role alternatives excluded a stored full-stack title and that the model incorrectly marked counting unsupported. The tool guidance and [evaluation cases](../scripts/evaluation/assistant_interpretation_cases.json) now cover title variants and supported counts; see the manual evaluation note above for the limited provider confirmation.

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
