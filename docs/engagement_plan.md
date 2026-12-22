# 12-week engagement plan

Each phase ends with measurable exit criteria, agreed in week 1. Numbers marked (set) are agreed with the customer; the repository shows what was measured on the demo data.

| Weeks | Work | Exit criteria |
|---|---|---|
| 1-2 Discover | Walk the decision, sample 100 real vendors, agree evidence policy, data access and owner. Hand-verify the sample to make an answer key and lock it. | Locked key of 100 vendors; evidence policy signed off; named business owner |
| 3-4 Baseline | Measure today's manual process: minutes per vendor, error rate against the key. Run the pipeline on the sample in replay mode. | Baseline error rate and cost per vendor measured, not estimated |
| 5-6 Build | Connect vendor feed, identity fields, review queue, audit trail. Failure scenarios run against the customer's configuration. | All failure scenarios pass; zero duplicate decisions on resume |
| 7-8 Pilot | Run on 500 vendors in parallel with analysts. Weekly review of disagreements. | False ownership assignments at or below (set); every unsupported claim explained |
| 9-10 Harden | Fresh blind holdout from new vendors. Freshness policy, alerting on data drift, access controls reviewed by the customer's security team. | Holdout results within (set) of pilot; security review closed |
| 11-12 Hand over | Runbook, training, cost report, decision on scale-up. | Customer team operates a full run alone; go or no-go with measured cost per verified relationship |

Risks and the plan for each: generic vendor names (require identity fields), stale sources (freshness policy and drift alerts), registry gaps (never treated as proof of independence), vendor allowance exhaustion (spend guard stops before billing).
