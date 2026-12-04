"""State capacity regressions for HSL Auth v2 with the real PQC provider."""

from concurrent.futures import Future
from dataclasses import asdict, replace
from functools import partial
from math import inf, nextafter
from threading import Barrier, Thread

import pytest

from test_hsl_auth_v2 import (
    A, B, C, Clock, HSLAuthError, engine, flip, keys, provider, pytestmark, v2, wire,
)

from hsl.hsl_auth_v2 import HSLCapacityError, HSLAuthV2Capacity, HSLAuthV2Config, HSLAuthV2Occupancy


@pytest.fixture
def nodes(provider, keys):
    clock = Clock()

    def build(capacity):
        config = HSLAuthV2Config(capacity=capacity)
        alice = engine(provider, keys, A, [B, C], clock, config)
        bob = engine(provider, keys, B, [A, C], clock, config)
        carol = engine(provider, keys, C, [A, B], clock, config)
        return alice, bob, carol, clock

    return build


@pytest.mark.parametrize("field", tuple(asdict(HSLAuthV2Capacity())))
@pytest.mark.parametrize("value", [0, -1, 1.5, True, False, "2"])
def test_capacity_requires_positive_integers(field, value):
    with pytest.raises(HSLAuthError, match=rf"^{field} must be a positive integer$"):
        HSLAuthV2Capacity(**{field: value})


@pytest.mark.parametrize(("limits", "message"), [
    ({"pending_initiator_per_peer": 129}, "pending_initiator_per_peer must not exceed"),
    ({"pending_responder_per_peer": 129}, "pending_responder_per_peer must not exceed"),
    ({"seen_per_peer": 513}, "seen_per_peer must not exceed"),
    ({"seen": 127}, "seen must be at least pending_responder"),
    ({"seen_per_peer": 15}, "seen_per_peer must be at least pending_responder_per_peer"),
])
def test_capacity_requires_coherent_limits(limits, message):
    with pytest.raises(HSLAuthError, match=message):
        HSLAuthV2Capacity(**limits)


def test_capacity_remains_compatible_with_legacy_config_and_errors():
    config = HSLAuthV2Config(440.0, 12, 30)
    assert config.capacity == HSLAuthV2Capacity()
    configured = HSLAuthV2Capacity(1, 1, 1, 1, 1, 1)
    assert HSLAuthV2Config(capacity=configured).capacity is configured
    with pytest.raises(HSLAuthError, match="capacity must be an HSLAuthV2Capacity"):
        HSLAuthV2Config(capacity=None)
    assert issubclass(HSLCapacityError, HSLAuthError)


def test_initiator_enforces_global_and_expected_peer_limits(nodes):
    capacity = HSLAuthV2Capacity(pending_initiator=3, pending_initiator_per_peer=2)
    alice, _, _, _ = nodes(capacity)
    alice.initiate(B)
    alice.initiate(B)
    with pytest.raises(HSLCapacityError, match=r"pending_initiator capacity exhausted \(per identity\)"):
        alice.initiate(B)
    assert alice.occupancy().pending_initiator == 2
    alice.initiate(C)
    with pytest.raises(HSLAuthError, match=r"pending_initiator capacity exhausted \(global\)") as exc:
        alice.initiate(C)
    assert isinstance(exc.value, HSLCapacityError)
    assert alice.occupancy().pending_initiator == 3


@pytest.mark.parametrize(("resource", "scope"), [
    ("pending_responder", "global"), ("pending_responder", "per identity"),
    ("seen", "global"), ("seen", "per identity"),
])
def test_responder_limits_reject_before_signing(nodes, provider, monkeypatch, resource, scope):
    per_peer = 1 if scope == "per identity" else 2
    total = 3 if scope == "per identity" else 2
    capacity = HSLAuthV2Capacity(
        pending_responder=total, pending_responder_per_peer=per_peer,
        seen=total, seen_per_peer=per_peer,
    )
    alice, bob, carol, _ = nodes(capacity)
    signatures = _count_real_signatures(provider, monkeypatch)
    _fill_responder(alice, bob, carol, resource, scope)
    before = bob.occupancy()
    signed_before = len(signatures)
    assert signed_before > 0
    with pytest.raises(HSLCapacityError) as exc:
        bob.respond(wire(alice.initiate(B)))
    assert str(exc.value) == f"{resource} capacity exhausted ({scope})"
    assert len(signatures) == signed_before
    assert bob.occupancy() == before


