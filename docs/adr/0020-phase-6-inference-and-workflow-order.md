# 0020 - Start Phase 6 with explicitly configured OpenRouter

- Status: Accepted
- Date: 2026-12-24

The initial OpenRouter provider priority for assistant search is amended by
[ADR 0022](0022-cloudflare-first-assistant-routing.md). This ADR's
provider-agnostic gateway and privacy principles remain in effect.

## Context

The previously documented routing policy assumed an available Ollama host.
No local Ollama instance is currently available. The initial workflow should
be conversational job search; company research and candidate-specific
assistance are desired later in Phase 6.

## Decision

Use OpenRouter as the explicitly configured initial generation provider, with
cloud access enabled deliberately and restricted to eligible free models.
Verify free pricing and required capabilities at operation time; do not
silently route to paid models. Keep a provider-agnostic gateway so Ollama can
be added later. Generation and embedding policies remain separate; this
decision does not require an embedding provider or vector database.

For automatic job-search planning, use OpenRouter's free-model router and
verify the returned model against the free, tool-capable catalog, with
zero-price routing limits. An explicitly configured eligible free model remains
available as an alternative.

Start with conversational search over existing job and market services. Use
typed, bounded tools and cite source records; deterministic services remain
responsible for search and counts. Keep non-AI operations usable when the
model is unavailable. Later Phase 6 steps may add the candidate-assistant
features listed in the roadmap and on-demand company research using approved,
permitted web sources, with citations and retrieval dates. Choose retrieval
and storage methods based on those sources and evaluation, rather than
assuming embeddings are necessary.

Candidate profiles, CVs, and application materials remain local by default.
Cloud processing of personal data requires explicit approval for the specific
capability. External research requests require explicit approval; agents cannot
approve their own actions. Treat retrieved material as untrusted data and
respect source access and retention terms.

## Consequences

Free models can change or become unavailable, and quotas can constrain
workflows. The application must report the provider and model, handle failures
and rate limits, and avoid sending sensitive prompts to logs or traces.
Model selection and tool calling must be evaluated using reproducible fixtures;
live provider checks are opt-in. This decision revises the previous
Ollama-first routing policy without requiring an Ollama installation.
