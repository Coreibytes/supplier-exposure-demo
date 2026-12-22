import csv
import json
from pathlib import Path

from supplier_exposure import evaluate

D = Path(__file__).parent.parent / "data" / "pilot"


def test_ledger_and_key_line_up():
    payees, key = evaluate.load(D)
    assert len(payees) == 20 and set(key["payees"]) == {p["payee_id"] for p in payees}
    tx = list(csv.DictReader(open(D / "transactions.csv")))
    total = sum(float(t["amount_usd"]) for t in tx)
    assert round(total) == sum(p["annual_spend_usd"] for p in payees)


def test_perfect_prediction_scores_perfect_and_groups_spend():
    payees, key = evaluate.load(D)
    preds = {p["payee_id"]: {"parent": key["payees"][p["payee_id"]]["parent"], "claimed": True} for p in payees}
    s = evaluate.score(payees, key, {"predictions": preds})
    assert s["correct"] == 20 and s["top_group"] == "amazon"
    assert s["group_spend"]["amazon"] == 1_820_000


def test_missing_a_parent_is_missed_not_incorrect():
    payees, key = evaluate.load(D)
    s = evaluate.score(payees, key, {"predictions": {}})
    assert s["incorrect"] == 0 and s["missed"] > 0


def test_wrong_parent_is_incorrect():
    payees, key = evaluate.load(D)
    preds = {"P12": {"parent": "dell", "claimed": True}}
    s = evaluate.score(payees, key, {"predictions": preds})
    assert s["per_payee"]["P12"]["verdict"] == "incorrect"


def test_dollars_use_published_prices():
    u = {"search_calls": {"lite": 1000, "standard": 0}, "agent_runs": {"high": 2}}
    assert evaluate.dollars(u) == round(1.10 + 1.00, 4)
