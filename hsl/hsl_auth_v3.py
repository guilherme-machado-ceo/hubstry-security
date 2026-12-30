"""
HSL Auth v3 (ML-KEM-768 + X25519, ML-DSA-65) — experimental handshake
=====================================================================

Status: experimental research protocol. Not reviewed, not formally
verified, not validated, not for production use. HSL Auth v1
(``hsl/hsl_auth_v1.py``) and v2 (``hsl/hsl_auth_v2.py``) are kept unchanged
as records. v2 authenticates but establishes no key; v3 does both.

Security basis
--------------
- Authentication: **ML-DSA-65** signatures (FIPS 204) of both parties over
  a canonical transcript of every public value of the exchange, produced
  and verified through ``PQCProvider``.
- Key establishment: **ML-KEM-768** (FIPS 203), through
  ``PQCProvider.generate_kem_keypair`` / ``encapsulate`` / ``decapsulate``,
  combined with **X25519** (RFC 7748, ``cryptography`` package). Both key
  pairs are generated anew for every session.
- Key schedule: ``PQCProvider.derive_session_key`` (HKDF-SHA-256), with
  ``ikm = ss_ML-KEM || ss_X25519`` (ML-KEM first), ``salt = SHA-256`` of
  the canonical key transcript and one call per direction.

The harmonic parameters (``f0``, ``base``) and phase slots are public
protocol context: they are signed and enter the KDF ``info`` as a label.
They are never secret and never part of the input keying material.

Protocol (3 messages)
---------------------
    1. Challenge  A -> B : alg_A, kex_A, id_A, slot_A, nonce_A, t_A,
                           ek_A (ML-KEM-768), X_A (X25519)
    2. Response   B -> A : alg_B, kex_B, id_B, slot_B, nonce_A, nonce_B,
                           ct (ML-KEM-768), X_B (X25519),
                           sig_B = Sign(sk_B, M("HSL-v3/response", T))
    3. Verify     A -> B : nonce_B,
                           sig_A = Sign(sk_A, M("HSL-v3/verify", T || lp(sig_B)))

``T`` is the length-prefixed transcript of the protocol identifier, the
provider's ``protocol_version`` and KDF identifier, f0, base, every field
of messages 1 and 2 and the SHA-256 fingerprints of both ML-DSA-65 public
keys. ``M(label, X)`` is the provider's canonical transcript with the label
in ``hale_context_label`` and ``X`` in ``nonce``.

    K     = M("HSL-v3/key", lp(T) || lp(sig_B) || lp(sig_A))
    k_i2r = derive_session_key(ss_ML-KEM || ss_X25519, K, "HSL-v3/k_i2r", hale)
    k_r2i = derive_session_key(ss_ML-KEM || ss_X25519, K, "HSL-v3/k_r2i", hale)

Each side releases the two keys only after it has verified the other
side's signature: the initiator in ``finish`` (after sig_B), the responder
in ``complete`` (after sig_A). ``Session.transcript_hash`` is SHA-256(K),
a public value equal on both sides.

Assumptions and limitations (normative; see the spec, section 12)
-----------------------------------------------------------------
- Peer ML-DSA-65 public keys are authentic and distributed out of band.
- No explicit key confirmation: no message is authenticated under the
  derived keys. Agreement follows from the signatures over all public
  values; a divergence would only show at first use of the keys.
- Message 1 is not authenticated. The responder runs X25519, ML-KEM
  encapsulation and one ML-DSA-65 signature, and stores secret material,
  before the initiator is authenticated.
- Ephemeral secrets stay in process memory until the session completes or
  expires; Python gives no guarantee of memory erasure. Forward secrecy is
  a design goal, not a validated property.
- The initiator holds keys after ``finish``, before the responder has
  verified message 3.
- A well-formed but degenerate ML-KEM public key is not detected by the
  FIPS 203 input check.
- No claim is made about quantum resistance of the protocol, equivalence
  with TLS 1.3 or suitability for any deployment.

Spec: docs/specs/hsl-auth-v3-spec.md

Author: Hubstry Deep Tech (guilhermemachado.ceo@hubstry.dev)
License: CC BY-NC-SA 4.0
"""

from __future__ import annotations

import hashlib
import hmac
import math
import numbers
import secrets
import struct
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterable, Mapping, Optional

from cryptography.hazmat.primitives.asymmetric.x25519 import (
    X25519PrivateKey,
    X25519PublicKey,
)

try:
    import pqc_provider as _pqc  # type: ignore
except ImportError:  # post-quantum/ is not a package (hyphenated name)
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "post-quantum"))
    import pqc_provider as _pqc  # type: ignore  # noqa: E402

PQCProvider = _pqc.PQCProvider

PROTOCOL_ID = b"HSL-v3"
PROTOCOL_VERSION = 3
# Value of the provider transcript's ``protocol_version`` field. Distinct
# from the v2 value and from the provider's own version string, so a
# signature made for v3 is never valid for another use of the same key.
TRANSCRIPT_PROTOCOL_VERSION = "hsl-auth-v3"

MSG_CHALLENGE = 1
MSG_RESPONSE = 2
MSG_VERIFY = 3

LABEL_RESPONSE = "HSL-v3/response"
LABEL_VERIFY = "HSL-v3/verify"
LABEL_KEY = "HSL-v3/key"
PURPOSE_I2R = "HSL-v3/k_i2r"
PURPOSE_R2I = "HSL-v3/k_r2i"
HALE_CONTEXT_PREFIX = "HSL-v3/hale"

# Wire code of the signature algorithm. Only ML-DSA-65 is accepted.
SIG_ALG_ML_DSA_65 = 1
SIG_ALGORITHMS = {SIG_ALG_ML_DSA_65: "ML-DSA-65"}
REQUIRED_SIG_ALGORITHM = "ML-DSA-65"

# Wire code of the key-establishment suite. Only ML-KEM-768 + X25519.
KEX_ML_KEM_768_X25519 = 1
KEX_SUITES = {KEX_ML_KEM_768_X25519: "ML-KEM-768+X25519"}
REQUIRED_KEX_SUITE = "ML-KEM-768+X25519"
REQUIRED_KEM_ALGORITHM = "ML-KEM-768"
# Only KDF accepted. Fixed here, not read from the provider's default, so a
# provider declaring anything else is refused when the engine is created.
REQUIRED_KDF_ALGORITHM = "HKDF-SHA-256"

