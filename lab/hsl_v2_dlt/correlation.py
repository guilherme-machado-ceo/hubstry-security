"""Correlate attempt, connection and message digest without touching the engine."""

from collections import defaultdict

from .actions import NAMES, NOT_APPLICABLE
from .verdicts import _result

TRANSMITS = frozenset(NAMES) - {"discard"}


def correlate_attempts(events):
    """Return INCONCLUSIVE unless attempt, connection and M1 digest can be joined."""
    actions = [event for event in events if event.get("kind") == "proxy_action"]
    for event in actions:
        rejected = _reject_action(event)
        if rejected is not None:
            return rejected
        if _blank(event.get("connection_id")):
            return _result("INCONCLUSIVE", "missing connection identifier")
        if _blank(event.get("msg_type")):
            return _result("INCONCLUSIVE", "missing message type")
        if _blank(event.get("attempt_id")) or _digest_for(event) is None:
            return _result("INCONCLUSIVE", "missing attempt identifier or message digest")
        if event.get("action") == "replay" and not _replay_is_distinct(actions, event):
            return _result("INCONCLUSIVE", "replay is not distinguished from the original transmission")
    if _same_digest_as_new_attempt(actions):
        return _result("INCONCLUSIVE", "same message digest was treated as an independent attempt")
    joined = _join_attempts(events)
    if joined is not None and joined["verdict"] != "PASS":
        return joined
    if not actions and joined is None:
        return _result("INCONCLUSIVE", "missing proxy action evidence")
    return _result("PASS", "attempt, connection and message digest correlated")


def _reject_action(event):
    action = event.get("action")
    if action not in NAMES:
        return _result("INCONCLUSIVE", "unknown proxy action")
    before = event.get("sha256_before")
    after = event.get("sha256_after")
    if action == "tamper" and (_blank(before) or _blank(after) or before == after):
        return _result("INCONCLUSIVE", "tamper is missing a distinct after digest")
    if action in TRANSMITS and _blank(after):
        return _result("INCONCLUSIVE", "transmitted action is missing an after digest")
    return None


def _join_attempts(events):
    attempts = [event for event in events if event.get("kind") == "attempt"]
    observed = [event for event in events if event.get("kind") == "m1"]
    if not attempts and not observed:
        return None
    if not attempts or not observed:
        return _result("INCONCLUSIVE", "missing attempt or M1 connection evidence")
    owners = defaultdict(set)
    for event in attempts:
        if _blank(event.get("attempt_id")) or _blank(event.get("msg_sha256")):
            return _result("INCONCLUSIVE", "missing attempt identifier or M1 digest")
        owners[event["msg_sha256"]].add(event["attempt_id"])
    connections = defaultdict(set)
    for event in observed:
        if _blank(event.get("connection_id")) or _blank(event.get("msg_sha256")):
            return _result("INCONCLUSIVE", "missing connection identifier or M1 digest")
        if event["msg_sha256"] not in owners:
            return _result("INCONCLUSIVE", "M1 digest has no attempt")
        if len(owners[event["msg_sha256"]]) != 1:
            return _result("INCONCLUSIVE", "same message digest was treated as an independent attempt")
        connections[event["msg_sha256"]].add(event["connection_id"])
    if len(owners) != len(attempts) and any(len(ids) != 1 for ids in owners.values()):
        return _result("INCONCLUSIVE", "attempts were fused")
    return _result("PASS", "attempt, connection and M1 digest correlated")


def _blank(value):
    return value in (None, "", NOT_APPLICABLE)


def _digest_for(event):
    field = "sha256_after" if event.get("action") in {"inject", "tamper"} else "sha256_before"
    digest = event.get(field)
    if _blank(digest):
        return None
    return digest


def _replay_is_distinct(actions, replay):
    digest = _digest_for(replay)
    originals = [event for event in actions if event is not replay and event.get("action") != "replay"
                 and _digest_for(event) == digest and event.get("attempt_id") == replay.get("attempt_id")]
    return any(event.get("connection_id") != replay.get("connection_id") for event in originals)


def _same_digest_as_new_attempt(actions):
    owners = defaultdict(set)
    for event in actions:
        digest = _digest_for(event)
        if digest is None:
            continue
        owners[digest].add(event.get("attempt_id"))
    return any(len(attempts) > 1 for attempts in owners.values())
