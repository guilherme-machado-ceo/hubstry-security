"""Interop between the existing provider and the image OpenSSL.

Statement recorded with the evidence: interoperabilidade funcional entre
bases de codigo distintas. A missing backend or an ignored case is a failure.
Private keys and shared secrets stay out of the output directory.
"""

from __future__ import annotations

import hmac
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "post-quantum"))

from guards import SecretVault, classify_verify, classify_wrong_size, unexpected_files  # noqa: E402
from spki_der import (  # noqa: E402
    RAW_LENGTHS,
    SpkiError,
    decode_spki,
    encode_spki,
    oid_text,
)

OPENSSL = "/usr/bin/openssl"
ENV = dict(os.environ, LC_ALL="C")
OUT = Path(os.environ.get("OUT_DIR", "/tmp/interop-staging"))
PACKAGE = "rhel102-vectors"
ROUNDS = {
    "ML-KEM-768": 20,
    "ML-DSA-65": 20,
    "SLH-DSA-SHA2-128s": 3,
}
SIG_ALGS = ("ML-DSA-65", "SLH-DSA-SHA2-128s")
VECTOR_FILES = (
    "message.bin", "message.tampered.bin", "public.spki.der",
    "signature.bin", "signature.tampered.bin", "wrong-public.spki.der",
)
REPORT_FILES = (
    "evidence.json", "liboqs-cmake.txt", "liboqs-commit.txt", "liboqs-needed.txt",
    "openssl-kem-algorithms.txt", "openssl-providers.txt",
    "openssl-public-key-algorithms.txt", "openssl-rpm-image.txt",
    "openssl-rpm-installed.txt", "openssl-rpm.txt",
    "openssl-signature-algorithms.txt", "openssl-version.txt",
    "redhat-release.txt", "verify-smoke.txt",
)
SIGNATURE_CASES = ("valid", "tampered_message", "tampered_signature", "wrong_public_key")
KEM_CASES = ("valid_secret", "tampered_ciphertext", "wrong_ciphertext_size")


class CaseLog:
    def __init__(self) -> None:
        self.rows: list[dict] = []
        self.failures: list[dict] = []
        self.events: list[dict] = []
        self.round_index: int | None = None

    def add(self, algorithm: str, direction: str, case: str, ok: bool, detail: str = "") -> None:
        """detail is a classification label, never tool output."""
        row = next(
            (item for item in self.rows if item["algorithm"] == algorithm and item["direction"] == direction and item["case"] == case),
            None,
        )
        if row is None:
            row = {"algorithm": algorithm, "direction": direction, "case": case, "pass": 0, "fail": 0, "skip": 0}
            self.rows.append(row)
        row["pass" if ok else "fail"] += 1
        self.events.append({
            "algorithm": algorithm,
            "direction": direction,
            "case": case,
            "round": self.round_index,
            "result": "pass" if ok else "fail",
        })
        if not ok:
            self.failures.append({
                "algorithm": algorithm,
                "direction": direction,
                "case": case,
                "round": self.round_index,
                "detail": detail[:300],
            })


