"""The campaign record must stay NOT TESTED. It must not be promoted."""

from pathlib import Path

from lab.hsl_v2_dlt.negative import execute
from lab.hsl_v2_dlt.provenance import ROOT


def test_reduced_campaigns_are_not_tested_and_not_qualified(monkeypatch):
    note = (ROOT / "docs/research/hsl-v2-dlt-gate-a-not-tested-2026-12-30.md").read_text(encoding="utf-8")
    assert "não qualifica o Gate A" in note
    assert "não altera o ledger TRL" in note
    assert "esqueleto" in note
    assert "encerramento pendente de campanha" in note
    monkeypatch.setattr("lab.hsl_v2_dlt.keys.provider", lambda: (object(), {}))
    for scenario in ("qualification-07", "qualification-08"):
        result = execute(scenario)
        assert result["verdict"] == "NOT TESTED"
        assert result["reason"] == "executor is still a skeleton"
        assert result["observed"] is False
    monkeypatch.setattr("lab.hsl_v2_dlt.keys.provider", lambda: (_ for _ in ()).throw(RuntimeError("absent")))
    assert execute("qualification-07")["reason"] == "RuntimeError"
    evidence = ROOT / "docs/research/evidence/hsl-v2-dlt"
    assert not (evidence / "qualification-07").exists()
    assert not (evidence / "qualification-08").exists()
    assert "TRL 4" not in note