ROLE_INITIATOR = "initiator"
ROLE_RESPONDER = "responder"

_ML_DSA_65_SIZES = _pqc.ALGORITHM_REGISTRY[REQUIRED_SIG_ALGORITHM].sizes
PUBLIC_KEY_LEN = _ML_DSA_65_SIZES["public_key"]  # 1952
SECRET_KEY_LEN = _ML_DSA_65_SIZES["secret_key"]  # 4032
SIGNATURE_LEN = _ML_DSA_65_SIZES["signature"]  # 3309

_ML_KEM_768_SIZES = _pqc.ALGORITHM_REGISTRY[REQUIRED_KEM_ALGORITHM].sizes
KEM_PUBLIC_KEY_LEN = _ML_KEM_768_SIZES["public_key"]  # 1184
KEM_SECRET_KEY_LEN = _ML_KEM_768_SIZES["secret_key"]  # 2400
KEM_CIPHERTEXT_LEN = _ML_KEM_768_SIZES["ciphertext"]  # 1088
KEM_SHARED_SECRET_LEN = _ML_KEM_768_SIZES["shared_secret"]  # 32

X25519_KEY_LEN = 32
X25519_SHARED_SECRET_LEN = 32
SESSION_KEY_LEN = 32
TRANSCRIPT_HASH_LEN = 32

NONCE_LEN = 32
MAX_ID_LEN = 255

_ML_KEM_Q = 3329
_ML_KEM_SEED_LEN = 32

_X25519_P = 2**255 - 19
# u-coordinates (mod p) of the points of low order on Curve25519 and its
# twist. The comparison is made after clearing bit 255 and reducing mod p,
# as X25519 does (RFC 7748, section 5), so non-canonical encodings of the
# same points (p, p + 1, or bit 255 set) are covered.
_X25519_LOW_ORDER_U = frozenset({
    0,
    1,
    int.from_bytes(bytes.fromhex(
        "e0eb7a7c3b41b8ae1656e3faf19fc46ada098deb9c32b1fd866205165f49b800"), "little"),
    int.from_bytes(bytes.fromhex(
        "5f9c95bca3508c24b1d0b1559c83ef5b04445cc4581c8e86d8224eddd09f1157"), "little"),
    _X25519_P - 1,
})


class HSLAuthError(Exception):
    """Raised when a message is malformed or fails authentication checks."""


class HSLCapacityError(HSLAuthError):
    """A configured state limit prevents a new admission."""


def harmonic_phase_slot(node_id: str, base: int) -> int:
    """Harmonic phase slot of a node: sha256(node_id) mod base (as in v0-v2)."""
    digest = hashlib.sha256(node_id.encode("utf-8")).digest()
    return int.from_bytes(digest, "big") % base


def key_fingerprint(public_key: bytes) -> bytes:
    """SHA-256 of an ML-DSA-65 public key; bound into the transcript."""
    return hashlib.sha256(public_key).digest()


# ---------------------------------------------------------------------------
# Canonical encoding helpers
# ---------------------------------------------------------------------------


def _lp(data: bytes) -> bytes:
    """Length-prefixed field (u32 big-endian length), same as provider ``lp``."""
    return _pqc.lp(data)


def _encode_id(node_id: str) -> bytes:
    if not isinstance(node_id, str):
        raise HSLAuthError("node identifier must be a string")
    raw = node_id.encode("utf-8")
    if not 1 <= len(raw) <= MAX_ID_LEN:
        raise HSLAuthError("node identifier must be 1..255 bytes in UTF-8")
    return raw


class _Reader:
    """Bounds-checked reader; rejects truncated input and trailing bytes."""

    def __init__(self, data: bytes) -> None:
        if not isinstance(data, (bytes, bytearray)):
            raise HSLAuthError("message must be bytes")
        self._data = bytes(data)
        self._pos = 0

    def take(self, n: int) -> bytes:
        if n < 0 or self._pos + n > len(self._data):
            raise HSLAuthError("truncated message")
        chunk = self._data[self._pos : self._pos + n]
        self._pos += n
        return chunk

    def u8(self) -> int:
        return self.take(1)[0]

    def u16(self) -> int:
        return struct.unpack(">H", self.take(2))[0]

    def u64(self) -> int:
        return struct.unpack(">Q", self.take(8))[0]

    def node_id(self) -> str:
        length = self.u8()
        if length == 0:
            raise HSLAuthError("empty node identifier")
        try:
            return self.take(length).decode("utf-8")
        except UnicodeDecodeError as exc:
            raise HSLAuthError("node identifier is not valid UTF-8") from exc

    def sig_alg(self) -> int:
        code = self.u8()
        _check_sig_alg(code)
        return code

    def kex(self) -> int:
        code = self.u8()
        _check_kex(code)
        return code

    def header(self, expected_type: int) -> None:
        if self.u8() != PROTOCOL_VERSION:
            raise HSLAuthError("unsupported protocol version")
        if self.u8() != expected_type:
            raise HSLAuthError("unexpected message type")

    def finish(self) -> None:
        if self._pos != len(self._data):
            raise HSLAuthError("trailing bytes after message")


def _check_sig_alg(code: int) -> None:
    if SIG_ALGORITHMS.get(code) != REQUIRED_SIG_ALGORITHM:
        raise HSLAuthError("unsupported signature algorithm (only ML-DSA-65)")


def _check_kex(code: int) -> None:
    if KEX_SUITES.get(code) != REQUIRED_KEX_SUITE:
        raise HSLAuthError("unsupported key-establishment suite (only ML-KEM-768+X25519)")


def _header(msg_type: int) -> bytes:
    return bytes([PROTOCOL_VERSION, msg_type])


def _id_field(node_id: str) -> bytes:
    raw = _encode_id(node_id)
    return bytes([len(raw)]) + raw


def _check_len(name: str, value: bytes, expected: int) -> None:
    if not isinstance(value, (bytes, bytearray)) or len(value) != expected:
        raise HSLAuthError(f"{name} must be {expected} bytes")


