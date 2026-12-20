# 0004 — Use staged, conservative, explainable deduplication

- Status: Accepted
- Date: 2026-12-20

## Context

False merges hide distinct openings and corrupt market statistics. Text similarity alone cannot reliably distinguish multiple vacancies with shared templates. AI decisions are hard to reproduce and can invent rationales.

## Decision

Separate duplicate candidate generation from merge decisions. Automatically merge only on calibrated, strong deterministic evidence with no veto signals. Store rule versions, feature evidence, confidence, and review state. Keep ambiguous candidates separate. Embeddings and AI assistance are planned only after a labeled evaluation demonstrates incremental value.

## Consequences

- Decisions are reproducible, auditable, and reversible.
- Early versions may retain more duplicates, which is an accepted bias.
- A labeled evaluation set and rule-version migration strategy are required.
- Similarity can prioritize review but cannot alone trigger a merge.

## Alternatives considered

- Description fingerprint only: rejected because templates and multi-location roles collide.
- Embedding or LLM-first resolution: rejected initially due to cost, nondeterminism, privacy, and absent evaluation evidence.
