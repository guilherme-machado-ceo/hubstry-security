"""Manual Q3 Messages API run. No agent, no tools, no retries."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
from urllib.request import Request, urlopen

MODEL = "claude-opus-5-5"
API_VERSION = "2026-10-21"
PREFLIGHT_LIMIT = 1.80
MAX_TOKENS = 64000
BUDGET = 2.00
MARKER = "HALE_Q3_DOCUMENT_COMPLETE"
FILES = (
    "quantum/README.md",
    "quantum/harmonic_state.py",
    "docs/research/hale-q-capacity-2026-10.md",
    "docs/research/hale-q-optimal-discrimination-2026-12.md",
    "docs/research/hale-q-minimax-discrimination-2026-12.md",
    "docs/research/quantizer-composition-2026-10.md",
)
MISSION = """MATH-Q3: HALE-Q quantum communication advantage feasibility.
Principal investigator: Guilherme Goncalves Machado.
Write a standalone scientific report in Brazilian Portuguese. Analyze a 2-to-1
quantum random access code: uniform balanced labels, 1 classical bit versus
1 qubit, uniformly selected bit after encoding, no entanglement or side
channel, equal shared randomness allowance. Derive the classical bound and
standard equatorial control. For the frozen HALE-Q reference state formula
test analytically the n=4,8,12 balanced labelings and optimal binary
measurements; separate proposed calculations from verified observations.
Distinguish fixed quadrant labels from optimized label maps and compare
fairly. Seek a proof or a counterexample, not a predetermined positive
result. Propose a minimal CPU-only independent experiment, with explicit
resource accounting and certificates. Distinguish communication advantage
from computational advantage, known literature from potential originality,
and analytic derivation from unexecuted experiments. Do not invent sources
or execution results. No GPU, QPU, cryptographic claims, TRL upgrades or
changes to HSL, DLT, or existing research. Mark all findings DERIVED,
LITERATURE-SUPPORTED, HYPOTHESIS or NOT TESTED as appropriate. End the
complete report with a standalone HALE_Q3_DOCUMENT_COMPLETE line.
"""
def request(endpoint, payload, key):
    return urlopen(Request(
        "https://api.anthropic.com/v1/" + endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={"x-api-key": key, "anthropic-version": API_VERSION,
                 "content-type": "application/json"},
        method="POST"), timeout=180)

def read_corpus():
    sections, hashes = [], {}
    for filename in FILES:
        data = subprocess.check_output(["git", "show", "HEAD:" + filename])
        hashes[filename] = hashlib.sha256(data).hexdigest()
        sections.append("FILE: " + filename + "\n" + data.decode("utf-8"))
    prompt = MISSION + "\n\n" + "\n\n".join(sections)
    return {"model": MODEL, "messages": [{"role": "user", "content": prompt}]}, hashes


def estimate_tokens(base, key):
    with request("messages/count_tokens", base, key) as response:
        tokens = json.load(response)["input_tokens"]
    if type(tokens) is not int or tokens < 0:
        raise SystemExit("Invalid token estimate.")
    return tokens


def write_metadata(out, metadata):
    (out / "metadata.json").write_text(
        json.dumps(metadata, indent=2) + "\n", encoding="utf-8")


def prepare_run(out, key, metadata):
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    base, hashes = read_corpus()
    tokens = estimate_tokens(base, key)
    estimated = (tokens * 4 + MAX_TOKENS * 20) / 1_000_000
    metadata.update({"model": MODEL, "effort": "max", "api_version": API_VERSION, "base_sha": sha,
                "corpus_sha256": hashes,
                "mission_sha256": hashlib.sha256(MISSION.encode()).hexdigest(),
                "input_tokens_estimate": tokens, "max_tokens": MAX_TOKENS,
                "estimated_max_usd": estimated, "budget_usd": BUDGET,
                "preflight_limit_usd": PREFLIGHT_LIMIT})
    write_metadata(out, metadata)
    print(f"Input tokens: {tokens}; estimated upper cost USD {estimated:.4f}")
    if estimated > PREFLIGHT_LIMIT:
        raise SystemExit("Budget exceeded; no generation request sent.")
    return base


class StreamResult:
    def __init__(self):
        self.text = []
        self.usage = {}
        self.stop = None
        self.completed = False
        self.actual_model = None

    def record_start(self, event):
        self.usage.update(event["message"]["usage"])
        self.actual_model = event["message"].get("model")

    def record_text(self, event):
        delta = event["delta"]
        if delta.get("type") == "text_delta":
            self.text.append(delta["text"])

    def record_delta(self, event):
        self.usage.update(event.get("usage", {}))
        self.stop = event["delta"].get("stop_reason") or self.stop

    def consume(self, event):
        kind = event.get("type")
        if kind == "error":
            raise RuntimeError("API stream reported an error.")
        if kind == "message_start":
            self.record_start(event)
        elif kind == "content_block_delta":
            self.record_text(event)
        elif kind == "message_delta":
            self.record_delta(event)
        elif kind == "message_stop":
            self.completed = True

    def valid(self, report):
        return (self.completed and self.stop == "end_turn"
                and report.rstrip().endswith("\n" + MARKER))


def generate(base, key, result):
    payload = {**base, "max_tokens": MAX_TOKENS,
               "thinking": {"type": "adaptive"},
               "output_config": {"effort": "max"}, "stream": True}
    with request("messages", payload, key) as response:
        for line in response:
            if line.startswith(b"data: "):
                result.consume(json.loads(line[6:]))


def estimated_usage_cost(usage):
    # No caching requested. If reported, price cache writes conservatively at
    # the 1-hour write rate; Opus 5.5 cache reads are 0.05x input price.
    rates = {"input_tokens": 4, "output_tokens": 20,
             "cache_creation_input_tokens": 8, "cache_read_input_tokens": 0.20}
    if not {"input_tokens", "output_tokens"} <= usage.keys():
        return None
    values = {field: usage.get(field, 0) for field in rates}
    if any(type(value) is not int or value < 0 for value in values.values()):
        return None
    return sum(values[field] * rate for field, rate in rates.items()) / 1_000_000


def record_cost(metadata, result):
    cost = estimated_usage_cost(result.usage)
    metadata["estimated_actual_usd"] = cost
    metadata["usage_valid"] = cost is not None
    metadata["estimated_over_budget"] = cost is not None and cost > BUDGET
    return cost is not None and cost <= BUDGET


def preserve_result(out, metadata, result):
    report = "".join(result.text)
    cost_ok = record_cost(metadata, result)
    ok = result.valid(report) and cost_ok
    name = "hale-q-quantum-advantage-q3-2026-12.md" if ok else "hale-q3.partial.md"
    encoded = report.encode("utf-8")
    (out / name).write_bytes(encoded)
    metadata.update({"complete": ok, "stop_reason": result.stop,
                     "usage": result.usage, "actual_model": result.actual_model,
                     "report_sha256": hashlib.sha256(encoded).hexdigest()})
    write_metadata(out, metadata)
    return ok


def preflight(out, metadata):
    try:
        key = os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise SystemExit("Missing configured ANTHROPIC_API_KEY.")
        base = prepare_run(out, key, metadata)
        return base, key
    except (Exception, SystemExit) as exc:
        metadata["preflight_error_type"] = type(exc).__name__
        write_metadata(out, metadata)
        raise


def run():
    out = Path(os.environ["RUNNER_TEMP"]) / "hale-q3"
    out.mkdir(exist_ok=False)
    metadata = {"model": MODEL, "api_version": API_VERSION, "complete": False,
                "budget_usd": BUDGET, "preflight_limit_usd": PREFLIGHT_LIMIT}
    base, key = preflight(out, metadata)
    result = StreamResult()
    try:
        generate(base, key, result)
    finally:
        ok = preserve_result(out, metadata, result)
    if not ok:
        raise SystemExit("Incomplete or unverified report, preserved as partial; no retry.")
    print("Complete report saved as artifact; scientific review pending.")


if __name__ == "__main__":
    run()
