# 0006 — Use title evidence for role and skill breakdowns

**Status:** Accepted for Phase 4

The market dashboard groups role titles using case-insensitive exact matching on the selected canonical observation. It preserves provider wording and keeps distinct titles separate until a role taxonomy is available.

Skill counts use a versioned, deterministic list of explicit technology mentions in the selected title. Match complete terms and documented spellings. A job contributes once per matched skill and can contribute to several skills. Explain the scope beside the breakdown. Skills in listing descriptions are outside this first version.

The breakdown and job filter use the same matcher and the same eligible canonical observations. The underlying title and source link remain available in job details. No inferred skills are written back to source or canonical job records.

Advanced Stats uses the same skill rules. Count each unordered pair once per
canonical job. The treemap groups the tracked vocabulary into technology
categories, and a job may appear in several skill counts. The role heatmap
and radar use exact title groups. Shares divide the count for a skill by the
number of current jobs in the exact title group. For title-derived skills
these shares often reach 100%. The radar compares those shares with a
temporary binary skill selection held only in page memory. It provides
neither proficiency estimates nor a candidate matching score.
