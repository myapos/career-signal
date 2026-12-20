# 0003 — Separate source observations from canonical jobs

- Status: Accepted
- Date: 2026-12-20

## Context

One vacancy may appear through multiple providers, while one provider may update or repost it. Collapsing ingestion directly into a single job row loses attribution, makes merges hard to reverse, and prevents provider-specific retention.

## Decision

A canonical job represents one distinct employer vacancy announcement, which may advertise multiple hires. Each provider observation retains its source identity and links to the canonical job when strong evidence supports the match.

Persist provider observations as source records and link them many-to-one to canonical jobs. Record field-level provenance and transformation versions for exposed canonical facts. Preserve merge aliases and decisions rather than destructively deleting canonical identities.

## Consequences

- Analytics can count canonical jobs while reporting source coverage.
- Updates, conflicts, deletion, and retention can be handled by source.
- Storage and queries are more complex than a single job table.
- Canonical field selection requires explicit precedence and freshness policies.

## Alternatives considered

- One row per provider result: rejected because it inflates analytics and obscures duplicates.
- One mutable job row with source columns: rejected because it loses observation history and provenance.
