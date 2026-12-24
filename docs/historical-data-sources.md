# Historical labour-market data investigation

Research recorded 2026-12-24. Prices, access and provider terms can change; confirm
before integration. Historical observations describe the past, not guaranteed
future demand or personal outcomes.

| Source | Access and price | Historical evidence | Assessment |
| --- | --- | --- | --- |
| [Eurostat](https://ec.europa.eu/eurostat/en/web/user-guides/data-browser/api-data-access/api-getting-started/api) | Free public API; no account indicated. [Reuse conditions](https://ec.europa.eu/eurostat/statistics-explained/SEPDF/cache/2059.pdf) generally require attribution and have exceptions. | Quarterly vacancy statistics by EU country and industry, including Greece, subject to availability. | Feasible for a separate, attributed macroeconomic context view. Does not measure demand for a particular skill; do not mix it into skill counts or predictions. Verify dataset metadata, flags and availability before use. |
| [Adzuna](https://developer.adzuna.com/docs/historical) | Free API key, but [terms](https://developer.adzuna.com/docs/terms_of_service) require a commercial licence to publish figures derived from listings, including vacancy counts and average salaries. Applicable licence price must be quoted. | Documented history endpoint provides average salary by month, not verified historical skill counts. Further datasets may be available separately. | Not approved for this use until licence, coverage, permitted retention and costs are agreed. |
| [Lightcast](https://docs.lightcast.io/lightcast-api/reference/overview-global-job-postings) | Job-posting data requires access and pricing by arrangement; no public price verified. The [free taxonomy tier](https://docs.lightcast.io/lightcast-api/docs/api-access) is approval-based for public-good use and does not establish free historical posting access. | Global postings can be filtered by skills and geography; historical depth and Greece coverage need confirmation. | Potentially relevant for skill trends; ask about date ranges, data dimensions, licence, retention, redistribution and price. |
| [Cedefop Skills-OVATE](https://www.cedefop.europa.eu/en/tools/skills-online-vacancies/faqs) | Public dashboard; price, API access, reuse rights and machine-readable historical export for this use not verified. | EU online-vacancy and skills intelligence; historical granularity and coverage need confirmation. | Investigate with Cedefop before any integration; do not scrape the dashboard or assume reuse rights. |

## Decision

No source above is verified as a free, immediately usable historical **skill-demand**
API suitable for CareerSignal's product and licence requirements. Eurostat is the
most promising free source for broad EU context, but adding it as a skill trend would
misrepresent the data. A future integration needs an approved provider decision,
source-specific attribution, dates, units, missing/revised-value handling, and clear
separation from CareerSignal's job counts. Any past trend must state that it does not
predict future demand. Collecting our own snapshots also needs a reviewed retention
and comparability design and permission under each provider's terms.
