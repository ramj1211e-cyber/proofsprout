import json
from pathlib import Path

import pytest

from integrations import ask


def test_brief(monkeypatch):
    item = json.loads(Path("knowledge/seed.json").read_text(encoding="utf8"))[0]
    item.update(stale=False, status="TEST_VERIFIED", revision=1)
    assert "python-matrix?revision=1" in ask.compact(item)
    with pytest.raises(ValueError):
        ask.compact(dict(item, stale=True))
    with pytest.raises(ValueError):
        ask.compact(dict(item, status="UNVERIFIED"))
    with pytest.raises(ValueError):
        ask.choose("private@example.com")
    monkeypatch.setattr(ask, "request", lambda url: {"items": []})
    with pytest.raises(ValueError):
        ask.choose("unknown topic")