def run_openssl(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run([OPENSSL, *args], capture_output=True, text=True, check=False, env=ENV)


def require_openssl_ok(proc: subprocess.CompletedProcess, what: str) -> None:
    """Stop on an operational failure. Tool output stays out of the message."""
    if proc.returncode != 0:
        raise RuntimeError(f"{what} failed, exit {proc.returncode}")


def verify_label(proc: subprocess.CompletedProcess[str]) -> str:
    return classify_verify(proc.returncode, proc.stdout, proc.stderr)


def flip(data: bytes) -> bytes:
    if not data:
        raise RuntimeError("cannot alter an empty value")
    changed = bytearray(data)
    index = len(changed) // 2
    changed[index] ^= 0x01
    if bytes(changed) == data:
        raise RuntimeError("alteration did not change the value")
    return bytes(changed)


def write_bytes(path: Path, data: bytes) -> None:
    path.write_bytes(data)
    os.chmod(path, 0o600)


def openssl_sign(private_key: Path, message: bytes, work: Path) -> bytes:
    message_path = work / "message.bin"
    signature_path = work / "signature.bin"
    write_bytes(message_path, message)
    proc = run_openssl([
        "pkeyutl", "-sign", "-rawin", "-inkey", str(private_key),
        "-in", str(message_path), "-out", str(signature_path),
    ])
    require_openssl_ok(proc, "sign")
    signature = signature_path.read_bytes()
    signature_path.unlink()
    return signature


def der_to_pem(public_der: bytes, work: Path) -> Path:
    """Load checked SPKI DER. This OpenSSL pkeyutl rejects -inform."""
    der_path = work / "public.spki.der"
    pem_path = work / "public.spki.pem"
    write_bytes(der_path, public_der)
    proc = run_openssl([
        "pkey", "-pubin", "-inform", "DER", "-in", str(der_path), "-out", str(pem_path),
    ])
    require_openssl_ok(proc, "pkey -inform DER")
    again = openssl_public_der_from_pem(pem_path)
    if again != public_der:
        raise RuntimeError("OpenSSL re-exported SPKI DER does not match the checked bytes")
    return pem_path


def openssl_public_der_from_pem(pem_path: Path) -> bytes:
    proc = subprocess.run(
        [OPENSSL, "pkey", "-pubin", "-in", str(pem_path), "-outform", "DER"],
        capture_output=True, check=False,
    )
    require_openssl_ok(proc, "PEM re-export")
    return proc.stdout


def openssl_verify(public_der: bytes, message: bytes, signature: bytes, work: Path) -> subprocess.CompletedProcess[str]:
    key_path = der_to_pem(public_der, work)
    message_path = work / "message.bin"
    signature_path = work / "signature.bin"
    write_bytes(message_path, message)
    write_bytes(signature_path, signature)
    return run_openssl([
        "pkeyutl", "-verify", "-rawin", "-pubin", "-inkey", str(key_path),
        "-in", str(message_path), "-sigfile", str(signature_path),
    ])


def openssl_keypair(algorithm: str, work: Path, vault: SecretVault) -> Path:
    private_key = work / "private.pem"
    proc = run_openssl(["genpkey", "-algorithm", algorithm, "-out", str(private_key)])
    require_openssl_ok(proc, "genpkey")
    os.chmod(private_key, 0o600)
    vault.add_pem(private_key.read_bytes())
    return private_key


def openssl_public_der(private_key: Path, vault: SecretVault) -> bytes:
    """Public half in SPKI DER, also registered as public in the vault."""
    proc = subprocess.run(
        [OPENSSL, "pkey", "-in", str(private_key), "-pubout", "-outform", "DER"],
        capture_output=True, check=False,
    )
    require_openssl_ok(proc, "pubout")
    vault.add_public(proc.stdout)
    return proc.stdout


def openssl_encap(public_der: bytes, work: Path, vault: SecretVault) -> tuple[bytes, bytes]:
    key_path = der_to_pem(public_der, work)
    ciphertext_path = work / "ciphertext.bin"
    secret_path = work / "secret.bin"
    proc = run_openssl([
        "pkeyutl", "-encap", "-pubin", "-inkey", str(key_path),
        "-out", str(ciphertext_path), "-secret", str(secret_path),
    ])
    require_openssl_ok(proc, "encap")
    ciphertext = ciphertext_path.read_bytes()
    secret = secret_path.read_bytes()
    secret_path.write_bytes(b"\x00" * len(secret))
    secret_path.unlink()
    vault.add(secret)
    return ciphertext, secret


def openssl_decap(private_key: Path, ciphertext: bytes, work: Path, vault: SecretVault) -> tuple[subprocess.CompletedProcess[str], bytes]:
    ciphertext_path = work / "ciphertext.bin"
    secret_path = work / "secret.bin"
    write_bytes(ciphertext_path, ciphertext)
    proc = run_openssl([
        "pkeyutl", "-decap", "-inkey", str(private_key),
        "-in", str(ciphertext_path), "-secret", str(secret_path),
    ])
    secret = b""
    if secret_path.exists():
        secret = secret_path.read_bytes()
        secret_path.write_bytes(b"\x00" * len(secret))
        secret_path.unlink()
    if secret:
        vault.add(secret)
    return proc, secret


def excerpt(path: Path, needle: str, after: int = 8) -> str:
    lines = path.read_text(errors="replace").splitlines()
    for index, line in enumerate(lines):
        if needle in line:
            return "\n".join(lines[max(0, index - 1):index + after])
    return ""


def loaded_liboqs() -> Path:
    for line in Path("/proc/self/maps").read_text().splitlines():
        if "liboqs.so" in line:
            return Path(line.split()[-1])
    raise RuntimeError("liboqs.so is not mapped")


def assert_no_libcrypto(so_path: Path) -> str:
    proc = subprocess.run(["readelf", "-d", str(so_path)], capture_output=True, text=True, check=True)
    if "libcrypto" in proc.stdout:
        raise RuntimeError("liboqs.so depends on libcrypto")
    return proc.stdout


def implementation_block() -> dict:
    providers = (OUT / "openssl-providers.txt").read_text()
    public_keys = (OUT / "openssl-public-key-algorithms.txt").read_text()
    kem = (OUT / "openssl-kem-algorithms.txt").read_text()
    signatures = (OUT / "openssl-signature-algorithms.txt").read_text()
    blocks = {}
    for algorithm, needle in (
        ("ML-KEM-768", "OpenSSL ML-KEM-768 implementation"),
        ("ML-DSA-65", "OpenSSL ML-DSA-65 implementation"),
        ("SLH-DSA-SHA2-128s", "OpenSSL SLH-DSA-SHA2-128s implementation"),
    ):
        if needle not in public_keys:
            raise RuntimeError(f"{algorithm} implementation name absent from openssl list -public-key-algorithms")
        blocks[algorithm] = {
            "openssl": {
                "name": needle,
                "provider": "default",
                "code_base": "OpenSSL default provider in the system RPM",
                "package": (OUT / "openssl-rpm.txt").read_text().strip(),
                "source": "openssl list -public-key-algorithms, openssl list -providers, and rpm -q openssl, captured in this container",
                "excerpt": excerpt(OUT / "openssl-public-key-algorithms.txt", needle, 4),
            }
        }
    if "ML-KEM-768" not in kem or "ML-DSA-65" not in signatures or "SLH-DSA-SHA2-128s" not in signatures:
        raise RuntimeError("required algorithm absent from openssl list")
    if "oqsprovider" in providers:
        raise RuntimeError("oqsprovider listed")
    if "OpenSSL Default Provider" not in providers:
        raise RuntimeError("default provider not listed")
    return blocks


def save_vector(package: Path, algorithm: str, index: int, public: bytes, wrong: bytes,
                message: bytes, signature: bytes) -> None:
    dest = package / algorithm / f"round-{index:02d}"
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "public.spki.der").write_bytes(public)
    (dest / "wrong-public.spki.der").write_bytes(wrong)
    (dest / "message.bin").write_bytes(message)
    (dest / "message.tampered.bin").write_bytes(flip(message))
    (dest / "signature.bin").write_bytes(signature)
    (dest / "signature.tampered.bin").write_bytes(flip(signature))


