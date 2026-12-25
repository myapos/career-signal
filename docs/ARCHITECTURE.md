# Architecture

## 1. Architectural stance

CareerSignal should start as a modular monolith deployed as a small set of processes. The data volume and personal-use context do not justify microservices. Logical boundaries still matter: provider changes, persistence choices, and AI frameworks must not leak into the domain.

The architecture uses ports and adapters with four principal layers:

- **Domain:** canonical job/source concepts, normalization values, duplicate evidence, policies.
- **Application:** ingestion, canonicalization, quality reporting, queries, and later matching use cases.
- **Adapters:** job providers, PostgreSQL repositories, HTTP API, CLI, LLM providers, document parsers.
- **Runtime:** API process, worker process, scheduler/integration process, database, and observability.

## 2. Context and containers

```mermaid
flowchart LR
  U[Single local user] --> W[Vue web app - later]
  W --> A[FastAPI]
  C[CLI / n8n schedules] --> A
  A --> P[(PostgreSQL / Supabase)]
  A --> Q[Worker]
  Q --> J[Documented job APIs and RSS]
  Q --> P
  A -. opt-in .-> L[LLM gateway]
  L -. future .-> O[Ollama]
  L -. explicit consent; backup after Cloudflare rate limit .-> X[OpenRouter]
  L -. explicit consent; preferred when configured .-> CF[Cloudflare Workers AI]
  A -. traces .-> F[Langfuse - later]
```

For Milestone 1, the required runtime is PostgreSQL, an API/CLI surface, and a worker. Queue technology is intentionally undecided; a database-backed job table or direct CLI invocation is sufficient initially.

## 3. Ingestion flow

```mermaid
sequenceDiagram
  participant S as Scheduler/CLI
  participant I as Ingestion service
  participant P as Provider adapter
  participant DB as PostgreSQL
  S->>I: start(provider, query, policy)
  I->>DB: create ingestion_run
  loop bounded pages
    I->>P: fetch_page(cursor)
    P-->>I: source items + next cursor
    I->>DB: upsert source records
    I->>I: normalize + validate
    I->>DB: create/update canonical jobs
    I->>DB: record duplicate evidence/decision
  end
  I->>DB: complete run + metrics/checkpoint
```

Transactions should be page- or batch-scoped. A failed later page must not invalidate earlier committed pages; the checkpoint records a safe resume position. Provider calls are outside database transactions.

## 4. Core data model

The exact schema will be defined in migrations. The conceptual model is:

```mermaid
erDiagram
  PROVIDER ||--o{ INGESTION_RUN : executes
  INGESTION_RUN ||--o{ SOURCE_RECORD : retrieves
  CANONICAL_JOB ||--o{ JOB_SOURCE_LINK : has
  SOURCE_RECORD ||--o| JOB_SOURCE_LINK : contributes
  SOURCE_RECORD ||--o{ FIELD_PROVENANCE : supplies
  CANONICAL_JOB ||--o{ FIELD_PROVENANCE : exposes
  CANONICAL_JOB ||--o{ DUPLICATE_CANDIDATE : left_job
  CANONICAL_JOB ||--o{ DUPLICATE_CANDIDATE : right_job
  CANONICAL_JOB ||--o{ JOB_SKILL : requires
  SKILL ||--o{ JOB_SKILL : classifies
```

Important distinctions:

- `source_record` represents a provider observation and is unique by provider plus stable external identity/version strategy.
- `canonical_job` represents the best current view of one vacancy.
- `job_source_link` makes the many-observations-to-one-vacancy relationship explicit.
- `field_provenance` records the source and transformation version for facts exposed on a canonical job.
- `duplicate_candidate` stores evidence, score, rule version, state, and reversible decision. Canonical merges should use aliases/redirects rather than destructive deletion.
- Company identity needs aliases and source-specific identifiers; a normalized name alone is not a safe key.

Process raw responses transiently by default. Cache full descriptions for up to 24 hours where permitted and apply any shorter provider limit. Retain permitted payload hashes, retrieval metadata, normalized fields, and deletion timestamps after payload content expires.

## 5. Provider port

A provider adapter should expose metadata and behavior rather than pretend every source has identical features:

```text
ProviderCapabilities
  authentication, filters, pagination, salary, description,
  stable_ids, updated_since, rate_limit, retention/attribution notes

JobProvider
  describe() -> ProviderDescriptor
  health_check() -> HealthResult
  fetch_page(query, cursor) -> ProviderPage[ProviderJob]
```

The unified discovery service validates requested filters against capabilities and reports unsupported filters. It owns timeout, retry, concurrency, quota, and checkpoint policies; adapters own protocol and payload mapping. Provider DTOs never become domain models.

