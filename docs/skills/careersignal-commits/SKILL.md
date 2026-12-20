---
name: careersignal-commits
description: Prepare focused CareerSignal commits and write scoped Conventional Commit messages with relevant issue or ADR references.
---

# Commits

Use `type(scope): imperative summary`. Pick the type by the purpose of the change and the scope by the owning area. Use a short lowercase scope, such as `providers`, `db`, `dedup`, `api`, `web`, `infra`, `skills`, or `adr`. Use a provider name when the change applies only to its adapter.

| Type | Use |
|---|---|
| `feat` | New capability |
| `fix` | Behavior correction |
| `refactor` | Internal restructuring with behavior preserved |
| `docs` | Documentation and decision records |
| `test` | Test-only changes |
| `build`, `ci`, `chore` | Build and dependencies, CI workflows, or repository maintenance |
| `perf`, `style`, `revert` | Performance changes, formatting-only changes, or a reversal |

Examples:

- `feat(jooble): add optional Greece ingestion`
- `fix(dedup): preserve separate employer requisitions`
- `docs(adr): accept the modular monolith`
- `chore(skills): add commit guidance`

Add a body when the decision or trade-off needs context. Reference an actual issue or ADR when it helps trace the change, such as `Refs: #42` or `Refs: ADR 0004`. Use `Closes #42` only when closing that issue is intended. For a breaking change, use `!` after the scope and a `BREAKING CHANGE:` footer that describes the impact and migration.

Before committing:

1. Inspect `git status --short` and `git diff --cached`. Preserve existing staged work and select explicit paths or hunks within the requested scope.
2. Keep one coherent change per commit. Include its companion tests, migrations, and docs when they support the same change.
3. Check the staged files for credentials, personal CVs, provider dumps, and unrelated changes. Run `git diff --cached --check` and the relevant project checks.
4. Create a commit only when requested. Afterward, verify the commit subject and remaining worktree status.