def signature_rounds(provider, algorithm: str, rounds: int, work: Path, vault: SecretVault,
                     log: CaseLog, package: Path) -> None:
    for index in range(rounds):
        log.round_index = index
        message = os.urandom(64)
        liboqs_key = provider.generate_sig_keypair()
        other_key = provider.generate_sig_keypair()
        vault.add(liboqs_key.secret_key)
        vault.add(other_key.secret_key)
        vault.add_public(liboqs_key.public_key)
        vault.add_public(other_key.public_key)
        try:
            public = encode_spki(algorithm, liboqs_key.public_key)
            wrong = encode_spki(algorithm, other_key.public_key)
            decode_spki(algorithm, public)
        except SpkiError as exc:
            log.add(algorithm, "liboqs_signs_openssl_verifies", "spki", False, str(exc))
            continue
        signature = provider.sign_transcript(message, liboqs_key.secret_key)
        valid = verify_label(openssl_verify(public, message, signature, work))
        log.add(algorithm, "liboqs_signs_openssl_verifies", "valid", valid == "accept", valid)
        bad_message = verify_label(openssl_verify(public, flip(message), signature, work))
        log.add(algorithm, "liboqs_signs_openssl_verifies", "tampered_message", bad_message == "crypto_reject", bad_message)
        bad_signature = verify_label(openssl_verify(public, message, flip(signature), work))
        log.add(algorithm, "liboqs_signs_openssl_verifies", "tampered_signature", bad_signature == "crypto_reject", bad_signature)
        wrong_key = verify_label(openssl_verify(wrong, message, signature, work))
        log.add(algorithm, "liboqs_signs_openssl_verifies", "wrong_public_key", wrong_key == "crypto_reject", wrong_key)
        save_vector(package, algorithm, index, public, wrong, message, signature)

        private_key = openssl_keypair(algorithm, work, vault)
        openssl_public = openssl_public_der(private_key, vault)
        try:
            raw_public = decode_spki(algorithm, openssl_public)
        except SpkiError as exc:
            log.add(algorithm, "openssl_signs_liboqs_verifies", "spki", False, str(exc))
            continue
        other_private = openssl_keypair(algorithm, work / "other", vault)
        other_public = decode_spki(algorithm, openssl_public_der(other_private, vault))
        openssl_signature = openssl_sign(private_key, message, work)
        accepted = provider.verify_transcript(message, openssl_signature, raw_public) is True
        log.add(algorithm, "openssl_signs_liboqs_verifies", "valid", accepted, "provider returned false" if not accepted else "")
        rejected_message = provider.verify_transcript(flip(message), openssl_signature, raw_public) is False
        log.add(algorithm, "openssl_signs_liboqs_verifies", "tampered_message", rejected_message, "provider did not refuse")
        rejected_signature = provider.verify_transcript(message, flip(openssl_signature), raw_public) is False
        log.add(algorithm, "openssl_signs_liboqs_verifies", "tampered_signature", rejected_signature, "provider did not refuse")
        rejected_key = provider.verify_transcript(message, openssl_signature, other_public) is False
        log.add(algorithm, "openssl_signs_liboqs_verifies", "wrong_public_key", rejected_key, "provider did not refuse")


