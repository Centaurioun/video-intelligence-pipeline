# AC06 Legacy SigLIP2 Generation Trust Design

**Status:** Owner-approved direction, finalized for planning under `ODR-20261117-VIP-AC06-LEGACY-TRUST-DESIGN-01`. This document authorizes planning only; it is not implementation or execution authority.

## Intent and boundaries

Prevent a legacy fake SigLIP2 generation from being accepted by an authentic query, while preserving all historical files and receipts. Keep embedding semantics and SigLIP1 behavior unchanged. Do not load models, read protected media/index roots, migrate generations, or promote a Gate as part of this design.

The security goal is operational assurance against accidental fake/authentic misidentification and accidental artifact corruption. It does not claim cryptographic authenticity against malicious control of the local host, running process, trusted source checkout, Owner, or verifier. No new signer, signing key, database, service, or generic signing framework is proposed.

## Current evidence and collision

At `addb7aa78ceb0a20582af286ef8824ca6022b20a`, `_build_space` selected `siglip2-base-224:text-authentic:v1` without distinguishing `--fake-embedder`. Since `space_id` hashes the `SemanticSpace` fields and `generation_id` hashes `space_id`, schema version, and sampling policy, fake and authentic builds with matching model/processor/revision and sampling inputs could have the same IDs. The query CLI selects a manifest by semantic-space fields before constructing the text embedder. Current storage/query checks validate IDs, committed geometry and manifest consistency, but not the origin of vector bytes.

The Owner-designated receipt at revision `e9f793c97dd8cfb3a82587624441e5d4aba57ae1` records a genuine historical indexing/query run at `addb7aa78ceb0a20582af286ef8824ca6022b20a`, generation `83d78495c6b435e5045619f2b7266b50555892a502666d0574154976ca1deeee`. It records model/processor digests, generation identity, rows, geometry and persisted file sizes. It contains no digest for that run's manifest, SQLite database or vector payload. It proves the historical receipt's claim of an authentic run; it does not prove that present bytes under that generation ID are those bytes.

## Trust-root model

The producer writes a **provisional generation receipt** with artifact hashes. A separate read-only reviewer independently checks those hashes against the completed generation and reviews the exact authentic loader/source/runtime evidence. The reviewer produces a compact generation attestation; the Owner reviews and supplies its SHA-256 as an expected query/resume input. The reader checks the attestation digest, verifies that it binds the provisional receipt and exact generation identity, and recomputes the actual artifact hashes before constructing the authentic text model. The expected attestation digest is an explicit human approval input, not a producer assertion or signature. Keep both records outside the set of files they hash to avoid circular digests. The reviewer attestation is produced only after a separately authorized authentic index run; synthetic fixtures cannot produce one.

The provisional receipt binds the generation ID and version, full semantic-space and sampling identity, model revision/weight and processor digests, source content identities without retaining source paths, observed runtime/session identity, producer source SHA, committed row/byte counts, and SHA-256 plus byte length for the exact manifest, finalized SQLite database, and committed vector payload. The separate reviewer attestation binds the provisional receipt digest, repeats the artifact digests it independently recomputed, records the exact reviewed source/runtime and reviewer identity, and records the Owner's approval reference. Neither record uses an `authentic: true` field. The Owner-supplied attestation digest is not a digital signature; the local CLI can confirm the supplied digest and byte bindings but cannot authenticate who supplied it.

This provides operational assurance only. A malicious local administrator able to replace the program, receipt, supplied digest, or files can bypass it. That threat is explicitly out of scope here. Source Authority grant-signing keys remain grant-only and are not reused or extended.

## Versioning, writes, and reads

Use generation schema version 2 for new authentic SigLIP2 generations. Include that version in deterministic generation identity, so the new generation ID differs from ambiguous v1 IDs even when semantic-space and sampling identity are the same. Add provenance-contract version 1 to the v2 manifest and database state, and bind it into the v2 generation ID as well. Preserve the exact v1 identity formula for old manifests; provenance version 0/absent must not perturb legacy v1 IDs. Do not put provenance fields in `SemanticSpace`; its identity remains a statement of embedding compatibility. SigLIP1 and synthetic SigLIP2 retain their current semantics and identity behavior.

At initial creation, the writer requires the concrete `AuthenticSiglip2Session` returned by the checked native loader, validates its profile against the requested space, and rejects fake/injected runtimes before directory/database mutation. At resume/append, it first validates the Owner-supplied digest against an independently reviewed attestation and recomputes hashes for the committed base; no unverified legacy or partial generation is resumed or appended. A fresh write produces only a provisional receipt; queries remain blocked until an independent reviewer has produced the attestation and the Owner has supplied its digest.

