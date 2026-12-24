# 0013 — Compare candidate location with listed eligibility

**Status:** Accepted for Phase 5

Compare the fictional candidate's location label with the comma-separated
applicant location labels on the observation used for skill matching. Trim
whitespace and compare case-insensitively, as in ADR 0007. Broad labels can
be matched explicitly. Do not infer country membership, work authorization,
or eligibility from work setup or the job's displayed location.

When a location is entered, return only listings that explicitly include that
label. Apply the filter before choosing the newest matching observation per
canonical job and before limiting results. With the location empty, all
skill matches can appear. Show the provider labels alongside the source link
and keep the candidate's entry transient.
