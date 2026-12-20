# CareerSignal

CareerSignal is a local-first, open-source career and job-market intelligence platform. Its long-term goal is to combine multi-source job discovery, explainable candidate matching, market analytics, and approval-gated career workflows in a production-quality reference implementation.

Phase 1, the local data foundation, is complete. Phase 2 covers provider ingestion and normalization.

## Local database

Copy `.env.example` to `.env` and set a local database password. Then run:

```sh
docker compose up -d db meta studio
docker compose run --rm migrate
docker compose run --rm migrate -f /work/seed.sql
```

Open Studio at http://127.0.0.1:55300. PostgreSQL listens on localhost port 55432 by default, using database and user `postgres`. Migrations and fictional seed data can be applied again to the same database. Stop the services with `docker compose down` to keep the database volume.

## Python development

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and run these commands from the repository root. uv manages the local virtual environment using the checked-in lockfile.

```sh
uv sync --locked --python 3.12 --extra dev
uv run --no-sync ruff check .
uv run --no-sync ruff format --check .
uv run --no-sync mypy
uv run --no-sync pytest
```

Set `CAREERSIGNAL_TEST_DATABASE_URL` to a connection URL for your seeded local PostgreSQL database to run the repository integration test. Without that setting, pytest skips the database test. CI supplies a disposable database.

Set `CAREERSIGNAL_DATABASE_URL` in your shell to check database readiness with `uv run --no-sync python -m careersignal db-health`. The command writes a JSON event to standard error and exits with a nonzero status when the database or initial migration is unavailable. The event excludes the connection URL.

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

See the [project status](docs/STATUS.md) for phase progress and verification evidence.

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

Read [AGENTS.md](AGENTS.md) before making changes. Never commit secrets, personal CVs, provider dumps, or data whose terms do not permit redistribution.

## License

CareerSignal's code is licensed under [Apache-2.0](LICENSE). See [NOTICE](NOTICE) for project attribution. Third-party job listings remain subject to their providers' terms.

If you host a modified version, please credit CareerSignal in your About page.
