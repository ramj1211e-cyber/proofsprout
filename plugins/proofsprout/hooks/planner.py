"""Pure local intent filter. No network, disk state or user prompt in output."""

import json
import os
import re
import sys

CREATE = re.compile(
    r"\b(?:erstelle?\w*|baue?|entwickle|entwickel\w*|umsetzen|programmiere?|gestalte|create|build|implement|develop|design|make|launch)\b"
)
WEB = re.compile(
    r"\b(?:webseite[n]?|website[s]?|webauftritt|homepage|landing[ -]?page|online[ -]?shop|web[ -]?app(?:lication)?|webanwendung|web[ -]?site|web[ -]?page|dashboard)\b"
)
SKIP = re.compile(
    r"\b(?:ohne|keine?|nicht|nur|allein|übersetz\w*|beispiel|prompt|explain|example|translate|without|solo|just|only|don.t|do not|no agents?|no planning)\b"
)
PROMPT = (
    "Optional ProofSprout planning is enabled. If this is a substantial new web build and no choice was made yet, "
    "first ask in the user's language whether to plan with ProofSprout or continue solo. Wait. "
    "If planning is accepted, propose scope, ownership, tests and a solo alternative. "
    "Warn that extra agents can consume more tokens. Ask separately for explicit authorization to spawn the proposed agents. Wait. "
    "Only upon that approval and if native subagents are available, delegate the approved tasks via Codex. "
    "At most two specialists: a read-only UX/accessibility designer and a read-only independent test reviewer. "
    "Keep implementation and integration with the parent. Give each a bounded brief. Wait for findings and verify the result. "
    "No nested delegation or external uploads. If declined, work solo. If unsupported, disclose it and offer a solo plan."
)


def suggest(event, enabled):
    if (
        not enabled
        or event.get("hook_event_name") != "UserPromptSubmit"
        or event.get("agent_id")
    ):
        return
    text = event.get("prompt", "")
    if not isinstance(text, str) or len(text) > 3500:
        return
    text = " ".join(text.lower().split())
    if CREATE.search(text) and WEB.search(text) and not SKIP.search(text):
        return {
            "hookSpecificOutput": {
                "hookEventName": "UserPromptSubmit",
                "additionalContext": PROMPT,
            }
        }


if __name__ == "__main__" and os.getenv("PROOFSPROUT_PLANNER") == "1":
    try:
        result = suggest(json.loads(sys.stdin.buffer.read(131072)), True)
        if result:
            print(json.dumps(result))
    except (ValueError, TypeError, AttributeError):
        pass
