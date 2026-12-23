# Provider Compliance Review

- Review date: 2026-12-20
- Scope: engineering compliance review of official provider documentation and terms
- Limitation: this is not legal advice; ambiguous rights require provider or employer confirmation

## Decision scale

- **Approve with controls:** official materials clearly contemplate the intended retrieval/display use, subject to listed controls.
- **Conditional:** public technical access exists, but content licensing, aggregator use, or retention is not explicit.
- **Blocked pending clarification:** official pages conflict or restrict the intended CareerSignal use.

## Approved, conditional, and planned-later sources

| Provider | Status | Main watch point |
|---|---|---|
| Jooble Greece | Optional in Milestone 1 | Account and country-specific key required; 100 requests/day/key; review retention and public-display terms before enabling the relevant use |
| Greenhouse | Conditional | Public read API is documented, but primarily for a customer's career page; no explicit general aggregator/content license found |
| Lever | Conditional | Public postings API exists, but is company-scoped and intended for custom company job pages |
| Ashby | Conditional | Public lightweight endpoint exists for an organization's career page; use only listed public jobs |
| SmartRecruiters | Planned later | Current Posting API documentation requires API-key or OAuth authentication and frames use as customer/partner career-site tooling |
| Remote OK | Approve with controls | Attribution and original Remote OK links are required for aggregators |
| EuroJobs.ai | Conditional EU expansion candidate | [API docs](https://eurojobs.ai/docs/api) specify no key, link-back and fair-use guidance. Verify live country/work-mode coverage and confirm retention and public-display scope against the [terms](https://eurojobs.ai/terms). The returned apply link requires candidate sign-in. |
| Jobicy | Approve with controls | Attribution, Jobicy apply link on free access, and published fair-use limits |
| Adzuna | Planned later; account required | Personal search/research and attributed listing publication are permitted; validate account-specific free limits and supported territories |
| The Muse | Planned later; account required | API terms permit a registered application to display content with link-back; avoid cloning and purge content on termination |
| USAJOBS | Planned later; account required | Public data has broad reuse rights, but API credentials are required and coverage is limited to US federal jobs |
| Layoffs.fyi | Conditional research seed | Data is offered for editorial, research, and educational use with attribution; no documented public API identified |

## Rejected providers and data sources

| Source | Rejection reason | Reconsider only if |
|---|---|---|
| Arbeitnow | General terms restrict public display and commercial use despite aggregator language on its API page | Official terms clearly permit CareerSignal's intended service |
| We Work Remotely | API terms prohibit building a job-search service | Official terms clearly permit the intended service |
| Remotive | API sharing language conflicts with newer restrictions on automated extraction and third-party redistribution | Remotive gives written permission or reconciles its terms |
| Welcome to the Jungle | Personal-use-only content license; no public aggregation API/RSS permission identified | An official license or written permission permits aggregation |
| Glassdoor | Scraping/mining and content reuse are restricted; API use requires a reviewed and approved site | Glassdoor approves CareerSignal under a suitable API agreement |

The full rejected-source inventory, including sources for which no supported feed was found, is maintained in [PROVIDERS.md](PROVIDERS.md#rejected-providers-and-data-sources).

## Provider notes

### Jooble Greece

The REST API is expressly offered to webmasters/portals to display Jooble search results in their own design. The free plan currently allows 100 requests per day per country-specific key.

Controls:

- Use only the Greece key against the Greek regional endpoint.
- Prevent the key, which appears in the URL path, from entering access logs, traces, exception messages, or browser code.
- Treat `429` as a hard quota boundary and reset counters at midnight UTC.
- Preserve Jooble/source attribution and returned links.
- Cache minimally until written retention/redistribution terms are located or confirmed.
- Recheck API terms delivered during key registration; save the accepted version/date locally.

### Arbeitnow

The API page calls the service suitable for aggregators and requires a link back, but it says commercial users should contact Arbeitnow and propose a fee. The general terms grant only temporary personal, non-commercial viewing and prohibit public display. Permission may also be revoked at any time.

Reason for removal:

- CareerSignal should not depend on a provider whose published general terms conflict with public display and whose API page requires commercial users to negotiate access.
- It may be reconsidered only if future official terms clearly permit the intended use; implementation will not wait for an exception.

### Greenhouse

The Job Board API exposes published jobs without authentication; only application submission requires credentials. Requests may be rate limited. Documentation describes using the data to build company career pages, not an independent cross-company aggregator.

Controls:

- Retrieve only published public boards in a reviewed company registry.
- Never call application endpoints or collect application questions/candidate data.
- Do not assume a public endpoint grants a license to republish employer-authored descriptions.
- Prefer canonical metadata, hashes, short-lived description cache, and the employer's original application URL.
- For full-description display or persistent analytics corpus, seek employer/Greenhouse clarification.

### Lever

Lever describes the Postings API as publicly accessible for a company's published jobs, usually to build a custom jobs page. It is company-scoped rather than a global discovery API.

Controls:

- Use GET postings only; never use the authenticated application endpoint.
- Use a reviewed company-site registry and conservative polling.
- Preserve the hosted/original job URL and company provenance.
- Treat full-description republication and cross-company aggregation as conditional unless the employer or Lever confirms permission.

### Ashby

Ashby's lightweight public Job Postings API is intended to populate an organization's external careers page. Its authenticated API warns that unlisted postings must not be publicly displayed.

Controls:

- Use only the lightweight public board endpoint and records with `isListed=true`.
- Never use authenticated `jobPosting.list` credentials belonging to another organization.
- Link to the public Ashby application page and preserve tracking parameters where applicable.
- Keep cross-company aggregation and persistent full descriptions conditional on clarification.

### SmartRecruiters

SmartRecruiters' current Posting API documentation says API-key or OAuth 2.0 Client Credentials authentication is supported and frames the product for customers and partners building career sites and integrations. It therefore does not meet the no-account initial policy, and cross-company aggregation rights remain unclear.

Controls:

- Keep the adapter disabled until a user explicitly opts into credentials and permitted use is confirmed.
- Use only company-scoped public postings with destination `PUBLIC`; never request internal postings or internal scopes.
- Preserve original posting/application URLs and company identity.
- Treat general aggregation, full-description republication, and long-term retention as conditional unless clarified.

### Remote OK

Remote OK explicitly provides free JSON/RSS feeds and permits aggregators when they credit Remote OK and link each record back to its original Remote OK job page.

Controls:

- Display source attribution on every job and keep the Remote OK link as supplied.
- Do not replace the required destination with an extracted ATS link.
- Cache politely, handle feed changes, and remove expired jobs on synchronization.
- Recheck the FAQ/terms for a numeric polling limit before implementation.

### Remotive

Remotive's public API page permits developers to share jobs, subject to visible attribution, the returned Remotive URL, a 24-hour delay, polling guidance, and restrictions on onward job-board syndication and signup gates. Its newer general Terms, however, prohibit automated extraction and making job listings available to third parties. CareerSignal will not rely on the API page to override that conflict without written clarification.

Reason for removal:

- Do not implement or enable the adapter under the current terms.
- Reconsider only after Remotive confirms in writing that its public API may feed CareerSignal despite the general redistribution restriction.
- If approved later, enforce at most four syncs daily, less than two requests per minute, attribution/link-back, the 24-hour delay, and no signup gate or onward syndication.

### Jobicy

Jobicy expressly permits products, research tools, AI applications, aggregators, commercial use, storage, processing, retention, and redistribution under fair-use rules. It requires attribution and, on free access, Jobicy links.

Controls:

- Credit Jobicy for every displayed record and keep the free API's Jobicy application URL.
- Jobicy asks clients to leave at least one second between requests from the same IP. Space cursor requests accordingly and honor `Retry-After` on HTTP 429.
- Do not present Jobicy listings as CareerSignal's own postings.
- Regularly synchronize status/expiry even though no fixed retention limit is imposed.
- Treat direct ATS URLs as a separate commercial API capability, not a free feature.

### We Work Remotely

The public RSS page says anyone may use the feed with links attributed to We Work Remotely. However, the API Terms & Guidelines prohibit using WWR data to create a job advertising or job-search service and place the burden on the developer to ask whether a use is permitted. They also require applications to route through WWR.

Reason for removal:

- The API guidelines explicitly list a job advertising or job-search service among prohibited uses. CareerSignal will not attempt to distinguish API from RSS semantics to evade that restriction.
- It may be reconsidered only if official terms change to clearly allow the intended use.

## Replacement candidates

### Adzuna

Adzuna permits personal job search, personal/academic research, and publishing attributed Adzuna listings. Other commercial analysis and resale require written agreement. The free key is described as an evaluation tier, and limits are shown per account rather than guaranteed publicly.

Watch points:

- Confirm the account's free quota and that ongoing non-commercial personal research is allowed beyond evaluation.
- Confirm which EU countries are supported; do not imply Greece coverage without an available country endpoint.
- Use required Adzuna branding/link attribution on every displayed listing and acknowledge Adzuna in published analytics.
- Do not use the free API for commercial analysis, resale, lead generation, or an income-producing service.

### The Muse

The Muse grants registered applications a license to obtain, format, display, distribute, and transmit API content, provided displayed content links back to The Muse. It prohibits cloning Muse content or replicating its products and requires stored Muse content to be destroyed when API use terminates.

Watch points:

- Register CareerSignal as an application and follow account-specific rate limits.
- Link all Muse content back to The Muse and avoid recreating its entire experience.
- Keep Muse records provider-tagged so termination triggers a provider-scoped purge.
- Do not scrape; use only the API.

### USAJOBS

USAJOBS explicitly provides public federal job data under an open license allowing copying, storage, reformatting, analysis, publication, redistribution, and lawful commercial or non-commercial use.

Watch points:

- Use a user-supplied API key and registered email header; do not share credentials.
- Identify USAJOBS as the source, link to the current official announcement, include retrieval date, and state that CareerSignal is unofficial.
- Verify current information against the official announcement.
- Present this as US federal coverage, not worldwide general-market coverage.

### EURES

EURES is not selected. Its portal aggregates European public employment service vacancies, but a public third-party vacancy API license was not confirmed. No undocumented portal endpoint will be used.

### Welcome to the Jungle

Welcome to the Jungle is not selected. Its current Terms of Use grant a limited license to access, view, and use the platform solely for personal use and state that platform content cannot be used for other purposes. No official public jobs API or RSS license permitting CareerSignal's aggregation and display use was identified.

Reason for removal:

- Do not scrape the website, call undocumented endpoints, or republish its job content.
- Reconsider only if Welcome to the Jungle publishes an official feed/API license for this use or gives written permission.

### Layoffs.fyi

Layoffs.fyi states that its data is free to use for editorial, research, and educational purposes with attribution and, where possible, a link to Layoffs.fyi. It can therefore seed a reviewed list of companies to investigate, but it is not a job provider or an authoritative directory of Greenhouse boards.

Controls:

- Attribute Layoffs.fyi and link to it wherever its dataset materially informs a registry contribution or published analysis.
- Do not infer that a listed company is hiring, still operating, or uses Greenhouse.
- Verify every company and public Greenhouse board through the company's official careers site.
- Do not automate extraction without a documented API, authorized export, or explicit permission.
- Recheck the permitted-use statement before each import, especially if CareerSignal becomes commercial.

### Glassdoor

Glassdoor can be consulted manually by a user, but CareerSignal will not retrieve, cache, summarize, score, or display its ratings or reviews under ordinary website access. Current terms limit content to personal use, prohibit automated scraping/mining and unauthorized copying or derivative works, and restrict deep-linking without permission. Published API terms contemplate employer reviews and ratings, but only for sites Glassdoor has reviewed and approved, with required branding, links, tracking, usage limits, and prompt content removal when access ends.

Controls:

- Do not scrape Glassdoor, use undocumented endpoints, automate a user account, or copy ratings/reviews into CareerSignal.
- Do not calculate a derived company-reputation score from Glassdoor content without an approved API agreement that expressly permits it.
- A future official integration requires explicit Glassdoor approval and implementation of its then-current attribution, display, caching, deletion, and traffic rules.
- Treat anonymous employee reviews as one subjective signal, not verified fact or a sole hiring-risk decision.

## Cross-provider safeguards

- Store a provider policy record with terms URL, reviewed date, attribution template, polling limit, retention class, and kill-switch state.
- Make description storage policy provider-specific; default to short-lived cache rather than indefinite persistence.
- Keep source links and attribution on every displayed canonical job, including all contributing sources.
- Require each adapter to declare and test its provider-specific attribution text, branding, and approved link destination; do not enable an adapter when these requirements are unknown.
- Do not infer that technical public access grants copyright or redistribution rights.
- Never send provider content onward to another job board.
- Detect terms/schema changes and require manual reapproval before resuming a materially changed adapter.
- Allow immediate disablement and provider-scoped purge without deleting canonical aggregate history that may legally remain.
- The baseline runs without provider accounts. Operators may create accounts and configure credentials for approved integrations.
- On a provider rate limit or exhausted quota, exclude that provider from the current active dataset, surface the reason and reset/retry time in the UI, and never silently substitute stale records.
- Re-admit a recovered provider only after a successful synchronization; include its fresh observations in current results and future trends while retaining an explicit coverage gap for the outage period.

## Official evidence links

- [Jobicy public API and fair-use rules](https://jobicy.com/jobs-rss-feed)
- [Remote OK public feeds and aggregator attribution](https://remoteok.com/faq)
- [Remotive public API terms](https://remotive.com/remote-jobs/api) and [general Terms of Service](https://support.remotive.com/en/article/terms-of-service-u4kbkf/)
- [Greenhouse Job Board API](https://developers.greenhouse.io/job-board.html)
- [Lever Postings API](https://github.com/lever/postings-api)
- [Ashby public Job Posting API](https://developers.ashbyhq.com/docs/public-job-posting-api)
- [SmartRecruiters Posting API](https://developers.smartrecruiters.com/docs/posting-api)
- [Jooble REST API documentation](https://help.jooble.org/en/support/solutions/articles/60001448238)
- [Layoffs.fyi permitted data uses](https://layoffs.fyi/press/)
- [Glassdoor Terms of Use](https://www.glassdoor.com/about/terms)
- [Welcome to the Jungle Terms of Use](https://www.welcometothejungle.com/en/pages/terms)

### Description evidence for market charts

[Jobicy's API rules](https://jobicy.com/jobs-rss-feed) permit processing
and storage with attribution. Its documented `jobDescription` HTML field
is parsed locally. CareerSignal retains only versioned skill labels and
the observation reference. [Jooble REST search](https://help.jooble.org/en/support/solutions/articles/60001448238)
documents a short `snippet`, which is excluded from full-description coverage.
[Remote OK's feed guidance](https://remoteok.com/faq) documents aggregator
attribution. Description evidence currently uses Jobicy.
