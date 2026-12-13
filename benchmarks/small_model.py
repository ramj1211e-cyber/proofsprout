"""Offline diagnostic on an in-corpus case. Supply an existing local model path."""

import argparse
import json
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from integrations.ask import compact

question = "In Python, grid=[[0]*2]*3. Why does changing grid[0][1] change every row? Show the corrected line and a simple test."


def run(model_path, snapshot):
    r = json.loads(Path(snapshot).read_text(encoding="utf-8"))
    assert r["id"] == "python-matrix" and r["revision"] == 1
    example = (
        "Use the tested example below exactly. Give the cause, then the code and the check.\nCause: "
        + r["cause"]
        + "\nCorrect line: "
        + r["code"]
        + "\nTest: "
        + r["test"]
        + "\nExpected: "
        + r["expected"]
    )
    torch.set_num_threads(4)
    tok = AutoTokenizer.from_pretrained(model_path, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(model_path, local_files_only=True)
    for context in ["", compact(r), example]:
        prompt = tok.apply_chat_template(
            [{"role": "user", "content": context + "\n" + question}],
            tokenize=False,
            add_generation_prompt=True,
        )
        args = tok(prompt, return_tensors="pt")
        result = model.generate(**args, max_new_tokens=175, do_sample=False)
        print(
            tok.decode(result[0][len(args["input_ids"][0]) :], skip_special_tokens=True)
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model_path")
    parser.add_argument("snapshot")
    args = parser.parse_args()
    run(args.model_path, args.snapshot)
