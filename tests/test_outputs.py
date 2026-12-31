import json
import subprocess
import sys

from yc.config import ROOT, load_config


def test_results_claims_consistent():
    r = json.loads((ROOT / "reports" / "results.json").read_text(encoding="utf-8"))
    assert r["n_claims"] == len(r["claims"])
    assert r["n_pass"] == sum(v["pass"] for v in r["claims"].values())
    assert set(r["claims"]) >= {"h12_ns_beats_rw_all", "extension_h12_beats_rw"}


def test_windows_match_config():
    cfg = load_config()
    r = json.loads((ROOT / "reports" / "results.json").read_text(encoding="utf-8"))
    for h in map(str, cfg["forecast"]["horizons"]):
        assert r["forecast"]["targets"][h]["first_target"] == cfg["forecast"]["oos_start"]
        assert r["forecast"]["registered"][h]["first_origin"] == cfg["forecast"]["oos_start"]
        assert r["forecast"]["registered"][h]["last_target"] <= cfg["data"]["end"]


def test_quantlib_check_passed():
    r = json.loads((ROOT / "reports" / "results.json").read_text(encoding="utf-8"))
    assert r["quantlib"]["pass"]


def test_documents_in_sync():
    for script in ("render.py", "make_notebook.py"):
        out = subprocess.run([sys.executable, str(ROOT / "tools" / script), "--check"], capture_output=True, text=True)
        assert out.returncode == 0, out.stdout + out.stderr
