---
name: careersignal-provider-integration
description: Add or update a CareerSignal job provider using documented APIs or feeds, verified reuse terms, and the shared ingestion contract.
---

# Job provider integration

Read the provider strategy, compliance register, and ADRs 0003–0005. Verify the supported endpoints, reuse and retention terms, attribution, authentication, stable IDs, paging, data freshness, and quotas before enabling live ingestion. Record uncertainties and leave unsupported capabilities unavailable.

Keep external response types and credentials inside the adapter. Map provider errors into shared availability states and redact secrets. Use idempotent writes and distinguish an expired job from an omitted record on a partial or failed fetch.

Apply the shared rate-limit exclusion and recovery rules. Test that healthy sources still contribute and that the recovered source returns only after a successful sync. Keep tests deterministic and credential-free.
