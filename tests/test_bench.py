from supplier_exposure import bench

V = [
    {"payee_id": "a", "payee_name": "Acme Cloud", "annual_spend_usd": 100, "segment": "x", "split": "dev"},
    {"payee_id": "b", "payee_name": "Solo Inc", "annual_spend_usd": 50, "segment": "x", "split": "dev"},
    {"payee_id": "c", "payee_name": "Pinnacle Solutions LLC", "annual_spend_usd": 25, "segment": "x", "split": "dev"},
]
K = {
    "a": {"outcome": "resolved", "accept": ["bigco"]},
    "b": {"outcome": "independent", "accept": []},
    "c": {"outcome": "unresolved", "accept": []},
}


def test_empty_predictions_score_zero_correct():
    s = bench.score(V, K, {})
    assert s.get("correct", 0) == 0
    assert s["missed"] == 2 and s["correct_abstention"] == 1


def test_verdicts():
    ab = {"claim": "abstain", "parent": None}
    assert bench.verdict({"claim": "parent", "parent": "bigco"}, K["a"]) == "correct"
    assert bench.verdict({"claim": "parent", "parent": "other"}, K["a"]) == "false_assignment"
    assert bench.verdict({"claim": "independent", "parent": None}, K["a"]) == "false_assignment"
    assert bench.verdict({"claim": "independent", "parent": None}, K["b"]) == "correct"
    assert bench.verdict({"claim": "parent", "parent": "x"}, K["b"]) == "false_assignment"
    assert bench.verdict(ab, K["c"]) == "correct_abstention"
    assert bench.verdict({"claim": "parent", "parent": "x"}, K["c"]) == "unsupported_claim"
    assert bench.verdict(ab, K["a"]) == "missed"


def test_exposure_error_zero_when_perfect_and_positive_when_abstaining():
    perfect = {"a": {"claim": "parent", "parent": "bigco"}, "b": {"claim": "independent", "parent": None},
               "c": {"claim": "abstain", "parent": None}}
    assert bench.exposure_error(V, K, perfect)[0] == 0
    assert bench.exposure_error(V, K, {})[0] > 0


def test_agent_claim_adapter_abstains_on_cannot_verify():
    assert bench.claim_from_agent({"relationship": "cannot_verify", "ultimate_parent": "X"})["claim"] == "abstain"
    assert bench.claim_from_agent(None)["claim"] == "abstain"


def test_aws_parent_is_not_mistaken_for_own_holding():
    d = {"payee": "Amazon Web Services", "parent": "amazon", "grade": "registry"}
    assert bench.claim_from_decision(d)["claim"] == "parent"
    d = {"payee": "Stripe", "parent": "stripe", "grade": "registry"}
    assert bench.claim_from_decision(d)["claim"] == "independent"


def test_accepted_alias_does_not_create_exposure_error():
    v = [{"payee_id": "r", "payee_name": "Red Hat", "annual_spend_usd": 10}]
    k = {"r": {"outcome": "resolved", "accept": ["ibm", "international"]}}
    assert bench.exposure_error(v, k, {"r": {"claim": "parent", "parent": "international"}})[0] == 0
