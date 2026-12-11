"""Two-process, TCP-loopback demonstration of the existing HSL Auth v2 flow.

Run ``python -m demo.hsl_auth_v2_two_node --json``. The demonstrator requires
the real ML-DSA-65 liboqs backend and has no cryptographic fallback.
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
from dataclasses import dataclass, replace
from enum import Enum
from io import StringIO
from pathlib import Path
from typing import Any

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
LOOPBACK_ADDRESS = "127.0.0.1"
MAX_FRAME_PAYLOAD = 4096
DEFAULT_TIMEOUT_SECONDS = 2.0
CLEANUP_GRACE_SECONDS = 0.25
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
    """Raised when the controller cannot establish a complete run result."""


class ChildProcessFailure(DemoError):
    """Raised only by the explicit child-process-failure test seam."""


class FaultPlan(str, Enum):
    """Internal real-process test seams; the presentation CLI exposes none."""

    NONE = "none"
    INVALID_RESPONSE_SIGNATURE = "invalid_response_signature"
    INVALID_VERIFY_SIGNATURE = "invalid_verify_signature"
    WRONG_RESPONDER_PUBLIC_KEY = "wrong_responder_public_key"
    MALFORMED_RESPONSE = "malformed_response"
    TRUNCATED_RESPONSE_FRAME = "truncated_response_frame"
    OVERSIZED_RESPONSE_FRAME = "oversized_response_frame"
    TIMEOUT_BEFORE_RESPONSE = "timeout_before_response"
    RESPONDER_PREMATURE_CLOSE = "responder_premature_close"
    TRANSPORT_ERROR = "transport_error"
    CHILD_PROCESS_FAILURE = "child_process_failure"


@dataclass(frozen=True)
class BackendReport:
    algorithm: str
    detected: dict[str, Any]


@dataclass(frozen=True)
class NodeOutcome:
    role: str
    pid: int | None
    status: str
    error_type: str | None = None
    error: str | None = None
    session_id: str | None = None
    backend_detected: dict[str, Any] | None = None
    exitcode: int | None = None

    def public_result(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "error_type": self.error_type,
            "error": self.error,
            "backend_detected": self.backend_detected,
            "exitcode": self.exitcode,
        }


@dataclass(frozen=True)
class TwoNodeRun:
    authenticated: bool
    result: str
    session_id: str | None
    duration_ms: float
    port: int
    algorithm: str
    backend_detected: dict[str, Any]
    initiator: NodeOutcome
    responder: NodeOutcome

    @property
    def initiator_pid(self) -> int | None:
        return self.initiator.pid

    @property
    def responder_pid(self) -> int | None:
        return self.responder.pid

    @property
    def initiator_exitcode(self) -> int | None:
        return self.initiator.exitcode

    @property
    def responder_exitcode(self) -> int | None:
        return self.responder.exitcode

    def public_result(self) -> dict[str, Any]:
        return {
            "demo": "mvp-01-two-node",
            "transport": "tcp-loopback",
            "initiator": INITIATOR_ID,
            "responder": RESPONDER_ID,
            "algorithm": self.algorithm,
            "backend_detected": self.backend_detected,
            "authenticated": self.authenticated,
            "result": self.result,
            "session_id": self.session_id,
            "session_id_note": "Public correlation identifier only; not a cryptographic key or secret.",
            "duration_ms": self.duration_ms,
            "nodes": {
                INITIATOR_ID: self.initiator.public_result(),
                RESPONDER_ID: self.responder.public_result(),
            },
        }


@dataclass(frozen=True)
class _CollectedRun:
    started: float
    port: int
    initiator: NodeOutcome
    responder: NodeOutcome


@dataclass
class _Controllers:
    responder_process: Any = None
    responder_control: Any = None
    initiator_process: Any = None
    initiator_control: Any = None


@dataclass(frozen=True)
class _RunConfiguration:
    deadline: float
    fault: FaultPlan
    responder_public_key: bytes | None = None


def validate_loopback_address(address: str) -> str:
    """Accept only the exact loopback endpoint used by this demonstrator."""
    if address != LOOPBACK_ADDRESS:
        raise LoopbackAddressError("MVP-01 accepts only 127.0.0.1")
    return address


def _remaining_timeout(deadline: float) -> float:
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise TimeoutError("two-node demonstrator deadline exceeded")
    return remaining


def _with_socket_deadline(sock: socket.socket, deadline: float) -> float | None:
    previous_timeout = sock.gettimeout()
    sock.settimeout(_remaining_timeout(deadline))
    return previous_timeout


def _read_exact(sock: socket.socket, size: int, deadline: float) -> bytes:
    chunks: list[bytes] = []
    remaining = size
    while remaining:
        previous_timeout = _with_socket_deadline(sock, deadline)
        try:
            chunk = sock.recv(remaining)
        except socket.timeout as error:
            raise TimeoutError("transport frame timeout") from error
        except OSError as error:
            raise TransportError(f"transport receive failed: {error}") from error
        finally:
            sock.settimeout(previous_timeout)
        if not chunk:
            raise TransportClosed("peer closed transport before completing a frame")
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def receive_frame(sock: socket.socket, deadline: float) -> bytes:
    """Receive one bounded frame under the single demonstrator deadline."""
    length = struct.unpack("!I", _read_exact(sock, 4, deadline))[0]
    if not 0 < length <= MAX_FRAME_PAYLOAD:
        raise FrameError("frame payload length is outside the demonstrator limit")
    return _read_exact(sock, length, deadline)


def send_frame(sock: socket.socket, payload: bytes, deadline: float) -> None:
    """Send one bounded frame and restore the caller's socket timeout."""
    if not isinstance(payload, bytes) or not 0 < len(payload) <= MAX_FRAME_PAYLOAD:
        raise FrameError("frame payload length is outside the demonstrator limit")
    previous_timeout = _with_socket_deadline(sock, deadline)
    try:
        sock.sendall(struct.pack("!I", len(payload)) + payload)
    except socket.timeout as error:
        raise TimeoutError("transport frame timeout") from error
    except OSError as error:
        raise TransportError(f"transport send failed: {error}") from error
    finally:
        sock.settimeout(previous_timeout)


