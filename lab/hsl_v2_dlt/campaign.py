"""Run the preregistered positive scenarios on isolated loopback listeners."""

import argparse
from contextlib import ExitStack
from datetime import datetime, timezone
import json
import multiprocessing
import os
from threading import Lock
from pathlib import Path
import platform
import shutil
import subprocess
import sys

from .analyze import analyze
from .backend_evidence import backend_files
from .keys import BackendUnavailable, generate, private_directory, provider, save_registry, scan
from .node import run_client, run_responder
from .provenance import LIBOQS_COMMIT, ROOT, checksums, committed_sources, write_json
from .proxy import run_proxy

IDENTITIES = ("A", "B", "C")
PROCESS_WAIT = 20
_attempt_serial = 0
_attempt_lock = Lock()


def _receive(channel):
    if not channel.poll(PROCESS_WAIT):
        raise TimeoutError("process control timeout")
    return channel.recv()


def _cleanup(process, parent):
    parent.close()
    process.join(timeout=2)
    if process.is_alive():
        process.terminate()
        process.join(timeout=3)
    process.close()


def _start(stack, target, settings):
    context = multiprocessing.get_context("spawn")
    parent, child = context.Pipe()
    process = context.Process(target=target, args=(child, settings))
    process.start()
    child.close()
    stack.callback(_cleanup, process, parent)
    return parent, process


def _settings(spec, directory, name):
    settings = dict(spec, path=directory / f"{name}.jsonl",
                    key_path=spec["keys"] / name, name=name)
    if name != "A":
        settings.pop("clock_probe", None)
    return settings


def _start_scenario(stack, spec, directory):
    responder, server = _start(stack, run_responder, _settings(spec, directory, "B"))
    upstream = _receive(responder)
    config = dict(spec, upstream=upstream, path=directory / "proxy.jsonl")
    proxy, relay = _start(stack, run_proxy, config)
    port = _receive(proxy)
    clients = [_start(stack, run_client, _settings(spec, directory, name))
               for name in ("A", "C")]
    for channel, _ in clients:
        if _receive(channel) != "ready":
            raise RuntimeError("client did not become ready")
    return port, (responder, server), (proxy, relay), clients


def assign_attempt_ids(scenario_id, count):
    """Assign one fresh identifier per attempt. The engine replay key is not involved."""
    global _attempt_serial
    with _attempt_lock:
        start = _attempt_serial
        _attempt_serial += count
    return [f"{scenario_id}-{start + index}" for index in range(count)]


def _dispatch(clients, spec, port):
    identifiers = assign_attempt_ids(spec["id"], spec["count"])
    for actor, (channel, _) in zip(("A", "C"), clients):
        enabled = actor == spec["initiator"]
        channel.send({"count": spec["count"] if enabled else 0, "port": port,
                      "parallel": spec["parallel"] and enabled,
                      "attempt_ids": identifiers if enabled else []})
    for channel, _ in clients:
        if _receive(channel) != "complete":
            raise RuntimeError("client did not complete")


def _listen_evidence(directory, port):
    if shutil.which("ss"):
        result = subprocess.run(["ss", "-ltnp", f"sport = :{port}"], text=True,
                                capture_output=True, check=False, timeout=5)
        (directory / "tcp-listener.txt").write_text(result.stdout + result.stderr)


def _run_scenario(spec, destination, registry, keys):
    directory = destination / "events" / spec["id"]
    directory.mkdir(parents=True)
    with ExitStack() as stack:
        port, responder, proxy, clients = _start_scenario(stack, dict(spec, registry=registry, keys=keys), directory)
        _listen_evidence(directory, port)
        _dispatch(clients, spec, port)
        for channel, _ in (responder, proxy):
            channel.send("shutdown")
        for _, process in (*clients, responder, proxy):
            process.join(timeout=5)
            if process.exitcode != 0:
                raise RuntimeError("worker did not exit cleanly")


def _run_scenarios(criteria, directory, backend):
    with private_directory(ROOT) as private:
        keys = Path(private)
        registry = generate(backend, keys, IDENTITIES)
        save_registry(directory / "registry.json", registry)
        for spec in criteria["scenarios"]:
            _run_scenario(dict(spec, protocol=criteria["protocol"]), directory, registry, keys)
        matches = scan(directory, [(keys / identity).read_bytes() for identity in IDENTITIES])
        if matches:
            raise RuntimeError("private material detected; do not publish this directory")
        (directory / "secret-scan.txt").write_text(
            "No private keys found in raw bytes or lower/uppercase hexadecimal.\n",
        )


def _now():
    return datetime.now(timezone.utc).isoformat()


def _host():
    cpu = next((line.partition(":")[2].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                if line.startswith("model name")), platform.machine())
    governor = Path("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor")
    return {"platform": platform.platform(), "cpu": cpu, "cpu_count": os.cpu_count(),
            "load": os.getloadavg(), "governor": governor.read_text().strip() if governor.exists() else None}


def run(criteria_path, directory):
    criteria = criteria_path.read_bytes()
    directory.mkdir(parents=True)
    manifest_path = directory / "manifest.json"
    manifest = {"status": "ready", "utc_start": _now(), "python": sys.version,
                "host": _host(), "argv": sys.argv,
                "liboqs_ci_commit": LIBOQS_COMMIT, "executor": "Codex"}
    try:
        commit, hashes = committed_sources(criteria)
        manifest.update(commit=commit, sha256=hashes, hash_method="git show <commit>:<path>")
        backend, versions = provider()
        manifest["backend"] = versions
        manifest["backend_files"] = backend_files(backend, hashes)
        settings = json.loads(criteria)
        manifest["protocol"] = settings["protocol"]
        (directory / "criteria.json").write_bytes(criteria)
        write_json(manifest_path, manifest)
        _run_scenarios(settings, directory, backend)
    except (BackendUnavailable, KeyError, TypeError, ValueError, OSError, RuntimeError, EOFError) as error:
        manifest.update(status="invalid", reason=type(error).__name__)
    manifest["utc_end"] = _now()
    write_json(manifest_path, manifest)
    result = analyze(directory, collecting=True)
    checksums(directory)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True, help="preregistered lab criteria")
    parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()
    results = run(arguments.manifest, arguments.output)
    print(json.dumps(results, sort_keys=True))
    if any(result["verdict"] != "PASS" for result in results.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
