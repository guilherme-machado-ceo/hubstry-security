"""Verify transport observations and clock probes in laboratory records."""

from collections import Counter


def _message_forwarded(frames, number, sender, receiver):
    message = [e for e in frames if e["msg_type"] == number]
    route = Counter((e["node_id"], e["kind"]) for e in message)
    expected = Counter([(sender, "tx"), ("proxy", "rx"), ("proxy", "tx"), (receiver, "rx")])
    return route == expected and len({e["msg_sha256"] for e in message}) == 1


def wire_evidence(events, initiator):
    frames = [e for e in events if e["kind"] in {"rx", "tx"}]
    return all(_message_forwarded(frames, number, sender, receiver)
               for number, sender, receiver in ((1, initiator, "B"), (2, "B", initiator), (3, initiator, "B")))


def transport_evidence(events, spec):
    splits = [e for e in events if e["kind"] == "split_header"]
    if spec["split_header"]:
        return len(splits) == spec["count"] and all(e["writes"][0] == 2 for e in splits)
    return not splits


def clock_evidence(events, spec):
    if "clock_probe" not in spec:
        return True
    offsets = [e["offset"] for e in events if e["kind"] == "clock_offset"]
    samples = [e["after"] - e["before"] for e in events if e["kind"] == "clock_sample"]
    return offsets == [spec["clock_probe"]] and samples and samples[0] >= offsets[0]


def declared_timeout(errors, expected):
    if len(errors) != 1 or errors[0].get("exc_class") != "TimeoutError":
        return False
    declaration = expected.get("intentional_timeout")
    fields = ("node_id", "role", "step")
    return (isinstance(declaration, dict)
            and all(declaration.get(key) and declaration[key] == errors[0].get(key) for key in fields))


def legacy_timeout(errors, expected):
    # Compatibility for the original context-free synthetic classifier fixture.
    # Recorded scenario evidence always supplies a node_id and needs a structured declaration.
    return (expected.get("intentional_timeout") is True
            and errors == [{"kind": "frame_error", "exc_class": "TimeoutError"}])
