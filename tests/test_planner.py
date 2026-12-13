import json
import os
import runpy
import subprocess
import sys

import pytest

path = "plugins/proofsprout/hooks/planner.py"
suggest = runpy.run_path(path)["suggest"]


@pytest.mark.parametrize(
    "text",
    [
        "Erstelle eine Webseite",
        "Baue mir einen Onlineshop",
        "build a website",
        "Create a landing page",
    ],
)
def test_prompt(text):
    event = {"hook_event_name": "UserPromptSubmit", "prompt": text + " SecretClient"}
    assert not suggest(event, False)
    response = json.dumps(suggest(event, True))
    assert "SecretClient" not in response
    assert "explicit authorization" in response and "Wait." in response
    assert not suggest(dict(event, agent_id="child"), True)


@pytest.mark.parametrize(
    "text",
    [
        "Fix header spacing",
        "Erstelle nur eine Webseite ohne Agenten",
        "Translate: build a website",
        "Wie gestalte ich nur einen Button?",
        "create a test",
    ],
)
def test_no_plan(text):
    assert not suggest({"hook_event_name": "UserPromptSubmit", "prompt": text}, True)


def test_process():
    data = json.dumps(
        {"hook_event_name": "UserPromptSubmit", "prompt": "Erstelle eine Webseite"}
    )
    for enabled in ("0", "1"):
        out = subprocess.check_output(
            [sys.executable, "-I", path],
            input=data,
            text=True,
            env={**os.environ, "PROOFSPROUT_PLANNER": enabled},
        )
        assert bool(out) == (enabled == "1")
