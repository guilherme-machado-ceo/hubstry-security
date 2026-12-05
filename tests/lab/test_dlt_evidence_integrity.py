"""Regression checks using archived or synthetic evidence only."""

import json
from pathlib import Path
import shutil

from lab.hsl_v2_dlt.analyze import _effective_protocol_matches, analyze, analyze_scenario, classify
from lab.hsl_v2_dlt.provenance import checksums


ROOT = Path(__file__).resolve().parents[2]
ARCHIVE = ROOT / "docs/research/evidence/hsl-v2-dlt/qualification-05"


def test_changed_criteria_remain_invalid_if_checksums_are_regenerated(tmp_path):
    archive = shutil.copytree(ARCHIVE, tmp_path / "archive")
    criteria = archive / "criteria.json"
    criteria.write_bytes(criteria.read_bytes() + b"\n")
    assert analyze(archive)["campaign"]["verdict"] == "INVALID"
    checksums(archive)
    result = analyze(archive)["campaign"]
    assert result["verdict"] == "INVALID"
    assert "criteria SHA-256" in result["reason"]
    assert (archive / "verdicts.json").read_bytes() == (ARCHIVE / "verdicts.json").read_bytes()


def test_timeout_requires_declared_participant_step_and_acceptance():
    timeout = {"node_id": "B", "role": "responder", "step": "receive_verify"}
    expected = {"intentional_timeout": timeout, "accept": {"initiator": 1}}
    error = dict(timeout, kind="frame_error", exc_class="TimeoutError")
    acceptance = {"kind": "accept", "role": "initiator"}
    assert classify([error], expected)["verdict"] == "INCONCLUSIVE"
    assert classify([acceptance, dict(error, node_id="C")], expected)["verdict"] == "INVALID"
    assert classify([acceptance, dict(error, step="receive_challenge")], expected)["verdict"] == "INVALID"
    assert classify([acceptance, error], expected)["verdict"] == "PASS"


def test_rejection_requires_exact_reason_and_prior_pending_where_applicable():
    target = {"node_id": "A", "role": "initiator", "step": "finish", "reason": "no pending challenge"}
    expected = {"reject": [target]}
    reject = dict(target, kind="reject", seq=3, operation_id="synthetic")
    admit = {**reject, "kind": "admit", "seq": 2}
    assert classify([], expected)["verdict"] == "INCONCLUSIVE"
    assert classify([reject], expected)["verdict"] == "INCONCLUSIVE"
    assert classify([admit, dict(reject, reason="unrelated rejection")], expected)["verdict"] == "INCONCLUSIVE"
    assert classify([admit, reject], expected)["verdict"] == "PASS"


def test_capacity_admissions_must_match_the_operation():
    criteria = json.loads((ARCHIVE / "criteria.json").read_bytes())
    spec = next(s for s in criteria["scenarios"] if s["id"] == "CAP-02a")
    events = [json.loads(line) for path in sorted((ARCHIVE / "events" / spec["id"]).glob("*.jsonl"))
              for line in path.read_text().splitlines()]
    assert analyze_scenario(events, spec)["verdict"] == "PASS"
    admissions = [e for e in events if e["kind"] == "admit" and e["node_id"] == "A"]
    admissions[0]["operation_id"] = admissions[1]["operation_id"]
    assert analyze_scenario(events, spec)["verdict"] == "INCONCLUSIVE"


def test_protocol_evidence_must_match_every_engine():
    protocol = {"timestamp_window": 45}
    events = [{"node_id": node, "kind": "protocol_config", "seq": 1, "config": protocol}
              for node in ("A", "B", "C")]
    assert _effective_protocol_matches(events, protocol)
    events[2]["config"] = {"timestamp_window": 60}
    assert not _effective_protocol_matches(events, protocol)
