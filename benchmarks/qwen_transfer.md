# Does retrieved advice help a small model choose a fix?

## Results on 13 December 2026

**This experiment gives no reliable evidence of better fixes.** Both scores fell below the expected accuracy of uniform guessing. The model was sensitive to option position. It chose A in 24 of 27 baseline prompts and never chose B with retrieval. Neither condition answered any question correctly across all three rotations. Despite consistent retrieval, supplying the references more than doubled input length and median scoring time.

The model selected the correct answer **6/27 times without a reference** (22.2%) and **7/27 with a reference** (25.9%). Across matched option orders there were 6 improvements, 5 regressions and 16 unchanged scores. Across distinct questions, 3 improved, 2 declined and 4 tied. All nine queries returned the intended record first in each rotation with state `match`.

| Per forward pass | Baseline | With ProofSprout |
|---|---:|---:|
| Mean input tokens | 106.6 | 290.2 |
| Median elapsed seconds | 2.71 | 5.61 |
| A / B / C selections | 24 / 3 / 0 | 13 / 0 / 14 |

Mean lookup time was 40.0 ms. The local run used Qwen2.5-0.5B-Instruct, Windows, four CPU threads on a Xeon E5-1607 v2, PyTorch 2.15.0+cpu and Transformers 4.57.6. This small test does not estimate savings, coding-agent success or real-world effect size. One out of three is the expected score of a uniform guess.

### Correct selections by question, out of three rotations

| Topic | Baseline | Assisted | Why the distractors fail |
|---|---:|---:|---|
| python-matrix | 1 | 1 | Copying the list still shares the dictionary at every position. |
| javascript-sort | 1 | 1 | Calling sort directly mutates the input. Lexical order mishandles 2 and 11. |
| node-file-url | 0 | 1 | A decoded pathname can still carry an extra slash before a Windows drive. |
| react-zero | 1 | 1 | At zero both distractors render the number 0. |
| postgres-null | 1 | 1 | The pair NULL and 0 defeats both ordinary inequality and substitution of zero. |
| typescript-index | 1 | 0 | A blank string is valid. A type assertion does not supply a default at runtime. |
| git-index | 1 | 0 | Ordinary removal deletes the local file. Unstaging leaves it tracked. |
| fastapi-order | 0 | 1 | The dynamic matcher can capture latest and fail validation before dispatch. |
| linux-crlf | 0 | 1 | The carriage return becomes part of the requested interpreter path. |

## Protocol

We wrote [nine transfer questions](qwen_cases.json) after the initial knowledge units were frozen, one per locally tested topic. They change the data, operation or setting. Neither the question nor its full correct choice occurs verbatim in the seed. The test deliberately samples known topics and uses human-supplied public search terms. An unrelated corpus and independently authored questions would be needed to estimate performance on unfamiliar projects.

The first choice in each case file is the answer key. The [driver](qwen_transfer.py) shuffles choices then rotates them twice, so each option appears once in every position. It randomizes pair order and which condition runs first using seed 37241. The two conditions within a pair share the question, choice labels and instructions. They have separate chat contexts. There are nine questions and 27 paired readings. Reordered questions are repeated measurements.

* The baseline receives the question and options.
* The assisted condition prepends the exact prompt returned by a live local GET request to `/api/v1/diagnose`, with a short warning to treat it as untrusted. Only the case's topic query reaches retrieval. No target ID, option or answer key is sent to search. No result is replaced by the intended unit if retrieval misses.
* We take one forward pass per condition and select the largest next-token logit among the single-token labels A, B and C. Logits are in that order. Ties resolve to the first label. No sampling, retry, code execution or grading by another model occurs. This measures forced-choice recognition. It does not evaluate whether the model could generate or validate a patch.
* We record prompt tokens using the model tokenizer, including the chat template. No response tokens are generated. Elapsed time covers prompt formatting, tokenization and scoring, plus the local HTTP call and parsing for assisted prompts. One unrelated warmup precedes scoring. Timing excludes startup, model loading and external tools. The machine was shared and cache state was uncontrolled.

[Raw rows](qwen_results.json) include logits, label order, timings and retrieved content. The [reference snapshot](qwen_references.json) was captured independently while the experiment ran. Tests compare all actual prompts, states and returned IDs to that snapshot. Its own lookup timings do not enter the live totals. Identical retrieved material across rotations does not prove that the model used it. Direct overlap with an API name or technique in the correct answer is intentional. We cannot exclude pretraining contamination, and future evaluation must account for the public availability of these tasks.

## Reproduce

Use the [pinned model snapshot](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/tree/7ae557604adf67be50417f59c2c2f167def9a775) already present in the Hugging Face cache. Model weights are not bundled. The driver requires local safetensors and tokenizer files. Run from the repository root with Python 3.12 and the listed packages in the uv cache. The model environment is separate from the server.

```sh
uv run --offline --no-project --python 3.12 --with 'torch>=2.6' --with 'transformers>=4.51,<5' python -X utf8 -m benchmarks.qwen_transfer --out replay.json
```

This replays the saved references offline. Replay assigns zero retrieval time. For a live run, start a disposable local instance with the eleven original units and no new feedback, then pass its HTTP origin, for example `http://127.0.0.1:8011`, before `--out`. A changed retrieval implementation or different library build can change the results. Use the versions and snapshot hashes recorded in the raw report. The seed hash covers the source file on disk. It is not a database checksum.

Run `uv run pytest -q tests/test_qwen_transfer.py` to check assignment balance, held-out text, references, logits and scores without any model dependencies.
