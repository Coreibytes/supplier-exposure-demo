"""Regression checks for read-only replay and durable live history."""
import hashlib
import json
from pathlib import Path
import runpy
import shutil
import sys

import pytest

from supplier_exposure import bench, registry
from supplier_exposure.client import Nimble
from supplier_exposure.ledger import Ledger

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_bench.py"


@pytest.fixture
def fixture_run(tmp_path, monkeypatch):
    shutil.copytree(ROOT / "data", tmp_path / "data")
    runs = tmp_path / "runs"
    runs.mkdir()
    (runs / "agent_log_full.json").write_text("{}")
    (runs / "agent_log_bench.json").write_text('{"other_split":{"payee_id":"other_split"}}')
    ledger = Ledger(str(runs / "ledger_pilot.db"))
    ledger.record("other", "registry", {"status": "keep"})
    ledger.db.close()

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(Nimble, "_http", lambda *a: pytest.fail("unexpected network request"))
    monkeypatch.setattr(registry, "_get", lambda *a: pytest.fail("unexpected registry lookup"))
    monkeypatch.setattr(sys, "dont_write_bytecode", True)

    def run(*args):
        monkeypatch.setattr(sys, "argv", [str(SCRIPT), "pilot", *args])
        runpy.run_path(str(SCRIPT), run_name="__main__")

    def policies(client, vendors, aliases, ledger, log, replay_registry, evidence_policy):
        assert replay_registry == client.replay
        is_memory = ledger.db.execute("PRAGMA database_list").fetchone()[2] == ""
        assert is_memory == client.replay
        if not is_memory:
            assert ledger.done("other", "registry") == {"status": "keep"}
        return {**dict.fromkeys("ABCD", {}), "agent_rows": {"P01": {"payee_id": "P01"}},
                "decisions": {}, "esc_c": [], "esc_d": []}

    monkeypatch.setattr(bench, "run_policies", policies)
    return runs, run


def test_offline_check_preserves_files_and_checks_row_details(fixture_run):
    runs, run = fixture_run
    out = runs / "bench_pilot.json"
    original = {p: p.read_bytes() for p in runs.iterdir()}
    run("--rebuild-from-cache")
    result = json.loads(out.read_text())
    assert result["key_sha256"] == hashlib.sha256(Path("data/pilot/answer_key.json").read_bytes()).hexdigest()
    original[out] = out.read_bytes()
    run("--replay")
    assert {p: p.read_bytes() for p in runs.iterdir()} == original
    result["policies"]["A"]["per"]["P01"]["verdict"] = "incorrect"
    out.write_text(json.dumps(result))
    with pytest.raises(ValueError, match="policies"):
        run("--replay")


def test_live_run_keeps_other_splits_and_resumes_ledger(fixture_run):
    runs, run = fixture_run
    run()
    assert set(json.loads((runs / "agent_log_bench.json").read_text())) == {"P01", "other_split"}
