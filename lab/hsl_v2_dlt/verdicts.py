"""Classify observed outcomes against registered expectations."""

from collections import Counter

from .rejection_evidence import rejections_match
from .transport_evidence import declared_timeout


def _result(verdict, reason, *, critical=False):
    return {"verdict": verdict, "reason": reason, "critical": critical}


def _accept_counts(events):
    return Counter(e["role"] for e in events if e["kind"] == "accept")


def classify(events, expected, *, valid=True):
    """Classify an observation against predeclared per-role expectations."""
    if not valid:
        return _result("INVALID", "instrumentation")
    accepts = _accept_counts(events)
    goal = Counter(expected.get("accept", {}))
    if accepts - goal:
        return _result("FAIL", "unexpected acceptance", critical=True)
    result = _expected_result(events, expected, accepts == goal)
    if result["verdict"] == "PASS" and expected.get("causal_accept"):
        linked = _linked_acceptance(events, expected)
        if linked is not None:
            return linked
    return result


def _linked_acceptance(events, expected):
    """Bind each acceptance to a message digest. Timestamps are not evidence."""
    accepts = [event for event in events if event.get("kind") == "accept"]
    if any(not event.get("msg_sha256") for event in accepts):
        return _result("INCONCLUSIVE", "acceptance is not linked to a processed message")
    undue = expected.get("undue_digest")
    required = expected.get("processed_digest")
    observed = _observed_digests(events)
    for accept in accepts:
        digest = accept["msg_sha256"]
        if undue and digest == undue:
            return _result("FAIL", "undue acceptance of an invalid message", critical=True)
        if required and digest != required:
            return _result("FAIL", "acceptance digest does not match the processed message", critical=True)
        if digest not in observed:
            return _result("INCONCLUSIVE", "acceptance digest was not observed on a transported message")
    return None


def _observed_digests(events):
    """Transport evidence only. An accept event is not a message that was seen."""
    found = set()
    for event in events:
        if event.get("kind") not in {"rx", "tx", "proxy_action"}:
            continue
        for field in ("msg_sha256", "sha256_before", "sha256_after"):
            value = event.get(field)
            if value not in (None, "", "not_applicable"):
                found.add(value)
    return found


def _expected_result(events, expected, matching):
    errors = [e for e in events if e["kind"] == "frame_error"]
    timed_out = declared_timeout(errors, expected)
    if errors and not timed_out:
        return _result("INVALID", "unexpected transport error")
    return _outcome_result(events, expected, matching, timed_out)


def _outcome_result(events, expected, matching, timed_out):
    if expected.get("characterize"):
        return _result("CHARACTERIZED", "observations only")
    if not matching:
        return _result("INCONCLUSIVE", "missing acceptance evidence")
    if expected.get("intentional_timeout") and not timed_out:
        return _result("INCONCLUSIVE", "missing timeout evidence")
    if not rejections_match(events, expected.get("reject", [])):
        return _result("INCONCLUSIVE", "missing or uncorrelated rejection evidence")
    if timed_out:
        return _result("PASS", "expected transport timeout and outcomes observed")
    return _result("PASS", "expected accepts observed")
