---
name: careersignal-testing
description: Design and run deterministic CareerSignal migration, provider-contract, and regression tests.
---

# Testing

Choose the smallest test layer that exercises the behavior. Use fictional fixtures, fake clocks for cooldowns, and deterministic provider doubles.

- Verify changed migrations and seeds against empty local PostgreSQL.
- For adapter changes, test applicable paging, malformed responses, quota exclusion, and recovery. Verify healthy sources continue contributing.
- Include same-vacancy fixtures that preserve both source links and nearly identical distinct vacancies that stay separate.
- Test retention expiry and permitted history with a controlled clock.
- Report the tests run and any checks blocked by missing tooling or services.
