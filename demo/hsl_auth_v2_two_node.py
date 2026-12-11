"""Two-process, TCP-loopback demonstration of the existing HSL Auth v2 flow.

Run ``python -m demo.hsl_auth_v2_two_node --json``. The demonstrator uses the
real ML-DSA-65 liboqs backend and never falls back to simulated cryptography.
"""

from __future__ import annotations

import argparse
import json
import multiprocessing
import socket
import struct
import sys
import time
from contextlib import closing, redirect_stdout
from dataclasses import dataclass
from enum import Enum
from io import StringIO
from pathlib import Path
from typing import Any

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
LOOPBACK_ADDRESS = "127.0.0.1"
MAX_FRAME_PAYLOAD = 4096
DEFAULT_TIMEOUT_SECONDS = 2.0
INITIATOR_ID = "initiator"
RESPONDER_ID = "responder"


class DemoError(RuntimeError):
    """Base error for a failed two-node demonstration."""


class RealBackendUnavailable(DemoError):
    """Raised when the required real ML-DSA-65 backend is unavailable."""


class LoopbackAddressError(DemoError):
    """Raised when an endpoint is not exactly the IPv4 loopback address."""


class FrameError(DemoError):
    """Raised for bounded framing violations in the demonstrator transport."""


class TransportClosed(DemoError):
    """Raised when a peer closes a framed transport before a message completes."""


class TransportError(DemoError):
    """Raised for socket failures that are neither timeout nor clean closure."""


class NodeFailure(DemoError):
    """Raised when either independent node reports a failed handshake."""


class FaultPlan(str, Enum):
    """Deterministic test seams; normal CLI execution always uses NONE."""

    NONE = "none"
    MALFORMED_CHALLENGE = "malformed_challenge"
    MALFORMED_RESPONSE = "malformed_response"
    CORRUPT_RESPONSE_SIGNATURE = "corrupt_response_signature"
    CORRUPT_VERIFY_SIGNATURE = "corrupt_verify_signature"
    STALL_BEFORE_RESPONSE = "stall_before_response"
    CLOSE_AFTER_CHALLENGE = "close_after_challenge"
    TRANSPORT_ERROR = "transport_error"


@dataclass(frozen=True)
class TwoNodeRun:
    """Private controller result; CLI serialization exposes only public fields."""

    session_id: str
    duration_ms: float
    port: int
    initiator_pid: int
    responder_pid: int
    initiator_exitcode: int
    responder_exitcode: int

    def public_result(self) -> dict[str, Any]:
        return {
            "demo": "mvp-01-two-node",
            "transport": "tcp-loopback",
            "initiator": INITIATOR_ID,
            "responder": RESPONDER_ID,
            "algorithm": "ML-DSA-65",
            "authenticated": True,
            "result": "PASS",
            "session_id": self.session_id,
            "session_id_note": "Public correlation identifier only; not a cryptographic key or secret.",
            "duration_ms": self.duration_ms,
        }


@dataclass
class _NodeControllers:
    responder_process: Any = None
    responder_control: Any = None
    initiator_process: Any = None
    initiator_control: Any = None


@dataclass(frozen=True)
class _InitiatorConfiguration:
    port: int
    responder_public_key: bytes
    timeout_seconds: float
    fault: FaultPlan


@dataclass(frozen=True)
class _HandshakeExchange:
    responder_ready: dict[str, Any]
    initiator_result: dict[str, Any]
    responder_result: dict[str, Any]


@dataclass(frozen=True)
class _RunConfiguration:
    timeout_seconds: float
    fault: FaultPlan


def validate_loopback_address(address: str) -> str:
    """Accept only the exact loopback endpoint used by this demonstrator."""
    if address != LOOPBACK_ADDRESS:
        raise LoopbackAddressError("MVP-01 accepts only 127.0.0.1")
    return address


def _remaining_timeout(deadline: float) -> float:
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise TimeoutError("transport frame timeout")
    return remaining


