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

from demo.hsl_auth_v2_two_node import LOOPBACK_ADDRESS, _new_provider, run_two_node  # noqa: E402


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
    assert result["algorithm"] == "ML-DSA-65"
    assert result["authenticated"] is True
    assert result["result"] == "PASS"
    assert len(result["session_id"]) == 32

    released = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        released.bind((LOOPBACK_ADDRESS, run.port))
    finally:
        released.close()


def test_two_node_cli_emits_valid_public_json_with_real_mldsa65():
    completed = subprocess.run(
        [sys.executable, "-m", "demo.hsl_auth_v2_two_node", "--json"],
        cwd=REPOSITORY_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 0, completed.stderr
    result = json.loads(completed.stdout)
    serialized = json.dumps(result).lower()
    assert result["authenticated"] is True
    assert result["result"] == "PASS"
    assert result["algorithm"] == "ML-DSA-65"
    assert result["transport"] == "tcp-loopback"
    assert "private_key" not in serialized
    assert "secret_key" not in serialized
    assert "seed" not in serialized
