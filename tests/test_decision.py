from supplier_exposure import decision

AL = {"ibm": ["ibm", "international business machines"]}
P = {"payee_id": "P1", "payee_name": "HashiCorp", "category": "x"}


def web(top=None, domains=0, rivals=None, suff=False):
    return {"top": top, "top_domains": domains, "rivals": rivals or {}, "urls": ["https://a"], "sufficient": suff}


def test_registry_parent_without_web_conflict_is_accepted_cheaply():
    reg = {"kind": "parent", "parent": "IBM CORP", "as_of": "2025-03-01", "status": "ISSUED"}
    ok, path, pk = decision.route("Red Hat", reg, web())
    assert ok and path == "registry" and pk == "ibm"


def test_registry_vs_web_conflict_escalates():
    reg = {"kind": "parent", "parent": "Dell", "as_of": "2020-01-01", "status": "LAPSED"}
    ok, path, _ = decision.route("VMware", reg, web("broadcom", 3, suff=True))
    assert not ok and path.startswith("conflict")


def test_registry_exception_is_never_accepted_as_proof_of_independence():
    reg = {"kind": "no_parent", "reason": "NO_KNOWN_PERSON", "as_of": "2023-01-01", "status": "ISSUED"}
    ok, path, _ = decision.route("Zendesk", reg, web())
    assert not ok and path == "registry_exception_not_proof"


def test_registry_independent_but_web_names_a_parent_escalates():
    reg = {"kind": "no_parent", "reason": "NATURAL_PERSONS", "as_of": "2023-01-01", "status": "ISSUED"}
    ok, path, _ = decision.route("Juniper Networks", reg, web("hewlett", 2, suff=True))
    assert not ok and "registry_says_independent" in path


def test_thin_evidence_escalates():
    ok, path, _ = decision.route("Segment", {"kind": "silent", "why": "no LEI"}, web("twilio", 1))
    assert not ok and path == "thin_evidence"


def test_cited_but_unverified_answer_goes_to_review():
    reg = {"kind": "silent", "why": "no LEI"}
    row = {"ultimate_parent": "IBM", "relationship": "subsidiary_or_division", "source_url": "https://x"}
    d = decision.finalize(P, AL, reg, web(), "thin_evidence", None, agent_row=row,
                          verification={"status": "no_supporting_quote", "url": "https://x"})
    assert d["grade"] == "cited" and d["needs_review"]


def test_verified_answer_is_graded_verified_and_not_queued():
    reg = {"kind": "silent", "why": "no LEI"}
    row = {"ultimate_parent": "IBM", "relationship": "subsidiary_or_division", "source_url": "https://x"}
    d = decision.finalize(P, AL, reg, web(), "thin_evidence", None, agent_row=row,
                          verification={"status": "verified", "url": "https://x", "quote": "IBM completes acquisition of HashiCorp"})
    assert d["grade"] == "verified" and not d["needs_review"] and d["parent"] == "ibm"


def test_verified_web_answer_that_contradicts_registry_parent_is_queued():
    reg = {"kind": "parent", "parent": "Dell Technologies", "as_of": "2019-01-01", "status": "ISSUED"}
    row = {"ultimate_parent": "Broadcom", "relationship": "subsidiary_or_division"}
    d = decision.finalize({"payee_name": "VMware"}, AL, reg, web(), "conflict:registry_vs_web", None, agent_row=row,
                          verification={"status": "verified", "url": "u", "quote": "q"})
    assert d["needs_review"] and "registry_disagrees" in d["flags"]


def test_registry_exception_without_corroboration_is_not_proof_of_independence():
    reg = {"kind": "silent", "why": "NON_PUBLIC"}
    assert decision.registry_view({"entity": "Q", "parent": None, "exception": "NON_PUBLIC"})["kind"] == "silent"
    assert reg["kind"] == "silent"


def test_generic_name_without_registry_is_not_assigned():
    from supplier_exposure import decision
    reg = {"kind": "silent", "why": "no LEI found"}
    d = decision.finalize({"payee_name": "Pinnacle Solutions LLC"}, {}, reg, {"top": None, "urls": []}, "agent",
                          None, agent_row={"relationship": "subsidiary_or_division", "ultimate_parent": "Akima"},
                          verification={"status": "verified"})
    assert d["parent"] is None and d["grade"] == "unproven" and d["needs_review"]


def test_generic_name_accepted_only_when_web_and_agent_agree():
    from supplier_exposure import decision
    reg = {"kind": "silent", "why": "no LEI found"}
    row = {"relationship": "subsidiary_or_division", "ultimate_parent": "Salesforce"}
    ok = decision.finalize({"payee_name": "Slack Technologies"}, {}, reg, {"top": "salesforce", "urls": []}, "agent", None,
                           agent_row=row, verification={"status": "verified"})
    assert ok["parent"] == "salesforce"
    bad = decision.finalize({"payee_name": "Slack Technologies"}, {}, reg, {"top": None, "urls": []}, "agent", None,
                            agent_row=row, verification={"status": "verified"})
    assert bad["parent"] is None and bad["needs_review"]
