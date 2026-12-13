import runpy

observe = runpy.run_path("plugins/proofsprout/hooks/observe.py")["observe"]


def test_failure_then_success(tmp_path):
    sent = []
    event = dict(
        session_id="test",
        cwd="/private",
        tool_name="Bash",
        tool_input={"command": "python -m pytest private.py"},
        tool_response={
            "exit_code": 1,
            "output": "ModuleNotFoundError: private-package",
        },
    )
    msg = observe(event, tmp_path, lambda q: sent.append(q) or "example")
    assert sent == ["Python ModuleNotFoundError"] and "private" not in msg
    assert observe(event, tmp_path, sent.append) is None
    assert all(not f.read_bytes() for f in tmp_path.iterdir())
    event["tool_response"] = {"exit_code": 0, "output": "1 passed"}
    assert observe(dict(event, session_id="other"), tmp_path, sent.append) is None
    assert "explicit approval" in observe(event, tmp_path, sent.append)
    assert not list(tmp_path.iterdir()) and len(sent) == 1


def test_other_tools_ignored(tmp_path):
    assert observe({"tool_name": "apply_patch"}, tmp_path) is None
