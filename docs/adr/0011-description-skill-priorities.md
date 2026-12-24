# 0011 — Classify skill mentions under explicit description headings

**Status:** Accepted for Phase 5

Extend ADR 0009 for the existing Jobicy description field. Classify tracked
mentions in list items under recognized requirements and nice-to-have headings.
Stop at intervening blocks or the end of the labeled list and leave conflicting mentions, alternatives and
items with explicit qualifiers unclassified. Persist labels and their normalized
heading alongside the source observation and extraction version. The original
listing remains the source for the full context.

Classification explains match results. Ranking continues to use the established
skill overlap rule. Older observations keep their original evidence and acquire
classification on resync. Full descriptions are processed in memory.
