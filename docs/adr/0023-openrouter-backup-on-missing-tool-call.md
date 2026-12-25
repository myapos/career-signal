# 0023 - Use OpenRouter when Cloudflare omits the search tool call

- Status: Accepted
- Date: 2026-12-25

## Context

[ADR 0022](0022-cloudflare-first-assistant-routing.md) made configured
Cloudflare Workers AI the preferred assistant-search provider and limited
OpenRouter backup to Cloudflare rate limits. Live testing showed that
Cloudflare can return a successful response without the required `search_jobs`
tool call, which prevents the assistant from running a search.

## Decision

Keep Cloudflare first. If its response contains no `search_jobs` tool call,
try OpenRouter once when the request has explicit cloud consent and an
OpenRouter API key is configured. Preserve the existing OpenRouter free-model
and output-validation policies. The result identifies OpenRouter as the
provider and explains that Cloudflare omitted the tool call.

Do not use this backup for Cloudflare authentication or configuration errors,
refusals, unsupported tools, malformed tool arguments, or other non-rate-limit
provider errors. Do not make an extra Cloudflare retry, since it consumes
additional Workers AI quota without assurance of a valid call. If OpenRouter
is not configured or cannot serve the request, return a sanitized error.

The existing per-search cloud AI consent covers both providers. A fallback
request is sent only after Cloudflare has already received that search.

## Consequences

The assistant can recover from the observed missing-tool-call failure while
keeping Cloudflare as the default and avoiding unnecessary Cloudflare retries.
The Cloudflare request still consumes its normal quota before OpenRouter is
tried. If both providers fail, the sanitized error retains both failure
reasons without including provider response content. Deterministic tests
verify routing and safe errors; live provider behavior remains variable.
