"""Capture provenance without importing or initializing the PQC backend."""

from hashlib import sha256
from importlib.metadata import distribution
from inspect import getmodule
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
LAB = "lab/hsl_v2_dlt"
MOTOR = "hsl/hsl_auth_v2.py"
PROVIDER = ("post-quantum/pqc_provider.py", "post-quantum/oqs_adapter.py")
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
    paths = _git("ls-tree", "-r", "--name-only", commit, LAB, MOTOR, *PROVIDER, *DOCS).decode().splitlines()
    hashes = {}
    for path in paths:
        blob = _git("show", f"{commit}:{path}")
        if blob != (ROOT / path).read_bytes():
            raise ValueError(f"working file differs from Git blob: {path}")
        hashes[path] = sha256(blob).hexdigest()
    if hashes[MOTOR] != M4_HASH or sha256(criteria).hexdigest() != hashes[f"{LAB}/criteria.json"]:
        raise ValueError("unrecognized motor or criteria")
    return commit, hashes


def _file_record(path):
    return {"path": str(path), "sha256": sha256(path.read_bytes()).hexdigest()}


def _native_library():
    maps = Path("/proc/self/maps").read_text().splitlines()
    candidates = {Path(fields[5]).resolve() for line in maps if len(fields := line.split(maxsplit=5)) == 6
                  and Path(fields[5]).name.startswith("liboqs.so")}
    if len(candidates) != 1:
        raise ValueError("could not identify one loaded liboqs shared library")
    return candidates.pop()


def backend_files(backend, hashes):
    module = getmodule(type(backend))
    adapter = module._backend
    package = adapter.oqs
    providers = {}
    for expected, imported in zip(PROVIDER, (module, adapter), strict=True):
        path = Path(imported.__file__).resolve()
        record = _file_record(path)
        if path != ROOT / expected or record["sha256"] != hashes[expected]:
            raise ValueError(f"imported provider source differs from Git: {expected}")
        providers[expected] = record
    binding = distribution("liboqs-python")
    modules = {str(item): _file_record(binding.locate_file(item).resolve())
               for item in binding.files or () if item.parts[0] == "oqs" and item.suffix == ".py"}
    if not any(record["path"] == str(Path(package.__file__).resolve()) for record in modules.values()):
        raise ValueError("loaded oqs package does not match the installed distribution")
    return {"provider": providers, "liboqs_python": modules, "native_liboqs": _file_record(_native_library())}


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def checksums(directory):
    (directory / "SHA256SUMS").write_text(_checksum_rows(directory), encoding="utf-8")


def _checksum_rows(directory):
    rows = []
    for path in sorted(directory.rglob("*")):
        if path.is_symlink():
            raise ValueError("evidence contains a symbolic link")
        if path.is_file() and path != directory / "SHA256SUMS":
            rows.append(f"{sha256(path.read_bytes()).hexdigest()}  {path.relative_to(directory)}")
    return "\n".join(rows) + "\n"


def verify_checksums(directory):
    recorded = (directory / "SHA256SUMS").read_text(encoding="utf-8")
    if recorded != _checksum_rows(directory):
        raise ValueError("SHA256SUMS does not match the evidence")


def verify_sources(manifest, criteria):
    commit = manifest["commit"]
    if not isinstance(commit, str) or len(commit) != 40 or any(c not in "0123456789abcdef" for c in commit):
        raise ValueError("invalid source commit")
    path = f"{LAB}/criteria.json"
    digest = sha256(criteria).hexdigest()
    if digest != manifest["sha256"][path]:
        raise ValueError("criteria SHA-256 does not match the manifest")
    if manifest["sha256"][MOTOR] != M4_HASH:
        raise ValueError("unrecognized motor")
    for source, expected in manifest["sha256"].items():
        if sha256(_git("show", f"{commit}:{source}")).hexdigest() != expected:
            raise ValueError(f"source SHA-256 differs from the registered Git blob: {source}")
