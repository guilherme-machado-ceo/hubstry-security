"""
HSL Auth v2 (ML-DSA-65) vs v1 (PSK-HMAC) — size and CPU-time measurement.

For each message and for the whole handshake, prints:
  - bytes on the wire (serialized message, ``to_bytes()``);
  - time of the authenticating operation that produces the message
    (v2: ML-DSA-65 sign; v1: HMAC-SHA-256) and of the operation that
    checks it on the receiver (v2: ML-DSA-65 verify; v1: HMAC recompute +
    constant-time compare);
  - time of each engine step (initiate / respond / finish / complete) and
    of the full handshake, including encoding and decoding.

Every figure is the median and p95 of ``--rounds`` complete handshakes
(default 500, minimum 200), after a warm-up. Both protocols run in the
same process, on the same machine, with the same identifiers, and with a
fresh pair of engines per round (engine creation is not timed), so the
figures are per-handshake costs without accumulated replay state. Public keys
and the PSK are distributed out of band and are not counted on the wire.

Timings are environment dependent. No security-level inference is made
from them, and no comparison with TLS is made.

Run: python post-quantum/bench_hsl_v2.py [--rounds N] [--json PATH]
"""

from __future__ import annotations

import argparse
import hmac as _hmac
import json
import math
import os
import platform
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT))

import pqc_provider as pqc  # noqa: E402
from hsl import hsl_auth_v1 as v1  # noqa: E402
from hsl import hsl_auth_v2 as v2  # noqa: E402

A, B = "alice-node-01", "bob-node-02"
MIN_ROUNDS = 200
WARMUP = 20


# ---------------------------------------------------------------------------
# Instrumentation
# ---------------------------------------------------------------------------


class _Recorder:
    """Collects per-operation durations (ms) under a tag set by the driver."""

    def __init__(self) -> None:
        self.samples: dict[str, list[float]] = {}
        self.enabled = False

    def add(self, tag: str, ms: float) -> None:
        if self.enabled:
            self.samples.setdefault(tag, []).append(ms)


class TimedProvider(pqc.PQCProvider):
    """PQCProvider that records sign/verify durations. Same algorithms."""

    def __init__(self, recorder: _Recorder) -> None:
        super().__init__()
        self._recorder = recorder

    def sign_transcript(self, transcript: bytes, secret_key: bytes) -> bytes:
        t0 = time.perf_counter_ns()
        out = super().sign_transcript(transcript, secret_key)
        self._recorder.add(f"sign:{_label_of(transcript)}", (time.perf_counter_ns() - t0) / 1e6)
        return out

    def verify_transcript(self, transcript: bytes, signature: bytes, public_key: bytes) -> bool:
        t0 = time.perf_counter_ns()
        out = super().verify_transcript(transcript, signature, public_key)
        self._recorder.add(f"verify:{_label_of(transcript)}", (time.perf_counter_ns() - t0) / 1e6)
        return out


def _label_of(message: bytes) -> str:
    for label in (v2.LABEL_RESPONSE, v2.LABEL_VERIFY, v2.LABEL_SESSION):
        if pqc.lp(label) in message[:200]:
            return label
    return "?"


class TimedV1Engine(v1.HSLAuthEngine):
    """v1 engine recording the time of each HMAC computation and compare."""

    recorder: _Recorder

    def _mac(self, label: bytes, data: bytes) -> bytes:
        t0 = time.perf_counter_ns()
        out = super()._mac(label, data)
        self.recorder.add(f"mac:{label.decode()}", (time.perf_counter_ns() - t0) / 1e6)
        return out


def _stats(samples: list[float]) -> dict:
    s = sorted(samples)
    p95 = s[max(0, math.ceil(0.95 * len(s)) - 1)]
    return {
        "median_ms": round(statistics.median(s), 4),
        "p95_ms": round(p95, 4),
        "n": len(s),
    }


def _timed(rec: _Recorder, tag: str, fn):
    t0 = time.perf_counter_ns()
    out = fn()
    rec.add(tag, (time.perf_counter_ns() - t0) / 1e6)
    return out


# ---------------------------------------------------------------------------
# Drivers
# ---------------------------------------------------------------------------