Finalize under the exclusive writer lock: reconcile the SQLite committed counts with manifest and vector geometry, checkpoint and close SQLite WAL state, require stable database bytes, and require the vector payload to equal the committed prefix (no uncommitted tail). Hash the closed manifest, checkpointed database and vector payload into `generation-provenance.json`. The independent reviewer creates `generation-attestation.json` after separate verification. Both records are excluded from the artifact hashes, so no cycle exists. Query verifies the attestation's exact SHA-256 against the Owner-supplied expected digest, rechecks its receipt and artifact bindings under a read lock, and only then opens the authentic text embedder. A changed artifact invalidates the attestation. A partially written or interrupted v2 generation without a matching approved attestation is preserved and refused; retry into a fresh explicit index root rather than overwrite or silently resume it.

The reader may coexist with v1 generations at the same semantic space, but selects only the v2 generation bound by the supplied approved attestation. It may read a v1 legacy generation only when an independent contemporaneous attestation binds its exact current manifest, database and vector bytes. It never resumes/appends to or rewrites a v1 generation. The 2026-11-14 receipt alone does not qualify. If no eligible generation is identified, fail closed before text-model construction.

## Alternatives

- **A — Reject all ambiguous v1 SigLIP2 generations:** mandatory default. Low false-acceptance risk; genuine historical generations are refused for present reuse. Files and historical evidence remain intact. Reconsider only when exact artifact-bound evidence is found.
- **B — Allow individually verified historical generations:** compatibility exception only with contemporaneous evidence binding the exact artifacts and a separately reviewed receipt digest. The current alpha receipt is insufficient; ID, semantic-space ID, row count and sizes do not qualify.
- **C — Versioned authenticated-run contract:** required for new authentic generations. Enforce a real-loader capability before writes and Owner-approved artifact receipt validation before resume/append/query. No authenticity marker or producer signature alone grants trust.
- **D — Change semantic-space identity or trust generation IDs/extra manifest fields:** rejected. This changes embedding identity unnecessarily and leaves artifact origin unproven; existing readers accept unknown extra manifest fields.

The approved direction is **B+C**, with A as the default for unverifiable legacy data.

## Compatibility and failure policy

| Generation | Query | Resume/append | Files/evidence |
|---|---|---|---|
| SigLIP1 v1 | Existing behavior | Existing behavior | Unchanged |
| New synthetic SigLIP2 v1 | Existing synthetic contract only; authentic query refuses | Existing synthetic path only | Unchanged |
| Ambiguous legacy authentic-looking SigLIP2 v1 | Refuse unless exact byte-bound attestation is approved | Always refuse | Preserve |
| Historical generation `83d78495…` with current receipt only | Refuse present reuse | Refuse | Preserve genuine historical acceptance evidence |
| New authentic SigLIP2 v2 with provisional/unapproved receipt | Refuse before model open | Create only through authentic session; no unverified resume | Preserve provisional files |
| New authentic SigLIP2 v2 with matching approved receipt | Accept after byte and identity checks | Permit append only after verifying approved base; new result becomes provisional | Preserve each receipt/version |
| Any generation with missing/mismatched hashes, WAL ambiguity, partial rows or stale receipt | Refuse before model open/mutation | Refuse; no automatic repair | Preserve for Owner disposition |

## Refinement challenge

1. **Goal:** directly closes AC-06's false-accept path without claiming alpha acceptance.
2. **Existing capability:** semantic IDs, runtime identity, SQLite committed geometry and historical receipt exist; none binds authentic origin to current artifact bytes.
3. **Dependency:** an independent verifier and an Owner-supplied expected attestation digest are required; no local signing key is needed for the stated operational threat model.
4. **Adversarial cases:** copied receipts, changed vectors, changed database/manifest, uncommitted vector tails, leftover WAL files, and fake-session injection all fail closed. Malicious host/source-control compromise remains explicitly outside assurance.
5. **Minimum:** schema v2 only for authentic SigLIP2, one focused provenance helper, writer/read gates, and targeted tests. No change to vector semantics or generic trust framework.
6. **Evidence:** historical real execution is recognized; present artifact-byte identity remains `NOT_OBSERVED` because the acceptance receipt lacks those digests and no index root was inspected.

## Acceptance evidence and remaining limits

Tests must cover exact receipt identity and artifact hashes, WAL/checkpoint stability, write/resume/query ordering, legacy refusal, SigLIP1 preservation, synthetic/authentic separation, copied/mismatched receipts, altered artifact bytes and interrupted partial state. All tests use generated fixtures and temporary indexes; no model inference or protected media is necessary.

**AC-06 classification:** the synthetic/authentic collision and integrity check are `MUST_FOR_ALPHA` because an authentic query could accept vectors produced by the fake embedder. Any legacy exception is `OWNER_BLOCKED_MUST` until exact historical bytes are independently bound. General signing infrastructure, new databases, cross-provider trust, and hostile-host protection are `REJECTED_OUT_OF_SCOPE` absent separate evidence and authority.

This design is accepted for implementation planning only. Any code/test execution, real index inspection, model/media operation, legacy exception, merge, or Gate decision needs its applicable separate authority. Current affected generations and any contemporaneous legacy byte-hash evidence remain `NOT_OBSERVED`.
