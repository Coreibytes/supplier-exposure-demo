# Runbook

## Choose the benchmark mode

Run from the repository root after [installing the package](../README.md). Substitute `dev` or `holdout` for `pilot`. Put `primary_required` after the split to test strict mode.

| Command | Effect |
|---|---|
| `python scripts/run_bench.py pilot --replay` | Offline, read-only. Compares decisions, citations, per-vendor outcomes, escalations and answer-key digest. Ignores recording date, code revision, usage and billing metadata. |
| `python scripts/run_bench.py pilot --rebuild-from-cache` | Offline. Replaces the selected result JSON and preserves the original recording date when available. Inspect the diff before accepting a new baseline. |
| `python scripts/run_bench.py pilot` | Enables network access on cache misses. Reuses the split and policy ledger. Can update recorded files and incur charges. |

Use `NIMBLE_API_KEY` only for a network-enabled run. Per invocation, the runner reserves up to 400 Search and Extract POST attempts combined. Only standard holdout allows new agent creation, capped at eight attempts. Other runs depend on existing agent responses. The `billed` counter reserves attempts, including retries. Reconcile actual charges with the provider.

## Recover a run

| Symptom | Action |
|---|---|
| Replay mismatch or missing cache | Check the input files, answer-key digest and code revision first. Keep the failed baseline for comparison. |
| HTTP 402 or `BudgetExceeded` | Stop and reconcile the account or local budget. Earlier calls may have incurred charges. The client blocks additional network calls after a 402. |
| HTTP 429 or temporary outage | The client honors Retry-After or backs off. It retries transient search, extraction and polling failures. After an uncertain agent creation or lost polling result, check the provider for an existing run before relaunching. |
| Pipeline status `partial` | Inspect failed web or citation steps. Resume with the same ledger and stable payee IDs. The benchmark harness can also fail earlier during bulk search or agent calls. |
| Missing, conflicting or malformed agent rows | Inspect `pipeline.run()`'s `quarantine` and the review queue. Confirm the vendor ID and legal entity before resolving. |
| Ownership change or evidence downgrade | Compare two decision maps with `recovery.compare_runs`. Inspect dates and source text. A registry can lag an acquisition. |
| Incorrect manual decision | Use `Ledger.rollback(vendor_id, by, reason)`. Check the restored analyst and resolution with `decisions()`, then call `verify_audit()`. |

## Resume limits

The ledger keys steps by payee ID and step. Use a separate ledger when IDs change meaning. Each save is local, so a whole run can stop partway. Approved overrides appear alongside the model decision in `Ledger.decisions()`. The benchmark and site do not automatically apply them.

For a freshness test, pass `max_age_s` to `pipeline.run()`. This checks ledger steps, registry timestamps and response-file ages. An explicitly supplied agent log is reused. File age can reflect a checkout date, so check source dates separately. Replay always uses recorded data.
