"""Opt-in Codex planning. Only fixed labels, short-lived approval state and counts persist."""

import hashlib
import json
import os
import re
import secrets
import sqlite3
import sys
import time
from pathlib import Path

ACTION = re.compile(
    r"\b(?:erstelle?\w*|baue?|entwickle|entwickel\w*|umsetzen|programmiere?|gestalte|plane|überarbeite|migriere|optimiere|refactore?|analysiere|create|build|implement|develop|design|make|launch|redesign|migrate|optimize|analyse|analyze|plan|ship|deploy|modernize)\b"
)
SKIP = re.compile(
    r"\b(?:ohne|keine?|nicht|nur|allein|übersetz\w*|beispiel|prompt|explain|example|translate|without|solo|just|only|don.t|do not|no agents?|no planning|how (?:do|to)|wie (?:kann|soll|geht))\b"
)

# Fixed tasks only. Never copy a prompt, path or retrieved content into a hook response.
TASKS = {
    "web": (
        r"webseite[n]?|website[s]?|webauftritt|homepage|landing[ -]?page|online[ -]?shop|shop|portal|webanwendung|web[ -]?site|web[ -]?page|dashboard|frontend|web[ -]?app(?:lication)?",
        "responsive navigation, empty states and keyboard access",
        "phone layout, keyboard flow and primary action",
    ),
    "app": (
        r"apps?|application|software|anwendung|anwendungen|android|ios|mobile[ -]?app|desktop[ -]?app|programm",
        "screen flow, offline states and permissions",
        "launch, failure recovery and persistence",
    ),
    "game": (
        r"games?|spiele?|videospiel|plattformspiel|platformer",
        "interaction loop, controls and feedback",
        "input, scoring and restart",
    ),
    "service": (
        r"apis?|rest[ -]?api|schnittstelle|backend|server|saas|microservice|mcp[ -]?server",
        "request contracts, trust boundaries and error semantics",
        "authorization, invalid input and integration",
    ),
    "data": (
        r"database|datenbank|datenpipeline|data pipeline|postgresql|migration|dataset|datensatz|datenanalyse",
        "schema, quality checks and migration path",
        "constraints, round trip and rollback",
    ),
    "tool": (
        r"cli|skript|script|command line tool|plugin|extension|automatisierung|automation|workflow|bot|agenten?|agents?|tools?",
        "input contract, side effects and recovery",
        "dry run, malformed input and repeat run",
    ),
    "delivery": (
        r"deployment|infrastruktur|infrastructure|docker|ci/cd|pipeline|release",
        "rollout constraints and observability",
        "health, restart and rollback",
    ),
    "maintenance": (
        r"codebase|codebasis|projekt|project|architecture|architektur|testsuite|test suite|modul|module",
        "module boundaries and compatibility",
        "baseline, regression and compatibility",
    ),
}


def classify(text):
    if not isinstance(text, str) or len(text) > 12000:
        return []
    text = " ".join(text.casefold().split())
    if not ACTION.search(text) or SKIP.search(text):
        return []
    hits = []
    for label, (pattern, *_) in TASKS.items():
        match = re.search(r"\b(?:" + pattern + r")\b", text)
        if match:
            hits.append((match.start(), label))
    labels = [label for _, label in sorted(hits)]
    if (
        "app" in labels
        and re.search(r"\bweb[ -]app(?:lication)?\b", text)
        and not re.search(r"\b(?:mobile|ios|android|desktop)\b", text)
    ):
        labels.remove("app")
    if len(labels) > 1 and "maintenance" in labels:
        labels.remove("maintenance")
    return labels


def context(message):
    return {
        "hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit",
            "additionalContext": message,
        }
    }


ASK = (
    "ProofSprout planning is optional. Ask in the user's language whether to plan this project first "
    "(reply 'ProofSprout plan') or continue solo ('ProofSprout solo'). Wait. Do not start planning yet. "
    "A plan requires separate explicit authorization before delegation. Never send this request to a network service."
)
SOLO = (
    "Proceed with the original task solo. Do not delegate or disclose private material."
)


def suggest(event, enabled):
    if (
        enabled
        and event.get("hook_event_name") == "UserPromptSubmit"
        and not event.get("agent_id")
        and classify(event.get("prompt"))
    ):
        return context(ASK)


