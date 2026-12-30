"""Parallel handshakes must not share the step of another call."""

from pathlib import Path
from threading import Barrier, Thread

from lab.hsl_v2_dlt.campaign import assign_attempt_ids
from lab.hsl_v2_dlt.node import CallStep, attempt_fields


def test_local_steps_do_not_cross_and_the_node_does_not_store_one():
    barrier = Barrier(2)
    seen = {}

    def worker(name):
        step = CallStep("initiate")
        barrier.wait()
        step.value = f"finish-{name}"
        barrier.wait()
        seen[name] = step.value

    threads = [Thread(target=worker, args=(name,)) for name in ("A", "B")]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(2)
    assert seen == {"A": "finish-A", "B": "finish-B"}
    source = Path(__file__).resolve().parents[2].joinpath("lab/hsl_v2_dlt/node.py").read_text(encoding="utf-8")
    assert "self._step" not in source


def test_executor_assigns_distinct_attempt_identifiers():
    first = assign_attempt_ids("POS-01", 2)
    second = assign_attempt_ids("POS-01", 2)
    assert len(set(first + second)) == 4
    payload = b"\x01\x01m1"
    fields = attempt_fields(first[0], payload)
    assert fields["attempt_id"] == first[0]
    assert fields["msg_type"] == 1
    assert len(fields["msg_sha256"]) == 64
