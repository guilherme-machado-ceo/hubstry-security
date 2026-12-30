"""Opt-in laboratory actions on a socket the caller already holds.

The functions do not open listeners and do not leave loopback. They record
application writes only. They do not observe or claim physical TCP segmentation.
"""

from hashlib import sha256
import socket

from .envelope import HEADER, MAX_PAYLOAD, FrameError, send

NOT_APPLICABLE = "not_applicable"
LOOPBACK = {"127.0.0.1", "::1"}
NAMES = ("discard", "duplicate", "delay", "reorder", "tamper", "replay", "inject", "segment")


def digest(payload):
    if payload is None:
        return NOT_APPLICABLE
    return sha256(payload).hexdigest()


def message_type(payload):
    if not payload or len(payload) < 2:
        return NOT_APPLICABLE
    return payload[1]


def assert_local(stream):
    """Allow only a Unix socket or an IP socket whose peer is loopback."""
    family = getattr(stream, "family", None)
    if family == socket.AF_UNIX:
        return
    if family not in (socket.AF_INET, socket.AF_INET6):
        raise ValueError("laboratory actions stay on loopback")
    try:
        peer = stream.getpeername()
    except OSError as error:
        raise ValueError("action requires a connected local socket") from error
    host = peer[0] if isinstance(peer, tuple) and peer else None
    if host not in LOOPBACK:
        raise ValueError("laboratory actions stay on loopback")


def record(events, action, attempt_id, connection_id, reference, before, after, **fields):
    events.write(
        "proxy_action", None, action=action,
        attempt_id=attempt_id or NOT_APPLICABLE,
        connection_id=connection_id or NOT_APPLICABLE,
        msg_type=message_type(reference),
        sha256_before=digest(before), sha256_after=digest(after),
        physical_segmentation="not_observed", **fields,
    )


def apply_discard(stream, payload, events, attempt_id, connection_id):
    assert_local(stream)
    record(events, "discard", attempt_id, connection_id, payload, payload, None)


def apply_duplicate(stream, payload, events, attempt_id, connection_id):
    assert_local(stream)
    send(stream, payload)
    send(stream, payload)
    record(events, "duplicate", attempt_id, connection_id, payload, payload, payload, copies=2)


def apply_delay(stream, payload, events, attempt_id, connection_id, delay_s, pause):
    assert_local(stream)
    pause(delay_s)
    send(stream, payload)
    record(events, "delay", attempt_id, connection_id, payload, payload, payload, delay_s=delay_s)


def apply_reorder(stream, frames, events, attempt_id, connection_id):
    assert_local(stream)
    if len(frames) != 2:
        raise ValueError("reorder requires two frames")
    for payload in reversed(frames):
        send(stream, payload)
        record(events, "reorder", attempt_id, connection_id, payload, payload, payload)


def apply_tamper(stream, payload, events, attempt_id, connection_id):
    assert_local(stream)
    if not payload:
        raise FrameError("invalid frame length")
    mutated = payload[:-1] + bytes([payload[-1] ^ 1])
    send(stream, mutated)
    record(events, "tamper", attempt_id, connection_id, payload, payload, mutated)


def apply_replay(stream, payload, events, attempt_id, connection_id):
    assert_local(stream)
    send(stream, payload)
    record(events, "replay", attempt_id, connection_id, payload, payload, payload)


def apply_inject(stream, payload, events, attempt_id, connection_id):
    assert_local(stream)
    send(stream, payload)
    record(events, "inject", attempt_id, connection_id, payload, None, payload)


def apply_segment(stream, payload, events, attempt_id, connection_id, parts):
    assert_local(stream)
    if not 1 <= len(payload) <= MAX_PAYLOAD:
        raise FrameError("invalid frame length")
    if parts < 2:
        raise ValueError("segment requires at least two application writes")
    framed = HEADER.pack(len(payload)) + payload
    width = max(1, len(framed) // parts)
    chunks = [framed[index:index + width] for index in range(0, len(framed), width)]
    if len(chunks) < 2:
        raise ValueError("frame is too short to segment")
    for chunk in chunks:
        stream.sendall(chunk)
    record(events, "segment", attempt_id, connection_id, payload, payload, payload,
           writes=[len(chunk) for chunk in chunks])


def apply_named(name, stream, payload, events, attempt_id, connection_id, config):
    """Apply one named laboratory action. Unknown names fail closed."""
    if name == "discard":
        apply_discard(stream, payload, events, attempt_id, connection_id)
    elif name == "duplicate":
        apply_duplicate(stream, payload, events, attempt_id, connection_id)
    elif name == "delay":
        apply_delay(stream, payload, events, attempt_id, connection_id,
                    config.get("delay_s", 0), config.get("pause", lambda _seconds: None))
    elif name == "reorder":
        apply_reorder(stream, config.get("frames", [payload]), events, attempt_id, connection_id)
    elif name == "tamper":
        apply_tamper(stream, payload, events, attempt_id, connection_id)
    elif name == "replay":
        apply_replay(stream, payload, events, attempt_id, connection_id)
    elif name == "inject":
        apply_inject(stream, payload, events, attempt_id, connection_id)
    elif name == "segment":
        apply_segment(stream, payload, events, attempt_id, connection_id, config.get("parts", 2))
    else:
        raise ValueError("unknown laboratory action")
