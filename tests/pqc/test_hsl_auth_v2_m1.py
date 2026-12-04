"""HSL Auth v2 integration tests with the real ML-DSA-65 backend."""

from dataclasses import replace
from hashlib import sha256
from math import inf, nextafter
from queue import Queue
from threading import Barrier, Thread

import pytest

from test_hsl_auth_v2 import (
    A, B, C, Clock, HSLAuthError, Verify, engine, full_handshake, keys, pair,
    pqc, provider, pytestmark, v2, wire,
)


def _response_with_second_signature(alice, bob, provider, keys):
    challenge = wire(alice.initiate(B))
    original = wire(bob.respond(challenge))
    transcript = v2.encode_transcript(v2.transcript_fields(
        alice.config, challenge, B, original.sig_alg, original.phase_slot,
        original.nonce_b, alice.public_key, bob.public_key,
    ))
    message = v2.signed_message(v2.LABEL_RESPONSE, transcript)
    assert provider.verify_transcript(message, original.signature, bob.public_key)
    for _ in range(8):
        alternate = provider.sign_transcript(message, keys[B].secret_key)
        assert provider.verify_transcript(message, alternate, bob.public_key)
        if alternate != original.signature:
            return original, wire(replace(original, signature=alternate)), transcript
    pytest.fail("NOT TESTED: liboqs produced no distinct valid signature in eight attempts")


def test_complete_binds_exact_valid_response_signature(pair, provider, keys):
    alice, bob, _ = pair
    original, alternate, transcript = _response_with_second_signature(alice, bob, provider, keys)
    verify, initiated = alice.finish(alternate)
    assert initiated.peer_id == B

    alternate_body = transcript + pqc.lp(alternate.signature)
    original_body = transcript + pqc.lp(original.signature)
    assert provider.verify_transcript(
        v2.signed_message(v2.LABEL_VERIFY, alternate_body), verify.signature, alice.public_key,
    )
    assert not provider.verify_transcript(
        v2.signed_message(v2.LABEL_VERIFY, original_body), verify.signature, alice.public_key,
    )
    with pytest.raises(HSLAuthError, match="verify authentication failed"):
        bob.complete(wire(verify))

    # Sign the original body with A's test key to check the same pending entry.
    original_proof = provider.sign_transcript(
        v2.signed_message(v2.LABEL_VERIFY, original_body), keys[A].secret_key,
    )
    legitimate = wire(Verify(original.nonce_b, original_proof))
    assert bob.complete(legitimate).peer_id == A
    with pytest.raises(HSLAuthError, match="no pending session"):
        bob.complete(legitimate)


def _without_response_signature(label, body):
    if label == v2.LABEL_VERIFY:
        return body[:-(4 + v2.SIGNATURE_LEN)]
    return body


def _mutate_finish(patch, alice):
    sign = alice._sign

    def sign_without_binding(label, body):
        return sign(label, _without_response_signature(label, body))

    patch.setattr(alice, "_sign", sign_without_binding)


def test_mutation_a_finish_alone_breaks_legitimate_handshake(pair, monkeypatch):
    alice, bob, _ = pair
    with monkeypatch.context() as patch:
        _mutate_finish(patch, alice)
        with pytest.raises(HSLAuthError, match="verify authentication failed"):
            full_handshake(alice, bob)

    *_, initiator, responder = full_handshake(alice, bob)
    assert initiator.session_id == responder.session_id


def test_mutation_b_both_roles_accept_second_signature(pair, provider, keys, monkeypatch):
    alice, bob, _ = pair
    verify_original = bob._verify

    def verify_without_binding(label, body, signature, public_key):
        return verify_original(
            label, _without_response_signature(label, body), signature, public_key,
        )

    with monkeypatch.context() as patch:
        _mutate_finish(patch, alice)
        patch.setattr(bob, "_verify", verify_without_binding)
        *_, initiator, responder = full_handshake(alice, bob)
        assert initiator.session_id == responder.session_id

        _, alternate, _ = _response_with_second_signature(alice, bob, provider, keys)
        proof, initiator = alice.finish(alternate)
        responder = bob.complete(wire(proof))
        assert (initiator.peer_id, responder.peer_id) == (B, A)
        assert initiator.session_id != responder.session_id

    _, alternate, _ = _response_with_second_signature(alice, bob, provider, keys)
    proof, _ = alice.finish(alternate)
    with pytest.raises(HSLAuthError, match="verify authentication failed"):
        bob.complete(wire(proof))


def test_concurrent_complete_consumes_pending_entry_once(pair):
    alice, bob, _ = pair
    proof, initiator = alice.finish(wire(bob.respond(wire(alice.initiate(B)))))
    proof = wire(proof)
    workers = 8
    start = Barrier(workers + 1, timeout=5)
    outcomes = Queue()

    def complete():
        try:
            start.wait()
            outcomes.put(bob.complete(proof))
        except Exception as error:
            outcomes.put(error)  # Propagate worker failures to the test thread.

    threads = [Thread(target=complete, daemon=True) for _ in range(workers)]
    for thread in threads:
        thread.start()
    start.wait()
    results = [outcomes.get(timeout=5) for _ in threads]
    for thread in threads:
        thread.join(timeout=5)
        assert not thread.is_alive()

    sessions = []
    rejections = 0
    for result in results:
        if isinstance(result, HSLAuthError):
            assert str(result) == "no pending session for this verify message"
            rejections += 1
        elif isinstance(result, Exception):
            raise result
        else:
            sessions.append(result)
    assert rejections == workers - 1
    assert len(sessions) == 1
    assert sessions[0].peer_id == A
    assert sessions[0].session_id == initiator.session_id
    with pytest.raises(HSLAuthError, match="no pending session"):
        bob.complete(proof)