def _send_raw(sock: socket.socket, data: bytes, deadline: float) -> None:
    """Write intentionally invalid framing only for an internal fault seam."""
    previous_timeout = _with_socket_deadline(sock, deadline)
    try:
        sock.sendall(data)
    except OSError as error:
        raise TransportError(f"transport raw send failed: {error}") from error
    finally:
        sock.settimeout(previous_timeout)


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
    PQCProvider, _, _, _, _, _ = _load_real_components()
    try:
        return PQCProvider()
    except RuntimeError as error:
        raise RealBackendUnavailable(
            "The real ML-DSA-65 liboqs backend is unavailable; no fallback exists."
        ) from error


def _backend_report(provider: Any) -> BackendReport:
    _, _, _, _, _, required_algorithm = _load_real_components()
    algorithm = provider.sig_entry.identifier
    detected = provider.backend_metadata()
    selected = detected.get("algorithms", {}).get(algorithm, {})
    if algorithm != required_algorithm or not selected.get("available", False):
        raise RealBackendUnavailable("The detected backend does not provide required ML-DSA-65.")
    return BackendReport(
        algorithm=algorithm,
        detected={
            "liboqs_python_version": detected.get("liboqs_python_version"),
            "oqs_version": detected.get("oqs_version"),
            "algorithm": algorithm,
            "backend_mechanism": selected.get("backend_mechanism"),
            "available": selected.get("available"),
        },
    )


def _preflight_backend() -> BackendReport:
    try:
        return _backend_report(_new_provider())
    except RealBackendUnavailable:
        raise
    except RuntimeError as error:
        raise RealBackendUnavailable(
            "The real ML-DSA-65 liboqs backend is unavailable; no fallback exists."
        ) from error


def _send_control(connection: Any, message: dict[str, Any]) -> None:
    connection.send(message)


def _outcome_message(outcome: NodeOutcome) -> dict[str, Any]:
    return {"kind": "outcome", "outcome": outcome}


def _node_error(connection: Any, role: str, error: Exception, backend: BackendReport | None) -> None:
    _send_control(
        connection,
        _outcome_message(
            NodeOutcome(
                role=role,
                pid=None,
                status="error",
                error_type=type(error).__name__,
                error=str(error),
                backend_detected=backend.detected if backend else None,
            )
        ),
    )


