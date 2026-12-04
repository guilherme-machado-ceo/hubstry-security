"""
HSL Auth v2 (ML-DSA-65) — experimental signature-based HSL handshake
====================================================================

Status: experimental research protocol. Not reviewed, not validated, not
for production use. Addresses audit finding F-01b (ML-DSA in the HSL
handshake). HSL Auth v1 (``hsl/hsl_auth_v1.py``, PSK-HMAC) is kept
unchanged as a record.

Security basis
--------------
Message authentication in v2 rests on **ML-DSA-65** signatures (FIPS 204),
produced and verified through ``PQCProvider`` (``post-quantum/
pqc_provider.py``), which wraps the liboqs backend. There is **no
pre-shared key**: each node holds its own ML-DSA-65 key pair, and the
public keys of its peers are distributed out of band (the same trust
assumption the v1 PSK made, now for authentic public keys instead of a
shared secret). The harmonic parameters (``f0``, ``base``) and phase slots
remain public protocol context only.

Protocol (3 messages, directional signatures)
---------------------------------------------
    1. Challenge  A -> B : alg_A, id_A, slot_A, nonce_A, t_A
    2. Response   B -> A : alg_B, id_B, slot_B, nonce_A, nonce_B,
                           sig_B = Sign(sk_B, M("HSL-v2/response", T))
    3. Verify     A -> B : nonce_B,
                           sig_A = Sign(sk_A, M("HSL-v2/verify", T || lp(sig_B)))

``T`` is a canonical, length-prefixed transcript of the protocol
identifier, f0, base, every field of messages 1 and 2 and the SHA-256
fingerprints of both public keys. ``M(label, X)`` is the provider's
canonical transcript (``canonical_transcript``) with the direction label in
the ``hale_context_label`` field, ``ML-DSA-65`` in ``sig_algorithm_id`` and
``X`` in the ``nonce`` field; v2 uses no KEM and no KDF, so those fields are
empty strings. Both sides derive the same ``session_id`` locally from a
public hash of the full exchange; it is a correlation identifier, not a key.

Assumptions and limitations (normative)
---------------------------------------
- Each node's peer public keys are authentic and distributed out of band.
  Key distribution, revocation and rotation are out of scope.
- No key establishment and no forward secrecy: v2 authenticates the
  exchange; it does not produce a shared secret. ``session_id`` is
  computable by any observer of the three messages.
- Replay detection, timestamp window, pending-state handling and locking
  follow v1 and have the same limits (per engine instance, lost on restart).
- The responder signs before the initiator is authenticated, so an
  unauthenticated challenge costs the responder one ML-DSA-65 signature.
- No claim is made about quantum resistance of the protocol, equivalence
  with TLS 1.3 or suitability for any deployment.

Spec: docs/specs/hsl-auth-v2-spec.md

Author: Hubstry Deep Tech (guilhermemachado.ceo@hubstry.dev)
License: CC BY-NC-SA 4.0
"""

from __future__ import annotations

import hashlib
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

try:
    import pqc_provider as _pqc  # type: ignore
except ImportError:  # post-quantum/ is not a package (hyphenated name)
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "post-quantum"))
    import pqc_provider as _pqc  # type: ignore  # noqa: E402

PQCProvider = _pqc.PQCProvider

PROTOCOL_ID = b"HSL-v2"
PROTOCOL_VERSION = 2
# Value of the provider transcript's ``protocol_version`` field. Distinct
# from the provider's own PR2 version string, so signatures made for this
# protocol can never be confused with other uses of the same key type.
TRANSCRIPT_PROTOCOL_VERSION = "hsl-auth-v2"

MSG_CHALLENGE = 1
MSG_RESPONSE = 2
MSG_VERIFY = 3

LABEL_RESPONSE = "HSL-v2/response"
LABEL_VERIFY = "HSL-v2/verify"
LABEL_SESSION = "HSL-v2/session"