def test_interleaved_sessions_preserve_authentication_and_pending_state(pair, provider, keys):
    alice, bob, clock = pair
    carol = engine(provider, keys, C, [A, B], clock)
    old_challenge, old_response, old_proof, old_session, _ = full_handshake(alice, bob)
    ab = wire(alice.initiate(B))
    ac = wire(alice.initiate(C))
    cb = wire(carol.initiate(B))

    response_cb = wire(bob.respond(cb))
    with pytest.raises(HSLAuthError, match="no pending challenge"):
        alice.finish(response_cb)
    proof_cb, init_cb = carol.finish(response_cb)
    with pytest.raises(HSLAuthError, match="no pending session"):
        carol.complete(wire(proof_cb))
    with pytest.raises(HSLAuthError, match="no pending challenge"):
        alice.finish(wire(old_response))
    with pytest.raises(HSLAuthError, match="replayed challenge"):
        bob.respond(wire(old_challenge))

    response_ab = wire(bob.respond(ab))
    response_ac = wire(carol.respond(ac))
    with pytest.raises(HSLAuthError, match="unexpected peer"):
        alice.finish(wire(replace(response_ac, nonce_a=ab.nonce_a)))
    with pytest.raises(HSLAuthError, match="no pending session"):
        bob.complete(wire(old_proof))
    wrong_proof = wire(replace(proof_cb, nonce_b=response_ab.nonce_b))
    with pytest.raises(HSLAuthError, match="verify authentication failed"):
        bob.complete(wrong_proof)

    proof_ac, init_ac = alice.finish(response_ac)
    proof_ab, init_ab = alice.finish(response_ab)
    sessions = {
        (A, C): (init_ac, carol.complete(wire(proof_ac))),
        (C, B): (init_cb, bob.complete(wire(proof_cb))),
        (A, B): (init_ab, bob.complete(wire(proof_ab))),
    }
    for (initiator_id, responder_id), (initiator, responder) in sessions.items():
        assert (initiator.peer_id, responder.peer_id) == (responder_id, initiator_id)
        assert initiator.session_id == responder.session_id
    session_ids = {initiator.session_id for initiator, _ in sessions.values()}
    assert len(session_ids) == 3
    assert old_session.session_id not in session_ids

    for initiator, response in ((alice, response_ab), (alice, response_ac), (carol, response_cb)):
        with pytest.raises(HSLAuthError, match="no pending challenge"):
            initiator.finish(response)
    for responder, proof in ((bob, proof_ab), (carol, proof_ac), (bob, proof_cb)):
        with pytest.raises(HSLAuthError, match="no pending session"):
            responder.complete(wire(proof))


# Use integral wire timestamps and adjacent representable binary64 clock values.
EPOCH = 1024.0


@pytest.mark.parametrize("direction", [-1, 1], ids=["lower", "upper"])
@pytest.mark.parametrize("position", ["inside", "exact", "outside"])
def test_challenge_window_at_adjacent_clock_values(pair, direction, position):
    alice, bob, clock = pair
    clock.t = EPOCH
    challenge = wire(alice.initiate(B))
    limit = challenge.timestamp + direction * bob.config.timestamp_window
    if position == "inside":
        clock.t = nextafter(limit, EPOCH)
    elif position == "outside":
        clock.t = nextafter(limit, direction * inf)
    else:
        clock.t = limit

    if position == "outside":
        with pytest.raises(HSLAuthError, match="challenge timestamp outside window"):
            bob.respond(challenge)
    else:
        assert bob.respond(challenge).nonce_a == challenge.nonce_a


@pytest.mark.parametrize("position", ["inside", "exact", "outside"])
@pytest.mark.parametrize("role", ["initiator", "responder"])
def test_pending_state_at_adjacent_clock_values(pair, position, role):
    alice, bob, clock = pair
    clock.t = EPOCH
    response = wire(bob.respond(wire(alice.initiate(B))))
    if role == "initiator":
        consume, message = alice.finish, response
        expected_error = "no pending challenge"
    else:
        proof, _ = alice.finish(response)
        consume, message = bob.complete, wire(proof)
        expected_error = "no pending session"

    limit = EPOCH + alice.config.timestamp_window
    clock.t = {"inside": nextafter(limit, EPOCH), "exact": limit,
               "outside": nextafter(limit, inf)}[position]
    if position == "outside":
        with pytest.raises(HSLAuthError, match=expected_error):
            consume(message)
    else:
        consume(message)
        with pytest.raises(HSLAuthError, match=expected_error):
            consume(message)


def test_replay_record_survives_both_boundaries_and_expires(pair):
    alice, bob, clock = pair
    clock.t = EPOCH
    challenge = wire(alice.initiate(B))
    window = bob.config.timestamp_window
    lower = challenge.timestamp - window
    upper = challenge.timestamp + window
    record = (A, sha256(challenge.to_bytes()).digest())

    clock.t = lower
    bob.respond(challenge)
    assert bob._seen[record] == upper
    for time in (lower, nextafter(upper, lower), upper):
        clock.t = time
        with pytest.raises(HSLAuthError, match="replayed challenge"):
            bob.respond(challenge)
        assert record in bob._seen

    clock.t = nextafter(upper, inf)
    with pytest.raises(HSLAuthError, match="challenge timestamp outside window"):
        bob.respond(challenge)
    assert record not in bob._seen
