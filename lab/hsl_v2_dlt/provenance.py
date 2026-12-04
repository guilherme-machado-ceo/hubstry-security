"""Capture provenance without importing or initializing the PQC backend."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
LAB = "lab/hsl_v2_dlt"
MOTOR = "hsl/hsl_auth_v2.py"
M4_HASH = "80c41a7b477a8ca293917e8aa42991525218d535cd5cd2911c4edc4c137d51aa"
LIBOQS_COMMIT = "5a1a854b0dc9f2141bdc771c555ee60c37950183"
DOCS = (
    "docs/research/m5a-adendo-normativo-v1.md",
    "docs/research/m5a-adendo-normativo-v1.1.md",
    "docs/research/evidence/hsl-v2-m5a/original",
)


def _git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def committed_sources(criteria):
    commit = _git("rev-parse", "HEAD").decode().strip()
    paths = _git("ls-tree", "-r", "--name-only", commit, LAB, MOTOR, *DOCS).decode().splitlines()
    hashes = {}
    for path in paths:
        blob = _git("show", f"{commit}:{path}")
        if blob != (ROOT / path).read_bytes():
            raise ValueError(f"working file differs from Git blob: {path}")
        hashes[path] = sha256(blob).hexdigest()
    if hashes[MOTOR] != M4_HASH or sha256(criteria).hexdigest() != hashes[f"{LAB}/criteria.json"]:
        raise ValueError("unrecognized motor or criteria")
    return commit, hashes


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def checksums(directory):
    rows = []
    for path in sorted(directory.rglob("*")):
        if path.is_file() and path.name != "SHA256SUMS":
            rows.append(f"{sha256(path.read_bytes()).hexdigest()}  {path.relative_to(directory)}")
    (directory / "SHA256SUMS").write_text("\n".join(rows) + "\n", encoding="utf-8")
