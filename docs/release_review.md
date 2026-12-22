# Pre-merge checks

## Unseen examples

Reviewers wrote three sets of fictional press excerpts without reading the matcher. Each set was scored before inspecting the errors in that set. The matcher changed between rounds. The first two rounds informed subsequent changes. These samples test sentence interpretation only.

| Set | First pass | What the matcher missed |
|---|---:|---|
| [A](../tests/fixtures/evidence_a.json) | 8 of 12 | Four positive cases, including full share transfers and similar names |
| [B](../tests/fixtures/evidence_b.json) | 7 of 10 | An incorrect report and a longer buyer name were accepted. An all-shares acquisition was missed. |
| [C](../tests/fixtures/evidence_c.json) | 11 of 12 | A present-tense acquisition headline was held back. |

All 34 are now regression examples. The final matcher passes all 34 after revisions. That result cannot estimate accuracy on fresh companies. Long ownership chains, historical transactions, sales of a division and ambiguous names still need human review.

A separate reviewer assessed eight vendor names without seeing the reference answers. The segment labels were visible. On the initial review branch, four assertions agreed with the reviewer, two ambiguous records were held and two identifiable vendors were also held. The stricter version additionally holds Delta Faucet Company for a source check. The sample came from the existing vendor list and was never a new benchmark.

## Checks that changed the release

- Group predictions independently of the reference. At 9%, Twilio and Segment jointly trigger review at $1.03 million. Keep unmatched vendors in separate buckets even when the first word of their names matches.
- Require a directionally correct ownership statement when checking citations. Treat a listing as a signal. Keep lapsed records and unresolved conflicts out of the asserted results.
- Compare the complete decisions, evidence and escalation lists on replay. Leave the locked benchmark key and first holdout intact.
- Use a single ledger for recovery simulations. Stop on exhausted credit, cap attempts, reject conflicting agent rows, and record review changes.
- Rebuild the published snapshot from the recorded inputs. Check the evidence drill-down, thresholds, pricing, review simulation and narrow screens.

## Release boundary

The site runs from recorded data. No live billing, third-party uptime, customer identity checks or multi-user deployment were tested. Before a customer pilot, test an unseen vendor ledger with independent, dated entity labels and measure review time and missed concentrations.
