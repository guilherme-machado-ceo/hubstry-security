"""Classify observed outcomes against registered expectations."""

from collections import Counter

from .rejection_evidence import rejections_match
from .transport_evidence import declared_timeout, legacy_timeout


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
    return _expected_result(events, expected, accepts == goal)


def _expected_result(events, expected, matching):
    errors = [e for e in events if e["kind"] == "frame_error"]
    timed_out = declared_timeout(errors, expected) or legacy_timeout(errors, expected)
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
