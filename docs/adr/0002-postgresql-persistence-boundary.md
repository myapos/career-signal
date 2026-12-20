# 0002 — Treat PostgreSQL as the persistence boundary

- Status: Accepted
- Date: 2026-12-20

## Context

The proposed stack names self-hosted Supabase. Supabase adds useful services, but coupling domain code to its client APIs would complicate tests, migrations, and alternate local deployments. Milestone 1 primarily requires relational integrity and queries.

## Decision

Use PostgreSQL schemas and migrations as the authoritative persistence contract. Access data through application repository ports and server-side SQL. Phase 1 uses local Supabase PostgreSQL and Studio. Supabase Auth and Storage are planned for later phases.

## Consequences

- The application stays compatible with Supabase while remaining testable against PostgreSQL.
- Supabase-specific capabilities require explicit ADRs and adapters.
- Direct browser access to internal tables is not part of the initial design.
- Phase 1 requires PostgreSQL and Studio for local development.

## Alternatives considered

- Supabase client everywhere: rejected because it leaks infrastructure concerns into core logic.
- SQLite for the MVP: rejected because PostgreSQL behavior, constraints, and future analytics are central to the milestone.
