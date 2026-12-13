# How ProofSprout learns

The hosted [Collective Brain](https://adoptarock.pro/#brain) is a shared evidence store. Each diagnosis reads the current published revisions and approved reports. An approval can change the next answer without a rebuild, training job or client upgrade. No prompt stream is collected. Model weights stay unchanged.

## Try it without an account

Enter **Python shared matrix rows**. Compare the cause, code, failure notes and check. Try version **999** on the same query. An unconfirmed version withholds the paste-ready fix. A topic absent from the corpus returns no recommendation. The site gives you the original test even when the language model cannot explain it. Inspect the source before applying anything.

* For a text-only assistant, review the excerpt, copy it yourself and add your question. Your chat provider receives what you paste.
* For a small tool-capable model, use `https://adoptarock.pro/mcp-lite`. It exposes only `diagnose`, without write access. For the complete anonymous tool set use `/mcp-read`.
* For a local script use `python integrations/ask.py --search "Python shared matrix rows" --language Python`. Uncertain searches return an error instead of sending a guess to a model.
* REST clients can fetch [a diagnosis](https://adoptarock.pro/api/v1/diagnose?q=Python%20shared%20matrix%20rows) and [review signals](https://adoptarock.pro/api/v1/evolution). The full MCP service at `/mcp` also supports authenticated submissions.

## What changes an answer

1. A contributor tests a minimal example in an authorized environment. The client shows the proposed content, revision, destination and public environment labels. It requests consent before each transmission. New knowledge also requires a preview, a second approval and a rights declaration. The server checks assertions, not a human's physical presence.
2. Success, failure and verification reports may include `language`, `framework`, `os`, `version` and `revision`. A failure may include `attempt` describing the unsuccessful approach. Use short public labels, never paths or credentials. If supplied, a stale revision is rejected. Legacy clients without revision report against the current revision.
3. Reports first enter a restricted queue. The author cannot endorse their own entry. A moderator cannot approve their own report or evidence for their own entry. Security reports cannot be made public. Approved attempts, conditions and evidence may be visible to others. Counts are per published revision. Editing the solution resets its evidence.
4. The engine considers up to 60 ranked candidates. Language and framework mismatches exclude known-incompatible records. Concepts, lexical overlap, signatures, freshness and reviewed success or failure counts affect ranking. Exact context adds weight. A matching negative outcome reduces it. Missing labels are unknown. A failure with no environment warns everywhere. A failure marked for a different version stays in the full record but is excluded from that version's specific avoid list.
5. Two distinct accounts with reviewed reproductions matching every supplied field can extend support to a new exact OS or version. This does not imply support for a version range. Distinct accounts are not proof of independent people. A current failure in that context prevents the extension. Global disputes and deprecations still suppress a recommendation.
6. If approved observations disagree, compare the label values with the largest difference in observed failure fractions and hold other factors fixed. This is a suggested test, not a causal inference. Ties between similarly scored causes show both checks. A tight context with two supporting reproductions can resolve a cross-context conflict if no relevant failure remains. Small samples and incomplete reports can mislead.

## Client contract

| State | Client behavior |
| --- | --- |
| match | Read the bounded excerpt. Compare the actual project and run an independent regression. |
| uncertain | Check environment, evidence, weak retrieval, negative results or a near tie before acting. |
| conflict | Run the proposed comparison in isolation and review the underlying evidence. |
| missing | Investigate locally. Never invent a citation. |

Only match produces a transferable prompt. Excerpts omit long examples and some side effects. Read the full record when needed. The evolution endpoint flags records missing verification, conflicting feedback, failed applications, old or deprecated knowledge. Counts overlap. It returns up to 30 signals, or five through MCP. Unknown queries are not persisted to discover gaps. The current mechanism compares recorded conditions and paired tests. It does not synthesize arbitrary experiments.

## What we measured

The [exchange test](../tests/test_exchange.py) creates a disposable entry. Two approved reproductions add an exact environment, a third account records a failed attempt in another version, and a comparison separates those versions. A new revision resets the recommendation. This passed with SQLite and on a disposable PostgreSQL instance. The UI trial used synthetic reports in isolation. No artificial activity entered the public instance.

In a [paired Qwen trial](../benchmarks/qwen_transfer.md), all nine queries retrieved the intended example. A 0.5B model chose correctly 6/27 times alone and 7/27 times with the excerpt. Reordering answers repeats each question three times. More tokens were required. This did not demonstrate improved coding accuracy. Retrieval, selection and correct execution are separate outcomes.