# ---------------------------------------------------------------------------
# Validation of received public keys
# ---------------------------------------------------------------------------


def _check_kem_public_key(public_key: bytes) -> None:
    """FIPS 203 section 7.2 input check for an ML-KEM-768 encapsulation key.

    Type check (length) and modulus check: every 12-bit coefficient of the
    encoded vector must be below q = 3329, i.e. the encoding is canonical.
    This rejects malformed keys; it cannot detect a well-formed key chosen
    badly by its owner.
    """
    _check_len("ML-KEM-768 public key", public_key, KEM_PUBLIC_KEY_LEN)
    encoded = bytes(public_key)[: KEM_PUBLIC_KEY_LEN - _ML_KEM_SEED_LEN]
    for i in range(0, len(encoded), 3):
        b0, b1, b2 = encoded[i], encoded[i + 1], encoded[i + 2]
        if (b0 | ((b1 & 0x0F) << 8)) >= _ML_KEM_Q or ((b1 >> 4) | (b2 << 4)) >= _ML_KEM_Q:
            raise HSLAuthError("ML-KEM-768 public key is not a canonical encoding")


def _check_x25519_public_key(public_key: bytes) -> None:
    """Reject the null X25519 public key and every point of low order."""
    _check_len("X25519 public key", public_key, X25519_KEY_LEN)
    u = (int.from_bytes(bytes(public_key), "little") & ((1 << 255) - 1)) % _X25519_P
    if u in _X25519_LOW_ORDER_U:
        raise HSLAuthError("X25519 public key is null or of low order")


# ---------------------------------------------------------------------------
# Messages
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Challenge:
    """Message 1 (A -> B). Carries the initiator's ephemeral public keys."""

    initiator_id: str
    phase_slot: int
    nonce_a: bytes
    timestamp: int
    kem_public_key: bytes = field(repr=False)
    x25519_public: bytes = field(repr=False)
    sig_alg: int = SIG_ALG_ML_DSA_65
    kex: int = KEX_ML_KEM_768_X25519

    def to_bytes(self) -> bytes:
        _check_len("nonce_a", self.nonce_a, NONCE_LEN)
        _check_len("ML-KEM-768 public key", self.kem_public_key, KEM_PUBLIC_KEY_LEN)
        _check_len("X25519 public key", self.x25519_public, X25519_KEY_LEN)
        return (
            _header(MSG_CHALLENGE)
            + bytes([self.sig_alg, self.kex])
            + _id_field(self.initiator_id)
            + struct.pack(">H", self.phase_slot)
            + self.nonce_a
            + struct.pack(">Q", self.timestamp)
            + self.kem_public_key
            + self.x25519_public
        )

    @classmethod
    def from_bytes(cls, data: bytes) -> "Challenge":
        r = _Reader(data)
        r.header(MSG_CHALLENGE)
        sig_alg = r.sig_alg()
        kex = r.kex()
        msg = cls(
            initiator_id=r.node_id(),
            phase_slot=r.u16(),
            nonce_a=r.take(NONCE_LEN),
            timestamp=r.u64(),
            kem_public_key=r.take(KEM_PUBLIC_KEY_LEN),
            x25519_public=r.take(X25519_KEY_LEN),
            sig_alg=sig_alg,
            kex=kex,
        )
        r.finish()
        return msg


@dataclass(frozen=True)
class Response:
    """Message 2 (B -> A). Carries the ciphertext and the responder's X25519 key."""

    responder_id: str
    phase_slot: int
    nonce_a: bytes
    nonce_b: bytes
    kem_ciphertext: bytes = field(repr=False)
    x25519_public: bytes = field(repr=False)
    signature: bytes = field(repr=False)
    sig_alg: int = SIG_ALG_ML_DSA_65
    kex: int = KEX_ML_KEM_768_X25519

    def to_bytes(self) -> bytes:
        _check_len("nonce_a", self.nonce_a, NONCE_LEN)
        _check_len("nonce_b", self.nonce_b, NONCE_LEN)
        _check_len("ML-KEM-768 ciphertext", self.kem_ciphertext, KEM_CIPHERTEXT_LEN)
        _check_len("X25519 public key", self.x25519_public, X25519_KEY_LEN)
        _check_len("signature", self.signature, SIGNATURE_LEN)
        return (
            _header(MSG_RESPONSE)
            + bytes([self.sig_alg, self.kex])
            + _id_field(self.responder_id)
            + struct.pack(">H", self.phase_slot)
            + self.nonce_a
            + self.nonce_b
            + self.kem_ciphertext
            + self.x25519_public
            + self.signature
        )

    @classmethod
    def from_bytes(cls, data: bytes) -> "Response":
        r = _Reader(data)
        r.header(MSG_RESPONSE)
        sig_alg = r.sig_alg()
        kex = r.kex()
        msg = cls(
            responder_id=r.node_id(),
            phase_slot=r.u16(),
            nonce_a=r.take(NONCE_LEN),
            nonce_b=r.take(NONCE_LEN),
            kem_ciphertext=r.take(KEM_CIPHERTEXT_LEN),
            x25519_public=r.take(X25519_KEY_LEN),
            signature=r.take(SIGNATURE_LEN),
            sig_alg=sig_alg,
            kex=kex,
        )
        r.finish()
        return msg


@dataclass(frozen=True)
class Verify:
    """Message 3 (A -> B). Carries no authentication flag."""

    nonce_b: bytes
    signature: bytes = field(repr=False)

    def to_bytes(self) -> bytes:
        _check_len("nonce_b", self.nonce_b, NONCE_LEN)
        _check_len("signature", self.signature, SIGNATURE_LEN)
        return _header(MSG_VERIFY) + self.nonce_b + self.signature

    @classmethod
    def from_bytes(cls, data: bytes) -> "Verify":
        r = _Reader(data)
        r.header(MSG_VERIFY)
        msg = cls(nonce_b=r.take(NONCE_LEN), signature=r.take(SIGNATURE_LEN))
        r.finish()
        return msg


