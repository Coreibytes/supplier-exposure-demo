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

## Scoring corrections made after the first results (Dec 21)
1. The first scorer fell back to a vendor's own name when no parent was predicted, so an empty prediction set scored "correct" for independents, and "Amazon Web Services" fell into the Amazon group by coincidence. Replaced with outcome-based scoring (`bench.py`); an empty prediction set scores zero correct (tested). Pilot numbers are restated: at a 15% limit plain search does **not** flag Amazon.
2. After the blind holdout, an identity guard was added for generic vendor names. The holdout is no longer blind; a fresh holdout is needed before claiming the fix generalises. It over-abstains on some real vendors (Concur Technologies, Slack Technologies, Tableau Software, ZoomInfo Technologies, Pivotal Software).
3. Exposure error was recomputed after fixing a spelling-variant bug (a parent accepted by the key but spelled differently, such as "International" for IBM, was counted as misplaced spend). Stored result files carry the corrected values; the frozen blind holdout's error for the production pipeline is unchanged.
4. A prefix match was added to the scorer after the key was locked ("paloalto" accepted for "palo"); the key file is unchanged.
5. Known unresolved failures: Square renamed Block (a rename read as a parent), FireEye (name retired and split), SecureWorks (two sources agreed on a stale owner).
