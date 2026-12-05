"""Deterministic offline analysis of captured handshake events."""

import argparse
from collections import Counter
import csv
import json
from pathlib import Path
from subprocess import CalledProcessError

from .provenance import verify_checksums, verify_sources
from .scenario import analyze_scenario
from .verdicts import _result, classify


def _read_events(directory):
    files = sorted(directory.glob("*.jsonl"))
    return [json.loads(line) for path in files for line in path.read_text().splitlines()]


def _effective_protocol_matches(events, protocol):
    configurations = [e for e in events if e["kind"] == "protocol_config"]
    return (Counter(e["node_id"] for e in configurations) == {"A": 1, "B": 1, "C": 1}
            and all(e["config"] == protocol and e["seq"] == 1 for e in configurations))


def analyze(directory, *, collecting=False):
    """Verify archived evidence before reanalysis and write only during collection."""
    try:
        verdicts, samples = _analyze_evidence(directory, collecting=collecting)
    except (OSError, ValueError, KeyError, TypeError, CalledProcessError) as error:
        verdicts = {"campaign": _result("INVALID", f"evidence validation failed: {error}")}
        samples = []
    if collecting:
        _save_results(directory, verdicts, samples)
    return verdicts


def _analyze_evidence(directory, *, collecting):
    if not collecting:
        verify_checksums(directory)
    manifest = json.loads((directory / "manifest.json").read_text())
    if manifest["status"] != "ready":
        return {"campaign": _result("INVALID", manifest["reason"])}, []
    criteria_bytes = (directory / "criteria.json").read_bytes()
    verify_sources(manifest, criteria_bytes)
    criteria = json.loads(criteria_bytes)
    protocol = manifest.get("protocol")
    if protocol != criteria["protocol"] and "protocol" in manifest:
        raise ValueError("manifest protocol differs from the registered criteria")
    return _evaluate_scenarios(directory / "events", criteria["scenarios"], protocol)


def _evaluate_scenarios(directory, scenarios, protocol):
    verdicts = {}
    samples = []
    for scenario in scenarios:
        identifier = scenario["id"]
        events = _read_events(directory / identifier)
        result = _evaluate_scenario(events, scenario, protocol)
        verdicts[identifier] = result
        if result["verdict"] != "INVALID":
            samples.extend(_samples(events))
    return verdicts, samples


def _evaluate_scenario(events, scenario, protocol):
    if protocol is not None and not _effective_protocol_matches(events, protocol):
        return _result("INVALID", "effective protocol configuration mismatch")
    return analyze_scenario(events, scenario)


def _samples(events):
    return [(e["scenario"], e["operation_id"], e["role"], e["step_ns"])
            for e in events if e["kind"] == "accept"]


def _save_results(directory, verdicts, samples):
    (directory / "verdicts.json").write_text(json.dumps(verdicts, indent=2, sort_keys=True) + "\n")
    with (directory / "metrics.csv").open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["scenario", "operation_id", "role", "step_ns"])
        writer.writerows(sorted(samples))
    summary = [f"- OBSERVED {k}: {v['verdict']} ({v['reason']})." for k, v in sorted(verdicts.items())]
    (directory / "summary.md").write_text("# Local evidence\n\n" + "\n".join(summary) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", required=True, type=Path)
    verdicts = analyze(parser.parse_args().evidence)
    print(json.dumps(verdicts, indent=2, sort_keys=True))
    if any(result["verdict"] == "INVALID" for result in verdicts.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
