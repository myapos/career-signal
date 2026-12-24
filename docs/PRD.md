# Product Requirements Document

## 1. Summary

CareerSignal is a self-hosted application for technology-job intelligence and personal career decision support. It aggregates permitted job sources, produces defensible market statistics, and eventually matches a private candidate profile to opportunities and approval-gated workflows.

This document separates the long-term product vision from the first deliverable. The product is for personal use and portfolio demonstration, not multi-tenant commercial SaaS.

### Feature inventory

**Supported** describes features available in the current self-hosted application. **Planned** describes approved product scope. See the [roadmap](ROADMAP.md) for phase placement and the [status page](STATUS.md) for progress and verification.

| Area | Supported today | Planned |
|---|---|---|
| Job sources and refresh | Jobicy, Remote OK, and opt-in Jooble Greece with an operator-provided key. The local sync command and local dashboard refresh run providers in parallel, show outcomes, and link eligible listings to canonical jobs. Jobs and Market automatically start the first sync for the local API process. Local operators can also configure unattended refresh through an environment setting. | **Phase 7:** Provider settings, schedules, alerts, and n8n automation. |
| Job search and filters | Search title or company, paginate results, and combine filters for company, role title, skill in title, provider, location, work policy, seniority, employment type, observation age, and published pay by currency and period with an optional minimum. Pay filters compare matching currencies and pay periods. The Eligible locations filter is separate from listed location and uses explicit Jobicy labels. | **Phase 5:** Personalized ranking based on a reviewed candidate profile. |
| Job identity and evidence | Canonical job records link back to provider listings. Job details show the latest source links and observation history. The CLI supports reviewing duplicate candidates, applying verified merges, and reversing them. | **Phase 7:** Save jobs and connect them to application history. |
| Market intelligence | Deterministic work-policy, seniority, company, role-group, and skill breakdowns with sample size, observation windows, and links to matching jobs. Select multiple breakdowns to compare charts or tables. Advanced Stats shows packed bubbles, co-occurrence, a categorized skill treemap, a role-by-skill heatmap, and a role radar with a temporary, page-local candidate skill set. Skill counts use titles and available Jobicy descriptions. Heatmap and radar group related titles and disclose how many listings had usable descriptions. Charts link to matching jobs. Seniority uses explicit title markers when the provider value is missing or unknown, and ambiguous title ranges stay unknown. Published pay shows coverage and source mix by currency and pay period, with median and range of published minimums for groups of at least five jobs. Each group links to its jobs. Provider coverage shows health, freshness, retry timing when available, and missing fields. | Additional trends, comparisons, and charts follow the roadmap and evidence requirements. |
| Company watchlist | Save companies from job details, reopen their current listings, and remove saved companies. The list persists in the current browser. | Refresh controls and notifications follow the roadmap. |
| Dashboard | Separate Jobs, Market, and Watchlist pages, responsive layouts, and a light/dark setting. Drill-down filters are shareable through the URL. | Broader layout improvements can follow future UI/UX reviews. |
| Candidate and career intelligence | Fictional CV preview with reviewable skill evidence and local, editable drafts. Current jobs rank by tracked description skill overlap, with optional work setup, target seniority, and experience relevance to break ties. Candidates can filter by provider-listed applicant location and exact employment type; unknown employment types are excluded when a type is selected. Seniority explanations distinguish provider values from job-title inference. Match results show required and preferred skill mentions when a Jobicy listing supplies clear section headings. Candidates can compare up to three role groups using healthy current listings, distinct-job skill counts, explicit required/preferred evidence counts, and attributed examples. Career comparisons are market-wide and do not yet apply candidate preferences. | **Phase 5:** Local CV import, editable evidence-grounded profiles, explainable matching, skill gaps, career planning, and one- and two-year skill-investment scenarios. |
| AI assistance | Planned. | **Phase 6:** A capability-aware LLM gateway, local Ollama by default, opt-in eligible OpenRouter fallback, grounded assistance, bounded LangGraph workflows, and evaluations. |
| Applications and automation | Planned. | **Phase 7:** Saved jobs, application tracking, evidence-grounded drafts, version-controlled automations, alerts, and approval-gated external actions. |

