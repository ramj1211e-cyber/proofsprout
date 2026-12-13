import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from brain import mcp_server as adapter


@pytest.mark.asyncio
async def test_mcp_contract():
    tools = {tool.name: tool for tool in await adapter.mcp.list_tools()}
    expected = {
        "get_solution",
        "search_knowledge",
        "get_knowledge",
        "get_evidence",
        "get_network_statistics",
        "get_brief",
        "diagnose",
        "get_learning_signals",
        "get_failed_attempts",
        "get_alternatives",
        "get_related_knowledge",
        "check_compatibility",
    }
    assert tools.keys() >= expected
    for name, tool in tools.items():
        assert tool.outputSchema and tool.annotations
        Draft202012Validator.check_schema(tool.inputSchema)
        Draft202012Validator.check_schema(tool.outputSchema)
        assert tool.annotations.readOnlyHint == (
            name in expected | {"preview_knowledge"}
        )
        if not tool.annotations.readOnlyHint:
            assert "consent" in tool.inputSchema["required"]
    validator = Draft202012Validator(tools["get_solution"].inputSchema)
    assert not validator.is_valid({"id": "../admin"})
    assert validator.is_valid({"id": "python_example-3"})


@pytest.mark.asyncio
async def test_no_anonymous_write():
    with pytest.raises(ValueError, match="token"):
        await adapter._api("feedback", body={})


@pytest.mark.asyncio
async def test_matching_labels_do_not_override_stale_status(monkeypatch):
    async def get_record(id):
        return {
            "id": id,
            "version": "3.12",
            "language": "Python",
            "framework": "",
            "os": "Linux",
            "dependencies": [],
            "status": "DISPUTED",
            "revision": 2,
            "trust": 10,
            "stale": True,
        }

    monkeypatch.setattr(adapter, "_get", get_record)
    result = await adapter.check_compatibility(
        "issue", language="python", framework="Flask", version="3.10"
    )
    assert result.checked == {
        "language": "match",
        "framework": "unknown",
        "version": "different",
    }
    assert result.stale and result.status == "DISPUTED"


def test_plugin_files():
    root = Path(__file__).resolve().parents[1]
    catalog = json.loads((root / ".agents/plugins/marketplace.json").read_text())
    entry = catalog["plugins"][0]
    package = root / entry["source"]["path"]
    manifest = json.loads((package / "plugin.json").read_text())
    assert manifest["name"] == entry["name"]
    assert (
        package / manifest["extensions"]["com.openai"]["interface"]["logo"]
    ).is_file()
    assert (package / "skills/diagnose/SKILL.md").is_file()
    assert (
        json.loads((package / "mcp.json").read_text())["mcpServers"][entry["name"]][
            "type"
        ]
        == "streamable-http"
    )
    for p in (root / "integrations").glob("*.json"):
        json.loads(p.read_text())


@pytest.mark.asyncio
async def test_one_tool_for_small_models():
    tools = await adapter.lite.list_tools()
    assert [t.name for t in tools] == ["diagnose"] and tools[0].annotations.readOnlyHint
    assert all(t.annotations.readOnlyHint for t in await adapter.reader.list_tools())


@pytest.mark.asyncio
async def test_lite_never_returns_unconfirmed_fixes(monkeypatch):
    async def api(*args, **kwargs):
        return {
            "state": "conflict",
            "items": [
                {
                    "id": "a",
                    "revision": 1,
                    "solution": "sensitive test value",
                    "avoid": ["old"],
                }
            ],
            "prompt": "",
            "warnings": ["disagreement"],
            "check": "compare",
        }

    monkeypatch.setattr(adapter, "_api", api)
    result = await adapter.diagnose("Python matrix")
    assert (
        result.check == "compare"
        and result.prompt == ""
        and "sensitive" not in result.model_dump_json()
    )
