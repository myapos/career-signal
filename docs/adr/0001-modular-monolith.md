# 0001 — Start with a modular monolith

- Status: Accepted
- Date: 2026-12-20

## Context

CareerSignal spans ingestion, analytics, personal data, and AI workflows, but it is a single-user local application with unknown load. Splitting these capabilities into services early would add deployment, networking, data-consistency, and observability costs before boundaries are validated.

## Decision

CareerSignal is maintained by a single developer. A modular monolith keeps deployment and maintenance manageable as the application grows.

Build one repository and one logical application with strict domain/application/adapter boundaries. Deploy separate API and worker processes only where execution characteristics require it; they share PostgreSQL and versioned application contracts.

## Consequences

- Local installation and transactional behavior remain understandable.
- Boundaries can be tested without distributed infrastructure.
- Modules must avoid cross-layer imports and shared-table shortcuts.
- A component may be extracted later when scaling, security isolation, or ownership provides evidence.

## Alternatives considered

- Microservices: rejected initially because operational cost exceeds demonstrated benefit.
- Single undifferentiated application: rejected because it would couple providers, frameworks, and domain policy.
