# 0021 - Add a consented Cloudflare Workers AI fallback

- Status: Superseded by [ADR 0022](0022-cloudflare-first-assistant-routing.md)
- Date: 2026-12-25

## Context

[ADR 0020](0020-phase-6-inference-and-workflow-order.md) selects OpenRouter
free models as the initial generation provider. OpenRouter's free daily
account limit can make the assistant unavailable even when its model catalog
contains eligible models. The user approved Cloudflare Workers AI as a
fallback and requested one capability-level cloud consent rather than
provider-specific checkboxes.

Cloudflare documents a [10,000-Neuron daily free allocation and 00:00 UTC
reset](https://developers.cloudflare.com/workers-ai/platform/pricing/),
[OpenAI-compatible chat completions](https://developers.cloudflare.com/workers-ai/configuration/open-ai-compatibility/),
and [function calling for selected models](https://developers.cloudflare.com/workers-ai/features/function-calling/).
The [model catalog entry](https://developers.cloudflare.com/workers-ai/models/gemma-4-26b-a4b-it/)
lists `@cf/google/gemma-4-26b-a4b-it` as supporting function calling and zero
data retention.

## Decision

This decision was superseded by [ADR 0022](0022-cloudflare-first-assistant-routing.md),
which makes configured Cloudflare Workers AI the first provider for assistant
search and uses OpenRouter only after a Cloudflare rate limit. The consent,
configuration, model, and free-plan safeguards recorded here remain in effect.

The original decision was to keep OpenRouter as the primary provider and use
Cloudflare Workers AI on OpenRouter rate limits only when all of these
conditions hold:

- The individual search request carries explicit cloud AI consent for this
  search capability.
- `CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_API_TOKEN` are configured.
- `CAREERSIGNAL_CLOUDFLARE_FREE_PLAN_CONFIRMED=true` is explicitly set by the
  operator.

Call Cloudflare's OpenAI-compatible chat-completions endpoint directly with
the fixed `@cf/google/gemma-4-26b-a4b-it` model. Apply the same bounded
`search_jobs` tool contract and validate its result before querying local
listings. Do not fall back for OpenRouter authentication/configuration errors,
invalid tool output, or other non-rate-limit failures. Do not choose a paid
model or retry an exhausted Cloudflare quota.

The Cloudflare confirmation setting is an operator attestation; the API
cannot verify the account's billing plan. Set it only for the standard
Workers Free plan with no billing method attached. Workers Paid usage above
the included daily allocation can incur charges. The application must disclose
the 10,000-Neuron limit and midnight UTC reset and must never claim that the
configuration flag itself guarantees a free account.

The interface asks for one explicit cloud AI consent for search interpretation.
It discloses that requests may be routed to another configured provider when
needed and identifies the provider and model in results. It sends the search
questions to Cloudflare only when this consent is active and the OpenRouter
request is rate-limited. Candidate profiles and CVs remain out of these
requests.

## Consequences

The fallback provides an independent free quota, but cannot guarantee
availability or tool-call quality. Cloudflare usage consumes the account's
shared daily Neuron allocation; other Cloudflare workloads may exhaust it.
When the Workers Free quota is exhausted, the request fails and can be retried
after reset. The result identifies the provider, model, and fallback reason.

Provider terms and model capabilities must be rechecked before broader use.
Contract tests use synthetic responses; live provider checks remain opt-in.

## Alternatives considered

- Keep OpenRouter as the only provider: simplest, but leaves the assistant
  unavailable after its account-level free quota is exhausted.
- Route all requests through Cloudflare: rejected for now because OpenRouter
  remains the accepted initial provider and existing users have consented to
  that route, not Cloudflare.
- Add fallback without cloud consent for search interpretation: rejected
  because it would silently send questions to an external provider.
- Use Workers Paid: rejected for this free-only fallback because usage above
  the free allocation is billable.
- Add local Ollama: remains a future option; no local host is currently
  available.
