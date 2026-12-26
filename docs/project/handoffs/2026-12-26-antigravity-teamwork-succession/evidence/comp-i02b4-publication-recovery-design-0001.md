# COMP-I02B4 publication and recovery design

**Status:** Design prepared; no implementation authority.  
**Source:** RC03 `24a2211ccfd5e75fc782b35914f704fd3ca90d47`; accepted transaction-boundary map `d80d7f2d4b19e5e2fba4bb9f51e2b69884d375a630724530c5ea07938be0a4cc`; findings addendum `b0b442ab4e75833d381f7ba9374c5d658188da87fb97a3a4d2cab3168331bf6f`.  
**Authority:** RUL-020 design only; implementation held. This artifact does not authorize source/media/runtime/test work.

## Existing observed boundaries

The publication module constructs a generation manifest from a sealed video revision and full `InventorySnapshot`. `publish()` validates the job and checkpoints, creates the immutable canonical publication record, then under `WriterLock` stores/reopens the record, rescans the source, enters `JobStore.publication_guard()` (`BEGIN IMMEDIATE`), compares the existing `current` token with `expected_current`, verifies artifacts, and atomically replaces the `current` file. `reopen()` is structural; it does not infer job completion. Completed-generation retrieval separately checks job COMPLETE and checkpoint references.

The ordered video store writes and fsyncs vector bytes, commits SQLite rows, then updates a separate mirror. The job checkpoint follows successful video persistence. Recovery reconciles aligned vector tails and can restore missing checkpoints from committed windows. These are several durable facts, not one transaction.

No source tests or runtime were executed for this design. The source review is pinned to RC03, and populated persistent state, crash injection, process-level races and power-loss behavior remain NOT_OBSERVED.

## Failure-window matrix

| Interruption window | Existing source behavior observed | Design contract to qualify | Residual evidence gap |
|---|---|---|---|
| Vector bytes persisted before video DB commit | append/fsync precedes row commit; recovery may truncate aligned tail beyond committed bytes | committed rows define accepted windows; remove only safe uncommitted tail; refuse unaligned/corrupt state; preserve bytes below committed end | no injected crash run in this design |
| Video rows committed before mirror completion | DB precedes mirror | committed rows remain authoritative; mirror is rebuilt or rejected deterministically from DB-backed state | exact mirror repair cases need focused synthetic tests |
| Video persistence committed before job checkpoint | indexing checkpoints after append returns; resume can recover checkpoint from committed-window fingerprint | recover committed window and add exactly one matching job checkpoint; never infer completion from a checkpoint alone | resume/recovery pairing was source-derived, not executed here |
| Immutable record written before pointer switch | immutable file is stored/reopened before guarded CAS and pointer update | record remains safely unreferenced; readers expose only pointer-selected generation | orphan record cleanup is not required for correctness; no automatic deletion |
| `expected_current` CAS failure | current token checked inside publication guard before switch | refuse stale publisher; preserve current pointer and old generation; preserve new immutable record for inspection/reuse | no cross-process race run performed |
| Pointer switch interrupted | `_store` writes/fsyncs temp, `os.replace`s and fsyncs parent directory | reopen accepts a fully verifiable selected record or refuses missing/invalid state; never synthesize a pointer from files | crash timing around fsync/rename and filesystem guarantees are not independently qualified |
| Compatibility validation failure | current code does not discriminate legacy self-consistent revision semantics | refuse whole admission before cache return or publication; preserve all existing bytes and pointer | implementation boundary requires a versioned integrity commitment |
| Warm cache state changes | key includes index/library/digest; cache hit rechecks current/record/artifact stat tuples | cache identity includes record version/digest and manifest identity; cold and warm paths apply the same compatibility check; changed identity invalidates/revalidates | adversarial same-stat/coordinated tampering and authenticity are outside current evidence |

## Proposed ownership and ordering

