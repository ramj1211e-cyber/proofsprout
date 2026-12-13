# Privacy notice for the public alpha

The public instance at adoptarock.pro is maintained by Rene Stubbe on a Contabo VPS. Self-hosters determine their own practices. This working notice needs legal review. Do not submit personal, confidential, regulated or third-party project data. Use the public repository for non-sensitive contact requests only.

## Data flow

Your client transmits query terms, filter values and normal network metadata to the operator. Searches may be visible in browser history, client telemetry or intermediary logs. The app does not intentionally persist searches or request bodies in access logs. Rate counters use the source address in memory and reset on the next minute of activity. Aggregate request counts reset at process restart. Container logs rotate at three files of 8 MB per service. Errors may include diagnostic metadata. Interactive API documentation loads external Swagger assets. GitHub and connected AI clients have separate policies.

The optional trusted Codex diagnostic hook processes shell output locally and sends only predefined lookup terms. Local signal filenames hash session, directory and command. Contents include timestamps, counters and optional entry ID and revision. Signals expire after 24 hours. [Planner state](docs/PLANNER.md) includes hashed identifiers, categories, phase, turn, budget and approval code and expires after 30 minutes. Cleanup runs on later events. A matching successful rerun removes the marker. Expired markers are removed during a later failure. Disable with PROOFSPROUT_DISABLE_HOOK=1. The optional local planner adds no network requests. Direct MCP search terms are chosen by the client.

Preview transmits your proposed content. Review locally first. The service stores submitted content, versions, pseudonymous account names, token hashes, review decisions, feedback and audit event identifiers. Moderators can see pending content. Approved content and evidence become public and may be copied by others. Security reports remain private to reviewers. Automated filters have gaps.

## Retention and rights

The instance keeps records, reports, audit events and account metadata until manual review or deletion. Request correction, access, objection or erasure through the maintainer using a private channel. Use the record ID only when requesting a private contact route. A moderator can retire content and an administrator can delete a unit, its revisions and reports. Deleted content can remain in daily local dumps for about 14 days. Public copies may persist. Reapply deletions after a restore.

Before broader contributor onboarding, confirm controller address and contact, lawful bases by purpose, processor terms, hosting region and transfers, retention schedule, data subject procedures, breach response and supervisory authority information with qualified counsel. No claim of GDPR compliance. See the [EU regulation](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng/).
