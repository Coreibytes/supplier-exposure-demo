# Answer-key adjudication

The answer key (`data/answer_key.json`) was written before any run, from public record as I knew it. After the runs, I compared each entry with the primary source the research agent cited for it.

| Result | Count |
|---|---|
| Key entries the agent's primary-source citation agreed with | 20 of 20 |
| Disagreements between key and agent | 0 |
| Key entries edited after the runs | 0 |

Primary sources the agent cited include SEC filings (Amazon 10-K and 8-K, Twilio and Datadog 10-K for FY2025), acquirers' completion press releases (IBM/HashiCorp, Broadcom/VMware, Cisco/Splunk, HPE/Juniper, Salesforce/Informatica, Microsoft/Nuance and GitHub, Google/Mandiant) and the CPP Investments release for Qualtrics. The URL for each vendor is in `runs/results.json` and on the dashboard.

Limits: the key and the agent agree, but the key was not built independently of what is publicly easy to find, and one agreeing source is not an audit. For a customer POC, a sample of the key would be checked by their own legal or procurement team.

Ledger history: the first 20-vendor ledger (`runs/v1_easy_ledger/`) was too easy; basic search got 19 of 20. I replaced vendors before running the agent, adding recent deal closes (Informatica, Juniper, HashiCorp), a private-equity owner (Qualtrics) and lesser-known subsidiaries (Twitch, Nuance, Segment). I had seen search results for the first ledger, not for the harder one.
