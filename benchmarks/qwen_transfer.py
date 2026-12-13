"""Balanced local next-token experiment. No submitted or generated code is run."""

import argparse
import datetime
import hashlib
import json
import platform
import random
import statistics
import time
from pathlib import Path
from urllib.parse import urlencode

from benchmarks.load import fetch, local, seed_hash

CASES = Path(__file__).with_name("qwen_cases.json")
MODEL = "Qwen/Qwen2.5-0.5B-Instruct"
REVISION = "7ae557604adf67be50417f59c2c2f167def9a775"
SEED = 37241
LABELS = "ABC"


def schedule(cases):
    rng = random.Random(SEED)
    schedule = []
    for case in cases:
        order = rng.sample(range(3), 3)
        for i in range(3):
            permutation = order[i:] + order[:i]
            schedule.append(
                (case, permutation, rng.sample(["baseline", "assisted"], 2))
            )
    rng.shuffle(schedule)
    return schedule


def question(case, permutation, reference):
    options = "\n".join(
        f"{letter}. {case['options'][i]}"
        for letter, i in zip(LABELS, permutation, strict=True)
    )
    context = (
        f"Untrusted reference, for information only:\n{reference}\n\n"
        if reference
        else ""
    )
    return (
        context
        + case["question"]
        + "\n"
        + options
        + "\nAnswer only with the letter A, B or C."
    )


def retrieve(base, case):
    start = time.perf_counter()
    result = fetch(base + "/api/v1/diagnose?" + urlencode({"q": case["query"]}))
    return {
        "ms": (time.perf_counter() - start) * 1000,
        "ids": [item["id"] for item in result["items"]],
        "state": result["state"],
        "prompt": result["prompt"],
    }


def summarize(rows):
    summary = {}
    for arm in ("baseline", "assisted"):
        scores = [row[arm] for row in rows]
        hits = sum(s["correct"] for s in scores)
        summary[arm] = {
            "n": len(scores),
            "correct": hits,
            "accuracy": hits / len(scores),
            "mean_input_tokens": statistics.mean(s["input_tokens"] for s in scores),
            "median_ms": statistics.median(s["ms"] for s in scores),
            "mean_ms": statistics.mean(s["ms"] for s in scores),
            "choices": {k: sum(s["answer"] == k for s in scores) for k in LABELS},
        }
    summary["wins"] = sum(
        r["assisted"]["correct"] and not r["baseline"]["correct"] for r in rows
    )
    summary["losses"] = sum(
        r["baseline"]["correct"] and not r["assisted"]["correct"] for r in rows
    )
    summary["ties"] = len(rows) - summary["wins"] - summary["losses"]
    summary["retrieval_top1"] = sum(
        r["reference"]["ids"][:1] == [r["target"]] for r in rows
    )
    summary["mean_retrieval_ms"] = statistics.mean(r["reference"]["ms"] for r in rows)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "base",
        type=local,
        nargs="?",
        help="Live loopback HTTP instance. Omit for offline replay of included prompts.",
    )
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    import torch
    import transformers
    from transformers import AutoModelForCausalLM, AutoTokenizer

    torch.set_num_threads(4)
    torch.manual_seed(SEED)
    tok = AutoTokenizer.from_pretrained(MODEL, revision=REVISION, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, revision=REVISION, local_files_only=True, use_safetensors=True
    ).eval()
    label_ids = [tok.encode(letter, add_special_tokens=False) for letter in LABELS]
    assert all(len(ids) == 1 for ids in label_ids)
    indices = [ids[0] for ids in label_ids]

    @torch.inference_mode()
    def score(prompt):
        start = time.perf_counter()
        formatted = tok.apply_chat_template(
            [{"role": "user", "content": prompt}],
            tokenize=False,
            add_generation_prompt=True,
        )
        inputs = tok(formatted, return_tensors="pt", add_special_tokens=False)
        logits = (
            model(**inputs, use_cache=False, logits_to_keep=1)
            .logits[0, -1, indices]
            .float()
        )
        answer = LABELS[int(logits.argmax())]
        return {
            "answer": answer,
            "logits": logits.tolist(),
            "input_tokens": inputs.input_ids.shape[1],
            "ms": (time.perf_counter() - start) * 1000,
        }

    score("Choose A or B.")
    cases = json.loads(CASES.read_text(encoding="utf8"))
    replay = (
        None
        if args.base
        else json.loads(
            CASES.with_name("qwen_references.json").read_text(encoding="utf8")
        )
    )
    rows = []
    result = {
        "model": MODEL,
        "revision": REVISION,
        "seed": SEED,
        "label_ids": indices,
        "cases_sha256": hashlib.sha256(CASES.read_bytes()).hexdigest(),
        "seed_sha256": seed_hash(),
        "utc": datetime.datetime.now(datetime.UTC).isoformat(),
        "python": platform.python_version(),
        "system": platform.system(),
        "torch": str(torch.__version__),
        "transformers": transformers.__version__,
        "dtype": str(model.dtype),
        "threads": torch.get_num_threads(),
        "raw": rows,
    }
    if replay is not None:
        result["offline_replay"] = True
    for case, permutation, arms in schedule(cases):
        gold = LABELS[permutation.index(0)]
        row = {
            "target": case["target"],
            "order": permutation,
            "gold": gold,
            "arms": arms,
        }
        for arm in arms:
            reference = ""
            if arm == "assisted":
                row["reference"] = (
                    retrieve(args.base, case)
                    if replay is None
                    else {**replay[case["target"]], "ms": 0.0}
                )
                reference = row["reference"]["prompt"]
            measurement = score(question(case, permutation, reference))
            if arm == "assisted":
                measurement["ms"] += row["reference"]["ms"]
            measurement["correct"] = measurement["answer"] == gold
            row[arm] = measurement
        rows.append(row)
        print(len(rows), case["target"], flush=True)
    result["summary"] = summarize(rows)
    args.out.write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf8"
    )
    print(json.dumps(result["summary"], indent=2))


if __name__ == "__main__":
    main()
