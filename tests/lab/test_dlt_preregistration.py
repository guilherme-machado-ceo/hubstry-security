"""The complement is a declaration. It is not a campaign result."""

import hashlib
import json
import subprocess
from pathlib import Path

import pytest

from lab.hsl_v2_dlt.provenance import ROOT, committed_sources

COMPLEMENT = ROOT / "lab/hsl_v2_dlt/criteria-gate-a-complement.json"
HISTORICAL = "lab/hsl_v2_dlt/criteria.json"
PROTECTED = (
    "lab/hsl_v2_dlt/envelope.py",
    "hsl/hsl_auth_v2.py",
    "post-quantum/pqc_provider.py",
    "post-quantum/oqs_adapter.py",
    "docs/research/evidence/hsl-v2-dlt/qualification-01/verdicts.json",
    "docs/research/evidence/hsl-v2-dlt/qualification-02/verdicts.json",
    "docs/research/evidence/hsl-v2-dlt/qualification-05/verdicts.json",
    "docs/research/evidence/hsl-v2-dlt/qualification-06/verdicts.json",
    "docs/research/evidence/hsl-v2-dlt/backend-absent/verdicts.json",
)


def _head_blob(path):
    return subprocess.check_output(["git", "-C", str(ROOT), "show", f"HEAD:{path}"])


def test_historical_criteria_and_protected_files_match_head():
    assert (ROOT / HISTORICAL).read_bytes() == _head_blob(HISTORICAL)
    for path in PROTECTED:
        assert (ROOT / path).read_bytes() == _head_blob(path)


def test_complement_is_preregistered_and_has_no_observed_result():
    data = json.loads(COMPLEMENT.read_text(encoding="utf-8"))
    assert data["status"] == "preregistered"
    assert data["observed"] is False
    assert data["evidence"] == "NOT TESTED"
    assert "verdicts" not in data
    assert all(item["observed"] is False for item in data["scenarios"])
    assert hashlib.sha256(COMPLEMENT.read_bytes()).hexdigest() == (
        "460d262fe86d0d900358794a981da3732b80ca325035847305228a4a324e5874"
    )


def test_uncommitted_tree_cannot_collect_the_complement_as_a_campaign(tmp_path):
    with pytest.raises(ValueError):
        committed_sources(COMPLEMENT.read_bytes())
    assert not (tmp_path / "verdicts.json").exists()
