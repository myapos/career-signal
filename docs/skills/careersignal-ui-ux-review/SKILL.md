---
name: careersignal-ui-ux-review
description: Review rendered CareerSignal layouts and interactions in a browser. Use for UI/UX reviews, visual regressions, responsive layout, themes, and accessibility of changed flows.
---

# CareerSignal UI/UX review

Start with the user task and the agreed scope. Inspect the rendered page with representative fictional data or an existing local snapshot. Compare the changed flow with the previous layout or the supplied screenshot when available. Keep a focused iteration within the current layout unless the user asks for a redesign.

- Check visual hierarchy and reading order. Make the primary action and its result easy to find. Look for overflow, clipped controls, awkward wrapping, shifting results, long job and company names, and crowded filter groups. Use desktop and a narrow phone viewport, such as 320 or 390 CSS pixels, when the change affects layout.
- Test touched interactions with mouse and keyboard. Check focus order, visible focus, modal entry and dismissal, and focus restoration if the original result disappears. When an outer focus ring is removed, verify that the replacement indicator remains visible in both themes.
- Verify light and dark states where colors or surfaces change. Check text and control contrast, disabled states, and that status is conveyed in words as well as color.
- Exercise the relevant loading, empty, stale, and error states. Hold or fail an API response when reviewing search or filters to confirm old results stay readable, updates do not flash, and retries use the intended filters. Check that provider attribution, freshness, and coverage disclosures remain visible.

## Evidence-based design recommendations

- Use Nielsen Norman Group’s usability heuristics to assess feedback, familiar labels, consistency, control and recovery, and how easily users can recognize available actions. Relate each recommendation to the task it improves, such as seeing which filters are active after opening a market breakdown. [Nielsen Norman Group’s usability heuristics](https://www.nngroup.com/articles/ten-usability-heuristics/)
- For a proposed refactor, consult GoodUI experiments on comparable listings, forms, layouts, and controls when relevant. Check the tested change, audience, device, outcome, and reported uncertainty. Treat a conversion experiment as a design hypothesis for CareerSignal and explain what may transfer to job discovery or market analysis. [GoodUI experiments and patterns](https://goodui.org/)
- Prioritize proposals by user impact and effort. For each proposal, describe the friction observed, the smallest viable change, the evidence and its limits, and how to verify it. Use task outcomes such as finding matching jobs, recognizing an active filter, or reaching source evidence. Preserve keyboard access, provider attribution, and data disclosures when evaluating patterns.

Record concrete findings in order of user impact, with the interaction, viewport or theme, observed result, and expected behavior. Fix confirmed in-scope issues by default and rerun the affected browser checks. Honor read-only requests and leave broader redesign proposals separate. Report the browser states verified and any gaps.
