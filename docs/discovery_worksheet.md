# Discovery worksheet: supplier concentration

A sample discovery plan for the scenario in this demo (fictional buyer, Harbor & Pine Ltd., $11.1M of annual supplier spend across 20 vendors). Written the way I would run the first call with a CFO or Controller. The MEDDICC column shows what each question is trying to confirm.

| Ask | Why | MEDDICC |
|---|---|---|
| Walk me through the last time a vendor's ownership changed and you found out late. What did it cost? | Real event beats hypothetical | Pain |
| Do you have a policy limit on exposure to one supplier group? Who checks it, and how often? | Finds the metric the CFO already owns | Metrics |
| Where does vendor master data come from, and who maintains parent and ownership fields? | Data source and owner | Identify pain, Champion |
| What happens when a renewal is signed and the parent has changed? | Decision moment the product must hit | Decision process |
| Which three vendors would hurt most if they changed terms tomorrow? | Gives the first POC scope | Metrics |
| Who signs off on a data-vendor purchase and what security review applies? | Procurement path | Economic buyer, Decision criteria |
| What does a wrong ownership answer cost you compared with a missed one? | Sets the review threshold | Decision criteria |
| What are you doing today, and why has it not been fixed? | Competition and inertia | Competition |

## What the POC has to prove

1. Coverage: share of vendors with a sourced parent, no human work.
2. Accuracy: wrong and missed answers against a customer-checked sample.
3. Review rate: share the system hands to a person, and whether those are the right ones.
4. Cost per verified vendor at their real vendor count.
5. Fit: output lands in the tables their BI tool already reads (`sql/exposure.sql`).

I have not run this on a real customer. It is a plan.
