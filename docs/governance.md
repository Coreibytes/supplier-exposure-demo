# Data and access boundaries

The demo uses public company names, synthetic transactions and recorded responses. It has no customer data integration or audited controls.

| Boundary | Current behavior |
|---|---|
| Offline replay | Reads recorded inputs and checks results with an in-memory ledger. No key is required. |
| Network-enabled mode | Search sends a vendor name to Nimble. Agent input includes payee ID, name and category. Extract receives the cited URL. GLEIF gets the name. Spend and invoice amounts stay local. |
| Credentials | One `NIMBLE_API_KEY` supplies all Nimble calls in the process. An optional local `.env` is ignored by Git. Rotate the previously shared demo key before reuse. There is no per-user authorization. |
| Records | Cache files can contain full web pages, names, URLs and other third-party content. JSON results include source excerpts. Local SQLite holds resumable steps, decisions, reviews, analyst names and override history. |
| Publication | The static site can expose any data included in its generated files. Keep customer inputs, evidence and ledgers out of this repository and deployment. |

The audit chain checks the sequence of recorded audit events. A person with database write access could replace the chain or truncate its tail. It provides no independent protection for the other tables. Analyst identities are supplied by the caller.

The library supports age-based refresh. The benchmark runner reuses recorded responses by default, and saved agent logs have no automatic expiry. There is no retention job. Agree deletion periods for responses, exports and backups before a pilot.

Before using real data, approve the fields sent to each provider, check redistribution rights, restrict access, protect stored data and define a separate audit destination. Customer authentication, managed secrets, encryption at rest and a hosted application remain design work.
