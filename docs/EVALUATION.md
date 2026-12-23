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
