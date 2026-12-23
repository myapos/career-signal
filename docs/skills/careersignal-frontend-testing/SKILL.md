---
name: careersignal-frontend-testing
description: Write or review CareerSignal Vue and Vitest tests for composables, frontend state, and UI regressions.
---

# Frontend testing and review

- Keep extracted frontend helpers and composables in the owning feature’s `utils/` directory, with shared helpers in `web/src/shared/utils/`. Use `types/` for type declarations shared across modules. Keep module-local types private and keep runtime code in its owning module. Place Vitest specs next to the code under test. Use `*.spec.ts` filenames and start every `it` or `test` name with `should`, followed by the expected behavior.
- Keep mocks inside the relevant `describe` suite. Install spies in `beforeEach` or in the individual test, configure behavior per test, and restore them after each test. A `vi.mock` call is hoisted even when written inside `describe`. Use a scoped spy or inject a fake dependency when isolation is needed.
- Test state transitions and derived values directly through their composable. For lifecycle or watcher behavior, mount a minimal harness or use an effect scope and clean it up. Keep component or browser tests for rendered behavior such as keyboard navigation, focus, dialog controls, and accessible names.
- Use fictional responses and controlled promises or fake timers for asynchronous flows. Review whether assertions would catch the reported regression, including stale responses, failed requests, retries, or cleanup where those behaviors apply.
- During review, check the filename and test name conventions, mock scope and cleanup, coverage of changed behavior, and the thin-component boundary in the [frontend skill](../careersignal-frontend/SKILL.md). Fix confirmed issues within scope unless the review is read-only.
- Run `npm --prefix web test` and `npm --prefix web run build`. Report any browser behavior that remains unverified.
