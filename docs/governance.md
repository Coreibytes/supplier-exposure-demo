# Data, access and retention

Status: **design plus what the code does today**. Nothing here is an audited control.

- **Data handled:** vendor legal names, categories, annual spend. No personal data. Invoices in the demo are synthetic.
- **What leaves the network:** vendor names go to Nimble (search, extract, agent runs) and GLEIF (public registry). Spend amounts are not sent.
- **Credentials:** the Nimble key is read from the environment (`NIMBLE_API_KEY`), never written to disk by the code, and the cache holds responses only. The key was shared for this demo and should be rotated.
- **Retention:** `runs/cache` holds API responses. Default policy proposed: delete after 90 days; evidence older than the freshness policy is re-verified, not reused.
- **Audit:** every decision and override is recorded in a hash-chained table; tampering is detected by `verify_audit`. Overrides can be rolled back; history is kept.
- **Not built:** user roles, encryption at rest, SSO, hosted deployment, hybrid or on-prem option, SOC 2 work. Do not describe the demo as enterprise-ready until these are validated.
