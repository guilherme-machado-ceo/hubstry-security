"""Match rejection reasons and earlier pending state in node records."""

from collections import Counter

from .events import same_local_operation


def rejections_match(events, expected):
    fields = ("node_id", "role", "step", "reason")
    rejects = [e for e in events if e["kind"] == "reject"]
    observed = Counter(tuple(e.get(key) for key in fields) for e in rejects)
    if observed != Counter(tuple(e[key] for key in fields) for e in expected):
        return False
    return all(_previous_pending(events, e) for e in rejects if e["reason"].startswith("no pending"))


def _previous_pending(events, rejection):
    return any(e["kind"] == "admit" and same_local_operation(e, rejection)
               and rejection.get("operation_id") and e["seq"] < rejection["seq"] for e in events)