Provider availability is explicit state: `healthy`, `degraded`, `rate_limited`, `quota_exhausted`, `disabled`, or `misconfigured`. A `429` or confirmed quota exhaustion opens the provider circuit, records `Retry-After` or the known reset time, and removes that provider's observations from the current active dataset. The Milestone 1 API or CLI reports the exclusion, last successful sync, expected recovery when known, and coverage impact. The Phase 4 dashboard shows the same status. A successful synchronization after the boundary closes the circuit and re-admits the provider. Historical source records and immutable dataset snapshots remain available where retention policy permits, but current queries must not silently fall back to stale records.

Trend computations use time-bounded dataset snapshots with provider-coverage metadata. Once recovered, a provider contributes fresh observations to new snapshots and trend windows. The system does not conceal the outage by rewriting prior snapshots; an explicit recomputation, if supported later, creates a separately versioned result.

## 6. Normalization

Normalization is deterministic, versioned, and repeatable:

1. Validate and minimally map the provider record.
2. Normalize strings, URLs, dates, locations, currencies, employment/work policies, and titles.
3. Resolve controlled vocabulary aliases while retaining the original value.
4. Extract structured fields using deterministic rules first.
5. Persist value, confidence/quality flag, transformation version, and provenance.

Unknown, absent, not-applicable, and parse-error should not be collapsed into the same state. LLM enrichment, when later introduced, produces suggestions with evidence and model metadata; it never silently replaces sourced facts.

## 7. Deduplication

Deduplication separates candidate generation from decisions:

1. Same provider and stable external ID: update the observation, not a new job.
2. Canonicalized application URL or extracted ATS/requisition key: strong candidate.
3. Versioned fingerprint over conservative normalized fields: strong only when discriminating fields agree.
4. Lexical similarity blocked by company, location/work policy, title family, and active time window: ambiguous candidate.
5. Embeddings or AI review: planned only after evaluation demonstrates incremental value, and never the sole automatic merge signal.

Rules emit reason codes and feature values. Automatic merge thresholds are calibrated on labeled fixtures. Negative evidence (different requisition IDs, locations, employment types, or simultaneously active distinct URLs) can veto a merge. Reposts are represented explicitly rather than assumed to be the same active vacancy.

## 8. Persistence and Supabase

PostgreSQL is the persistence contract. Application code uses repository ports and ordinary SQL/migrations; it should not depend on Supabase-specific client behavior. Phase 1 uses local Supabase PostgreSQL and Studio. Phase 5 uses Google OpenID Connect for identity while candidate profile records remain in local PostgreSQL. The API owns the OAuth flow and session; Google tokens and email are not retained. Supabase Auth and Storage remain deferred. See [ADR 0016](./adr/0016-google-oidc-local-candidate-profiles.md).

`pgvector` is planned only if semantic retrieval demonstrates measurable benefit. Migrations should be tool-driven, reviewed SQL, forward reproducible, and reversible where data safety permits. Row-level security becomes relevant when an authenticated client accesses Supabase directly; the preferred initial design keeps database access behind the API.

## 9. API and execution model

- FastAPI: configuration/health, read models, ingestion control, and later SSE progress.
- Worker: provider I/O and data processing with bounded parallelism.
- Vue: later consumes versioned REST contracts; it does not query internal tables directly.
- n8n: later triggers stable API operations and notifications; it does not implement normalization or deduplication.
- Manual CLI and API triggers and the optional local scheduler invoke the same provider operation with shared quota enforcement. Page loads read stored data. Jobs and Market request a first run when the API process has none. The coordinator reuses its latest run for overlapping first-run requests. The single-worker local API holds recent refresh progress and coalesces overlapping triggers. Provider snapshots and canonical links are persisted separately in PostgreSQL.
- LangGraph: later coordinates bounded stateful reasoning and approval interrupts; ordinary ingestion remains deterministic application code.

## 10. LLM gateway and assistant search

The gateway separates generation and embeddings and routes by declared capabilities. Its policy includes local-only data classes, explicit cloud opt-in, validated structured output, timeouts, retries, usage accounting, and no-provider fallbacks. For assistant search, configured Cloudflare Workers AI is preferred and OpenRouter is the rate-limit backup; users without Cloudflare configuration continue to use OpenRouter. Ollama remains a future option. Sensitive prompts are denied external routing unless a user-approved policy allows the specific operation. See [ADR 0022](adr/0022-cloudflare-first-assistant-routing.md).

