"""Correlate process records for the registered positive scenarios."""

from .admissions import has_admission_evidence, operation_admissions
from .events import group_by, valid_process_logs
from .transport_evidence import clock_evidence, transport_evidence, wire_evidence
from .verdicts import _result, classify


def _matching_session(events, initiator):
    accepted = {e["role"]: e for e in events if e["kind"] == "accept"}
    left, right = accepted["initiator"], accepted["responder"]
    return (left["session_id_hex"] == right["session_id_hex"]
            and (left["node_id"], left["peer_id"]) == (initiator, "B")
            and (right["node_id"], right["peer_id"]) == ("B", initiator))


def analyze_scenario(events, spec):
    if spec.get("correlate"):
        from .correlation import correlate_attempts

        linked = correlate_attempts(events)
        if linked["verdict"] != "PASS":
            return linked
    count = spec["count"]
    result = classify(events, {"accept": {"initiator": count, "responder": count}},
                      valid=valid_process_logs(events))
    if result["verdict"] != "PASS":
        return result
    operations = group_by((e for e in events if e["operation_id"] is not None), "operation_id")
    if len(operations) != count or not has_admission_evidence(events, spec):
        return _result("INCONCLUSIVE", "missing causal admission or occupancy evidence")
    return _validate_operations(operations, events, spec)


def _validate_operation(events, initiator):
    result = classify(events, {"accept": {"initiator": 1, "responder": 1}})
    if result["verdict"] != "PASS":
        return result
    if not _matching_session(events, initiator):
        return _result("FAIL", "participants disagree on the session")
    if not wire_evidence(events, initiator):
        return _result("INCONCLUSIVE", "missing frame correlation")
    return result


def _validate_operations(operations, events, spec):
    session_ids = set()
    for operation in operations.values():
        result = _validate_operation(operation, spec["initiator"])
        if result["verdict"] != "PASS":
            return result
        if not operation_admissions(operation, events, spec["parallel"]):
            return _result("INCONCLUSIVE", "admission does not precede acceptance within the operation")
        session_ids.update(e["session_id_hex"] for e in operation if e["kind"] == "accept")
    return _validate_scenario_evidence(events, spec, session_ids)


def _validate_scenario_evidence(events, spec, session_ids):
    if len(session_ids) != spec["count"]:
        return _result("FAIL", "duplicate session identifier", critical=True)
    if not transport_evidence(events, spec) or not clock_evidence(events, spec):
        return _result("INCONCLUSIVE", "missing transport or clock evidence")
    return _result("PASS", "correlated bilateral acceptance")
