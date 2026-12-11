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

def run():
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise SystemExit("Missing configured ANTHROPIC_API_KEY.")
    out = Path(os.environ["RUNNER_TEMP"]) / "hale-q3"
    out.mkdir(exist_ok=False)
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    sections = []
    hashes = {}
    for filename in FILES:
        data = subprocess.check_output(["git", "show", "HEAD:" + filename])
        hashes[filename] = hashlib.sha256(data).hexdigest()
        sections.append("FILE: " + filename + "\n" + data.decode("utf-8"))
    messages = [{"role": "user", "content": MISSION + "\n\n" + "\n\n".join(sections)}]
    base = {"model": MODEL, "messages": messages}
    with request("messages/count_tokens", base, key) as response:
        tokens = json.load(response)["input_tokens"]
    if not isinstance(tokens, int) or tokens < 0:
        raise SystemExit("Invalid token estimate.")
    estimated = (tokens * 4 + MAX_TOKENS * 20) / 1_000_000
    metadata = {"model": MODEL, "effort": "max", "base_sha": sha,
                "corpus_sha256": hashes, "mission_sha256": hashlib.sha256(MISSION.encode()).hexdigest(),
                "input_tokens_estimate": tokens, "max_tokens": MAX_TOKENS,
                "estimated_max_usd": estimated, "budget_usd": BUDGET}
    def write_metadata():
        (out / "metadata.json").write_text(json.dumps(metadata, indent=2)+"\n", encoding="utf-8")
    write_metadata()
    print(f"Input tokens: {tokens}; estimated upper cost USD {estimated:.4f}")
    if estimated > BUDGET:
        raise SystemExit("Budget exceeded; no generation request sent.")
    payload = {**base, "max_tokens": MAX_TOKENS, "thinking": {"type": "adaptive"},
               "output_config": {"effort": "max"}, "stream": True}
    text = []
    usage = {}
    stop = None
    completed = False
    try:
        with request("messages", payload, key) as response:
            for line in response:
                if not line.startswith(b"data: "):
                    continue
                event = json.loads(line[6:])
                kind = event.get("type")
                if kind == "error":
                    raise RuntimeError("API stream reported an error.")
                if kind == "message_start":
                    usage.update(event["message"]["usage"])
                    metadata["actual_model"] = event["message"].get("model")
                if kind == "content_block_delta" and event["delta"].get("type") == "text_delta":
                    text.append(event["delta"]["text"])
                if kind == "message_delta":
                    usage.update(event.get("usage", {}))
                    stop = event["delta"].get("stop_reason") or stop
                if kind == "message_stop":
                    completed = True
    finally:
        report = "".join(text)
        ok = completed and stop == "end_turn" and report.rstrip().endswith("\n" + MARKER)
        name = "hale-q-quantum-advantage-q3-2026-12.md" if ok else "hale-q3.partial.md"
        encoded = report.encode("utf-8")
        (out / name).write_bytes(encoded)
        metadata.update({"complete": ok, "stop_reason": stop, "usage": usage,
                         "report_sha256": hashlib.sha256(encoded).hexdigest()})
        if "input_tokens" in usage and "output_tokens" in usage:
            metadata["estimated_actual_usd"] = (usage["input_tokens"]*4 + usage["output_tokens"]*20)/1_000_000
        write_metadata()
    if not ok:
        raise SystemExit("Incomplete report, preserved as partial; no retry.")
    print("Complete report saved as artifact; scientific review pending.")
if __name__ == "__main__":
    run()
