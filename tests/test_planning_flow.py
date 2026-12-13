import re
import runpy

import pytest

module = runpy.run_path("plugins/proofsprout/hooks/planner.py")
run = module["run"]
base = {"session_id": "test", "turn_id": "turn", "cwd": "/private"}


def prompt(text, tmp_path):
    answer = run(dict(base, hook_event_name="UserPromptSubmit", prompt=text), tmp_path)
    return answer["hookSpecificOutput"]["additionalContext"] if answer else ""


def call(role, tmp_path, **changes):
    data = dict(
        base,
        hook_event_name="PreToolUse",
        tool_name="spawn_agent",
        tool_input={"message": f"[ProofSprout:{role}] review"},
    )
    result = run({**data, **changes}, tmp_path)
    return result["hookSpecificOutput"]["permissionDecision"] if result else None


@pytest.mark.parametrize(
    "text,label",
    [
        ("Build an Android app", "app"),
        ("Baue ein Spiel", "game"),
        ("Develop a REST API", "service"),
        ("Migriere die Datenbank", "data"),
        ("Implement a CLI", "tool"),
        ("Plane ein Deployment", "delivery"),
        ("Refactor the codebase", "maintenance"),
    ],
)
def test_scenarios(text, label):
    assert label in module["classify"](text)


def test_separate_approvals(tmp_path, monkeypatch):
    monkeypatch.setenv("PROOFSPROUT_MAX_AGENTS", "2")
    monkeypatch.setenv("PROOFSPROUT_REVIEW_TOKENS", "900")
    ask = prompt("Build a website and an API for SecretClient", tmp_path)
    assert "Wait." in ask and "responsive" not in ask
    assert call("design", tmp_path) == "deny"
    assert call("unrelated", tmp_path) is None
    plan = prompt("ProofSprout plan", tmp_path)
    assert all(label in plan for label in ("web:", "service:", "450 output", "Wait."))
    assert call("qa", tmp_path) == "deny"
    nonce = re.search(r"delegate ([0-9a-f]{6})", plan)[1]
    assert "read-only" in prompt("ProofSprout delegate " + nonce, tmp_path)
    assert call("design", tmp_path, agent_id="nested") == "deny"
    assert call("design", tmp_path, turn_id="next") == "deny"
    assert call("design", tmp_path) is None
    assert call("design", tmp_path) == "deny"
    assert call("qa", tmp_path) is None
    assert call("qa", tmp_path) == "deny"
    assert b"SecretClient" not in (tmp_path / "planning.sqlite3").read_bytes()


def test_budget_and_cancel(tmp_path, monkeypatch):
    monkeypatch.setenv("PROOFSPROUT_MAX_AGENTS", "0")
    prompt("Erstelle eine Website", tmp_path)
    assert "No specialist budget" in prompt("ProofSprout plan", tmp_path)
    assert call("qa", tmp_path) == "deny"
    prompt("Develop a game", tmp_path)
    assert "solo" in prompt("ProofSprout solo", tmp_path)
    assert not prompt("ProofSprout plan", tmp_path)
    assert call("qa", tmp_path) == "deny"


def test_no_replay(tmp_path):
    prompt("Build an API", tmp_path)
    plan = prompt("ProofSprout plan", tmp_path)
    prompt("Build a website", tmp_path)
    code = re.search(r"delegate ([0-9a-f]{6})", plan)[1]
    assert "Do not delegate" in prompt("ProofSprout delegate " + code, tmp_path)
    assert call("qa", tmp_path) == "deny"
