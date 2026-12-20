---
name: careersignal-implementation
description: Implement approved CareerSignal changes within the current phase and accepted architecture.
---

# Implementation

Read the current phase in `docs/STATUS.md`, the relevant roadmap outcomes, and accepted ADRs. Follow the implementation gate in `AGENTS.md`.

Identify the owning module, inputs, outcome, and consistency boundary before editing. Keep Python use cases callable without FastAPI. Use repository ports at actual persistence boundaries and scope transactions to the data that must change together. Test operations directly for domain behavior and through PostgreSQL or HTTP when those boundaries are under test.

- Share one ingestion operation across CLI, API, and scheduler. Keep provider I/O in adapters and persistence behind repository ports.
- Use migrations as the PostgreSQL contract. Phase 1 uses local PostgreSQL, Studio, and fictional seed data.
- Preserve source observations and reversible merge evidence. Apply provider retention, attribution, and quota rules before publishing results.
- Verify the changed entry point against its phase gate and link the evidence in project status.
