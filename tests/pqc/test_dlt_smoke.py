"""Real-backend smoke test of the local positive campaign."""

import json
import sys

from test_hsl_auth_v2 import pytestmark

from lab.hsl_v2_dlt.analyze import analyze
from lab.hsl_v2_dlt.campaign import run
from lab.hsl_v2_dlt.provenance import ROOT


def test_positive_campaign_and_deterministic_reanalysis(tmp_path):
    # The repository root is already in pytest's import path. Spawned
    # workers receive that same path from Python's multiprocessing.
    assert str(ROOT) in sys.path
    output = tmp_path / "run"
    result = run(ROOT / "lab/hsl_v2_dlt/criteria.json", output)
    assert {name: item["verdict"] for name, item in result.items()} == {
        "POS-01": "PASS", "CAP-02a": "PASS", "TRANSPORT-SPLIT": "PASS",
    }
    verdicts = (output / "verdicts.json").read_bytes()
    assert analyze(output) == result
    assert (output / "verdicts.json").read_bytes() == verdicts
    manifest = json.loads((output / "manifest.json").read_bytes())
    assert manifest["backend"]["oqs_version"] == "0.16.0"
    assert "No private keys" in (output / "secret-scan.txt").read_text()
