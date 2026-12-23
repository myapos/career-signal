# 0006 — Use title evidence for role and skill breakdowns

**Status:** Accepted for Phase 4

The market dashboard groups role titles using case-insensitive exact matching on the selected canonical observation. It preserves provider wording and keeps distinct titles separate until a role taxonomy is available.

Skill counts use a versioned, deterministic list of explicit technology mentions in the selected title. Match complete terms and documented spellings. A job contributes once per matched skill and can contribute to several skills. Explain the scope beside the breakdown. Skills in listing descriptions are outside this first version.

The breakdown and job filter use the same matcher and the same eligible canonical observations. The underlying title and source link remain available in job details. No inferred skills are written back to source or canonical job records.
