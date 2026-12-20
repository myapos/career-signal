# Job Provider Portfolio

This document records the selected provider strategy. Selection does not bypass implementation-time review: official documentation, terms, attribution, quotas, retention, and redistribution rules must be rechecked immediately before enabling an adapter.

Approval status and unresolved terms issues are tracked in [PROVIDER_COMPLIANCE.md](PROVIDER_COMPLIANCE.md). A provider appearing in this portfolio does not mean its adapter is cleared for implementation.

## Selected portfolio

Jobicy and Remote OK form the no-account baseline. Operators may create provider accounts and supply their own keys for approved integrations. Jooble Greece is an opt-in Milestone 1 integration. See [ADR 0005](adr/0005-job-provider-access.md).

| Provider | Territory role | Work policies | Access | Rollout |
|---|---|---|---|---|
| Jooble Greece | Greece general-market candidate | Remote, hybrid, onsite | Free authenticated REST API; user-created country key required | Optional in Milestone 1, subject to provider terms review |
| Jobicy | Worldwide remote anchor | Remote | Public REST/RSS, no key; attribution and Jobicy link required | Milestone 1 approved |
| Remote OK | Worldwide remote anchor | Remote | Public JSON/RSS, no key; attribution and original-post link required | Milestone 1 approved |
| EuroJobs.ai | Broader EU tech coverage candidate | Validate onsite and hybrid coverage by country | Public JSON API documented with no key or signup | First EU expansion candidate. Live enablement depends on coverage and terms review |
| Greenhouse Job Board API | Curated companies worldwide, EU, and Greece | Remote, hybrid, onsite where supplied | Public company-board reads, no key | Conditional; registry/framework only until aggregation rights are clarified |
| Lever Postings API | Curated companies worldwide, EU, and Greece | Remote, hybrid, onsite where supplied | Public company-board reads, no key | Conditional; registry/framework only until aggregation rights are clarified |
| Ashby public Job Posting API | Curated technology companies worldwide and EU | Remote, hybrid, onsite where supplied | Public organization-board endpoint, no key | Planned later; activate after aggregation rights are clarified |
| SmartRecruiters Posting API | Curated companies worldwide, EU, and Greece | Remote, hybrid, onsite | API key or OAuth required by current documentation | Planned later; credentials and aggregation clarification required |
| The Muse | Primarily US/global company supplement | Remote, hybrid, onsite where supplied | Registered API application; link-back required | Planned later; account required |
| USAJOBS | United States federal employment supplement | Remote and non-remote | Free authenticated API; public data has explicit open reuse rights | Planned later; account required |
| Adzuna | Selected supported countries; EU/general-market candidate | Remote and non-remote | Registered API; personal/research and attributed listing publication permitted | Planned later; account required |

## Coverage interpretation

- **Greece:** Jooble Greece supplies listings when configured and cleared for use. Installations without a key still lack a general-market source for Greece.
- **European Union:** Evaluate EuroJobs first for onsite and hybrid tech roles. Curated ATS boards and credentialed sources such as regional Jooble and Adzuna remain expansion candidates.
- **Worldwide:** Jobicy and Remote OK provide approved no-account remote coverage. ATS boards may later add employer-direct remote, hybrid, and onsite roles after aggregation rights are clarified. The Muse and USAJOBS are planned later supplements, not claims of complete global coverage.
- **Milestone 1 coverage:** Jobicy and Remote OK plus optional Jooble Greece are sufficient for the initial release. Report observed coverage by country and work policy. Jooble Greece adds Greek listings when enabled. Broad EU onsite and hybrid coverage remains a goal for later provider expansion.
- No collected sample is presented as complete or statistically representative of a territory. Dashboards must show provider mix, time window, freshness, missingness, and work-policy bias.

## Implementation order

Milestone 1 must prove the abstraction without integrating every source:

1. Deterministic fake provider and synthetic fixtures.
2. Jobicy adapter to exercise a documented no-key feed with explicit storage, transformation, redistribution, and attribution rules.
3. Remote OK adapter using its documented public feed, required attribution, and original Remote OK links.
4. Optional Jooble Greece adapter using a user-owned Greek API key.
5. A shared ATS framework and version-controlled registry, exercised only with synthetic fixtures until the selected ATS providers' cross-company aggregation/content-license questions are resolved.

Ashby, SmartRecruiters, authenticated providers, and other approved sources follow only after their access and content conditions are satisfied and the Milestone 1 quality gate passes. This prevents source count from outrunning data quality.

## Curated ATS registry

