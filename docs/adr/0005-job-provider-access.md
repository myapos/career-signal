# 0005 — Job provider access and EU coverage

- Status: Accepted

## Decision

CareerSignal supports both public feeds and authenticated providers. Operators may create provider accounts and supply their own keys where needed. Jobicy and Remote OK remain available without credentials. Jooble Greece remains optional in Milestone 1.

Evaluate EuroJobs.ai first for broader EU onsite and hybrid tech coverage. Confirm live coverage by country and work mode, document allowed retention and public display, and verify attribution and fair-use requirements before enabling live ingestion. Preserve the provider's listing and application links.

Keep keys in ignored local environment files or server-side deployment secrets. Operators may inject deployment credentials manually or through Jenkins. Missing credentials disable the corresponding integration.

## Consequences

Existing rejected sources stay rejected under the current review. Credentialed candidates still require a provider-specific review of terms, quotas, and coverage.
