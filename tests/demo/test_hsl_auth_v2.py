"""Unit and CLI-contract tests for the HSL Auth v2 demonstrator."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import demo.hsl_auth_v2 as demonstrator

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]


def test_historical_observations_are_explicitly_historical_and_complete() -> None:
    observations = demonstrator.historical_observations(REPOSITORY_ROOT)

    assert len(observations) == 2
    for observation in observations:
        assert observation["classification"] == "HISTORICAL_OBSERVATION"
        assert observation["execution"] == "Not executed by this command; read from a versioned artifact."
        assert observation["origin"].startswith("docs/research/evidence/")
        assert observation["m5b_context"] == {
            "report": "docs/research/hsl-v2-dlt-gate-a-2026-12.md",
            "campaign_scope": (
                "Reduced historical campaign only; it does not represent an integral "
                "qualification campaign."
            ),
            "gate_a_status": "PENDING / NOT QUALIFIED",
            "limitations": (
                "The M5b report records that the full test matrix and Gate B remain "
                "outside this campaign."
            ),
        }
        assert observation["commit"]
        assert observation["date"]
        assert observation["environment"]
        assert observation["command"]
        assert observation["result"]["status"] in {"ready", "invalid"}
        assert observation["result"]["verdicts"]


def test_historical_observations_do_not_invent_unrecorded_metadata() -> None:
    observations = demonstrator.historical_observations(REPOSITORY_ROOT)
    unavailable = next(
        observation
        for observation in observations
        if observation["result"].get("reason") == "BackendUnavailable"
    )

    assert "backend" not in unavailable
    assert "limitations" not in unavailable


def test_historical_cli_contract_runs_offline() -> None:
    completed = subprocess.run(
        [sys.executable, "-m", "demo.hsl_auth_v2", "--historical", "--json"],
        cwd=REPOSITORY_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 0, completed.stderr
    observations = json.loads(completed.stdout)
    assert all(item["classification"] == "HISTORICAL_OBSERVATION" for item in observations)
    assert all("session_id" not in item for item in observations)


def test_current_cli_labels_a_real_current_observation(monkeypatch, capsys) -> None:
    observed = {
        "classification": "OBSERVED_CURRENT_RUN",
        "protocol_version": 2,
        "signature_algorithm": "ML-DSA-65",
        "backend_detected": {"oqs_version": "test"},
        "handshake_result": "SUCCESS",
        "session_id": "public-id",
        "session_id_note": "Public correlation identifier only; it is not a cryptographic key or secret.",
        "duration_ms": 1.0,
    }
    monkeypatch.setattr(demonstrator, "run_current_handshake", lambda: observed)

    assert demonstrator.main([]) == 0
    output = capsys.readouterr().out
    assert "OBSERVED_CURRENT_RUN" in output
    assert "ML-DSA-65" in output
    assert "Public correlation identifier" in output


def test_current_cli_fails_without_real_backend(monkeypatch, capsys) -> None:
    monkeypatch.setattr(
        demonstrator,
        "run_current_handshake",
        lambda: (_ for _ in ()).throw(demonstrator.RealBackendUnavailable("backend missing")),
    )

    assert demonstrator.main([]) == 2
    assert "backend missing" in capsys.readouterr().err


def test_current_json_cli_keeps_backend_diagnostic_off_stdout(monkeypatch, capsys) -> None:
    observed = {"classification": "OBSERVED_CURRENT_RUN"}

    def run_with_diagnostic():
        print("backend diagnostic")
        return observed

    monkeypatch.setattr(demonstrator, "run_current_handshake", run_with_diagnostic)

    assert demonstrator.main(["--json"]) == 0
    captured = capsys.readouterr()
    assert json.loads(captured.out) == observed
    assert captured.err == "backend diagnostic\n"


def test_text_formatter_preserves_nested_mapping_and_list_layout() -> None:
    value = {
        "mapping": {"entry": "value"},
        "list": ["item", {"nested": "value"}],
    }

    assert demonstrator._format_text(value) == [
        "mapping:",
        "  entry: value",
        "list:",
        "  - item",
        "  -",
        "    nested: value",
    ]