def run_v2(rounds: int) -> dict:
    rec = _Recorder()
    provider = TimedProvider(rec)
    kp_a, kp_b = provider.generate_sig_keypair(), provider.generate_sig_keypair()
    sizes = None
    for i in range(WARMUP + rounds):
        # Fresh engines per round (not timed): replay registries would
        # otherwise grow with every round inside the 60 s window.
        alice = v2.HSLAuthV2Engine(A, kp_a, {B: kp_b.public_key}, provider)
        bob = v2.HSLAuthV2Engine(B, kp_b, {A: kp_a.public_key}, provider)
        rec.enabled = i >= WARMUP
        t0 = time.perf_counter_ns()
        c = _timed(rec, "step:initiate", lambda: alice.initiate(B))
        c_raw = c.to_bytes()
        r = _timed(rec, "step:respond", lambda: bob.respond(v2.Challenge.from_bytes(c_raw)))
        r_raw = r.to_bytes()
        vf, s_a = _timed(rec, "step:finish", lambda: alice.finish(v2.Response.from_bytes(r_raw)))
        v_raw = vf.to_bytes()
        s_b = _timed(rec, "step:complete", lambda: bob.complete(v2.Verify.from_bytes(v_raw)))
        rec.add("handshake", (time.perf_counter_ns() - t0) / 1e6)
        if s_a.session_id != s_b.session_id:
            raise RuntimeError("v2 handshake produced different session ids")
        sizes = (len(c_raw), len(r_raw), len(v_raw))
    return {
        "sizes": sizes,
        "auth_ops": {
            "msg2": {
                "produce": _stats(rec.samples[f"sign:{v2.LABEL_RESPONSE}"]),
                "check": _stats(rec.samples[f"verify:{v2.LABEL_RESPONSE}"]),
            },
            "msg3": {
                "produce": _stats(rec.samples[f"sign:{v2.LABEL_VERIFY}"]),
                "check": _stats(rec.samples[f"verify:{v2.LABEL_VERIFY}"]),
            },
        },
        "steps": {k[5:]: _stats(v) for k, v in rec.samples.items() if k.startswith("step:")},
        "handshake": _stats(rec.samples["handshake"]),
        "out_of_band": {"public_key_bytes": len(kp_a.public_key)},
    }


def run_v1(rounds: int) -> dict:
    rec = _Recorder()
    TimedV1Engine.recorder = rec
    psk = v1.generate_psk()
    cmp_samples: list[float] = []
    sizes = None
    for i in range(WARMUP + rounds):
        alice = TimedV1Engine(A, psk)  # fresh engines per round, as in v2
        bob = TimedV1Engine(B, psk)
        rec.enabled = i >= WARMUP
        t0 = time.perf_counter_ns()
        c = _timed(rec, "step:initiate", lambda: alice.initiate(B))
        c_raw = c.to_bytes()
        r = _timed(rec, "step:respond", lambda: bob.respond(v1.Challenge.from_bytes(c_raw)))
        r_raw = r.to_bytes()
        vf, s_a = _timed(rec, "step:finish", lambda: alice.finish(v1.Response.from_bytes(r_raw)))
        v_raw = vf.to_bytes()
        s_b = _timed(rec, "step:complete", lambda: bob.complete(v1.Verify.from_bytes(v_raw)))
        rec.add("handshake", (time.perf_counter_ns() - t0) / 1e6)
        if s_a.session_id != s_b.session_id:
            raise RuntimeError("v1 handshake produced different session ids")
        sizes = (len(c_raw), len(r_raw), len(v_raw))
        if rec.enabled:
            t1 = time.perf_counter_ns()
            _hmac.compare_digest(r.tag_b, r.tag_b)
            cmp_samples.append((time.perf_counter_ns() - t1) / 1e6)
    # The v1 receiver check is one HMAC recomputation plus a constant-time
    # compare. Each label is computed once by the sender and once by the
    # receiver; recorded samples alternate sender/receiver for that label.
    resp = rec.samples["mac:HSL-v1/response"]
    ver = rec.samples["mac:HSL-v1/verify"]
    return {
        "sizes": sizes,
        "auth_ops": {
            "msg2": {"produce": _stats(resp[0::2]), "check": _stats(resp[1::2])},
            "msg3": {"produce": _stats(ver[0::2]), "check": _stats(ver[1::2])},
            "compare_digest": _stats(cmp_samples),
        },
        "steps": {k[5:]: _stats(v) for k, v in rec.samples.items() if k.startswith("step:")},
        "handshake": _stats(rec.samples["handshake"]),
        "out_of_band": {"psk_bytes": len(psk)},
    }


