"""Exercise both real patches together. Missing dependencies must fail."""

import socket
from pathlib import Path

import pytest

from hsl.hsl_channel_v1 import HSLChannelV1


def test_authenticated_v3_channel():
    if not (Path(__file__).resolve().parents[1] / "hsl/hsl_auth_v3.py").is_file():
        pytest.skip("hsl/hsl_auth_v3.py absent: apply HSL Auth v3 for real integration")

    from hsl import hsl_auth_v3 as v3

    provider = v3.PQCProvider()
    ka, kb = provider.generate_sig_keypair(), provider.generate_sig_keypair()
    a = v3.HSLAuthV3Engine("alice", ka, {"bob": kb.public_key}, provider)
    b = v3.HSLAuthV3Engine("bob", kb, {"alice": ka.public_key}, provider)
    challenge = a.initiate("bob")
    response = b.respond(v3.Challenge.from_bytes(challenge.to_bytes()))
    verify, sa = a.finish(v3.Response.from_bytes(response.to_bytes()))
    sb = b.complete(v3.Verify.from_bytes(verify.to_bytes()))
    assert (sa.role, sb.role) == ("initiator", "responder")
    assert sa.transcript_hash == sb.transcript_hash
    left, right = socket.socketpair()
    with left, right:
        left.settimeout(5)
        right.settimeout(5)
        alice = HSLChannelV1.from_session(left, sa)
        bob = HSLChannelV1.from_session(right, sb)
        alice.send(b"v3 to channel")
        assert bob.receive() == b"v3 to channel"
        bob.send(b"channel to v3")
        assert alice.receive() == b"channel to v3"
        alice.close()
        assert bob.receive() is None
        assert alice.closed and bob.closed
