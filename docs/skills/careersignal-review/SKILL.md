---
name: careersignal-review
description: Review CareerSignal changes for correctness, data integrity, architecture drift, provider compliance, and privacy.
---

# Code review

Read the requested scope and relevant ADRs. Trace changed behavior through its normal entry point to downstream consumers.

- Check migration compatibility, retries, source provenance, false merges, and stale provider data in current counts.
- Check attribution, link destinations, retention, and personal-data routing. Check request logs for credential exposure, including keys carried in URL paths.
- Check regression coverage for concrete failure modes introduced by the diff.
- Report findings first, ordered by severity, with file and line, impact, and fix direction. Disclose verification gaps. Apply fixes when requested.
