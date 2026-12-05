"""Deterministic offline analysis of captured handshake events."""

import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
from subprocess import CalledProcessError

from .provenance import verify_checksums, verify_sources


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
    return any(e["kind"] == "admit" and _same_local_operation(e, rejection)
               and rejection.get("operation_id") and e["seq"] < rejection["seq"] for e in events)


def _same_local_operation(left, right):
    return all(left.get(key) == right.get(key) for key in ("node_id", "role", "operation_id"))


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
    if not _same_local_operation(admission, acceptance) or admission["peer_id"] != acceptance["peer_id"]:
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


def _read_events(directory):
    files = sorted(directory.glob("*.jsonl"))
    return [json.loads(line) for path in files for line in path.read_text().splitlines()]


def _effective_protocol_matches(events, protocol):
    configurations = [e for e in events if e["kind"] == "protocol_config"]
    return (Counter(e["node_id"] for e in configurations) == {"A": 1, "B": 1, "C": 1}
            and all(e["config"] == protocol and e["seq"] == 1 for e in configurations))


def analyze(directory, *, collecting=False):
    """Verify archived evidence before reanalysis and write only during collection."""
    try:
        verdicts, samples = _analyze_evidence(directory, collecting=collecting)
    except (OSError, ValueError, KeyError, TypeError, CalledProcessError) as error:
        verdicts = {"campaign": _result("INVALID", f"evidence validation failed: {error}")}
        samples = []
    if collecting:
        _save_results(directory, verdicts, samples)
    return verdicts


def _analyze_evidence(directory, *, collecting):
    if not collecting:
        verify_checksums(directory)
    manifest = json.loads((directory / "manifest.json").read_text())
    if manifest["status"] != "ready":
        return {"campaign": _result("INVALID", manifest["reason"])}, []
    criteria_bytes = (directory / "criteria.json").read_bytes()
    verify_sources(manifest, criteria_bytes)
    criteria = json.loads(criteria_bytes)
    protocol = manifest.get("protocol")
    if protocol != criteria["protocol"] and "protocol" in manifest:
        raise ValueError("manifest protocol differs from the registered criteria")
    return _evaluate_scenarios(directory / "events", criteria["scenarios"], protocol)


def _evaluate_scenarios(directory, scenarios, protocol):
    verdicts = {}
    samples = []
    for scenario in scenarios:
        identifier = scenario["id"]
        events = _read_events(directory / identifier)
        result = _evaluate_scenario(events, scenario, protocol)
        verdicts[identifier] = result
        if result["verdict"] != "INVALID":
            samples.extend(_samples(events))
    return verdicts, samples


def _evaluate_scenario(events, scenario, protocol):
    if protocol is not None and not _effective_protocol_matches(events, protocol):
        return _result("INVALID", "effective protocol configuration mismatch")
    return analyze_scenario(events, scenario)


def _samples(events):
    return [(e["scenario"], e["operation_id"], e["role"], e["step_ns"])
            for e in events if e["kind"] == "accept"]


def _save_results(directory, verdicts, samples):
    (directory / "verdicts.json").write_text(json.dumps(verdicts, indent=2, sort_keys=True) + "\n")
    with (directory / "metrics.csv").open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["scenario", "operation_id", "role", "step_ns"])
        writer.writerows(sorted(samples))
    summary = [f"- OBSERVED {k}: {v['verdict']} ({v['reason']})." for k, v in sorted(verdicts.items())]
    (directory / "summary.md").write_text("# Local evidence\n\n" + "\n".join(summary) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", required=True, type=Path)
    verdicts = analyze(parser.parse_args().evidence)
    print(json.dumps(verdicts, indent=2, sort_keys=True))
    if any(result["verdict"] == "INVALID" for result in verdicts.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
