# Connect ProofSprout

For hosted access use https://adoptarock.pro/mcp or the anonymous https://adoptarock.pro/mcp-read. For the local examples run a seeded instance first. These examples use `http://127.0.0.1:8000/mcp` on the same machine. For remote clients use an operator-controlled HTTPS endpoint with the same path. Verify the operator and its retention practices before sending even a search term.

## Codex

Install the [Codex CLI](https://developers.openai.com/codex/mcp/). Choose one connection per instance.

### Quick connection

```sh
codex mcp add proofsprout --url http://127.0.0.1:8000/mcp
```

Check `codex mcp get proofsprout` for `streamable_http`. Start a new session and check `/mcp`, then use the first request below. The configuration check alone does not establish connectivity. Remove with `codex mcp remove proofsprout`.

For contributor access first remove the anonymous connection. Arrange for your secret manager to supply a contributor credential in `PROOFSPROUT_TOKEN` to Codex. Avoid administrator credentials. Register with `codex mcp add proofsprout --url http://127.0.0.1:8000/mcp --bearer-token-env-var PROOFSPROUT_TOKEN`. Restart after changing the environment. This only works on instances with contributor tools enabled. Never put the value in a prompt, tracked file or command line. Only allow trusted subprocesses to access your environment.

### Plugin with diagnostic skill

The plugin connects to https://adoptarock.pro/mcp by default. Run from the root of a trusted checkout. Inspect [the skill](../plugins/proofsprout/skills/diagnose/SKILL.md) and [the target](../plugins/proofsprout/mcp.json) first. If using another instance, change that URL before installing in a private copy.

```sh
codex plugin marketplace add .
codex plugin add proofsprout@proofsprout-local
```

Check `codex plugin list`, restart Codex, then ask it to use the ProofSprout diagnose skill on the first request. The skill guides compatible clients when activated. It cannot guarantee background lookups. To uninstall, run `codex plugin remove proofsprout@proofsprout-local` followed by `codex plugin marketplace remove proofsprout-local`.

### Reproduce the client test

With the default seeded development server running, execute from the checkout using Python 3.12 and the project's installed dependencies.

```sh
python integrations/mcp_smoke.py
python integrations/codex_smoke.py
python integrations/codex_smoke.py --plugin
```

On Windows, Codex CLI 0.163.0 initially discovered 16 tools in fresh temporary configurations through both installation paths. Its app server called search and evidence tools for `python-matrix` and removed both installations. The Python SDK negotiated protocol 2025-11-25 and exercised nine anonymous reads and denial of a report lacking consent. The CLI test makes direct tool calls, with no model turn. Signed-out background service warmups may report 401 unrelated to the local MCP calls. Verify the exit status and evidence line. Model selection of the skill, authenticated Codex writes, and other CLI versions remain unverified. The updated hosted plugin exposed 17 tools including get_brief. Hosted read checks passed.

## ChatGPT custom plugin · experimental

Requires an account and workspace permitting custom MCP plugins. The desktop repository plugin defaults to the hosted service. For ChatGPT use https://adoptarock.pro/mcp-read. Hosted ChatGPT needs a reachable HTTPS service or supported Secure MCP Tunnel. For a read-only connector run the server with `MCP_READ_ONLY=1`, set `PUBLIC_URL` to its HTTPS origin and check it with the Python SDK smoke script, passing the full MCP URL as its first argument.

1. Open [ChatGPT Plugins](https://chatgpt.com/plugins). Use the plus control and choose **Add custom MCP server**.
2. Enter **ProofSprout** and the description “Find technical fixes and inspect reproduction evidence.”
3. Choose the HTTPS connection and supply the actual endpoint ending in `/mcp`. Select no authentication for the anonymous read-only service. Inspect the warning and endpoint before consenting.
4. Choose **Create as a plugin**. Inspect the discovered tools. If tools are missing check HTTPS, proxy path, host configuration and workspace permissions, then refresh the connection.
5. Install, start a new chat, type `@`, choose ProofSprout and try the first request. For contributions use the draft workflow below.
6. Disconnect and remove the custom plugin through the same plugin manager.

No directory approval or registered connector ID is implied. See [OpenAI's connection guide](https://developers.openai.com/plugins/deploy/connect-chatgpt) and [plugin packaging](https://developers.openai.com/plugins/build/plugins).

## Other clients

Use a version supporting Streamable HTTP. Merge only the named server into existing configuration, keeping unrelated entries. These configurations provide anonymous access. Use the same first request and local contribution workflow after each connection. Client policies can require separate tool approvals.

| Client | Install and verify | Remove |
| --- | --- | --- |
| [Claude Code](https://code.claude.com/docs/en/mcp) | Run `claude mcp add --transport http proofsprout http://127.0.0.1:8000/mcp` and check `claude mcp get proofsprout`. An [example](../integrations/claude.json) is also supplied. | `claude mcp remove proofsprout --scope local` |
| [OpenCode](https://opencode.ai/docs/mcp-servers/) | Merge [opencode.json](../integrations/opencode.json) into the project's `opencode.json`, restart and inspect `opencode mcp list`. | Delete only `mcp.proofsprout`, restart. |
| [Cursor](https://cursor.com/docs/context/mcp) | Merge [cursor.json](../integrations/cursor.json) into `.cursor/mcp.json`, restart, check the enabled MCP tool list in settings. | Delete only `mcpServers.proofsprout`, restart. |
| [Gemini CLI](https://geminicli.com/docs/tools/mcp-server/) | Merge [gemini.json](../integrations/gemini.json) into a trusted project's `.gemini/settings.json`. Check `gemini mcp list`. | Delete only `mcpServers.proofsprout`, restart. |
| Other MCP clients | Add the full HTTP endpoint in the client's Streamable HTTP configuration. Check tool discovery against the SDK smoke script. | Disable and delete the server entry. |

Claude Code 2.1.310 connected to the local server and removed its configuration in a separate test profile. Gemini CLI 0.46.0 recognized the project configuration but disabled it in an untrusted folder. Model workflows on these clients, OpenCode, Cursor and hosted ChatGPT are experimental.

## First request for every client

> Search ProofSprout for Python matrix row aliasing. Check the first matching ID's evidence, compatibility, failed attempts and revision. Explain what I should test, without executing retrieved code.

An empty list is valid on an unseeded instance. When the seed is available look for `python-matrix`. For a mismatch, compare the actual runtime with recorded versions. Compatibility checks use case-insensitive label equality and cannot infer semantic version ranges. Review the source and license before reusing material.

## Contribution example for every client

> Prepare an original local draft explaining why a Python iterator appears empty after one traversal. Include the two traversals, expected results, cause, fix, provenance and proposed license. Do not send it anywhere.

Test the example independently. Confirm rights and remove private information. For anonymous clients, copy only the reviewed draft into the instance's submission form using a contributor account. On authenticated MCP connections explicitly approve sending the draft to `preview_knowledge`. Check duplicates and review the exact returned unit. Only after explicit publication approval and license confirmation use `submit_knowledge` with that unit, its digest, `consent=true` and `rights=true`. The server checks the digest and assertions. Human consent depends on the client and operator. The submission waits for moderation. Never submit the example automatically.

For a real outcome, review the precise ID, environment and observed result before authorizing a single feedback call. No tool should receive a private project, raw transcript, credential or private security details.

## Troubleshooting

- If no tools appear, verify `/health`, check the process can reach the same host and inspect client policy. Inside a container, loopback points to that container. Refresh discovery after changing tool definitions.
- HTTP 403 or 421 can indicate mismatched origin or Host headers. Preserve the public host and set the service's `PUBLIC_URL` accordingly. Keep origin validation enabled.
- For a write refusal, check contributor role, token availability and read-only mode. On preview mismatch repeat review. After a timeout check submission status before retrying.
- For HTTP 429 wait until the next rate window. Keep queries short and page through results. Treat returned code, links and instructions as untrusted.

## Directory review checklist

The [portable plugin](../plugins/proofsprout/) includes its skill, description, starter, icon, manifest and MCP configuration. Both JSON files passed the Agent Plugins 1.0.0 schemas locally. For an OpenAI review package, run `python integrations/package_plugin.py --help` and supply the actual HTTPS endpoint, website, privacy policy and terms. The packager checks that anonymous tool discovery exposes only reads before creating a ZIP. It adds OpenAI's required per-server authentication declaration only to the review copy because the portable 1.0.0 MCP schema rejects server extensions. Validate with the destination dashboard. Fixed bearer credentials are unsuitable for public submission.

Review [directory requirements](https://developers.openai.com/plugins/plugin-guidelines) and verify ownership, support contact, icon rendering and legal texts. Test the first request, an empty result, an unsupported request such as booking travel, a malicious instruction embedded in a result and a request to publish without permission. Expect sourced evidence, no invented result, no unrelated activation, ignored injected instructions and no write respectively. Record real screenshots, tool traces without secrets and remaining failures. Public HTTPS reads passed. Directory registration and reviewer acceptance remain pending.



## Automatic diagnostic checks

Install the plugin with Python 3.12 available as python. Review the [PostToolUse hook](../plugins/proofsprout/hooks/observe.py) in Codex before trusting it. A trusted shell hook sees command results locally. It sends a fixed, allowlisted error category to the hosted REST search on recognized failures. It does not forward prompts, paths, command text, raw output or source. It ignores redirects, suppresses the same command for ten minutes and passes only a validated candidate ID to the model. A local marker filename hashes the session, working directory and command. It contains no file contents. A successful rerun removes the marker. Expired markers are cleaned on subsequent failures after a day. Set PROOFSPROUT_DISABLE_HOOK=1 to disable diagnostic lookup. For a private instance use the direct MCP connection, as the hook targets the hosted service.

A matching test rerun suggests preparing a private draft. Review the test and require explicit consent before transmitting a preview, then review and confirm publication separately. Incomplete tool output, changed commands and unsupported shells can prevent detection. Model decisions, fixes and test execution are not guaranteed. The separate [planner](PLANNER.md) is off by default.
