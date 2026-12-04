"""
tests/pqc/test_hsl_auth_v2.py — tests for hsl/hsl_auth_v2.py (HSL Auth v2, ML-DSA-65).

Audit finding F-01b: ML-DSA-65 authentication of both parties in the HSL
handshake, through PQCProvider. Covers: honest handshake; tampered
signatures; swapped public keys; transcript alteration in every field
(both at transcript level and in transit); replay; out-of-order messages;
direction swap; refusal of any algorithm other than ML-DSA-65; pending
state preserved on invalid input (H-1); framing.

These tests exercise the protocol logic of an experimental implementation.
They do not validate liboqs, and they imply no security claim.

Run: HUBSTRY_REQUIRE_PQC=1 python -m pytest tests/pqc/test_hsl_auth_v2.py -q
"""

from __future__ import annotations

import dataclasses
import os
import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "post-quantum"))

import pqc_provider as pqc  # noqa: E402

_BACKEND_AVAILABLE = pqc._backend.backend_available()
if not _BACKEND_AVAILABLE and os.environ.get("HUBSTRY_REQUIRE_PQC") == "1":
    raise RuntimeError(
        "HUBSTRY_REQUIRE_PQC=1 but the liboqs backend is unavailable; "
        "the HSL v2 suite must not be skipped in this environment"
    )

pytestmark = pytest.mark.skipif(
    not _BACKEND_AVAILABLE,
    reason="liboqs backend unavailable in this environment",
)

from hsl import hsl_auth_v2 as v2  # noqa: E402
from hsl.hsl_auth_v2 import (  # noqa: E402
    LABEL_RESPONSE,
    LABEL_VERIFY,
    NONCE_LEN,
    SIGNATURE_LEN,
    TRANSCRIPT_FIELDS,
    Challenge,
    HSLAuthError,
    HSLAuthV2Config,
    HSLAuthV2Engine,
    Response,
    Verify,
    harmonic_phase_slot,
)

A, B, C, M = "alice-node-01", "bob-node-02", "carol-node-03", "mallory-node-66"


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
    return HSLAuthV2Engine(
        node, keys[node], peer_keys, provider, config=config, clock=clock or Clock()
    )


@pytest.fixture
def pair(provider, keys):
    clock = Clock()
    alice = engine(provider, keys, A, [B, C], clock)
    bob = engine(provider, keys, B, [A, C], clock)
    return alice, bob, clock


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


# --- valid handshake ---------------------------------------------------------------


def test_valid_handshake_succeeds_and_sessions_match(pair):
    alice, bob, _ = pair
    *_, s_alice, s_bob = full_handshake(alice, bob)
    assert s_alice.peer_id == B and s_alice.role == "initiator"
    assert s_bob.peer_id == A and s_bob.role == "responder"
    assert s_alice.session_id == s_bob.session_id
    assert len(s_alice.session_id) == v2.SESSION_ID_LEN


def test_sessions_are_unique_per_handshake(pair):
    alice, bob, _ = pair
    ids = {full_handshake(alice, bob)[3].session_id for _ in range(3)}
    assert len(ids) == 3


def test_message_sizes(pair):
    alice, bob, _ = pair
    challenge, response, verify, *_ = full_handshake(alice, bob)
    assert len(challenge.to_bytes()) == 2 + 1 + 1 + len(A) + 2 + NONCE_LEN + 8
    assert len(response.to_bytes()) == 2 + 1 + 1 + len(B) + 2 + 2 * NONCE_LEN + SIGNATURE_LEN
    assert len(verify.to_bytes()) == 2 + NONCE_LEN + SIGNATURE_LEN
    assert SIGNATURE_LEN == 3309