def _node_success(connection: Any, role: str, session_id: str, backend: BackendReport) -> None:
    _send_control(
        connection,
        _outcome_message(
            NodeOutcome(
                role=role,
                pid=None,
                status="ok",
                session_id=session_id,
                backend_detected=backend.detected,
            )
        ),
    )


def _mutate(payload: bytes) -> bytes:
    return payload[:-1] + bytes([payload[-1] ^ 1])


def _receive_control(connection: Any, deadline: float) -> dict[str, Any]:
    if not connection.poll(_remaining_timeout(deadline)):
        raise TimeoutError("node control channel timeout")
    try:
        return connection.recv()
    except EOFError as error:
        raise TransportClosed("node closed its control channel unexpectedly") from error


def _simple_fault_payload(response: Any, fault: FaultPlan) -> bytes | None:
    payloads = {
        FaultPlan.INVALID_RESPONSE_SIGNATURE: _mutate(response.to_bytes()),
        FaultPlan.MALFORMED_RESPONSE: b"\x02",
    }
    return payloads.get(fault)


def _emit_raw_fault(stream: socket.socket, fault: FaultPlan, deadline: float) -> None:
    if fault is FaultPlan.TRUNCATED_RESPONSE_FRAME:
        _send_raw(stream, struct.pack("!I", 8) + b"x", deadline)
        stream.shutdown(socket.SHUT_WR)
        raise FrameError("injected truncated response frame")
    if fault is FaultPlan.OVERSIZED_RESPONSE_FRAME:
        _send_raw(stream, struct.pack("!I", MAX_FRAME_PAYLOAD + 1), deadline)
        raise FrameError("injected oversized response frame")


def _raise_planned_fault(fault: FaultPlan, deadline: float) -> None:
    if fault is FaultPlan.TIMEOUT_BEFORE_RESPONSE:
        time.sleep(max(0.0, _remaining_timeout(deadline)) + 0.01)
        raise TimeoutError("injected responder timeout")
    errors = {
        FaultPlan.RESPONDER_PREMATURE_CLOSE: (TransportClosed, "injected responder premature close"),
        FaultPlan.TRANSPORT_ERROR: (TransportError, "injected transport error"),
        FaultPlan.CHILD_PROCESS_FAILURE: (ChildProcessFailure, "injected responder child-process failure"),
    }
    if fault in errors:
        error_type, message = errors[fault]
        raise error_type(message)


def _responder_fault_payload(stream: socket.socket, response: Any, configuration: _RunConfiguration) -> bytes:
    payload = _simple_fault_payload(response, configuration.fault)
    if payload is not None:
        return payload
    _emit_raw_fault(stream, configuration.fault, configuration.deadline)
    _raise_planned_fault(configuration.fault, configuration.deadline)
    return response.to_bytes()


def _responder_node(connection: Any, configuration: _RunConfiguration) -> None:
    """Run the responder in an independently spawned process."""
    backend: BackendReport | None = None
    try:
        validate_loopback_address(LOOPBACK_ADDRESS)
        with redirect_stdout(sys.stderr):
            provider = _new_provider()
        backend = _backend_report(provider)
        _, Engine, Challenge, _, Verify, _ = _load_real_components()
        identity = provider.generate_sig_keypair()
        announced = identity
        if configuration.fault is FaultPlan.WRONG_RESPONDER_PUBLIC_KEY:
            announced = provider.generate_sig_keypair()
        with closing(socket.socket(socket.AF_INET, socket.SOCK_STREAM)) as listener:
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            listener.bind((LOOPBACK_ADDRESS, 0))
            listener.listen(1)
            previous_timeout = _with_socket_deadline(listener, configuration.deadline)
            try:
                _send_control(
                    connection,
                    {"kind": "ready", "port": listener.getsockname()[1], "public_key": announced.public_key},
                )
                peer = _receive_control(connection, configuration.deadline)
                engine = Engine(RESPONDER_ID, identity, {INITIATOR_ID: peer["public_key"]}, provider)
                stream, _ = listener.accept()
            except socket.timeout as error:
                raise TimeoutError("responder accept timeout") from error
            finally:
                listener.settimeout(previous_timeout)
            with closing(stream):
                challenge = Challenge.from_bytes(receive_frame(stream, configuration.deadline))
                response = engine.respond(challenge)
                payload = _responder_fault_payload(stream, response, configuration)
                send_frame(stream, payload, configuration.deadline)
                verify = Verify.from_bytes(receive_frame(stream, configuration.deadline))
                session = engine.complete(verify)
        _node_success(connection, RESPONDER_ID, session.session_id.hex(), backend)
    except ChildProcessFailure as error:
        _node_error(connection, RESPONDER_ID, error, backend)
        raise
    except Exception as error:
        _node_error(connection, RESPONDER_ID, error, backend)
    finally:
        connection.close()


