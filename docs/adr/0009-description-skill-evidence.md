# 0009 — Extract skill evidence from approved API descriptions

**Status:** Accepted for Phase 4

Extend ADR 0006 with Jobicy's documented full-description field. Extract
tracked mentions locally during ingestion. Store only vocabulary labels,
the input field and extraction version on the source observation. Keep
the original provider link. A resync populates evidence for existing jobs.

Skill counts and Jobs use title and description evidence from the selected
current observation. Heatmap and radar shares use only jobs with usable
descriptions and disclose total role coverage. Conservative role family
rules group explicit engineering titles, including frontend engineer and
frontend developer variants. Other titles keep exact groups. The radar
can search every group with covered skill evidence. The heatmap displays
ten groups by default, ranked by description coverage count. The market
role-group breakdown shows those same ten default groups and counts all
current jobs in them, including listings without usable descriptions. Its
drill-down uses the role group key. The Jobs page also supports filtering by exact original title.
Track observed mentions without classifying them as requirements or
candidate proficiency.

Jooble's public API documents snippets, so linked vacancy pages are
outside this pipeline. Remote OK and Jooble retain title coverage while
description or snippet reuse and coverage rules are reviewed.
