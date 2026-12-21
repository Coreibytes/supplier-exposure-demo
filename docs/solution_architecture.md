# Solution design

```
ledger.csv ──> payee list ──> Search (lite) ──> evidence rule ──> sufficient? ──yes──> accepted, with URLs
                                                               └──no──> Web Search Agent (5 vendors per run)
                                                                          └──> cited answer + relationship
                                       all answers ──> SQLite/warehouse ownership table ──> group_exposure view ──> BI
                                       cannot_verify or no source ──> human review queue
```

## Choosing the Nimble tool

Following Nimble's own routing guidance: one closed fact goes to Search; a known URL goes to Extract or an Extract Template; synthesis across sources goes to a Web Search Agent. Here the cheap first pass is Search with `search_depth: lite`, and the agent (`use_case: enrichment`, `effort: high`, array output schema, five rows per run) handles only vendors where the search evidence is thin.

## Evidence rule (the part to challenge)

Accept a search answer only when at least two independent domains name the same parent and no rival parent has two. Everything else escalates. It is deliberately conservative: on the 20-vendor pilot it escalated 10 vendors. Under the strict scorer, plain search misses 5 vendors (Amazon Web Services, Segment, Qualtrics, Twilio, Datadog), all inside those 10, so 5 of the escalations were unnecessary. A customer can trade review cost for risk by changing `min_domains` in `extract.sufficient`.

## API behaviour the client handles (`src/supplier_exposure/client.py`)

- Bearer auth from `NIMBLE_API_KEY`.
- Own limiter below Nimble's documented 10 QPS Search limit.
- `429`: wait `Retry-After`, then backoff. `5xx`: backoff. Other `4xx`: fail with the body.
- `402`: monthly allowance spent; fail fast, never retry (free plan: 5,000 calls and 30 agent runs a month).
- Agent runs: create, poll while `is_active`, fetch result, treat `completed` as finished, not correct (rows returned are checked against rows sent).
- Every response is cached on disk so a run replays without a key (`--replay`) and re-runs are free.

## Data model

Legal payees are never merged. Ownership is a separate table joined only in the reporting layer (`sql/exposure.sql`), so grouping cannot change who gets paid.

## Decisions I would take to a customer

- Where does the ownership table live, and who may override a row?
- How often to re-verify (acquisitions change answers; Informatica, Juniper and HashiCorp all closed in 2025).
- What the review queue looks like for procurement, not for engineers.
