"""Real-backend integration coverage for the HSL Auth v2 demonstrator."""

from __future__ import annotations

import json
import os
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

from demo.hsl_auth_v2 import run_current_handshake  # noqa: E402


def test_demonstrator_runs_hsl_auth_v2_with_real_mldsa65_backend() -> None:
    result = run_current_handshake()

    assert result["classification"] == "OBSERVED_CURRENT_RUN"
    assert result["protocol_version"] == 2
    assert result["signature_algorithm"] == "ML-DSA-65"
    assert result["backend_detected"]["algorithm_available"] is True
    assert result["backend_detected"]["mechanism"] == "ML-DSA-65"
    assert result["handshake_result"] == "SUCCESS"
    assert len(result["session_id"]) == 32
    assert "not a cryptographic key or secret" in result["session_id_note"]
    assert result["duration_ms"] >= 0


def test_demonstrator_cli_runs_with_real_mldsa65_backend() -> None:
    completed = subprocess.run(
        [sys.executable, "-m", "demo.hsl_auth_v2", "--json"],
        cwd=REPOSITORY_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 0, completed.stderr
    result = json.loads(completed.stdout)
    assert result["classification"] == "OBSERVED_CURRENT_RUN"
    assert result["signature_algorithm"] == "ML-DSA-65"
    assert result["backend_detected"]["algorithm_available"] is True
    assert result["backend_detected"]["mechanism"] == "ML-DSA-65"
    assert result["handshake_result"] == "SUCCESS"