The assistant sends the original question context and the typed filter schema
to the selected model. It does not send stored job records. The model returns
an untrusted structured filter proposal; the API validates it and applies the
validated fields unchanged. PostgreSQL remains responsible for filtering,
counting, and retrieving stored listings.

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant UI as Vue assistant
    participant API as Local API
    participant Gateway as LLM gateway
    participant CF as Cloudflare Workers AI
    participant OR as OpenRouter free model
    database DB as Local PostgreSQL

    User->>UI: Submit free-form question(s) with consent
    UI->>API: Question context and idempotency key
    API->>Gateway: Original question context
    alt Cloudflare configured
        Gateway->>CF: Prompt, original text, and filter schema
        Note over Gateway,CF: No stored jobs or candidate profile data
        alt Rate limit or missing tool call; OpenRouter configured
            Gateway->>OR: One free-model backup request
            OR-->>Gateway: Tool call or typed provider error
        else Other Cloudflare outcome
            CF-->>Gateway: Tool call or typed provider error
        end
    else Cloudflare not configured
        Gateway->>OR: Prompt, original text, and filter schema
        OR-->>Gateway: Tool call or typed provider error
    end
    Gateway-->>API: Tool arguments and provider/model metadata
    API->>API: Validate the proposal; do not reinterpret filters
    API->>DB: Count and fetch using validated filters
    DB-->>API: Matching stored listings and count
    API-->>UI: Applied filters, results, unsupported criteria, attribution
    UI-->>User: Display filters, results, and provider/model
```

The assistant-search routing order is:

1. Use the configured Cloudflare Workers AI model when the search has explicit cloud consent and the operator has confirmed the Workers Free/no-billing-method condition.
2. If Cloudflare returns a rate limit, use an eligible OpenRouter free model when configured and the request's data classification permits external processing.
3. Otherwise return a typed provider-unavailable result; never bypass privacy policy or silently select a paid model. Future local Ollama routing requires its own configuration and capability checks.

Model IDs and free-tier status are configuration discovered or verified at operation time, not assumptions embedded in business logic. Routing records the selected provider/model, fallback reason where applicable, latency, validation result, and usage metadata without logging sensitive prompt content. Generation and embedding fallback policies remain separate because a model suitable for text generation may not supply compatible embeddings.

Prompt injection defenses are architectural: untrusted content is data-delimited, tools have narrow typed inputs, tool authorization is independent of model text, loops are bounded, and a verification node checks claims against evidence.

## 11. Security and privacy

- Bind the initial local installation to loopback. Require sign-in for persisted candidate profiles and any future CV uploads. The fictional candidate preview remains transient. Run the public demo separately with job data.
- Use an operator-configured Google email allowlist, server-side authorization, a signed HttpOnly SameSite=Lax session, and CSRF validation for state-changing requests. Store only the Google subject as the local identity key; keep structured profile data in local PostgreSQL. See [ADR 0016](./adr/0016-google-oidc-local-candidate-profiles.md).
- Use least-privilege database roles and secret injection outside version control.
- Validate and size-limit all external payloads and later document uploads.
- Sanitize HTML before persistence/rendering and prevent server-side URL fetching by default.
- Redact logs and traces; do not send CV content to Langfuse or cloud models by default.
- Model retention/purge policy by data class and provider.
- Require approval and idempotency keys for every external side effect.

## 12. Observability and testing

Initial telemetry: structured logs, provider/run metrics, latency, retries, records seen/accepted/rejected, normalization error rates, duplicate decisions, and freshness. OpenTelemetry-compatible instrumentation is preferred; Langfuse is added specifically for AI traces later.

Test layers:

- Unit: value objects, normalization, fingerprints, scoring, policy.
- Contract: each provider against recorded, legally redistributable or synthetic fixtures.
- Integration: repositories and migrations against real PostgreSQL.
- Pipeline: deterministic end-to-end ingestion and quality report.
- Later: API, browser, AI evaluation, prompt-injection, and approval-flow tests.

## 13. Proposed repository structure

```text
apps/
  api/                    # FastAPI composition root
  worker/                 # ingestion worker composition root
  web/                    # Vue application (later)
packages/
  careersignal-domain/    # entities, values, policies; no frameworks
  careersignal-app/       # use cases and ports
  careersignal-providers/ # provider adapters
  careersignal-ai/        # gateway/workflows (later)
db/
  migrations/
  seeds/
  quality/
infra/
  compose/
  supabase/
  n8n/
docs/
  adr/
  diagrams/
fixtures/
tests/
  integration/
  contract/
  e2e/
```

Package boundaries may initially live under one Python workspace; separate publishable packages are not required. The structure communicates dependency direction, not a mandate for packaging overhead.

## 14. Decisions still open

- Provider and geography scope.
- Migration, Python packaging, and background execution tools.
- Taxonomy source and multilingual strategy.

The accepted decisions should be recorded as ADRs before implementation.
