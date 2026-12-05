"""Classify observed outcomes against registered expectations."""

from collections import Counter

from .events import same_local_operation


def _result(verdict, reason, *, critical=False):
    return {"verdict": verdict, "reason": reason, "critical": critical}


def _declared_timeout(errors, expected):
    if len(errors) != 1 or errors[0].get("exc_class") != "TimeoutError":
        return False
    declaration = expected.get("intentional_timeout")
    fields = ("node_id", "role", "step")
    return (isinstance(declaration, dict)
            and all(declaration.get(key) and declaration[key] == errors[0].get(key) for key in fields))


def _legacy_timeout(errors, expected):
    # Compatibility for the original context-free synthetic classifier fixture.
    # Recorded scenario evidence always supplies a node_id and needs a structured declaration.
    return (expected.get("intentional_timeout") is True
            and errors == [{"kind": "frame_error", "exc_class": "TimeoutError"}])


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
    timed_out = _declared_timeout(errors, expected) or _legacy_timeout(errors, expected)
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
    if not _rejections_match(events, expected.get("reject", [])):
        return _result("INCONCLUSIVE", "missing or uncorrelated rejection evidence")
    if timed_out:
        return _result("PASS", "expected transport timeout and outcomes observed")
    return _result("PASS", "expected accepts observed")


def _rejections_match(events, expected):
    fields = ("node_id", "role", "step", "reason")
    rejects = [e for e in events if e["kind"] == "reject"]
    observed = Counter(tuple(e.get(key) for key in fields) for e in rejects)
    if observed != Counter(tuple(e[key] for key in fields) for e in expected):
        return False
    return all(_previous_pending(events, e) for e in rejects if e["reason"].startswith("no pending"))


def _previous_pending(events, rejection):
    return any(e["kind"] == "admit" and same_local_operation(e, rejection)
               and rejection.get("operation_id") and e["seq"] < rejection["seq"] for e in events)
