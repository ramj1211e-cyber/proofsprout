# Optional web project planner

The planner is off by default. It runs only inside Codex clients that support trusted plugin command hooks. The direct MCP connection and ChatGPT package have no prompt hook.

Install the main plugin, review [the filter](../plugins/proofsprout/hooks/planner.py) and review the command hook in Codex. Start a new CLI process with the environment variable below. In PowerShell, set `$env:PROOFSPROUT_PLANNER="1"` and start `codex`. In a POSIX shell run `PROOFSPROUT_PLANNER=1 codex`. To disable it, unset the variable and restart. In PowerShell use `Remove-Item Env:PROOFSPROUT_PLANNER`.

Try “Erstelle eine Webseite für ein Café”. The local UserPromptSubmit hook matches a limited set of German and English phrases and adds a fixed instruction to Codex. The planner makes no network requests and saves no prompts. Codex still handles the original request in the usual way. Negations, small edits and unrelated prompts normally pass through. Pattern matching can miss intent.

1. Choose solo work or request a plan. The planning step uses the current agent.
2. Review a proposed split, dependencies, expected tests and token trade-off. Prefer solo for coupled or small work.
3. Explicitly approve the proposed delegation, for example “Use the two proposed Codex subagents for this task”. The main agent assigns a bounded read-only design review and a separate test review, owns edits, waits and checks the result. Never infer approval from a request for a plan.

This is model guidance, not an authorization boundary or a native confirmation dialog. The hook cannot directly launch agents. Codex controls delegation and may lack subagent support or permissions. Do not treat a proposed role as a running agent. Check client activity. Local tests exercise the trigger and opt-out, not a billed model turn. See [hooks](https://developers.openai.com/codex/hooks/) and [subagents](https://developers.openai.com/codex/subagents/).
