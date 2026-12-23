# 0007 — Keep applicant eligibility separate from job location

**Status:** Accepted for Phase 4

Store eligibility on the provider observation when a documented field explicitly describes it. Jobicy's `jobGeo` supplies the first supported labels. Move previously stored Jobicy `jobGeo` values from location to eligibility while retaining the source link and observation timestamp. Other providers keep their reported location and leave eligibility unknown.

Filter the current canonical display observation by exact, case-insensitive provider labels. Treat comma-separated labels as individual choices. Broad labels such as Europe and Anywhere are separate choices. Do not infer city membership, work authorization, or eligibility from a provider's search region. Leave jobs with unknown eligibility visible when the filter is unset.

Reference: [Jobicy response fields](https://jobicy.com/jobs-rss-feed#response-fields).
