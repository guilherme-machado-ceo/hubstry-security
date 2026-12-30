"""Experimental HSL Channel v1. No key establishment or resumption.

Supply fresh, independent, authenticated HSL Auth v3 traffic keys, exactly
once per endpoint, and SHA-256 of the canonical transcript used for final
key derivation (HSL-v3/key). A different AAD does NOT permit key reuse.
Never reconstruct an endpoint with old keys, even after a crash or fork.
Use HSLChannelV1.from_session(sock, session) with the authenticated result,
not application-selected roles. Structural validation cannot prove origin.
Each sending key is claimed once in this interpreter, even across module
aliases. No eviction: memory grows with the number of admitted senders.
Separate processes, subinterpreters and restarts need the handshake's
single-issuance guarantee. No receiver-only key is claimed.

The channel owns a connected stream socket with a finite positive timeout.
Use one reader and one writer; calls in each direction are serialized.
One authenticated CLOSE ends the entire session, not just a half-stream.
Coordinate the last writer at application level. In a receive loop, check
closed after each successful call. None signals an explicit remote CLOSE;
abort() discards the stream without assurance.
The last of 2**20 records per direction is reserved for CLOSE. The last
allowed DATA automatically sends CLOSE; its reader verifies CLOSE before
returning that DATA and becomes closed. Empty DATA is distinct from CLOSE.

Wire: uint32_be(frame length) || header || ciphertext || 16-byte tag.
Header: version:u8, direction:u8, type:u8, sequence:u64, plaintext size:u16
(network order). The redundant outer length is bounded and checked against
the authenticated size. AAD = DOMAIN || header || transcript_hash.
"""

import hashlib
import math
import os
import selectors
import socket
import struct
import sys
import threading
import time
from contextlib import contextmanager, suppress

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

VERSION = 1
I2R, R2I = 1, 2
DATA, CLOSE = 1, 2
DOMAIN = b"HSL-channel-v1\x00"
PREFIX = struct.Struct("!I")
HEADER = struct.Struct("!BBBQH")
NONCE = struct.Struct("!IQ")
MAX_RECORDS = 1 << 20
MAX_FRAME = 16384
TAG_SIZE = 16
MAX_CONTENT = MAX_FRAME - HEADER.size - TAG_SIZE


class _SendRegistry:
    def __init__(self):
        self.lock = threading.Lock()
        self.used = set()

    def after_fork(self):
        # The forking thread acquired this plain lock before the snapshot.
        # Keep its identity: the registered callbacks also serve nested forks.
        self.lock.release()

    def claim(self, key):
        digest = hashlib.sha256(key).digest()
        with self.lock:
            if digest in self.used:
                raise ValueError("sending key already claimed")
            self.used.add(digest)


# Importing both hsl.hsl_channel_v1 and hsl_channel_v1 must not split state.
_candidate = _SendRegistry()
_registry = vars(sys).setdefault("_hubstry_hsl_channel_v1_senders", _candidate)
if _registry is _candidate and hasattr(os, "register_at_fork"):
    os.register_at_fork(before=_registry.lock.acquire,
                        after_in_parent=_registry.lock.release,
                        after_in_child=_registry.after_fork)
del _candidate


class ChannelError(Exception):
    """A terminal channel error. Never retry with the same keys."""


class Truncated(ChannelError):
    """EOF before an authenticated CLOSE."""