def kem_rounds(provider, rounds: int, work: Path, vault: SecretVault, log: CaseLog) -> None:
    algorithm = "ML-KEM-768"
    for index in range(rounds):
        log.round_index = index
        liboqs_key = provider.generate_kem_keypair()
        vault.add(liboqs_key.secret_key)
        vault.add_public(liboqs_key.public_key)
        public = encode_spki(algorithm, liboqs_key.public_key)
        decode_spki(algorithm, public)
        ciphertext, openssl_secret = openssl_encap(public, work, vault)
        liboqs_secret = provider.decapsulate(ciphertext, liboqs_key.secret_key)
        vault.add(liboqs_secret)
        same = len(openssl_secret) == 32 and len(liboqs_secret) == 32 and hmac.compare_digest(openssl_secret, liboqs_secret)
        log.add(algorithm, "openssl_encaps_liboqs_decaps", "valid_secret", same, "secrets differ or length is not 32" if not same else "")
        altered = flip(ciphertext)
        first = provider.decapsulate(altered, liboqs_key.secret_key)
        second = provider.decapsulate(altered, liboqs_key.secret_key)
        vault.add(first)
        implicit = (
            len(first) == 32 and len(second) == 32
            and not hmac.compare_digest(first, openssl_secret)
            and hmac.compare_digest(first, second)
        )
        log.add(algorithm, "openssl_encaps_liboqs_decaps", "tampered_ciphertext", implicit, "implicit rejection check failed")
        # The provider checks the size itself, before calling liboqs.
        try:
            provider.decapsulate(ciphertext[:-1], liboqs_key.secret_key)
            size_label = "accepted"
        except ValueError as exc:
            size_label = "size_reject" if str(exc) == "KEM ciphertext length mismatch" else "operational_error"
        control = provider.decapsulate(ciphertext, liboqs_key.secret_key)
        if size_label == "size_reject" and not hmac.compare_digest(control, openssl_secret):
            size_label = "control_failed"
        log.add(algorithm, "openssl_encaps_liboqs_decaps", "wrong_ciphertext_size", size_label == "size_reject", size_label)

        private_key = openssl_keypair(algorithm, work, vault)
        openssl_public = openssl_public_der(private_key, vault)
        raw_public = decode_spki(algorithm, openssl_public)
        liboqs_ciphertext, liboqs_secret = provider.encapsulate(raw_public)
        vault.add(liboqs_secret)
        decap, openssl_secret = openssl_decap(private_key, liboqs_ciphertext, work, vault)
        same = decap.returncode == 0 and len(openssl_secret) == 32 and hmac.compare_digest(openssl_secret, liboqs_secret)
        log.add(algorithm, "liboqs_encaps_openssl_decaps", "valid_secret", same, f"exit={decap.returncode}" if not same else "")
        altered = flip(liboqs_ciphertext)
        first_proc, first = openssl_decap(private_key, altered, work, vault)
        second_proc, second = openssl_decap(private_key, altered, work, vault)
        implicit = (
            first_proc.returncode == 0 and second_proc.returncode == 0
            and len(first) == 32 and len(second) == 32
            and not hmac.compare_digest(first, liboqs_secret)
            and hmac.compare_digest(first, second)
        )
        log.add(algorithm, "liboqs_encaps_openssl_decaps", "tampered_ciphertext", implicit, f"exit={first_proc.returncode}")
        short, short_secret = openssl_decap(private_key, liboqs_ciphertext[:-1], work, vault)
        control_proc, control = openssl_decap(private_key, liboqs_ciphertext, work, vault)
        control_ok = control_proc.returncode == 0 and hmac.compare_digest(control, liboqs_secret)
        size_label = classify_wrong_size(short.returncode, short.stdout, short.stderr, short_secret, control_ok)
        log.add(algorithm, "liboqs_encaps_openssl_decaps", "wrong_ciphertext_size", size_label == "size_reject", size_label)


