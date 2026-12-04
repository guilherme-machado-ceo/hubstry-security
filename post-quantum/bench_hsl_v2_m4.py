"""Measure local HSL Auth v2 capacity with legitimate in-process handshakes."""

from argparse import ArgumentParser
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter_ns
import tracemalloc

from bench_hsl_v2 import A, B, environment, pqc, v2

CAPACITY = v2.HSLAuthV2Capacity(
    pending_initiator=64, pending_initiator_per_peer=64,
    pending_responder=32, pending_responder_per_peer=32,
    seen=64, seen_per_peer=64,
)
PROFILES = {"low": 0, "middle": 16, "near": 31, "full": 32}
WARMUP = 5
OFFER_PER_SECOND = 4
EPOCH = 1800000000


class CountingProvider(pqc.PQCProvider):
    def __init__(self):
        super().__init__()
        self.signatures = 0

    def sign_transcript(self, transcript, secret_key):
        signature = super().sign_transcript(transcript, secret_key)
        self.signatures += 1
        return signature


class Fixture:
    def __init__(self):
        self.bob_provider = CountingProvider()
        self.alice_provider = pqc.PQCProvider()
        self.key_a = self.alice_provider.generate_sig_keypair()
        self.key_b = self.bob_provider.generate_sig_keypair()
        self.config = v2.HSLAuthV2Config(capacity=CAPACITY)
        self.now = EPOCH

    def alice(self, offset=0):
        return v2.HSLAuthV2Engine(
            A, self.key_a, {B: self.key_b.public_key}, self.alice_provider,
            self.config, lambda: self.now + offset,
        )

    def bob(self):
        return v2.HSLAuthV2Engine(
            B, self.key_b, {A: self.key_a.public_key}, self.bob_provider,
            self.config, lambda: self.now,
        )


def complete(alice, bob, response):
    proof, initiator = alice.finish(response)
    start = perf_counter_ns()
    responder = bob.complete(proof)
    elapsed = perf_counter_ns() - start
    if responder.session_id != initiator.session_id:
        raise RuntimeError("session identifiers differ")
    return elapsed


def attempt(alice, bob, provider):
    challenge = alice.initiate(B)
    before = provider.signatures
    start = perf_counter_ns()
    reason = None
    try:
        response = bob.respond(challenge)
    except v2.HSLCapacityError as error:
        response, reason = None, str(error)
    return response, {
        "respond_ns": perf_counter_ns() - start,
        "rejection": reason,
        "signatures": provider.signatures - before,
    }


def measure_profile(fixture, depth):
    fixture.now = EPOCH
    alice, bob = fixture.alice(), fixture.bob()
    pending = [bob.respond(alice.initiate(B)) for _ in range(depth)]
    sample = {"before": asdict(bob.occupancy())}
    response, attempt_data = attempt(alice, bob, fixture.bob_provider)
    sample.update(attempt_data)
    sample["complete_ns"] = complete(alice, bob, pending[0] if pending else response)
    fixture.now += fixture.config.timestamp_window + 1
    _, expiry_sample = attempt(alice, bob, fixture.bob_provider)
    sample["next_admission_after_expiry"] = expiry_sample
    sample["after_expiry"] = asdict(bob.occupancy())
    return sample


def measure_python_memory(fixture, depth):
    fixture.now = EPOCH
    alice, bob = fixture.alice(), fixture.bob()
    challenges = [alice.initiate(B) for _ in range(depth)]
    tracemalloc.start()
    try:
        for challenge in challenges:
            bob.respond(challenge)
        current, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return {"current_bytes": current, "peak_bytes": peak}


def measure_virtual_window(fixture, offset):
    bob = fixture.bob()
    window = fixture.config.timestamp_window
    samples = []
    for tick in range(6 * window * OFFER_PER_SECOND):
        elapsed = tick / OFFER_PER_SECOND
        fixture.now = EPOCH + elapsed
        alice = fixture.alice(offset)
        response, sample = attempt(alice, bob, fixture.bob_provider)
        sample["virtual_second"] = elapsed
        if response is not None:
            sample["complete_ns"] = complete(alice, bob, response)
        samples.append(sample)
    return {"offset": offset, "warmup_virtual_seconds": 2 * window, "samples": samples}


def profile_samples(fixture, rounds):
    observations = {}
    for name, depth in PROFILES.items():
        for _ in range(WARMUP):
            measure_profile(fixture, depth)
        observations[name] = {
            "depth": depth,
            "samples": [measure_profile(fixture, depth) for _ in range(rounds)],
            "python_memory": measure_python_memory(fixture, depth),
        }
    return observations


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rounds", type=int, default=50)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.rounds < 1:
        parser.error("--rounds must be positive")

    fixture = Fixture()
    window = fixture.config.timestamp_window
    data = {
        "profiles": profile_samples(fixture, args.rounds),
        "virtual_windows": [measure_virtual_window(fixture, offset) for offset in (0, window)],
    }
    args.output.mkdir(parents=True, exist_ok=True)
    raw = args.output / "observations.json"
    raw.write_text(json.dumps(data, separators=(",", ":")) + "\n")
    manifest = {
        "environment": environment(),
        "configuration": asdict(fixture.config),
        "command": f"python post-quantum/bench_hsl_v2_m4.py --rounds {args.rounds} --output {args.output}",
        "rounds_per_profile": args.rounds,
        "warmup_rounds": WARMUP,
        "virtual_offer_per_second": OFFER_PER_SECOND,
        "local_in_process": True,
        "memory_method": "tracemalloc during responder admissions (Python allocations only)",
        "observations_sha256": sha256(raw.read_bytes()).hexdigest(),
    }
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    main()
