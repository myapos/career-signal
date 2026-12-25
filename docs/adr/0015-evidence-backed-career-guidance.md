# 0015 — Derive career path guidance from current job evidence

**Status:** Accepted for Phase 5; source inclusion amended by [ADR 0025](0025-degraded-source-career-evidence.md)

Compare up to three role groups using the existing deterministic title
normalization. Select one source per canonical job, preferring healthy sources and then the
newest source with usable description skill evidence. Healthy sources remain
preferred; a last-successful source retained while its provider is degraded may
contribute when no healthy source is selected for that canonical job. Report
the role sample, description coverage, and degraded-source count alongside
distinct-job counts for each skill. See ADR 0025 for the disclosure contract.

Count a skill as required or preferred only when the listing contains that
skill under an explicitly recognized section. Keep unclassified mentions
unclassified. Provide attributed source links as examples for each skill and
order unselected skills by explicit required evidence, then listing frequency.
Role counts are market-wide and do not apply candidate location, work setup,
or employment preferences.
These counts are descriptive evidence, not hiring probabilities, qualification
assessments, or guarantees about learning outcomes. Candidate selections remain
transient and local; this capability does not enable profile persistence or
cloud processing.
