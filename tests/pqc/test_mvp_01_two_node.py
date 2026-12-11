"""Real ML-DSA-65 integration coverage for the MVP-01 two-node demonstrator."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
from pathlib import Path

import pytest

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPOSITORY_ROOT))
sys.path.insert(0, str(REPOSITORY_ROOT / "post-quantum"))

from oqs_adapter import backend_available  # noqa: E402

if not backend_available():
    if os.environ.get("HUBSTRY_REQUIRE_PQC") == "1":
        raise RuntimeError("HUBSTRY_REQUIRE_PQC=1 but the liboqs backend is unavailable")
    pytest.skip("liboqs backend unavailable", allow_module_level=True)

from demo.hsl_auth_v2_two_node import FaultPlan, LOOPBACK_ADDRESS, _new_provider, run_two_node  # noqa: E402


FAULT_CASES = (
    (FaultPlan.INVALID_RESPONSE_SIGNATURE, "initiator", "HSLAuthError"),
    (FaultPlan.INVALID_VERIFY_SIGNATURE, "responder", "HSLAuthError"),
    (FaultPlan.WRONG_RESPONDER_PUBLIC_KEY, "initiator", "HSLAuthError"),
    (FaultPlan.MALFORMED_RESPONSE, "initiator", "HSLAuthError"),
    (FaultPlan.TRUNCATED_RESPONSE_FRAME, "initiator", "TransportClosed"),
    (FaultPlan.OVERSIZED_RESPONSE_FRAME, "initiator", "FrameError"),
    (FaultPlan.TIMEOUT_BEFORE_RESPONSE, "initiator", "TimeoutError"),
    (FaultPlan.RESPONDER_PREMATURE_CLOSE, "initiator", "TransportClosed"),
    (FaultPlan.TRANSPORT_ERROR, "responder", "TransportError"),
    (FaultPlan.CHILD_PROCESS_FAILURE, "responder", "ChildProcessFailure"),
)


def _assert_port_released(port: int) -> None:
    released = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        released.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        released.bind((LOOPBACK_ADDRESS, port))
    finally:
        released.close()


def test_two_independent_loopback_nodes_authenticate_with_real_mldsa65():
    metadata = _new_provider().backend_metadata()
    assert metadata["algorithms"]["ML-DSA-65"]["available"] is True
    assert metadata["algorithms"]["ML-DSA-65"]["backend_mechanism"] == "ML-DSA-65"

    run = run_two_node()
    result = run.public_result()

    assert run.initiator_pid != run.responder_pid
    assert run.initiator_exitcode == 0
    assert run.responder_exitcode == 0
    assert result["transport"] == "tcp-loopback"
    assert result["algorithm"] == metadata["algorithms"]["ML-DSA-65"]["identifier"]
    assert result["backend_detected"]["available"] is True
    assert result["backend_detected"]["backend_mechanism"] == "ML-DSA-65"
    assert run.initiator.backend_detected["available"] is True
    assert run.responder.backend_detected["available"] is True
    assert result["authenticated"] is True
    assert result["result"] == "PASS"
    assert len(result["session_id"]) == 32
    _assert_port_released(run.port)


@pytest.mark.parametrize("fault, role, error_type", FAULT_CASES)
def test_real_two_node_faults_fail_and_clean_up(fault, role, error_type):
    run = run_two_node(timeout_seconds=2.0, fault=fault)

    primary = run.initiator if role == "initiator" else run.responder
    assert run.authenticated is False
    assert run.result == "FAIL"
    assert primary.status == "error"
    assert primary.error_type == error_type
    assert run.initiator.exitcode is not None
    assert run.responder.exitcode is not None
    assert run.initiator.pid != run.responder.pid
    assert run.initiator.status in {"ok", "error"}
    assert run.responder.status in {"ok", "error"}
    if fault is FaultPlan.CHILD_PROCESS_FAILURE:
        assert run.responder.exitcode != 0
    _assert_port_released(run.port)


def test_two_node_cli_emits_valid_public_json_with_real_mldsa65():
    completed = subprocess.run(
        [sys.executable, "-m", "demo.hsl_auth_v2_two_node", "--json"],
        cwd=REPOSITORY_ROOT,
        capture_output=True,
        text=True,
        check=False,
        timeout=20,
    )

    assert completed.returncode == 0, completed.stderr
    result = json.loads(completed.stdout)
    serialized = json.dumps(result).lower()
    assert result["authenticated"] is True
    assert result["result"] == "PASS"
    assert result["algorithm"] == result["backend_detected"]["algorithm"]
    assert result["backend_detected"]["available"] is True
    assert result["transport"] == "tcp-loopback"
    assert "private_key" not in serialized
    assert "secret_key" not in serialized
    assert "seed" not in serialized
