"""Loopback action tests use inert frames and do not load a cryptographic backend."""

import json
import socket
import subprocess
from hashlib import sha256
from pathlib import Path
from threading import Thread

import pytest

from lab.hsl_v2_dlt.actions import NAMES, apply_named, digest
from lab.hsl_v2_dlt.envelope import receive, send
from lab.hsl_v2_dlt.events import Events
from lab.hsl_v2_dlt.proxy import LOOPBACK, ReorderGate, relay

FRAME = b"\x01\x02laboratory-inert"
OTHER = b"\x01\x03laboratory-inert-b"
ATTEMPT = "attempt-r01"


class _Remote:
    def getpeername(self):
        return ("203.0.113.10", 9)

    def sendall(self, _data):
        raise AssertionError("a non-loopback socket was written")


def _events(tmp_path):
    return Events(tmp_path / "proxy.jsonl", "proxy", "R01")


def _rows(tmp_path):
    return [json.loads(line) for line in (tmp_path / "proxy.jsonl").read_text().splitlines()]


def _pair():
    left, right = socket.socketpair()
    left.settimeout(1)
    right.settimeout(1)
    return left, right


def _listen():
    listener = socket.socket()
    listener.bind((LOOPBACK, 0))
    listener.listen(1)
    listener.settimeout(2)
    return listener


def test_envelope_blob_is_unchanged():
    root = Path(__file__).resolve().parents[2]
    blob = subprocess.check_output(["git", "-C", str(root), "show", "HEAD:lab/hsl_v2_dlt/envelope.py"])
    assert blob == (root / "lab/hsl_v2_dlt/envelope.py").read_bytes()


def test_non_loopback_peer_is_not_written():
    with pytest.raises(ValueError, match="loopback"):
        apply_named("discard", _Remote(), FRAME, None, ATTEMPT, "c1", {})


@pytest.mark.parametrize("name", NAMES)
def test_each_action_records_attempt_and_does_not_invent_a_missing_digest(name, tmp_path):
    left, right = _pair()
    with left, right:
        frames = [FRAME, OTHER] if name == "reorder" else [FRAME]
        apply_named(name, right, FRAME, _events(tmp_path), ATTEMPT, "local",
                    {"frames": frames, "delay_s": 0, "parts": 2})
        if name != "discard":
            assert receive(left, 1)
    row = _rows(tmp_path)[0]
    assert row["action"] == name
    assert row["attempt_id"] == ATTEMPT
    assert row["connection_id"] == "local"
    assert row["physical_segmentation"] == "not_observed"
    assert row["sha256_before"] != "not_applicable" or name == "inject"
    assert row["sha256_after"] != "not_applicable" or name == "discard"
    if name == "inject":
        assert row["sha256_before"] == "not_applicable"
        assert row["sha256_after"] == digest(FRAME)
    if name == "discard":
        assert row["sha256_after"] == "not_applicable"
        assert row["sha256_before"] == sha256(FRAME).hexdigest()


def test_tamper_changes_the_bytes_on_the_wire(tmp_path):
    listener = _listen()
    with listener:
        client = socket.create_connection((LOOPBACK, listener.getsockname()[1]), timeout=1)
        upstream, _ = listener.accept()
        with client, upstream:
            apply_named("tamper", client, FRAME, _events(tmp_path), ATTEMPT, "c1", {})
            received = receive(upstream, 1)
    assert received != FRAME
    assert sha256(received).hexdigest() == _rows(tmp_path)[0]["sha256_after"]
    assert _rows(tmp_path)[0]["sha256_before"] == sha256(FRAME).hexdigest()


def test_delay_writes_only_after_the_declared_pause(tmp_path):
    listener = _listen()
    with listener:
        client = socket.create_connection((LOOPBACK, listener.getsockname()[1]), timeout=1)
        upstream, _ = listener.accept()
        with client, upstream:
            def pause(_seconds):
                upstream.settimeout(0)
                with pytest.raises(BlockingIOError):
                    upstream.recv(1)
                upstream.settimeout(1)

            apply_named("delay", client, FRAME, _events(tmp_path), ATTEMPT, "c1",
                        {"delay_s": 0, "pause": pause})
            assert receive(upstream, 1) == FRAME
    assert _rows(tmp_path)[0]["delay_s"] == 0


def test_reorder_duplicate_and_segment_deliver_the_recorded_bytes(tmp_path):
    left, right = _pair()
    events = _events(tmp_path)
    with left, right:
        apply_named("reorder", right, FRAME, events, ATTEMPT, "c1", {"frames": [FRAME, OTHER]})
        assert receive(left, 1) == OTHER
        assert receive(left, 1) == FRAME
        apply_named("duplicate", right, FRAME, events, ATTEMPT, "c1", {})
        assert receive(left, 1) == FRAME
        assert receive(left, 1) == FRAME
        apply_named("segment", right, FRAME, events, ATTEMPT, "c1", {"parts": 3})
        assert receive(left, 1) == FRAME
    segment = [row for row in _rows(tmp_path) if row["action"] == "segment"][0]
    assert len(segment["writes"]) >= 2
    assert sum(segment["writes"]) == 4 + len(FRAME)


def test_relay_fault_discard_transmits_no_payload(tmp_path):
    listener = _listen()
    left, right = _pair()
    events = _events(tmp_path)
    with listener, left, right:
        worker = Thread(target=relay, args=(right, listener.getsockname()[1], events, {
            "timeout": 0.3, "fault": "discard", "attempt_id": ATTEMPT, "target_msg": 1,
        }), daemon=True)
        worker.start()
        send(left, FRAME)
        upstream, _ = listener.accept()
        worker.join(2)
        with upstream:
            upstream.settimeout(0.2)
            assert upstream.recv(1) == b""
    discarded = [row for row in _rows(tmp_path) if row.get("action") == "discard"][0]
    assert discarded["sha256_before"] == sha256(FRAME).hexdigest()
    assert discarded["sha256_after"] == "not_applicable"
    assert not any(row.get("kind") == "tx" for row in _rows(tmp_path))


