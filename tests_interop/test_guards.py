"""Tests of the guards themselves. Run: python3 -m unittest test_guards -v

Uses the system openssl for real keys and real diagnostics; a missing
openssl is an error, never a skip.
"""

from __future__ import annotations

import base64
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import guards

OPENSSL = "/usr/bin/openssl"
ALGORITHMS = ("ML-KEM-768", "ML-DSA-65", "SLH-DSA-SHA2-128s")
HERE = Path(__file__).resolve().parent


def openssl(*args) -> subprocess.CompletedProcess[str]:
    return subprocess.run([OPENSSL, *map(str, args)], capture_output=True, text=True, check=False)


class TempCase(unittest.TestCase):
    def setUp(self) -> None:
        self.dir = Path(tempfile.mkdtemp(prefix="guards-"))
        self.addCleanup(shutil.rmtree, self.dir)

    def key(self, algorithm: str) -> tuple[Path, Path]:
        private, public = self.dir / f"{algorithm}.pem", self.dir / f"{algorithm}.pub"
        self.assertEqual(openssl("genpkey", "-algorithm", algorithm, "-out", private).returncode, 0)
        self.assertEqual(openssl("pkey", "-in", private, "-pubout", "-out", public).returncode, 0)
        return private, public


class SecretScan(TempCase):
    def vault(self, algorithm: str):
        private, public = self.key(algorithm)
        der = subprocess.run([OPENSSL, "pkey", "-pubin", "-in", public, "-outform", "DER"],
                             capture_output=True, check=True).stdout
        vault = guards.SecretVault()
        vault.add_pem(private.read_bytes())
        vault.add_public(der)
        return vault, private, der

    def test_openssl_key_is_found_in_every_representation(self) -> None:
        for algorithm in ALGORITHMS:
            vault, private, _ = self.vault(algorithm)
            pem = private.read_bytes()
            body = b"\n".join(line for line in pem.splitlines() if b"-----" not in line)
            der = base64.b64decode(body)
            text = openssl("pkey", "-in", private, "-noout", "-text").stdout.encode()
            forms = {
                "PEM": pem,
                "PEM body without header": body,
                "PEM body in JSON": body.replace(b"\n", b"\\n"),
                "DER": der,
                "DER hex": der.hex().encode(),
                "DER hex upper": der.hex().upper().encode(),
                "openssl -text": text,
                "base64url": base64.urlsafe_b64encode(b"x" + der),
            }
            for name, blob in forms.items():
                with self.subTest(algorithm=algorithm, form=name):
                    self.assertTrue(vault.find(b"prefix " + blob + b" suffix"))

    def test_each_private_component_and_fragment_is_found(self) -> None:
        for algorithm in ALGORITHMS:
            vault, private, _ = self.vault(algorithm)
            for part in guards.pem_private_parts(private.read_bytes()):
                with self.subTest(algorithm=algorithm, size=len(part)):
                    self.assertTrue(vault.find(part))
            secret_start = guards.pem_private_parts(private.read_bytes())[-1]
            offset = 40 if algorithm == "ML-DSA-65" else 0
            with self.subTest(algorithm=algorithm, form="31-byte fragment"):
                self.assertTrue(vault.find(b"zz" + secret_start[offset:offset + 31]))

    def test_every_31_byte_fragment_position_is_found(self) -> None:
        for size in (4032, 1000):  # a multiple of the window, and not
            secret = os.urandom(size)
            vault = guards.SecretVault()
            vault.add(secret)
            whole = base64.b64encode(secret).rstrip(b"=")
            # 48 consecutive positions: every pair of window and base64 alignment
            for start in (*range(48), *range(size - 31 - 47, size - 30)):
                piece = secret[start:start + 31]
                encoded = base64.b64encode(piece)
                forms = {
                    "raw": piece,
                    "hex": piece.hex().encode(),
                    "base64": encoded,
                    "base64 without padding": encoded.rstrip(b"="),
                    "base64url": base64.urlsafe_b64encode(piece),
                    "base64 wrapped": encoded[:20] + b"\n" + encoded[20:],
                    "base64 glued to text": b"key" + encoded.rstrip(b"=") + b"end",
                    "cut out of a longer base64": whole[start * 4 // 3:-(-(start + 31) * 4 // 3)],
                }
                for name, blob in forms.items():
                    with self.subTest(size=size, start=start, form=name):
                        self.assertTrue(vault.find(b"value: " + blob + b";"))

    def test_public_key_is_not_reported(self) -> None:
        for algorithm in ALGORITHMS:
            vault, _, der = self.vault(algorithm)
            with self.subTest(algorithm=algorithm):
                self.assertEqual(vault.find(der), set())
                self.assertEqual(vault.find(base64.b64encode(der)), set())
                self.assertGreater(vault.tracked, 0)

    def test_scan_names_the_file(self) -> None:
        vault, secret = guards.SecretVault(), os.urandom(32)
        vault.add(secret)
        out = self.dir / "out"
        out.mkdir()
        (out / "clean.txt").write_text("nothing here")
        (out / "leak.txt").write_text(secret.hex())
        self.assertEqual(vault.scan(out), [{"path": "leak.txt", "encoding": "hex"}])

    def test_allow_list_is_exact(self) -> None:
        out = self.dir / "out"
        out.mkdir()
        (out / "a").write_text("")
        (out / "b").symlink_to(out / "a")
        self.assertEqual(guards.unexpected_files(out, {"a", "c"}), {"missing": ["c"], "extra": ["b"], "links": ["b"]})


class Classifiers(TempCase):
    def verify(self, key, message, signature) -> str:
        run = openssl("pkeyutl", "-verify", "-rawin", "-pubin", "-inkey", key, "-in", message, "-sigfile", signature)
        return guards.classify_verify(run.returncode, run.stdout, run.stderr)

    def test_signature(self) -> None:
        for algorithm in ("ML-DSA-65", "SLH-DSA-SHA2-128s"):
            private, public = self.key(algorithm)
            message, other, signature = (self.dir / name for name in ("m", "n", "s"))
            message.write_bytes(b"message")
            other.write_bytes(b"massage")
            self.assertEqual(openssl("pkeyutl", "-sign", "-rawin", "-inkey", private, "-in", message, "-out", signature).returncode, 0)
            missing = self.dir / "missing"
            bad_key = self.dir / "bad.pub"
            bad_key.write_text("not a key")
            with self.subTest(algorithm=algorithm):
                self.assertEqual(self.verify(public, message, signature), "accept")
                self.assertEqual(self.verify(public, other, signature), "crypto_reject")
                for args in ((missing, message, signature), (public, missing, signature),
                             (public, message, missing), (bad_key, message, signature)):
                    self.assertEqual(self.verify(*args), "operational_error")

    def test_mixed_output_is_not_a_refusal(self) -> None:
        reason = "40AB:error:030000EA:digital envelope routines:EVP_DigestVerify:provider signature failure:x.c:1:"
        self.assertEqual(guards.classify_verify(1, guards.REJECT, reason), "crypto_reject")
        for code, out, err in (
            (1, guards.REJECT, reason + "\nCan't open file"),
            (1, guards.REJECT, ""),
            (1, guards.REJECT + "\n" + guards.ACCEPT, reason),
            (0, guards.REJECT, reason),
            (0, guards.ACCEPT, "warning"),
            (139, guards.REJECT, reason),
        ):
            with self.subTest(code=code, out=out, err=err):
                self.assertEqual(guards.classify_verify(code, out, err), "operational_error")

    def test_kem_wrong_size(self) -> None:
        private, public = self.key("ML-KEM-768")
        good, bad, secret = (self.dir / name for name in ("c", "bad", "secret"))
        self.assertEqual(openssl("pkeyutl", "-encap", "-pubin", "-inkey", public, "-out", good, "-secret", secret).returncode, 0)

        def decap(key, ciphertext, control_ok=True) -> str:
            secret.unlink(missing_ok=True)
            run = openssl("pkeyutl", "-decap", "-inkey", key, "-in", ciphertext, "-secret", secret)
            data = secret.read_bytes() if secret.exists() else b""
            return guards.classify_wrong_size(run.returncode, run.stdout, run.stderr, data, control_ok)

        data = good.read_bytes()
        for wrong in (data[:-1], data + b"x", b""):
            bad.write_bytes(wrong)
            self.assertEqual(decap(private, bad), "size_reject")
        self.assertEqual(decap(private, bad, control_ok=False), "control_failed")
        self.assertEqual(decap(private, good), "accepted")
        self.assertEqual(decap(private, self.dir / "missing"), "operational_error")
        self.assertEqual(decap(self.dir / "missing", good), "operational_error")


class VerifyScript(TempCase):
    """verify.sh must refuse anything but the complete package."""

    ROUNDS = {"ML-DSA-65": 20, "SLH-DSA-SHA2-128s": 3}

    def setUp(self) -> None:
        super().setUp()
        self.package = self.dir / "package"
        self.package.mkdir()
        shutil.copy(HERE / "verify.sh", self.package)
        flip = lambda data: bytes([data[0] ^ 1]) + data[1:]  # noqa: E731
        for algorithm, rounds in self.ROUNDS.items():
            private, public = self.key(algorithm)
            _, wrong = private, self.dir / "wrong.pem"
            openssl("genpkey", "-algorithm", algorithm, "-out", wrong)
            first = self.package / algorithm / "round-00"
            first.mkdir(parents=True)
            openssl("pkey", "-pubin", "-in", public, "-outform", "DER", "-out", first / "public.spki.der")
            openssl("pkey", "-in", wrong, "-pubout", "-outform", "DER", "-out", first / "wrong-public.spki.der")
            (first / "message.bin").write_bytes(b"message")
            (first / "message.tampered.bin").write_bytes(flip(b"message"))
            openssl("pkeyutl", "-sign", "-rawin", "-inkey", private, "-in", first / "message.bin", "-out", first / "signature.bin")
            (first / "signature.tampered.bin").write_bytes(flip((first / "signature.bin").read_bytes()))
            for index in range(1, rounds):
                shutil.copytree(first, self.package / algorithm / f"round-{index:02d}")

    def run_script(self, package: Path | None = None) -> subprocess.CompletedProcess[str]:
        return subprocess.run(["bash", str((package or self.package) / "verify.sh")], capture_output=True, text=True, check=False)

    def test_complete_package_passes(self) -> None:
        run = self.run_script()
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("total: 92 de 92", run.stdout)

    def test_incomplete_or_altered_package_fails(self) -> None:
        def altered_copy(package: Path) -> None:
            first = package / "ML-DSA-65" / "round-04"
            shutil.copy(first / "message.bin", first / "message.tampered.bin")

        # change, checks that still pass, problems reported
        scenarios = {
            "one round missing": (lambda p: shutil.rmtree(p / "ML-DSA-65" / "round-19"), 12, 1),
            "extra round": (lambda p: shutil.copytree(p / "SLH-DSA-SHA2-128s" / "round-00", p / "SLH-DSA-SHA2-128s" / "round-03"), 80, 1),
            "file missing": (lambda p: (p / "SLH-DSA-SHA2-128s" / "round-02" / "signature.bin").unlink(), 88, 1),
            "extra file": (lambda p: (p / "ML-DSA-65" / "round-00" / "note.txt").write_text("x"), 88, 1),
            "tampered file equals the valid one": (altered_copy, 91, 1),
            "family missing": (lambda p: shutil.rmtree(p / "SLH-DSA-SHA2-128s"), 80, 1),
        }
        for index, (name, (change, passed, failed)) in enumerate(scenarios.items()):
            package = self.dir / f"scenario-{index}"
            shutil.copytree(self.package, package)
            with self.subTest(change=name, step="intact copy"):
                self.assertEqual(self.run_script(package).returncode, 0)
            change(package)
            with self.subTest(change=name, step="after the change"):
                run = self.run_script(package)
                self.assertEqual(run.returncode, 1)
                self.assertIn(f"total: {passed} de 92, falhas: {failed}", run.stdout)


if __name__ == "__main__":
    unittest.main()