class HSLChannelV1:
    __slots__ = ("_stream", "_timeout", "_pid", "_tx", "_rx", "_out", "_in", "_hash",
                 "_sent", "_received", "_state", "_writer", "_reader", "_closed")

    def __init__(self, *args, **kwargs):
        if hasattr(self, "_pid"):
            self.abort()
            raise ChannelError("cannot reinitialize channel")
        raise TypeError("use HSLChannelV1.from_session(sock, session)")

    @classmethod
    def from_session(cls, sock: socket.socket, session) -> "HSLChannelV1":
        """Consume the sending key from an authenticated, single-use session.

        The caller retains the socket on construction failure. A claimed key
        is never released, including if the cipher backend fails to start.
        """
        try:
            role = session.role
            k_i2r, k_r2i = session.k_i2r, session.k_r2i
            transcript_hash = session.transcript_hash
        except AttributeError as exc:
            raise ValueError("incomplete session") from exc
        if any(type(x) is not bytes or len(x) != 32
               for x in (k_i2r, k_r2i, transcript_hash)):
            raise ValueError("expected two 32-byte keys and a 32-byte digest")
        if k_i2r == k_r2i:
            raise ValueError("distinct directional keys required")
        if type(role) is not str or role not in ("initiator", "responder"):
            raise ValueError("invalid role")
        if not isinstance(sock, socket.socket):
            raise ValueError("socket required")
        timeout = sock.gettimeout()
        if (type(timeout) not in (int, float) or not math.isfinite(timeout)
                or timeout <= 0):
            raise ValueError("set a finite positive socket timeout first")
        if sock.getsockopt(socket.SOL_SOCKET, socket.SO_TYPE) != socket.SOCK_STREAM:
            raise ValueError("stream socket required")
        try:
            sock.getpeername()
        except OSError as exc:
            raise ValueError("connected socket required") from exc
        self = object.__new__(cls)
        self._timeout = timeout
        self._pid = os.getpid()
        if role == "initiator":
            self._out, self._in = I2R, R2I
            tx, rx = k_i2r, k_r2i
        else:
            self._out, self._in = R2I, I2R
            tx, rx = k_r2i, k_i2r
        _registry.claim(tx)
        self._tx, self._rx = AESGCM(tx), AESGCM(rx)
        self._hash = transcript_hash
        self._sent = self._received = 0
        self._state = threading.Lock()
        self._writer = threading.Lock()
        self._reader = threading.Lock()
        self._stream = sock
        self._closed = False
        return self

    def __getstate__(self):
        self.abort()
        raise TypeError("channel state is not exportable")

    __copy__ = __getstate__
    __reduce__ = __getstate__

    def __reduce_ex__(self, protocol):
        return self.__getstate__()

    __deepcopy__ = __reduce_ex__

    @property
    def closed(self):
        return self._closed or self._pid != os.getpid()

    def _check(self):
        if self.closed:
            raise ChannelError("channel unavailable")

    @contextmanager
    def _operation(self, lock):
        try:
            self._check()  # Reject a fork before touching inherited locks.
            with lock:
                try:
                    self._check()
                    yield
                except BaseException:
                    # Invalidate before admitting another same-direction call.
                    self.abort()
                    raise
        except BaseException:
            if not self._closed:
                self.abort()  # Includes interruption while waiting for lock.
            raise

    def abort(self):
        """Idempotent local teardown; never emit a record on error."""
        if self._pid != os.getpid():
            # Never take inherited locks or shut down the parent's socket.
            self._closed = True
            self._tx = self._rx = None
            with suppress(OSError):
                self._stream.close()
            return
        with self._state:
            if self._closed:
                return
            self._closed = True
            self._tx = self._rx = None
            with suppress(OSError):
                self._stream.shutdown(socket.SHUT_RDWR)
            with suppress(OSError):
                self._stream.close()

    def _write(self, kind, content):
        with self._state:
            self._check()
            seq = self._sent
            if seq >= MAX_RECORDS or (kind == DATA and seq == MAX_RECORDS - 1):
                raise ChannelError("record limit")
            self._sent += 1  # Irrevocable reservation before encryption.
            header = HEADER.pack(VERSION, self._out, kind, seq, len(content))
            frame = header + self._tx.encrypt(
                NONCE.pack(self._out, seq), content, DOMAIN + header + self._hash)
        self._stream.sendall(PREFIX.pack(len(frame)) + frame)

    def send(self, content: bytes) -> None:
        """Send DATA, including zero-length DATA."""
        self._send(DATA, content)

    def close(self) -> None:
        """Send authenticated CLOSE and terminate locally."""
        self._send(CLOSE, b"")

    def _send(self, kind, content):
        with self._operation(self._writer):
            if type(content) is not bytes or len(content) > MAX_CONTENT:
                raise ChannelError("invalid content")
            self._write(kind, content)
            if kind == DATA and self._sent == MAX_RECORDS - 1:
                self._write(CLOSE, b"")
                self.abort()
            elif kind == CLOSE:
                self.abort()

    def _exact(self, selector, size, deadline):
        buf = bytearray()
        while len(buf) < size:
            remaining = deadline - time.monotonic()
            if remaining <= 0 or not selector.select(remaining):
                raise TimeoutError("record deadline expired")
            part = self._stream.recv(size - len(buf))
            if not part:
                raise Truncated("unexpected EOF")
            buf.extend(part)
        return bytes(buf)

    def _read(self):
        deadline = time.monotonic() + self._timeout
        with selectors.DefaultSelector() as selector:
            selector.register(self._stream, selectors.EVENT_READ)
            size, = PREFIX.unpack(self._exact(selector, PREFIX.size, deadline))
            if not HEADER.size + TAG_SIZE <= size <= MAX_FRAME:
                raise ChannelError("invalid frame size")
            frame = self._exact(selector, size, deadline)
        header = frame[:HEADER.size]
        version, direction, kind, seq, length = HEADER.unpack(header)
        with self._state:
            self._check()
            if (version != VERSION or direction != self._in or
                    seq != self._received or seq >= MAX_RECORDS or
                    kind not in (DATA, CLOSE) or
                    size != HEADER.size + length + TAG_SIZE or
                    (kind == CLOSE and length) or
                    (kind == DATA and seq == MAX_RECORDS - 1)):
                raise ChannelError("invalid record")
            try:
                content = self._rx.decrypt(
                    NONCE.pack(direction, seq), frame[HEADER.size:],
                    DOMAIN + header + self._hash)
            except InvalidTag:
                raise ChannelError("invalid record") from None
            self._received += 1
            return None if kind == CLOSE else content

    def receive(self) -> bytes | None:
        """Return verified DATA or None for authenticated CLOSE, never EOF."""
        with self._operation(self._reader):
            content = self._read()
            if content is None:
                self.abort()
            elif self._received == MAX_RECORDS - 1:
                # At this sequence only authenticated CLOSE is legal.
                self._read()
                self.abort()
            return content