def _read_exact(sock: socket.socket, size: int, deadline: float) -> bytes:
    chunks: list[bytes] = []
    remaining = size
    while remaining:
        sock.settimeout(_remaining_timeout(deadline))
        try:
            chunk = sock.recv(remaining)
        except socket.timeout as error:
            raise TimeoutError("transport frame timeout") from error
        except OSError as error:
            raise TransportError(f"transport receive failed: {error}") from error
        if not chunk:
            raise TransportClosed("peer closed transport before completing a frame")
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def receive_frame(sock: socket.socket, timeout_seconds: float) -> bytes:
    """Receive one length-prefixed demonstrator frame under a shared deadline."""
    previous_timeout = sock.gettimeout()
    deadline = time.monotonic() + timeout_seconds
    try:
        length = struct.unpack("!I", _read_exact(sock, 4, deadline))[0]
        if not 0 < length <= MAX_FRAME_PAYLOAD:
            raise FrameError("frame payload length is outside the demonstrator limit")
        return _read_exact(sock, length, deadline)
    finally:
        sock.settimeout(previous_timeout)


def send_frame(sock: socket.socket, payload: bytes) -> None:
    """Send one bounded length-prefixed demonstrator frame."""
    if not isinstance(payload, bytes) or not 0 < len(payload) <= MAX_FRAME_PAYLOAD:
        raise FrameError("frame payload length is outside the demonstrator limit")
    try:
        sock.sendall(struct.pack("!I", len(payload)) + payload)
    except socket.timeout as error:
        raise TimeoutError("transport frame timeout") from error
    except OSError as error:
        raise TransportError(f"transport send failed: {error}") from error


def _ensure_repository_imports() -> None:
    for path in (REPOSITORY_ROOT, REPOSITORY_ROOT / "post-quantum"):
        path_string = str(path)
        if path_string not in sys.path:
            sys.path.insert(0, path_string)


def _load_real_components() -> tuple[Any, Any, Any, Any, Any, Any]:
    """Load only existing public HSL Auth v2 and PQC provider interfaces."""
    _ensure_repository_imports()
    try:
        from hsl.hsl_auth_v2 import (
            Challenge,
            HSLAuthV2Engine,
            REQUIRED_SIG_ALGORITHM,
            Response,
            Verify,
        )
        from pqc_provider import PQCProvider
    except (ImportError, RuntimeError) as error:
        raise RealBackendUnavailable(
            "The real ML-DSA-65 liboqs backend is unavailable; no fallback exists."
        ) from error
    return PQCProvider, HSLAuthV2Engine, Challenge, Response, Verify, REQUIRED_SIG_ALGORITHM


def _new_provider() -> Any:
    """Create the public provider and convert backend failures to demo errors."""
    PQCProvider, _, _, _, _, _ = _load_real_components()
    try:
        return PQCProvider()
    except RuntimeError as error:
        raise RealBackendUnavailable(
            "The real ML-DSA-65 liboqs backend is unavailable; no fallback exists."
        ) from error


def _preflight_backend() -> None:
    try:
        provider = _new_provider()
    except RealBackendUnavailable:
        raise
    except RuntimeError as error:
        raise RealBackendUnavailable(
            "The real ML-DSA-65 liboqs backend is unavailable; no fallback exists."
        ) from error
    _, _, _, _, _, algorithm = _load_real_components()
    metadata = provider.backend_metadata()
    if not metadata.get("algorithms", {}).get(algorithm, {}).get("available", False):
        raise RealBackendUnavailable("The detected backend does not provide ML-DSA-65.")


def _send_control(connection: Any, message: dict[str, Any]) -> None:
    connection.send(message)


def _node_error(connection: Any, role: str, error: Exception) -> None:
    _send_control(
        connection,
        {
            "status": "error",
            "role": role,
            "error_type": type(error).__name__,
            "error": str(error),
        },
    )