1. JobStore remains authority for durable job facts. The `publication_guard` serializes job-state transitions while the pointer decision is made; it does not atomically cover video files, video SQLite or record files.
2. Video SQLite committed rows and its validated seal remain authority for persisted video windows. The vector mirror is derived/recoverable according to the persistence contract. The job checkpoint is a separate acknowledgment and must be reconciled against committed window identity on resume.
3. The immutable publication record is authoritative for the full persisted inventory snapshot and generation-to-job binding, once its digest is verified. The `current` file selects one publication record. The manifest and referenced artifact bytes must be revalidated before exposing that generation.
4. Under `WriterLock`, validate/prepare immutable record and artifact identity, then under `publication_guard` compare `expected_current`; on mismatch leave current untouched. Only after all admission checks pass, switch the pointer and sync its directory. An unreferenced record is preserved. Readers refuse incomplete/malformed selected state; they do not repair by guessing.
5. Compatibility must be checked before returning either a cold or warm cached generation. A `JobStore` COMPLETE fact is checked separately and is not inferred from `current`.

## Compatibility schema dependency

RUL-020 requires a future derivation identifier to be integrity-bound and prohibits an unbound sidecar/cache-only marker. The existing record is canonical JSON at a filename derived from the manifest SHA, while `current` currently contains the manifest digest. The record includes the manifest and full snapshot but the manifest digest does not cover arbitrary extra record fields. Therefore adding a derivation identifier to that record alone would not bind the identifier to the current token.

The design direction for the executable plan is a closed, versioned publication-record envelope whose SHA-256 is verified against the opaque `current` token. The v2 envelope would contain the recognized derivation identifier, the manifest digest and existing immutable record payload. Cold read verifies envelope digest, closed schema, ID and per-entry recomputation before manifest/artifact admission. Old v1 records remain byte-preserved and are refused for admission because they lack the required discriminator. The manifest v1 schema remains unchanged. Reopen APIs/callers that currently pass a manifest digest must be inventoried and assigned explicit token-domain behavior before approval; do not silently change a public or persisted identifier.

The single inventory-owned derivation helper is reused by both scan/verification and compatibility checking. The compatibility check proves only consistency of persisted formula; source rescan separately establishes current agreement. Neither establishes authorized scan provenance or authenticity against coordinated tampering.

## Synthetic acceptance outline for a later exact packet

- Generated-only stores and temporary files, no real media/model/provider.
- Crash-window cases above where deterministic injection is possible; old pointer preservation and unreferenced record preservation.
- CAS stale/current races with distinct JobStore connections and `WriterLock` where a reproducible local test is available.
- Cold and warm cache tests for recognized ID, historical record without ID, unknown/missing ID, one mismatched revision, mixed derivation state, malformed/missing snapshot evidence, bad envelope digest, unsupported record version and changed record/manifest/artifact identity.
- Separately, publication tests establish refusal when its source rescan disagrees with the admitted inventory. Structural reopen does not read source media and makes no source-currentness claim; a source-currentness check requires an explicitly authorized scan operation.
- Resume tests distinguish committed window bytes/rows from the later job checkpoint and prevent duplication/false COMPLETE.
- Each assertion reports only the boundary it directly exercises. No global atomicity or production recovery claim from synthetic tests alone.

## Rejected shortcuts and reconsideration triggers

- Do not call the whole operation “transactional” or claim distributed/global atomicity.
- Do not derive job completion from pointer state or pointer state from job completion.
- Do not overwrite or delete historical records on refusal.
- Do not admit cache hits before compatibility validation.
- Do not add a new journal, coordinator or database unless an exact failure-window test/source fact demonstrates existing ordered mechanisms cannot satisfy the contract.
- Reconsider the record envelope/pointer token design if current token consumers require manifest-hash identity, if external APIs persist the token, if integrity protection cannot be established with the existing filesystem trust model, or if the exact module dependency closure forces incompatible publication assumptions.

## Open packet gates

- Reconcile exact module/import/test closure missing from frozen I02B2 parent before proposing executable files. RC03 publication imports indexing and persistent video APIs; the exact main parent lacks those modules and cannot execute that path as-is.
- Inventory all `current`, explicit-digest `reopen`, and manifest-hash consumers before selecting token compatibility behavior.
- Obtain independent design review and Architect approval of the record/pointer version boundary before any implementation release.
- I02B4 implementation remains held.