@dataclass(frozen=True)
class Session:
    """Local result of a completed handshake. Never serialized.

    ``role`` is ``"initiator"`` or ``"responder"`` and ``peer_id`` is the
    authenticated identifier of the other side. ``k_i2r`` and ``k_r2i`` are
    the 32-byte secret keys for the initiator-to-responder and
    responder-to-initiator directions. ``tx_key`` and ``rx_key`` are
    read-only views of the same two keys from this side's point of view:
    the initiator sends with ``k_i2r`` and receives with ``k_r2i``; the
    responder does the opposite. They add no key and change no derivation.
    ``transcript_hash`` is SHA-256 of the canonical key transcript (label
    ``HSL-v3/key``): a public value, equal on both sides, and the HKDF salt
    of the final key derivation. It is not a key.
    """

    peer_id: str
    role: str
    k_i2r: bytes = field(repr=False)
    k_r2i: bytes = field(repr=False)
    transcript_hash: bytes

    @property
    def tx_key(self) -> bytes:
        """Key this side sends with: ``k_i2r`` (initiator) or ``k_r2i`` (responder)."""
        return self._directional_key(sending=True)

    @property
    def rx_key(self) -> bytes:
        """Key this side receives with: ``k_r2i`` (initiator) or ``k_i2r`` (responder)."""
        return self._directional_key(sending=False)

    def _directional_key(self, sending: bool) -> bytes:
        if self.role == ROLE_INITIATOR:
            return self.k_i2r if sending else self.k_r2i
        if self.role == ROLE_RESPONDER:
            return self.k_r2i if sending else self.k_i2r
        raise HSLAuthError("unknown session role")  # never pick a key by default

    def __repr__(self) -> str:
        return (
            f"Session(peer_id={self.peer_id!r}, role={self.role!r}, "
            f"transcript_hash={self.transcript_hash.hex()})"
        )


# ---------------------------------------------------------------------------
# Configuration and transcript
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class HSLAuthV3Capacity:
    """Maximum physical entry counts for one engine (same policy as v2)."""

    pending_initiator: int = 128
    pending_initiator_per_peer: int = 16
    pending_responder: int = 128
    pending_responder_per_peer: int = 16
    seen: int = 512
    seen_per_peer: int = 64

    def __post_init__(self) -> None:
        limits = (
            ("pending_initiator", self.pending_initiator, self.pending_initiator_per_peer),
            ("pending_responder", self.pending_responder, self.pending_responder_per_peer),
            ("seen", self.seen, self.seen_per_peer),
        )
        for name, total, per_peer in limits:
            _check_positive_integer(name, total)
            _check_positive_integer(f"{name}_per_peer", per_peer)
            if per_peer > total:
                raise HSLAuthError(f"{name}_per_peer must not exceed {name}")
        if self.seen < self.pending_responder:
            raise HSLAuthError("seen must be at least pending_responder")
        if self.seen_per_peer < self.pending_responder_per_peer:
            raise HSLAuthError("seen_per_peer must be at least pending_responder_per_peer")


@dataclass(frozen=True)
class HSLAuthV3Occupancy:
    """Physical entry counts, including any entries awaiting expiration."""

    pending_initiator: int
    pending_responder: int
    seen: int
    capacity: HSLAuthV3Capacity


@dataclass(frozen=True)
class HSLAuthV3Config:
    """Protocol context. f0 and base are public parameters, not secrets.

    f0 finite and positive; base an integer in 1..65535; timestamp_window
    finite and positive (seconds).
    """

    f0: float = 440.0
    base: int = 12
    timestamp_window: int = 60
    capacity: HSLAuthV3Capacity = field(default_factory=HSLAuthV3Capacity, kw_only=True)

    def __post_init__(self) -> None:
        _check_positive_real("f0", self.f0)
        if (
            isinstance(self.base, bool)
            or not isinstance(self.base, numbers.Integral)
            or not 1 <= self.base <= 0xFFFF
        ):
            raise HSLAuthError("base must be an integer in 1..65535")
        _check_positive_real("timestamp_window", self.timestamp_window)
        if not isinstance(self.capacity, HSLAuthV3Capacity):
            raise HSLAuthError("capacity must be an HSLAuthV3Capacity")


def _check_positive_integer(name: str, value: object) -> None:
    if isinstance(value, bool) or not isinstance(value, numbers.Integral) or value <= 0:
        raise HSLAuthError(f"{name} must be a positive integer")


def _check_positive_real(name: str, value: object) -> None:
    if isinstance(value, bool) or not isinstance(value, numbers.Real):
        raise HSLAuthError(f"{name} must be a real number")
    try:
        as_float = float(value)
    except (OverflowError, ValueError) as exc:
        raise HSLAuthError(f"{name} must be finite") from exc
    if not math.isfinite(as_float) or as_float <= 0:
        raise HSLAuthError(f"{name} must be finite and positive")


# Ordered transcript fields (spec section 6.3). Exposed for tests.
TRANSCRIPT_FIELDS = (
    "protocol_id",
    "provider_protocol_version",
    "kdf_algorithm_id",
    "f0",
    "base",
    "initiator_id",
    "initiator_sig_alg",
    "initiator_kex",
    "initiator_key_fp",
    "initiator_slot",
    "nonce_a",
    "timestamp",
    "initiator_kem_public_key",
    "initiator_x25519_public",
    "responder_id",
    "responder_sig_alg",
    "responder_kex",
    "responder_key_fp",
    "responder_slot",
    "nonce_b",
    "kem_ciphertext",
    "responder_x25519_public",
)