Current provider snapshots include remote feeds and query-scoped Greek results. Broader EU and onsite/hybrid coverage remain rollout goals. Skill breakdowns count explicit title mentions in the current dataset. These limits apply when interpreting the results.

## 2. Problem

Job data is fragmented, inconsistent, duplicated, and short-lived. Existing discovery tools rarely explain why a role matches a candidate, while market summaries often obscure sampling bias. CareerSignal should create a trustworthy local dataset, show its coverage limits, and derive reproducible insights before adding generative AI.

## 3. Users and primary journeys

Initial user: a technically proficient self-hoster researching software-engineering roles.

Initial market coverage includes worldwide, European Union, and Greece-specific technology vacancies. Discovery is not restricted to remote work: remote, hybrid, onsite, and unknown work-policy records are all in scope. The provider portfolio must include at least one approved source that materially covers each geographic area, with two to three sources per area as a target where current terms, data quality, stability, and maintenance cost justify them. A provider may satisfy more than one coverage area; geographic labels do not require separate integrations when coverage overlaps.

English is the primary job-posting and normalization language because the target market is global. Greek postings are also accepted and must remain searchable and displayable, but Greek-specific extraction quality is best-effort in the first milestone and must not delay the English data foundation. The system preserves original text, records detected/declared language and confidence, and must not infer language solely from job location. Mixed English/Greek content is valid.

Long-term journeys:

1. Discover jobs across permitted sources and inspect their provenance.
2. Explore trends with visible coverage, freshness, and missing-data caveats.
3. Import a CV locally and review the extracted profile before accepting it.
4. See an evidence-grounded match explanation and skill gaps.
5. Simulate adding skills and recompute matches across complete job requirements.
6. Estimate the 1-year and 2-year career value of learning a specific skill.
7. Track applications and approve any external communication.

## 4. Goals

- Build a reliable canonical job dataset from heterogeneous sources.
- Make normalization, deduplication, matching, and analytics explainable.
- Preserve provider attribution, retention constraints, and source evidence.
- Operate locally without a paid service or an available LLM.
- Demonstrate production-minded AI and data engineering without unnecessary distribution.

## 5. Non-goals

- Scraping sites or bypassing provider controls.
- Autonomously submitting applications or sending messages.
- Claiming collected samples represent the entire labor market.
- Multi-tenancy, billing, public hosting, or high-scale distributed processing.
- Using an LLM as the source of truth for statistics or candidate facts.

## 6. MVP: data foundation (Milestone 1)

### Functional requirements

- `FR-1` Define a provider-neutral interface for discovery, pagination/cursors, health, attribution, and declared capabilities.
- `FR-2` Ingest from two approved, documented public API/RSS providers plus a deterministic fake provider.
- Provide optional Jooble Greece ingestion in Milestone 1 using an operator-supplied key, subject to provider terms review.
- Milestone 1 supports on-demand ingestion through the CLI and an API trigger when available. Dashboard page loads read the latest stored results and provider status through the read API, using pagination for job lists.
- `FR-3` Store ingestion runs and source records with provider identity, external ID, retrieval time, payload version/hash, canonical URL, and retention metadata.
- `FR-4` Normalize supported fields into canonical jobs without destroying raw provenance.
- `FR-5` Normalize titles, locations, work policy, employment type, seniority, company identity, dates, salary, currency, and skills with explicit unknown states.
- `FR-6` Generate duplicate candidates through exact source IDs, canonical URLs, ATS/requisition IDs, and content fingerprints.
- `FR-7` Automatically merge only high-confidence deterministic matches. Persist ambiguous candidates for later review and never merge solely on description similarity.
- `FR-8` Make ingestion idempotent and support updates, reposts, staleness, and expiration without erasing history.
- `FR-9` Provide SQL/Python quality checks for completeness, uniqueness, referential integrity, freshness, invalid values, and duplicate rates.
- `FR-10` Expose a minimal read-only API or CLI for run status, provider health, canonical jobs, source provenance, and quality results. The exact interface is an implementation decision.
- `FR-11` Report provider health through the Milestone 1 API or CLI, including rate-limited/quota-exhausted state, detection time, last success, retry/reset time when known, and coverage impact. Phase 4 shows the same status in the dashboard.
- `FR-12` Exclude a rate-limited provider's records from the current combined dataset until a successful post-reset synchronization. Preserve lawful historical observations for provenance and prior snapshots, explicitly marked as inactive rather than silently deleting or presenting them as current.
- `FR-13` Re-admit a recovered provider after a successful synchronization and include its fresh observations in current results and subsequent trend windows. Preserve the earlier outage as a visible coverage gap.
- `FR-14` Display provider attribution and an approved link-back for every source record, following the provider's current terms and branding rules.

