# 0017 — Review locally extracted CV skills before saving

- Status: Accepted
- Date: 2026-12-24

## Context

[ADR 0016](0016-google-oidc-local-candidate-profiles.md) established sign-in
and profile ownership. The existing parser handles bundled fictional samples.
Phase 5 now includes personal CV import on the private installation.

## Decision

Require a signed-in, allowlisted account and CSRF validation before parsing.
Keep uploads disabled in the public demo. Accept one text-based PDF, DOCX, or
ODT. Bound request size, verify file signatures and structure, limit archive
expansion, reject encrypted or macro-enabled office documents, and isolate
parsing with time, memory and output limits.
Reject malformed, encrypted or unsupported files with safe messages.

Process files locally. Keep files, extracted text and evidence out of logs,
persistent storage and external services. Clean up temporary artifacts on
success, failure or timeout. Clear preview state on cancellation or sign-out.

Use the skill catalog to propose skills with supporting excerpts. Let users
review suggestions and add confirmed skills to their draft. Preserve existing
edits and require explicit save through the account-scoped profile API.

## Consequences

Candidates can still enter skills manually. Scanned documents need a text
version for this first release. Reopening evidence requires another import.

## Alternatives considered

Automatic profile replacement risks losing edits. Retaining documents for
later parsing would require additional storage and deletion controls.
