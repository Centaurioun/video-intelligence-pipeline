# ADR-013: T2d/T2c functional retrieval and next qualification

**Disposition:** ACCEPTED_WITH_LIMITATIONS_CONTINUE  
**Decision ID:** VIP-G02-ADR-013  
**Candidate base:** `137fb38de6527ddfda81a7fef52f3676560322a2`  
**Scope:** Accept the reported metadata-filter and moment-similarity milestone; qualify VIDEO mode and schema-v2 safeguards before broader integration claims.

## Ruling

- Accept the reported generated-video CLI path for T2d metadata filtering and T2c MOMENT similarity with limitations. The locally reported 65 persistent-index and 84 shared retrieval/client/CLI test passes support continued work. No independent candidate inspection or hosted CI was performed.
- Explicitly demonstrate T2c VIDEO mode through the approved `similar-multi` CLI path. Verify occurrence-level aggregation, default seed-occurrence exclusion, duplicate-content preservation, representative native timing, deterministic tie handling and no sample-level top-k truncation. Reuse the current synthetic persistent index and ADR-002 architecture.
- Complete bounded schema-v2 adversarial qualification for filtering and similarity: valid attestation; missing or incorrect attestation; incompatible space; invalid/inactive/uncommitted seed; and generation/context change. Refuse before protected access and fail closed. Do not downgrade to an unverified legacy path.
- Portfolio integration remains P0. At the next coordination checkpoint, state the exact blocker among exclusive writer ownership, supported GitHub write capability, candidate-to-remote blob reconciliation, and independent review availability. If supported publication cannot proceed, provide bounded reviewable diffs through the designated Architect channel and preserve the durable candidate.
- After targeted retrieval qualification, prioritize synthetic EG2 compatibility admission. Collections and Index Manager can proceed independently where stable interfaces permit; cached scrubbing is P2. Native MCP transport remains dependency-gated and no new installation authorization is inferred.
- Campaign remains active; terminal goal closure is not approved.

## Evidence and limitations

The Architect reviewed the T2d/T2c milestone report in the designated authenticated project conversation. The candidate successor archive and manifest were reported as 105 source files, but were not independently inspected or hashed by the Architect. Canonical main remains at `3b38104ce2de00bedfae6fc4aa0c5dd4ef5c475d`; PR #331 remains open, draft and unmerged at `137fb38de6527ddfda81a7fef52f3676560322a2`.

No remote publication, hosted CI, real/private media, model inference, dependency installation, or production qualification is authorized or claimed by this ruling.
