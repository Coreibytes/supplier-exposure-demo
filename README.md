# Supplier exposure: who are we actually paying?

Portfolio demo. A fictional company pays 20 real vendors (240 synthetic invoices, $11.13M). Several vendors share a parent, so exposure to one owner is larger than any invoice list shows. The code finds each vendor's owner with the Nimble API and public registry data, grades how well each claim is proven, and shows when deeper research changes a spend decision.

**Not a production system.** See `docs/governance.md` for what is built and what is design only.

## What the data says
- At a 15% concentration limit, the Amazon group is flagged by the research agent, the selective approach and the production pipeline, but **not** by plain search: it cannot tie Amazon Web Services (11.7% of spend on its own) to Amazon. Move the slider in the Decision lab to see where each approach goes wrong.
- On a 60-vendor benchmark (36 development, 24 held out, answer key locked before the holdout ran), the research agent was the most accurate on vendors with a clear owner ("correct" means the right answer, not a proven one: the Engineering console shows how much spend has primary evidence). On the first blind holdout every approach, including this pipeline, named a parent for most deliberately generic vendor names. General rules were added afterwards (renames are not parents, contradictions force the agent, generic names need two channels to agree, unconfirmed citations are held for review). With them the production pipeline makes no wrong or unsupported claim on any of the 60 vendors, but holds 11 resolvable vendors for a person. They were tuned after seeing the holdout, so it is no longer blind and a fresh one is needed.
- Whether selective research saves money depends on the evidence you accept. Requiring primary sources raises the cost; the pipeline is rerun under both policies, not modelled.

All numbers come from `runs/bench_*.json` and `runs/scenarios.json` via `scripts/build_site_data.py`; none are typed by hand.

## Run it
```
pip install -e .[dev]    # standard library only at runtime
python -m pytest         # offline: no network, no key
python -m supplier_exposure.scenarios      # nine failure scenarios, offline
PYTHONPATH=src python scripts/run_bench.py dev|holdout|pilot [primary_required]   # needs NIMBLE_API_KEY in .env
PYTHONPATH=src python scripts/build_site_data.py && open site/index.html
```
Modes: replay (cached responses only, free), fresh (live APIs, guarded by a spend budget), demo (the static page).

## Layout
`src/supplier_exposure/`: `client.py` (retry, rate limit, spend guard), `registry.py` (GLEIF), `evidence.py` (re-open cited pages with Extract), `decision.py` (routing, grades, ownership roles), `ledger.py` (resume, review queue, overrides and rollback, hash-chained audit), `recovery.py` (schema validation, drift alerts), `bench.py` (scoring), `scenarios.py`. `docs/`: discovery guide, 12-week plan, governance, runbook, adjudication notes.

Vendor data is fictional. Results reflect the sources Nimble and GLEIF returned on the dates in the result files.