def test_signatures_verify_through_provider(pair, provider, keys):
    """The response signature is a plain ML-DSA-65 signature over M(L_RESP, T)."""
    alice, bob, _ = pair
    challenge = alice.initiate(B)
    response = bob.respond(wire(challenge))
    fields = v2.transcript_fields(
        alice.config, challenge, B, response.sig_alg, response.phase_slot,
        response.nonce_b, keys[A].public_key, keys[B].public_key,
    )
    message = v2.signed_message(LABEL_RESPONSE, v2.encode_transcript(fields))
    assert provider.verify_transcript(message, response.signature, keys[B].public_key)


# --- tampered signatures -----------------------------------------------------------


@pytest.mark.parametrize("index", [0, SIGNATURE_LEN // 2, -1])
def test_tampered_response_signature_is_rejected(pair, index):
    alice, bob, _ = pair
    response = bob.respond(wire(alice.initiate(B)))
    bad = dataclasses.replace(response, signature=flip(response.signature, index))
    with pytest.raises(HSLAuthError, match="response authentication failed"):
        alice.finish(wire(bad))


@pytest.mark.parametrize("index", [0, SIGNATURE_LEN // 2, -1])
def test_tampered_verify_signature_is_rejected(pair, index):
    alice, bob, _ = pair
    response = bob.respond(wire(alice.initiate(B)))
    verify, _ = alice.finish(wire(response))
    bad = dataclasses.replace(verify, signature=flip(verify.signature, index))
    with pytest.raises(HSLAuthError, match="verify authentication failed"):
        bob.complete(wire(bad))


def test_h1_invalid_response_does_not_cancel_pending_challenge(pair):
    alice, bob, _ = pair
    response = bob.respond(wire(alice.initiate(B)))
    bad = dataclasses.replace(response, signature=flip(response.signature))
    with pytest.raises(HSLAuthError):
        alice.finish(wire(bad))
    verify, s_alice = alice.finish(wire(response))
    assert bob.complete(wire(verify)).session_id == s_alice.session_id


def test_h1_invalid_verify_does_not_cancel_pending_session(pair):
    alice, bob, _ = pair
    response = bob.respond(wire(alice.initiate(B)))
    verify, s_alice = alice.finish(wire(response))
    bad = dataclasses.replace(verify, signature=flip(verify.signature))
    with pytest.raises(HSLAuthError):
        bob.complete(wire(bad))
    assert bob.complete(wire(verify)).session_id == s_alice.session_id


# --- swapped public keys -----------------------------------------------------------


def test_initiator_with_wrong_key_for_responder_rejects(provider, keys):
    clock = Clock()
    alice = engine(provider, keys, A, [B], clock, key_override={B: keys[M].public_key})
    bob = engine(provider, keys, B, [A], clock)
    response = bob.respond(wire(alice.initiate(B)))
    with pytest.raises(HSLAuthError, match="response authentication failed"):
        alice.finish(wire(response))


def test_responder_with_wrong_key_for_initiator_rejects(provider, keys):
    clock = Clock()
    alice = engine(provider, keys, A, [B], clock)
    bob = engine(provider, keys, B, [A], clock, key_override={A: keys[M].public_key})
    response = bob.respond(wire(alice.initiate(B)))
    # Key fingerprints are in T, so the mismatch is detected by alice first.
    with pytest.raises(HSLAuthError, match="response authentication failed"):
        alice.finish(wire(response))
    # Even if alice's signature reaches bob, it verifies neither under the
    # wrong key nor over bob's transcript.
    honest_bob = engine(provider, keys, B, [A], clock)
    honest_response = honest_bob.respond(wire(alice.initiate(B)))
    verify, _ = alice.finish(wire(honest_response))
    pending = honest_bob._pending_responder[honest_response.nonce_b]
    bob._pending_responder[honest_response.nonce_b] = pending
    with pytest.raises(HSLAuthError, match="verify authentication failed"):
        bob.complete(wire(verify))


def test_impersonated_responder_with_own_key_is_rejected(provider, keys):
    """Mallory answers as bob, signing with her own (valid) ML-DSA-65 key."""
    clock = Clock()
    alice = engine(provider, keys, A, [B], clock)
    fake_bob = HSLAuthV2Engine(
        B, keys[M], {A: keys[A].public_key}, provider, clock=clock
    )
    response = fake_bob.respond(wire(alice.initiate(B)))
    with pytest.raises(HSLAuthError, match="response authentication failed"):
        alice.finish(wire(response))


def test_impersonated_initiator_with_own_key_is_rejected(provider, keys):
    clock = Clock()
    fake_alice = HSLAuthV2Engine(A, keys[M], {B: keys[B].public_key}, provider, clock=clock)
    bob = engine(provider, keys, B, [A], clock)
    challenge = fake_alice.initiate(B)
    response = bob.respond(wire(challenge))
    # Bob's transcript binds alice's real key, so mallory cannot even verify
    # bob's response under her own key fingerprint.
    with pytest.raises(HSLAuthError, match="response authentication failed"):
        fake_alice.finish(wire(response))
    # Mallory signs bob's real transcript with her key: still rejected.
    fields = v2.transcript_fields(
        bob.config, challenge, B, response.sig_alg, response.phase_slot,
        response.nonce_b, keys[A].public_key, keys[B].public_key,
    )
    body = v2.encode_transcript(fields) + pqc.lp(response.signature)
    forged = provider.sign_transcript(v2.signed_message(LABEL_VERIFY, body), keys[M].secret_key)
    with pytest.raises(HSLAuthError, match="verify authentication failed"):
        bob.complete(wire(Verify(nonce_b=response.nonce_b, signature=forged)))


def test_unregistered_peer_is_rejected(provider, keys):
    clock = Clock()
    alice = engine(provider, keys, A, [B, C], clock)
    bob = engine(provider, keys, B, [A], clock)  # carol not registered at bob
    carol = engine(provider, keys, C, [B], clock)
    with pytest.raises(HSLAuthError, match="no registered public key"):
        bob.respond(wire(carol.initiate(B)))
    with pytest.raises(HSLAuthError, match="no registered public key"):
        alice.initiate(M)


# --- transcript altered in each field ----------------------------------------------


def test_transcript_fields_cover_all_message_fields():
    assert set(TRANSCRIPT_FIELDS) >= {
        "protocol_id", "f0", "base",
        "initiator_id", "initiator_sig_alg", "initiator_key_fp",
        "initiator_slot", "nonce_a", "timestamp",
        "responder_id", "responder_sig_alg", "responder_key_fp",
        "responder_slot", "nonce_b",
    }


@pytest.mark.parametrize("name", TRANSCRIPT_FIELDS)
@pytest.mark.parametrize("label", [LABEL_RESPONSE, LABEL_VERIFY])
def test_signature_breaks_when_any_transcript_field_changes(pair, provider, keys, name, label):
    alice, bob, _ = pair
    challenge = alice.initiate(B)
    fields = v2.transcript_fields(
        alice.config, challenge, B, v2.SIG_ALG_ML_DSA_65, bob.phase_slot,
        b"\x22" * NONCE_LEN, keys[A].public_key, keys[B].public_key,
    )
    honest = v2.encode_transcript(fields)
    signature = provider.sign_transcript(v2.signed_message(label, honest), keys[B].secret_key)
    assert provider.verify_transcript(
        v2.signed_message(label, honest), signature, keys[B].public_key
    )
    for altered_value in (flip(fields[name]), fields[name] + b"\x00"):
        altered = v2.encode_transcript({**fields, name: altered_value})
        assert altered != honest
        assert not provider.verify_transcript(
            v2.signed_message(label, altered), signature, keys[B].public_key
        )


def _expect_rejection(alice, bob, challenge_fn=None, response_fn=None, verify_fn=None):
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
    "initiator_id": lambda c: dataclasses.replace(c, initiator_id=C, phase_slot=harmonic_phase_slot(C, 12)),
    "phase_slot": lambda c: dataclasses.replace(c, phase_slot=(c.phase_slot + 1) % 12),
    "nonce_a": lambda c: dataclasses.replace(c, nonce_a=flip(c.nonce_a)),
    "timestamp": lambda c: dataclasses.replace(c, timestamp=c.timestamp - 1),
    "sig_alg": lambda c: dataclasses.replace(c, sig_alg=2),
}

RESPONSE_TAMPERING = {
    "responder_id": lambda r: dataclasses.replace(r, responder_id=C, phase_slot=harmonic_phase_slot(C, 12)),
    "phase_slot": lambda r: dataclasses.replace(r, phase_slot=(r.phase_slot + 1) % 12),
    "nonce_a": lambda r: dataclasses.replace(r, nonce_a=flip(r.nonce_a)),
    "nonce_b": lambda r: dataclasses.replace(r, nonce_b=flip(r.nonce_b)),
    "signature": lambda r: dataclasses.replace(r, signature=flip(r.signature)),
    "sig_alg": lambda r: dataclasses.replace(r, sig_alg=2),
}

VERIFY_TAMPERING = {
    "nonce_b": lambda v: dataclasses.replace(v, nonce_b=flip(v.nonce_b)),
    "signature": lambda v: dataclasses.replace(v, signature=flip(v.signature)),
}


@pytest.mark.parametrize("name", sorted(CHALLENGE_TAMPERING))
def test_tampered_challenge_in_transit_is_rejected(pair, name):
    alice, bob, _ = pair
    _expect_rejection(alice, bob, challenge_fn=CHALLENGE_TAMPERING[name])


def test_timestamp_tampering_is_caught_by_signature(pair):
    """A shifted timestamp passes bob's window check but breaks bob's signature."""
    alice, bob, _ = pair
    challenge = alice.initiate(B)
    response = bob.respond(wire(dataclasses.replace(challenge, timestamp=challenge.timestamp - 1)))
    with pytest.raises(HSLAuthError, match="response authentication failed"):
        alice.finish(wire(response))


def test_initiator_id_substitution_is_caught_by_signature(provider, keys):
    """Challenge relabelled as carol's: bob accepts and signs, alice rejects."""
    clock = Clock()
    alice = engine(provider, keys, A, [B, C], clock)
    bob = engine(provider, keys, B, [A, C], clock)
    challenge = alice.initiate(B)
    forged = dataclasses.replace(challenge, initiator_id=C, phase_slot=harmonic_phase_slot(C, 12))
    response = bob.respond(wire(forged))
    with pytest.raises(HSLAuthError, match="response authentication failed"):
        alice.finish(wire(response))


@pytest.mark.parametrize("name", sorted(RESPONSE_TAMPERING))
def test_tampered_response_in_transit_is_rejected(pair, name):
    alice, bob, _ = pair
    _expect_rejection(alice, bob, response_fn=RESPONSE_TAMPERING[name])


@pytest.mark.parametrize("name", sorted(VERIFY_TAMPERING))
def test_tampered_verify_in_transit_is_rejected(pair, name):
    alice, bob, _ = pair
    _expect_rejection(alice, bob, verify_fn=VERIFY_TAMPERING[name])


def test_wrong_context_f0_is_rejected(provider, keys):
    clock = Clock()
    alice = engine(provider, keys, A, [B], clock)
    bob = engine(provider, keys, B, [A], clock, config=HSLAuthV2Config(f0=441.0))
    response = bob.respond(wire(alice.initiate(B)))
    with pytest.raises(HSLAuthError, match="response authentication failed"):
        alice.finish(wire(response))


# --- replay ------------------------------------------------------------------------


def test_replayed_challenge_is_rejected(pair):
    alice, bob, _ = pair
    challenge = wire(alice.initiate(B))
    bob.respond(challenge)
    with pytest.raises(HSLAuthError, match="replayed"):
        bob.respond(challenge)


def test_r01_tampered_challenge_does_not_block_legitimate_one(pair):
    """A forged copy of message 1 reusing nonce_A must not poison the replay registry."""
    alice, bob, _ = pair
    legit = wire(alice.initiate(B))
    forged = dataclasses.replace(legit, timestamp=legit.timestamp - 1)
    forged_response = wire(bob.respond(wire(forged)))
    with pytest.raises(HSLAuthError, match="response authentication failed"):
        alice.finish(forged_response)
    response = wire(bob.respond(legit))
    verify, s_alice = alice.finish(response)
    s_bob = bob.complete(wire(verify))
    assert s_alice.session_id == s_bob.session_id
    with pytest.raises(HSLAuthError, match="replayed"):
        bob.respond(legit)


def test_r02_signing_failure_does_not_record_challenge(pair, monkeypatch):
    """If producing the response fails, the challenge must not be marked as seen."""
    alice, bob, _ = pair
    challenge = wire(alice.initiate(B))

    def broken_sign(label, body):
        raise RuntimeError("backend failure")

    with monkeypatch.context() as m:
        m.setattr(bob, "_sign", broken_sign)
        with pytest.raises(RuntimeError):
            bob.respond(challenge)
    assert not bob._seen and not bob._pending_responder
    verify, s_alice = alice.finish(wire(bob.respond(challenge)))
    assert bob.complete(wire(verify)).session_id == s_alice.session_id


def test_verify_signature_is_bound_to_the_exact_response_signature(pair, provider, keys):
    """sigma_A covers T || lp(sigma_B): another valid sigma_B for the same T is not accepted."""
    alice, bob, _ = pair
    challenge = alice.initiate(B)
    transcript = v2.encode_transcript(v2.transcript_fields(
        alice.config, challenge, B, v2.SIG_ALG_ML_DSA_65, bob.phase_slot,
        b"\x33" * NONCE_LEN, keys[A].public_key, keys[B].public_key,
    ))
    sig_b1 = provider.sign_transcript(v2.signed_message(LABEL_RESPONSE, transcript), keys[B].secret_key)
    sig_b2 = provider.sign_transcript(v2.signed_message(LABEL_RESPONSE, transcript), keys[B].secret_key)
    if sig_b1 == sig_b2:  # deterministic signing: build a distinct sigma_B by flipping a byte
        sig_b2 = flip(sig_b1)
    sig_a = provider.sign_transcript(
        v2.signed_message(LABEL_VERIFY, transcript + v2._lp(sig_b1)), keys[A].secret_key
    )
    assert provider.verify_transcript(
        v2.signed_message(LABEL_VERIFY, transcript + v2._lp(sig_b1)), sig_a, keys[A].public_key
    )
    assert not provider.verify_transcript(
        v2.signed_message(LABEL_VERIFY, transcript + v2._lp(sig_b2)), sig_a, keys[A].public_key
    )


def test_replayed_response_is_rejected(pair):
    alice, bob, _ = pair
    response = bob.respond(wire(alice.initiate(B)))
    alice.finish(wire(response))
    with pytest.raises(HSLAuthError, match="no pending challenge"):
        alice.finish(wire(response))


def test_replayed_verify_is_rejected(pair):
    alice, bob, _ = pair
    _, _, verify, _, _ = full_handshake(alice, bob)
    with pytest.raises(HSLAuthError, match="no pending session"):
        bob.complete(wire(verify))


def test_old_verify_cannot_complete_a_new_session(pair):
    alice, bob, _ = pair
    _, _, old_verify, _, _ = full_handshake(alice, bob)
    response = bob.respond(wire(alice.initiate(B)))
    replay = Verify(nonce_b=response.nonce_b, signature=old_verify.signature)
    with pytest.raises(HSLAuthError, match="verify authentication failed"):
        bob.complete(wire(replay))


def test_stale_challenge_is_rejected(pair):
    alice, bob, clock = pair
    challenge = alice.initiate(B)
    clock.t += 61
    with pytest.raises(HSLAuthError, match="outside window"):
        bob.respond(wire(challenge))


def test_expired_pending_states_are_rejected(pair):
    alice, bob, clock = pair
    response = bob.respond(wire(alice.initiate(B)))
    clock.t += 61
    with pytest.raises(HSLAuthError, match="no pending challenge"):
        alice.finish(wire(response))
    clock.t -= 61
    response = bob.respond(wire(alice.initiate(B)))
    verify, _ = alice.finish(wire(response))
    clock.t += 61
    with pytest.raises(HSLAuthError, match="no pending session"):
        bob.complete(wire(verify))


# --- out-of-order messages ----------------------------------------------------------


def test_verify_before_response_is_rejected(pair):
    alice, bob, _ = pair
    alice.initiate(B)
    forged = Verify(nonce_b=b"\x00" * NONCE_LEN, signature=b"\x00" * SIGNATURE_LEN)
    with pytest.raises(HSLAuthError, match="no pending session"):
        bob.complete(wire(forged))


def test_response_without_challenge_is_rejected(pair, provider, keys):
    alice, bob, clock = pair
    other = engine(provider, keys, A, [B], clock)  # challenge from another alice instance
    response = bob.respond(wire(other.initiate(B)))
    with pytest.raises(HSLAuthError, match="no pending challenge"):
        alice.finish(wire(response))


def test_wrong_message_type_is_rejected(pair):
    alice, bob, _ = pair
    challenge, response, verify, *_ = full_handshake(alice, bob)
    with pytest.raises(HSLAuthError, match="unexpected message type"):
        Response.from_bytes(challenge.to_bytes())
    with pytest.raises(HSLAuthError, match="unexpected message type"):
        Verify.from_bytes(response.to_bytes())
    with pytest.raises(HSLAuthError, match="unexpected message type"):
        Challenge.from_bytes(verify.to_bytes())


def test_v1_messages_are_rejected_by_v2(pair):
    from hsl import hsl_auth_v1 as v1

    psk = v1.generate_psk()
    v1_challenge = v1.HSLAuthEngine(A, psk).initiate(B)
    with pytest.raises(HSLAuthError, match="unsupported protocol version"):
        Challenge.from_bytes(v1_challenge.to_bytes())


# --- direction swap ----------------------------------------------------------------


def test_directional_labels_are_distinct():
    labels = {LABEL_RESPONSE, LABEL_VERIFY, v2.LABEL_SESSION}
    assert len(labels) == 3
    assert v2.signed_message(LABEL_RESPONSE, b"x") != v2.signed_message(LABEL_VERIFY, b"x")


def test_response_signature_cannot_be_used_as_verify(pair):
    alice, bob, _ = pair
    response = bob.respond(wire(alice.initiate(B)))
    alice.finish(wire(response))
    misused = Verify(nonce_b=response.nonce_b, signature=response.signature)
    with pytest.raises(HSLAuthError, match="verify authentication failed"):
        bob.complete(wire(misused))


def test_signature_under_one_label_fails_under_the_other(provider, keys):
    body = b"same-body"
    sig = provider.sign_transcript(v2.signed_message(LABEL_RESPONSE, body), keys[A].secret_key)
    assert not provider.verify_transcript(
        v2.signed_message(LABEL_VERIFY, body), sig, keys[A].public_key
    )


def test_role_swap_signature_is_rejected(provider, keys):
    """Alice's signature made as responder cannot authenticate her as initiator."""
    clock = Clock()
    alice = engine(provider, keys, A, [B], clock)
    bob = engine(provider, keys, B, [A], clock)
    # Session 1: bob initiates, alice responds (alice signs under L_RESP).
    bob_challenge = bob.initiate(A)
    alice_response = alice.respond(wire(bob_challenge))
    # Session 2: alice initiates, bob responds; attacker replaces alice's verify
    # signature with her responder signature from session 1.
    response = bob.respond(wire(alice.initiate(B)))
    misused = Verify(nonce_b=response.nonce_b, signature=alice_response.signature)
    with pytest.raises(HSLAuthError, match="verify authentication failed"):
        bob.complete(wire(misused))


def test_reflection_of_own_challenge_is_rejected(provider, keys):
    alice = engine(provider, keys, A, [B])
    with pytest.raises(HSLAuthError, match="own identifier"):
        alice.respond(wire(alice.initiate(B)))


def test_response_from_unexpected_peer_is_rejected(provider, keys):
    clock = Clock()
    alice = engine(provider, keys, A, [B, C], clock)
    carol = engine(provider, keys, C, [A], clock)
    response = carol.respond(wire(alice.initiate(B)))
    with pytest.raises(HSLAuthError, match="unexpected peer"):
        alice.finish(wire(response))


# --- only ML-DSA-65 is accepted ----------------------------------------------------


def test_engine_refuses_provider_with_other_signature_algorithm(keys):
    slh = pqc.PQCProvider(sig="SLH-DSA-SHA2-128s")
    with pytest.raises(HSLAuthError, match="requires ML-DSA-65"):
        HSLAuthV2Engine(A, keys[A], {B: keys[B].public_key}, slh)


@pytest.mark.parametrize("code", [0, 2, 3, 255])
def test_other_algorithm_codes_are_refused_on_the_wire(pair, code):
    alice, bob, _ = pair
    challenge = alice.initiate(B)
    raw = bytearray(challenge.to_bytes())
    raw[2] = code
    with pytest.raises(HSLAuthError, match="unsupported signature algorithm"):
        Challenge.from_bytes(bytes(raw))
    with pytest.raises(HSLAuthError, match="unsupported signature algorithm"):
        bob.respond(dataclasses.replace(challenge, sig_alg=code))
    response = bob.respond(wire(alice.initiate(B)))
    raw = bytearray(response.to_bytes())
    raw[2] = code
    with pytest.raises(HSLAuthError, match="unsupported signature algorithm"):
        Response.from_bytes(bytes(raw))
    with pytest.raises(HSLAuthError, match="unsupported signature algorithm"):
        alice.finish(dataclasses.replace(response, sig_alg=code))


def test_non_ml_dsa_65_keys_are_refused(provider, keys):
    slh_pk = b"\x01" * 32  # SLH-DSA-SHA2-128s public key length
    with pytest.raises(HSLAuthError, match="public key"):
        HSLAuthV2Engine(A, keys[A], {B: slh_pk}, provider)
    bad_kp = pqc.Keypair(public_key=slh_pk, secret_key=b"\x01" * 64)
    with pytest.raises(HSLAuthError, match="public key"):
        HSLAuthV2Engine(A, bad_kp, {B: keys[B].public_key}, provider)


def test_signature_of_other_length_is_refused(pair):
    alice, bob, _ = pair
    response = bob.respond(wire(alice.initiate(B)))
    raw = response.to_bytes()
    with pytest.raises(HSLAuthError):
        Response.from_bytes(raw + b"\x00" * (7856 - SIGNATURE_LEN))  # SLH-DSA size
    with pytest.raises(HSLAuthError, match="signature must be 3309 bytes"):
        alice.finish(dataclasses.replace(response, signature=response.signature[:-1]))
    # pending challenge survives the malformed attempt
    alice.finish(wire(response))


# --- framing and hygiene -----------------------------------------------------------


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
    *_, s_alice, _ = full_handshake(alice, bob)
    text = repr(alice) + repr(s_alice)
    assert keys[A].secret_key.hex()[:32] not in text
    assert s_alice.session_id.hex() not in text


def test_engine_rejects_self_in_peer_keys(provider, keys):
    with pytest.raises(HSLAuthError, match="itself"):
        HSLAuthV2Engine(A, keys[A], {A: keys[A].public_key}, provider)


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
