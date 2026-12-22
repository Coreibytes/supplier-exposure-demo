import pytest

from supplier_exposure.ledger import Ledger


def test_steps_are_recorded_so_a_rerun_skips_them(tmp_path):
    L = Ledger(tmp_path / "l.db")
    assert L.done("P1", "web") is None
    L.record("P1", "web", {"top": "ibm"})
    assert L.done("P1", "web") == {"top": "ibm"}


def test_review_queue_and_override_are_audited(tmp_path):
    L = Ledger(tmp_path / "l.db")
    L.save_decision("P1", {"parent": None, "grade": "unproven", "needs_review": True, "review_reason": "no evidence", "path": "x"})
    assert L.open_reviews() == [("P1", "no evidence")]
    L.resolve("P1", "ibm", "confirmed on IBM newsroom", "marvin")
    assert L.open_reviews() == []
    assert L.decisions()["P1"]["override"]["parent"] == "ibm"
    with pytest.raises(KeyError):
        L.resolve("P1", "ibm", "again", "marvin")
    assert L.verify_audit() == (True, None)


def test_tampering_with_the_audit_trail_is_detected(tmp_path):
    L = Ledger(tmp_path / "l.db")
    L.audit("a", "x", {"n": 1})
    L.audit("a", "x", {"n": 2})
    L.db.execute("UPDATE audit SET payload='{\"n\": 99}' WHERE seq=1")
    L.db.commit()
    ok, seq = L.verify_audit()
    assert not ok and seq == 1
