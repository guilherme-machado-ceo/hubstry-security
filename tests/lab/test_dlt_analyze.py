"""Synthetic event tests do not execute any protocol or authentication bypass."""

from lab.hsl_v2_dlt.analyze import classify
from lab.hsl_v2_dlt.keys import scan


def test_asymmetric_acceptance_is_allowed_when_preregistered():
    fixture = [{"kind": "accept", "role": "initiator"}]
    assert classify(fixture, {"accept": {"initiator": 1}})["verdict"] == "PASS"


def test_synthetic_unexpected_acceptance_detected():
    fixture = [{"kind": "accept", "role": "responder"}]
    verdict = classify(fixture, {"accept": {}})
    assert verdict == {"verdict": "FAIL", "critical": True, "reason": "unexpected acceptance"}


def test_transport_timeout_requires_a_structured_declaration():
    timeout = {"node_id": "B", "role": "responder", "step": "receive_verify"}
    fixture = [dict(timeout, kind="frame_error", exc_class="TimeoutError")]
    assert classify(fixture, {})["verdict"] == "INVALID"
    assert classify(fixture, {"intentional_timeout": True})["verdict"] == "INVALID"
    assert classify(fixture, {"intentional_timeout": timeout})["verdict"] == "PASS"


def test_missing_evidence_and_characterization_are_distinguished():
    assert classify([], {"accept": {"initiator": 1}})["verdict"] == "INCONCLUSIVE"
    assert classify([], {"characterize": True})["verdict"] == "CHARACTERIZED"
    assert classify([], {}, valid=False)["verdict"] == "INVALID"


def test_secret_scanner_finds_raw_and_hex_fixtures(tmp_path):
    fixture = b"fixture-only-\x01\x02"
    (tmp_path / "raw").write_bytes(fixture)
    (tmp_path / "hex").write_text(fixture.hex())
    (tmp_path / "public").write_text("no secret material")
    assert scan(tmp_path, [fixture]) == ["hex", "raw"]
