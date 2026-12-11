"""Structured timeout-contract regressions for offline DLT classification."""

import pytest

from lab.hsl_v2_dlt.transport_evidence import declared_timeout
from lab.hsl_v2_dlt.verdicts import classify


TIMEOUT = {"node_id": "B", "role": "responder", "step": "receive_verify"}
EXPECTED_TIMEOUT = {"intentional_timeout": TIMEOUT}


def _timeout_event(**changes):
    return {**TIMEOUT, "kind": "frame_error", "exc_class": "TimeoutError", **changes}


def test_matching_structured_timeout_passes_only_with_exact_evidence():
    assert classify([_timeout_event()], EXPECTED_TIMEOUT) == {
        "verdict": "PASS",
        "reason": "expected transport timeout and outcomes observed",
        "critical": False,
    }


@pytest.mark.parametrize(
    "declaration",
    (
        {},
        {"node_id": "B", "role": "responder"},
        {"node_id": "B", "step": "receive_verify"},
        {"role": "responder", "step": "receive_verify"},
    ),
)
def test_incomplete_timeout_declarations_never_pass(declaration):
    result = classify([_timeout_event()], {"intentional_timeout": declaration})

    assert result["verdict"] == "INVALID"
    assert result["verdict"] != "PASS"


@pytest.mark.parametrize(
    "field, value",
    (("node_id", "C"), ("role", "initiator"), ("step", "receive_challenge")),
)
def test_timeout_field_divergence_never_passes(field, value):
    result = classify([_timeout_event(**{field: value})], EXPECTED_TIMEOUT)

    assert result["verdict"] == "INVALID"
    assert result["verdict"] != "PASS"


def test_unexpected_timeout_never_passes():
    result = classify([_timeout_event()], {})

    assert result["verdict"] == "INVALID"
    assert result["reason"] == "unexpected transport error"


def test_multiple_timeout_errors_never_pass():
    result = classify([_timeout_event(), _timeout_event()], EXPECTED_TIMEOUT)

    assert result["verdict"] == "INVALID"
    assert result["verdict"] != "PASS"


def test_missing_expected_timeout_evidence_never_passes():
    result = classify([], EXPECTED_TIMEOUT)

    assert result["verdict"] == "INCONCLUSIVE"
    assert result["reason"] == "missing timeout evidence"
    assert result["verdict"] != "PASS"


def test_invalid_instrumentation_never_passes():
    result = classify([_timeout_event()], EXPECTED_TIMEOUT, valid=False)

    assert result == {"verdict": "INVALID", "reason": "instrumentation", "critical": False}
    assert result["verdict"] != "PASS"


def test_declared_timeout_requires_a_frame_error_timeout_exception():
    assert not declared_timeout([dict(TIMEOUT, kind="accept", exc_class="TimeoutError")], EXPECTED_TIMEOUT)
    assert not declared_timeout([dict(TIMEOUT, kind="frame_error", exc_class="ValueError")], EXPECTED_TIMEOUT)
