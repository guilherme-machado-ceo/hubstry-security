"""Pass-through relay for legitimate laboratory handshakes on loopback."""

from functools import partial
from hashlib import sha256
import socket
from socketserver import BaseRequestHandler, ThreadingTCPServer
from threading import Event, Lock, Thread

from .actions import apply_named
from .envelope import FrameError, receive, send
from .events import Events, operation_id

LOOPBACK = "127.0.0.1"
_serial = 0
_serial_lock = Lock()


class LocalServer(ThreadingTCPServer):
    request_queue_size = 32
    daemon_threads = True


def relay(connection, upstream_port, events, config):
    if config.get("fault"):
        _relay_fault(connection, upstream_port, events, config)
        return
    timeout = config["timeout"]
    operation = None
    try:
        first = receive(connection, timeout)
        operation = operation_id(first)
        _record_m1(events, operation, first, connection_id_of(connection))
        with socket.create_connection((LOOPBACK, upstream_port), timeout) as upstream:
            split = config["split_header"]
            _forward(events, operation, first, partial(send, upstream, split_header=split))
            if split:
                events.write("split_header", operation, writes=[2, 2 + len(first)])
            _forward(events, operation, receive(upstream, timeout), partial(send, connection))
            _forward(events, operation, receive(connection, timeout), partial(send, upstream))
            if upstream.recv(1):
                raise FrameError("extra data after final frame")
    except (FrameError, OSError) as error:
        events.write("frame_error", operation, exc_class=type(error).__name__,
                     role="relay", step="forward")


class ReorderGate:
    """Swap two same-direction frames from two parallel attempts.

    Choice recorded for this laboratory: reorder does not swap M1 and M3 inside
    one handshake, because M3 cannot exist until M1 has been delivered. A single
    handshake times out and invents no frame.
    """

    def __init__(self, timeout):
        self.timeout = timeout
        self.lock = Lock()
        self.pending = []
        self.ready = Event()
        self.sent_first = Event()
        self.error = None

    def submit(self, frame):
        with self.lock:
            if len(self.pending) >= 2:
                self.error = ValueError("reorder expects two parallel attempts")
                self.ready.set()
                raise self.error
            self.pending.append(frame)
            index = len(self.pending) - 1
            if index == 1:
                self.ready.set()
        if not self.ready.wait(self.timeout):
            raise TimeoutError("reorder peer did not arrive")
        if self.error is not None:
            raise self.error
        if index == 1:
            return "first"
        if not self.sent_first.wait(self.timeout):
            raise TimeoutError("reorder peer did not arrive")
        return "second"

    def mark_first_sent(self):
        self.sent_first.set()


def connection_id_of(stream):
    global _serial
    with _serial_lock:
        _serial += 1
        serial = _serial
    try:
        peer = stream.getpeername()
    except OSError:
        peer = "not_applicable"
    return f"{getattr(stream, 'family', 'unknown')}:{serial}:{peer}"


def _record_m1(events, operation, payload, connection_id):
    events.write("m1", operation, connection_id=connection_id,
                 msg_sha256=sha256(payload).hexdigest(),
                 msg_type=payload[1] if len(payload) > 1 else "not_applicable",
                 attempt_id="not_applicable")


def _relay_fault(connection, upstream_port, events, config):
    """Apply the declared action to target_msg and forward the other frames."""
    if config.get("fault") == "reorder":
        _relay_reorder(connection, upstream_port, events, config)
        return
    timeout = config["timeout"]
    target = int(config.get("target_msg", 1))
    operation = None
    try:
        if target not in (1, 2, 3):
            raise ValueError("target_msg must be 1, 2 or 3")
        first = receive(connection, timeout)
        operation = operation_id(first)
        connection_id = connection_id_of(connection)
        _record_m1(events, operation, first, connection_id)
        with socket.create_connection((LOOPBACK, upstream_port), timeout) as upstream:
            _deliver(1, target, upstream, first, events, operation, config, connection_id)
            second = receive(upstream, timeout)
            _deliver(2, target, connection, second, events, operation, config, connection_id)
            third = receive(connection, timeout)
            _deliver(3, target, upstream, third, events, operation, config, connection_id)
            if upstream.recv(1):
                raise FrameError("extra data after final frame")
    except (FrameError, OSError, ValueError) as error:
        events.write("frame_error", operation, exc_class=type(error).__name__,
                     role="relay", step="fault")


def _deliver(number, target, destination, payload, events, operation, config, connection_id):
    if number != target:
        send(destination, payload)
        events.frame("tx", operation, payload)
        return
    apply_named(config["fault"], destination, payload, events, config.get("attempt_id"),
                connection_id, config)


def _relay_reorder(connection, upstream_port, events, config):
    timeout = config["timeout"]
    gate = config.get("reorder_gate")
    operation = None
    try:
        if gate is None:
            raise ValueError("reorder requires a shared gate")
        first = receive(connection, timeout)
        operation = operation_id(first)
        connection_id = connection_id_of(connection)
        _record_m1(events, operation, first, connection_id)
        order = gate.submit(first)
        with socket.create_connection((LOOPBACK, upstream_port), timeout) as upstream:
            send(upstream, first)
            events.write("proxy_action", operation, action="reorder",
                         attempt_id=config.get("attempt_id") or "not_applicable",
                         connection_id=connection_id, msg_type=first[1] if len(first) > 1 else "not_applicable",
                         sha256_before=sha256(first).hexdigest(), sha256_after=sha256(first).hexdigest(),
                         physical_segmentation="not_observed")
            if order == "first":
                gate.mark_first_sent()
            second = receive(upstream, timeout)
            send(connection, second)
            third = receive(connection, timeout)
            send(upstream, third)
            if upstream.recv(1):
                raise FrameError("extra data after final frame")
    except TimeoutError:
        events.write("frame_error", operation, exc_class="TimeoutError", role="relay", step="reorder")
    except (FrameError, OSError, ValueError) as error:
        events.write("frame_error", operation, exc_class=type(error).__name__,
                     role="relay", step="reorder")


def _forward(events, operation, payload, deliver):
    events.frame("rx", operation, payload)
    deliver(payload)
    events.frame("tx", operation, payload)


def serve(control, settings, relay_connection):
    """Serve loopback until the parent finishes the bounded local scenario."""
    class Handler(BaseRequestHandler):
        def handle(self):
            self.request.settimeout(settings["timeout"])
            relay_connection(self.request)

    with LocalServer((LOOPBACK, 0), Handler) as server:
        with control:
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            control.send(server.server_address[1])
            try:
                control.recv()
            finally:
                server.shutdown()
                thread.join()


def run_proxy(control, settings):
    events = Events(settings["path"], "proxy", settings["id"])
    if settings.get("fault") == "reorder" and "reorder_gate" not in settings:
        settings["reorder_gate"] = ReorderGate(settings["timeout"])
    serve(control, settings, lambda sock: relay(sock, settings["upstream"], events, settings))