def test_default_relay_still_forwards_inert_frames(tmp_path):
    listener = _listen()
    left, right = _pair()
    with listener, left, right:
        worker = Thread(target=relay, args=(
            right, listener.getsockname()[1], _events(tmp_path),
            {"timeout": 2, "split_header": False},
        ), daemon=True)
        worker.start()
        send(left, FRAME)
        upstream, _ = listener.accept()
        with upstream:
            assert receive(upstream, 2) == FRAME
            send(upstream, OTHER)
            assert receive(left, 2) == OTHER
            send(left, FRAME)
            assert receive(upstream, 2) == FRAME
        worker.join(2)
        assert not worker.is_alive()


def test_socket_family_other_than_unix_or_loopback_fails_closed():
    class Inet:
        family = socket.AF_INET

        def getpeername(self):
            return ("203.0.113.10", 9)

        def sendall(self, _data):
            raise AssertionError("sent")

    with pytest.raises(ValueError, match="loopback"):
        apply_named("discard", Inet(), FRAME, None, ATTEMPT, "c1", {})


def test_delay_on_the_second_frame_forwards_the_others(tmp_path):
    listener = _listen()
    left, right = _pair()
    events = _events(tmp_path)
    with listener, left, right:
        def upstream():
            accepted, _ = listener.accept()
            with accepted:
                assert receive(accepted, 2) == FRAME
                send(accepted, OTHER)
                assert receive(accepted, 2) == FRAME

        peer = Thread(target=upstream, daemon=True)
        peer.start()
        worker = Thread(target=relay, args=(right, listener.getsockname()[1], events, {
            "timeout": 2, "fault": "delay", "target_msg": 2, "delay_s": 0, "attempt_id": ATTEMPT,
        }), daemon=True)
        worker.start()
        send(left, FRAME)
        assert receive(left, 2) == OTHER
        send(left, FRAME)
        worker.join(2)
        peer.join(2)
    rows = _rows(tmp_path)
    assert any(row["kind"] == "m1" and row["msg_sha256"] == sha256(FRAME).hexdigest()
               and row["connection_id"] != "not_applicable" for row in rows)
    delayed = [row for row in rows if row.get("action") == "delay"][0]
    assert delayed["sha256_before"] == delayed["sha256_after"] == sha256(OTHER).hexdigest()


def test_reorder_of_one_handshake_fails_closed_without_inventing_a_frame(tmp_path):
    listener = _listen()
    listener.settimeout(0.8)
    left, right = _pair()
    with listener, left, right:
        worker = Thread(target=relay, args=(right, listener.getsockname()[1], _events(tmp_path), {
            "timeout": 0.3, "fault": "reorder", "reorder_gate": ReorderGate(0.3), "attempt_id": ATTEMPT,
        }), daemon=True)
        worker.start()
        send(left, FRAME)
        with pytest.raises(TimeoutError):
            listener.accept()
        worker.join(2)
    rows = _rows(tmp_path)
    assert any(row["kind"] == "frame_error" and row["exc_class"] == "TimeoutError" for row in rows)
    assert not any(row.get("action") == "reorder" or row.get("kind") == "tx" for row in rows)


def test_reorder_gate_sends_the_later_parallel_frame_first():
    gate = ReorderGate(2)
    result = {}

    def later():
        while len(gate.pending) < 1:
            pass
        result["later"] = gate.submit(b"B")
        gate.mark_first_sent()

    first = Thread(target=lambda: result.update(earlier=gate.submit(b"A")))
    second = Thread(target=later)
    first.start()
    second.start()
    first.join(2)
    second.join(2)
    assert result == {"earlier": "second", "later": "first"}


def test_reorder_swaps_m1_from_two_parallel_attempts(tmp_path):
    listener = _listen()
    gate = ReorderGate(2)
    events = _events(tmp_path)
    frames = (b"\x01\x01attempt-a-m1", b"\x01\x01attempt-b-m1")
    clients = []
    workers = []
    with listener:
        for _frame in frames:
            left, right = _pair()
            clients.append((left, right))
            workers.append(Thread(target=relay, args=(right, listener.getsockname()[1], events, {
                "timeout": 0.4, "fault": "reorder", "reorder_gate": gate, "attempt_id": ATTEMPT,
            }), daemon=True))
        for worker in workers:
            worker.start()
        for (left, _right), frame in zip(clients, frames):
            send(left, frame)
        accepted = [listener.accept()[0], listener.accept()[0]]
        received = []
        for sock in accepted:
            with sock:
                received.append(receive(sock, 2))
        for worker in workers:
            worker.join(2)
        for left, right in clients:
            left.close()
            right.close()
    assert set(received) == set(frames)
    rows = [row for row in _rows(tmp_path) if row.get("action") == "reorder"]
    assert [row["sha256_before"] for row in rows] == [sha256(frame).hexdigest() for frame in received]
    assert all(row["sha256_before"] == row["sha256_after"] for row in rows)
    assert len({row["connection_id"] for row in rows}) == 2


def test_unknown_action_fails_closed():
    left, right = _pair()
    with left, right, pytest.raises(ValueError, match="unknown"):
        apply_named("scan", right, FRAME, None, ATTEMPT, "c1", {})