def totals(log: CaseLog) -> dict:
    return {
        "pass": sum(row["pass"] for row in log.rows),
        "fail": sum(row["fail"] for row in log.rows),
        "skip": sum(row["skip"] for row in log.rows),
    }


ACCOUNTING_FORMULA = (
    {"algorithm": "ML-DSA-65", "directions": 2, "cases": 4, "rounds": 20},
    {"algorithm": "ML-KEM-768", "directions": 2, "cases": 3, "rounds": 20},
    {"algorithm": "SLH-DSA-SHA2-128s", "directions": 2, "cases": 4, "rounds": 3},
    {"algorithm": "package", "directions": 1, "cases": 1, "rounds": 1},
)


def expected_events() -> set[tuple]:
    """Every (algorithm, direction, case, round) that must appear exactly once."""
    plan = [("ML-KEM-768", ("openssl_encaps_liboqs_decaps", "liboqs_encaps_openssl_decaps"), KEM_CASES)]
    plan += [(name, ("liboqs_signs_openssl_verifies", "openssl_signs_liboqs_verifies"), SIGNATURE_CASES) for name in SIG_ALGS]
    events = {
        (algorithm, direction, case, index)
        for algorithm, directions, cases in plan
        for direction in directions for case in cases
        for index in range(ROUNDS[algorithm])
    }
    return events | {("package", "verify.sh", "smoke", 0)}


def build_accounting(log: CaseLog) -> dict:
    seen = [(e["algorithm"], e["direction"], e["case"], e["round"]) for e in log.events]
    if len(seen) != len(set(seen)):
        raise RuntimeError("accounting: repeated event")
    if set(seen) != expected_events():
        raise RuntimeError("accounting: missing or unplanned event")
    lines = []
    observed_total = 0
    for item in ACCOUNTING_FORMULA:
        product = item["directions"] * item["cases"] * item["rounds"]
        observed = [event for event in log.events if event["algorithm"] == item["algorithm"]]
        if len(observed) != product:
            raise RuntimeError(
                f"accounting mismatch for {item['algorithm']}: {len(observed)} != {product}"
            )
        by_case: dict[str, list[int | None]] = {}
        for event in observed:
            by_case.setdefault(f"{event['direction']}/{event['case']}", []).append(event["round"])
        lines.append({
            **item,
            "product": product,
            "equation": f"{item['directions']} x {item['cases']} x {item['rounds']} = {product}",
            "observed": len(observed),
            "rounds_by_direction_and_case": by_case,
        })
        observed_total += len(observed)
    if observed_total != 305 or len(log.events) != 305:
        raise RuntimeError(f"accounting total {observed_total} events, expected 305")
    return {
        "equation": "160 + 120 + 24 + 1 = 305",
        "sum": 305,
        "each_event_exactly_once": True,
        "lines": lines,
        "by_round": log.events,
    }


