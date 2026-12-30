"""
tests/pqc/test_hsl_auth_v3.py — tests for hsl/hsl_auth_v3.py (HSL Auth v3).

HSL Auth v3 authenticates both parties with ML-DSA-65 and establishes two
directional 32-byte keys from ML-KEM-768 combined with X25519. Covers:
equal keys on both sides and new keys in every session; the public hash of
the key transcript; key release only after the peer's signature verified;
rejection of altered fields, repeated messages, v2 messages, invalid
ML-KEM public keys and null or low-order X25519 public keys; providers
configured differently.

Every cryptographic operation in this file is real: ML-KEM-768 and
ML-DSA-65 through PQCProvider (liboqs) and X25519 through the
``cryptography`` package. Where a test records provider calls, the real
call still runs. These tests exercise the protocol logic of an
experimental implementation; they imply no security claim.

Run: HUBSTRY_REQUIRE_PQC=1 python -m pytest tests/pqc/test_hsl_auth_v3.py -q
"""

from __future__ import annotations

import dataclasses
import hashlib
import os
import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "post-quantum"))

import pqc_provider as pqc  # noqa: E402

_REQUIRED = os.environ.get("HUBSTRY_REQUIRE_PQC") == "1"

try:
    from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PublicKey
except ImportError as exc:
    if _REQUIRED:
        raise RuntimeError(
            "HUBSTRY_REQUIRE_PQC=1 but the cryptography package is unavailable; "
            "the HSL v3 suite must not be skipped in this environment"
        ) from exc
    pytest.skip("cryptography package unavailable", allow_module_level=True)

_BACKEND_AVAILABLE = pqc._backend.backend_available()
if not _BACKEND_AVAILABLE and _REQUIRED:
    raise RuntimeError(
        "HUBSTRY_REQUIRE_PQC=1 but the liboqs backend is unavailable; "
        "the HSL v3 suite must not be skipped in this environment"
    )

pytestmark = pytest.mark.skipif(
    not _BACKEND_AVAILABLE,
    reason="liboqs backend unavailable in this environment",
)

from hsl import hsl_auth_v2 as v2  # noqa: E402
from hsl import hsl_auth_v3 as v3  # noqa: E402
from hsl.hsl_auth_v3 import (  # noqa: E402
    KEM_CIPHERTEXT_LEN,
    KEM_PUBLIC_KEY_LEN,
    LABEL_KEY,
    LABEL_RESPONSE,
    LABEL_VERIFY,
    NONCE_LEN,
    SIGNATURE_LEN,
    TRANSCRIPT_FIELDS,
    Challenge,
    HSLAuthError,
    HSLAuthV3Capacity,
    HSLAuthV3Config,
    HSLAuthV3Engine,
    HSLCapacityError,
    Response,
    Verify,
    harmonic_phase_slot,
)

A, B, C, M = "alice-node-01", "bob-node-02", "carol-node-03", "mallory-node-66"

SPIED = (
    "generate_kem_keypair", "encapsulate", "decapsulate",
    "sign_transcript", "verify_transcript", "derive_session_key",
)


class Clock:
    def __init__(self, t: float = 1_800_000_000.0) -> None:
        self.t = t

    def __call__(self) -> float:
        return self.t


def wire(msg):
    """Round-trip a message through its byte encoding."""
    return type(msg).from_bytes(msg.to_bytes())


@pytest.fixture(scope="module")
def provider():
    return pqc.PQCProvider()


@pytest.fixture(scope="module")
def keys(provider):
    return {name: provider.generate_sig_keypair() for name in (A, B, C, M)}


def engine(provider, keys, node, peers, clock=None, config=None, key_override=None):
    peer_keys = {p: keys[p].public_key for p in peers}
    if key_override:
        peer_keys.update(key_override)
    return HSLAuthV3Engine(
        node, keys[node], peer_keys, provider, config=config, clock=clock or Clock()
    )


@pytest.fixture
def pair(provider, keys):
    clock = Clock()
    alice = engine(provider, keys, A, [B, C], clock)
    bob = engine(provider, keys, B, [A, C], clock)
    return alice, bob, clock


@pytest.fixture
def spy_on(monkeypatch):
    """Record calls to a provider. The real operation always runs."""

    def install(target):
        events = []

        def wrap(name):
            real = getattr(target, name)

            def recorded(*args, **kwargs):
                entry = {"name": name, "args": args, "kwargs": kwargs}
                events.append(entry)
                entry["result"] = real(*args, **kwargs)
                return entry["result"]

            monkeypatch.setattr(target, name, recorded)

        for name in SPIED:
            wrap(name)
        return events

    return install


@pytest.fixture
def spy(provider, spy_on):
    return spy_on(provider)


def names(events):
    return [entry["name"] for entry in events]


def calls(events, name):
    return [entry for entry in events if entry["name"] == name]


def full_handshake(alice, bob):
    challenge = alice.initiate(B)
    response = bob.respond(wire(challenge))
    verify, s_alice = alice.finish(wire(response))
    s_bob = bob.complete(wire(verify))
    return challenge, response, verify, s_alice, s_bob


def flip(data: bytes, index: int = -1) -> bytes:
    buf = bytearray(data)
    buf[index] ^= 0x01
    return bytes(buf)


def transcript_of(provider, config, challenge, response, pk_a, pk_b):
    """T recomputed from the public wire values and the registered keys."""
    return v3.encode_transcript(v3.transcript_fields(
        config=config,
        provider_protocol_version=provider.protocol_version,
        kdf_algorithm_id=provider.kdf,
        challenge=challenge,
        responder_id=response.responder_id,
        responder_sig_alg=response.sig_alg,
        responder_kex=response.kex,
        responder_slot=response.phase_slot,
        nonce_b=response.nonce_b,
        kem_ciphertext=response.kem_ciphertext,
        responder_x25519_public=response.x25519_public,
        initiator_public_key=pk_a,
        responder_public_key=pk_b,
    ))


def message(provider, label, body, challenge, response):
    return v3.signed_message(
        label, body, kdf_algorithm_id=provider.kdf,
        kem_public_key=challenge.kem_public_key, kem_ciphertext=response.kem_ciphertext,
    )


def resign_response(provider, keys, config, challenge, response, **changes):
    """A response with changed fields, validly signed with B's real key."""
    changed = dataclasses.replace(response, **changes)
    transcript = transcript_of(
        provider, config, challenge, changed, keys[A].public_key, keys[B].public_key
    )
    signature = provider.sign_transcript(
        message(provider, LABEL_RESPONSE, transcript, challenge, changed), keys[B].secret_key
    )
    return dataclasses.replace(changed, signature=signature)


def assert_no_responder_state(bob):
    assert not bob._seen and not bob._pending_responder


# --- valid handshake: equal keys on both sides, new keys per session -----------------


def test_valid_handshake_gives_equal_keys_on_both_sides(pair):
    alice, bob, _ = pair
    *_, s_alice, s_bob = full_handshake(alice, bob)
    assert s_alice.peer_id == B and s_alice.role == "initiator"
    assert s_bob.peer_id == A and s_bob.role == "responder"
    assert s_alice.k_i2r == s_bob.k_i2r
    assert s_alice.k_r2i == s_bob.k_r2i
    assert len(s_alice.k_i2r) == len(s_alice.k_r2i) == v3.SESSION_KEY_LEN == 32
    assert s_alice.k_i2r != s_alice.k_r2i
    assert s_alice.transcript_hash == s_bob.transcript_hash


