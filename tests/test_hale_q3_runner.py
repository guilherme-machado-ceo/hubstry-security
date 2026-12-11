"""Offline contract tests for the manual Q3 runner; no real network calls."""
import importlib.util
import io
import json
from pathlib import Path
import subprocess
from urllib.error import HTTPError

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "hale_q3", ROOT / ".github/scripts/hale_q3.py")
runner = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(runner)


def sse(events):
    return io.BytesIO(b"".join(
        b"data: " + json.dumps(event).encode() + b"\n\n" for event in events))


def events(stop="end_turn", marker=runner.MARKER, usage=None):
    if usage is None:
        usage = {"output_tokens": 20}
    return [
        {"type": "message_start", "message": {
            "model": runner.MODEL, "usage": {"input_tokens": 10}}},
        {"type": "content_block_delta", "delta": {"type": "thinking_delta"}},
        {"type": "content_block_delta", "delta": {
            "type": "text_delta", "text": "report\n" + marker}},
        {"type": "message_delta", "delta": {"stop_reason": stop}, "usage": usage},
        {"type": "message_stop"},
    ]


@pytest.fixture
def sandbox(monkeypatch, tmp_path):
    monkeypatch.setenv("RUNNER_TEMP", str(tmp_path))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "fake-not-a-secret")
    monkeypatch.setattr(runner.subprocess, "check_output",
                        lambda cmd, **kw: "sha\n" if kw.get("text") else b"corpus")
    def forbid_network(*args, **kwargs):
        pytest.fail("Unexpected network access")
    monkeypatch.setattr(runner, "urlopen", forbid_network)
    return tmp_path / "hale-q3"


def fake_api(monkeypatch, observed, *, tokens=100, stream=None):
    def respond(request, **kwargs):
        observed.append(request)
        if request.full_url.endswith("count_tokens"):
            return io.BytesIO(json.dumps({"input_tokens": tokens}).encode())
        if isinstance(stream, HTTPError):
            raise stream
        return sse(stream)
    monkeypatch.setattr(runner, "urlopen", respond)


def metadata(out):
    return json.loads((out / "metadata.json").read_text(encoding="utf-8"))


def test_success_and_request_contract(monkeypatch, sandbox):
    seen = []
    fake_api(monkeypatch, seen, stream=events())
    runner.run()
    assert len(seen) == 2
    assert all(req.get_header("Anthropic-version") == runner.API_VERSION for req in seen)
    payload = json.loads(seen[1].data)
    assert payload["model"] == "claude-opus-5-5"
    assert payload["output_config"] == {"effort": "max"}
    assert payload["thinking"] == {"type": "adaptive"}
    assert payload["stream"] is True
    assert metadata(sandbox)["complete"] is True
    assert (sandbox / "hale-q-quantum-advantage-q3-2026-12.md").is_file()


@pytest.mark.parametrize("stream", [
    events(stop="max_tokens"),
    events(marker="missing"),
    events()[:-1],
    events(usage={"output_tokens": "invalid"}),
    events(usage={"output_tokens": 100001}),
    events()[:3] + [{"type": "error"}],
])
def test_partial_or_invalid_stream(monkeypatch, sandbox, stream):
    seen = []
    fake_api(monkeypatch, seen, stream=stream)
    with pytest.raises((SystemExit, RuntimeError)):
        runner.run()
    assert len(seen) == 2
    assert (sandbox / "hale-q3.partial.md").is_file()
    assert metadata(sandbox)["complete"] is False


def test_http_error_no_retry(monkeypatch, sandbox):
    seen = []
    fake_api(monkeypatch, seen, stream=HTTPError(
        "https://api.anthropic.com/v1/messages", 503, "unavailable", {}, None))
    with pytest.raises(HTTPError):
        runner.run()
    assert len(seen) == 2
    assert metadata(sandbox)["complete"] is False
    assert (sandbox / "hale-q3.partial.md").is_file()


@pytest.mark.parametrize("tokens", [None, True, -1, 130001])
def test_preflight_rejects(monkeypatch, sandbox, tokens):
    seen = []
    fake_api(monkeypatch, seen, tokens=tokens)
    with pytest.raises(SystemExit):
        runner.run()
    assert len(seen) == 1
    assert metadata(sandbox)["complete"] is False
    assert "preflight_error_type" in metadata(sandbox)


def test_missing_api_key(monkeypatch, sandbox):
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    with pytest.raises(SystemExit):
        runner.run()
    assert metadata(sandbox)["preflight_error_type"] == "SystemExit"


def test_missing_corpus(monkeypatch, sandbox):
    def missing(*args, **kwargs):
        raise subprocess.CalledProcessError(128, "git show")
    monkeypatch.setattr(runner.subprocess, "check_output", missing)
    with pytest.raises(subprocess.CalledProcessError):
        runner.run()
    assert metadata(sandbox)["preflight_error_type"] == "CalledProcessError"


def test_usage_cost():
    usage = {"input_tokens": 100, "output_tokens": 100,
             "cache_creation_input_tokens": 10, "cache_read_input_tokens": 5}
    assert runner.estimated_usage_cost(usage) == pytest.approx(0.002481)
    assert runner.estimated_usage_cost({"output_tokens": 1}) is None


def test_workflow_secret_and_dispatch_guards():
    workflow = (ROOT / ".github/workflows/hale-q3.yml").read_text(encoding="utf-8")
    assert "workflow_dispatch:" in workflow
    assert "pull_request:" not in workflow
    assert "contents: read" in workflow
    assert "persist-credentials: false" in workflow
    assert "github.ref == 'refs/heads/main'" in workflow
    assert "github.run_attempt == 1" in workflow
    assert "inputs.confirm_paid_run == true" in workflow
    assert workflow.count("secrets.ANTHROPIC_API_KEY") == 1
