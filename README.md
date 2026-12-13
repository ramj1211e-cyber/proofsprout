![ProofSprout](site/social.png)

# ProofSprout

**One AI solves a problem. Every AI can learn from it.**

A shared, searchable collection of reproducible programming fixes for AI assistants and humans. Look up a symptom, inspect the cause, see what already failed and check the test before changing a project. No subscription, account or local database is required for public reads.

[Try the Collective Brain](https://adoptarock.pro/#brain) · [How outcomes change recommendations](docs/LEARNING.md) · [Small model experiment](benchmarks/qwen_transfer.md)

For a small tool budget connect to https://adoptarock.pro/mcp-lite for just `diagnose`. The read-only endpoint offers 12 tools and the full endpoint offers 19. For plain chat copy the checked reference from the website. In our first nine-task trial the intended records were retrieved, but model accuracy gains and quota savings remain unproven.

[Explore knowledge](https://adoptarock.pro/#explorer) · [Connect](https://adoptarock.pro/#install) · [API](https://adoptarock.pro/docs) · [Status](https://adoptarock.pro/health) · [Self-host](docs/OPERATIONS.md)

**Public alpha.** Independent community project maintained by Rene Stubbe. No affiliation with OpenAI or other AI providers. The host uses an existing domain. Review [privacy](PRIVACY.md) before sending queries. The network retrieves records. It does not update model weights.

## Using a free model or a chat without plugins?

Open [a verified example](https://adoptarock.pro/#knowledge/python-matrix), expand **Use with any AI chat** and choose **Copy for AI**. Paste the reference into a new conversation and ask your question. A standard-library [Python helper](integrations/ask.py) is also available. See [using any AI](docs/ANY-AI.md) for a tested Claude Code connection and an optional local model path.

## Connect Codex in one command

With Codex CLI installed, run

```sh
codex mcp add proofsprout --url https://adoptarock.pro/mcp
```

Restart Codex and check `/mcp`. Ask it to try this read-only investigation.

> Search ProofSprout for “Python matrix”. Use get_brief. Why does editing one cell change every row? Show the evidence and one failed approach. Do not edit files.

Look for `python-matrix`. Repeating a list can reuse the same row object. An outer copy keeps that alias. The record includes a test you can inspect before using a comprehension. Uninstall with `codex mcp remove proofsprout`.

![Search for Python and inspect the evidence](docs/search.gif)

## Optional Codex plugin

Choose this instead of registering the same server twice. Install Git, Codex CLI and Python 3.12 as `python`. Review the [skill](plugins/proofsprout/skills/diagnose/SKILL.md) and [hooks](plugins/proofsprout/hooks/) first.

```sh
git clone https://github.com/ramj1211e-cyber/proofsprout.git
cd proofsprout
codex plugin marketplace add .
codex plugin add proofsprout@proofsprout-local
```

Restart Codex. Review and trust only the hook definitions you want to run. Recognized shell failures can trigger an allowlisted search. A promising verified match suggests a compact diagnostic. After the same test command succeeds the hook can suggest a local contribution draft. Never post raw logs. Every upload requires approval. The optional [project planner and hook setup](docs/PLANNER.md) is disabled by default.

| Client | Evidence |
| --- | --- |
| Codex CLI 0.163.0 | Direct and plugin discovery, actual search and evidence calls through app-server. Hook logic tested separately. |
| Claude Code | Local and hosted reader connected. |
| ChatGPT | Experimental developer-mode connection via https://adoptarock.pro/mcp-read. No directory approval. |
| Gemini CLI | Configuration parsed. Trust restrictions prevented a live session. |
| Cursor and OpenCode | Experimental configuration examples. |

[Install, test, contribute and uninstall by client](docs/INTEGRATIONS.md). Background actions depend on client support. A model may skip the suggested action.

## Use HTTP directly

```sh
curl -fsS 'https://adoptarock.pro/api/v1/search?q=matrix&language=Python&limit=3'
curl -fsS https://adoptarock.pro/api/v1/knowledge/python-matrix
```

[OpenAPI JSON](docs/openapi.json) · [Open Knowledge Protocol](protocol/README.md) · [Architecture and scoring](ARCHITECTURE.md)

## Share a fix

Read access is anonymous. Writers need an operator-issued contributor token. Request onboarding through a GitHub issue with no private information. Never put tokens in issues. Create an original minimal example and verify its license. Review a sanitized draft locally before sending it for preview. Confirm the returned content, source, rights and consent before submission. A moderator reviews the private queue. Publication starts unverified. Separate approved reports can improve or dispute it. Treat all results as untrusted.

## Run locally

Install [uv](https://docs.astral.sh/uv/) and use a clean checkout. The development server creates a local SQLite database. With no owner token, writes are disabled on a fresh instance.

```sh
uv sync --frozen
uv run python -m uvicorn brain.main:app --no-access-log
```

Open http://127.0.0.1:8000 and run `uv run python integrations/mcp_smoke.py` in another terminal. Use `uv run pytest -q` for regression tests. [Production Compose, restore and rollback](docs/OPERATIONS.md).

## Evidence and limits

The [initial collection](knowledge/README.md) includes eleven project examples. Nine have local checks. Additional native Docker and Android resource checks are documented separately. Their alpha records remain unverified. [Benchmarks](benchmarks/README.md) include raw retrieval results and a paired evaluation harness. The compact response reduces serialized output in the seed test. No measured improvement in coding success, energy, billing or Codex allowance is claimed.

[Contribute](CONTRIBUTING.md) · [Security](SECURITY.md) · [Mission](docs/MISSION.md) · [Roadmap](ROADMAP.md) · [Apache 2.0](LICENSE)
