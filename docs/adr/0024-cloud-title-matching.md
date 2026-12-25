# 0024 - Match candidate job titles with cloud AI

- Status: Accepted
- Date: 2026-12-25

## Context

Literal title alternatives miss relevant titles when a model omits a variant.
The user chose cloud-based title matching over maintained local title rules or
showing only a broader, separately labelled search.

## Decision

With explicit assistant consent, search may send candidate job-title text and
question context to the configured cloud provider for role matching. Candidate
titles come from the current local listings after non-role filters are applied.
Do not send other job fields, candidate profiles, or CVs. Job titles themselves
may contain identifying information and are untrusted provider data.

Bound a search to 200 distinct titles. Send up to 200 titles per batch, with
at most 12,000 UTF-8 bytes of title text in each batch. If the search bound is
exceeded, ask the user to narrow the search rather than report a partial count.
The model selects only supplied title identifiers; validate every identifier
before applying exact selected-title filters locally. Fail explicitly on
provider or validation errors. The model's selections are probabilistic and
must be disclosed alongside the actual provider and model.

Cache validated batch selections in local process memory for at most 15 minutes
of reuse, with a bounded entry count. Cache keys use a process-secret keyed
digest of exact question context, candidate titles and provider configuration;
entries store identifiers and attribution, not question or title text.
Changes to these inputs miss the cache. Expired entries cannot be reused and
are removed during subsequent cache activity; the cache is lost on restart.
Require consent and recheck candidate titles even on a cache hit. Disclose
cached selections with their original attribution. Cache use can temporarily
retain a previous fallback model.

Cache validated initial filter plans separately in bounded local process memory
for up to 15 minutes. Key them by a process-secret digest of the exact
question context and provider configuration, and retain the validated filters
and original provider/model attribution. Filters can contain text derived from
questions; do not log them. Expired entries cannot be reused and are removed
on subsequent cache activity; restarting the API clears the cache. Consent and
idempotency checks still apply, and a cache hit must not bypass fresh
candidate-title, count, or listing queries. Show whether interpretation used a
cached plan. Clearing the frontend conversation does not clear either cache.

Process batches sequentially. Resolve each validated batch-local ID to its
candidate title and append it to one aggregate selection. Do not query or
respond with partial batch results: only after all batches succeed, apply the
aggregate selection to local count/results queries and return one API response
containing the combined titles and per-batch provider/model/cache attribution.
Any batch failure fails the search explicitly.

## Consequences

Role interpretation makes additional cloud requests and may consume free
quota. Larger batches reduce requests but can increase token use and affect
classification quality; live evaluation remains necessary. Results depend on
model classification, not a complete semantic guarantee.
The previous assumption that stored job records never contribute text to a
model request is superseded for job-title text only.

## Alternatives considered

Maintaining local role rules and returning separately labelled broader results
remain possible but were not selected for this iteration.