def _mutate(payload: bytes) -> bytes:
    return payload[:-1] + bytes([payload[-1] ^ 1])


def _response_payload(response: Any, fault: FaultPlan, timeout_seconds: float) -> bytes:
    if fault is FaultPlan.STALL_BEFORE_RESPONSE:
        time.sleep(timeout_seconds * 1.5)
    if fault is FaultPlan.TRANSPORT_ERROR:
        raise TransportError("injected transport error")
    payload = response.to_bytes()
    if fault is FaultPlan.MALFORMED_RESPONSE:
        return payload[:1]
    if fault is FaultPlan.CORRUPT_RESPONSE_SIGNATURE:
        return _mutate(payload)
    return payload


def _responder_node(connection: Any, timeout_seconds: float, fault: FaultPlan) -> None:
    """Run the responder in an independently spawned process."""
    try:
        validate_loopback_address(LOOPBACK_ADDRESS)
        with redirect_stdout(sys.stderr):
            provider = _new_provider()
        _, Engine, Challenge, _, Verify, _ = _load_real_components()
        keypair = provider.generate_sig_keypair()
        with closing(socket.socket(socket.AF_INET, socket.SOCK_STREAM)) as listener:
            listener.bind((LOOPBACK_ADDRESS, 0))
            listener.listen(1)
            listener.settimeout(timeout_seconds)
            _send_control(
                connection,
                {"status": "ready", "port": listener.getsockname()[1], "public_key": keypair.public_key},
            )
            peer = connection.recv()
            peer_key = peer["public_key"]
            engine = Engine(RESPONDER_ID, keypair, {INITIATOR_ID: peer_key}, provider)
            try:
                stream, _ = listener.accept()
            except socket.timeout as error:
                raise TimeoutError("responder accept timeout") from error
            with closing(stream):
                challenge_payload = receive_frame(stream, timeout_seconds)
                if fault is FaultPlan.MALFORMED_CHALLENGE:
                    challenge_payload = challenge_payload[:1]
                challenge = Challenge.from_bytes(challenge_payload)
                if fault is FaultPlan.CLOSE_AFTER_CHALLENGE:
                    raise TransportClosed("responder closed after challenge")
                response = engine.respond(challenge)
                send_frame(stream, _response_payload(response, fault, timeout_seconds))
                verify_payload = receive_frame(stream, timeout_seconds)
                verify = Verify.from_bytes(verify_payload)
                session = engine.complete(verify)
        _send_control(connection, {"status": "ok", "role": RESPONDER_ID, "session_id": session.session_id.hex()})
    except Exception as error:
        _node_error(connection, RESPONDER_ID, error)
    finally:
        connection.close()


def _connect_loopback(port: int, timeout_seconds: float) -> socket.socket:
    """Open a bounded connection to the only allowed demonstrator endpoint."""
    validate_loopback_address(LOOPBACK_ADDRESS)
    try:
        return socket.create_connection((LOOPBACK_ADDRESS, port), timeout=timeout_seconds)
    except OSError as error:
        raise TransportError(f"loopback connection failed: {error}") from error


def _initiator_node(connection: Any, configuration: _InitiatorConfiguration) -> None:
    """Run the initiator in an independently spawned process."""
    port = configuration.port
    responder_public_key = configuration.responder_public_key
    timeout_seconds = configuration.timeout_seconds
    fault = configuration.fault
    try:
        validate_loopback_address(LOOPBACK_ADDRESS)
        with redirect_stdout(sys.stderr):
            provider = _new_provider()
        _, Engine, _, Response, _, _ = _load_real_components()
        keypair = provider.generate_sig_keypair()
        _send_control(connection, {"status": "identity", "public_key": keypair.public_key})
        connection.recv()
        engine = Engine(INITIATOR_ID, keypair, {RESPONDER_ID: responder_public_key}, provider)
        stream = _connect_loopback(port, timeout_seconds)
        with closing(stream):
            challenge = engine.initiate(RESPONDER_ID)
            challenge_payload = challenge.to_bytes()
            if fault is FaultPlan.MALFORMED_CHALLENGE:
                challenge_payload = challenge_payload[:1]
            send_frame(stream, challenge_payload)
            response = Response.from_bytes(receive_frame(stream, timeout_seconds))
            verify, session = engine.finish(response)
            verify_payload = verify.to_bytes()
            if fault is FaultPlan.CORRUPT_VERIFY_SIGNATURE:
                verify_payload = _mutate(verify_payload)
            send_frame(stream, verify_payload)
        _send_control(connection, {"status": "ok", "role": INITIATOR_ID, "session_id": session.session_id.hex()})
    except Exception as error:
        _node_error(connection, INITIATOR_ID, error)
    finally:
        connection.close()


