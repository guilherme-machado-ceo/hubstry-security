"""Real sockets and AES-GCM. Inputs are provisioned out of band, not a v3 KEX."""

import copy
import hashlib
import importlib.util
import multiprocessing
import os
import pickle
import secrets
import socket
import struct
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from hsl.hsl_channel_v1 import (
    ChannelError, HSLChannelV1, MAX_CONTENT, MAX_FRAME, MAX_RECORDS, PREFIX, Truncated,
)
from lab.hsl_v2_dlt import envelope
from hsl import hsl_channel_v1


@dataclass(frozen=True, repr=False)
class ProvisionedSession:
    """Out-of-band input for standalone record tests, not a handshake."""
    role: str
    k_i2r: bytes
    k_r2i: bytes
    transcript_hash: bytes


def material():
    return dict(k_i2r=secrets.token_bytes(32), k_r2i=secrets.token_bytes(32),
                transcript_hash=hashlib.sha256(secrets.token_bytes(96)).digest())


def endpoint(stream, keys, role="initiator"):
    stream.settimeout(10)
    return HSLChannelV1.from_session(stream, ProvisionedSession(role, **keys))


@contextmanager
def pair(keys=None, role="initiator"):
    a, b = socket.socketpair()
    with a, b:
        b.settimeout(10)
        yield endpoint(a, keys or material(), role), b


def terminal(channel):
    assert channel.closed
    for operation in (channel.receive, channel.close, lambda: channel.send(b"x")):
        with pytest.raises(ChannelError):
            operation()


def responder(listener, keys):
    with listener:
        conn, _ = listener.accept()
        with conn:
            channel = endpoint(conn, keys, "responder")
            for _ in range(3):
                payload = channel.receive()
                channel.send(payload[::-1])
            assert channel.receive() is None
            terminal(channel)


def test_tcp_two_processes():
    keys = material()
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        listener.settimeout(10)
        child = multiprocessing.get_context("spawn").Process(
            target=responder, args=(listener, keys))
        child.start()
        try:
            assert child.pid != os.getpid()
            with socket.create_connection(listener.getsockname(), timeout=10) as conn:
                sender = endpoint(conn, keys)
                for msg in (b"", secrets.token_bytes(47), secrets.token_bytes(MAX_CONTENT)):
                    sender.send(msg)
                    assert sender.receive() == msg[::-1]
                sender.close()
                terminal(sender)
            child.join(15)
            assert child.exitcode == 0
        finally:
            if child.is_alive():
                child.terminate()
                child.join(5)


@pytest.mark.parametrize("role,direction,key", [
    ("initiator", 1, "k_i2r"), ("responder", 2, "k_r2i")])
def test_wire_against_independent_decoder(role, direction, key):
    keys = material()
    with pair(keys, role) as (channel, wire):
        for seq, (kind, msg) in enumerate([(1, b"abc"), (1, b""), (2, b"")]):
            if kind == 1:
                channel.send(msg)
            else:
                channel.close()
            frame = envelope.receive(wire, 2)
            header = struct.pack(">BBBQH", 1, direction, kind, seq, len(msg))
            assert frame[:13] == header
            nonce = direction.to_bytes(4, "big") + seq.to_bytes(8, "big")
            aad = b"HSL-channel-v1\x00" + header + keys["transcript_hash"]
            assert AESGCM(keys[key]).decrypt(nonce, frame[13:], aad) == msg


def frames(keys, *messages):
    with pair(keys) as (sender, wire):
        for msg in messages:
            if msg is None:
                sender.close()
            else:
                sender.send(msg)
        return [envelope.receive(wire, 2) for _ in messages]


@pytest.mark.parametrize("offset", [0, 1, 2, 10, 12, 13, -1])
def test_modified_header_body_or_tag(offset):
    keys = material()
    frame, = frames(keys, b"payload")
    changed = bytearray(frame)
    changed[offset] ^= 1
    with pair(keys, "responder") as (receiver, wire):
        envelope.send(wire, bytes(changed), split_header=True)
        with pytest.raises(ChannelError):
            receiver.receive()
        terminal(receiver)


