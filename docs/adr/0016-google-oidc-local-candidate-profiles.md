# 0016 — Use Google OIDC for local candidate profiles

- Status: Accepted
- Date: 2026-12-24

## Context

Phase 5 currently uses a fictional, transient candidate profile. The next step
adds sign-in and local persistence for structured candidate data. The product
is a host-local personal application, not multi-tenant SaaS. Real CV files are
not part of this change.

## Decision

- Authenticate through Google's OpenID Connect authorization-code flow in the
  API, using a supported OIDC client library and only the `openid` and `email`
  scopes.
- Authenticate Google identity only; do not claim that a second factor was
  required or verified. Any MFA guarantee needs an enforced external identity
  policy or a separately approved application MFA design.
- Require a verified Google email that matches an operator-configured
  allowlist. Keep the client secret, session-signing secret, and allowlisted
  address in local environment configuration.
- Store only the provider subject as the local account key. Do not retain
  Google tokens, email, or profile claims.
- Persist one reviewed, structured candidate profile per local account in
  PostgreSQL. Do not store original CV files or send profile content to Google.
- Keep authorization in the API. Use a signed, HttpOnly, SameSite=Lax session
  cookie and CSRF validation for state-changing requests. Profile queries are
  scoped to the authenticated local account.
- Deleting a profile deletes its structured data and local account mapping,
  then clears the session. The UI requires explicit confirmation.
- Keep the bundled fictional profile transient and available for demonstration.
  Do not enable real CV uploads in this change.

## Consequences

Google credentials and an allowlisted verified email are required to use
persistent profiles. Without them, the sample remains usable and profile
endpoints do not accept unauthenticated access. Candidate profile fields remain
on the local PostgreSQL instance; Google is used only to establish identity.
The deployment must use a strong session secret and HTTPS with secure cookies
when accessed beyond loopback. This integration does not inspect or enforce
Google MFA state; deployments must not treat a successful sign-in as proof
that a second factor was used.

## Alternatives considered

- Supabase Auth and Storage: deferred because the current deployment keeps
  application data behind the API and stores profiles locally.
- Persist Google access or refresh tokens: rejected because the application
  needs identity only, not Google API access.
- Persist uploaded CV documents: deferred until a separate upload-security
  and retention decision.