def budget():
    def read(key, default):
        raw = os.getenv(key, str(default))
        return int(raw) if re.fullmatch(r"[0-9]{1,5}", raw) else 0

    tokens = min(3000, read("PROOFSPROUT_REVIEW_TOKENS", 1200))
    return min(2, read("PROOFSPROUT_MAX_AGENTS", 2), tokens // 400), tokens


def split(labels, limit, tokens, nonce):
    steps = " ".join(
        f"{label}: design {TASKS[label][1]}, verify {TASKS[label][2]}."
        for label in labels
    )
    proposal = (
        "Planning only. Present a short plan in the user's language. Break out each requested deliverable, including multiple tasks of the same kind. "
        "Sequence dependencies, acceptance checks and risks. Codex owns all edits, tests, integration and final validation. "
        f"{steps} Prefer solo for small or tightly coupled tasks. "
    )
    if not limit:
        return (
            proposal
            + "No specialist budget. Present the solo path and wait for approval to implement."
        )
    roles = (
        "a read-only independent QA reviewer"
        if limit == 1
        else "a read-only design specialist before implementation and a read-only independent QA reviewer after it"
    )
    return proposal + (
        f"Offer {roles}. Shared ceiling {limit} specialist(s) for the entire plan, target at most {tokens // limit} output tokens per review. "
        "This is a soft response budget. Extra context and tool calls can cost more. No nested delegation or external uploads. "
        f"Ask separately for explicit authorization with the exact reply 'ProofSprout delegate {nonce}' or 'ProofSprout solo'. "
        "Wait. Do not delegate now. If Codex lacks subagents, explain and offer the solo plan."
    )


def permit(limit, tokens):
    roles = (
        "[ProofSprout:qa]"
        if limit == 1
        else "[ProofSprout:design] before coding, then [ProofSprout:qa] after coding"
    )
    return context(
        "Only for the proposed tasks in this conversation and subject to client permissions: use native Codex specialists if available. "
        f"Start each delegated message with the corresponding literal tag: {roles}. One call each, read-only, no nested agents, no uploads. "
        f"Target at most {tokens // limit} output tokens per specialist. Codex implements, integrates and runs safe local tests. "
        "Wait for findings, verify independently, report actual roles, checks, failures and limitations. If unavailable, explain and work solo."
    )


def deny():
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": "ProofSprout review lacks a matching unspent approval. Continue solo or request a fresh plan.",
        }
    }


def tag(event):
    if event.get("hook_event_name") != "PreToolUse" or event.get("tool_name") not in {
        "spawn_agent",
        "Agent",
    }:
        return None
    data = event.get("tool_input", {})
    match = re.match(
        r"^\[ProofSprout:(design|qa)\]",
        str(data.get("message", data.get("prompt", ""))),
    )
    return match.group(1) if match else None


def run(event, folder):
    role = tag(event)
    if not role and event.get("hook_event_name") != "UserPromptSubmit":
        return
    if event.get("agent_id") or not folder or not event.get("session_id"):
        return deny() if role else None
    text = " ".join(str(event.get("prompt", "")).casefold().split())
    key = hashlib.sha256(
        json.dumps([event["session_id"], event.get("cwd")]).encode()
    ).hexdigest()
    new = classify(text) if not role else []
    db = Path(folder) / "planning.sqlite3"
    if not db.exists() and not new:
        return deny() if role else None
    db.parent.mkdir(exist_ok=True, parents=True, mode=0o700)
    connection = sqlite3.connect(db, timeout=0.6)
    try:
        with connection as con:
            con.execute("BEGIN IMMEDIATE")
            con.execute(
                "CREATE TABLE IF NOT EXISTS plans (k TEXT PRIMARY KEY, expires INT, value TEXT)"
            )
            con.execute("DELETE FROM plans WHERE expires<=?", (int(time.time()),))
            row = con.execute("SELECT value FROM plans WHERE k=?", (key,)).fetchone()
            state = json.loads(row[0]) if row else {}

            def save(value):
                con.execute(
                    "INSERT OR REPLACE INTO plans VALUES (?,?,?)",
                    (key, int(time.time()) + 1800, json.dumps(value)),
                )

            if role:
                if (
                    role not in state.get("remaining", [])
                    or state.get("turn") != event.get("turn_id")
                    or not event.get("turn_id")
                ):
                    return deny()
                state["remaining"].remove(role)
                save(state)
                return
            con.execute("DELETE FROM plans WHERE k=?", (key,))
            if new:
                save({"labels": new, "phase": "ask"})
                return context(ASK)
            if not state:
                return
            if text in {"proofsprout solo", "solo", "allein", "nein", "no"}:
                return context(SOLO)
            if state.get("phase") == "ask" and text in {
                "proofsprout plan",
                "ja, bitte planen",
                "ja bitte planen",
                "please plan",
                "yes, plan first",
            }:
                limit, tokens = budget()
                nonce = secrets.token_hex(3)
                if limit:
                    save(
                        {
                            "phase": "proposed",
                            "nonce": nonce,
                            "limit": limit,
                            "tokens": tokens,
                        }
                    )
                return context(split(state["labels"], limit, tokens, nonce))
            if (
                state.get("phase") == "proposed"
                and text == "proofsprout delegate " + state["nonce"]
                and event.get("turn_id")
            ):
                limit, tokens = budget()
                if limit >= state["limit"] and tokens >= state["tokens"]:
                    roles = ["design", "qa"] if state["limit"] == 2 else ["qa"]
                    save({"remaining": roles, "turn": event["turn_id"]})
                    return permit(state["limit"], state["tokens"])
            if text.startswith("proofsprout "):
                return context(
                    "Approval did not match the current plan. Do not delegate. Ask whether to restart or work solo."
                )
    finally:
        connection.close()


if __name__ == "__main__" and sys.argv[1:] == ["--local"]:
    os.environ["PLUGIN_DATA"] = str(
        Path(os.getenv("CODEX_HOME") or Path.home() / ".codex") / "proofsprout-local"
    )

if __name__ == "__main__" and os.getenv("PROOFSPROUT_PLANNER") == "1":
    event = {}
    try:
        event = json.loads(sys.stdin.buffer.read(131072))
        folder = os.getenv("PLUGIN_DATA")
        result = run(event, folder) if folder else suggest(event, True)
        if result:
            print(json.dumps(result))
    except (ValueError, TypeError, AttributeError, OSError, sqlite3.Error, KeyError):
        if isinstance(event, dict) and tag(event):
            print(json.dumps(deny()))
