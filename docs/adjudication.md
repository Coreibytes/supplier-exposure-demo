# How to read the benchmark

## Where the labels came from

The [pilot key](../data/pilot/answer_key.json) was written from public information before the agent run. The author replaced an easier pilot after seeing its search results. The agent matched the revised key on all 20 names. Agreement with this single author's labels leaves room for shared errors.

The [benchmark key](../data/benchmark/answer_key.json) covers 36 development and 24 holdout records. Agent results were visible when the development labels were set. The holdout labels preceded the first holdout run according to repository history (commit `25c3dc7`). The stored [digest](../data/benchmark/answer_key.sha256) checks subsequent consistency. Both files live in the same repository, with no independent timestamp or second adjudicator.

The holdout deliberately combines ten similar names, eight multilevel ownership cases and six invented generic names. Seven records lack a unique answer, including FireEye. In the [original evaluation](../runs/bench_holdout_blind_v1.json), pipeline D made one false assignment and six unsupported claims. Rename handling, conflict routing, generic-name checks and stricter citation rules followed inspection of the errors. The current holdout measures those revisions on familiar examples. Use new vendors and independent labels to estimate performance elsewhere.

## What counts

- **Correct** means an accepted parent label or the expected independent classification. The key uses short tokens and sometimes accepts multiple owners.
- **False assignment** means the wrong owner or an incorrect independent classification. An abstention on an answerable record counts as **missed**.
- An unresolvable record yields a **correct abstention** if held back or an **unsupported claim** if answered. Correct abstentions stay separate from correct answers.
- For D, `needs_review` always yields an abstention. A saved candidate parent may still appear in the evidence. `primary_spend_share` divides spend on correct D answers graded `registry` or `verified` by total spend. A through C skip this grading step.

## Why spend and answer counts can disagree

Exposure error is half the sum of absolute differences between predicted and reference group totals. Offsetting mistakes can cancel. An abstention keeps spend under the payee ID. An independent company uses its normalized name, so Twilio and its subsidiary Segment can roll up together. Predicted groups use aliases without consulting the verdict.

The model assigns all spend to one group per payee. When several owners are acceptable, the reference uses the first one. For Medallia, the agent's Blackstone label is accepted while the reference group uses Thoma. This accounts for the $290,000 development exposure error despite 36 matching agent answers. Real co-ownership needs an explicit allocation rule.

Current schema 3 outputs use cached responses. The original holdout and `*_v1.json` files retain earlier scoring conventions. Compare their counts with care. Four cached third-party pages had link text redacted before this replay.
