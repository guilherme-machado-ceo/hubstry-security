"""Thread-safe, per-process evidence for the laboratory."""

from collections import defaultdict
from hashlib import sha256
import json
import os
from threading import Lock
from time import monotonic_ns, time


class Events:
    def __init__(self, path, node_id, scenario, clock=time):
        self.path = path
        self.node_id = node_id
        self.scenario = scenario
        self.clock = clock
        self.sequence = 0
        self.lock = Lock()

    def write(self, kind, operation_id=None, **fields):
        with self.lock:
            self.sequence += 1
            row = {
                "kind": kind, "operation_id": operation_id,
                "node_id": self.node_id, "scenario": self.scenario, "pid": os.getpid(),
                "seq": self.sequence, "ts_mono_ns": monotonic_ns(),
                "ts_wall": time(), "clock_value": self.clock(), **fields,
            }
            with self.path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(row, sort_keys=True) + "\n")

    def frame(self, kind, operation_id, payload):
        self.write(kind, operation_id, msg_type=payload[1] if len(payload) > 1 else None,
                   msg_sha256=sha256(payload).hexdigest(), len=len(payload))


def operation_id(challenge):
    return sha256(challenge).hexdigest()


def same_local_operation(left, right):
    return all(left.get(key) == right.get(key) for key in ("node_id", "role", "operation_id"))


def group_by(events, field):
    groups = defaultdict(list)
    for event in events:
        groups[event[field]].append(event)
    return groups


def _one_ordered_process(stream):
    sequences = [event["seq"] for event in stream]
    pids = {event["pid"] for event in stream}
    return sequences == list(range(1, len(stream) + 1)) and len(pids) == 1


def valid_process_logs(events):
    actors = group_by(events, "node_id")
    return (set(actors) == {"A", "B", "C", "proxy"}
            and len({event["pid"] for event in events}) == 4
            and all(_one_ordered_process(stream) for stream in actors.values()))