### Non-functional requirements

- Reproducible local startup and migration from an empty database using local Supabase PostgreSQL and Studio. Auth and Storage are planned for later phases.
- No mandatory cloud account or LLM.
- Typed boundaries and validated configuration.
- Bounded concurrency, timeouts, retries with jitter, and provider-aware rate limiting.
- Structured logs with run/correlation IDs and redaction.
- Synthetic fixtures; tests make no live external calls by default.
- Timestamps stored in UTC; original timezone/precision retained where useful.
- Quality thresholds fail CI only when stable, deterministic fixtures are involved.

### MVP acceptance criteria

The initial provider portfolio is sufficient for Milestone 1. Broader EU onsite and hybrid coverage is a goal for later provider expansion. Report observed coverage by country and work policy.

- Starting from an empty database, one documented command applies migrations and runs the ingestion demo.
- Re-running identical fixtures creates no additional source or canonical job records.
- The same vacancy from two fixtures resolves to one canonical job with two source records when a strong key exists.
- Similar but distinct vacancies remain separate.
- Every canonical field can be traced to a source record or deterministic transformation.
- Provider outage, rate-limit, malformed payload, and partial-page cases are covered by tests.
- A simulated `429` excludes the provider from current results, records the exclusion in the dataset snapshot, and reports the reason and recovery timing when known through the API or CLI. Healthy providers continue operating, and a successful recovery sync restores the affected provider.
- A quality report shows record counts, freshness, missing-field rates, and deduplication outcomes by source.
- Retention behavior is documented and testable.

## 7. Planned product features

- **Market intelligence:** deterministic aggregates, dataset caveats, ECharts/D3 dashboard, coverage and freshness.
- **Candidate intelligence:** local PDF/DOCX/ODT parsing, reviewed structured profile, explainable matching, skill gaps, simulations.
- **Agent workflows:** LangGraph only for stateful, bounded reasoning; checkpoints, verification, streaming progress, evaluation.
- **Automation:** n8n for schedules and integrations, not reasoning or duplicate business logic.
- **Applications:** saved roles, statuses, grounded drafts, reminders, explicit approval and idempotent external actions.

### Feature requirements by area

These requirements describe the intended capabilities as each area matures. The feature inventory above identifies what is available today. The roadmap controls implementation order.

