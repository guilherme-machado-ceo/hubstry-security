"""Minimal, real-backend HSL Auth v2 demonstrator.

Run ``python -m demo.hsl_auth_v2`` for a current execution. The command only
accepts a usable liboqs ML-DSA-65 backend; it never substitutes simulated
cryptography. Run ``python -m demo.hsl_auth_v2 --historical`` to inspect the
versioned historical artifacts without executing cryptography.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from typing import Any

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
HISTORICAL_CAMPAIGNS = (
    "docs/research/evidence/hsl-v2-dlt/qualification-01",
    "docs/research/evidence/hsl-v2-dlt/backend-absent",
)
M5B_REPORT = "docs/research/hsl-v2-dlt-gate-a-2026-12.md"
M5B_HISTORICAL_CONTEXT = {
    "report": M5B_REPORT,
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


class RealBackendUnavailable(RuntimeError):
    """Raised when the required real liboqs backend cannot be used."""


def _ensure_repository_imports() -> None:
    """Make the repository's existing module layout importable when run with -m."""
    for path in (REPOSITORY_ROOT, REPOSITORY_ROOT / "post-quantum"):
        path_string = str(path)
        if path_string not in sys.path:
            sys.path.insert(0, path_string)


def _load_real_components() -> tuple[Any, Any, Any, Any, Any, Any]:
    """Load the established HSL and PQC interfaces after requiring liboqs."""
    _ensure_repository_imports()
    try:
        from hsl.hsl_auth_v2 import (
            Challenge,
            HSLAuthV2Engine,
            PROTOCOL_VERSION,
            REQUIRED_SIG_ALGORITHM,
            Response,
            Verify,
        )
        from pqc_provider import PQCProvider
    except (ImportError, RuntimeError) as error:
        raise RealBackendUnavailable(
            "The real ML-DSA-65 liboqs backend is unavailable. Install the pinned "
            "liboqs/liboqs-python dependency described in the repository CI. "
            "No simulated cryptographic fallback is available."
        ) from error

    return (
        PQCProvider,
        HSLAuthV2Engine,
        Challenge,
        Response,
        Verify,
        (PROTOCOL_VERSION, REQUIRED_SIG_ALGORITHM),
    )


def run_current_handshake() -> dict[str, Any]:
    """Execute one HSL Auth v2 handshake using the real ML-DSA-65 backend."""
    (
        PQCProvider,
        HSLAuthV2Engine,
        Challenge,
        Response,
        Verify,
        (protocol_version, signature_algorithm),
    ) = _load_real_components()

    started = time.perf_counter()
    try:
        provider = PQCProvider()
    except RuntimeError as error:
        raise RealBackendUnavailable(
            "The real ML-DSA-65 liboqs backend is unavailable. "
            "No simulated cryptographic fallback is available."
        ) from error
    alice_keypair = provider.generate_sig_keypair()
    bob_keypair = provider.generate_sig_keypair()

    alice_id = "demo-alice"
    bob_id = "demo-bob"
    alice = HSLAuthV2Engine(
        alice_id,
        alice_keypair,
        {bob_id: bob_keypair.public_key},
        provider,
    )
    bob = HSLAuthV2Engine(
        bob_id,
        bob_keypair,
        {alice_id: alice_keypair.public_key},
        provider,
    )

    # Round-trip every wire message through the implementation's strict codecs.
    challenge = Challenge.from_bytes(alice.initiate(bob_id).to_bytes())
    response = Response.from_bytes(bob.respond(challenge).to_bytes())
    verify, alice_session = alice.finish(response)
    bob_session = bob.complete(Verify.from_bytes(verify.to_bytes()))

    if alice_session.session_id != bob_session.session_id:
        raise RuntimeError("HSL Auth v2 completed with mismatched session identifiers")

    backend = provider.backend_metadata()
    mldsa_backend = backend.get("algorithms", {}).get(signature_algorithm, {})
    if not mldsa_backend.get("available", False):
        raise RealBackendUnavailable(
            "The detected liboqs backend does not provide ML-DSA-65. "
            "No simulated cryptographic fallback is available."
        )

    return {
        "classification": "OBSERVED_CURRENT_RUN",
        "protocol_version": protocol_version,
        "signature_algorithm": signature_algorithm,
        "backend_detected": {
            "liboqs_python_version": backend.get("liboqs_python_version"),
            "oqs_version": backend.get("oqs_version"),
            "mechanism": mldsa_backend.get("backend_mechanism"),
            "algorithm_available": mldsa_backend.get("available"),
        },
        "handshake_result": "SUCCESS",
        "session_id": alice_session.session_id.hex(),
        "session_id_note": (
            "Public correlation identifier only; it is not a cryptographic key or secret."
        ),
        "duration_ms": round((time.perf_counter() - started) * 1000, 3),
    }


