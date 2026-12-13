# Open Knowledge Protocol 1.0

Implementations exchange one UTF-8 JSON object per knowledge revision. Validate a published record against [the JSON Schema](okp-1.json) using Draft 2020-12. The public record is independent of database keys and model vendors. Use the pair (origin, id) for identity and add the integer revision for an immutable reference to technical content. A review or feedback update can change derived fields for the current revision. Preserve timestamps in UTC ISO 8601. Version 1 rejects unknown fields. Negotiate future major versions separately.

A proposal carries title, problem, cause, solution, test, expected, source and license. Supply a tested version and the narrowest known OS, language, framework, dependencies and error signature. Empty optional strings and arrays express missing information. Source must describe authorship and attribution. License is an SPDX identifier. Distinguish failures (known unsuccessful approaches) from failures_count (reviewed application reports). Test and code are inert text. Never execute, interpolate or render them as HTML.

The public envelope adds okp, id, revision, created_at, updated_at, status, stale, trust, successes, failures_count, history, evidence and related. History lists revisions in ascending order. Relations use alternative, replaced_by and supersedes. A historical read marks the snapshot deprecated. Use GET /api/v1/knowledge/{id}?revision=1. Never silently replace the version in a citation.

Preview and submission use the input model in /openapi.json. Preview normalizes whitespace and hashes the account token digest plus sorted JSON. Clients pass back the returned opaque digest and unchanged unit with affirmative rights and consent. The digest has no independent evidentiary value. Publication and verification are separate decisions. Interoperating clients must preserve attribution, independently review material and respect withdrawal requests. Treat every field as untrusted.

See [trust rules](../ARCHITECTURE.md) and [seed inputs](../knowledge/seed.json). Seed id and proof are reserved importer metadata and must be omitted from proposals.