def test_tx_and_rx_keys_follow_the_role(pair):
    alice, bob, _ = pair
    *_, s_alice, s_bob = full_handshake(alice, bob)
    assert (s_alice.role, s_bob.role) == ("initiator", "responder")
    assert (s_alice.peer_id, s_bob.peer_id) == (B, A)
    # Initiator: sends with k_i2r, receives with k_r2i.
    assert s_alice.tx_key == s_alice.k_i2r and s_alice.rx_key == s_alice.k_r2i
    # Responder: the opposite.
    assert s_bob.tx_key == s_bob.k_r2i and s_bob.rx_key == s_bob.k_i2r
    # What one side sends with is what the other receives with.
    assert s_alice.tx_key == s_bob.rx_key and s_alice.rx_key == s_bob.tx_key
    assert s_alice.tx_key != s_alice.rx_key
    assert len(s_alice.tx_key) == len(s_alice.rx_key) == 32


def test_tx_and_rx_keys_follow_the_role_when_roles_are_swapped(pair):
    """The same two nodes, with bob initiating and alice responding."""
    alice, bob, _ = pair
    response = alice.respond(wire(bob.initiate(A)))
    verify, s_bob = bob.finish(wire(response))
    s_alice = alice.complete(wire(verify))
    assert (s_bob.role, s_alice.role) == ("initiator", "responder")
    assert (s_bob.peer_id, s_alice.peer_id) == (A, B)
    assert s_bob.tx_key == s_bob.k_i2r and s_bob.rx_key == s_bob.k_r2i
    assert s_alice.tx_key == s_alice.k_r2i and s_alice.rx_key == s_alice.k_i2r
    assert s_bob.tx_key == s_alice.rx_key and s_bob.rx_key == s_alice.tx_key


def test_tx_and_rx_keys_are_read_only_views_without_new_key_material(pair, spy):
    alice, bob, _ = pair
    *_, s_alice, s_bob = full_handshake(alice, bob)
    for session in (s_alice, s_bob):
        assert {session.tx_key, session.rx_key} == {session.k_i2r, session.k_r2i}
        for name in ("tx_key", "rx_key", "k_i2r", "k_r2i", "role", "peer_id"):
            with pytest.raises(AttributeError):
                setattr(session, name, b"\x00" * 32)
        assert [f.name for f in dataclasses.fields(session)] == [
            "peer_id", "role", "k_i2r", "k_r2i", "transcript_hash",
        ]
        assert session.tx_key.hex() not in repr(session)
        assert session.rx_key.hex() not in repr(session)
    # Reading the views derives nothing: still two derivations per side.
    assert len(calls(spy, "derive_session_key")) == 4


def test_tx_and_rx_keys_refuse_an_unknown_role(pair):
    alice, bob, _ = pair
    *_, s_alice, _ = full_handshake(alice, bob)
    assert (v3.ROLE_INITIATOR, v3.ROLE_RESPONDER) == ("initiator", "responder")
    for role in ("observer", "", "Initiator", None):
        odd = dataclasses.replace(s_alice, role=role)
        with pytest.raises(HSLAuthError, match="unknown session role"):
            odd.tx_key
        with pytest.raises(HSLAuthError, match="unknown session role"):
            odd.rx_key


def test_keys_and_ephemeral_values_are_new_in_every_session(pair):
    alice, bob, _ = pair
    runs = [full_handshake(alice, bob) for _ in range(4)]
    session_keys = [k for *_, s_alice, _ in runs for k in (s_alice.k_i2r, s_alice.k_r2i)]
    assert len(set(session_keys)) == 8
    assert len({run[3].transcript_hash for run in runs}) == 4
    for value in (
        lambda run: run[0].kem_public_key,
        lambda run: run[0].x25519_public,
        lambda run: run[1].kem_ciphertext,
        lambda run: run[1].x25519_public,
        lambda run: run[0].nonce_a,
        lambda run: run[1].nonce_b,
    ):
        assert len({value(run) for run in runs}) == 4
    for _, _, _, s_alice, s_bob in runs:
        assert (s_alice.k_i2r, s_alice.k_r2i) == (s_bob.k_i2r, s_bob.k_r2i)


def test_ephemeral_secrets_are_dropped_after_completion(pair):
    alice, bob, _ = pair
    challenge = alice.initiate(B)
    assert len(alice._pending_initiator[challenge.nonce_a].kem_secret_key) == v3.KEM_SECRET_KEY_LEN
    response = bob.respond(wire(challenge))
    assert len(bob._pending_responder[response.nonce_b].ikm) == 64
    verify, _ = alice.finish(wire(response))
    assert not alice._pending_initiator
    bob.complete(wire(verify))
    assert not bob._pending_responder


def test_message_sizes_are_measured(pair):
    alice, bob, _ = pair
    challenge, response, verify, *_ = full_handshake(alice, bob)
    sizes = [len(m.to_bytes()) for m in (challenge, response, verify)]
    assert sizes[0] == 2 + 2 + 1 + len(A) + 2 + NONCE_LEN + 8 + KEM_PUBLIC_KEY_LEN + 32
    assert sizes[1] == (
        2 + 2 + 1 + len(B) + 2 + 2 * NONCE_LEN + KEM_CIPHERTEXT_LEN + 32 + SIGNATURE_LEN
    )
    assert sizes[2] == 2 + NONCE_LEN + SIGNATURE_LEN
    assert sizes == [1276, 4511, 3343] and sum(sizes) == 9130
    assert (KEM_PUBLIC_KEY_LEN, KEM_CIPHERTEXT_LEN, SIGNATURE_LEN) == (1184, 1088, 3309)
    assert v3.measure_handshake() == {
        "challenge": 1276, "response": 4511, "verify": 3343, "total": 9130,
    }


def test_signatures_verify_through_provider(pair, provider, keys):
    alice, bob, _ = pair
    challenge, response, verify, *_ = full_handshake(alice, bob)
    transcript = transcript_of(
        provider, alice.config, challenge, response, keys[A].public_key, keys[B].public_key
    )
    assert provider.verify_transcript(
        message(provider, LABEL_RESPONSE, transcript, challenge, response),
        response.signature, keys[B].public_key,
    )
    assert provider.verify_transcript(
        message(provider, LABEL_VERIFY, transcript + pqc.lp(response.signature),
                challenge, response),
        verify.signature, keys[A].public_key,
    )


# --- public hash of the key transcript (label HSL-v3/key) ----------------------------