@pytest.mark.parametrize("case", ["replay", "gap", "reflection", "session", "hash"])
def test_reject_wrong_context_or_sequence(case):
    keys = material()
    if case == "reflection":
        # Reflect the live endpoint's own record; never create a duplicate TX.
        with pair(keys) as (channel, wire):
            channel.send(b"one")
            envelope.send(wire, envelope.receive(wire, 2))
            with pytest.raises(ChannelError):
                channel.receive()
            terminal(channel)
        return
    first, second = frames(keys, b"one", b"two")
    if case == "session":
        keys = material()
    if case == "hash":
        keys["transcript_hash"] = secrets.token_bytes(32)
    with pair(keys, "responder") as (receiver, wire):
        if case == "replay":
            envelope.send(wire, first)
            assert receiver.receive() == b"one"
        envelope.send(wire, second if case == "gap" else first)
        with pytest.raises(ChannelError):
            receiver.receive()
        terminal(receiver)


@pytest.mark.parametrize("cut", [0, 1, 3, 4, 5, -1])
def test_eof_without_valid_close(cut):
    keys = material()
    data, close = frames(keys, b"first", None)
    with pair(keys, "responder") as (receiver, wire):
        envelope.send(wire, data, split_header=True)
        assert receiver.receive() == b"first"
        wire.sendall((struct.pack("!I", len(close)) + close)[:cut])
        wire.shutdown(socket.SHUT_WR)
        with pytest.raises(Truncated):
            receiver.receive()
        terminal(receiver)


@pytest.mark.parametrize("case", ["bad_tag", "data_as_close", "close_as_data"])
def test_close_requires_authentication(case):
    keys = material()
    frame, = frames(keys, b"" if case == "data_as_close" else None)
    forged = bytearray(frame)
    if case == "bad_tag":
        forged[-1] ^= 1
    else:
        forged[2] ^= 3
    with pair(keys, "responder") as (receiver, wire):
        envelope.send(wire, bytes(forged))
        with pytest.raises(ChannelError):
            receiver.receive()
        terminal(receiver)


@pytest.mark.parametrize("size", [0, 28, 16385, 0xffffffff])
def test_invalid_outer_length(size):
    with pair() as (channel, wire):
        wire.sendall(struct.pack("!I", size))
        with pytest.raises(ChannelError):
            channel.receive()
        terminal(channel)


@pytest.mark.parametrize("field,value", [
    ("k_i2r", bytes(31)), ("k_r2i", bytes(33)), ("role", "unknown"),
    ("transcript_hash", bytes(16)), ("transcript_hash", bytes(33)),
    ("transcript_hash", bytearray(32)), ("k_r2i", "same")])
def test_inputs(field, value):
    args = dict(material(), role="initiator")
    args[field] = args["k_i2r"] if value == "same" else value
    stream, peer = socket.socketpair()
    with stream, peer:
        stream.settimeout(1)
        with pytest.raises(ValueError):
            HSLChannelV1.from_session(stream, ProvisionedSession(**args))


@pytest.mark.parametrize("operation", [copy.copy, copy.deepcopy, pickle.dumps,
                                       lambda c: pickle.dumps(c, protocol=0)])
def test_no_copy_or_serialization(operation):
    with pair() as (channel, _):
        with pytest.raises(TypeError):
            operation(channel)
        terminal(channel)


def test_authenticated_close_must_be_empty():
    keys = material()
    header = struct.pack(">BBBQH", 1, 1, 2, 0, 1)
    aad = b"HSL-channel-v1\x00" + header + keys["transcript_hash"]
    body = AESGCM(keys["k_i2r"]).encrypt(struct.pack(">IQ", 1, 0), b"x", aad)
    with pair(keys, "responder") as (receiver, wire):
        envelope.send(wire, header + body)
        with pytest.raises(ChannelError):
            receiver.receive()
        terminal(receiver)


