"""One controlled handshake through the fault relay. Skipped explicitly without the backend."""

import json

import pytest

from lab.hsl_v2_dlt.provenance import ROOT


def _backend_or_skip():
    try:
        from lab.hsl_v2_dlt.keys import provider

        backend, versions = provider()
    except Exception as error:
        pytest.skip(f"pinned ML-DSA-65 backend unavailable: {type(error).__name__}")
    return backend, versions


def test_delay_handshake_is_a_controlled_demonstration_not_a_gate_pass(tmp_path):
    backend, versions = _backend_or_skip()
    from lab.hsl_v2_dlt.campaign import _run_scenarios

    declared = json.loads((ROOT / "lab/hsl_v2_dlt/criteria.json").read_text(encoding="utf-8"))
    criteria = {
        "protocol": declared["protocol"],
        "scenarios": [{
            "id": "R01-DELAY",
            "initiator": "A",
            "count": 1,
            "parallel": False,
            "timeout": 5,
            "split_header": False,
            "fault": "delay",
            "target_msg": 2,
            "delay_s": 0,
        }],
    }
    _run_scenarios(criteria, tmp_path, backend)
    directory = tmp_path / "events" / "R01-DELAY"
    rows = [json.loads(line) for path in sorted(directory.glob("*.jsonl"))
            for line in path.read_text(encoding="utf-8").splitlines()]
    attempts = [row for row in rows if row["kind"] == "attempt"]
    observed = [row for row in rows if row["kind"] == "m1"]
    accepts = [row for row in rows if row["kind"] == "accept"]
    assert len(attempts) == 1
    assert attempts[0]["attempt_id"] != "not_applicable"
    assert len(observed) == 1
    assert observed[0]["connection_id"] != "not_applicable"
    assert observed[0]["msg_sha256"] == attempts[0]["msg_sha256"]
    assert {row["role"] for row in accepts} == {"initiator", "responder"}
    assert versions["oqs_version"] == "0.16.0"
    assert not (ROOT / "docs/research/evidence/hsl-v2-dlt/qualification-07").exists()
