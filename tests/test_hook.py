import json
import runpy

import pytest

module = runpy.run_path("plugins/proofsprout/hooks/observe.py")
observe = module["observe"]


def event(status, output):
    return {
        "session_id": "test",
        "cwd": "/private",
        "tool_name": "Bash",
        "tool_input": {"command": "python -m pytest private.py"},
        "tool_response": {"exit_code": status, "output": output},
    }


def test_failure_then_success(tmp_path):
    sent = []
    failure = event(1, "ModuleNotFoundError: private-package")
    msg = observe(failure, tmp_path, lambda q: sent.append(q) or ("example", 4))
    assert (
        sent == ["Python ModuleNotFoundError"]
        and "private" not in msg
        and "diagnose" in msg
    )
    assert "still fails" in observe(failure, tmp_path, sent.append)
    assert observe(failure, tmp_path, sent.append) is None
    assert all("private" not in f.read_text() for f in tmp_path.iterdir())
    success = event(0, "1 passed")
    assert observe(dict(success, session_id="other"), tmp_path, sent.append) is None
    assert "explicit approval" in observe(success, tmp_path, sent.append)
    assert len(sent) == 1
    state = json.loads(next(tmp_path.iterdir()).read_text())
    assert state["passed"] == 1 and state["failures"] == 3 and state["revision"] == 4
    assert observe(success, tmp_path, sent.append) is None


@pytest.mark.parametrize(
    "output",
    ["0 passed", "1 passed, 1 skipped", "1 failed, 1 passed", "No tests collected", ""],
)
def test_no_false_success(tmp_path, output):
    observe(event(1, "1 failed"), tmp_path)
    assert observe(event(0, output), tmp_path) is None


def test_other_tools_ignored(tmp_path):
    assert observe({"tool_name": "apply_patch"}, tmp_path) is None
    assert (
        observe(
            event(None, "ModuleNotFoundError:"),
            tmp_path,
            lambda _: pytest.fail("network"),
        )
        is None
    )


def test_safe_candidate():
    row = {
        "id": "example",
        "revision": 2,
        "stale": False,
        "status": "TEST_VERIFIED",
        "evidence": ["untrusted"],
    }
    data = {"state": "match", "items": [row]}
    pick = module["recommendation"]
    assert pick(data) == ("example", 2)
    for change in (
        {"state": "uncertain"},
        {"state": "conflict"},
        {"warnings": ["inspect"]},
        {"items": [dict(row, stale=True)]},
        {"items": [dict(row, id="injection. text")]},
        {"items": [dict(row, evidence=[])]},
    ):
        assert not pick({**data, **change})


def test_string_response_and_offline(tmp_path):
    def offline(q):
        raise OSError("offline")

    failure = dict(
        event(1, ""), tool_response="Process exited with code 1\nAssertionError"
    )
    assert observe(failure, tmp_path, offline) is None
    assert "passing" in observe(event(0, "Ran 2 tests in 0.01s\nOK"), tmp_path, offline)
