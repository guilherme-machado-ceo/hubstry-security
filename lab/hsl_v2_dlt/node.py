"""Process workers using the unmodified HSL Auth v2 engine."""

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

    def accept(self, operation, session, role, start):
        self.events.write("accept", operation, role=role, peer_id=session.peer_id,
                          session_id_hex=session.session_id.hex(), step_ns=monotonic_ns() - start)

    def reject(self, operation, error, role):
        self.events.write("reject", operation, role=role, reason=str(error),
                          exc_class=type(error).__name__)

    def responder(self, stream):
        operation = None
        try:
            first = receive(stream, self.timeout)
            operation = operation_id(first)
            self.events.frame("rx", operation, first)
            challenge = self.hsl.Challenge.from_bytes(first)
            second = self.engine.respond(challenge).to_bytes()
            self.events.write("admit", operation, role="responder", peer_id=challenge.initiator_id)
            send(stream, second)
            self.events.frame("tx", operation, second)
            third = receive(stream, self.timeout)
            self.events.frame("rx", operation, third)
            start = monotonic_ns()
            session = self.engine.complete(self.hsl.Verify.from_bytes(third))
            self.accept(operation, session, "responder", start)
        except self.hsl.HSLAuthError as error:
            self.reject(operation, error, "responder")
        except (FrameError, OSError) as error:
            self.events.write("frame_error", operation, exc_class=type(error).__name__)

    def initiate(self, port):
        operation = None
        try:
            start = monotonic_ns()
            first = self.engine.initiate("B").to_bytes()
            operation = operation_id(first)
            self.events.write("admit", operation, role="initiator", peer_id="B")
            self._exchange(port, first, operation, start)
        except self.hsl.HSLAuthError as error:
            self.reject(operation, error, "initiator")
        except (FrameError, OSError) as error:
            self.events.write("frame_error", operation, exc_class=type(error).__name__)

    def _exchange(self, port, first, operation, start):
        with socket.create_connection((LOOPBACK, port), self.timeout) as stream:
            send(stream, first)
            self.events.frame("tx", operation, first)
            second = receive(stream, self.timeout)
            self.events.frame("rx", operation, second)
            proof, session = self.engine.finish(self.hsl.Response.from_bytes(second))
            self.accept(operation, session, "initiator", start)
            third = proof.to_bytes()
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
        if settings["parallel"]:
            self._parallel(settings["port"], count)
        else:
            for _ in range(count):
                self.initiate(settings["port"])

    def _parallel(self, port, count):
        barrier = Barrier(count, timeout=self.timeout)

        def worker():
            barrier.wait()
            self.initiate(port)

        self.events.write("barrier", workers=count)
        with ThreadPoolExecutor(max_workers=count) as pool:
            list(pool.map(lambda _: worker(), range(count)))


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


def protocol_config(hsl, declared):
    parameters = dict(declared)
    parameters["capacity"] = hsl.HSLAuthV2Capacity(**parameters["capacity"])
    config = hsl.HSLAuthV2Config(**parameters)
    if asdict(config) != declared:
        raise ValueError("incomplete declared protocol configuration")
    return config
