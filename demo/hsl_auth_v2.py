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
    """Load the established HSL and public PQC interfaces."""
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


def _read_historical_artifacts(
    evidence_root: Path,
    relative_campaign: str,
) -> tuple[Path, dict[str, Any], dict[str, Any]]:
    """Load one versioned campaign manifest and its verdicts without executing it."""
    campaign = evidence_root / relative_campaign
    manifest_path = campaign / "manifest.json"
    verdicts_path = campaign / "verdicts.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    verdicts = json.loads(verdicts_path.read_text(encoding="utf-8"))
    return manifest_path, manifest, verdicts


def _copy_recorded_fields(
    manifest: dict[str, Any],
    fields: tuple[tuple[str, str], ...],
) -> dict[str, Any]:
    """Copy named fields that are explicitly present in an artifact manifest."""
    return {
        output_field: manifest[source_field]
        for source_field, output_field in fields
        if source_field in manifest
    }


def _recorded_group(
    manifest: dict[str, Any],
    group_name: str,
    fields: tuple[str, ...],
) -> dict[str, Any]:
    """Return one populated metadata group or no group for absent fields."""
    values = _copy_recorded_fields(manifest, tuple((field, field) for field in fields))
    return {group_name: values} if values else {}


def _compose_historical_metadata(
    manifest: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Compose optional observation and result metadata from recorded values."""
    observation_metadata = _copy_recorded_fields(
        manifest,
        (("commit", "commit"), ("backend", "backend"), ("argv", "command")),
    )
    observation_metadata.update(_recorded_group(manifest, "date", ("utc_start", "utc_end")))
    observation_metadata.update(_recorded_group(manifest, "environment", ("host", "python")))
    observation_metadata.update(_copy_recorded_fields(manifest, (("limitations", "limitations"),)))
    result_metadata = _copy_recorded_fields(
        manifest,
        (("status", "status"), ("reason", "reason")),
    )
    return observation_metadata, result_metadata


def _assemble_historical_observation(
    evidence_root: Path,
    manifest_path: Path,
    manifest: dict[str, Any],
    verdicts: dict[str, Any],
) -> dict[str, Any]:
    """Build one labelled offline observation from recorded artifact data."""
    observation_metadata, result_metadata = _compose_historical_metadata(manifest)
    observation: dict[str, Any] = {
        "classification": "HISTORICAL_OBSERVATION",
        "execution": "Not executed by this command; read from a versioned artifact.",
        "origin": str(manifest_path.relative_to(evidence_root)),
        "m5b_context": M5B_HISTORICAL_CONTEXT,
        "result": {"verdicts": verdicts},
    }
    observation["result"].update(result_metadata)
    observation.update(observation_metadata)
    return observation


def historical_observations(
    evidence_root: Path = REPOSITORY_ROOT,
) -> list[dict[str, Any]]:
    """Read, without executing, the versioned HSL v2 DLT evidence artifacts."""
    observations: list[dict[str, Any]] = []
    for relative_campaign in HISTORICAL_CAMPAIGNS:
        manifest_path, manifest, verdicts = _read_historical_artifacts(
            evidence_root,
            relative_campaign,
        )
        observations.append(
            _assemble_historical_observation(
                evidence_root,
                manifest_path,
                manifest,
                verdicts,
            )
        )
    return observations


def _queue_collection_lines(
    pending: list[tuple[Any, int, bool]],
    value: dict[Any, Any] | list[Any],
    indent: int,
) -> None:
    """Queue mapping or list entries in output order for the formatter."""
    prefix = " " * indent
    if isinstance(value, dict):
        entries = [(f"{prefix}{key}:", child) for key, child in value.items()]
    else:
        entries = [(f"{prefix}-", child) for child in value]

    for label, child in reversed(entries):
        if isinstance(child, (dict, list)):
            pending.append((child, indent + 2, False))
            pending.append((label, 0, True))
        else:
            pending.append((f"{label} {child}", 0, True))


def _format_text(value: Any, indent: int = 0) -> list[str]:
    """Format nested values without recursive calls."""
    lines: list[str] = []
    pending = [(value, indent, False)]
    while pending:
        child, child_indent, is_line = pending.pop()
        if is_line:
            lines.append(child)
        elif isinstance(child, (dict, list)):
            _queue_collection_lines(pending, child, child_indent)
        else:
            lines.append(f"{' ' * child_indent}{child}")
    return lines


def _parse_arguments(argv: list[str] | None) -> argparse.Namespace:
    """Parse the demonstrator's stable public CLI options."""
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
    return parser.parse_args(argv)


def _execute_selected_mode(
    arguments: argparse.Namespace,
    captured_backend_output: StringIO,
) -> Any:
    """Run the selected mode, isolating backend diagnostics from JSON stdout."""
    if arguments.historical:
        return historical_observations()
    if arguments.json:
        with redirect_stdout(captured_backend_output):
            return run_current_handshake()
    return run_current_handshake()


def _write_captured_diagnostic(captured_backend_output: StringIO) -> None:
    """Forward backend diagnostics to stderr without altering their content."""
    diagnostic = captured_backend_output.getvalue()
    if diagnostic:
        print(diagnostic, file=sys.stderr, end="")


def _error_exit(
    error: Exception,
    exit_code: int,
    captured_backend_output: StringIO,
) -> int:
    """Write a CLI error and preserve any captured backend diagnostic."""
    _write_captured_diagnostic(captured_backend_output)
    print(f"ERROR: {error}", file=sys.stderr)
    return exit_code


def _serialize_result(result: Any, json_output: bool) -> None:
    """Write a current or historical result in the selected output format."""
    if json_output:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        print("\n".join(_format_text(result)))


def _run_cli(arguments: argparse.Namespace) -> int:
    """Execute the selected mode and map expected failures to CLI exit codes."""
    captured_backend_output = StringIO()
    try:
        result = _execute_selected_mode(arguments, captured_backend_output)
    except RealBackendUnavailable as error:
        return _error_exit(error, 2, captured_backend_output)
    except (OSError, ValueError, RuntimeError) as error:
        return _error_exit(error, 1, captured_backend_output)

    _write_captured_diagnostic(captured_backend_output)
    _serialize_result(result, arguments.json)
    return 0


def main(argv: list[str] | None = None) -> int:
    """Run a current real-backend handshake or inspect offline evidence."""
    return _run_cli(_parse_arguments(argv))


if __name__ == "__main__":
    raise SystemExit(main())
