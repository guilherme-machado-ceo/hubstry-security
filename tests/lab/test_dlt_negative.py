"""The runner is executed. Synthetic fixtures are not campaign results."""

from lab.hsl_v2_dlt.negative import execute, synthetic_expectation
from lab.hsl_v2_dlt.verdicts import classify


def _absent(monkeypatch):
    def broken():
        raise RuntimeError("library absent")

    monkeypatch.setattr("lab.hsl_v2_dlt.keys.provider", broken)


def _present(monkeypatch):
    monkeypatch.setattr("lab.hsl_v2_dlt.keys.provider", lambda: (object(), {}))


def test_missing_backend_is_not_tested(monkeypatch):
    _absent(monkeypatch)
    for scenario in ("NEG-01", "NEG-02"):
        result = execute(scenario)
        assert result == {"scenario": scenario, "verdict": "NOT TESTED", "reason": "RuntimeError",
                          "critical": False, "observed": False}


def test_present_backend_remains_a_skeleton(monkeypatch):
    _present(monkeypatch)
    result = execute("NEG-01")
    assert result["verdict"] == "NOT TESTED"
    assert result["reason"] == "executor is still a skeleton"
    assert result["observed"] is False
    assert result["verdict"] != "PASS"


def test_synthetic_neg01_requires_the_exact_reason_before_recovery():
    expected = synthetic_expectation("NEG-01")
    rejection = {**expected["reject"][0], "kind": "reject", "seq": 2, "operation_id": "op"}
    admit = {**rejection, "kind": "admit", "seq": 1}
    later = {"kind": "accept", "role": "initiator", "seq": 3, "operation_id": "op"}
    assert classify([admit, later], expected)["verdict"] == "INCONCLUSIVE"
    assert classify([admit, rejection, later], expected)["verdict"] == "PASS"
    assert expected["source"] == "synthetic"


def test_synthetic_neg02_does_not_pass_when_the_verify_rejection_is_absent():
    expected = synthetic_expectation("NEG-02")
    accept = {"kind": "accept", "role": "responder"}
    assert classify([accept], expected)["verdict"] == "INCONCLUSIVE"
    assert classify([accept], expected)["verdict"] != "PASS"