- **Job discovery and search:** user-configurable providers, company watchlists, scheduled and on-demand discovery, and filters for title, skills, company, location, seniority, salary, employment type, work policy, geographic eligibility, source, and freshness. Results expose original links, contributing source records, saved-job state, and personalized ranking when a reviewed candidate profile exists.
- **Market intelligence and visualization:** canonical-job counts, companies, skills, roles, seniority, locations, work policies, employment types, published salary distributions, historical trends, emerging skills, hiring activity, co-occurrence, technology-stack groupings, comparisons, coverage and freshness. Views include accessible tables and justified interactive charts with filters, tooltips, and drill-down to underlying jobs.
- **Candidate intelligence:** PDF/DOCX/ODT import, reviewed profile editing, technical skills, experience, seniority, domain knowledge, goals, preferred conditions, remote/location preferences, evidence-bound extraction, unsupported-claim checks, and local-only processing by default.
- **Explainable matching and career intelligence:** configurable deterministic scoring, required/preferred skills, experience and seniority relevance, geographic/employment eligibility, explicit unknowns, optional evaluated semantic signals, component explanations, skill gaps, target-role and transition analysis, learning priorities and roadmaps, portfolio projects, interview preparation, and evidence-grounded career-path comparisons. Scores are not hiring probabilities.
- **AI assistance and workflows:** grounded conversational job, CV, market, company, and career assistance; contextual follow-ups; privacy-aware history; citations to records; streaming; typed tools; conditional and parallel routing; verification; bounded loops; checkpoints; resumability; recovery; human interruptions; structured outputs; and execution visualization. Deterministic application services remain preferred when reasoning is unnecessary.
- **Automation and applications:** version-controlled n8n workflows for ingestion, company monitoring, alerts, weekly reports, notifications, email, and reminders; saved jobs; Kanban application tracking and history; grounded documents and email drafts; attachments; response tracking and analytics; explicit approval; dry runs; and idempotent external actions.
- **Configuration and operations:** provider/API-key settings, Ollama and optional external model endpoints, model selection, fallback/privacy policies, schedules, notification preferences, watchlists, retention settings, operational health/quality dashboards, pipeline debugging, prompt versioning, golden evaluation datasets, model comparison, latency benchmarks, and regression reports.
- **Portfolio evidence:** schema and workflow diagrams, synthetic datasets, evaluation reports, exported automation workflows, screenshots, demonstration video, and installation/configuration guides produced alongside the relevant phases.

Employer intelligence is planned only from permitted sources. Initial scope is company hiring activity and evidence-grounded research from CareerSignal's own dataset. Ratings, employee-review analysis, work-life balance, culture, interview experiences, and third-party compensation estimates require an explicitly approved source before they can be activated; CareerSignal will not synthesize an opaque employer-reputation score.

### Skill investment simulation

CareerSignal will let a candidate ask a counterfactual question such as: “If I learn Ruttle, a hypothetical emerging programming language, how might my market position change one and two years from today?” The simulation compares the candidate's reviewed baseline profile with an otherwise identical profile containing the proposed skill. It evaluates incremental value rather than assigning a universal value to the skill.

The result should include:

- Change in addressable vacancies and explainable match scores.
- Current demand level, demand growth, geographic distribution, work-policy distribution, and employer concentration for the skill.
- Salary uplift only when sufficiently complete and comparable salary evidence exists; otherwise it must say that no defensible salary estimate is available.
- Skill adjacency: how well the proposed skill complements the candidate's existing skills, target roles, seniority, and location constraints.
- Estimated learning effort supplied or approved by the user, so benefit can be compared with time and opportunity cost.
- One-year and two-year low/base/high scenarios, confidence level, sample size, source mix, data freshness, and the assumptions that drive each scenario.
- A plain-language explanation of why the estimate changes, which evidence supports it, and which evidence is missing.

Future functional requirements:

- `FR-SIM-1` Accept a reviewed candidate profile, one proposed skill, an as-of date, target markets/roles, and optional learning-time assumptions.
- `FR-SIM-2` Compute baseline and counterfactual opportunity sets using the same dataset snapshot, filters, and matching model so the isolated difference is the proposed skill.
- `FR-SIM-3` Produce separate one-year and two-year scenario ranges rather than a single guaranteed prediction.
- `FR-SIM-4` Base projections on deterministic, versioned time-series features and documented statistical models. An LLM may explain results but must not invent demand, salary, probability, or forecast values.
- `FR-SIM-5` Handle emerging-skill cold starts explicitly. When direct history is insufficient, use clearly labelled proxy evidence such as related technologies, ecosystem growth, and adoption signals; never present a proxy forecast as observed job demand.
- `FR-SIM-6` Suppress or downgrade forecasts when coverage gaps, provider outages, small samples, employer concentration, taxonomy ambiguity, or salary missingness make the result unreliable.
- `FR-SIM-7` Backtest forecast methods on historical snapshots and report calibration/error by horizon, skill maturity, geography, and role family before presenting forecasts as decision support.
- `FR-SIM-8` Preserve the simulation inputs, dataset snapshot, feature/model versions, assumptions, and evidence so the result is reproducible and can later be compared with actual outcomes.

