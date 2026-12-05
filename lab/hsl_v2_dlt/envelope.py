"""Bounded framing for the laboratory TCP stream."""

import socket
import struct
from time import monotonic

MAX_PAYLOAD = 16384
HEADER = struct.Struct("!I")


class FrameError(ValueError):
    """The stream does not contain a complete, valid frame."""


def _read_exact(stream: socket.socket, size: int, deadline: float) -> bytes:
    data = bytearray()
    while len(data) < size:
        remaining = deadline - monotonic()
        if remaining <= 0:
            raise TimeoutError("frame deadline elapsed")
        stream.settimeout(remaining)
        chunk = stream.recv(size - len(data))
        if not chunk:
            raise FrameError("truncated frame")
        data.extend(chunk)
    return bytes(data)


def receive(stream: socket.socket, timeout: float) -> bytes:
    """Read a frame within a shared deadline for its header and body."""
    deadline = monotonic() + timeout
    previous = stream.gettimeout()
    try:
        size, = HEADER.unpack(_read_exact(stream, HEADER.size, deadline))
        if not 1 <= size <= MAX_PAYLOAD:
            raise FrameError("invalid frame length")
        return _read_exact(stream, size, deadline)
    finally:
        stream.settimeout(previous)


def send(stream: socket.socket, payload: bytes, *, split_header: bool = False) -> None:
    """Send one frame. Split writes can exercise stream reassembly."""
    if not 1 <= len(payload) <= MAX_PAYLOAD:
        raise FrameError("invalid frame length")
    header = HEADER.pack(len(payload))
    if split_header:
        stream.sendall(header[:2])
        stream.sendall(header[2:] + payload)
    else:
        stream.sendall(header + payload)
