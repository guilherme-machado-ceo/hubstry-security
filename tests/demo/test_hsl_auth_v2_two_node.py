"""Backend-independent contracts for the MVP-01 loopback demonstrator."""

import json
import multiprocessing
import socket
import struct
import time

import pytest

import demo.hsl_auth_v2_two_node as demonstrator


def _deadline(seconds: float = 0.1) -> float:
    return time.monotonic() + seconds


@pytest.mark.parametrize("address", ("0.0.0.0", "192.0.2.1", "localhost", "::1", "127.0.0.2"))
def test_only_the_exact_ipv4_loopback_address_is_accepted(address):
    with pytest.raises(demonstrator.LoopbackAddressError):
        demonstrator.validate_loopback_address(address)


def test_framing_rejects_empty_and_oversized_payloads():
    left, right = socket.socketpair()
    try:
        with pytest.raises(demonstrator.FrameError):
            demonstrator.send_frame(left, b"", _deadline())
        with pytest.raises(demonstrator.FrameError):
            demonstrator.send_frame(left, b"x" * (demonstrator.MAX_FRAME_PAYLOAD + 1), _deadline())
        right.sendall(struct.pack("!I", 0))
        with pytest.raises(demonstrator.FrameError):
            demonstrator.receive_frame(left, _deadline())
    finally:
        left.close()
        right.close()


def test_framing_rejects_oversized_received_header_before_payload_read():
    left, right = socket.socketpair()
    try:
        right.sendall(struct.pack("!I", demonstrator.MAX_FRAME_PAYLOAD + 1))
        with pytest.raises(demonstrator.FrameError):
            demonstrator.receive_frame(left, _deadline())
    finally:
        left.close()
        right.close()


def test_framing_reports_premature_close_and_restores_timeout():
    left, right = socket.socketpair()
    try:
        left.settimeout(None)
        right.sendall(struct.pack("!I", 2) + b"x")
        right.close()
        with pytest.raises(demonstrator.TransportClosed):
            demonstrator.receive_frame(left, _deadline())
        assert left.gettimeout() is None
    finally:
        left.close()


def test_framing_timeout_and_send_restore_prior_socket_timeout():
    left, right = socket.socketpair()
    try:
        left.settimeout(None)
        with pytest.raises(TimeoutError):
            demonstrator.receive_frame(left, _deadline(0.01))
        assert left.gettimeout() is None
        demonstrator.send_frame(left, b"frame", _deadline())
        assert left.gettimeout() is None
    finally:
        left.close()
        right.close()


def test_connection_refused_is_a_transport_failure():
    reservation = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    reservation.bind((demonstrator.LOOPBACK_ADDRESS, 0))
    port = reservation.getsockname()[1]
    reservation.close()

    with pytest.raises(demonstrator.TransportError):
        demonstrator._connect_loopback(_deadline(), port)


def test_missing_backend_fails_before_child_processes_start(monkeypatch):
    before = {child.pid for child in multiprocessing.active_children()}

    def unavailable_provider():
        raise RuntimeError("liboqs unavailable")

    monkeypatch.setattr(demonstrator, "_new_provider", unavailable_provider)
    with pytest.raises(demonstrator.RealBackendUnavailable):
        demonstrator.run_two_node()

    assert {child.pid for child in multiprocessing.active_children()} == before


@pytest.mark.parametrize(
    "error",
    (
        demonstrator.NodeFailure("response authentication failed"),
        demonstrator.FrameError("malformed response"),
        TimeoutError("responder timeout"),
        demonstrator.TransportClosed("responder closed early"),
        demonstrator.TransportError("injected transport error"),
        demonstrator.LoopbackAddressError("non-loopback rejected"),
    ),
)
def test_json_parent_failures_are_nonzero_and_never_report_authentication(monkeypatch, capsys, error):
    monkeypatch.setattr(demonstrator, "run_two_node", lambda: (_ for _ in ()).throw(error))

    assert demonstrator.main(["--json"]) != 0
    captured = capsys.readouterr()
    payload = json.loads(captured.out)
    assert payload["authenticated"] is False
    assert payload["result"] == "FAIL"
    assert payload["error"]["type"] == type(error).__name__
    assert captured.err.startswith("ERROR:")


def test_failed_run_json_preserves_both_node_causes(monkeypatch, capsys):
    initiator = demonstrator.NodeOutcome("initiator", 10, "error", "HSLAuthError", "response authentication failed", exitcode=0)
    responder = demonstrator.NodeOutcome("responder", 11, "error", "TransportClosed", "peer closed", exitcode=0)
    run = demonstrator.TwoNodeRun(False, "FAIL", None, 1.0, 12345, "ML-DSA-65", {"available": True}, initiator, responder)
    monkeypatch.setattr(demonstrator, "run_two_node", lambda: run)

    assert demonstrator.main(["--json"]) == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["authenticated"] is False
    assert payload["nodes"]["initiator"]["error_type"] == "HSLAuthError"
    assert payload["nodes"]["responder"]["error_type"] == "TransportClosed"
    assert payload["nodes"]["initiator"]["exitcode"] == 0
    assert payload["nodes"]["responder"]["exitcode"] == 0


class _FakeProcess:
    def __init__(self, alive, exitcode=None, survives_terminate=False):
        self.alive = alive
        self.exitcode = exitcode
        self.survives_terminate = survives_terminate
        self.terminated = self.killed = self.closed = False

    def is_alive(self):
        return self.alive

    def terminate(self):
        self.terminated = True
        if not self.survives_terminate:
            self.alive = False
            self.exitcode = -15

    def kill(self):
        self.killed = True
        self.alive = False
        self.exitcode = -9

    def join(self, _timeout):
        return None

    def close(self):
        if self.alive:
            raise ValueError("cannot close alive process")
        self.closed = True


def test_cleanup_preserves_exitcodes_and_uses_kill_after_terminate():
    exited = _FakeProcess(False, 0)
    terminated = _FakeProcess(True)
    killed = _FakeProcess(True, survives_terminate=True)

    assert demonstrator._cleanup_process(exited, _deadline()) == 0
    assert demonstrator._cleanup_process(terminated, _deadline()) == -15
    assert demonstrator._cleanup_process(killed, _deadline()) == -9
    assert exited.closed and terminated.closed and killed.closed
    assert terminated.terminated and not terminated.killed
    assert killed.terminated and killed.killed


def test_fault_injection_is_not_a_presentation_cli_option():
    with pytest.raises(SystemExit):
        demonstrator.main(["--fault", "malformed_response"])