def transcript_fields(
    *,
    config: HSLAuthV3Config,
    provider_protocol_version: str,
    kdf_algorithm_id: str,
    challenge: Challenge,
    responder_id: str,
    responder_sig_alg: int,
    responder_kex: int,
    responder_slot: int,
    nonce_b: bytes,
    kem_ciphertext: bytes,
    responder_x25519_public: bytes,
    initiator_public_key: bytes,
    responder_public_key: bytes,
) -> dict[str, bytes]:
    """Encoded value of every transcript field, keyed by TRANSCRIPT_FIELDS.

    ``provider_protocol_version`` and ``kdf_algorithm_id`` are the values
    that ``PQCProvider.derive_session_key`` places in the HKDF ``info``.
    Signing them makes two nodes with differently configured providers
    fail at signature verification instead of deriving different keys.
    """
    return {
        "protocol_id": PROTOCOL_ID,
        "provider_protocol_version": str(provider_protocol_version).encode("utf-8"),
        "kdf_algorithm_id": str(kdf_algorithm_id).encode("utf-8"),
        "f0": struct.pack(">d", float(config.f0)),
        "base": struct.pack(">H", config.base),
        "initiator_id": _encode_id(challenge.initiator_id),
        "initiator_sig_alg": bytes([challenge.sig_alg]),
        "initiator_kex": bytes([challenge.kex]),
        "initiator_key_fp": key_fingerprint(initiator_public_key),
        "initiator_slot": struct.pack(">H", challenge.phase_slot),
        "nonce_a": bytes(challenge.nonce_a),
        "timestamp": struct.pack(">Q", challenge.timestamp),
        "initiator_kem_public_key": bytes(challenge.kem_public_key),
        "initiator_x25519_public": bytes(challenge.x25519_public),
        "responder_id": _encode_id(responder_id),
        "responder_sig_alg": bytes([responder_sig_alg]),
        "responder_kex": bytes([responder_kex]),
        "responder_key_fp": key_fingerprint(responder_public_key),
        "responder_slot": struct.pack(">H", responder_slot),
        "nonce_b": bytes(nonce_b),
        "kem_ciphertext": bytes(kem_ciphertext),
        "responder_x25519_public": bytes(responder_x25519_public),
    }


def encode_transcript(fields: Mapping[str, bytes]) -> bytes:
    """T = lp(field_1) || ... || lp(field_n), in TRANSCRIPT_FIELDS order."""
    return b"".join(_lp(fields[name]) for name in TRANSCRIPT_FIELDS)


def signed_message(
    label: str,
    body: bytes,
    *,
    kdf_algorithm_id: str,
    kem_public_key: bytes,
    kem_ciphertext: bytes,
) -> bytes:
    """M(label, body): the provider's canonical transcript around ``body``.

    The label goes in ``hale_context_label`` and the HSL body in ``nonce``
    (the last, length-prefixed field of the frozen G3 layout). The KEM
    fields carry the session's ML-KEM-768 public key and ciphertext, which
    are also part of ``T``.
    """
    return _pqc.canonical_transcript(
        kem_algorithm_id=REQUIRED_KEM_ALGORITHM,
        sig_algorithm_id=REQUIRED_SIG_ALGORITHM,
        kdf_algorithm_id=kdf_algorithm_id,
        hale_context_label=label,
        kem_public_key=bytes(kem_public_key),
        kem_ciphertext=bytes(kem_ciphertext),
        nonce=body,
        protocol_version=TRANSCRIPT_PROTOCOL_VERSION,
    )


def key_transcript(
    transcript: bytes,
    sig_b: bytes,
    sig_a: bytes,
    *,
    kdf_algorithm_id: str,
    kem_public_key: bytes,
    kem_ciphertext: bytes,
) -> bytes:
    """K = M("HSL-v3/key", lp(T) || lp(sig_B) || lp(sig_A)).

    Canonical transcript of the final key derivation. Its SHA-256 is the
    HKDF salt and the value exposed as ``Session.transcript_hash``.
    """
    return signed_message(
        LABEL_KEY,
        _lp(transcript) + _lp(sig_b) + _lp(sig_a),
        kdf_algorithm_id=kdf_algorithm_id,
        kem_public_key=kem_public_key,
        kem_ciphertext=kem_ciphertext,
    )


def hale_context_label(config: HSLAuthV3Config, initiator_slot: int, responder_slot: int) -> str:
    """Public HALE context label for the KDF ``info`` field.

    Encodes f0, base and both phase slots. All four values are public and
    also part of the signed transcript; none is keying material.
    """
    raw = struct.pack(">dHHH", float(config.f0), config.base, initiator_slot, responder_slot)
    return f"{HALE_CONTEXT_PREFIX}:{raw.hex()}"


def _check_provider(provider: object) -> None:
    if not isinstance(provider, PQCProvider):
        raise HSLAuthError("provider must be a PQCProvider")
    if provider.sig_entry.identifier != REQUIRED_SIG_ALGORITHM:
        raise HSLAuthError(
            f"HSL Auth v3 requires {REQUIRED_SIG_ALGORITHM}, "
            f"provider uses {provider.sig_entry.identifier}"
        )
    if provider.kem_entry.identifier != REQUIRED_KEM_ALGORITHM:
        raise HSLAuthError(
            f"HSL Auth v3 requires {REQUIRED_KEM_ALGORITHM}, "
            f"provider uses {provider.kem_entry.identifier}"
        )
    if provider.kdf != REQUIRED_KDF_ALGORITHM:
        raise HSLAuthError(
            f"HSL Auth v3 requires {REQUIRED_KDF_ALGORITHM}, "
            f"provider declares {provider.kdf!r}"
        )


def _require_capacity(
    resource: str, limits: tuple[int, int], size: int, matching_peers: Iterable[bool],
) -> None:
    global_limit, peer_limit = limits
    if size >= global_limit:
        raise HSLCapacityError(f"{resource} capacity exhausted (global)")
    if sum(matching_peers) >= peer_limit:
        raise HSLCapacityError(f"{resource} capacity exhausted (per identity)")


@dataclass(frozen=True)
class _PendingInitiator:
    """Initiator state between messages 1 and 2. Holds ephemeral secrets."""

    challenge: Challenge
    expected_peer: str
    created: float
    kem_secret_key: bytes = field(repr=False)
    x25519_private: X25519PrivateKey = field(repr=False)


@dataclass(frozen=True)
class _PendingResponder:
    """Responder state between messages 2 and 3. Holds the shared secrets."""

    transcript: bytes
    sig_b: bytes
    created: float
    initiator_id: str
    kem_public_key: bytes
    kem_ciphertext: bytes
    hale_label: str
    ikm: bytes = field(repr=False)


# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------