def test_transcript_hash_is_sha256_of_the_canonical_key_transcript(pair, provider, keys):
    alice, bob, _ = pair
    challenge, response, verify, s_alice, s_bob = full_handshake(alice, bob)
    transcript = transcript_of(
        provider, alice.config, challenge, response, keys[A].public_key, keys[B].public_key
    )
    canonical = v3.key_transcript(
        transcript, response.signature, verify.signature, kdf_algorithm_id=provider.kdf,
        kem_public_key=challenge.kem_public_key, kem_ciphertext=response.kem_ciphertext,
    )
    expected = hashlib.sha256(canonical).digest()
    assert s_alice.transcript_hash == s_bob.transcript_hash == expected
    assert len(expected) == v3.TRANSCRIPT_HASH_LEN == 32
    # The same bytes, written out against the provider's frozen layout.
    assert LABEL_KEY == "HSL-v3/key"
    assert canonical == pqc.canonical_transcript(
        kem_algorithm_id="ML-KEM-768",
        sig_algorithm_id="ML-DSA-65",
        kdf_algorithm_id="HKDF-SHA-256",
        hale_context_label="HSL-v3/key",
        kem_public_key=challenge.kem_public_key,
        kem_ciphertext=response.kem_ciphertext,
        nonce=pqc.lp(transcript) + pqc.lp(response.signature) + pqc.lp(verify.signature),
        protocol_version="hsl-auth-v3",
    )


def test_transcript_hash_is_the_salt_of_the_final_key_derivation(pair, provider, spy):
    alice, bob, _ = pair
    *_, s_alice, s_bob = full_handshake(alice, bob)
    derivations = calls(spy, "derive_session_key")
    assert len(derivations) == 4  # two per side
    for entry, session in zip(derivations, (s_alice, s_alice, s_bob, s_bob)):
        ikm, canonical, purpose = entry["args"]
        assert hashlib.sha256(canonical).digest() == session.transcript_hash
        assert entry["kwargs"]["length"] == 32
        # RFC 5869 with salt = transcript hash, recomputed outside the engine.
        prk = pqc.hkdf_extract(session.transcript_hash, ikm)
        info = pqc.encode_info(
            purpose, entry["kwargs"]["hale_context_label"], provider.protocol_version,
            provider.kdf,
        )
        assert pqc.hkdf_expand(prk, info, 32) == entry["result"]
    assert [entry["args"][2] for entry in derivations] == [
        v3.PURPOSE_I2R, v3.PURPOSE_R2I, v3.PURPOSE_I2R, v3.PURPOSE_R2I,
    ]
    assert derivations[0]["result"] == s_alice.k_i2r == s_bob.k_i2r
    assert derivations[1]["result"] == s_alice.k_r2i == s_bob.k_r2i


def test_transcript_hash_changes_with_either_signature(pair, provider, keys):
    alice, bob, _ = pair
    challenge, response, verify, s_alice, _ = full_handshake(alice, bob)
    transcript = transcript_of(
        provider, alice.config, challenge, response, keys[A].public_key, keys[B].public_key
    )
    for sig_b, sig_a in (
        (flip(response.signature), verify.signature),
        (response.signature, flip(verify.signature)),
    ):
        other = v3.key_transcript(
            transcript, sig_b, sig_a, kdf_algorithm_id=provider.kdf,
            kem_public_key=challenge.kem_public_key, kem_ciphertext=response.kem_ciphertext,
        )
        assert hashlib.sha256(other).digest() != s_alice.transcript_hash


# --- key schedule: ML-KEM first, X25519 second; HALE is public context ---------------


def test_ikm_is_mlkem_secret_followed_by_x25519_secret(pair, spy):
    alice, bob, _ = pair
    challenge = alice.initiate(B)
    x25519_private = alice._pending_initiator[challenge.nonce_a].x25519_private
    response = bob.respond(wire(challenge))
    verify, _ = alice.finish(wire(response))
    bob.complete(wire(verify))

    ss_kem = calls(spy, "decapsulate")[0]["result"]
    assert calls(spy, "encapsulate")[0]["result"] == (response.kem_ciphertext, ss_kem)
    ss_x25519 = x25519_private.exchange(
        X25519PublicKey.from_public_bytes(response.x25519_public)
    )
    for entry in calls(spy, "derive_session_key"):
        ikm = entry["args"][0]
        assert len(ikm) == 64
        assert ikm[:32] == ss_kem and ikm[32:] == ss_x25519


def test_hale_context_is_a_public_label_and_not_keying_material(pair, spy):
    alice, bob, _ = pair
    challenge, response, *_ = full_handshake(alice, bob)
    label = v3.hale_context_label(alice.config, challenge.phase_slot, response.phase_slot)
    assert label == "HSL-v3/hale:" + (
        b"\x40\x7b\x80\x00\x00\x00\x00\x00"  # f0 = 440.0
        + (12).to_bytes(2, "big")
        + harmonic_phase_slot(A, 12).to_bytes(2, "big")
        + harmonic_phase_slot(B, 12).to_bytes(2, "big")
    ).hex()
    for entry in calls(spy, "derive_session_key"):
        assert entry["kwargs"]["hale_context_label"] == label
        assert len(entry["args"][0]) == 64  # the two shared secrets and nothing else


def test_wrong_context_f0_is_rejected_without_keys(provider, keys, spy):
    clock = Clock()
    alice = engine(provider, keys, A, [B], clock)
    bob = engine(provider, keys, B, [A], clock, config=HSLAuthV3Config(f0=441.0))
    response = bob.respond(wire(alice.initiate(B)))
    with pytest.raises(HSLAuthError, match="response authentication failed"):
        alice.finish(wire(response))
    assert not calls(spy, "derive_session_key") and not calls(spy, "decapsulate")


# --- keys are released only after the peer's signature verified ----------------------


def test_keys_are_derived_only_after_the_peer_signature_verifies(pair, spy):
    alice, bob, _ = pair
    challenge = alice.initiate(B)
    assert names(spy) == ["generate_kem_keypair"]
    del spy[:]
    response = bob.respond(wire(challenge))
    assert names(spy) == ["encapsulate", "sign_transcript"]
    del spy[:]
    verify, _ = alice.finish(wire(response))
    assert names(spy) == [
        "verify_transcript", "decapsulate", "sign_transcript",
        "derive_session_key", "derive_session_key",
    ]
    assert spy[0]["result"] is True
    del spy[:]
    bob.complete(wire(verify))
    assert names(spy) == ["verify_transcript", "derive_session_key", "derive_session_key"]
    assert spy[0]["result"] is True