DOC_FILES = {
    "ML-KEM-768": ("docs/algorithms/kem/ml_kem.yml", "ML-KEM-768"),
    "ML-DSA-65": ("docs/algorithms/sig/ml_dsa.yml", "ML-DSA-65"),
    "SLH-DSA-SHA2-128s": ("docs/algorithms/sig/slh_dsa.yml", "SLH_DSA_PURE_SHA2_128S"),
}


def declared_upstream(src: Path, algorithm: str, commit: str) -> dict:
    relative, parameter = DOC_FILES[algorithm]
    path = src / relative
    if not path.is_file():
        raise RuntimeError(f"missing {relative} in the liboqs tree")
    text = path.read_text()
    primary = re.search(r"^primary-upstream:\n  source: (\S+)\s*$", text, re.M)
    if primary is None:
        raise RuntimeError(f"primary-upstream missing in {relative}")
    statement = re.search(r"^upstream-statement-url: (\S+)\s*$", text, re.M)
    lines = text.splitlines()
    start = next(
        (index for index, line in enumerate(lines) if re.match(rf"^\s*- name: {re.escape(parameter)}\s*$", line)),
        None,
    )
    if start is None:
        raise RuntimeError(f"{parameter} not declared in {relative}")
    indent = len(lines[start]) - len(lines[start].lstrip())
    block = [lines[start]]
    for line in lines[start + 1:]:
        stripped = line.strip()
        if stripped and (len(line) - len(line.lstrip())) <= indent and stripped.startswith("- name:"):
            break
        block.append(line)
    implementations: list[dict] = []
    current: dict | None = None
    for line in block:
        upstream = re.match(r"\s*- upstream: (\S+)", line)
        if upstream:
            current = {"upstream": upstream.group(1)}
            implementations.append(current)
            continue
        if current is None:
            continue
        upstream_id = re.match(r"\s+upstream-id: (\S+)", line)
        if upstream_id:
            current["upstream_id"] = upstream_id.group(1)
        default = re.match(r"\s+default: (true|false)", line)
        if default:
            current["default"] = default.group(1) == "true"
    if not implementations:
        raise RuntimeError(f"no declared implementation for {parameter}")
    optimized_block = re.search(r"^optimized-upstreams:\n((?:  .*\n)*)", text, re.M)
    optimized = [
        {"name": name, "source": source}
        for name, source in re.findall(r"^  (\S+):\n    source: (\S+)", optimized_block.group(1) if optimized_block else "", re.M)
    ]
    return {
        "parameter_set": parameter,
        "document": relative,
        "liboqs_commit": commit,
        "primary_upstream": primary.group(1),
        "upstream_statement_url": None if statement is None or statement.group(1) == "null" else statement.group(1),
        "declared_implementations": implementations,
        "optimized_upstreams": optimized,
        "source": f"Read {relative} from the cloned liboqs tree at commit {commit}",
    }


def allowed_files() -> set[str]:
    """Exact content of the artifact. Anything else stops the publication."""
    vectors = {
        f"{PACKAGE}/{algorithm}/round-{index:02d}/{name}"
        for algorithm in SIG_ALGS for index in range(ROUNDS[algorithm]) for name in VECTOR_FILES
    }
    return vectors | set(REPORT_FILES) | {f"{PACKAGE}/verify.sh"}


def read_lines(path: Path) -> list[str]:
    """Lines of a file that run_in_ubi.sh must have written."""
    if not path.is_file():
        raise RuntimeError(f"missing {path.name}")
    return path.read_text().split("\n")[:-1]


