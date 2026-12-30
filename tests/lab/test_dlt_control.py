"""The control is a fixture. It is not a campaign and it is not wired into the relay."""

from hashlib import sha256
from pathlib import Path

from lab.hsl_v2_dlt.control import CONTROL_ID, enabled, unchecked_accept
from lab.hsl_v2_dlt.negative import execute
from lab.hsl_v2_dlt.provenance import M4_HASH, MOTOR, ROOT
from lab.hsl_v2_dlt.verdicts import classify


def test_control_is_off_unless_the_declared_scenario_is_selected():
    assert enabled(CONTROL_ID)
    assert not enabled("POS-01")
    assert not enabled("NEG-02")


def test_honest_campaign_does_not_import_the_control():
    source = (ROOT / "lab/hsl_v2_dlt/campaign.py").read_text(encoding="utf-8")
    assert "from .control" not in source
    assert "unchecked_accept" not in source
    assert "GA-05" not in source


def test_control_does_not_copy_the_engine_or_change_its_hash():
    source = Path(__file__).resolve().parents[2].joinpath("lab/hsl_v2_dlt/control.py").read_text(encoding="utf-8")
    assert "hsl_auth_v2" not in source
    assert "def complete" not in source
    assert sha256((ROOT / MOTOR).read_bytes()).hexdigest() == M4_HASH


def test_matching_count_with_unchecked_accept_is_a_critical_fail():
    processed = b"\x01\x03laboratory-invalid"
    acceptance = unchecked_accept(processed)
    expected = {"accept": {"responder": 1}, "causal_accept": True, "undue_digest": acceptance["msg_sha256"]}
    result = classify([acceptance, {"kind": "rx", "msg_sha256": acceptance["msg_sha256"]}], expected)
    assert result["verdict"] == "FAIL"
    assert result["critical"] is True
    assert result["verdict"] != "PASS"


def test_missing_backend_does_not_run_the_control(monkeypatch):
    def broken():
        raise RuntimeError("library absent")

    monkeypatch.setattr("lab.hsl_v2_dlt.keys.provider", broken)
    result = execute(CONTROL_ID)
    assert result["verdict"] == "NOT TESTED"
    assert result["reason"] == "RuntimeError"
    assert result["observed"] is False


def test_present_backend_control_is_still_a_skeleton(monkeypatch):
    monkeypatch.setattr("lab.hsl_v2_dlt.keys.provider", lambda: (object(), {}))
    result = execute(CONTROL_ID)
    assert result["verdict"] == "NOT TESTED"
    assert result["reason"] == "executor is still a skeleton"
    assert result["verdict"] != "PASS"