def _receive_control(connection: Any, timeout_seconds: float) -> dict[str, Any]:
    if not connection.poll(timeout_seconds):
        raise TimeoutError("node control channel timeout")
    try:
        return connection.recv()
    except EOFError as error:
        raise TransportClosed("node closed its control channel unexpectedly") from error


def _require_status(message: dict[str, Any], status: str) -> dict[str, Any]:
    if message.get("status") != status:
        raise NodeFailure(
            f"{message.get('role', 'node')} failed with {message.get('error_type', 'unexpected result')}: "
            f"{message.get('error', '')}"
        )
    return message


def _wait_for_exit(process: Any, timeout_seconds: float) -> int:
    process.join(timeout_seconds)
    if process.is_alive():
        raise TimeoutError(f"{process.name} did not exit before the cleanup deadline")
    return process.exitcode


def _cleanup_process(process: Any) -> None:
    if process is None:
        return
    if process.is_alive():
        process.terminate()
    process.join(DEFAULT_TIMEOUT_SECONDS)
    process.close()


def _start_responder(
    controllers: _NodeControllers,
    context: Any,
    configuration: _RunConfiguration,
) -> dict[str, Any]:
    timeout_seconds = configuration.timeout_seconds
    fault = configuration.fault
    parent, child = context.Pipe()
    process = context.Process(
        name="mvp-01-responder",
        target=_responder_node,
        args=(child, timeout_seconds, fault),
    )
    process.start()
    child.close()
    controllers.responder_process = process
    controllers.responder_control = parent
    return _require_status(_receive_control(parent, timeout_seconds), "ready")


def _start_initiator(
    controllers: _NodeControllers,
    context: Any,
    responder_ready: dict[str, Any],
    configuration: _RunConfiguration,
) -> None:
    timeout_seconds = configuration.timeout_seconds
    fault = configuration.fault
    parent, child = context.Pipe()
    configuration = _InitiatorConfiguration(
        port=responder_ready["port"],
        responder_public_key=responder_ready["public_key"],
        timeout_seconds=timeout_seconds,
        fault=fault,
    )
    process = context.Process(
        name="mvp-01-initiator",
        target=_initiator_node,
        args=(child, configuration),
    )
    process.start()
    child.close()
    controllers.initiator_process = process
    controllers.initiator_control = parent


def _coordinate_nodes(
    controllers: _NodeControllers,
    responder_ready: dict[str, Any],
    timeout_seconds: float,
) -> _HandshakeExchange:
    identity = _require_status(_receive_control(controllers.initiator_control, timeout_seconds), "identity")
    _send_control(controllers.responder_control, {"public_key": identity["public_key"]})
    _send_control(controllers.initiator_control, {"command": "start"})
    initiator_result = _require_status(
        _receive_control(controllers.initiator_control, timeout_seconds * 2),
        "ok",
    )
    responder_result = _require_status(
        _receive_control(controllers.responder_control, timeout_seconds * 2),
        "ok",
    )
    return _HandshakeExchange(responder_ready, initiator_result, responder_result)


