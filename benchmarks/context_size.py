"""Measure serialized MCP structured results only. Never infer account savings."""

import asyncio
import json
import sys

import httpx
import tiktoken
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


async def run(url):
    encoding = tiktoken.get_encoding("o200k_base")

    def count(value):
        return len(
            encoding.encode_ordinary(
                json.dumps(value, ensure_ascii=False, separators=(",", ":"))
            )
        )

    rows = []
    async with (
        httpx.AsyncClient(timeout=15) as http,
        streamable_http_client(url, http_client=http) as (read, write, _),
        ClientSession(read, write) as session,
    ):
        await session.initialize()

        async def call(tool, **params):
            result = await session.call_tool(tool, params)
            assert not result.isError, tool
            return result.structuredContent

        from pathlib import Path

        seeds = json.loads(
            (Path(__file__).resolve().parents[1] / "knowledge/seed.json").read_text(
                encoding="utf8"
            )
        )
        for key in [x["id"] for x in seeds]:
            brief = await call("get_brief", id=key)
            full = await call("get_knowledge", id=key)
            assert full["revision"] == brief["revision"]
            rows.append(
                dict(
                    id=key,
                    revision=brief["revision"],
                    brief=count(brief),
                    full=count(full),
                    truncated=brief["truncated"],
                )
            )
    print(
        json.dumps(
            {
                "encoding": "o200k_base",
                "scope": "Structured result only, excludes tool definitions, message framing, prompts and model output",
                "rows": rows,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    asyncio.run(run(sys.argv[1]))