def historical_observations(
    evidence_root: Path = REPOSITORY_ROOT,
) -> list[dict[str, Any]]:
    """Read, without executing, the versioned HSL v2 DLT evidence artifacts."""
    observations: list[dict[str, Any]] = []
    for relative_campaign in HISTORICAL_CAMPAIGNS:
        campaign = evidence_root / relative_campaign
        manifest_path = campaign / "manifest.json"
        verdicts_path = campaign / "verdicts.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        verdicts = json.loads(verdicts_path.read_text(encoding="utf-8"))

        observation: dict[str, Any] = {
            "classification": "HISTORICAL_OBSERVATION",
            "execution": "Not executed by this command; read from a versioned artifact.",
            "origin": str(manifest_path.relative_to(evidence_root)),
            "m5b_context": M5B_HISTORICAL_CONTEXT,
            "result": {"verdicts": verdicts},
        }
        for field in ("commit", "backend", "argv"):
            if field in manifest:
                output_field = "command" if field == "argv" else field
                observation[output_field] = manifest[field]
        date = {key: manifest[key] for key in ("utc_start", "utc_end") if key in manifest}
        if date:
            observation["date"] = date
        environment = {key: manifest[key] for key in ("host", "python") if key in manifest}
        if environment:
            observation["environment"] = environment
        for field in ("status", "reason"):
            if field in manifest:
                observation["result"][field] = manifest[field]
        if "limitations" in manifest:
            observation["limitations"] = manifest["limitations"]
        observations.append(observation)
    return observations


def _format_text(value: Any, indent: int = 0) -> list[str]:
    prefix = " " * indent
    if isinstance(value, dict):
        lines: list[str] = []
        for key, child in value.items():
            if isinstance(child, (dict, list)):
                lines.append(f"{prefix}{key}:")
                lines.extend(_format_text(child, indent + 2))
            else:
                lines.append(f"{prefix}{key}: {child}")
        return lines
    if isinstance(value, list):
        lines = []
        for child in value:
            if isinstance(child, (dict, list)):
                lines.append(f"{prefix}-")
                lines.extend(_format_text(child, indent + 2))
            else:
                lines.append(f"{prefix}- {child}")
        return lines
    return [f"{prefix}{value}"]


def main(argv: list[str] | None = None) -> int:
    """Run a current real-backend handshake or inspect offline evidence."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--historical",
        action="store_true",
        help="read only versioned historical evidence; do not execute a handshake",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="emit the selected result as JSON",
    )
    arguments = parser.parse_args(argv)

    captured_backend_output = StringIO()
    try:
        if arguments.historical:
            result: Any = historical_observations()
        elif arguments.json:
            with redirect_stdout(captured_backend_output):
                result = run_current_handshake()
        else:
            result = run_current_handshake()
    except RealBackendUnavailable as error:
        diagnostic = captured_backend_output.getvalue()
        if diagnostic:
            print(diagnostic, file=sys.stderr, end="")
        print(f"ERROR: {error}", file=sys.stderr)
        return 2
    except (OSError, ValueError, RuntimeError) as error:
        diagnostic = captured_backend_output.getvalue()
        if diagnostic:
            print(diagnostic, file=sys.stderr, end="")
        print(f"ERROR: {error}", file=sys.stderr)
        return 1

    diagnostic = captured_backend_output.getvalue()
    if diagnostic:
        print(diagnostic, file=sys.stderr, end="")
    if arguments.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        print("\n".join(_format_text(result)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