ATS APIs are company-scoped rather than global search engines. CareerSignal will maintain a reviewed registry containing:

- Company identity and territory relevance.
- ATS provider and public board identifier.
- Official careers URL and attribution.
- Enabled/disabled state and review date.
- Polling policy and last successful health check.

The registry must not discover boards by scraping search engines or bypassing access controls. Initial entries should intentionally cover Greek, EU, and worldwide technology employers.

Registry entries may come from official company career pages, company-published Greenhouse board links, a user-supplied board identifier, or a reviewed contribution. Every entry requires evidence linking the company to that public board, a review date, and an enabled/disabled state. Contributions are reviewed before inclusion; CareerSignal does not crawl the web to discover boards automatically.

Layoffs.fyi may be used as an attributed research seed for candidate company names because it states that its data is free for research and educational use with attribution. It is not evidence that a company uses Greenhouse or is currently hiring. Candidate names must be independently resolved and verified through the company's official careers page before a Greenhouse board enters the registry. With no documented public Layoffs.fyi API identified, CareerSignal will not automate scraping; any import must use an authorized export or a reviewed, attributed contribution permitted by the source's current terms.

## Attribution and recovery

Every enabled adapter must implement the provider's current attribution and link-back requirements. Each displayed job links to its contributing provider record or the provider-approved destination, shows the source, and preserves any required branding or attribution text. Provider-specific requirements take precedence over a generic UI convention.

When a rate-limited or unavailable provider recovers, CareerSignal performs a successful synchronization before re-enabling it. Fresh records then rejoin current search and subsequent trend windows. Historical snapshots remain immutable: the outage and missing coverage stay visible in the affected period rather than being silently backfilled or rewritten, unless a separately labeled recomputation is requested.

## Credentials

The baseline runs without credentials. Each Jooble Greece user or deployment operator supplies their own country-specific key. Locally, set `JOOBLE_GR_API_KEY` in the ignored `.env` file. For publication, set the operator's key manually in the deployment secret store or inject it at deployment through a Jenkins secret-text credential. Keep the key server-side and out of Git, build artifacts, and logs. Review Jooble's terms for public display before enabling it on the public deployment. Missing credentials disable only Jooble.

Suggested variables:

```dotenv
JOOBLE_GR_API_KEY=
JOOBLE_GR_ENABLED=false
```

Keys must remain server-side, be redacted from logs, never enter frontend bundles, and be revocable without code changes.

## Rejected providers and data sources

Removed providers never remain in the selected portfolio. Reconsideration requires a documented access or terms change and a new compliance review.

| Source | Rejection reason | Reconsider only if |
|---|---|---|
| Jobfind | No supported retrieval API/RSS identified; terms restrict systematic extraction/reuse | An official retrieval API/feed and aggregation permission are published |
| Kariera | Documented integration publishes employer jobs into Kariera; no supported read feed identified | An official read API/feed is offered for this use |
| Skywalker | No supported retrieval API/RSS identified; personal-use restrictions | Supported access and redistribution permission are published |
| FlexJobs | Subscription content; terms prohibit distribution of listings | Written/API permission permits CareerSignal's use |
| Ergazomenos.gr | No supported feed; terms prohibit distribution/copying | Supported access and redistribution permission are published |
| Workearly | Education/talent platform; no supported jobs feed or aggregation permission identified | A documented partner feed permits aggregation |
| Indeed | No unrestricted general job-search API; approved partner integrations only | CareerSignal receives approved partner access |
| LinkedIn | No public job-search API; job-posting access is restricted to approved partners | CareerSignal receives approved partner access |
| Randstad central API | Developer portal requires product-owner approval; not confirmed as an open free feed | Product-owner approval and suitable terms are obtained |
| Arbeitnow | API/general-terms conflict: public display is restricted and commercial API use requires contact | Official terms clearly permit the intended service |
| We Work Remotely | API terms prohibit building a job-search service; RSS language does not safely resolve that conflict | Official terms clearly permit the intended service |
| Remotive | API page permits sharing with attribution, but newer general terms prohibit automated extraction and third-party redistribution | Written clarification explicitly permits CareerSignal |
| Welcome to the Jungle | Terms limit platform/content use to personal use; no aggregation API/RSS license identified | An official feed/API license or written permission is provided |
| Glassdoor reputation data | Automated scraping/mining and content reuse are restricted; API use requires approval | Glassdoor approves CareerSignal under a suitable API agreement |

Third-party scraping products, reverse-engineered endpoints, browser automation, and private mobile APIs are out of scope even when technically accessible.