This feature is decision support, not a promise of employment, compensation, or future demand. “Candidate value” must be expressed as specific measurable outcomes and uncertainty—not as a single opaque human-worth score.

### Inference availability policy

- Ollama is the default generation and embedding provider.
- OpenRouter may provide a generation fallback using models currently offered without usage charges, but only when cloud fallback is explicitly enabled.
- Free-model availability, quotas, identifiers, context limits, and capabilities are runtime configuration because providers may change them.
- Requests are classified by data sensitivity before routing. CV content, candidate profiles, application materials, contact details, and other personal data remain local unless the user explicitly approves the specific cloud-capable workflow.
- Cloud fallback is not transparent: the API and user interface must expose which provider/model handled a request and why fallback occurred.
- If no eligible provider is available, AI functionality fails safely while deterministic ingestion, analytics, search, and matching remain operational.

## 8. Success measures

Initial measures are engineering and data-quality measures, not user growth:

- Fixture deduplication precision/recall, reported separately by rule and dataset.
- Idempotent re-ingestion rate of 100% on deterministic fixtures.
- Source-to-canonical provenance coverage of 100% for exposed fields.
- Ingestion success, partial failure, latency, freshness, and provider error rates.
- Normalization unknown/error rates by field and provider.
- Zero network access in unit tests and zero sensitive fixtures in the repository.

Targets for real-world deduplication must be set only after a labeled evaluation set exists.

## 9. Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Provider terms or schemas change | Integration or retention becomes invalid | Capability/terms registry, adapter isolation, contract fixtures, periodic review |
| False duplicate merges | Corrupt analytics and hide opportunities | Conservative thresholds, reversible decisions, candidate queue, labeled evaluation |
| Description retention is prohibited | Loss of evidence or functionality | Field-level retention policy, hashes/excerpts where permitted, purge jobs |
| Self-hosted Supabase is operationally heavy | Slows first milestone | Use PostgreSQL as the domain boundary; enable only required Supabase services |
| Skill taxonomy becomes a hidden project | Delays value and creates false precision | Start with versioned aliases and unknowns; evaluate before ontology expansion |
| Local models are weak or unavailable | Unreliable enrichment | Non-AI core, validated outputs, opt-in enrichment, deterministic fallbacks |
| Sample bias is mistaken for market truth | Misleading decisions | Always show source mix, time window, coverage, missingness, and sample size |
| Emerging-skill forecasts create false certainty | Candidate invests time based on weak or fashionable signals | Scenario ranges, cold-start labels, minimum evidence thresholds, backtesting, concentration metrics, and reproducible assumptions |

## 10. Implementation approval and data policies

The selected provider portfolio, rollout tiers, and excluded sources are maintained in [PROVIDERS.md](PROVIDERS.md). Providers that prohibit the intended job-search service are removed rather than worked around. Provider selection remains subject to a fresh official-terms review immediately before each adapter is implemented.

Starting implementation requires explicit approval. Verify provider requirements against current official documentation at implementation time.

Raw API responses are processed transiently by default. Cache full descriptions for up to 24 hours where provider terms permit caching. Apply any shorter provider limit and skip the cache when permission is unclear. Historical trends may retain normalized fields only where the provider permits retention and analysis.

### Demo data policy

The live public demo uses real listings from approved providers that permit public display. It follows each provider's attribution, link-back, caching, and retention requirements. Tests and reproducible setup use fictional fixtures, including any sample dataset committed to Git.

### Access policy

The initial local installation is accessible only from the host computer. Phase 5 includes fictional previews and an [authenticated PDF/DOCX/ODT import](adr/0017-local-cv-import.md). Candidates review suggested skills before saving. Raw files and extracted text are transient. OAuth 2.0-based sign-in and authorization are required before enabling real CV uploads or persistent candidate profiles. The public demo runs separately with job data.