def _fill_responder(alice, bob, carol, resource, scope):
    initiators = (alice,) if scope == "per identity" else (alice, carol)
    for initiator in initiators:
        response = bob.respond(wire(initiator.initiate(B)))
        if resource == "seen":
            proof, _ = initiator.finish(wire(response))
            bob.complete(wire(proof))


def _count_real_signatures(provider, monkeypatch):
    results = []
    sign = provider.sign_transcript

    def record(message, key):
        signature = sign(message, key)
        results.append(len(signature))
        return signature

    monkeypatch.setattr(provider, "sign_transcript", record)
    return results


def test_signature_failure_leaves_both_admission_slots_available(nodes, provider, monkeypatch):
    alice, bob, _, _ = nodes(HSLAuthV2Capacity(1, 1, 1, 1, 1, 1))
    challenge = wire(alice.initiate(B))
    empty = bob.occupancy()

    def fail_signing(*args):
        raise RuntimeError("injected provider failure")

    with monkeypatch.context() as patch:
        patch.setattr(provider, "sign_transcript", fail_signing)
        with pytest.raises(RuntimeError, match="injected provider failure"):
            bob.respond(challenge)
    assert bob.occupancy() == empty
    assert bob.respond(challenge).nonce_a == challenge.nonce_a
    assert bob.occupancy() == replace(empty, pending_responder=1, seen=1)


def test_saturated_engines_preserve_and_complete_valid_pending_sessions(nodes):
    capacity = HSLAuthV2Capacity(1, 1, 1, 1, 1, 1)
    alice, bob, _, _ = nodes(capacity)
    challenge = wire(alice.initiate(B))
    response = wire(bob.respond(challenge))
    with pytest.raises(HSLAuthError, match="response authentication failed"):
        alice.finish(replace(response, signature=flip(response.signature)))
    assert alice.occupancy().pending_initiator == 1
    proof, accepted_i = alice.finish(response)
    assert alice.occupancy().pending_initiator == 0
    new_challenge = wire(alice.initiate(B))

    with pytest.raises(HSLAuthError, match="verify authentication failed"):
        bob.complete(replace(proof, signature=flip(proof.signature)))
    assert bob.occupancy().pending_responder == 1
    assert bob.complete(wire(proof)).session_id == accepted_i.session_id
    assert bob.occupancy() == HSLAuthV2Occupancy(0, 0, 1, capacity)
    with pytest.raises(HSLCapacityError, match="seen capacity exhausted"):
        bob.respond(new_challenge)
    with pytest.raises(HSLAuthError, match="replayed challenge"):
        bob.respond(challenge)


def test_expiration_reclaims_initiator_and_responder_pending_slots(nodes):
    capacity = HSLAuthV2Capacity(1, 1, 1, 1, 2, 2)
    alice, bob, _, clock = nodes(capacity)
    first = wire(alice.initiate(B))
    bob.respond(first)
    clock.t += alice.config.timestamp_window + 1
    second = wire(alice.initiate(B))
    assert second.nonce_a != first.nonce_a
    assert bob.respond(second).nonce_a == second.nonce_a
    assert alice.occupancy().pending_initiator == 1
    assert bob.occupancy() == HSLAuthV2Occupancy(0, 1, 1, capacity)


