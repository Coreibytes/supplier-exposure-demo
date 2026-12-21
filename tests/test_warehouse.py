import json
import shutil
from pathlib import Path

from supplier_exposure import warehouse

ROOT = Path(__file__).parent.parent


def test_group_view_rolls_payees_up_to_parent(tmp_path):
    (tmp_path / "runs").mkdir()
    for d in ("data", "sql"):
        shutil.copytree(ROOT / d, tmp_path / d)
    per = {"P01": {"predicted": "amazon", "verdict": "correct", "needs_review": False, "urls": ["u"]},
           "P02": {"predicted": "amazon", "verdict": "correct", "needs_review": False, "urls": []}}
    (tmp_path / "runs/results.json").write_text(json.dumps({"A": {"per_payee": per}}))
    con = warehouse.build(tmp_path, db=tmp_path / "x.db")
    row = con.execute("SELECT payees, spend_usd FROM group_exposure WHERE parent='amazon'").fetchone()
    assert row == (2, 1_680_000)
