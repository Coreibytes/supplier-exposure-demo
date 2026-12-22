# Which supplier groups cross the renewal threshold?

A fictional buyer spends **$11.13 million** across 20 real vendor names and 240 synthetic invoices. Amazon Web Services alone accounts for 11.7%. Add Whole Foods Market and Twitch Interactive and the Amazon group reaches **$1.82 million, or 16.4%**. At a 15% review threshold, plain search misses the group. The other three approaches flag it.

Open the [interactive demo](https://coreibytes.github.io/supplier-exposure-demo/) and change the threshold. The demo uses recorded Nimble and GLEIF responses. All six current benchmark files were rescored offline. Treat them as a portfolio exercise with historical evidence.

## What the extra checks cost

The separate 60-vendor benchmark contains 53 answerable records and seven that lack enough information. Research on every vendor matched all 53 expected answers and made six unsupported claims. Under its standard rule the pipeline matched 33, held the other 20 answerable records and abstained on all seven ambiguous ones. That leaves **27 of 60 for a person**. The rules changed after the holdout was inspected, so these results need a new blind test.

| Pipeline run | Vendors | Sent to agent | Matched key | Held for review | Exposure error |
|---|---:|---:|---:|---:|---:|
| Pilot, standard | 20 | 12 | 19 | 1 | $390,000 |
| Pilot, strict | 20 | 13 | 16 | 4 | $2,940,000 |
| Development, standard | 36 | 27 | 25 | 11 | $5,870,000 |
| Development, strict | 36 | 31 | 19 | 17 | $8,210,000 |
| Holdout, standard | 24 | 20 | 8 | 16 | $5,300,000 |
| Holdout, strict | 24 | 24 | 2 | 22 | $7,980,000 |

Strict mode (`primary_required`) limits pipeline acceptance to a registry parent or a matching relationship quote, subject to review rules. A quote can be stale or come from a secondary source. Exposure error measures the difference between group totals, including unassigned spend. The dollar values represent allocation differences. See [scoring and caveats](docs/adjudication.md).

Read the [pre-merge review](docs/release_review.md) for first-pass outcomes on unseen examples, separate from regression tests.

## Reproduce the results

From the repository root, use Python 3.10+ and a POSIX shell. Installing the development dependencies may need network access. The checks run offline without credentials.

```sh
python -m pip install -e ".[dev]"
python -m pytest -q
python -m supplier_exposure.scenarios
for split in pilot dev holdout; do
  python scripts/run_bench.py "$split" --replay
  python scripts/run_bench.py "$split" primary_required --replay
done
python scripts/build_site_data.py
```

Replay checks saved outputs without writing them. The scenario and site commands regenerate `runs/scenarios.json` and `site/data.js`. Running the benchmark without an offline flag can incur charges. See the [runbook](docs/runbook.md) before doing that.

## Explore the project

- [Routing and evidence checks](docs/solution_architecture.md) and [data controls](docs/governance.md)
- [Discovery guide](docs/discovery_guide.md), [first-call worksheet](docs/discovery_worksheet.md) and [proposed 12-week pilot](docs/engagement_plan.md)
- [Pilot decisions and citations](runs/bench_pilot.json), [development results](runs/bench_dev.json), [holdout results](runs/bench_holdout.json) and [original holdout](runs/bench_holdout_blind_v1.json)