@pytest.mark.parametrize("index", [0, SIGNATURE_LEN // 2, -1])
def test_invalid_response_signature_releases_no_key_and_uses_no_secret(pair, spy, index):
    alice, bob, _ = pair
    response = bob.respond(wire(alice.initiate(B)))
    del spy[:]
    bad = dataclasses.replace(response, signature=flip(response.signature, index))
    with pytest.raises(HSLAuthError, match="response authentication failed"):
        alice.finish(wire(bad))
    assert names(spy) == ["verify_transcript"] and spy[0]["result"] is False
    # H-1: the pending challenge survives and the honest response completes.
    verify, s_alice = alice.finish(wire(response))
    assert bob.complete(wire(verify)).k_i2r == s_alice.k_i2r


@pytest.mark.parametrize("index", [0, SIGNATURE_LEN // 2, -1])
def test_invalid_verify_signature_releases_no_key(pair, spy, index):
    alice, bob, _ = pair
    response = bob.respond(wire(alice.initiate(B)))
    verify, s_alice = alice.finish(wire(response))
    del spy[:]
    bad = dataclasses.replace(verify, signature=flip(verify.signature, index))
    with pytest.raises(HSLAuthError, match="verify authentication failed"):
        bob.complete(wire(bad))
    assert names(spy) == ["verify_transcript"] and spy[0]["result"] is False
    assert bob.complete(wire(verify)).k_r2i == s_alice.k_r2i


# --- KEM operations go through PQCProvider only --------------------------------------


def test_kem_operations_go_through_the_provider_only(pair, spy):
    alice, bob, _ = pair
    full_handshake(alice, bob)
    for name in ("generate_kem_keypair", "encapsulate", "decapsulate"):
        assert len(calls(spy, name)) == 1
    source = Path(v3.__file__).read_text(encoding="utf-8")
    for forbidden in ("oqs_adapter", "_backend", "_provider._kem", "_provider._sig", "import oqs"):
        assert forbidden not in source


def test_engine_refuses_provider_with_other_signature_algorithm(keys):
    slh = pqc.PQCProvider(sig="SLH-DSA-SHA2-128s")
    with pytest.raises(HSLAuthError, match="requires ML-DSA-65"):
        HSLAuthV3Engine(A, keys[A], {B: keys[B].public_key}, slh)
    with pytest.raises(HSLAuthError, match="provider must be a PQCProvider"):
        HSLAuthV3Engine(A, keys[A], {B: keys[B].public_key}, object())


def test_engine_refuses_provider_with_other_kdf(provider, keys):
    """K1: a provider whose declared KDF is not HKDF-SHA-256 is refused when
    the engine is created. PQCProvider's own constructor accepts a single
    KDF, so the declared identifier is changed on the instance."""
    assert v3.REQUIRED_KDF_ALGORITHM == "HKDF-SHA-256" == provider.kdf
    with pytest.raises(pqc.AlgorithmBlockedError):
        pqc.PQCProvider(kdf="HKDF-SHA-512")
    for declared in ("HKDF-SHA-512", "hkdf-sha-256", "HKDF-SHA-256 ", "", None):
        other = pqc.PQCProvider()
        other.kdf = declared
        with pytest.raises(HSLAuthError, match="requires HKDF-SHA-256"):
            HSLAuthV3Engine(A, keys[A], {B: keys[B].public_key}, other)
    # The unchanged provider is accepted.
    HSLAuthV3Engine(A, keys[A], {B: keys[B].public_key}, pqc.PQCProvider())


# --- providers configured differently fail at the signature, without keys ------------


def _differing_providers_fail(provider, other, differs, keys, spy_on, after_construction=None):
    p_alice, p_bob = (other, provider) if differs == "initiator" else (provider, other)
    events = [spy_on(provider), spy_on(other)]
    clock = Clock()
    alice = engine(p_alice, keys, A, [B], clock)
    bob = engine(p_bob, keys, B, [A], clock)
    if after_construction:
        after_construction()
    challenge = alice.initiate(B)
    response = bob.respond(wire(challenge))

    with pytest.raises(HSLAuthError, match="response authentication failed"):
        alice.finish(wire(response))
    # The initiator's own signature over its view of the exchange is real and
    # valid, and the responder still refuses it.
    alice_view = transcript_of(
        p_alice, alice.config, challenge, response, keys[A].public_key, keys[B].public_key
    )
    signature = p_alice.sign_transcript(
        message(p_alice, LABEL_VERIFY, alice_view + pqc.lp(response.signature),
                challenge, response),
        keys[A].secret_key,
    )
    with pytest.raises(HSLAuthError, match="verify authentication failed"):
        bob.complete(wire(Verify(nonce_b=response.nonce_b, signature=signature)))

    for recorded in events:
        assert not calls(recorded, "derive_session_key")
        assert not calls(recorded, "decapsulate")
    assert all(e["result"] is False for r in events for e in calls(r, "verify_transcript"))


@pytest.mark.parametrize("differs", ["initiator", "responder"])
def test_provider_with_other_protocol_version_fails_signature_without_keys(
    provider, keys, spy_on, differs
):
    other = pqc.PQCProvider(protocol_version="2")
    assert other.protocol_version != provider.protocol_version
    _differing_providers_fail(provider, other, differs, keys, spy_on)


@pytest.mark.parametrize("differs", ["initiator", "responder"])
def test_kdf_identifier_changed_after_construction_fails_signature_without_keys(
    provider, keys, spy_on, differs
):
    """The engine checks the KDF once, at construction (K1). If the declared
    identifier of one provider changes afterwards, the signed transcript
    still stops the handshake before any key exists. No other KDF is
    executed: only the declared identifier differs."""
    other = pqc.PQCProvider()

    def change_declared_kdf():
        other.kdf = "HKDF-SHA-512"

    _differing_providers_fail(
        provider, other, differs, keys, spy_on, after_construction=change_declared_kdf
    )
    assert other.kdf == "HKDF-SHA-512"


def test_same_provider_configuration_on_separate_instances_agrees(keys):
    clock = Clock()
    alice = engine(pqc.PQCProvider(protocol_version="2"), keys, A, [B], clock)
    bob = engine(pqc.PQCProvider(protocol_version="2"), keys, B, [A], clock)
    *_, s_alice, s_bob = full_handshake(alice, bob)
    assert (s_alice.k_i2r, s_alice.k_r2i) == (s_bob.k_i2r, s_bob.k_r2i)


# --- altered fields ------------------------------------------------------------------


def test_transcript_covers_every_public_value(pair, provider, keys):
    alice, bob, _ = pair
    challenge, response, *_ = full_handshake(alice, bob)
    fields = v3.transcript_fields(
        config=alice.config, provider_protocol_version=provider.protocol_version,
        kdf_algorithm_id=provider.kdf, challenge=challenge,
        responder_id=response.responder_id, responder_sig_alg=response.sig_alg,
        responder_kex=response.kex, responder_slot=response.phase_slot,
        nonce_b=response.nonce_b, kem_ciphertext=response.kem_ciphertext,
        responder_x25519_public=response.x25519_public,
        initiator_public_key=keys[A].public_key, responder_public_key=keys[B].public_key,
    )
    assert tuple(fields) == TRANSCRIPT_FIELDS and len(TRANSCRIPT_FIELDS) == 22
    assert fields["protocol_id"] == b"HSL-v3"
    assert fields["provider_protocol_version"] == provider.protocol_version.encode()
    assert fields["kdf_algorithm_id"] == b"HKDF-SHA-256"
    assert fields["initiator_kem_public_key"] == challenge.kem_public_key
    assert fields["initiator_x25519_public"] == challenge.x25519_public
    assert fields["kem_ciphertext"] == response.kem_ciphertext
    assert fields["responder_x25519_public"] == response.x25519_public
    assert fields["nonce_a"] == challenge.nonce_a and fields["nonce_b"] == response.nonce_b
    assert fields["initiator_key_fp"] == hashlib.sha256(keys[A].public_key).digest()
    assert fields["responder_key_fp"] == hashlib.sha256(keys[B].public_key).digest()


@pytest.mark.parametrize("name", TRANSCRIPT_FIELDS)
@pytest.mark.parametrize("label", [LABEL_RESPONSE, LABEL_VERIFY])
def test_signature_breaks_when_any_transcript_field_changes(pair, provider, keys, name, label):
    alice, bob, _ = pair
    challenge = alice.initiate(B)
    response = bob.respond(wire(challenge))
    fields = v3.transcript_fields(
        config=alice.config, provider_protocol_version=provider.protocol_version,
        kdf_algorithm_id=provider.kdf, challenge=challenge,
        responder_id=response.responder_id, responder_sig_alg=response.sig_alg,
        responder_kex=response.kex, responder_slot=response.phase_slot,
        nonce_b=response.nonce_b, kem_ciphertext=response.kem_ciphertext,
        responder_x25519_public=response.x25519_public,
        initiator_public_key=keys[A].public_key, responder_public_key=keys[B].public_key,
    )
    honest = v3.encode_transcript(fields)
    signature = provider.sign_transcript(
        message(provider, label, honest, challenge, response), keys[B].secret_key
    )
    assert provider.verify_transcript(
        message(provider, label, honest, challenge, response), signature, keys[B].public_key
    )
    for altered_value in (flip(fields[name]), fields[name] + b"\x00"):
        altered = v3.encode_transcript({**fields, name: altered_value})
        assert altered != honest
        assert not provider.verify_transcript(
            message(provider, label, altered, challenge, response), signature,
            keys[B].public_key,
        )


def _run_tampered(alice, bob, challenge_fn=None, response_fn=None, verify_fn=None):
    """Run a handshake with in-transit tampering; it must not complete."""
    with pytest.raises(HSLAuthError):
        challenge = wire(alice.initiate(B))
        if challenge_fn:
            challenge = challenge_fn(challenge)
        response = wire(bob.respond(wire(challenge)))
        if response_fn:
            response = response_fn(response)
        verify, _ = alice.finish(wire(response))
        if verify_fn:
            verify = verify_fn(verify)
        bob.complete(wire(verify))


CHALLENGE_TAMPERING = {
    "initiator_id": lambda c: dataclasses.replace(
        c, initiator_id=C, phase_slot=harmonic_phase_slot(C, 12)),
    "phase_slot": lambda c: dataclasses.replace(c, phase_slot=(c.phase_slot + 1) % 12),
    "nonce_a": lambda c: dataclasses.replace(c, nonce_a=flip(c.nonce_a)),
    "timestamp": lambda c: dataclasses.replace(c, timestamp=c.timestamp - 1),
    "sig_alg": lambda c: dataclasses.replace(c, sig_alg=2),
    "kex": lambda c: dataclasses.replace(c, kex=2),
    # Last byte: inside the 32-byte seed, so the key stays well formed.
    "kem_public_key": lambda c: dataclasses.replace(c, kem_public_key=flip(c.kem_public_key)),
    "x25519_public": lambda c: dataclasses.replace(c, x25519_public=flip(c.x25519_public, 0)),
}

RESPONSE_TAMPERING = {
    "responder_id": lambda r: dataclasses.replace(
        r, responder_id=C, phase_slot=harmonic_phase_slot(C, 12)),
    "phase_slot": lambda r: dataclasses.replace(r, phase_slot=(r.phase_slot + 1) % 12),
    "nonce_a": lambda r: dataclasses.replace(r, nonce_a=flip(r.nonce_a)),
    "nonce_b": lambda r: dataclasses.replace(r, nonce_b=flip(r.nonce_b)),
    "kem_ciphertext": lambda r: dataclasses.replace(r, kem_ciphertext=flip(r.kem_ciphertext)),
    "x25519_public": lambda r: dataclasses.replace(r, x25519_public=flip(r.x25519_public, 0)),
    "signature": lambda r: dataclasses.replace(r, signature=flip(r.signature)),
    "sig_alg": lambda r: dataclasses.replace(r, sig_alg=2),
    "kex": lambda r: dataclasses.replace(r, kex=2),
}

VERIFY_TAMPERING = {
    "nonce_b": lambda v: dataclasses.replace(v, nonce_b=flip(v.nonce_b)),
    "signature": lambda v: dataclasses.replace(v, signature=flip(v.signature)),
}


@pytest.mark.parametrize("name", sorted(CHALLENGE_TAMPERING))
def test_altered_challenge_field_is_rejected_without_keys(pair, spy, name):
    alice, bob, _ = pair
    _run_tampered(alice, bob, challenge_fn=CHALLENGE_TAMPERING[name])
    assert not calls(spy, "derive_session_key")


@pytest.mark.parametrize("name", sorted(RESPONSE_TAMPERING))
def test_altered_response_field_is_rejected_without_keys(pair, spy, name):
    alice, bob, _ = pair
    _run_tampered(alice, bob, response_fn=RESPONSE_TAMPERING[name])
    assert not calls(spy, "derive_session_key")
    assert not calls(spy, "decapsulate")


@pytest.mark.parametrize("name", sorted(VERIFY_TAMPERING))
def test_altered_verify_field_gives_the_responder_no_keys(pair, spy, name):
    alice, bob, _ = pair
    _run_tampered(alice, bob, verify_fn=VERIFY_TAMPERING[name])
    # Only the initiator, which had already verified the responder, derived keys.
    assert len(calls(spy, "derive_session_key")) == 2


@pytest.mark.parametrize("field_name", ["kem_public_key", "x25519_public", "timestamp"])
def test_altered_challenge_is_answered_but_caught_by_the_signature(pair, field_name):
    """A well-formed variant of message 1 is signed by B over another transcript."""
    alice, bob, _ = pair
    challenge = alice.initiate(B)
    response = bob.respond(wire(CHALLENGE_TAMPERING[field_name](challenge)))
    with pytest.raises(HSLAuthError, match="response authentication failed"):
        alice.finish(wire(response))


def test_altered_ciphertext_validly_resigned_by_another_key_is_rejected(pair, provider, keys):
    alice, bob, _ = pair
    challenge = alice.initiate(B)
    response = bob.respond(wire(challenge))
    changed = dataclasses.replace(response, kem_ciphertext=flip(response.kem_ciphertext))
    transcript = transcript_of(
        provider, alice.config, challenge, changed, keys[A].public_key, keys[B].public_key
    )
    forged = provider.sign_transcript(
        message(provider, LABEL_RESPONSE, transcript, challenge, changed), keys[M].secret_key
    )
    with pytest.raises(HSLAuthError, match="response authentication failed"):
        alice.finish(wire(dataclasses.replace(changed, signature=forged)))


# --- repeated messages ---------------------------------------------------------------


def test_repeated_challenge_is_rejected(pair, spy):
    alice, bob, _ = pair
    challenge = wire(alice.initiate(B))
    bob.respond(challenge)
    del spy[:]
    with pytest.raises(HSLAuthError, match="replayed challenge"):
        bob.respond(challenge)
    assert not spy  # rejected before any cryptographic operation


def test_repeated_challenge_is_rejected_after_the_session_completed(pair):
    alice, bob, _ = pair
    challenge, *_ = full_handshake(alice, bob)
    with pytest.raises(HSLAuthError, match="replayed challenge"):
        bob.respond(wire(challenge))


def test_repeated_response_is_rejected(pair, spy):
    alice, bob, _ = pair
    response = bob.respond(wire(alice.initiate(B)))
    alice.finish(wire(response))
    del spy[:]
    with pytest.raises(HSLAuthError, match="no pending challenge"):
        alice.finish(wire(response))
    assert not spy


def test_repeated_verify_is_rejected(pair, spy):
    alice, bob, _ = pair
    _, _, verify, _, _ = full_handshake(alice, bob)
    del spy[:]
    with pytest.raises(HSLAuthError, match="no pending session"):
        bob.complete(wire(verify))
    assert not spy


def test_old_verify_cannot_complete_a_new_session(pair, spy):
    alice, bob, _ = pair
    _, _, old_verify, _, _ = full_handshake(alice, bob)
    response = bob.respond(wire(alice.initiate(B)))
    del spy[:]
    replay = Verify(nonce_b=response.nonce_b, signature=old_verify.signature)
    with pytest.raises(HSLAuthError, match="verify authentication failed"):
        bob.complete(wire(replay))
    assert not calls(spy, "derive_session_key")


def test_old_response_cannot_answer_a_new_challenge(pair, spy):
    alice, bob, _ = pair
    _, old_response, *_ = full_handshake(alice, bob)
    challenge = alice.initiate(B)
    del spy[:]
    replay = dataclasses.replace(old_response, nonce_a=challenge.nonce_a)
    with pytest.raises(HSLAuthError, match="response authentication failed"):
        alice.finish(wire(replay))
    assert not calls(spy, "derive_session_key") and not calls(spy, "decapsulate")


def test_r01_altered_challenge_does_not_block_the_legitimate_one(pair):
    alice, bob, _ = pair
    legit = wire(alice.initiate(B))
    forged = dataclasses.replace(legit, timestamp=legit.timestamp - 1)
    with pytest.raises(HSLAuthError, match="response authentication failed"):
        alice.finish(wire(bob.respond(wire(forged))))
    verify, s_alice = alice.finish(wire(bob.respond(legit)))
    assert bob.complete(wire(verify)).k_i2r == s_alice.k_i2r


def test_stale_challenge_and_expired_pending_states_are_rejected(pair):
    alice, bob, clock = pair
    challenge = alice.initiate(B)
    clock.t += 61
    with pytest.raises(HSLAuthError, match="outside window"):
        bob.respond(wire(challenge))
    response = bob.respond(wire(alice.initiate(B)))
    clock.t += 61
    with pytest.raises(HSLAuthError, match="no pending challenge"):
        alice.finish(wire(response))
    response = bob.respond(wire(alice.initiate(B)))
    verify, _ = alice.finish(wire(response))
    clock.t += 61
    with pytest.raises(HSLAuthError, match="no pending session"):
        bob.complete(wire(verify))
    assert not alice._pending_initiator and not bob._pending_responder


# --- v2 (and v1) messages ------------------------------------------------------------


@pytest.fixture
def v2_run(provider, keys):
    """A real HSL Auth v2 handshake with the same ML-DSA-65 keys."""
    clock = Clock()
    alice = v2.HSLAuthV2Engine(A, keys[A], {B: keys[B].public_key}, provider, clock=clock)
    bob = v2.HSLAuthV2Engine(B, keys[B], {A: keys[A].public_key}, provider, clock=clock)
    challenge = alice.initiate(B)
    response = bob.respond(challenge)
    verify, _ = alice.finish(response)
    bob.complete(verify)
    return challenge, response, verify


def test_v2_messages_are_rejected_by_v3(v2_run):
    challenge, response, verify = v2_run
    for parser, old in ((Challenge, challenge), (Response, response), (Verify, verify)):
        with pytest.raises(HSLAuthError, match="unsupported protocol version"):
            parser.from_bytes(old.to_bytes())


def test_v2_messages_relabelled_as_v3_are_rejected(pair, v2_run):
    alice, bob, _ = pair
    old_challenge, old_response, old_verify = v2_run
    for parser, old in ((Challenge, old_challenge), (Response, old_response)):
        with pytest.raises(HSLAuthError):
            parser.from_bytes(bytes([v3.PROTOCOL_VERSION]) + old.to_bytes()[1:])
    # Message 3 has the same layout in v2 and v3; the signature decides.
    relabelled = Verify.from_bytes(bytes([v3.PROTOCOL_VERSION]) + old_verify.to_bytes()[1:])
    with pytest.raises(HSLAuthError, match="no pending session"):
        bob.complete(relabelled)
    response = bob.respond(wire(alice.initiate(B)))
    with pytest.raises(HSLAuthError, match="verify authentication failed"):
        bob.complete(Verify(nonce_b=response.nonce_b, signature=old_verify.signature))
    with pytest.raises(HSLAuthError, match="response authentication failed"):
        alice.finish(dataclasses.replace(response, signature=old_response.signature))


def test_v2_and_v3_signed_messages_are_domain_separated(provider, keys):
    body = b"same-body"
    old = v2.signed_message(v2.LABEL_RESPONSE, body)
    new = v3.signed_message(
        LABEL_RESPONSE, body, kdf_algorithm_id=provider.kdf,
        kem_public_key=b"", kem_ciphertext=b"",
    )
    assert old != new
    signature = provider.sign_transcript(old, keys[A].secret_key)
    assert not provider.verify_transcript(new, signature, keys[A].public_key)
    assert len({LABEL_RESPONSE, LABEL_VERIFY, LABEL_KEY, v3.PURPOSE_I2R, v3.PURPOSE_R2I}) == 5


def test_v1_messages_are_rejected_by_v3():
    from hsl import hsl_auth_v1 as v1

    v1_challenge = v1.HSLAuthEngine(A, v1.generate_psk()).initiate(B)
    with pytest.raises(HSLAuthError, match="unsupported protocol version"):
        Challenge.from_bytes(v1_challenge.to_bytes())


# --- invalid ML-KEM public key -------------------------------------------------------


def _non_canonical_kem_keys(public_key):
    first = bytearray(public_key)
    first[0], first[1] = 0xFF, first[1] | 0x0F  # first coefficient = 4095 >= q
    last = bytearray(public_key)
    last[1150], last[1151] = last[1150] | 0xF0, 0xFF  # last coefficient = 4095 >= q
    return {
        "first_coefficient": bytes(first),
        "last_coefficient": bytes(last),
        "all_ff": b"\xff" * KEM_PUBLIC_KEY_LEN,
    }


@pytest.mark.parametrize("case", ["first_coefficient", "last_coefficient", "all_ff"])
def test_malformed_mlkem_public_key_is_rejected(pair, spy, case):
    alice, bob, _ = pair
    challenge = alice.initiate(B)
    bad_key = _non_canonical_kem_keys(challenge.kem_public_key)[case]
    bad = wire(dataclasses.replace(challenge, kem_public_key=bad_key))
    del spy[:]
    with pytest.raises(HSLAuthError, match="not a canonical encoding"):
        bob.respond(bad)
    assert not spy  # no encapsulation, no signature
    assert_no_responder_state(bob)
    # The honest challenge is still answered.
    verify, s_alice = alice.finish(wire(bob.respond(wire(challenge))))
    assert bob.complete(wire(verify)).k_i2r == s_alice.k_i2r


@pytest.mark.parametrize("case", ["first_coefficient", "last_coefficient", "all_ff"])
def test_backend_also_rejects_malformed_mlkem_public_key(pair, provider, monkeypatch, case):
    """Second layer: with the v3 input check removed, liboqs refuses the key
    and the engine turns that into a rejection without recording state."""
    alice, bob, _ = pair
    challenge = alice.initiate(B)
    bad_key = _non_canonical_kem_keys(challenge.kem_public_key)[case]
    with pytest.raises(Exception):
        provider.encapsulate(bad_key)
    monkeypatch.setattr(v3, "_check_kem_public_key", lambda public_key: None)
    with pytest.raises(HSLAuthError, match="ML-KEM encapsulation failed"):
        bob.respond(dataclasses.replace(challenge, kem_public_key=bad_key))
    assert_no_responder_state(bob)


def test_mlkem_public_key_of_wrong_length_is_rejected(pair, spy):
    alice, bob, _ = pair
    challenge = alice.initiate(B)
    del spy[:]
    for bad_key in (challenge.kem_public_key[:-1], challenge.kem_public_key + b"\x00", b""):
        with pytest.raises(HSLAuthError, match="ML-KEM-768 public key must be 1184 bytes"):
            bob.respond(dataclasses.replace(challenge, kem_public_key=bad_key))
    raw = challenge.to_bytes()
    with pytest.raises(HSLAuthError, match="truncated"):
        Challenge.from_bytes(raw[:-1])
    with pytest.raises(HSLAuthError, match="trailing"):
        Challenge.from_bytes(raw + b"\x00")
    assert not spy
    assert_no_responder_state(bob)


def test_mlkem_ciphertext_of_wrong_length_is_rejected(pair, spy):
    alice, bob, _ = pair
    response = bob.respond(wire(alice.initiate(B)))
    del spy[:]
    for bad in (response.kem_ciphertext[:-1], response.kem_ciphertext + b"\x00"):
        with pytest.raises(HSLAuthError, match="ML-KEM-768 ciphertext must be 1088 bytes"):
            alice.finish(dataclasses.replace(response, kem_ciphertext=bad))
    assert not spy
    alice.finish(wire(response))  # the pending challenge survived


def test_input_check_accepts_real_keys_and_does_not_detect_degenerate_ones(provider):
    """Documents a limit (spec, section 12): FIPS 203 checks the encoding only."""
    v3._check_kem_public_key(provider.generate_kem_keypair().public_key)
    degenerate = bytes(KEM_PUBLIC_KEY_LEN)  # well formed, all zero
    v3._check_kem_public_key(degenerate)
    ciphertext, shared = provider.encapsulate(degenerate)  # liboqs accepts it too
    assert len(ciphertext) == KEM_CIPHERTEXT_LEN and len(shared) == 32


# --- null and low-order X25519 public keys -------------------------------------------

_P = 2**255 - 19
_LOW_ORDER_U = {
    "null": 0,
    "one": 1,
    "order8_a": int.from_bytes(bytes.fromhex(
        "e0eb7a7c3b41b8ae1656e3faf19fc46ada098deb9c32b1fd866205165f49b800"), "little"),
    "order8_b": int.from_bytes(bytes.fromhex(
        "5f9c95bca3508c24b1d0b1559c83ef5b04445cc4581c8e86d8224eddd09f1157"), "little"),
    "p_minus_1": _P - 1,
    "p": _P,
    "p_plus_1": _P + 1,
}
LOW_ORDER_KEYS = {}
for _name, _u in _LOW_ORDER_U.items():
    _raw = _u.to_bytes(32, "little")
    LOW_ORDER_KEYS[_name] = _raw
    LOW_ORDER_KEYS[_name + "_bit255"] = _raw[:31] + bytes([_raw[31] | 0x80])


def test_low_order_cases_include_the_null_key():
    assert LOW_ORDER_KEYS["null"] == bytes(32) and len(LOW_ORDER_KEYS) == 14


@pytest.mark.parametrize("case", sorted(LOW_ORDER_KEYS))
def test_low_order_x25519_key_in_challenge_is_rejected(pair, spy, case):
    alice, bob, _ = pair
    challenge = alice.initiate(B)
    bad = wire(dataclasses.replace(challenge, x25519_public=LOW_ORDER_KEYS[case]))
    del spy[:]
    with pytest.raises(HSLAuthError, match="X25519 public key is null or of low order"):
        bob.respond(bad)
    assert not spy
    assert_no_responder_state(bob)


@pytest.mark.parametrize("case", sorted(LOW_ORDER_KEYS))
def test_low_order_x25519_key_in_signed_response_is_rejected(pair, provider, keys, spy, case):
    """The response is validly signed by B; the key itself is refused."""
    alice, bob, _ = pair
    challenge = alice.initiate(B)
    response = bob.respond(wire(challenge))
    bad = resign_response(
        provider, keys, alice.config, challenge, response, x25519_public=LOW_ORDER_KEYS[case]
    )
    del spy[:]
    with pytest.raises(HSLAuthError, match="X25519 public key is null or of low order"):
        alice.finish(wire(bad))
    assert not spy  # no signature check needed, no secret used, no key derived
    verify, s_alice = alice.finish(wire(response))  # pending challenge survived
    assert bob.complete(wire(verify)).k_i2r == s_alice.k_i2r


@pytest.mark.parametrize("case", sorted(LOW_ORDER_KEYS))
def test_x25519_itself_refuses_low_order_keys(pair, provider, keys, spy, monkeypatch, case):
    """Second layer: with the v3 list removed, the key agreement still fails
    on both sides, before any signature is produced or any key is derived."""
    alice, bob, _ = pair
    monkeypatch.setattr(v3, "_check_x25519_public_key", lambda public_key: None)
    challenge = alice.initiate(B)
    del spy[:]
    with pytest.raises(HSLAuthError, match="X25519 key agreement failed"):
        bob.respond(dataclasses.replace(challenge, x25519_public=LOW_ORDER_KEYS[case]))
    assert not spy
    assert_no_responder_state(bob)

    response = bob.respond(wire(challenge))
    bad = resign_response(
        provider, keys, alice.config, challenge, response, x25519_public=LOW_ORDER_KEYS[case]
    )
    del spy[:]
    with pytest.raises(HSLAuthError, match="X25519 key agreement failed"):
        alice.finish(wire(bad))
    assert names(spy) == ["verify_transcript", "decapsulate"]


def test_x25519_public_key_of_wrong_length_is_rejected(pair):
    alice, bob, _ = pair
    challenge = alice.initiate(B)
    for bad in (challenge.x25519_public[:-1], challenge.x25519_public + b"\x00"):
        with pytest.raises(HSLAuthError, match="X25519 public key must be 32 bytes"):
            bob.respond(dataclasses.replace(challenge, x25519_public=bad))
    assert_no_responder_state(bob)


# --- wrong keys, impersonation, ordering ---------------------------------------------


def test_wrong_registered_key_is_rejected_without_keys(provider, keys, spy):
    clock = Clock()
    alice = engine(provider, keys, A, [B], clock, key_override={B: keys[M].public_key})
    bob = engine(provider, keys, B, [A], clock)
    response = bob.respond(wire(alice.initiate(B)))
    with pytest.raises(HSLAuthError, match="response authentication failed"):
        alice.finish(wire(response))
    assert not calls(spy, "derive_session_key")


def test_impersonated_responder_with_own_key_is_rejected(provider, keys, spy):
    clock = Clock()
    alice = engine(provider, keys, A, [B], clock)
    fake_bob = HSLAuthV3Engine(B, keys[M], {A: keys[A].public_key}, provider, clock=clock)
    response = fake_bob.respond(wire(alice.initiate(B)))
    with pytest.raises(HSLAuthError, match="response authentication failed"):
        alice.finish(wire(response))
    assert not calls(spy, "derive_session_key") and not calls(spy, "decapsulate")


def test_impersonated_initiator_with_own_key_gets_no_session(provider, keys, spy):
    clock = Clock()
    fake_alice = HSLAuthV3Engine(A, keys[M], {B: keys[B].public_key}, provider, clock=clock)
    bob = engine(provider, keys, B, [A], clock)
    challenge = fake_alice.initiate(B)
    response = bob.respond(wire(challenge))
    with pytest.raises(HSLAuthError, match="response authentication failed"):
        fake_alice.finish(wire(response))
    # Mallory signs bob's real transcript with her own key: still rejected.
    transcript = transcript_of(
        provider, bob.config, challenge, response, keys[A].public_key, keys[B].public_key
    )
    forged = provider.sign_transcript(
        message(provider, LABEL_VERIFY, transcript + pqc.lp(response.signature),
                challenge, response),
        keys[M].secret_key,
    )
    with pytest.raises(HSLAuthError, match="verify authentication failed"):
        bob.complete(wire(Verify(nonce_b=response.nonce_b, signature=forged)))
    assert not calls(spy, "derive_session_key")


def test_unregistered_and_unexpected_peers_are_rejected(provider, keys):
    clock = Clock()
    alice = engine(provider, keys, A, [B, C], clock)
    bob = engine(provider, keys, B, [A], clock)  # carol not registered at bob
    carol = engine(provider, keys, C, [A, B], clock)
    with pytest.raises(HSLAuthError, match="no registered public key"):
        bob.respond(wire(carol.initiate(B)))
    with pytest.raises(HSLAuthError, match="no registered public key"):
        alice.initiate(M)
    with pytest.raises(HSLAuthError, match="unexpected peer"):
        alice.finish(wire(carol.respond(wire(alice.initiate(B)))))
    with pytest.raises(HSLAuthError, match="own identifier"):
        alice.respond(wire(alice.initiate(B)))
    with pytest.raises(HSLAuthError, match="itself"):
        HSLAuthV3Engine(A, keys[A], {A: keys[A].public_key}, provider)


def test_response_signature_cannot_be_used_as_verify(pair, spy):
    alice, bob, _ = pair
    response = bob.respond(wire(alice.initiate(B)))
    alice.finish(wire(response))
    del spy[:]
    misused = Verify(nonce_b=response.nonce_b, signature=response.signature)
    with pytest.raises(HSLAuthError, match="verify authentication failed"):
        bob.complete(wire(misused))
    assert not calls(spy, "derive_session_key")


def test_out_of_order_and_wrong_type_messages_are_rejected(pair, provider, keys):
    alice, bob, clock = pair
    alice.initiate(B)
    with pytest.raises(HSLAuthError, match="no pending session"):
        bob.complete(wire(Verify(nonce_b=bytes(NONCE_LEN), signature=bytes(SIGNATURE_LEN))))
    other = engine(provider, keys, A, [B], clock)
    with pytest.raises(HSLAuthError, match="no pending challenge"):
        alice.finish(wire(bob.respond(wire(other.initiate(B)))))
    challenge, response, verify, *_ = full_handshake(alice, bob)
    with pytest.raises(HSLAuthError, match="unexpected message type"):
        Response.from_bytes(challenge.to_bytes())
    with pytest.raises(HSLAuthError, match="unexpected message type"):
        Verify.from_bytes(response.to_bytes())
    with pytest.raises(HSLAuthError, match="unexpected message type"):
        Challenge.from_bytes(verify.to_bytes())


@pytest.mark.parametrize("code", [0, 2, 255])
def test_other_algorithm_codes_are_refused_on_the_wire(pair, code):
    alice, bob, _ = pair
    challenge = alice.initiate(B)
    response = bob.respond(wire(challenge))
    for msg, parser in ((challenge, Challenge), (response, Response)):
        for offset, text in ((2, "unsupported signature algorithm"),
                             (3, "unsupported key-establishment suite")):
            raw = bytearray(msg.to_bytes())
            raw[offset] = code
            with pytest.raises(HSLAuthError, match=text):
                parser.from_bytes(bytes(raw))
    with pytest.raises(HSLAuthError, match="unsupported key-establishment suite"):
        alice.finish(dataclasses.replace(response, kex=code))
    with pytest.raises(HSLAuthError, match="unsupported signature algorithm"):
        alice.finish(dataclasses.replace(response, sig_alg=code))


# --- framing, hygiene, capacity, concurrency -----------------------------------------


def test_truncated_and_trailing_bytes_are_rejected(pair):
    alice, bob, _ = pair
    challenge, response, verify, *_ = full_handshake(alice, bob)
    for msg in (challenge, response, verify):
        raw = msg.to_bytes()
        with pytest.raises(HSLAuthError, match="truncated"):
            type(msg).from_bytes(raw[:-1])
        with pytest.raises(HSLAuthError, match="trailing"):
            type(msg).from_bytes(raw + b"\x00")
        assert wire(msg) == msg


def test_no_secret_material_in_repr(pair, keys):
    alice, bob, _ = pair
    challenge = alice.initiate(B)
    pending_a = alice._pending_initiator[challenge.nonce_a]
    response = bob.respond(wire(challenge))
    pending_b = bob._pending_responder[response.nonce_b]
    verify, s_alice = alice.finish(wire(response))
    s_bob = bob.complete(wire(verify))
    text = "".join(repr(x) for x in (alice, bob, s_alice, s_bob, pending_a, pending_b))
    for secret in (
        keys[A].secret_key, pending_a.kem_secret_key, pending_b.ikm,
        s_alice.k_i2r, s_alice.k_r2i,
    ):
        assert secret.hex()[:32] not in text
        assert repr(secret)[:24] not in text
    assert s_alice.transcript_hash.hex() in repr(s_alice)  # public value


def test_responder_capacity_is_checked_before_any_cryptographic_operation(provider, keys, spy):
    clock = Clock()
    config = HSLAuthV3Config(capacity=HSLAuthV3Capacity(1, 1, 1, 1, 1, 1))
    alice = engine(provider, keys, A, [B], clock, config)
    bob = engine(provider, keys, B, [A], clock, config)
    bob.respond(wire(alice.initiate(B)))
    with pytest.raises(HSLCapacityError, match=r"pending_initiator capacity exhausted"):
        alice.initiate(B)
    alice._pending_initiator.clear()
    second = wire(alice.initiate(B))
    before = bob.occupancy()
    del spy[:]
    with pytest.raises(HSLCapacityError, match=r"pending_responder capacity exhausted"):
        bob.respond(second)
    assert not spy and bob.occupancy() == before
    assert issubclass(HSLCapacityError, HSLAuthError)
    with pytest.raises(HSLAuthError, match="capacity must be an HSLAuthV3Capacity"):
        HSLAuthV3Config(capacity=None)


def test_concurrent_finish_completes_exactly_once(pair):
    alice, bob, _ = pair
    response = wire(bob.respond(wire(alice.initiate(B))))
    results, errors = [], []

    def worker():
        try:
            results.append(alice.finish(response))
        except HSLAuthError as exc:
            errors.append(exc)

    threads = [threading.Thread(target=worker) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(results) == 1 and len(errors) == 7
    verify, s_alice = results[0]
    assert bob.complete(wire(verify)).k_i2r == s_alice.k_i2r
