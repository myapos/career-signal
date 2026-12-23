---
name: careersignal-frontend
description: Add CareerSignal Vue dashboard or application features while preserving API boundaries, accessibility, and provider coverage disclosures.
---

# Frontend feature

Use the planned Vue, TypeScript, Vite, and Pinia stack. Keep view-local state in the owning component and reserve shared stores for state used across views. Consume the versioned FastAPI contract and map its states into the UI.

Keep theme tokens, base styles, and UI patterns shared across components in `web/src/style.css`. Keep feature styles in the owning Vue component’s scoped style block.

Use the `@/` alias for imports within `web/src`, including tests and type-only imports.

Read stored results on page load. Treat explicit refresh as an ingestion request. Cover loading, empty, stale, partially available, and failed states. Show freshness, coverage gaps, provider attribution, and original links where relevant.

Verify keyboard and focus behavior, accessible names, and status indicators that work without relying on color. Test visible behavior with fixture-backed responses.
