import json
from pathlib import Path

import pytest

from benchmarks import load, paired


def test_retrieval_scoring():
    rows = [
        {"ms": 10, "rank": 2, "status": 200},
        {"ms": 15, "rank": 1, "status": 200},
        {"ms": 3, "rank": None, "status": 429},
    ]
    report = load.summary(rows)
    assert report["errors"] == 1
    assert report["median_ms"] == 12.5
    assert report["p95_ms"] == 15
    assert report["hit_at_5"] == pytest.approx(2 / 3)
    assert report["mrr_at_5"] == 0.5


@pytest.mark.parametrize(
    "url", ["http://example.org", "http://localhost@evil.example", "file:///tmp"]
)
def test_loopback_only(url):
    with pytest.raises(ValueError):
        load.local(url)


def test_questions_not_in_index():
    seed = (Path(__file__).parents[1] / "knowledge/seed.json").read_text("utf8")
    ids = {row["id"] for row in json.loads(seed)}
    for target, _, question, options in paired.TASKS:
        assert target in ids
        assert question not in seed
        assert options[0] not in seed


def test_paired_protocol(monkeypatch):
    task = paired.TASKS[0]
    requests = []

    def fetch(url, payload=None):
        if payload is None:
            return {"id": task[0], "solution": "local fixture", "code": ""}
        requests.append(json.loads(payload["prompt"].split("\n", 1)[1]))
        return {
            "response": json.dumps({"answer": "C", "used": [task[0]]}),
            "prompt_eval_count": 10,
            "eval_count": 5,
        }

    monkeypatch.setattr(paired, "search", lambda *_: [task[0]])
    monkeypatch.setattr(paired, "fetch", fetch)
    rows = [
        paired.solve("", "", "fixture", task, [1, 2, 0], flag, 4, 1)
        for flag in (False, True)
    ]
    assert requests[0]["options"] == requests[1]["options"]
    assert requests[0]["references"] == []
    assert requests[1]["references"][0]["id"] == task[0]
    assert all(r["success"] for r in rows)
    assert paired.aggregate(rows)["cited_cases"] == 1
    assert paired.aggregate(rows)["total_tokens"] == 30
