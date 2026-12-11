"""Backend-independent contracts for the MVP-01 loopback demonstrator."""

import json
import multiprocessing
import socket
import struct

import pytest

import demo.hsl_auth_v2_two_node as demonstrator


@pytest.mark.parametrize("address", ("0.0.0.0", "192.0.2.1", "localhost", "::1", "127.0.0.2"))
def test_only_the_exact_ipv4_loopback_address_is_accepted(address):
    with pytest.raises(demonstrator.LoopbackAddressError):
        demonstrator.validate_loopback_address(address)


def test_framing_rejects_empty_and_oversized_payloads():
    left, right = socket.socketpair()
    try:
        with pytest.raises(demonstrator.FrameError):
            demonstrator.send_frame(left, b"")
        with pytest.raises(demonstrator.FrameError):
            demonstrator.send_frame(left, b"x" * (demonstrator.MAX_FRAME_PAYLOAD + 1))
        right.sendall(struct.pack("!I", 0))
        with pytest.raises(demonstrator.FrameError):
            demonstrator.receive_frame(left, 0.1)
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
            demonstrator.receive_frame(left, 0.1)
        assert left.gettimeout() is None
    finally:
        left.close()


def test_framing_reports_timeout_and_restores_timeout():
    left, right = socket.socketpair()
    try:
        left.settimeout(None)
        with pytest.raises(TimeoutError):
            demonstrator.receive_frame(left, 0.01)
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
        demonstrator._connect_loopback(port, 0.1)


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
def test_json_failures_are_nonzero_and_never_report_authentication(monkeypatch, capsys, error):
    def fail_run():
        raise error

    monkeypatch.setattr(demonstrator, "run_two_node", fail_run)

    assert demonstrator.main(["--json"]) != 0
    captured = capsys.readouterr()
    payload = json.loads(captured.out)
    assert payload["authenticated"] is False
    assert payload["result"] == "FAIL"
    assert payload["error"]["type"] == type(error).__name__
    assert captured.err.startswith("ERROR:")


def test_success_json_contains_only_public_handshake_metadata(monkeypatch, capsys):
    run = demonstrator.TwoNodeRun(
        session_id="ab" * 16,
        duration_ms=1.0,
        port=12345,
        initiator_pid=1,
        responder_pid=2,
        initiator_exitcode=0,
        responder_exitcode=0,
    )
    monkeypatch.setattr(demonstrator, "run_two_node", lambda: run)

    assert demonstrator.main(["--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    serialized = json.dumps(payload).lower()
    assert payload["authenticated"] is True
    assert payload["transport"] == "tcp-loopback"
    assert payload["session_id"] == "ab" * 16
    assert "private_key" not in serialized
    assert "secret_key" not in serialized
    assert "seed" not in serialized


def test_fault_injection_is_not_a_presentation_cli_option():
    with pytest.raises(SystemExit):
        demonstrator.main(["--fault", "malformed_response"])
