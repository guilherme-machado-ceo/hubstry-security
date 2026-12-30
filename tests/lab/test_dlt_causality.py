"""Causal fixtures are synthetic. They do not execute the authentication engine."""

from lab.hsl_v2_dlt.node import fault_record
from lab.hsl_v2_dlt.verdicts import classify

VALID = "bb" * 32
UNDUE = "aa" * 32


def _accept(digest):
    return {"kind": "accept", "role": "responder", "msg_sha256": digest,
            "ts_mono_ns": 10, "ts_wall": 10}


def test_matching_accept_count_with_the_wrong_digest_is_a_critical_fail():
    events = [_accept(UNDUE), {"kind": "rx", "msg_sha256": VALID, "msg_type": 3, "ts_mono_ns": 11}]
    expected = {"accept": {"responder": 1}, "causal_accept": True, "processed_digest": VALID}
    result = classify(events, expected)
    assert result["verdict"] == "FAIL"
    assert result["critical"] is True


def test_missing_acceptance_link_is_inconclusive_not_pass():
    expected = {"accept": {"responder": 1}, "causal_accept": True, "processed_digest": VALID}
    result = classify([{"kind": "accept", "role": "responder"}], expected)
    assert result["verdict"] == "INCONCLUSIVE"
    assert result["verdict"] != "PASS"


def test_isolated_accept_with_causal_flag_is_inconclusive():
    result = classify([_accept(VALID)], {"accept": {"responder": 1}, "causal_accept": True})
    assert result["verdict"] == "INCONCLUSIVE"
    assert result["verdict"] != "PASS"


def test_historical_count_check_is_unchanged_without_the_causal_flag():
    result = classify([{"kind": "accept", "role": "initiator"}], {"accept": {"initiator": 1}})
    assert result["verdict"] == "PASS"


def test_emitter_timeout_fields_satisfy_the_structured_contract():
    timeout = dict(fault_record(TimeoutError("frame deadline elapsed"), "responder", "receive_verify", "B"),
                   kind="frame_error")
    expected = {"intentional_timeout": {key: timeout[key] for key in ("node_id", "role", "step")}}
    assert classify([timeout], expected)["verdict"] == "PASS"
    assert "sha256" not in timeout
