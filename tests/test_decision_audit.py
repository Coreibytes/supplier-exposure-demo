"""Regression cases from the independent decision and attribution audit."""
from pathlib import Path

import pytest

from supplier_exposure import bench, decision, evaluate

ROOT = Path(__file__).resolve().parents[1]
ABSTAIN = {"claim": "abstain", "parent": None}


def test_twilio_and_segment_cross_nine_percent_together():
    vendors, key, _ = bench.load_pilot(ROOT)
    claims = {"P17": {"claim": "independent", "parent": "twilio"},
              "P18": {"claim": "parent", "parent": "twilio"}}
    _, expected, actual = bench.exposure_error(vendors, key, claims)
    assert expected["twilio"] == actual["twilio"] == 1_030_000
    limits = [0.09, 0.095]
    flags = bench.flagged_sweep(vendors, key, claims, limits)
    assert "twilio" not in flags[0]["missed_flags"]
    claims["P18"] = ABSTAIN
    flags = bench.flagged_sweep(vendors, key, claims, limits)
    assert "twilio" in flags[0]["missed_flags"]
    assert "twilio" not in flags[1]["missed_flags"]


@pytest.mark.parametrize("claim", [ABSTAIN, {"claim": "independent", "parent": "apollo"}])
def test_namesakes_remain_in_different_groups(claim):
    vendors, key = bench.load_vendors(ROOT)
    pair = [v for v in vendors if v["payee_id"] in {"H06", "H07"}]
    assert {v["payee_name"] for v in pair} == {"Apollo.io", "Apollo Global Management"}
    _, _, groups = bench.exposure_error(pair, key, {"H06": claim, "H07": claim})
    assert sorted(groups.values()) == [380_000, 820_000]


def test_accepted_sponsor_does_not_rewrite_prediction_to_first_reference():
    vendor = {"payee_id": "X", "payee_name": "Example", "annual_spend_usd": 100}
    claims = {"X": {"claim": "parent", "parent": "vista"}}
    for accepted in (["kkr", "vista"], ["vista", "kkr"]):
        key = {"X": {"outcome": "resolved", "accept": accepted}}
        assert bench.score([vendor], key, claims)["correct"] == 1
        _, _, groups = bench.exposure_error([vendor], key, claims)
        assert groups == {"vista": 100}


@pytest.mark.parametrize("status, review", [("LAPSED", True), ("ISSUED", False)])
def test_registry_currency_controls_aws_attribution(status, review):
    reg = {"kind": "parent", "status": status, "parent": "Amazon.com, Inc."}
    d = decision.finalize({"payee_name": "Amazon Web Services"}, {}, reg,
                          {"top": "amazon"}, "registry+web", "amazon")
    assert d["needs_review"] is review
    assert d["roles"]["status"] == ("unresolved" if review else "resolved")
    assert d["roles"]["ultimate_accounting_parent"] == (None if review else reg["parent"])
    assert bench.claim_from_decision(d) == (ABSTAIN if review else {"claim": "parent", "parent": "amazon"})


def test_sponsor_is_not_an_accounting_parent_without_registry_evidence():
    roles = decision.roles({"payee_name": "Qualtrics"}, {"parent": "silverlake"}, {"kind": "silent"})
    assert roles["sponsor"] == "silverlake"
    assert roles["ultimate_accounting_parent"] is None


@pytest.mark.parametrize("grade", ["verified", "registry", "corroborated", "independent_listed"])
def test_review_prevents_a_claim_even_if_graded(grade):
    d = {"payee": "Acme", "parent": "example", "grade": grade, "needs_review": True}
    assert bench.claim_from_decision(d) == ABSTAIN


@pytest.mark.parametrize("kind, status", [
    ("silent", "listed"), ("no_parent", "listed"), ("no_parent", "no_supporting_quote"),
])
def test_strict_policy_rejects_independence_by_listing_or_exception(kind, status):
    reg = {"kind": kind, "reason": "NO_KNOWN_PERSON", "status": "ISSUED"}
    row = {"ultimate_parent": "Acme", "relationship": "independent"}
    d = decision.finalize({"payee_name": "Acme"}, {}, reg, {}, "thin_evidence", None,
                          agent_row=row, evidence_policy="primary_required",
                          verification={"status": status, "url": "https://example.org"})
    assert d["needs_review"]
    assert d["roles"]["status"] == "unresolved"
    assert bench.claim_from_decision(d) == ABSTAIN


def test_legacy_scorer_requires_an_explicit_claim():
    vendors, key = evaluate.load(ROOT / "data" / "pilot")
    for predictions in ({}, {"P01": {"claimed": False, "parent": "amazon"}}):
        result = evaluate.score(vendors, key, {"predictions": predictions})
        assert result["correct"] == result["incorrect"] == 0
        assert result["missed"] == len(vendors)
        assert result["groups"] == len(vendors)
