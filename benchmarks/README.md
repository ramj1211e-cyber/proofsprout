# Evaluation protocol

See the [Qwen paired trial](qwen_transfer.md) for a separate offline model experiment, frozen references, results and limitations.

Use Python 3.12+ from the repository root. Start a **local, disposable** instance with only the original seed records and no other traffic. Ensure that the seed file hash matches the import. The harness hashes the local file, not database state. Log the commit, machine, storage backend, cache state, request limits and any model version alongside each result. Both runners accept loopback HTTP only and disable proxies and redirects.

## Retrieval and load

```sh
python benchmarks/load.py http://127.0.0.1:8000 --requests 55 --workers 4 --out benchmarks/local.json
```

Eleven fixed discovery queries rotate in order. A client starts another request as soon as its last one finishes. Each uses a fresh connection, with no warmup or retries. Report wall time, errors including HTTP 429, successful-request median and nearest-rank p95 latency, hit rate and mean reciprocal rank at five. Each query has one intended unit. Errors count as misses. Raw rows preserve result IDs, status, target and latency. This small, in-domain smoke test cannot establish production capacity, robustness to novel questions or relative performance of individual ranking methods.

## Paired reasoning

An optional local [Ollama generate endpoint](https://docs.ollama.com/api/generate) must already serve the exact model named by the operator. Example invocation after setting MODEL in a POSIX shell:

```sh
python benchmarks/paired.py http://127.0.0.1:8000 --model "$MODEL" --rounds 3 --out benchmarks/paired.json
```

Five authored transfer questions vary the necessary operation or input from the seed. Keep them out of the index and prompts used to write units. Queries are fixed topic hints. The treatment receives the first two retrieved solutions and snippets. The baseline receives an empty list. Both use identical shuffled options, temperature, token ceiling and seed within a pair. No answer key, tool access, prior transcript or correctness feedback is provided. Order is randomized deterministically. For an optional best-of-k study, set --attempts to 2 or 3 before collecting data. The harness stops each arm at its first correct answer. Never mix these results with single-attempt accuracy.

Exact answer matching scores technical correctness on a forced choice with one correct option. Unparseable output fails the attempt. Transport failures count against accuracy and are counted separately. Durations include retrieval and inference. Token totals are null if unavailable. The cited count records self-reported use of a retrieved target, not proven causality. Review raw outputs before sharing. The harness does not execute generated code or submit feedback. Compare pairs and inspect discordant outcomes individually. Repeated rounds do not add independent questions. These public tasks cannot rule out model pretraining contamination, and their topics were chosen with knowledge of the corpus. Use a separately authored, private holdout before drawing general conclusions about coding tasks.

No model outcome is claimed without a real run.


## Structured reply size

Run `uv run --with tiktoken python benchmarks/context_size.py https://adoptarock.pro/mcp-read`. The eleven revision-one responses in [context.json](context.json) total 2,138 tokens for get_brief and 4,253 for get_knowledge with o200k_base and compact UTF-8 JSON. This counts only structuredContent. The brief omits fields and may require follow-up. It excludes tool definitions, duplicated text, hooks, reasoning, agent work and retries. No Codex billing or quota conclusion follows.

[Local retrieval sample](local.json) used Windows, SQLite, one Uvicorn process, four clients and 55 requests. The cases target the initial corpus and are intentionally in-distribution. Cache state was uncontrolled. They measure retrieval plumbing, not generalization. No paid model comparison has been performed.

## Where a small model still failed

On 13 December 2026 a local Qwen2.5-0.5B-Instruct was given the same Python aliasing question under three conditions. See [the prompts and driver](small_model.py), [the source record](python-matrix.json) and [the raw model responses](small-model-results.txt). Use a local model snapshot and run from the project root with Python 3.12, torch 2.15.0 and transformers 4.57.6 installed in a separate environment.

```sh
python -m benchmarks.small_model Qwen/Qwen2.5-0.5B-Instruct benchmarks/python-matrix.json
```

The test used four CPU threads, greedy decoding and at most 175 generated tokens. Some default sampling parameters were ignored. The baseline described incorrect dimensions. With the compact reference the model repeated the assignment instead of fixing initialization. A third, exploratory prompt supplied the corrected line directly. The model reproduced the line inside a string, gave an incorrect explanation and produced an unusable test. None delivered a complete fix with a sound check within the budget. The exploratory prompt was designed after observing the first failures. It changes wording as well as content.

This is a single in-corpus diagnostic. It does not estimate an improvement rate. Never execute model output as a benchmark oracle. Compare against an independently authored regression such as tests/test_seed.py::test_matrix.
