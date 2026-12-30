"""Negative-control runner. It never fabricates a campaign result."""

REASONS = {
    "NEG-01": "response authentication failed",
    "NEG-02": "verify authentication failed",
}


def execute(scenario_id):
    """Attempt only to load the pinned backend. A missing backend is NOT TESTED."""
    if scenario_id not in {"NEG-01", "NEG-02", "GA-05", "qualification-07", "qualification-08"}:
        return _not_tested(scenario_id, "scenario is outside this runner")
    try:
        from .keys import provider

        provider()
    except Exception as error:
        return _not_tested(scenario_id, type(error).__name__)
    return _not_tested(scenario_id, "executor is still a skeleton")


def synthetic_expectation(scenario_id):
    """Classifier expectation for a fixture. This is not an observed campaign."""
    if scenario_id not in REASONS:
        raise ValueError("unknown negative scenario")
    role = "initiator" if scenario_id == "NEG-01" else "responder"
    step = "finish" if scenario_id == "NEG-01" else "complete"
    node_id = "A" if scenario_id == "NEG-01" else "B"
    return {
        "accept": {role: 1},
        "reject": [{"node_id": node_id, "role": role, "step": step, "reason": REASONS[scenario_id]}],
        "source": "synthetic",
    }


def _not_tested(scenario_id, reason):
    return {"scenario": scenario_id, "verdict": "NOT TESTED", "reason": reason,
            "critical": False, "observed": False}