class HSLAuthV3Engine:
    """
    HSL Auth v3 engine for one node.

    Args:
        node_id: Public identifier of this node (1..255 bytes UTF-8).
        signing_key: This node's ML-DSA-65 key pair (``pqc_provider.Keypair``).
        peer_keys: Mapping peer identifier -> ML-DSA-65 public key, obtained
            out of band. Mandatory: a peer outside this mapping is rejected.
        provider: ``PQCProvider`` configured with ML-KEM-768, ML-DSA-65 and
            HKDF-SHA-256 (default: a new one). Any other algorithm or KDF is
            refused here. The check runs once, at construction; a later
            change of the provider is caught by the signed transcript.
        config: Public protocol context (f0, base, timestamp window).
        clock: Time source in Unix seconds (injectable for tests).
    """

    def __init__(
        self,
        node_id: str,
        signing_key: "_pqc.Keypair",
        peer_keys: Mapping[str, bytes],
        provider: Optional["PQCProvider"] = None,
        config: Optional[HSLAuthV3Config] = None,
        clock: Callable[[], float] = time.time,
    ) -> None:
        _encode_id(node_id)
        provider = provider if provider is not None else PQCProvider()
        _check_provider(provider)
        _check_len("public key", getattr(signing_key, "public_key", None), PUBLIC_KEY_LEN)
        _check_len("secret key", getattr(signing_key, "secret_key", None), SECRET_KEY_LEN)
        keys: dict[str, bytes] = {}
        for peer_id, public_key in dict(peer_keys).items():
            _encode_id(peer_id)
            if peer_id == node_id:
                raise HSLAuthError("peer_keys must not contain the node itself")
            _check_len(f"public key of {peer_id!r}", public_key, PUBLIC_KEY_LEN)
            keys[peer_id] = bytes(public_key)
        self.node_id = node_id
        self._provider = provider
        self._public_key = bytes(signing_key.public_key)
        self._secret_key = bytes(signing_key.secret_key)
        self._peer_keys = keys
        self.config = config or HSLAuthV3Config()
        self._clock = clock
        self._pending_initiator: dict[bytes, _PendingInitiator] = {}
        self._pending_responder: dict[bytes, _PendingResponder] = {}
        self._seen: dict[tuple[str, bytes], float] = {}
        self._lock = threading.RLock()

    def __repr__(self) -> str:
        return f"HSLAuthV3Engine(node_id={self.node_id!r}, config={self.config!r})"

    # -- helpers ------------------------------------------------------------

    @property
    def public_key(self) -> bytes:
        return self._public_key

    @property
    def phase_slot(self) -> int:
        return harmonic_phase_slot(self.node_id, self.config.base)

    def occupancy(self) -> HSLAuthV3Occupancy:
        """Return counts and limits under the lock without expiring state."""
        with self._lock:
            return HSLAuthV3Occupancy(
                len(self._pending_initiator), len(self._pending_responder),
                len(self._seen), self.config.capacity,
            )

    def _require_initiator_capacity(self, peer_id: str) -> None:
        limits = self.config.capacity
        _require_capacity(
            "pending_initiator", (limits.pending_initiator, limits.pending_initiator_per_peer),
            len(self._pending_initiator),
            (p.expected_peer == peer_id for p in self._pending_initiator.values()),
        )

    def _require_responder_capacity(self, declared_id: str) -> None:
        limits = self.config.capacity
        _require_capacity(
            "pending_responder", (limits.pending_responder, limits.pending_responder_per_peer),
            len(self._pending_responder),
            (p.initiator_id == declared_id for p in self._pending_responder.values()),
        )
        _require_capacity(
            "seen", (limits.seen, limits.seen_per_peer), len(self._seen),
            (peer == declared_id for peer, _ in self._seen),
        )

    def _now(self) -> float:
        return float(self._clock())

    def _message(self, label: str, body: bytes, kem_public_key: bytes,
                 kem_ciphertext: bytes) -> bytes:
        return signed_message(
            label, body, kdf_algorithm_id=self._provider.kdf,
            kem_public_key=kem_public_key, kem_ciphertext=kem_ciphertext,
        )

    def _sign(self, label: str, body: bytes, kem_public_key: bytes,
              kem_ciphertext: bytes) -> bytes:
        signature = self._provider.sign_transcript(
            self._message(label, body, kem_public_key, kem_ciphertext), self._secret_key
        )
        _check_len("produced signature", signature, SIGNATURE_LEN)
        return signature

    def _verify(self, label: str, body: bytes, signature: bytes, public_key: bytes,
                kem_public_key: bytes, kem_ciphertext: bytes) -> bool:
        if len(signature) != SIGNATURE_LEN:
            return False
        try:
            return bool(
                self._provider.verify_transcript(
                    self._message(label, body, kem_public_key, kem_ciphertext),
                    signature, public_key,
                )
            )
        except Exception:  # backend errors are treated as verification failure
            return False

    def _transcript(
        self, challenge: Challenge, responder_id: str, responder_sig_alg: int,
        responder_kex: int, responder_slot: int, nonce_b: bytes, kem_ciphertext: bytes,
        responder_x25519_public: bytes, initiator_public_key: bytes,
        responder_public_key: bytes,
    ) -> bytes:
        return encode_transcript(
            transcript_fields(
                config=self.config,
                provider_protocol_version=self._provider.protocol_version,
                kdf_algorithm_id=self._provider.kdf,
                challenge=challenge,
                responder_id=responder_id,
                responder_sig_alg=responder_sig_alg,
                responder_kex=responder_kex,
                responder_slot=responder_slot,
                nonce_b=nonce_b,
                kem_ciphertext=kem_ciphertext,
                responder_x25519_public=responder_x25519_public,
                initiator_public_key=initiator_public_key,
                responder_public_key=responder_public_key,
            )
        )

    def _encapsulate(self, kem_public_key: bytes) -> tuple[bytes, bytes]:
        try:
            ciphertext, shared = self._provider.encapsulate(bytes(kem_public_key))
        except Exception as exc:  # the key came from an unauthenticated message
            raise HSLAuthError("ML-KEM encapsulation failed") from exc
        _check_len("produced ciphertext", ciphertext, KEM_CIPHERTEXT_LEN)
        _check_len("ML-KEM shared secret", shared, KEM_SHARED_SECRET_LEN)
        return bytes(ciphertext), bytes(shared)

    def _decapsulate(self, kem_ciphertext: bytes, kem_secret_key: bytes) -> bytes:
        try:
            shared = self._provider.decapsulate(bytes(kem_ciphertext), kem_secret_key)
        except Exception as exc:
            raise HSLAuthError("ML-KEM decapsulation failed") from exc
        _check_len("ML-KEM shared secret", shared, KEM_SHARED_SECRET_LEN)
        return bytes(shared)

    @staticmethod
    def _x25519(private_key: X25519PrivateKey, peer_public: bytes) -> bytes:
        """X25519 with an explicit all-zero output check (RFC 7748, 6.1)."""
        try:
            shared = private_key.exchange(X25519PublicKey.from_public_bytes(bytes(peer_public)))
        except Exception as exc:
            raise HSLAuthError("X25519 key agreement failed") from exc
        if len(shared) != X25519_SHARED_SECRET_LEN or hmac.compare_digest(
            shared, bytes(X25519_SHARED_SECRET_LEN)
        ):
            raise HSLAuthError("X25519 key agreement failed")
        return shared

    def _session(
        self, peer_id: str, role: str, ikm: bytes, transcript: bytes, sig_b: bytes,
        sig_a: bytes, kem_public_key: bytes, kem_ciphertext: bytes, hale_label: str,
    ) -> Session:
        """Final key derivation. Called only after the peer's signature verified."""
        key_material = key_transcript(
            transcript, sig_b, sig_a, kdf_algorithm_id=self._provider.kdf,
            kem_public_key=kem_public_key, kem_ciphertext=kem_ciphertext,
        )
        k_i2r = self._provider.derive_session_key(
            ikm, key_material, PURPOSE_I2R, hale_context_label=hale_label,
            length=SESSION_KEY_LEN,
        )
        k_r2i = self._provider.derive_session_key(
            ikm, key_material, PURPOSE_R2I, hale_context_label=hale_label,
            length=SESSION_KEY_LEN,
        )
        _check_len("k_i2r", k_i2r, SESSION_KEY_LEN)
        _check_len("k_r2i", k_r2i, SESSION_KEY_LEN)
        return Session(
            peer_id=peer_id,
            role=role,
            k_i2r=bytes(k_i2r),
            k_r2i=bytes(k_r2i),
            transcript_hash=_pqc.transcript_hash(key_material),
        )

    def _peer_key(self, peer_id: str, slot: int, sig_alg: int, kex: int) -> bytes:
        """Policy and consistency checks; returns the peer's public key."""
        if peer_id == self.node_id:
            raise HSLAuthError("peer identifier equals own identifier")
        _check_sig_alg(sig_alg)
        _check_kex(kex)
        key = self._peer_keys.get(peer_id)
        if key is None:
            raise HSLAuthError("peer has no registered public key")
        if slot != harmonic_phase_slot(peer_id, self.config.base):
            raise HSLAuthError("phase slot inconsistent with peer identifier")
        return key

    def _expire(self) -> None:
        now = self._now()
        window = self.config.timestamp_window
        self._seen = {k: exp for k, exp in self._seen.items() if exp >= now}
        self._pending_initiator = {
            k: v for k, v in self._pending_initiator.items() if now - v.created <= window
        }
        self._pending_responder = {
            k: v for k, v in self._pending_responder.items() if now - v.created <= window
        }

    # -- protocol -----------------------------------------------------------

    def initiate(self, peer_id: str) -> Challenge:
        """Step 1: create a challenge with fresh ephemeral keys for ``peer_id``."""
        with self._lock:
            _encode_id(peer_id)
            if peer_id == self.node_id:
                raise HSLAuthError("cannot initiate a handshake with itself")
            if peer_id not in self._peer_keys:
                raise HSLAuthError("peer has no registered public key")
            self._expire()
            self._require_initiator_capacity(peer_id)
            kem_keypair = self._provider.generate_kem_keypair()
            _check_len("ML-KEM-768 public key", kem_keypair.public_key, KEM_PUBLIC_KEY_LEN)
            _check_len("ML-KEM-768 secret key", kem_keypair.secret_key, KEM_SECRET_KEY_LEN)
            x25519_private = X25519PrivateKey.generate()
            challenge = Challenge(
                initiator_id=self.node_id,
                phase_slot=self.phase_slot,
                nonce_a=secrets.token_bytes(NONCE_LEN),
                timestamp=int(self._now()),
                kem_public_key=bytes(kem_keypair.public_key),
                x25519_public=x25519_private.public_key().public_bytes_raw(),
            )
            self._pending_initiator[challenge.nonce_a] = _PendingInitiator(
                challenge=challenge,
                expected_peer=peer_id,
                created=self._now(),
                kem_secret_key=bytes(kem_keypair.secret_key),
                x25519_private=x25519_private,
            )
            return challenge

    def respond(self, challenge: Challenge) -> Response:
        """Step 2: validate a challenge, establish the secrets, sign the response.

        Order: validation of message 1 (including both public keys), time
        window, replay, capacity; only then X25519, ML-KEM encapsulation
        and the signature. State is recorded only after all of them
        succeeded. No session key is derived here.
        """
        with self._lock:
            self._expire()
            _check_len("nonce_a", challenge.nonce_a, NONCE_LEN)
            initiator_key = self._peer_key(
                challenge.initiator_id, challenge.phase_slot, challenge.sig_alg, challenge.kex
            )
            _check_kem_public_key(challenge.kem_public_key)
            _check_x25519_public_key(challenge.x25519_public)
            now = self._now()
            if abs(now - challenge.timestamp) > self.config.timestamp_window:
                raise HSLAuthError("challenge timestamp outside window")
            # Message 1 is not authenticated, so the replay key covers the whole
            # encoded challenge (as in v2, R-01), and the entry is recorded only
            # after the response has been produced (R-02).
            key = (challenge.initiator_id, hashlib.sha256(challenge.to_bytes()).digest())
            if key in self._seen:
                raise HSLAuthError("replayed challenge")
            self._require_responder_capacity(challenge.initiator_id)

            x25519_private = X25519PrivateKey.generate()
            x25519_public = x25519_private.public_key().public_bytes_raw()
            ss_x25519 = self._x25519(x25519_private, challenge.x25519_public)
            kem_ciphertext, ss_kem = self._encapsulate(challenge.kem_public_key)
            nonce_b = secrets.token_bytes(NONCE_LEN)
            transcript = self._transcript(
                challenge, self.node_id, SIG_ALG_ML_DSA_65, KEX_ML_KEM_768_X25519,
                self.phase_slot, nonce_b, kem_ciphertext, x25519_public,
                initiator_key, self._public_key,
            )
            sig_b = self._sign(
                LABEL_RESPONSE, transcript, challenge.kem_public_key, kem_ciphertext
            )
            self._seen[key] = challenge.timestamp + self.config.timestamp_window
            self._pending_responder[nonce_b] = _PendingResponder(
                transcript=transcript,
                sig_b=sig_b,
                created=now,
                initiator_id=challenge.initiator_id,
                kem_public_key=bytes(challenge.kem_public_key),
                kem_ciphertext=kem_ciphertext,
                hale_label=hale_context_label(
                    self.config, challenge.phase_slot, self.phase_slot
                ),
                ikm=ss_kem + ss_x25519,  # ML-KEM first, X25519 second
            )
            return Response(
                responder_id=self.node_id,
                phase_slot=self.phase_slot,
                nonce_a=challenge.nonce_a,
                nonce_b=nonce_b,
                kem_ciphertext=kem_ciphertext,
                x25519_public=x25519_public,
                signature=sig_b,
            )

    def finish(self, response: Response) -> tuple[Verify, Session]:
        """Step 3 (initiator): verify the response, then derive the keys.

        The ephemeral secret keys are used only after the responder's
        signature verified. The pending entry is removed only after every
        step succeeded (H-1).
        """
        with self._lock:
            self._expire()
            pending = self._pending_initiator.get(bytes(response.nonce_a))
            if pending is None:
                raise HSLAuthError("no pending challenge for this response")
            challenge = pending.challenge
            if response.responder_id != pending.expected_peer:
                raise HSLAuthError("response from unexpected peer")
            responder_key = self._peer_key(
                response.responder_id, response.phase_slot, response.sig_alg, response.kex
            )
            _check_len("nonce_b", response.nonce_b, NONCE_LEN)
            _check_len("ML-KEM-768 ciphertext", response.kem_ciphertext, KEM_CIPHERTEXT_LEN)
            _check_len("signature", response.signature, SIGNATURE_LEN)
            _check_x25519_public_key(response.x25519_public)

            kem_ciphertext = bytes(response.kem_ciphertext)
            transcript = self._transcript(
                challenge, response.responder_id, response.sig_alg, response.kex,
                response.phase_slot, response.nonce_b, kem_ciphertext,
                response.x25519_public, self._public_key, responder_key,
            )
            sig_b = bytes(response.signature)
            if not self._verify(
                LABEL_RESPONSE, transcript, sig_b, responder_key,
                challenge.kem_public_key, kem_ciphertext,
            ):
                raise HSLAuthError("response authentication failed")

            ss_kem = self._decapsulate(kem_ciphertext, pending.kem_secret_key)
            ss_x25519 = self._x25519(pending.x25519_private, response.x25519_public)
            sig_a = self._sign(
                LABEL_VERIFY, transcript + _lp(sig_b), challenge.kem_public_key, kem_ciphertext
            )
            session = self._session(
                response.responder_id, ROLE_INITIATOR,
                ss_kem + ss_x25519,  # ML-KEM first, X25519 second
                transcript, sig_b, sig_a, challenge.kem_public_key, kem_ciphertext,
                hale_context_label(self.config, challenge.phase_slot, response.phase_slot),
            )
            del self._pending_initiator[bytes(response.nonce_a)]
            return Verify(nonce_b=response.nonce_b, signature=sig_a), session

    def complete(self, verify: Verify) -> Session:
        """Step 3 (responder): verify the initiator's signature, then derive the keys."""
        with self._lock:
            self._expire()
            pending = self._pending_responder.get(bytes(verify.nonce_b))
            if pending is None:
                raise HSLAuthError("no pending session for this verify message")
            initiator_key = self._peer_keys.get(pending.initiator_id)
            if initiator_key is None:
                raise HSLAuthError("peer has no registered public key")
            sig_a = bytes(verify.signature)
            if not self._verify(
                LABEL_VERIFY, pending.transcript + _lp(pending.sig_b), sig_a, initiator_key,
                pending.kem_public_key, pending.kem_ciphertext,
            ):
                raise HSLAuthError("verify authentication failed")
            session = self._session(
                pending.initiator_id, ROLE_RESPONDER, pending.ikm, pending.transcript,
                pending.sig_b, sig_a, pending.kem_public_key, pending.kem_ciphertext,
                pending.hale_label,
            )
            del self._pending_responder[bytes(verify.nonce_b)]
            return session


