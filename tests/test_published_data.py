"""The public dashboard must be reproducible using only checked-in results."""
import json
from pathlib import Path
import runpy
import shutil


def test_published_dashboard_matches_recorded_results(monkeypatch, tmp_path):
    root = Path(__file__).resolve().parents[1]
    shutil.copytree(root / "data", tmp_path / "data")
    (tmp_path / "runs").mkdir()
    for path in (root / "runs").glob("*.json"):
        shutil.copyfile(path, tmp_path / "runs" / path.name)
    (tmp_path / "runs" / "cache").symlink_to(root / "runs" / "cache", target_is_directory=True)
    (tmp_path / "site").mkdir()
    monkeypatch.chdir(tmp_path)
    runpy.run_path(str(root / "scripts" / "build_site_data.py"))
    snapshot = Path("site/data.js").read_text()
    assert snapshot == (root / "site/data.js").read_text()
    data = json.loads(snapshot.strip().removeprefix("window.DATA = ").removesuffix(";"))
    pilot = data["pilot"]
    assert sum(v["spend"] for v in pilot if v["g"]["D"] == "twilio") == 1_030_000
    assert sum(v["spend"] for v in pilot if v["g"]["D"] == "amazon") == 1_820_000
    assert all(v["sources"] or v["review"] for v in pilot)
    assert all(v["g"]["D"].startswith("own:") for v in pilot if v["review"])