def test_shortened_record_with_consistent_outer_frame():
    keys = material()
    frame, = frames(keys, b"abc")
    with pair(keys, "responder") as (receiver, wire):
        envelope.send(wire, frame[:-1])
        with pytest.raises(ChannelError):
            receiver.receive()
        terminal(receiver)


@pytest.mark.skipif(not hasattr(os, "fork"), reason="requires POSIX fork")
def test_fork_cannot_reuse_sender():
    with pair() as (channel, wire):
        pid = os.fork()
        if pid == 0:
            try:
                channel.send(b"child")
            except ChannelError:
                os._exit(0)
            except BaseException:
                os._exit(2)
            os._exit(1)
        assert os.waitpid(pid, 0)[1] == 0
        channel.send(b"parent")
        assert envelope.receive(wire, 2)[3:11] == bytes(8)
        channel.close()


def test_cannot_restart():
    keys = material()
    with pair(keys) as (channel, wire):
        channel.send(b"first")
        with pytest.raises(ChannelError):
            channel.__init__(wire, **keys, role="initiator")
        terminal(channel)


def test_lab_envelope_compatibility():
    assert MAX_FRAME == envelope.MAX_PAYLOAD == 16384
    assert PREFIX.format == envelope.HEADER.format == "!I"
    assert MAX_CONTENT == MAX_FRAME - 13 - 16


def test_no_free_role_constructor():
    with socket.socket() as sock, pytest.raises(TypeError):
        HSLChannelV1(sock, role="initiator", **material())


def test_incomplete_session():
    with socket.socket() as sock, pytest.raises(ValueError, match="incomplete"):
        HSLChannelV1.from_session(sock, None)


def test_two_initiators_rejected_before_send():
    keys = material()
    with pair(keys) as (first, peer):
        with pytest.raises(ValueError, match="sending key"):
            endpoint(peer, keys, "initiator")
        # Failed admission must not burn the complementary key.
        second = endpoint(peer, keys, "responder")
        first.send(b"ok")
        assert second.receive() == b"ok"
        second.close()
        assert first.receive() is None


@pytest.mark.parametrize("end", ["live", "close", "abort", "error"])
def test_duplicate_session_is_permanently_rejected(end):
    session = ProvisionedSession("responder", **material())
    a, b = socket.socketpair()
    with a, b:
        a.settimeout(2)
        b.settimeout(2)
        channel = HSLChannelV1.from_session(a, session)
        if end == "close":
            channel.close()
        elif end == "abort":
            channel.abort()
        elif end == "error":
            b.shutdown(socket.SHUT_WR)
            with pytest.raises(Truncated):
                channel.receive()
        with pytest.raises(ValueError, match="sending key"):
            HSLChannelV1.from_session(b, session)
        channel.abort()


def test_claim_is_key_only_not_pair_role_or_digest():
    keys = material()
    with pair(keys) as (_, peer):
        different = material()
        different["k_r2i"] = keys["k_i2r"]
        with pytest.raises(ValueError, match="sending key"):
            endpoint(peer, different, "responder")


def test_second_import_shares_claims():
    keys = material()
    with pair(keys) as (_, peer):
        spec = importlib.util.spec_from_file_location("channel_alias", hsl_channel_v1.__file__)
        alias = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(alias)
        with pytest.raises(ValueError, match="sending key"):
            alias.HSLChannelV1.from_session(peer, ProvisionedSession("initiator", **keys))


def test_atomic_sender_admission():
    keys = material()
    barrier = threading.Barrier(8, timeout=10)

    def attempt(_):
        a, b = socket.socketpair()
        with a, b:
            barrier.wait()
            try:
                channel = endpoint(a, keys)
            except ValueError as exc:
                assert "sending key" in str(exc)
                return False
            channel.abort()
            return True

    with ThreadPoolExecutor(8) as pool:
        assert sum(pool.map(attempt, range(8))) == 1


