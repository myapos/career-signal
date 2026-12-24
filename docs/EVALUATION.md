# Deduplication baseline

Run `uv run --no-sync python -m careersignal dedup-evaluate` to reproduce this report. The evaluation uses eight fictional vacancy pairs and the `deterministic-v1` rules.

| Metric                      |     Result |
| --------------------------- | ---------: |
| Correct matches             |          3 |
| Incorrect matches           |          0 |
| Correctly kept separate     |          4 |
| Same vacancy sent to review |          1 |
| Precision                   | 100% (3/3) |
| Recall                      |  75% (3/4) |

Only a strong match counts as a positive prediction. Two pairs had identical descriptive metadata and lacked shared verified identity. One pair represented the same vacancy and the other represented distinct vacancies. Both were sent to review. This costs one match on the fixture set and prevents one false merge.

These are synthetic regression results. Performance on the live job market requires a larger labeled sample. The PostgreSQL suite separately verifies candidate persistence, operator-verified cross-provider identity, and merge reversal.

## Candidate experience and employment ranking

Fictional API fixtures cover an optional experience floor, recognized and
unknown seniority, and exact employment-type filtering. The API validates
experience bounds and employment labels. Selecting a type excludes other,
missing, and unknown employment types.

## Candidate work setup ranking

The PostgreSQL API regression uses four fictional vacancies and a remote
preference. A listing with full skill overlap ranks first even though it
is on-site. The other three have equal skill overlap and rank remote,
unspecified, then hybrid. The response explains the work setup outcome
for each row. This fixture verifies ranking behavior. Match relevance
still needs evaluation on a broader labeled sample.

## Job description skill priorities

Fictional provider fixtures cover explicit required and preferred headings,
a skill listed under both headings, alternatives within a list item,
optional wording, unrelated sections, and hidden script content. API
coverage checks that the original evidence source and its classifications
stay together when a newer observation has only a title. These cases
verify rule behavior. Precision and coverage across varied listings still
need a labeled evaluation sample.

## Candidate role path evidence

The candidate API regression compares the fictional FastAPI profile with the
AI/ML Engineer role group. It checks distinct-job skill and explicit
requirements counts, selected-skill state, and an attributed source example.
The test verifies the query contract, not career outcome or learning claims.
The PostgreSQL regression still needs execution in an environment configured
with `CAREERSIGNAL_TEST_DATABASE_URL`; broad role relevance evaluation remains
part of the Phase 5 exit gate.

## Skill vocabulary v4

Run `uv run --no-sync pytest -q tests/test_skill_evidence.py -k labeled`
to check eight labeled fictional descriptions. Six contain 22 expected
skill mentions across platform, data, backend, and frontend jobs. Two
contain only lookalike phrases. The regression requires all 22 expected
mentions and zero extra labels, with each description checked independently.

The examples exercise PostgreSQL aliases, standalone Angular and AngularJS,
ASP.NET versus .NET, and ordinary phrases such as airflow and spring boot
camps. These checks cover known cases. Live-market precision and recall still
need a larger labeled sample.

## Candidate skill vocabulary v7

The candidate catalog is now fully covered by the versioned description
vocabulary. Twelve labeled fictional descriptions check 46 expected mentions,
including the 24 profile skills that previously could be selected but never
matched against job-description evidence. Ambiguous Go and R mentions require
language-specific context to avoid ordinary usage. Run
`uv run --no-sync pytest -q tests/test_skill_evidence.py` for these checks.
Refresh Jobicy observations to apply v7 to current stored evidence; existing
source records are not rewritten until a new provider observation is saved.
