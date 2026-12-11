"""Read-only reanalysis checks for immutable historical DLT evidence."""

import hashlib
import json
from pathlib import Path

import pytest

from lab.hsl_v2_dlt.analyze import _evaluate_scenarios
from lab.hsl_v2_dlt.provenance import verify_checksums


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE_ROOT = ROOT / "docs/research/evidence/hsl-v2-dlt"
PACKAGES = (
    ("qualification-01", "341c08d55ef23a4397944570cd0239d0c4a4f5ca7214129a73da1eb6e786aeae"),
    ("qualification-02", "341c08d55ef23a4397944570cd0239d0c4a4f5ca7214129a73da1eb6e786aeae"),
    ("qualification-05", "341c08d55ef23a4397944570cd0239d0c4a4f5ca7214129a73da1eb6e786aeae"),
    ("qualification-06", "341c08d55ef23a4397944570cd0239d0c4a4f5ca7214129a73da1eb6e786aeae"),
    ("backend-absent", "074b32f8b1cc3d8e27326d15817f5cecb02e68fa441a31eb172ab3ca5c204913"),
)


def _artifact_bytes(directory: Path) -> dict[Path, bytes]:
    return {
        path.relative_to(directory): path.read_bytes()
        for path in sorted(directory.rglob("*"))
        if path.is_file()
    }


def _reanalyze_recorded_payload(directory: Path) -> dict:
    """Reevaluate archived criteria and events after checksum verification."""
    verify_checksums(directory)
    manifest = json.loads((directory / "manifest.json").read_text())
    if manifest["status"] != "ready":
        return {
            "campaign": {
                "verdict": "INVALID",
                "reason": manifest["reason"],
                "critical": False,
            }
        }
    criteria = json.loads((directory / "criteria.json").read_text())
    verdicts, _ = _evaluate_scenarios(
        directory / "events",
        criteria["scenarios"],
        manifest.get("protocol"),
    )
    return verdicts


@pytest.mark.parametrize("package, verdict_sha256", PACKAGES)
def test_historical_package_reanalysis_preserves_recorded_verdicts_and_files(
    package,
    verdict_sha256,
):
    directory = EVIDENCE_ROOT / package
    before = _artifact_bytes(directory)
    recorded = before[Path("verdicts.json")]

    reanalyzed = json.dumps(_reanalyze_recorded_payload(directory), indent=2, sort_keys=True).encode() + b"\n"

    assert reanalyzed == recorded
    assert hashlib.sha256(recorded).hexdigest() == verdict_sha256
    assert _artifact_bytes(directory) == before
