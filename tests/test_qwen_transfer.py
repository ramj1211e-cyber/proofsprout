"""Pure protocol and artifact checks. Model downloads are never required."""

import hashlib
import json
from pathlib import Path

from benchmarks import qwen_transfer as run


def test_transfer_questions_are_held_out():
    units = json.loads(
        (Path(__file__).parents[1] / "knowledge/seed.json").read_text("utf8")
    )
    corpus = json.dumps(units)
    cases = json.loads(run.CASES.read_text("utf8"))
    assert len({c["target"] for c in cases}) == len(cases) == 9
    for case in cases:
        assert case["question"] not in corpus
        assert case["options"][0] not in corpus
        assert case["target"] in {u["id"] for u in units}
        assert len(set(case["options"])) == len(run.LABELS)


def test_balance_and_assignment():
    cases = json.loads(run.CASES.read_text("utf8"))
    schedule = run.schedule(cases)
    assert len(schedule) == len(cases) * 3
    for case in cases:
        perms = [order for item, order, _ in schedule if item == case]
        assert all(sorted(column) == [0, 1, 2] for column in zip(*perms, strict=True))
    for case, order, arms in schedule:
        assert sorted(arms) == ["assisted", "baseline"]
        baseline = run.question(case, order, "")
        assert run.question(case, order, "context").endswith(baseline)
        assert case["target"] not in baseline
        assert all(
            f"{label}. {case['options'][i]}" in baseline
            for label, i in zip(run.LABELS, order, strict=True)
        )


def test_recorded_logits_and_summary():
    report = json.loads(run.CASES.with_name("qwen_results.json").read_text("utf8"))
    assert (
        report["cases_sha256"]
        == hashlib.sha256(run.CASES.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    )
    cases = json.loads(run.CASES.read_text("utf8"))
    frozen = json.loads(run.CASES.with_name("qwen_references.json").read_text("utf8"))
    for row, (case, order, arms) in zip(
        report["raw"], run.schedule(cases), strict=True
    ):
        for field in ("prompt", "state", "ids"):
            assert row["reference"][field] == frozen[case["target"]][field]
        assert (row["target"], row["order"], row["arms"]) == (
            case["target"],
            order,
            arms,
        )
        assert row["gold"] == run.LABELS[order.index(0)]
        for arm in arms:
            rec = row[arm]
            assert rec["answer"] == run.LABELS[rec["logits"].index(max(rec["logits"]))]
            assert rec["correct"] == (rec["answer"] == row["gold"])
            assert rec["ms"] > 0 and rec["input_tokens"] > 0
    assert run.summarize(report["raw"]) == report["summary"]
