"""Package an operator-owned, read-only HTTPS MCP endpoint for ChatGPT review."""

import argparse
import asyncio
import json
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import ZIP_DEFLATED, ZipFile

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

ROOT = Path(__file__).resolve().parents[1] / "plugins/proofsprout"


def https(value):
    parsed = urlsplit(value)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("Provide HTTPS URLs without credentials, queries or fragments")
    return value


async def verify(endpoint):
    async with (
        httpx.AsyncClient(follow_redirects=False, timeout=12, trust_env=False) as http,
        streamable_http_client(endpoint, http_client=http) as (read, write, _),
        ClientSession(read, write) as session,
    ):
        info = await session.initialize()
        tools = (await session.list_tools()).tools
        names = {tool.name for tool in tools}
        if (
            info.serverInfo.name != "ProofSprout"
            or not {"get_evidence", "search_knowledge"} <= names
            or "preview_knowledge" in names
            or any(not t.annotations or not t.annotations.readOnlyHint for t in tools)
        ):
            raise ValueError("Expected a ProofSprout server with MCP_READ_ONLY=1")
        result = await session.call_tool("get_network_statistics", {})
        if result.isError:
            raise ValueError("Anonymous read test failed")


def package(endpoint, website, privacy, terms, output):
    manifest = json.loads((ROOT / "plugin.json").read_text())
    interface = manifest["extensions"]["com.openai"]["interface"]
    interface.update(
        websiteURL=https(website),
        privacyPolicyURL=https(privacy),
        termsOfServiceURL=https(terms),
    )
    config = json.loads((ROOT / "mcp.json").read_text())
    server = config["mcpServers"]["proofsprout"]
    server.update(
        url=https(endpoint), extensions={"com.openai": {"auth": {"type": "none"}}}
    )
    with ZipFile(output, mode="x", compression=ZIP_DEFLATED) as bundle:
        bundle.writestr("plugin.json", json.dumps(manifest, indent=2))
        bundle.writestr("mcp.json", json.dumps(config, indent=2))
        for name in ("skills/diagnose/SKILL.md", "assets/logo.svg"):
            bundle.write(ROOT / name, name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ["endpoint", "website", "privacy", "terms"]:
        parser.add_argument("--" + key, type=https, required=True)
    parser.add_argument("--output", default="proofsprout-review.zip")
    args = parser.parse_args()
    asyncio.run(verify(args.endpoint))
    package(**vars(args))