# Wire code of the signature algorithm. Only ML-DSA-65 is accepted.
SIG_ALG_ML_DSA_65 = 1
SIG_ALGORITHMS = {SIG_ALG_ML_DSA_65: "ML-DSA-65"}
REQUIRED_SIG_ALGORITHM = "ML-DSA-65"

_ML_DSA_65_SIZES = _pqc.ALGORITHM_REGISTRY[REQUIRED_SIG_ALGORITHM].sizes
PUBLIC_KEY_LEN = _ML_DSA_65_SIZES["public_key"]  # 1952
SECRET_KEY_LEN = _ML_DSA_65_SIZES["secret_key"]  # 4032
SIGNATURE_LEN = _ML_DSA_65_SIZES["signature"]  # 3309

NONCE_LEN = 32
SESSION_ID_LEN = 16
MAX_ID_LEN = 255


class HSLAuthError(Exception):
    """Raised when a message is malformed or fails authentication checks."""


class HSLCapacityError(HSLAuthError):
    """A configured state limit prevents a new admission."""


def harmonic_phase_slot(node_id: str, base: int) -> int:
    """Harmonic phase slot of a node: sha256(node_id) mod base (as in v0/v1)."""
    digest = hashlib.sha256(node_id.encode("utf-8")).digest()
    return int.from_bytes(digest, "big") % base


def key_fingerprint(public_key: bytes) -> bytes:
    """SHA-256 of a public key; bound into the transcript."""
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


def _header(msg_type: int) -> bytes:
    return bytes([PROTOCOL_VERSION, msg_type])


def _id_field(node_id: str) -> bytes:
    raw = _encode_id(node_id)
    return bytes([len(raw)]) + raw


def _check_len(name: str, value: bytes, expected: int) -> None:
    if not isinstance(value, (bytes, bytearray)) or len(value) != expected:
        raise HSLAuthError(f"{name} must be {expected} bytes")


# ---------------------------------------------------------------------------
# Messages
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Challenge:
    """Message 1 (A -> B)."""

    initiator_id: str
    phase_slot: int
    nonce_a: bytes
    timestamp: int
    sig_alg: int = SIG_ALG_ML_DSA_65

    def to_bytes(self) -> bytes:
        _check_len("nonce_a", self.nonce_a, NONCE_LEN)
        return (
            _header(MSG_CHALLENGE)
            + bytes([self.sig_alg])
            + _id_field(self.initiator_id)
            + struct.pack(">H", self.phase_slot)
            + self.nonce_a
            + struct.pack(">Q", self.timestamp)
        )

    @classmethod
    def from_bytes(cls, data: bytes) -> "Challenge":
        r = _Reader(data)
        r.header(MSG_CHALLENGE)
        sig_alg = r.sig_alg()
        msg = cls(
            initiator_id=r.node_id(),
            phase_slot=r.u16(),
            nonce_a=r.take(NONCE_LEN),
            timestamp=r.u64(),
            sig_alg=sig_alg,
        )
        r.finish()
        return msg


