"""Correlation fixtures are synthetic and do not execute the protocol."""

from lab.hsl_v2_dlt.correlation import correlate_attempts
from lab.hsl_v2_dlt.scenario import analyze_scenario

DIGEST = "ab" * 32


def _action(**changes):
    event = {
        "kind": "proxy_action", "action": "delay", "attempt_id": "attempt-1",
        "connection_id": "127.0.0.1:1", "msg_type": 1,
        "sha256_before": DIGEST, "sha256_after": DIGEST,
    }
    event.update(changes)
    return event


def test_complete_triple_is_correlated():
    result = correlate_attempts([_action()])
    assert result["verdict"] == "PASS"
    assert "digest" in result["reason"]


def test_missing_identifier_or_digest_is_inconclusive():
    assert correlate_attempts([])["verdict"] == "INCONCLUSIVE"
    assert correlate_attempts([_action(attempt_id="not_applicable")])["verdict"] == "INCONCLUSIVE"
    assert correlate_attempts([_action(connection_id="")])["verdict"] == "INCONCLUSIVE"
    assert correlate_attempts([_action(sha256_before="not_applicable")])["verdict"] == "INCONCLUSIVE"


def test_replay_requires_another_connection_and_the_same_attempt():
    original = _action()
    replay = _action(action="replay", connection_id="127.0.0.1:2")
    assert correlate_attempts([original, replay])["verdict"] == "PASS"
    assert correlate_attempts([replay])["verdict"] == "INCONCLUSIVE"
    collapsed = _action(action="replay")
    assert correlate_attempts([original, collapsed])["verdict"] == "INCONCLUSIVE"
    other_attempt = _action(action="replay", attempt_id="attempt-2", connection_id="127.0.0.1:2")
    assert correlate_attempts([original, other_attempt])["verdict"] == "INCONCLUSIVE"


def test_tamper_and_unknown_action_do_not_pass():
    assert correlate_attempts([_action(action="tamper")])["verdict"] == "INCONCLUSIVE"
    assert correlate_attempts([_action(action="tamper", sha256_after="not_applicable")])["verdict"] == "INCONCLUSIVE"
    distinct = "cd" * 32
    assert correlate_attempts([_action(action="tamper", sha256_after=distinct)])["verdict"] == "PASS"
    assert correlate_attempts([_action(action="not-an-action")])["verdict"] == "INCONCLUSIVE"
    assert correlate_attempts([_action(action="delay", sha256_after="not_applicable")])["verdict"] == "INCONCLUSIVE"


def test_independent_attempts_and_replay_join_on_the_m1_digest():
    first = {"kind": "attempt", "attempt_id": "a-1", "msg_sha256": "11" * 32}
    second = {"kind": "attempt", "attempt_id": "a-2", "msg_sha256": "22" * 32}
    links = [
        {"kind": "m1", "connection_id": "c-1", "msg_sha256": "11" * 32},
        {"kind": "m1", "connection_id": "c-2", "msg_sha256": "22" * 32},
    ]
    assert correlate_attempts([first, second, *links])["verdict"] == "PASS"
    replayed = {"kind": "m1", "connection_id": "c-3", "msg_sha256": "11" * 32}
    assert correlate_attempts([first, links[0], replayed])["verdict"] == "PASS"
    fused = {"kind": "attempt", "attempt_id": "a-9", "msg_sha256": "11" * 32}
    assert correlate_attempts([first, fused, links[0]])["verdict"] == "INCONCLUSIVE"


def test_joined_m1_does_not_excuse_an_action_without_attempt_id():
    attempt = {"kind": "attempt", "attempt_id": "a-1", "msg_sha256": "11" * 32}
    observed = {"kind": "m1", "connection_id": "c-1", "msg_sha256": "11" * 32}
    action = _action(attempt_id="not_applicable", msg_type=1, sha256_before="11" * 32, sha256_after="11" * 32)
    result = correlate_attempts([attempt, observed, action])
    assert result["verdict"] == "INCONCLUSIVE"
    assert result["verdict"] != "PASS"


def test_declared_correlation_does_not_fall_through_when_evidence_is_missing():
    spec = {"correlate": True, "count": 1, "initiator": "A", "parallel": False, "split_header": False}
    result = analyze_scenario([], spec)
    assert result == correlate_attempts([])


def test_historical_scenario_does_not_require_the_new_identifiers():
    spec = {"id": "POS-01", "count": 0, "initiator": "A", "parallel": False,
            "split_header": False}
    result = analyze_scenario([], spec)
    assert result["verdict"] != "PASS"
    assert "attempt" not in result["reason"]
