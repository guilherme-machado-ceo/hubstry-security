"""Guards of the interop run: secret scan, artifact allow-list, classifiers.

Kept apart from run_interop.py so test_guards.py can exercise them alone.
"""

from __future__ import annotations

import base64
import re
from pathlib import Path

WINDOW = 16
ACCEPT = "Signature Verified Successfully"
REJECT = "Signature Verification Failure"
SIGNATURE_REASON = re.compile(
    r"^[0-9A-F]+:error:[0-9A-F]+:digital envelope routines:[^:]*:provider signature failure:"
)
KEM_SIZE_REASON = "Public Key operation error"

_HEX_RUN = re.compile(rb"(?:[0-9A-Fa-f][\s:]*){32,}")
_B64_RUN = re.compile(rb"[A-Za-z0-9+/_\-\s]{24,}")


# --- classifiers -----------------------------------------------------------

def _lines(text: str) -> list[str]:
    return [line.strip() for line in text.splitlines() if line.strip()]


def classify_verify(returncode: int, stdout: str, stderr: str) -> str:
    """accept | crypto_reject | operational_error, from the whole output.

    A line that is not the verdict or the provider's signature-failure reason
    (missing file, unreadable key, bad option) makes it an operational error.
    """
    out, err = _lines(stdout), _lines(stderr)
    if returncode == 0 and out == [ACCEPT] and not err:
        return "accept"
    if returncode == 1 and out == [REJECT] and err \
            and all(SIGNATURE_REASON.match(line) for line in err):
        return "crypto_reject"
    return "operational_error"


def classify_wrong_size(returncode: int, stdout: str, stderr: str,
                        secret: bytes, control_ok: bool) -> str:
    """size_reject | accepted | control_failed | operational_error.

    pkeyutl prints one generic line when the KEM operation itself refuses its
    input; file, key and option errors print other lines. The control repeats
    the same command, key and paths with the right size and must succeed, so
    the size is the only difference left.
    """
    if returncode == 0 or secret:
        return "accepted"
    if returncode != 1 or _lines(stdout) or _lines(stderr) != [KEM_SIZE_REASON]:
        return "operational_error"
    return "size_reject" if control_ok else "control_failed"


# --- private material ------------------------------------------------------

def _der_items(data: bytes):
    """Yield (tag, content) of consecutive DER items; stop at malformed input."""
    offset = 0
    while offset + 2 <= len(data):
        tag, first = data[offset], data[offset + 1]
        offset += 2
        length = first
        if first & 0x80:
            count = first & 0x7F
            if not 1 <= count <= 4 or offset + count > len(data):
                return
            length = int.from_bytes(data[offset:offset + count], "big")
            offset += count
        if offset + length > len(data):
            return
        yield tag, data[offset:offset + length]
        offset += length


def octet_strings(der: bytes) -> list[bytes]:
    """Every OCTET STRING, also those nested in another OCTET STRING."""
    found: list[bytes] = []
    for tag, content in _der_items(der):
        if tag == 0x04:
            found.append(content)
        if tag in (0x04, 0x30):
            found.extend(octet_strings(content))
    return found


def pem_private_parts(pem: bytes) -> list[bytes]:
    """Seed and expanded key carried by an unencrypted PKCS#8 PEM file."""
    body = b"".join(line for line in pem.splitlines() if not line.startswith(b"-----"))
    parts = [part for part in octet_strings(base64.b64decode(body, validate=True)) if len(part) >= WINDOW]
    if not parts:
        raise RuntimeError("no private component found in the PEM file")
    return parts


def _slices(data: bytes):
    return (data[i:i + WINDOW] for i in range(len(data) - WINDOW + 1))


def _views(data: bytes):
    """The bytes as they are and as decoded from hex and base64 runs."""
    yield "raw", data
    flat = data.replace(b"\\n", b"\n").replace(b"\\r", b"\r")
    for run in _HEX_RUN.findall(flat):
        digits = re.sub(rb"[\s:]", b"", run)
        for start in (0, 1):
            part = digits[start:]
            yield "hex", bytes.fromhex(part[:len(part) // 2 * 2].decode())
    for run in _B64_RUN.findall(flat):
        chars = re.sub(rb"\s", b"", run).translate(bytes.maketrans(b"-_", b"+/"))
        # Fill both ends instead of cutting them: a run may start or stop in
        # the middle of a 4-character group and still carry whole bytes there.
        for lead in range(4):
            padded = b"A" * lead + chars
            yield "base64", base64.b64decode(padded + b"A" * (-len(padded) % 4))


class SecretVault:
    """Knows the private material of the run and looks for pieces of it.

    Material is cut in aligned 16-byte windows and files are read at every
    offset, so a contiguous fragment of 31 bytes or more is found, raw, in hex
    or in base64 (standard or URL alphabet, padded or not, wrapped or cut).
    A smaller fragment may be missed. Windows that are also public (rho in ML-DSA, ek in ML-KEM,
    PK.seed and PK.root in SLH-DSA) are left out. Compression, encryption or
    another encoding of the material is not covered.
    """

    def __init__(self) -> None:
        self._windows: set[bytes] = set()
        self._public: set[bytes] = set()

    def add(self, blob: bytes) -> None:
        if len(blob) < WINDOW:
            raise RuntimeError("private value too short to be tracked")
        self._windows.update(blob[i:i + WINDOW] for i in range(0, len(blob) - WINDOW + 1, WINDOW))
        self._windows.add(blob[-WINDOW:])  # the tail, when the size is not a multiple

    def add_public(self, blob: bytes) -> None:
        self._public.update(_slices(blob))

    def add_pem(self, pem: bytes) -> None:
        for part in pem_private_parts(pem):
            self.add(part)

    @property
    def tracked(self) -> int:
        return len(self._windows - self._public)

    def find(self, data: bytes) -> set[str]:
        """Encodings in which private material appears in data."""
        wanted = self._windows - self._public
        found = {"pem-header"} if b"PRIVATE KEY" in data else set()
        for encoding, view in _views(data):
            if encoding not in found and any(piece in wanted for piece in _slices(view)):
                found.add(encoding)
        return found

    def scan(self, root: Path) -> list[dict]:
        return [
            {"path": str(path.relative_to(root)), "encoding": encoding}
            for path in sorted(root.rglob("*")) if path.is_file()
            for encoding in sorted(self.find(path.read_bytes()))
        ]


def unexpected_files(root: Path, expected: set[str]) -> dict:
    """Difference between what is in root and the exact list allowed there."""
    present = {str(path.relative_to(root)) for path in root.rglob("*") if path.is_symlink() or not path.is_dir()}
    links = sorted(str(path.relative_to(root)) for path in root.rglob("*") if path.is_symlink())
    return {"missing": sorted(expected - present), "extra": sorted(present - expected), "links": links}