@dataclass(frozen=True)
class Response:
    """Message 2 (B -> A)."""

    responder_id: str
    phase_slot: int
    nonce_a: bytes
    nonce_b: bytes
    signature: bytes = field(repr=False)
    sig_alg: int = SIG_ALG_ML_DSA_65

    def to_bytes(self) -> bytes:
        _check_len("nonce_a", self.nonce_a, NONCE_LEN)
        _check_len("nonce_b", self.nonce_b, NONCE_LEN)
        _check_len("signature", self.signature, SIGNATURE_LEN)
        return (
            _header(MSG_RESPONSE)
            + bytes([self.sig_alg])
            + _id_field(self.responder_id)
            + struct.pack(">H", self.phase_slot)
            + self.nonce_a
            + self.nonce_b
            + self.signature
        )

    @classmethod
    def from_bytes(cls, data: bytes) -> "Response":
        r = _Reader(data)
        r.header(MSG_RESPONSE)
        sig_alg = r.sig_alg()
        msg = cls(
            responder_id=r.node_id(),
            phase_slot=r.u16(),
            nonce_a=r.take(NONCE_LEN),
            nonce_b=r.take(NONCE_LEN),
            signature=r.take(SIGNATURE_LEN),
            sig_alg=sig_alg,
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

    ``session_id`` is a public correlation identifier (a hash of the three
    messages and the context); it is not secret and must not be used as a key.
    """

    peer_id: str
    role: str
    session_id: bytes = field(repr=False)

    def __repr__(self) -> str:
        return f"Session(peer_id={self.peer_id!r}, role={self.role!r})"


# ---------------------------------------------------------------------------
# Configuration and transcript
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class HSLAuthV2Capacity:
    """Maximum physical entry counts for one engine."""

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
class HSLAuthV2Occupancy:
    """Physical entry counts, including any entries awaiting expiration."""

    pending_initiator: int
    pending_responder: int
    seen: int
    capacity: HSLAuthV2Capacity


@dataclass(frozen=True)
class HSLAuthV2Config:
    """Protocol context. f0 and base are public parameters, not secrets.

    Same validation as v1: f0 finite and positive; base an integer in
    1..65535; timestamp_window finite and positive (seconds).
    """

    f0: float = 440.0
    base: int = 12
    timestamp_window: int = 60
    capacity: HSLAuthV2Capacity = field(default_factory=HSLAuthV2Capacity, kw_only=True)

    def __post_init__(self) -> None:
        _check_positive_real("f0", self.f0)
        if (
            isinstance(self.base, bool)
            or not isinstance(self.base, numbers.Integral)
            or not 1 <= self.base <= 0xFFFF
        ):
            raise HSLAuthError("base must be an integer in 1..65535")
        _check_positive_real("timestamp_window", self.timestamp_window)
        if not isinstance(self.capacity, HSLAuthV2Capacity):
            raise HSLAuthError("capacity must be an HSLAuthV2Capacity")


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
    "f0",
    "base",
    "initiator_id",
    "initiator_sig_alg",
    "initiator_key_fp",
    "initiator_slot",
    "nonce_a",
    "timestamp",
    "responder_id",
    "responder_sig_alg",
    "responder_key_fp",
    "responder_slot",
    "nonce_b",
)


def transcript_fields(
    config: HSLAuthV2Config,
    challenge: Challenge,
    responder_id: str,
    responder_sig_alg: int,
    responder_slot: int,
    nonce_b: bytes,
    initiator_public_key: bytes,
    responder_public_key: bytes,
) -> dict[str, bytes]:
    """Encoded value of every transcript field, keyed by TRANSCRIPT_FIELDS."""
    return {
        "protocol_id": PROTOCOL_ID,
        "f0": struct.pack(">d", float(config.f0)),
        "base": struct.pack(">H", config.base),
        "initiator_id": _encode_id(challenge.initiator_id),
        "initiator_sig_alg": bytes([challenge.sig_alg]),
        "initiator_key_fp": key_fingerprint(initiator_public_key),
        "initiator_slot": struct.pack(">H", challenge.phase_slot),
        "nonce_a": bytes(challenge.nonce_a),
        "timestamp": struct.pack(">Q", challenge.timestamp),
        "responder_id": _encode_id(responder_id),
        "responder_sig_alg": bytes([responder_sig_alg]),
        "responder_key_fp": key_fingerprint(responder_public_key),
        "responder_slot": struct.pack(">H", responder_slot),
        "nonce_b": bytes(nonce_b),
    }


def encode_transcript(fields: Mapping[str, bytes]) -> bytes:
    """T = lp(field_1) || ... || lp(field_n), in TRANSCRIPT_FIELDS order."""
    return b"".join(_lp(fields[name]) for name in TRANSCRIPT_FIELDS)


def signed_message(label: str, body: bytes) -> bytes:
    """M(label, body): the provider's canonical transcript around ``body``.

    v2 uses no KEM and no KDF, so those identifiers and values are empty.
    The direction label goes in ``hale_context_label`` and the HSL body in
    ``nonce`` (the last, length-prefixed field of the frozen G3 layout).
    """
    return _pqc.canonical_transcript(
        kem_algorithm_id="",
        sig_algorithm_id=REQUIRED_SIG_ALGORITHM,
        kdf_algorithm_id="",
        hale_context_label=label,
        kem_public_key=b"",
        kem_ciphertext=b"",
        nonce=body,
        protocol_version=TRANSCRIPT_PROTOCOL_VERSION,
    )


def _session_id(transcript: bytes, sig_b: bytes, sig_a: bytes) -> bytes:
    body = _lp(transcript) + _lp(sig_b) + _lp(sig_a)
    return _pqc.transcript_hash(signed_message(LABEL_SESSION, body))[:SESSION_ID_LEN]


def _check_provider(provider: object) -> None:
    if not isinstance(provider, PQCProvider):
        raise HSLAuthError("provider must be a PQCProvider")
    if provider.sig_entry.identifier != REQUIRED_SIG_ALGORITHM:
        raise HSLAuthError(
            f"HSL Auth v2 requires {REQUIRED_SIG_ALGORITHM}, "
            f"provider uses {provider.sig_entry.identifier}"
        )


def _require_capacity(
    resource: str, limits: tuple[int, int], size: int, matching_peers: Iterable[bool],
) -> None:
    global_limit, peer_limit = limits
    if size >= global_limit:
        raise HSLCapacityError(f"{resource} capacity exhausted (global)")
    if sum(matching_peers) >= peer_limit:
        raise HSLCapacityError(f"{resource} capacity exhausted (per identity)")


# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------


class HSLAuthV2Engine:
    """
    HSL Auth v2 engine for one node.

    Args:
        node_id: Public identifier of this node (1..255 bytes UTF-8).
        signing_key: This node's ML-DSA-65 key pair (``pqc_provider.Keypair``).
        peer_keys: Mapping peer identifier -> ML-DSA-65 public key, obtained
            out of band. Mandatory: a peer outside this mapping is rejected.
        provider: ``PQCProvider`` configured with ML-DSA-65 (default: a new
            one). Any other signature algorithm is refused.
        config: Public protocol context (f0, base, timestamp window).
        clock: Time source in Unix seconds (injectable for tests).
    """

    def __init__(
        self,
        node_id: str,
        signing_key: "_pqc.Keypair",
        peer_keys: Mapping[str, bytes],
        provider: Optional["PQCProvider"] = None,
        config: Optional[HSLAuthV2Config] = None,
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
        self.config = config or HSLAuthV2Config()
        self._clock = clock
        self._pending_initiator: dict[bytes, tuple[Challenge, str, float]] = {}
        # nonce_b -> (transcript T, sig_B, created, initiator_id)
        self._pending_responder: dict[bytes, tuple[bytes, bytes, float, str]] = {}
        self._seen: dict[tuple[str, bytes], float] = {}
        self._lock = threading.RLock()

    def __repr__(self) -> str:
        return f"HSLAuthV2Engine(node_id={self.node_id!r}, config={self.config!r})"

    # -- helpers ------------------------------------------------------------

    @property
    def public_key(self) -> bytes:
        return self._public_key

    @property
    def phase_slot(self) -> int:
        return harmonic_phase_slot(self.node_id, self.config.base)

    def occupancy(self) -> HSLAuthV2Occupancy:
        """Return counts and limits under the lock without expiring state."""
        with self._lock:
            return HSLAuthV2Occupancy(
                len(self._pending_initiator), len(self._pending_responder),
                len(self._seen), self.config.capacity,
            )

    def _require_initiator_capacity(self, peer_id: str) -> None:
        limits = self.config.capacity
        _require_capacity(
            "pending_initiator", (limits.pending_initiator, limits.pending_initiator_per_peer),
            len(self._pending_initiator),
            (expected == peer_id for _, expected, _ in self._pending_initiator.values()),
        )

    def _require_responder_capacity(self, declared_id: str) -> None:
        limits = self.config.capacity
        _require_capacity(
            "pending_responder", (limits.pending_responder, limits.pending_responder_per_peer),
            len(self._pending_responder),
            (peer == declared_id for _, _, _, peer in self._pending_responder.values()),
        )
        _require_capacity(
            "seen", (limits.seen, limits.seen_per_peer), len(self._seen),
            (peer == declared_id for peer, _ in self._seen),
        )

    def _now(self) -> float:
        return float(self._clock())

    def _sign(self, label: str, body: bytes) -> bytes:
        signature = self._provider.sign_transcript(signed_message(label, body), self._secret_key)
        _check_len("produced signature", signature, SIGNATURE_LEN)
        return signature

    def _verify(self, label: str, body: bytes, signature: bytes, public_key: bytes) -> bool:
        if len(signature) != SIGNATURE_LEN:
            return False
        try:
            return bool(
                self._provider.verify_transcript(
                    signed_message(label, body), signature, public_key
                )
            )
        except Exception:  # backend errors are treated as verification failure
            return False

    def _peer_key(self, peer_id: str, slot: int, sig_alg: int) -> bytes:
        """Policy and consistency checks; returns the peer's public key."""
        if peer_id == self.node_id:
            raise HSLAuthError("peer identifier equals own identifier")
        _check_sig_alg(sig_alg)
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
            k: v for k, v in self._pending_initiator.items() if now - v[2] <= window
        }
        self._pending_responder = {
            k: v for k, v in self._pending_responder.items() if now - v[2] <= window
        }

    # -- protocol -----------------------------------------------------------

    def initiate(self, peer_id: str) -> Challenge:
        """Step 1: create a challenge addressed to ``peer_id``."""
        with self._lock:
            _encode_id(peer_id)
            if peer_id == self.node_id:
                raise HSLAuthError("cannot initiate a handshake with itself")
            if peer_id not in self._peer_keys:
                raise HSLAuthError("peer has no registered public key")
            self._expire()
            self._require_initiator_capacity(peer_id)
            challenge = Challenge(
                initiator_id=self.node_id,
                phase_slot=self.phase_slot,
                nonce_a=secrets.token_bytes(NONCE_LEN),
                timestamp=int(self._now()),
            )
            self._pending_initiator[challenge.nonce_a] = (challenge, peer_id, self._now())
            return challenge

    def respond(self, challenge: Challenge) -> Response:
        """Step 2: validate a challenge and return a signed response."""
        with self._lock:
            self._expire()
            _check_len("nonce_a", challenge.nonce_a, NONCE_LEN)
            initiator_key = self._peer_key(
                challenge.initiator_id, challenge.phase_slot, challenge.sig_alg
            )
            now = self._now()
            if abs(now - challenge.timestamp) > self.config.timestamp_window:
                raise HSLAuthError("challenge timestamp outside window")
            # Message 1 is not authenticated, so the replay key covers the whole
            # encoded challenge, not only (id_A, nonce_A): a tampered copy that
            # reuses nonce_A (e.g. a shifted timestamp) must not block the
            # legitimate challenge (review finding R-01). The entry is recorded
            # only after the response has been signed (R-02).
            key = (challenge.initiator_id, hashlib.sha256(challenge.to_bytes()).digest())
            if key in self._seen:
                raise HSLAuthError("replayed challenge")
            self._require_responder_capacity(challenge.initiator_id)

            nonce_b = secrets.token_bytes(NONCE_LEN)
            transcript = encode_transcript(
                transcript_fields(
                    self.config,
                    challenge,
                    self.node_id,
                    SIG_ALG_ML_DSA_65,
                    self.phase_slot,
                    nonce_b,
                    initiator_key,
                    self._public_key,
                )
            )
            sig_b = self._sign(LABEL_RESPONSE, transcript)
            self._seen[key] = challenge.timestamp + self.config.timestamp_window
            self._pending_responder[nonce_b] = (
                transcript,
                sig_b,
                now,
                challenge.initiator_id,
            )
            return Response(
                responder_id=self.node_id,
                phase_slot=self.phase_slot,
                nonce_a=challenge.nonce_a,
                nonce_b=nonce_b,
                signature=sig_b,
            )

    def finish(self, response: Response) -> tuple[Verify, Session]:
        """Step 3 (initiator): verify the response and produce the verify message."""
        with self._lock:
            self._expire()
            # Look up without consuming: removed only after every check (H-1).
            pending = self._pending_initiator.get(bytes(response.nonce_a))
            if pending is None:
                raise HSLAuthError("no pending challenge for this response")
            challenge, expected_peer, _created = pending
            if response.responder_id != expected_peer:
                raise HSLAuthError("response from unexpected peer")
            responder_key = self._peer_key(
                response.responder_id, response.phase_slot, response.sig_alg
            )
            _check_len("nonce_b", response.nonce_b, NONCE_LEN)
            _check_len("signature", response.signature, SIGNATURE_LEN)

            transcript = encode_transcript(
                transcript_fields(
                    self.config,
                    challenge,
                    response.responder_id,
                    response.sig_alg,
                    response.phase_slot,
                    response.nonce_b,
                    self._public_key,
                    responder_key,
                )
            )
            sig_b = bytes(response.signature)
            if not self._verify(LABEL_RESPONSE, transcript, sig_b, responder_key):
                raise HSLAuthError("response authentication failed")
            sig_a = self._sign(LABEL_VERIFY, transcript + _lp(sig_b))
            del self._pending_initiator[bytes(response.nonce_a)]
            return (
                Verify(nonce_b=response.nonce_b, signature=sig_a),
                Session(
                    peer_id=response.responder_id,
                    role="initiator",
                    session_id=_session_id(transcript, sig_b, sig_a),
                ),
            )

    def complete(self, verify: Verify) -> Session:
        """Step 3 (responder): verify the initiator's final message."""
        with self._lock:
            self._expire()
            pending = self._pending_responder.get(bytes(verify.nonce_b))
            if pending is None:
                raise HSLAuthError("no pending session for this verify message")
            transcript, sig_b, _created, initiator_id = pending
            initiator_key = self._peer_keys.get(initiator_id)
            if initiator_key is None:
                raise HSLAuthError("peer has no registered public key")
            sig_a = bytes(verify.signature)
            if not self._verify(LABEL_VERIFY, transcript + _lp(sig_b), sig_a, initiator_key):
                raise HSLAuthError("verify authentication failed")
            del self._pending_responder[bytes(verify.nonce_b)]
            return Session(
                peer_id=initiator_id,
                role="responder",
                session_id=_session_id(transcript, sig_b, sig_a),
            )


def simulate_protocol() -> None:
    """Run one handshake between two nodes and print the measured sizes."""
    provider = PQCProvider()
    kp_a = provider.generate_sig_keypair()
    kp_b = provider.generate_sig_keypair()
    alice = HSLAuthV2Engine("alice-node-01", kp_a, {"bob-node-02": kp_b.public_key}, provider)
    bob = HSLAuthV2Engine("bob-node-02", kp_b, {"alice-node-01": kp_a.public_key}, provider)

    challenge = alice.initiate("bob-node-02")
    response = bob.respond(Challenge.from_bytes(challenge.to_bytes()))
    verify, alice_session = alice.finish(Response.from_bytes(response.to_bytes()))
    bob_session = bob.complete(Verify.from_bytes(verify.to_bytes()))

    sizes = [len(m.to_bytes()) for m in (challenge, response, verify)]
    print("HSL Auth v2 (ML-DSA-65) — experimental")
    print(f"  message sizes (bytes): {sizes}  total: {sum(sizes)}")
    print(f"  initiator: {alice_session}")
    print(f"  responder: {bob_session}")
    print(f"  session ids match: {alice_session.session_id == bob_session.session_id}")


if __name__ == "__main__":
    simulate_protocol()
