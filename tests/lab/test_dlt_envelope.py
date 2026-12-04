"""Transport tests use inert fixtures and no cryptographic backend."""

import socket
import struct

import pytest

from lab.hsl_v2_dlt.envelope import FrameError, MAX_PAYLOAD, receive, send


@pytest.mark.parametrize("length", [1, 3390, MAX_PAYLOAD])
def test_round_trip_at_frame_boundaries(length):
    left, right = socket.socketpair()
    with left, right:
        payload = b"x" * length
        send(left, payload, split_header=True)
        assert receive(right, 1) == payload


@pytest.mark.parametrize("size", [0, MAX_PAYLOAD + 1])
def test_invalid_lengths_are_rejected_before_payload(size):
    left, right = socket.socketpair()
    with left, right:
        left.sendall(struct.pack("!I", size))
        with pytest.raises(FrameError, match="length"):
            receive(right, 1)


@pytest.mark.parametrize("data", [b"\x00\x00", struct.pack("!I", 3) + b"x"])
def test_truncated_header_and_body(data):
    left, right = socket.socketpair()
    with left, right:
        left.sendall(data)
        left.shutdown(socket.SHUT_WR)
        with pytest.raises(FrameError, match="truncated"):
            receive(right, 1)


def test_intentional_timeout_restores_socket_setting():
    left, right = socket.socketpair()
    with left, right:
        with pytest.raises(TimeoutError):
            receive(right, 0.02)
        assert right.gettimeout() is None
