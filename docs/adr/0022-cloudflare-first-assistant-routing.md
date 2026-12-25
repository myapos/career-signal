# 0022 - Prefer Cloudflare Workers AI for assistant search

- Status: Accepted
- Date: 2026-12-25

## Context

[ADR 0020](0020-phase-6-inference-and-workflow-order.md) established
OpenRouter as the initial provider, and [ADR 0021](0021-cloudflare-workers-ai-fallback.md)
added Cloudflare Workers AI as a rate-limit fallback. OpenRouter's free quota
has proven unreliable for repeated assistant testing. The operator has
verified that the Cloudflare account is on Workers Free with no billing method.

## Decision

For each assistant search with explicit cloud consent, prefer Cloudflare
Workers AI when its account ID, API token, and
`CAREERSIGNAL_CLOUDFLARE_FREE_PLAN_CONFIRMED=true` are configured. Use the
fixed `@cf/google/gemma-4-26b-a4b-it` model and the existing validated
`search_jobs` tool contract. For Cloudflare's Chat Completions endpoint,
request `tool_choice: "required"` and disable parallel tool calls. Cloudflare's
model schema also permits a named-function object; neither form guarantees
that a live request will return a tool call. A live response reached the
output-token limit with reasoning present and no tool call. Request
`chat_template_kwargs.enable_thinking: false` for this bounded filter
extraction, using the [model input schema](https://developers.cloudflare.com/workers-ai/models/gemma-4-26b-a4b-it/sync-input.json);
verify the behavior against the live provider.

If Cloudflare is not configured, use OpenRouter as the available provider.
If Cloudflare returns a rate-limit response or omits the required
`search_jobs` tool call, try OpenRouter once as a backup, provided an
OpenRouter API key is configured. Do not switch providers for other
Cloudflare failures, including authentication errors, refusals, unsupported
tools, malformed arguments, or transient non-rate-limit errors. Do not retry
an exhausted Cloudflare quota through any paid model. If OpenRouter is
unavailable or also fails, return a safe provider error. [ADR 0023](0023-openrouter-backup-on-missing-tool-call.md)
records this narrow extension.

The same per-search cloud AI consent covers both providers. The operator
confirmation is an attestation, not a plan check; keep it enabled only for a
standard Workers Free account with no billing method attached. Results
identify the actual provider and model, and explain when OpenRouter was used
after Cloudflare was rate-limited or omitted the search tool call. Candidate
profiles and CVs remain out of assistant search requests.

## Consequences

Configured Cloudflare accounts receive the first request and consume their
shared Workers AI Neuron allocation. OpenRouter remains available as a
backup for rate limits and missing tool calls, but other Cloudflare errors
remain visible rather than being silently hidden by another provider. Users
without Cloudflare configuration continue to use OpenRouter. Offline tests
use synthetic provider responses; live provider checks remain opt-in.

## Alternatives considered

- Keep OpenRouter first and Cloudflare as a rate-limit fallback: rejected
  because OpenRouter's free quota made repeated testing unreliable.
- Fall back to OpenRouter on every Cloudflare failure: rejected because it
  would obscure Cloudflare authentication, configuration, and response errors.
- Disable OpenRouter entirely: rejected because it remains a useful
  independent backup when Cloudflare reports a rate limit.
