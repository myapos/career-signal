# CareerSignal

CareerSignal is a local-first, open-source career and job-market intelligence platform. Its long-term goal is to combine multi-source job discovery, explainable candidate matching, market analytics, and approval-gated career workflows in a production-quality reference implementation.

The project is currently in **architecture review**. No application features or dependencies have been added yet. The first approved milestone will build only the job-data foundation.

## Product principles

- Local-first and private by default; CV data must not leave the machine without explicit configuration and consent.
- Documented APIs and RSS feeds only—no scraping, private API reverse engineering, or authentication bypasses.
- Deterministic parsing, statistics, matching, and routing where an LLM is not necessary.
- Preserve source provenance and provider terms; do not assume full descriptions may be retained indefinitely.
- Conservative deduplication: false merges are more damaging than missed duplicates.
- Human approval before sending email, submitting an application, or disclosing personal data.
- Useful non-AI behavior when no model provider is available.
- Incremental milestones with measurable acceptance criteria.

## Proposed architecture

CareerSignal will begin as a modular monolith with independently testable adapters and workers:

```text
Documented APIs / RSS
          │
          ▼
 Provider adapters → raw source records → normalization → duplicate candidates
          │                                      │              │
          └──────── attribution/health ──────────┘              ▼
                                                     canonical jobs + provenance
                                                                │
                                                         PostgreSQL/Supabase
```

FastAPI will expose use cases, PostgreSQL will be the system of record, and a separate worker process will run ingestion jobs. Vue will be introduced only after the data foundation is demonstrably reliable. LangGraph, n8n, vector search, and LLM enrichment are planned for later phases and begin only when a concrete workflow and its evidence justify them.

See [the product requirements](docs/PRD.md), [architecture](docs/ARCHITECTURE.md), [provider portfolio](docs/PROVIDERS.md), [provider compliance review](docs/PROVIDER_COMPLIANCE.md), [roadmap](docs/ROADMAP.md), and [current project status](docs/STATUS.md).

## Initial milestone

Milestone 1 will deliver:

- Reproducible local Supabase PostgreSQL and Studio infrastructure.
- A canonical job model separated from immutable or minimally transformed source records.
- A provider contract plus two low-friction public API/RSS adapters and deterministic fixtures.
- Normalization and staged, explainable duplicate detection.
- Database migrations, retention metadata, provider-run tracking, and quality checks.
- Unit and integration tests for normalization, provenance, idempotency, and duplicate decisions.

It explicitly excludes the frontend, CV ingestion, matching, agents, n8n workflows, embeddings, and external LLM calls.

## Status and decisions needed

Before implementation begins, review the open decisions in the PRD—especially initial provider selection, data retention, target geography, and authentication before CV features.

## Repository map (planned)

```text
apps/          API, worker, and later web application
packages/      Python domain/application/provider packages
infra/         Compose, Supabase, observability, and n8n configuration
db/            Migrations, seeds, and SQL quality checks
tests/         Cross-package integration, contract, and end-to-end tests
docs/          Product, architecture, roadmap, ADRs, and diagrams
fixtures/      Synthetic and provider-contract test data
```

## Contributing and agent guidance

Development has not started. Read [AGENTS.md](AGENTS.md) before making changes. Never commit secrets, personal CVs, provider dumps, or data whose terms do not permit redistribution.

## License

CareerSignal's code is licensed under [Apache-2.0](LICENSE). See [NOTICE](NOTICE) for project attribution. Third-party job listings remain subject to their providers' terms.

If you host a modified version, please credit CareerSignal in your About page.
