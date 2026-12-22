"""Regressions for the live path. All transports are local fakes."""
import json
from unittest.mock import Mock

import pytest

from supplier_exposure import pipeline, recovery, registry, scenarios
from supplier_exposure.client import AllowanceExhausted, Budget, BudgetExceeded, Nimble, NimbleError
from supplier_exposure.ledger import Ledger


def client(tmp_path, transport, **limits):
    c = Nimble(cache_dir=tmp_path, transport=transport, sleep=lambda _: None, budget=Budget(**limits))
    c.limiter.wait = lambda: None
    return c


def test_402_stops_entire_run_and_subsequent_calls(tmp_path, monkeypatch):
    monkeypatch.setattr(registry, "lookup", lambda *a, **kw: None)
    send = Mock(return_value=(402, {}, "exhausted"))
    c = client(tmp_path, send)
    with pytest.raises(AllowanceExhausted):
        pipeline.run(c, scenarios.PAYEES, {}, Ledger(":memory:"))
    with pytest.raises(AllowanceExhausted):
        c.extract("https://example.org")
    assert send.call_count == 1
    with pytest.raises(AllowanceExhausted):
        client(tmp_path, send).extract("https://example.org")
    assert send.call_count == 2


@pytest.mark.parametrize("status", [503, 599])
def test_uncertain_agent_creation_is_not_resubmitted(tmp_path, status):
    send = Mock(return_value=(status, {}, "no response"))
    c = client(tmp_path, send, agent_runs=5)
    with pytest.raises(NimbleError):
        pipeline.agent_rows(c, scenarios.PAYEES)
    assert send.call_count == c.budget.billed["agent_runs"] == 1


def test_search_retries_respect_attempt_limit(tmp_path):
    send = Mock(return_value=(503, {}, "unavailable"))
    c = client(tmp_path, send, api_calls=2)
    with pytest.raises(BudgetExceeded):
        c.search("x")
    assert send.call_count == c.budget.billed["api_calls"] == 2


def test_override_rollback_keeps_author_and_skips_retracted_entries(monkeypatch):
    db = Ledger(":memory:")
    db.save_decision("V", {"needs_review": True, "review_reason": "missing"})
    db.save_decision("V", {"needs_review": True, "review_reason": "conflict"})
    assert db.open_reviews() == [("V", "conflict")]
    with pytest.raises(KeyError):
        db.override_again("V", "Parent", "", "A")
    with monkeypatch.context() as m:
        m.setattr(db, "audit", Mock(side_effect=RuntimeError("write failed")))
        with pytest.raises(RuntimeError):
            db.resolve("V", "Parent", "", "A")
        assert db.open_reviews() == [("V", "conflict")]
        assert not db.db.in_transaction
    db.resolve("V", "Parent", "", "A")
    for actor in ("B", "C"):
        db.override_again("V", "Other", "", actor)
        db.rollback("V", "Lead", "wrong")
        row = db.decisions()["V"]
        assert (row["override"]["parent"], row["resolved_by"]) == ("Parent", "A")
    db.save_decision("V", {"needs_review": False})
    db.rollback("V", "Lead", "use latest decision")
    assert not db.open_reviews() and "override" not in db.decisions()["V"]
    assert db.verify_audit() == (True, None)


def test_cross_batch_conflicts_are_quarantined(monkeypatch):
    monkeypatch.setattr(pipeline, "BATCH", 1)
    a, b = scenarios.PAYEES[:2]
    first = {**a, "relationship": "subsidiary_or_division", "ultimate_parent": "Alpha"}
    second = {**b, "relationship": "cannot_verify"}

    def agent_run(input_data, **kwargs):
        rows = [first] if input_data[0]["payee_id"] == "V1" else [second, {**first, "ultimate_parent": "Other"}]
        return {"output": {"content": rows}}

    held = []
    assert pipeline.agent_rows(Mock(agent_run=agent_run), [a, b], quarantine=held) == {"V2": second}
    assert len(held) == 2
    broken = [{**first, "relationship": []}, {**first, "ultimate_parent": {}}, {**first, "source_url": 7}]
    clean, bad = recovery.validate_rows(broken, {"V1"})
    assert not clean and len(bad) == len(broken)
    assert not pipeline.agent_rows(Mock(), [a], {"V1": {**first, "payee_name": "Different vendor"}})


def test_registry_expires_but_replay_never_refreshes(tmp_path, monkeypatch):
    monkeypatch.setattr(registry, "CACHE", tmp_path / "registry.json")
    lookup = Mock(return_value=None)
    monkeypatch.setattr(registry, "find_entity", lookup)
    registry.lookup("Acme")
    registry.lookup("Acme", max_age_s=60)
    registry.lookup("Acme", replay=True, max_age_s=0)
    assert lookup.call_count == 1
    registry.lookup("Acme", max_age_s=0)
    assert lookup.call_count == 2


def test_verification_tracks_the_claim_and_retries_on_outage(tmp_path, monkeypatch):
    monkeypatch.setattr(registry, "lookup", lambda *a, **kw: None)
    payee = scenarios.PAYEES[0]
    row = {**payee, "relationship": "subsidiary_or_division", "ultimate_parent": "Alpha",
           "source_url": "https://example.org/alpha"}
    db = Ledger(":memory:")
    ok = (200, {}, json.dumps({"data": {"markdown": "No supporting quote."}}))
    send = Mock(side_effect=[scenarios.OK, *[(503, {}, "down")] * 5, ok, ok, scenarios.OK, ok])
    c = client(tmp_path, send)

    def run(age=None):
        return pipeline.run(c, [payee], {}, db, agent_log={"V1": row}, max_age_s=age)

    assert run()["status"] == "partial"
    assert run()["status"] == "complete"
    run()
    assert send.call_count == 7
    row.update(ultimate_parent="Bravo", source_url="https://example.org/bravo")
    run()
    assert send.call_count == 8
    run(0)
    assert send.call_count == 10
