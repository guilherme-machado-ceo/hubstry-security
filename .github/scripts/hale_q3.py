"""Manual Q3 Messages API run. No agent, no tools, no retries."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
from urllib.request import Request, urlopen

MODEL = "claude-opus-5-5"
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
        headers={"x-api-key": key, "anthropic-version": "2023-06-01",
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
    if not isinstance(tokens, int) or tokens < 0:
        raise SystemExit("Invalid token estimate.")
    return tokens


def write_metadata(out, metadata):
    (out / "metadata.json").write_text(
        json.dumps(metadata, indent=2) + "\n", encoding="utf-8")


def prepare_run(out, key):
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    base, hashes = read_corpus()
    tokens = estimate_tokens(base, key)
    estimated = (tokens * 4 + MAX_TOKENS * 20) / 1_000_000
    metadata = {"model": MODEL, "effort": "max", "base_sha": sha,
                "corpus_sha256": hashes,
                "mission_sha256": hashlib.sha256(MISSION.encode()).hexdigest(),
                "input_tokens_estimate": tokens, "max_tokens": MAX_TOKENS,
                "estimated_max_usd": estimated, "budget_usd": BUDGET}
    write_metadata(out, metadata)
    print(f"Input tokens: {tokens}; estimated upper cost USD {estimated:.4f}")
    if estimated > BUDGET:
        raise SystemExit("Budget exceeded; no generation request sent.")
    return base, metadata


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


def preserve_result(out, metadata, result):
    report = "".join(result.text)
    ok = result.valid(report)
    name = "hale-q-quantum-advantage-q3-2026-12.md" if ok else "hale-q3.partial.md"
    encoded = report.encode("utf-8")
    (out / name).write_bytes(encoded)
    metadata.update({"complete": ok, "stop_reason": result.stop,
                     "usage": result.usage, "actual_model": result.actual_model,
                     "report_sha256": hashlib.sha256(encoded).hexdigest()})
    if "input_tokens" in result.usage and "output_tokens" in result.usage:
        metadata["estimated_actual_usd"] = (
            result.usage["input_tokens"] * 4 + result.usage["output_tokens"] * 20
        ) / 1_000_000
    write_metadata(out, metadata)
    return ok


def run():
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise SystemExit("Missing configured ANTHROPIC_API_KEY.")
    out = Path(os.environ["RUNNER_TEMP"]) / "hale-q3"
    out.mkdir(exist_ok=False)
    base, metadata = prepare_run(out, key)
    result = StreamResult()
    try:
        generate(base, key, result)
    finally:
        ok = preserve_result(out, metadata, result)
    if not ok:
        raise SystemExit("Incomplete report, preserved as partial; no retry.")
    print("Complete report saved as artifact; scientific review pending.")


if __name__ == "__main__":
    run()
