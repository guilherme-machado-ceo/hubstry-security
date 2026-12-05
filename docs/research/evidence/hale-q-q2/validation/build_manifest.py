"""Build manifest.json and SHA256SUMS for the Q2b validation evidence.

Run from the repository root: python -I docs/research/evidence/hale-q-q2/validation/build_manifest.py
"""
import hashlib
import json
from pathlib import Path

ROOT = Path("docs/research/evidence/hale-q-q2")
VALIDATION = ROOT / "validation"
CODE = ["quantum/minimax_discrimination.py", "quantum/validate_minimax_discrimination.py",
        "tests/test_minimax_discrimination.py", "requirements-research-q2b.txt",
        "docs/research/hale-q-minimax-discrimination-2026-12.md"]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    originals = sorted(p for p in (ROOT / "original").rglob("*") if p.is_file())
    evidence = sorted(p for p in VALIDATION.iterdir()
                      if p.is_file() and p.name not in ("manifest.json", "SHA256SUMS"))
    sums = {p.as_posix(): sha(p) for p in originals + evidence}
    sums.update({name: sha(name) for name in CODE})
    meta = json.loads((ROOT / "original/attempt-02/q2-metadados.json").read_text(encoding="utf-8"))
    manifest = {
        "scientific_base_commit": "30bec922c104ed71251240ed200e79a5a77d37dd",
        "implementation_base_commit": "4a88fa291a07442f14ab307a198bbc4c099b603d",
        "branch": "research/hale-q-minimax-q2b",
        "originals": {"status": "byte-for-byte copies; blobs and SHA-256 match the received files",
                      "git_attributes": "* -text",
                      "attempt_01_documento_promovido": False,
                      "attempt_02_documento_promovido": True,
                      "attempt_02_declared_sha256_resultado": meta["sha256_resultado"],
                      "attempt_02_declared_sha256_resumo_raciocinio": meta["sha256_resumo_raciocinio"],
                      "attempt_02_declared_matches_received": [
                          meta["sha256_resultado"] == sums[(ROOT / "original/attempt-02/hale-q-minimax-discrimination-2026-12.md").as_posix()],
                          meta["sha256_resumo_raciocinio"] == sums[(ROOT / "original/attempt-02/q2-thinking-summary.partial.md").as_posix()]]},
        "tolerances": {"analytic_certificate": 1e-12, "repaired_solution": 1e-9, "interval_width": 1e-7,
                       "floating_pad_in_eps": 64},
        "solvers": {"clarabel": {"max_iter": 500, "tolerances_tried_in_order": [1e-11, 1e-9],
                                 "accepts": ["optimal", "optimal_inaccurate"]},
                    "scs": {"eps": 1e-9, "max_iters": 200000}},
        "grids": {"sdp": [*range(1, 33), 63, 64, 65], "reduced_and_certificates":
                  [*range(1, 33), 63, 64, 65, 128, 257, 512, 1024],
                  "encodings_sdp": ["reference", "equatorial"]},
        "layers": {"sdp": "sdp-results.json (primal + dual SDP, second solver, Bloch SOCP)",
                   "reduced": "reduced-results.json and certificates.json (analytic, not SDP)"},
        "classification": "numerical results are OBSERVED; floating-point intervals are not rigorous interval arithmetic",
        "sha256": dict(sorted(sums.items())),
    }
    (VALIDATION / "manifest.json").write_bytes((json.dumps(manifest, indent=2) + "\n").encode("utf-8"))
    lines = [f"{sha(p)}  {p.relative_to(VALIDATION).as_posix()}" for p in
             sorted(VALIDATION.iterdir()) if p.is_file() and p.name != "SHA256SUMS"]
    (VALIDATION / "SHA256SUMS").write_bytes(("\n".join(lines) + "\n").encode("utf-8"))


main()
