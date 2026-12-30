"""Process workers using the unmodified HSL Auth v2 engine."""

from hashlib import sha256
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
import socket
from threading import Barrier
from time import monotonic_ns, time

from .envelope import FrameError, receive, send
from .events import Events, operation_id
from .keys import provider
from .proxy import LOOPBACK, serve


class Clock:
    def __init__(self):
        self.offset = 0

    def __call__(self):
        return time() + self.offset


class Node:
    def __init__(self, name, settings):
        from hsl import hsl_auth_v2 as hsl
        from pqc_provider import Keypair

        backend, _ = provider()
        public = {key: bytes.fromhex(value["pk_hex"]) for key, value in settings["registry"].items()}
        key = Keypair(public.pop(name), settings["key_path"].read_bytes())
        self.clock = Clock()
        self.events = Events(settings["path"], name, settings["id"], self.clock)
        config = protocol_config(hsl, settings["protocol"])
        self.engine = hsl.HSLAuthV2Engine(name, key, public, provider=backend, config=config, clock=self.clock)
        self.events.write("protocol_config", config=asdict(self.engine.config))
        self.hsl = hsl
        self.timeout = settings["timeout"]

    def accept(self, operation, session, role, start, processed):
        self.events.write("accept", operation, role=role, peer_id=session.peer_id,
                          session_id_hex=session.session_id.hex(), step_ns=monotonic_ns() - start,
                          msg_sha256=sha256(processed).hexdigest())

    def reject(self, operation, error, role, step):
        self.events.write("reject", operation, role=role, reason=str(error),
                          exc_class=type(error).__name__, step=step)

    def transport_fault(self, operation, error, role, step):
        self.events.write("frame_error", operation, **fault_record(error, role, step))

    def responder(self, stream):
        operation = None
        step = "receive_challenge"
        try:
            first = receive(stream, self.timeout)
            operation = operation_id(first)
            self.events.frame("rx", operation, first)
            step = "respond"
            challenge = self.hsl.Challenge.from_bytes(first)
            second = self.engine.respond(challenge).to_bytes()
            self.events.write("admit", operation, role="responder", peer_id=challenge.initiator_id)
            send(stream, second)
            self.events.frame("tx", operation, second)
            step = "receive_verify"
            third = receive(stream, self.timeout)
            self.events.frame("rx", operation, third)
            step = "complete"
            start = monotonic_ns()
            session = self.engine.complete(self.hsl.Verify.from_bytes(third))
            self.accept(operation, session, "responder", start, third)
        except self.hsl.HSLAuthError as error:
            self.reject(operation, error, "responder", step)
        except (FrameError, OSError) as error:
            self.transport_fault(operation, error, "responder", step)

    def initiate(self, port, attempt_id=None):
        operation = None
        step = CallStep("initiate")
        try:
            start = monotonic_ns()
            first = self.engine.initiate("B").to_bytes()
            operation = operation_id(first)
            self.events.write("attempt", operation, **attempt_fields(attempt_id, first))
            self.events.write("admit", operation, role="initiator", peer_id="B")
            self._exchange(port, first, operation, start, step)
        except self.hsl.HSLAuthError as error:
            self.reject(operation, error, "initiator", step.value)
        except (FrameError, OSError) as error:
            self.transport_fault(operation, error, "initiator", step.value)

    def _exchange(self, port, first, operation, start, step):
        step.value = "connect"
        with socket.create_connection((LOOPBACK, port), self.timeout) as stream:
            send(stream, first)
            self.events.frame("tx", operation, first)
            step.value = "receive_response"
            second = receive(stream, self.timeout)
            self.events.frame("rx", operation, second)
            step.value = "finish"
            proof, session = self.engine.finish(self.hsl.Response.from_bytes(second))
            self.accept(operation, session, "initiator", start, second)
            third = proof.to_bytes()
            step.value = "send_verify"
            send(stream, third)
            self.events.frame("tx", operation, third)
            if stream.recv(1):
                raise FrameError("extra data after final frame")

    def occupancy(self):
        self.events.write("occupancy", counts=asdict(self.engine.occupancy()))

    def clock_probe(self, offset):
        before = self.engine.initiate("B").timestamp
        self.clock.offset = offset
        self.events.write("clock_offset", offset=offset)
        after = self.engine.initiate("B").timestamp
        self.events.write("clock_sample", before=before, after=after)

    def batch(self, settings):
        count = settings["count"]
        identifiers = list(settings.get("attempt_ids") or [])
        if settings["parallel"]:
            self._parallel(settings["port"], identifiers, count)
        else:
            for index in range(count):
                attempt_id = identifiers[index] if index < len(identifiers) else None
                self.initiate(settings["port"], attempt_id)

    def _parallel(self, port, identifiers, count):
        barrier = Barrier(count, timeout=self.timeout)

        def worker(index):
            barrier.wait()
            attempt_id = identifiers[index] if index < len(identifiers) else None
            self.initiate(port, attempt_id)

        self.events.write("barrier", workers=count)
        with ThreadPoolExecutor(max_workers=count) as pool:
            list(pool.map(worker, range(count)))


def run_client(control, settings):
    with control:
        node = Node(settings["name"], settings)
        node.occupancy()
        control.send("ready")
        node.batch(control.recv())
        node.occupancy()
        if settings.get("clock_probe") is not None:
            node.clock_probe(settings["clock_probe"])
        control.send("complete")


def run_responder(control, settings):
    node = Node("B", settings)
    node.occupancy()
    serve(control, settings, node.responder)
    node.occupancy()


class CallStep:
    """Per-call step. Parallel handshakes must not share this object."""

    def __init__(self, value):
        self.value = value


def attempt_fields(attempt_id, payload):
    """Executor-assigned attempt joined later to the proxy connection by M1 digest."""
    return {
        "attempt_id": attempt_id or "not_applicable",
        "msg_sha256": sha256(payload).hexdigest(),
        "msg_type": payload[1] if len(payload) > 1 else "not_applicable",
        "role": "initiator",
    }


def fault_record(error, role, step, node_id=None):
    """Fields a real emitter must attach to a transport fault. No inferred digest."""
    fields = {"exc_class": type(error).__name__, "role": role, "step": step}
    if node_id is not None:
        fields["node_id"] = node_id
    return fields


def protocol_config(hsl, declared):
    parameters = dict(declared)
    parameters["capacity"] = hsl.HSLAuthV2Capacity(**parameters["capacity"])
    config = hsl.HSLAuthV2Config(**parameters)
    if asdict(config) != declared:
        raise ValueError("incomplete declared protocol configuration")
    return config
