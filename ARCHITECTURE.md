# Runtime and review model

[Outcome processing](docs/LEARNING.md) uses revision-specific observations and conditional recommendations. The lite transport exposes diagnosis alone.

One FastAPI process serves static files, REST and three stateless Streamable HTTP transports. All three use the same local REST policy through httpx with an eight-second timeout. The reader registers only read tools. Authentication uses random bearer capabilities stored as SHA-256 digests. Accounts are issued by an administrator. The owner token is bootstrapped once. A moderator may triage, publish, merge and review. Role changes, permanent deletion, revision, limits and maintainer verification require an administrator.

## Retrieval

PostgreSQL 17 stores JSON, relational links, reports and revision snapshots. Alembic installs a GIN word index and HNSW cosine index. The engine considers up to 250 full-text and 150 nearest results after exact environment filters. SQLite development considers the latest 1,000 records. Pagination and totals cover candidates. The offline encoder maps technical synonyms into a signed 384-dimensional hashed bag of concepts. It has a small vocabulary and collisions. It cannot infer arbitrary paraphrases or version ranges. See brain/search.py for weights. Exact signatures, lexical overlap, concept similarity and title hits are reranked with trust and a stale penalty. Duplicate proposals share a normalized problem and solution fingerprint. Similar titles trigger suggestions. Merge keeps both histories and links the old entry to its replacement.

## Evidence and risk

Submissions remain private until publication. Publication retains UNVERIFIED. Maintainers inspect provenance, rights, test safety, prior art, evidence, versions and negative outcomes. Reject spam and unsafe content. Test only original, reviewed regressions outside production. TEST_VERIFIED seeds carry local reproduction evidence. No production service runs submitted code.

A reviewer may approve one report per account, kind and revision. Authors cannot endorse their own entries. A reviewer cannot approve their own report. Security flags remain private. Two approved verification reports from different accounts can yield COMMUNITY_VERIFIED. Two failures at least matching successes yield DISPUTED. Age above 365 days, an approved outdated report, disputes or deprecation mark content stale. The trust baseline is 10, community 55, test 65 and maintainer 75. Add 3 per approved success up to 15. Subtract 10 per failure and 30 if stale. Clamp to 0–100. This is a sorting heuristic, never a probability or proof of independence. Check compatibility separately. Revision resets evidence and allows historical reads. Admin corrections must preserve source and license.

## Deployment boundaries

PostgreSQL is private. A daily worker generates local dumps. Search metrics and limits are per process and reset on restart. Use a single application process until distributed counters, migration locking, a shared rate limiter and load-tested connection budgets exist. Avoid caching private results. Cache only reviewed public revisions with deletion invalidation. The first migration uses the initial ORM metadata. Freeze that snapshot before schema changes. Production should add centralized alerting, separate schema ownership, external encrypted backups, stronger identity checks and independent security review.

References include [pgvector](https://github.com/pgvector/pgvector), [FastAPI releases](https://fastapi.tiangolo.com/release-notes/), [MCP deployment](https://py.sdk.modelcontextprotocol.io/run/deploy/) and [Codex hooks](https://developers.openai.com/codex/hooks/). The lockfile targets the v1 Python MCP SDK. Review the upstream migration guide before a major upgrade.
