# How the comparison works

[The benchmark](../src/supplier_exposure/bench.py) runs four policies on the same vendors. For a fair comparison, the harness obtains agent answers for every vendor and reuses those rows. An escalation count describes whom a policy would send for research. The demo estimates costs using [assumed unit rates](../src/supplier_exposure/impact.py) and batches of five. Replay incurs no API charges.

| Policy | Standard | Strict (`primary_required`) |
|---|---|---|
| A · Search | Take the leading parent from search snippets | Same |
| B · Agent | Use the agent's answer for every vendor | Same |
| C · Selective | Use search if two domains agree and no rival appears. Otherwise use B. | Send everyone to B. C skips citation checks. |
| D · Pipeline | Combine GLEIF, search, agent research and citation checks | Only the `registry` and `verified` grades can pass, subject to review rules |

## How D decides

1. Look up a candidate registry entity by name and collect search snippets. A registry parent usually passes unless at least two domains favor a different group. A registry exception sends the record to research. A noncurrent parent registration requires review.
2. With no registry signal, standard mode accepts an uncontested answer from two domains unless the name looks generic. Strict mode sends web-only cases to research. Separate domains can repeat the same reporting.
3. Validate the agent's batch against requested IDs, names and field types. Quarantine conflicting duplicates. For generic names without a registry parent, the agent's proposed owner must also match the leading web result.
4. Inspect the cited page with Nimble Extract or its cached response. A pattern match for the two names and direction of ownership earns the internal grade `verified` when a URL and quote are present. The checker filters some planned and disputed deals. It can miss paraphrases or accept an outdated transaction and cannot authenticate the publisher.
5. Hold unsupported or contradictory claims for review. In standard mode `corroborated` can reflect agreement between sources, and `rename_signal` handles a change of name. A registry exception plus an agent's independent classification can produce `independent_as_reported` or `independent_listed`. Even a stock listing cannot establish the absence of a controlling parent.

## What the output represents

Search, aliases and scoring depend on the first meaningful name token in several places. Similar names can collide. GLEIF's entity and LEI are candidates until someone checks a legal identifier. The reported direct parent, ultimate accounting parent and possible sponsor are separate fields. Sponsor detection uses a small name list. Review status takes precedence over any candidate owner.

[The pipeline](../src/supplier_exposure/pipeline.py) saves local decisions in SQLite. The site reads the benchmark JSON files. The separate [warehouse example](../sql/exposure.sql) uses the older A–C outputs. A customer deployment would need a reviewed export that applies overrides, reconciles totals and keeps payment instructions untouched.
