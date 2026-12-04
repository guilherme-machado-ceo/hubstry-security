"""Pass-through relay for legitimate laboratory handshakes on loopback."""

import socket
from socketserver import BaseRequestHandler, ThreadingTCPServer
from threading import Thread

from .envelope import FrameError, receive, send
from .events import Events, operation_id

LOOPBACK = "127.0.0.1"


class LocalServer(ThreadingTCPServer):
    request_queue_size = 32
    daemon_threads = True


def relay(connection, upstream_port, events, config):
    timeout = config["timeout"]
    operation = None
    try:
        first = receive(connection, timeout)
        operation = operation_id(first)
        with socket.create_connection((LOOPBACK, upstream_port), timeout) as upstream:
            _forward(events, operation, first, upstream, config["split_header"])
            _forward(events, operation, receive(upstream, timeout), connection, False)
            _forward(events, operation, receive(connection, timeout), upstream, False)
            if upstream.recv(1):
                raise FrameError("extra data after final frame")
    except (FrameError, OSError) as error:
        events.write("frame_error", operation, exc_class=type(error).__name__)


def _forward(events, operation, payload, destination, split):
    events.frame("rx", operation, payload)
    send(destination, payload, split_header=split)
    events.frame("tx", operation, payload)
    if split:
        events.write("split_header", operation, writes=[2, 2 + len(payload)])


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
    serve(control, settings, lambda sock: relay(sock, settings["upstream"], events, settings))