def _connect_loopback(deadline: float, port: int) -> socket.socket:
    validate_loopback_address(LOOPBACK_ADDRESS)
    try:
        return socket.create_connection((LOOPBACK_ADDRESS, port), timeout=_remaining_timeout(deadline))
    except OSError as error:
        raise TransportError(f"loopback connection failed: {error}") from error


def _initiator_node(connection: Any, configuration: _RunConfiguration) -> None:
    """Run the initiator in an independently spawned process."""
    backend: BackendReport | None = None
    try:
        validate_loopback_address(LOOPBACK_ADDRESS)
        with redirect_stdout(sys.stderr):
            provider = _new_provider()
        backend = _backend_report(provider)
        _, Engine, _, Response, _, _ = _load_real_components()
        identity = provider.generate_sig_keypair()
        _send_control(connection, {"kind": "identity", "public_key": identity.public_key})
        start = _receive_control(connection, configuration.deadline)
        engine = Engine(INITIATOR_ID, identity, {RESPONDER_ID: start["public_key"]}, provider)
        with closing(_connect_loopback(configuration.deadline, start["port"])) as stream:
            send_frame(stream, engine.initiate(RESPONDER_ID).to_bytes(), configuration.deadline)
            response = Response.from_bytes(receive_frame(stream, configuration.deadline))
            verify, session = engine.finish(response)
            payload = verify.to_bytes()
            if configuration.fault is FaultPlan.INVALID_VERIFY_SIGNATURE:
                payload = _mutate(payload)
            send_frame(stream, payload, configuration.deadline)
        _node_success(connection, INITIATOR_ID, session.session_id.hex(), backend)
    except Exception as error:
        _node_error(connection, INITIATOR_ID, error, backend)
    finally:
        connection.close()


def _missing_outcome(role: str, pid: int | None, error: Exception) -> NodeOutcome:
    return NodeOutcome(role, pid, "error", type(error).__name__, str(error))


def _collect_outcome(connection: Any, role: str, pid: int | None, deadline: float) -> NodeOutcome:
    try:
        message = _receive_control(connection, deadline)
    except Exception as error:
        return _missing_outcome(role, pid, error)
    outcome = message.get("outcome") if message.get("kind") == "outcome" else None
    if not isinstance(outcome, NodeOutcome):
        return _missing_outcome(role, pid, NodeFailure("node did not report an outcome"))
    return replace(outcome, pid=pid)


def _cleanup_wait_seconds(deadline: float) -> float:
    remaining = deadline - time.monotonic()
    if remaining > 0:
        return min(CLEANUP_GRACE_SECONDS, remaining)
    return CLEANUP_GRACE_SECONDS


def _cleanup_process(process: Any, deadline: float) -> int | None:
    """Terminate, then kill if needed, without replacing the original failure."""
    if process is None:
        return None
    if process.is_alive():
        process.join(_cleanup_wait_seconds(deadline))
    if process.is_alive():
        process.terminate()
        process.join(_cleanup_wait_seconds(deadline))
    if process.is_alive():
        process.kill()
        process.join(_cleanup_wait_seconds(deadline))
    exitcode = process.exitcode
    if not process.is_alive():
        try:
            process.close()
        except ValueError:
            pass
    return exitcode


def _close_connection(connection: Any) -> None:
    if connection is not None:
        try:
            connection.close()
        except (OSError, ValueError):
            pass


