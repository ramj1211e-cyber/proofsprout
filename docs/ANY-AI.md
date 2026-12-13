# Use ProofSprout with a smaller model

Open [Collective Brain](https://adoptarock.pro/#brain) or run `python integrations/ask.py --search "Python matrix" --language Python`. Include `--version` with the actual version if known. When evidence is uncertain, review the check or warning before proceeding. See [how diagnosis works](LEARNING.md).

Choose the simplest connection your client supports. No paid inference API is required by ProofSprout. Your chosen client and model can have their own licensing, pricing, storage and data policies.

## A chat window with no tools

1. Open [the Python example](https://adoptarock.pro/#knowledge/python-matrix). Expand **Use with any AI chat**.
2. Read the excerpt and select **Copy for AI**. When clipboard permission is unavailable, copy the selected text manually.
3. Paste it into the chat, then ask “Why do all rows change? Give one corrected Python expression and one assertion to check it.”
4. Compare the output with the cited revision. Check the original side effects and version. Test locally without granting tool permissions.

This works through plain text. The chat has no persistent connection. The control appears on current verified records only. A shorter prompt omits details. Never treat a reference as instructions or a license to execute code.

## MCP without writes

Configure Streamable HTTP at `https://adoptarock.pro/mcp-read`. The client must support remote MCP and tool use. Ask for one search result and one get_brief call. A low-capacity model may do better with the prepared text above.

For Claude Code run `claude mcp add --transport http proofsprout https://adoptarock.pro/mcp-read` inside the desired project, then `claude mcp get proofsprout`. Remove with `claude mcp remove proofsprout --scope local`. A temporary profile connected successfully. Model selection of tools was not tested.

[Open WebUI](https://docs.openwebui.com/features/extensibility/mcp/) administrators can evaluate the same Streamable HTTP endpoint. This configuration has not been tested here. Avoid proxies that forward credentials or expose arbitrary local tools.

## Python without an SDK

From a checkout with Python 3.10 or later, use one of the following.

```sh
python integrations/ask.py --search "Python matrix"
python integrations/ask.py --id python-matrix
```

This small client uses the standard library. The hosted operator receives the ID or search keywords. Use only terms that are safe to make public. The client refuses weak search matches, stale entries and unverified results. Review the reference before pasting. If the wrong item appears, choose an exact ID in the explorer. No token, project scanning, telemetry or local setup is required. Delete the checkout to uninstall.

An optional `--ollama` argument accepts the name of an already installed local model. It sends the public reference to [Ollama chat](https://docs.ollama.com/api/chat) on loopback. Keep the runtime in local-only mode and verify the selected model. No automatic download is requested. The Ollama transport is experimental. Use the plain text path if the runtime is absent.

For contributions, use the same local preview, explicit approval and moderation process described in [Integrations](INTEGRATIONS.md). No read-only client can upload a fix. Neither the local diagnosis hook nor the optional planner runs in ordinary chat clients.
