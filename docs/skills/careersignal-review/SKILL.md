---
name: careersignal-review
description: Review CareerSignal changes for correctness, data integrity, architecture drift, provider compliance, and privacy, and fix confirmed bugs in scope.
---

# Code review

Read the requested scope and relevant ADRs. Trace changed behavior through its normal entry point to downstream consumers.

- Check migration compatibility, retries, source provenance, false merges, and stale provider data in current counts.
- Check attribution, link destinations, retention, and personal-data routing. Check request logs for credential exposure, including keys carried in URL paths.
- For Vue changes, check the [thin-component boundary](../careersignal-frontend/SKILL.md) and its colocated composable tests.
- Check regression coverage for concrete failure modes introduced by the diff.
- Fix confirmed, in-scope bugs during the review. Use the smallest change that addresses the cause, add a focused regression test when needed, and run the relevant checks. Preserve the staged index unless the user asks to restage the fixes.
- Honor explicit read-only or findings-only requests. Report architectural trade-offs and optional improvements separately. Seek direction for fixes that require a material scope change.
- Summarize the bugs fixed and their verification. List unresolved findings by severity with file, line, impact, and fix direction. Disclose verification gaps.