def _start_responder(controllers: _Controllers, configuration: _RunConfiguration) -> dict[str, Any]:
    context = multiprocessing.get_context("spawn")
    parent, child = context.Pipe()
    process = context.Process(target=_responder_node, args=(child, configuration), name="mvp-01-responder")
    process.start()
    child.close()
    controllers.responder_process = process
    controllers.responder_control = parent
    ready = _receive_control(parent, configuration.deadline)
    if ready.get("kind") != "ready":
        raise NodeFailure("responder did not report readiness")
    return ready


def _start_initiator(controllers: _Controllers, configuration: _RunConfiguration) -> None:
    context = multiprocessing.get_context("spawn")
    parent, child = context.Pipe()
    process = context.Process(target=_initiator_node, args=(child, configuration), name="mvp-01-initiator")
    process.start()
    child.close()
    controllers.initiator_process = process
    controllers.initiator_control = parent


def _collect_run(controllers: _Controllers, ready: dict[str, Any], configuration: _RunConfiguration) -> tuple[NodeOutcome, NodeOutcome]:
    identity = _receive_control(controllers.initiator_control, configuration.deadline)
    if identity.get("kind") != "identity":
        raise NodeFailure("initiator did not report its public identity")
    _send_control(controllers.responder_control, {"public_key": identity["public_key"]})
    _send_control(
        controllers.initiator_control,
        {"port": ready["port"], "public_key": ready["public_key"]},
    )
    initiator = _collect_outcome(
        controllers.initiator_control,
        INITIATOR_ID,
        controllers.initiator_process.pid,
        configuration.deadline,
    )
    responder = _collect_outcome(
        controllers.responder_control,
        RESPONDER_ID,
        controllers.responder_process.pid,
        configuration.deadline,
    )
    return initiator, responder


def _finalize_outcomes(controllers: _Controllers, outcomes: tuple[NodeOutcome, NodeOutcome], deadline: float) -> tuple[NodeOutcome, NodeOutcome]:
    initiator, responder = outcomes
    initiator_exit = _cleanup_process(controllers.initiator_process, deadline)
    responder_exit = _cleanup_process(controllers.responder_process, deadline)
    _close_connection(controllers.initiator_control)
    _close_connection(controllers.responder_control)
    return replace(initiator, exitcode=initiator_exit), replace(responder, exitcode=responder_exit)


def _run_result(backend: BackendReport, collected: _CollectedRun) -> TwoNodeRun:
    initiator = collected.initiator
    responder = collected.responder
    authenticated = (
        initiator.status == "ok"
        and responder.status == "ok"
        and initiator.session_id == responder.session_id
        and initiator.exitcode == 0
        and responder.exitcode == 0
    )
    return TwoNodeRun(
        authenticated=authenticated,
        result="PASS" if authenticated else "FAIL",
        session_id=initiator.session_id if authenticated else None,
        duration_ms=round((time.perf_counter() - collected.started) * 1000, 3),
        port=collected.port,
        algorithm=backend.algorithm,
        backend_detected=backend.detected,
        initiator=initiator,
        responder=responder,
    )


def _run_loopback_nodes(backend: BackendReport, timeout_seconds: float, fault: FaultPlan) -> TwoNodeRun:
    started = time.perf_counter()
    deadline = started + timeout_seconds
    configuration = _RunConfiguration(deadline, fault)
    controllers = _Controllers()
    port = 0
    outcomes = (
        _missing_outcome(INITIATOR_ID, None, TimeoutError("initiator did not start")),
        _missing_outcome(RESPONDER_ID, None, TimeoutError("responder did not start")),
    )
    try:
        ready = _start_responder(controllers, configuration)
        port = ready["port"]
        _start_initiator(controllers, configuration)
        outcomes = _collect_run(controllers, ready, configuration)
    finally:
        outcomes = _finalize_outcomes(controllers, outcomes, deadline)
    return _run_result(backend, _CollectedRun(started, port, outcomes[0], outcomes[1]))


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
    return _run_loopback_nodes(_preflight_backend(), timeout_seconds, fault)


def _failure_result(error: Exception) -> dict[str, Any]:
    return {
        "demo": "mvp-01-two-node",
        "transport": "tcp-loopback",
        "algorithm": None,
        "backend_detected": None,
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
                run = run_two_node()
        else:
            run = run_two_node()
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
    _write_result(run.public_result(), arguments.json)
    if not run.authenticated:
        print("ERROR: two-node authentication failed", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
