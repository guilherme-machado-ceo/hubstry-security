"""Verify admissions, occupancy and pending state in node records."""

from collections import Counter

from .events import same_local_operation


def _occupancy_evidence(events, count):
    responder = [e["counts"] for e in events if e["kind"] == "occupancy" and e["node_id"] == "B"]
    if len(responder) != 2:
        return False
    return ((responder[0]["pending_responder"], responder[0]["seen"]) == (0, 0)
            and (responder[1]["pending_responder"], responder[1]["seen"]) == (0, count))


def has_admission_evidence(events, spec):
    admitted = Counter(e["role"] for e in events if e["kind"] == "admit")
    barriers = [e["workers"] for e in events if e["kind"] == "barrier"]
    expected_barriers = [spec["count"]] if spec["parallel"] else []
    return (admitted == {"initiator": spec["count"], "responder": spec["count"]}
            and barriers == expected_barriers and _occupancy_evidence(events, spec["count"]))


def _admission_precedes_acceptance(admission, acceptance, events, parallel):
    if not same_local_operation(admission, acceptance) or admission["peer_id"] != acceptance["peer_id"]:
        return False
    actor = [e for e in events if e["node_id"] == acceptance["node_id"]]
    uses_barrier = parallel and acceptance["role"] == "initiator"
    bounds = _admission_bounds(actor, uses_barrier)
    if bounds is None:
        return False
    start, end = bounds
    return start < admission["seq"] < acceptance["seq"] < end


def _admission_bounds(actor, uses_barrier):
    snapshots = [e["seq"] for e in actor if e["kind"] == "occupancy"]
    if len(snapshots) != 2:
        return None
    start, end = snapshots
    if not uses_barrier:
        return start, end
    barriers = [e["seq"] for e in actor if e["kind"] == "barrier"]
    if len(barriers) != 1 or not start < barriers[0]:
        return None
    return barriers[0], end


def operation_admissions(operation, events, parallel):
    admitted = {e["role"]: e for e in operation if e["kind"] == "admit"}
    return all(e["role"] in admitted and _admission_precedes_acceptance(admitted[e["role"]], e, events, parallel)
               for e in operation if e["kind"] == "accept")
