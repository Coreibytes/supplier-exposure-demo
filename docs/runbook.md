# Runbook

| Symptom | Meaning | Action |
|---|---|---|
| Run status `partial` | Nimble was unavailable for some vendors | Re-run; only the failed vendors are retried |
| `BudgetExceeded` | Spend guard stopped before a billed call | Raise the limit deliberately or wait; nothing was billed |
| HTTP 402 | Monthly allowance spent | Stop; contact account owner |
| Many `registry_disagrees` flags | Registry lags recent deals or a source changed | Review; compare runs with `recovery.compare_runs` |
| Quarantined agent rows | Schema violation or conflicting duplicate | A person decides; do not auto-use |
| Wrong override | Analyst error | `Ledger.rollback(vendor, by, reason)`; audit keeps both |

Replay mode (`--replay`) reads only cached responses and bills nothing; fresh mode calls the APIs; the demo page is static.
