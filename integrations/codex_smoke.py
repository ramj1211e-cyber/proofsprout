"""Check Codex CLI's actual MCP transport without credentials, model calls or settings changes."""

import argparse
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path


def run(url: str, plugin: bool):
    cli = shutil.which("codex.cmd" if os.name == "nt" else "codex")
    if not cli:
        raise RuntimeError("Codex CLI required")

    if url != "https://adoptarock.pro/mcp" and not re.fullmatch(
        r"https?://(?:localhost|127\.0\.0\.1):[0-9]{1,5}/mcp", url
    ):
        raise ValueError(
            "Use the public ProofSprout or a local loopback /mcp endpoint without credentials"
        )
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as home:
        env = {
            **os.environ,
            "CODEX_HOME": home,
            "OPENAI_BASE_URL": "http://127.0.0.1:1/v1",
        }
        for key in ["OPENAI_API_KEY", "CODEX_API_KEY", "PROOFSPROUT_TOKEN"]:
            env.pop(key, None)

        def command(*args):
            subprocess.run([cli, *args], check=True, cwd=home, env=env, timeout=60)

        if plugin:
            root = Path(__file__).resolve().parents[1]
            copy = Path(home) / "marketplace"
            for branch in [".agents/plugins", "plugins/proofsprout"]:
                shutil.copytree(root / branch, copy / branch)
            conf = copy / "plugins/proofsprout/mcp.json"
            settings = json.loads(conf.read_text(encoding="utf-8"))
            settings["mcpServers"]["proofsprout"]["url"] = url
            conf.write_text(json.dumps(settings), encoding="utf-8")
            command("plugin", "marketplace", "add", str(copy))
            command("plugin", "add", "proofsprout@proofsprout-local")
        else:
            command("mcp", "add", "proofsprout", "--url", url)
            command("mcp", "get", "proofsprout")
        proc = subprocess.Popen(
            [cli, "app-server"],
            env=env,
            cwd=home,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
            encoding="utf-8",
        )

        def request(n, method, **params):
            data = {"method": method, "params": params}
            if n is not None:
                data["id"] = n
            proc.stdin.write(json.dumps(data) + "\n")
            proc.stdin.flush()
            if n is None:
                return
            for line in proc.stdout:
                event = json.loads(line)
                if event.get("id") == n:
                    if "error" in event:
                        raise RuntimeError(event["error"])
                    return event["result"]
            raise RuntimeError("Codex app server stopped before replying")

        timer = threading.Timer(65, proc.kill)
        timer.start()
        try:
            request(
                1,
                "initialize",
                clientInfo={"name": "proofsprout-test", "version": "0.1.0"},
                capabilities={"experimentalApi": True},
            )
            request(None, "initialized")
            thread = request(
                2,
                "thread/start",
                ephemeral=True,
                approvalPolicy="never",
                sandbox="read-only",
            )["thread"]["id"]
            items = request(3, "mcpServerStatus/list", threadId=thread)["data"]
            print([(s["name"], len(s["tools"])) for s in items])
            server = next(
                s["name"]
                for s in items
                if "search_knowledge" in s["tools"] and "proofsprout" in s["name"]
            )

            def call(n, tool, **args):
                result = request(
                    n,
                    "mcpServer/tool/call",
                    server=server,
                    threadId=thread,
                    tool=tool,
                    arguments=args,
                )
                if result.get("isError"):
                    raise RuntimeError(result["content"])
                return result.get("structuredContent") or json.loads(
                    result["content"][0]["text"]
                )

            hits = call(4, "search_knowledge", q="python", limit=3)
            key = hits["items"][0]["id"]
            evidence = call(5, "get_evidence", id=key)
            assert evidence["id"] == key and evidence["test"]
            print("Codex retrieved evidence for", key, evidence["status"])
        finally:
            timer.cancel()
            proc.stdin.close()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        if plugin:
            command("plugin", "remove", "proofsprout@proofsprout-local")
            command("plugin", "marketplace", "remove", "proofsprout-local")
        else:
            command("mcp", "remove", "proofsprout")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8000/mcp")
    parser.add_argument(
        "--plugin",
        action="store_true",
        help="Use bundled marketplace and its configured URL",
    )
    options = parser.parse_args()
    run(options.url, options.plugin)
