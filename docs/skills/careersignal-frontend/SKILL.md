---
name: careersignal-frontend
description: Add CareerSignal Vue dashboard or application features while preserving API boundaries, accessibility, and provider coverage disclosures.
---

# Frontend feature

Use the planned Vue, TypeScript, Vite, and Pinia stack. Keep view-local state in an owning feature composable instantiated by the component. Reserve shared stores for state used across views. Consume the versioned FastAPI contract and map its states into the UI.

Keep theme tokens, base styles, and UI patterns shared across components in `web/src/style.css`. Keep feature styles in the owning Vue component’s scoped style block.

Use the `@/` alias for imports within `web/src`, including tests and type-only imports.

Read stored results on page load. Treat explicit refresh as an ingestion request. Cover loading, empty, stale, partially available, and failed states. Show freshness, coverage gaps, provider attribution, and original links where relevant.

Verify keyboard and focus behavior, accessible names, and status indicators that work without relying on color. Test visible behavior with fixture-backed responses.

Prefer icon buttons with concise tooltips for lightweight utility actions instead of repeated text buttons, while keeping the accessible label explicit and primary actions clearly textual.

Prefer icons without backgrounds or borders. Preserve visible keyboard focus and communicate selected states without relying on color alone.

Keep Vue components thin. Use their script blocks for typed props and emits, template refs, composable wiring, and direct presentation bindings to tested helpers. Move state transitions, watchers, asynchronous workflows, and derived view models into feature-local `utils/use*.ts` composables. Put reusable pure calculations in typed utility functions. Keep simple template expressions, static labels, and native element wiring close to the markup. Give each new composable a colocated spec and preserve component coverage for the rendered interaction.