@pytest.mark.skipif(not hasattr(os, "register_at_fork"), reason="requires POSIX fork hooks")
@pytest.mark.parametrize("case", ["during_claim", "already_claimed", "child_close_error"])
def test_fork_registry(case):
    # Keep process-global fork hooks out of pytest; bound both parent and child.
    subprocess.run([sys.executable, "-m", "tests_channel.fork_checks", case],
                   cwd=Path(__file__).resolve().parents[1], check=True, timeout=15)


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="Linux descriptor test")
def test_receive_above_fd_1024():
    import fcntl
    import resource

    soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    if soft != resource.RLIM_INFINITY and soft < 1030:
        resource.setrlimit(resource.RLIMIT_NOFILE, (1030, hard))
    try:
        keys = material()
        with pair(keys) as (sender, wire):
            fd = fcntl.fcntl(wire.fileno(), fcntl.F_DUPFD_CLOEXEC, 1025)
            with socket.socket(fileno=fd) as high:
                assert high.fileno() > 1024
                reader = endpoint(high, keys, "responder")
                sender.send(b"high fd")
                assert reader.receive() == b"high fd"
                sender.close()
                assert reader.receive() is None
    finally:
        if soft != resource.RLIM_INFINITY and soft < 1030:
            resource.setrlimit(resource.RLIMIT_NOFILE, (soft, hard))


@pytest.mark.parametrize("timeout", [None, 0])
def test_reject_missing_or_zero_timeout(timeout):
    a, b = socket.socketpair()
    with a, b:
        session = ProvisionedSession("initiator", **material())
        a.settimeout(timeout)
        with pytest.raises(ValueError, match="finite positive"):
            HSLChannelV1.from_session(a, session)
        a.settimeout(1)
        HSLChannelV1.from_session(a, session).abort()


def test_reject_datagram():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        with pytest.raises(ValueError, match="stream socket"):
            endpoint(sock, material())


def test_reject_unconnected():
    with socket.socket() as sock:
        with pytest.raises(ValueError, match="connected socket"):
            endpoint(sock, material())


def test_timeout_and_oversize_are_terminal():
    a, b = socket.socketpair()
    with a, b:
        a.settimeout(0.05)
        channel = HSLChannelV1.from_session(a, ProvisionedSession("initiator", **material()))
        assert channel._timeout == a.gettimeout()
        a.settimeout(None)  # A later change must not replace the record deadline.
        with pytest.raises(TimeoutError):
            channel.receive()
        terminal(channel)
    with pair() as (channel, _):
        with pytest.raises(ChannelError):
            channel.send(bytes(MAX_CONTENT + 1))
        terminal(channel)


def test_failed_write_burns_sequence():
    with pair() as (channel, wire):
        wire.close()
        with pytest.raises(OSError):
            channel.send(b"not delivered")
        assert channel._sent == 1
        terminal(channel)


def test_concurrent_writers():
    keys = material()
    with pair(keys) as (sender, wire), ThreadPoolExecutor(5) as pool:
        reader = endpoint(wire, keys, "responder")
        messages = [i.to_bytes(2, "big") for i in range(512)]
        result = pool.submit(lambda: [reader.receive() for _ in messages])
        list(pool.map(sender.send, messages))
        assert sorted(result.result(timeout=15)) == messages
        sender.close()
        assert reader.receive() is None


def test_full_limit_no_counter_shortcut():
    assert MAX_RECORDS == 2**20
    keys = material()
    with pair(keys) as (sender, wire), ThreadPoolExecutor(1) as pool:
        reader = endpoint(wire, keys, "responder")

        def drain():
            try:
                for i in range(MAX_RECORDS - 1):
                    assert reader.receive() == i.to_bytes(4, "big")
                assert reader._received == MAX_RECORDS
                terminal(reader)
            finally:
                reader.abort()

        result = pool.submit(drain)
        for i in range(MAX_RECORDS - 1):
            sender.send(i.to_bytes(4, "big"))
        assert sender._sent == MAX_RECORDS
        terminal(sender)
        result.result(timeout=30)
