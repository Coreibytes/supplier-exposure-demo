# Who are we actually paying? (portfolio demo)

A supplier-concentration review built on Nimble's Search and Web Search Agent APIs. A fictional company, Harbor & Pine Ltd., pays 20 real vendors (invented invoices, $11.1M a year). Several of them belong to the same parent. The AP ledger shows the largest single payee at 11.7% of spend; once vendors are grouped by ultimate parent, Amazon is 16.4%.

Live dashboard: https://coreibytes.github.io/supplier-exposure-demo/

This is a portfolio demo I built to learn Nimble's APIs. It is not affiliated with Nimble, and no customer data is involved.

## What I tested

Three ways to find each vendor's ultimate parent, scored against one answer key:

| Approach | Correct | Wrong | Missed | Cost | Time |
|---|---|---|---|---|---|
| Basic search (20 lite searches) | 18/20 | 0 | 2 | $0.022 | 72 s |
| Research agent for every vendor (4 runs) | 20/20 | 0 | 0 | $2.00 | 412 s |
| Search first, agent only where evidence is thin (20 searches + 2 runs) | 20/20 | 0 | 0 | $1.02 | 347 s |

What I found, in plain terms:

- Search was right for 18 of 20 and never gave a wrong parent. Its two failures (Segment, Qualtrics) were silent: no parent found, so the vendor was filed as independent. That understated Twilio's group by $450K.
- The evidence rule (two independent domains agree, no rival) escalated 10 vendors and caught both misses. Eight of the ten escalations were vendors search already had right; the rule is conservative, and `min_domains` is the dial.
- Selective verification halved the agent bill on this sample. At 10,000 vendors with 10% escalated the projection is about $111 against about $1,000 for agent-for-all (cost only; accuracy at scale is not claimed).

## Limits

One run each, 20 well-known vendors, a key written by me and corroborated (not independently built) by the agent's own primary-source citations. See `docs/adjudication.md`, including the first ledger that was too easy.

## Run it

```bash
pip install -e ".[dev]"
python -m pytest                                # 16 offline tests
python -m supplier_exposure run --replay        # re-score from cached Nimble responses, no key
echo NIMBLE_API_KEY=... > .env                  # free plan: 5,000 calls, 30 agent runs a month
python -m supplier_exposure run                 # live (A and C reuse any cached calls)
python -m supplier_exposure report              # rebuilds site/data.js
```

## Layout

- `src/supplier_exposure/client.py` auth, limiter, retries, 402/429 handling, cache, usage meter
- `src/supplier_exposure/extract.py` ownership extraction and the evidence rule
- `src/supplier_exposure/strategies.py` the three approaches, agent skill, goals and output schema
- `src/supplier_exposure/evaluate.py` scoring, exposure grouping, cost from published prices
- `sql/exposure.sql`, `warehouse.py` ownership as a reporting layer for BI
- `docs/` discovery worksheet, solution design, answer-key adjudication
- `runs/` cached Nimble responses and results, including the first ledger