def environment() -> dict:
    meta = pqc.PQCProvider().backend_metadata()
    cpu_model = platform.processor() or platform.machine()
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                cpu_model = line.split(":", 1)[1].strip()
                break
    except OSError:
        pass
    return {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "cpu_model": cpu_model,
        "cpu_count": os.cpu_count(),
        "platform": meta["platform"],
        "python_version": meta["python_version"],
        "liboqs_version": meta["oqs_version"],
        "liboqs_python_version": meta["liboqs_python_version"],
    }


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------


def _fmt(st: dict) -> str:
    return f"{st['median_ms']:.4f} / {st['p95_ms']:.4f}"


def print_report(env: dict, res: dict, rounds: int) -> None:
    print("=" * 78)
    print("  HSL Auth v2 (ML-DSA-65) vs v1 (PSK-HMAC) — experimental measurement")
    print("  Times in ms as median / p95. No security inference, no TLS comparison.")
    print("=" * 78)
    for k, v in env.items():
        print(f"  {k:22s}: {v}")
    print(f"  {'rounds':22s}: {rounds} (+{WARMUP} warm-up)")
    print(f"  {'identifiers':22s}: {A!r} ({len(A)} B), {B!r} ({len(B)} B)")
    for name, key in (("v1 (PSK-HMAC)", "v1"), ("v2 (ML-DSA-65)", "v2")):
        r = res[key]
        op = "HMAC" if key == "v1" else "ML-DSA-65"
        print(f"\n--- {name} ---")
        print(f"  {'message':16s} {'bytes':>6s}   {op + ' produce':>24s}   {op + ' check':>24s}")
        names = ("1 Challenge", "2 Response", "3 Verify")
        for i, mname in enumerate(names):
            ops = r["auth_ops"].get(f"msg{i + 1}")
            prod = _fmt(ops["produce"]) if ops else "—"
            chk = _fmt(ops["check"]) if ops else "—"
            print(f"  {mname:16s} {r['sizes'][i]:6d}   {prod:>24s}   {chk:>24s}")
        print(f"  {'total':16s} {sum(r['sizes']):6d}")
        print("  engine steps (incl. checks, encoding inside step):")
        for step in ("initiate", "respond", "finish", "complete"):
            print(f"    {step:10s} {_fmt(r['steps'][step])}")
        print(f"  full handshake (both nodes, incl. encode/decode): {_fmt(r['handshake'])}")
        print(f"  out of band (not on the wire): {r['out_of_band']}")
    v1t, v2t = res["v1"], res["v2"]
    print("\n--- v2 / v1 ---")
    print(f"  bytes on the wire: {sum(v2t['sizes'])} / {sum(v1t['sizes'])}"
          f" = {sum(v2t['sizes']) / sum(v1t['sizes']):.1f}x")
    print(f"  handshake median:  {v2t['handshake']['median_ms']:.4f} / "
          f"{v1t['handshake']['median_ms']:.4f} ms = "
          f"{v2t['handshake']['median_ms'] / v1t['handshake']['median_ms']:.1f}x")
    print(f"  historical ~200 B target: v2 total is {sum(v2t['sizes'])} B; a single "
          f"ML-DSA-65 signature is {v2.SIGNATURE_LEN} B.")


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--rounds", type=int, default=500)
    parser.add_argument("--json", type=Path, default=None, help="write raw results as JSON")
    args = parser.parse_args(argv)
    if args.rounds < MIN_ROUNDS:
        parser.error(f"--rounds must be at least {MIN_ROUNDS}")
    env = environment()
    res = {"v1": run_v1(args.rounds), "v2": run_v2(args.rounds)}
    print_report(env, res, args.rounds)
    if args.json:
        args.json.write_text(json.dumps({"environment": env, "rounds": args.rounds, **res}, indent=2))
        print(f"\nJSON -> {args.json}")


if __name__ == "__main__":
    main()
