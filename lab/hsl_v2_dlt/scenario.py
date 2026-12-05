"""Correlate process records for the registered positive scenarios."""

from collections import Counter, defaultdict

from .events import same_local_operation
from .verdicts import _result, classify


def _matching_session(events, initiator):
    accepted = {e["role"]: e for e in events if e["kind"] == "accept"}
    left, right = accepted["initiator"], accepted["responder"]
    return (left["session_id_hex"] == right["session_id_hex"]
            and (left["node_id"], left["peer_id"]) == (initiator, "B")
            and (right["node_id"], right["peer_id"]) == ("B", initiator))


def _message_forwarded(frames, number, sender, receiver):
    message = [e for e in frames if e["msg_type"] == number]
    route = Counter((e["node_id"], e["kind"]) for e in message)
    expected = Counter([(sender, "tx"), ("proxy", "rx"), ("proxy", "tx"), (receiver, "rx")])
    return route == expected and len({e["msg_sha256"] for e in message}) == 1


def _wire_evidence(events, initiator):
    frames = [e for e in events if e["kind"] in {"rx", "tx"}]
    return all(_message_forwarded(frames, number, sender, receiver)
               for number, sender, receiver in ((1, initiator, "B"), (2, "B", initiator), (3, initiator, "B")))


def _occupancy_evidence(events, count):
    responder = [e["counts"] for e in events if e["kind"] == "occupancy" and e["node_id"] == "B"]
    if len(responder) != 2:
        return False
    return ((responder[0]["pending_responder"], responder[0]["seen"]) == (0, 0)
            and (responder[1]["pending_responder"], responder[1]["seen"]) == (0, count))


def _transport_evidence(events, spec):
    splits = [e for e in events if e["kind"] == "split_header"]
    if spec["split_header"]:
        return len(splits) == spec["count"] and all(e["writes"][0] == 2 for e in splits)
    return not splits


def _clock_evidence(events, spec):
    if "clock_probe" not in spec:
        return True
    offsets = [e["offset"] for e in events if e["kind"] == "clock_offset"]
    samples = [e["after"] - e["before"] for e in events if e["kind"] == "clock_sample"]
    return offsets == [spec["clock_probe"]] and samples and samples[0] >= offsets[0]


def _group_by(events, field):
    groups = defaultdict(list)
    for event in events:
        groups[event[field]].append(event)
    return groups


def _one_ordered_process(stream):
    sequences = [event["seq"] for event in stream]
    pids = {event["pid"] for event in stream}
    return sequences == list(range(1, len(stream) + 1)) and len(pids) == 1


def _valid_process_logs(events):
    actors = _group_by(events, "node_id")
    return (set(actors) == {"A", "B", "C", "proxy"}
            and len({event["pid"] for event in events}) == 4
            and all(_one_ordered_process(stream) for stream in actors.values()))


def _has_admission_evidence(events, spec):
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


def _operation_admissions(operation, events, parallel):
    admitted = {e["role"]: e for e in operation if e["kind"] == "admit"}
    return all(e["role"] in admitted and _admission_precedes_acceptance(admitted[e["role"]], e, events, parallel)
               for e in operation if e["kind"] == "accept")


def analyze_scenario(events, spec):
    count = spec["count"]
    result = classify(events, {"accept": {"initiator": count, "responder": count}},
                      valid=_valid_process_logs(events))
    if result["verdict"] != "PASS":
        return result
    operations = _group_by((e for e in events if e["operation_id"] is not None), "operation_id")
    if len(operations) != count or not _has_admission_evidence(events, spec):
        return _result("INCONCLUSIVE", "missing causal admission or occupancy evidence")
    return _validate_operations(operations, events, spec)


def _validate_operation(events, initiator):
    result = classify(events, {"accept": {"initiator": 1, "responder": 1}})
    if result["verdict"] != "PASS":
        return result
    if not _matching_session(events, initiator):
        return _result("FAIL", "participants disagree on the session")
    if not _wire_evidence(events, initiator):
        return _result("INCONCLUSIVE", "missing frame correlation")
    return result


def _validate_operations(operations, events, spec):
    session_ids = set()
    for operation in operations.values():
        result = _validate_operation(operation, spec["initiator"])
        if result["verdict"] != "PASS":
            return result
        if not _operation_admissions(operation, events, spec["parallel"]):
            return _result("INCONCLUSIVE", "admission does not precede acceptance within the operation")
        session_ids.update(e["session_id_hex"] for e in operation if e["kind"] == "accept")
    return _validate_scenario_evidence(events, spec, session_ids)


def _validate_scenario_evidence(events, spec, session_ids):
    if len(session_ids) != spec["count"]:
        return _result("FAIL", "duplicate session identifier", critical=True)
    if not _transport_evidence(events, spec) or not _clock_evidence(events, spec):
        return _result("INCONCLUSIVE", "missing transport or clock evidence")
    return _result("PASS", "correlated bilateral acceptance")