def measure_handshake() -> dict[str, int]:
    """Run one real handshake between two nodes and return the measured sizes."""
    provider = PQCProvider()
    kp_a = provider.generate_sig_keypair()
    kp_b = provider.generate_sig_keypair()
    alice = HSLAuthV3Engine("alice-node-01", kp_a, {"bob-node-02": kp_b.public_key}, provider)
    bob = HSLAuthV3Engine("bob-node-02", kp_b, {"alice-node-01": kp_a.public_key}, provider)

    challenge = alice.initiate("bob-node-02")
    response = bob.respond(Challenge.from_bytes(challenge.to_bytes()))
    verify, alice_session = alice.finish(Response.from_bytes(response.to_bytes()))
    bob_session = bob.complete(Verify.from_bytes(verify.to_bytes()))
    if (
        alice_session.k_i2r != bob_session.k_i2r
        or alice_session.k_r2i != bob_session.k_r2i
        or alice_session.transcript_hash != bob_session.transcript_hash
    ):
        raise HSLAuthError("handshake completed with diverging results")

    sizes = {
        "challenge": len(challenge.to_bytes()),
        "response": len(response.to_bytes()),
        "verify": len(verify.to_bytes()),
    }
    sizes["total"] = sum(sizes.values())
    return sizes


if __name__ == "__main__":
    measured = measure_handshake()
    print("HSL Auth v3 (ML-KEM-768 + X25519, ML-DSA-65) — experimental")
    print(
        "  message sizes (bytes): "
        f"{[measured['challenge'], measured['response'], measured['verify']]}"
        f"  total: {measured['total']}"
    )