def _race(calls):
    gate = Barrier(len(calls) + 1, timeout=5)

    def run(result, call):
        try:
            gate.wait()
            result.set_result(call())
        except Exception as error:
            result.set_exception(error)

    results = [Future() for _ in calls]
    for result, call in zip(results, calls):
        Thread(target=run, args=(result, call), daemon=True).start()
    gate.wait()
    return results


@pytest.mark.parametrize("role", ["initiator", "responder"])
def test_concurrent_admission_has_one_winner(nodes, role):
    capacity = HSLAuthV2Capacity(pending_responder=1, pending_responder_per_peer=1)
    if role == "initiator":
        capacity = replace(capacity, pending_initiator=1, pending_initiator_per_peer=1)
    alice, bob, _, _ = nodes(capacity)
    count = 8
    if role == "initiator":
        calls = [partial(alice.initiate, B)] * count
        motor = alice
        expected = HSLAuthV2Occupancy(1, 0, 0, capacity)
    else:
        calls = [partial(bob.respond, wire(alice.initiate(B))) for _ in range(count)]
        motor = bob
        expected = HSLAuthV2Occupancy(0, 1, 1, capacity)

    results = _race(calls)
    _assert_single_admission(results, f"pending_{role}")
    assert motor.occupancy() == expected


def _assert_single_admission(results, resource):
    accepted = 0
    for result in results:
        try:
            result.result(timeout=5)
        except HSLCapacityError as error:
            assert str(error) == f"{resource} capacity exhausted (global)"
        else:
            accepted += 1
    assert accepted == 1


def test_declared_identity_quota_is_checked_before_peer_authentication(nodes):
    alice, bob, carol, clock = nodes(HSLAuthV2Capacity(
        pending_responder=2, pending_responder_per_peer=1,
    ))
    # M1 has only public fields. This fixture needs no initiator signing operation.
    declared = wire(v2.Challenge(A, alice.phase_slot, bytes(v2.NONCE_LEN), int(clock())))
    assert bob.respond(declared).nonce_a == declared.nonce_a
    with pytest.raises(HSLCapacityError, match=r"pending_responder capacity exhausted \(per identity\)"):
        bob.respond(wire(alice.initiate(B)))
    other = wire(carol.initiate(B))
    assert bob.respond(other).nonce_a == other.nonce_a
    assert bob.occupancy().pending_responder == 2


def test_seen_releases_capacity_only_after_two_windows(nodes):
    capacity = HSLAuthV2Capacity(1, 1, 1, 1, 1, 1)
    alice, bob, carol, clock = nodes(capacity)
    clock.t = 1024.0
    challenge = wire(alice.initiate(B))
    window = bob.config.timestamp_window
    clock.t -= window
    bob.respond(challenge)
    clock.t += 2 * window
    other = wire(carol.initiate(B))
    with pytest.raises(HSLCapacityError, match="seen capacity exhausted"):
        bob.respond(other)
    with pytest.raises(HSLAuthError, match="replayed challenge"):
        bob.respond(challenge)
    assert bob.occupancy() == HSLAuthV2Occupancy(0, 0, 1, capacity)
    clock.t = nextafter(clock.t, inf)
    assert bob.respond(other).nonce_a == other.nonce_a


def test_occupancy_is_a_physical_snapshot_without_cryptographic_fields(nodes):
    capacity = HSLAuthV2Capacity()
    alice, bob, _, clock = nodes(capacity)
    challenge = wire(alice.initiate(B))
    bob.respond(challenge)
    clock.t += 2 * bob.config.timestamp_window + 1
    assert alice.occupancy() == HSLAuthV2Occupancy(1, 0, 0, capacity)
    snapshot = bob.occupancy()
    assert asdict(snapshot) == {
        "pending_initiator": 0, "pending_responder": 1, "seen": 1,
        "capacity": asdict(capacity),
    }
    assert bob.occupancy() == snapshot
    with pytest.raises(HSLAuthError, match="challenge timestamp outside window"):
        bob.respond(challenge)
    assert bob.occupancy() == HSLAuthV2Occupancy(0, 0, 0, capacity)
