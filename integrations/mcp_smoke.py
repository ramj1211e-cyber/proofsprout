"""Check a seeded Streamable HTTP deployment without sending any credentials."""

import asyncio
import sys

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


async def run(url):
    async with (
        httpx.AsyncClient(follow_redirects=True, timeout=12, trust_env=False) as http,
        streamable_http_client(url, http_client=http) as (read, write, _),
        ClientSession(read, write) as session,
    ):
        info = await session.initialize()
        tools = {tool.name: tool for tool in (await session.list_tools()).tools}
        print(info.serverInfo.name, info.protocolVersion, len(tools), "tools")

        async def call(name, **args):
            result = await session.call_tool(name, args)
            if result.isError:
                raise RuntimeError(f"{name} returned a tool error")
            assert result.structuredContent is not None
            print(name, "OK")
            return result.structuredContent

        if set(tools) == {"diagnose"}:
            match = await call("diagnose", q="Python shared matrix rows")
            assert match["id"] == "python-matrix" and match["prompt"]
            unknown = await call("diagnose", q="unrecognized-fault-zzxx")
            assert unknown["state"] == "missing" and not unknown["prompt"]
            return
        await call("get_network_statistics")
        advice = await call("diagnose", q="Python shared matrix rows")
        assert advice["id"] == "python-matrix" and advice["state"] == "match"
        assert "verified" in await call("get_learning_signals")
        hits = await call("search_knowledge", q="python", limit=3)
        key = hits["items"][0]["id"]
        for name in (
            "get_knowledge",
            "get_solution",
            "get_brief",
            "get_evidence",
            "get_failed_attempts",
            "get_related_knowledge",
            "get_alternatives",
        ):
            assert (await call(name, id=key))["id"] == key
        checked = await call("check_compatibility", id=key, language="Python")
        assert "language" in checked["checked"]
        if "report_success" in tools:
            rejected = await session.call_tool(
                "report_success",
                {"id": key, "detail": "unauthorized probe", "consent": False},
            )
            assert rejected.isError
            print("Unapproved report rejected")


if __name__ == "__main__":
    asyncio.run(run(sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000/mcp"))