def write_evidence(payload: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "evidence.json").write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    vault = SecretVault()
    log = CaseLog()
    package = OUT / PACKAGE
    if package.exists():
        shutil.rmtree(package)
    package.mkdir()
    shutil.copy(Path(__file__).with_name("verify.sh"), package / "verify.sh")
    os.chmod(package / "verify.sh", 0o755)

    tested_sha = os.environ.get("TESTED_SHA", "")
    image_ref = os.environ.get("IMAGE_REF", "")
    payload: dict = {
        "statement": "interoperabilidade funcional entre bases de código distintas",
        "execution": "UBI 10 container. This is not a separate RHEL 10.2 run.",
        "tested_sha": tested_sha,
        "tested_sha_note": "On pull_request the workflow checks out github.event.pull_request.head.sha, not github.sha.",
        "image_ref": image_ref,
        "redhat_release": (OUT / "redhat-release.txt").read_text().strip() if (OUT / "redhat-release.txt").exists() else "",
        "openssl_rpm": (OUT / "openssl-rpm.txt").read_text().strip() if (OUT / "openssl-rpm.txt").exists() else "",
        "openssl_packages": {
            "in_image_before_dnf": read_lines(OUT / "openssl-rpm-image.txt"),
            "after_dnf": read_lines(OUT / "openssl-rpm-installed.txt"),
            "limitation": "The image digest pins the image, not the packages dnf installs afterwards.",
        },
        "limits": [
            "Implicit rejection: only outside behaviour was observed (the operation completes, returns 32 bytes that differ from the original secret and repeat for the same input). This is partial functional evidence, not FIPS 203 conformance.",
            "Wrong ciphertext size, liboqs side: the refusal comes from the provider's own size check, before liboqs is called.",
            "Wrong ciphertext size, OpenSSL side: pkeyutl prints a generic refusal; the same command with the right size must succeed right after.",
        ],
        "failures": [],
    }
    try:
        if not Path(OPENSSL).exists() or os.path.realpath(OPENSSL) != OPENSSL:
            raise RuntimeError("system openssl is not /usr/bin/openssl")
        import importlib.metadata as md
        import oqs
        import pqc_provider as pqc

        so_path = loaded_liboqs()
        needed = assert_no_libcrypto(so_path)
        if so_path.resolve() != Path("/opt/liboqs/lib/liboqs.so").resolve():
            raise RuntimeError(f"loaded liboqs is {so_path}, not the pinned build")
        binding = md.version("liboqs-python")
        if binding != "0.16.0.2":
            raise RuntimeError(f"liboqs-python {binding}")
        native = oqs.oqs_version()
        enabled_kem = set(oqs.get_enabled_kem_mechanisms())
        enabled_sig = set(oqs.get_enabled_sig_mechanisms())
        if "ML-KEM-768" not in enabled_kem or "ML-DSA-65" not in enabled_sig or "SLH_DSA_PURE_SHA2_128S" not in enabled_sig:
            raise RuntimeError("required liboqs mechanism absent")
        implementations = implementation_block()
        liboqs_src = Path(os.environ["LIBOQS_SRC"])
        liboqs_commit = (OUT / "liboqs-commit.txt").read_text().strip()
        if liboqs_commit != "5a1a854b0dc9f2141bdc771c555ee60c37950183":
            raise RuntimeError(f"unexpected liboqs commit {liboqs_commit}")
        for algorithm, mechanism, enabled in (
            ("ML-KEM-768", "ML-KEM-768", enabled_kem),
            ("ML-DSA-65", "ML-DSA-65", enabled_sig),
            ("SLH-DSA-SHA2-128s", "SLH_DSA_PURE_SHA2_128S", enabled_sig),
        ):
            if mechanism not in enabled:
                raise RuntimeError(f"{mechanism} is not enabled")
            implementations[algorithm]["liboqs"] = {
                "name": mechanism,
                "native_version": native,
                "code_base": declared_upstream(liboqs_src, algorithm, liboqs_commit),
                "enabled_source": "oqs.get_enabled_kem_mechanisms() or oqs.get_enabled_sig_mechanisms(), and oqs.oqs_version(), on the loaded library",
                "runtime_selection": "The document may list more than one implementation of the same upstream and may switch on CPU features. This record is the declared upstream, not a claim about which CPU variant ran.",
            }
        implementations["SLH-DSA-SHA2-128s"]["liboqs"]["context"] = (
            "provider calls Signature.sign(message) with no context argument; "
            "OpenSSL pkeyutl uses -rawin and omits context-string"
        )
        payload.update({
            "liboqs_commit": (OUT / "liboqs-commit.txt").read_text().strip(),
            "liboqs_cmake": (OUT / "liboqs-cmake.txt").read_text().strip(),
            "liboqs_needed": needed.strip(),
            "liboqs_python": binding,
            "liboqs_native": native,
            "provider_metadata": pqc.PQCProvider().backend_metadata(),
            "oids": {name: oid_text(name) for name in RAW_LENGTHS},
            "raw_lengths": RAW_LENGTHS,
            "rounds": ROUNDS,
            "implementations": implementations,
            "openssl_invocation": {
                "sign": "pkeyutl -sign -rawin",
                "verify": "pkeyutl -verify -rawin -pubin",
                "encap": "pkeyutl -encap -pubin -secret",
                "decap": "pkeyutl -decap -secret",
                "spki_load": "openssl pkey -pubin -inform DER; this pkeyutl rejects -inform",
                "context_string": "omitted",
            },
        })
        # backend_metadata may include only non-secret fields. Still scan later.

        with tempfile.TemporaryDirectory(prefix="interop-priv-", dir="/tmp") as tmp:
            work = Path(tmp)
            (work / "other").mkdir()
            mldsa = pqc.PQCProvider()
            signature_rounds(mldsa, "ML-DSA-65", ROUNDS["ML-DSA-65"], work, vault, log, package)
            kem_rounds(mldsa, ROUNDS["ML-KEM-768"], work, vault, log)
            slh = pqc.PQCProvider(sig="SLH-DSA-SHA2-128s")
            signature_rounds(slh, "SLH-DSA-SHA2-128s", ROUNDS["SLH-DSA-SHA2-128s"], work, vault, log, package)
            smoke = subprocess.run(["bash", str(package / "verify.sh")], capture_output=True, text=True, check=False)
            (OUT / "verify-smoke.txt").write_text(smoke.stdout + "\n" + smoke.stderr)
            smoke_ok = smoke.returncode == 0 and "total: 92 de 92, falhas: 0" in smoke.stdout
            log.round_index = 0
            log.add("package", "verify.sh", "smoke", smoke_ok, f"exit={smoke.returncode}")
    except Exception as exc:
        trace = exc.__traceback__
        while trace.tb_next:
            trace = trace.tb_next
        where = f"{Path(trace.tb_frame.f_code.co_filename).name}:{trace.tb_lineno}"
        log.add("environment", "setup", "backend", False, f"{type(exc).__name__} at {where}")
    payload["results"] = log.rows
    payload["failures"] = log.failures
    payload["totals"] = totals(log)
    try:
        payload["accounting"] = build_accounting(log)
    except RuntimeError as exc:
        payload["accounting"] = {"error": str(exc), "observed_events": len(log.events)}
        payload["totals"]["fail"] += 1
    payload["secret_scan"] = {
        "status": "pending",
        "tracked_windows": vault.tracked,
        "covers": "Contiguous fragments of 31 bytes or more of the registered private keys, seeds and shared secrets, raw, in hex or in base64 (standard or URL alphabet, padded or not), and PEM private-key headers. Regression tests sweep fragment positions; see test_guards.py.",
        "does_not_cover": "Fragments under 31 bytes, parts of a key that are also public, and compressed, encrypted or otherwise encoded material. It is a control, not a proof of absence.",
        "own_tests": "tests_interop/test_guards.py, run before this script in the same container",
    }
    write_evidence(payload)
    problems = {
        "secret_hits": vault.scan(OUT),
        "files": {kind: names for kind, names in unexpected_files(OUT, allowed_files()).items() if names},
        "failures": log.failures,
        "accounting": payload["accounting"].get("error"),
    }
    clean = not any(problems.values()) and payload["totals"]["fail"] == 0 and payload["totals"]["skip"] == 0
    if clean:
        # The decision is taken; record it, then check the only file it changed.
        payload["secret_scan"]["status"] = "pass"
        write_evidence(payload)
        problems["secret_hits"] = vault.scan(OUT)
        clean = not problems["secret_hits"]
    summary = {"totals": payload["totals"], "publish": clean}
    if not clean:
        summary["problems"] = problems
    print(json.dumps(summary))
    return 0 if clean else 1


if __name__ == "__main__":
    sys.exit(main())