def _completed_run(
    controllers: _NodeControllers,
    exchange: _HandshakeExchange,
    started: float,
    timeout_seconds: float,
) -> TwoNodeRun:
    initiator_exitcode = _wait_for_exit(controllers.initiator_process, timeout_seconds)
    responder_exitcode = _wait_for_exit(controllers.responder_process, timeout_seconds)
    if initiator_exitcode != 0 or responder_exitcode != 0:
        raise NodeFailure("a node exited with a nonzero status")
    if exchange.initiator_result["session_id"] != exchange.responder_result["session_id"]:
        raise NodeFailure("nodes reported different public session identifiers")
    return TwoNodeRun(
        session_id=exchange.initiator_result["session_id"],
        duration_ms=round((time.perf_counter() - started) * 1000, 3),
        port=exchange.responder_ready["port"],
        initiator_pid=controllers.initiator_process.pid,
        responder_pid=controllers.responder_process.pid,
        initiator_exitcode=initiator_exitcode,
        responder_exitcode=responder_exitcode,
    )


def _close_controllers(controllers: _NodeControllers) -> None:
    for connection in (controllers.responder_control, controllers.initiator_control):
        if connection is not None:
            connection.close()
    _cleanup_process(controllers.initiator_process)
    _cleanup_process(controllers.responder_process)


def _run_loopback_nodes(configuration: _RunConfiguration) -> TwoNodeRun:
    controllers = _NodeControllers()
    started = time.perf_counter()
    context = multiprocessing.get_context("spawn")
    try:
        responder_ready = _start_responder(controllers, context, configuration)
        _start_initiator(controllers, context, responder_ready, configuration)
        exchange = _coordinate_nodes(controllers, responder_ready, configuration.timeout_seconds)
        return _completed_run(controllers, exchange, started, configuration.timeout_seconds)
    finally:
        _close_controllers(controllers)


def run_two_node(
    *,
    address: str = LOOPBACK_ADDRESS,
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
    fault: FaultPlan = FaultPlan.NONE,
) -> TwoNodeRun:
    """Run one real HSL Auth v2 handshake between two loopback processes."""
    validate_loopback_address(address)
    if timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be positive")
    _preflight_backend()
    return _run_loopback_nodes(_RunConfiguration(timeout_seconds, fault))


def _failure_result(error: Exception) -> dict[str, Any]:
    return {
        "demo": "mvp-01-two-node",
        "transport": "tcp-loopback",
        "algorithm": "ML-DSA-65",
        "authenticated": False,
        "result": "FAIL",
        "error": {"type": type(error).__name__, "message": str(error)},
    }


def _parse_arguments(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="emit JSON on stdout")
    return parser.parse_args(argv)


def _write_result(result: dict[str, Any], json_output: bool) -> None:
    if json_output:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        print("\n".join(f"{key}: {value}" for key, value in result.items()))


def _write_backend_diagnostic(captured_output: StringIO) -> None:
    diagnostic = captured_output.getvalue()
    if diagnostic:
        print(diagnostic, file=sys.stderr, end="")


def main(argv: list[str] | None = None) -> int:
    """Run the two-node demonstration and map failures to nonzero exits."""
    arguments = _parse_arguments(argv)
    captured_output = StringIO()
    try:
        if arguments.json:
            with redirect_stdout(captured_output):
                result = run_two_node().public_result()
        else:
            result = run_two_node().public_result()
    except RealBackendUnavailable as error:
        _write_backend_diagnostic(captured_output)
        print(f"ERROR: {error}", file=sys.stderr)
        _write_result(_failure_result(error), arguments.json)
        return 2
    except (DemoError, OSError, TimeoutError, ValueError) as error:
        _write_backend_diagnostic(captured_output)
        print(f"ERROR: {error}", file=sys.stderr)
        _write_result(_failure_result(error), arguments.json)
        return 1
    _write_backend_diagnostic(captured_output)
    _write_result(result, arguments.json)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
