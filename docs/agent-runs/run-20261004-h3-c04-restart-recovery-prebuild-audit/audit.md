# H3-C04 Restart / Recovery Prebuild Oracle Audit

**Task:** H3-C04-RESTART-RECOVERY-PREBUILD-ORACLE-AUDIT
**Status:** C04_PREBUILD_ORACLES_READY
**Scope:** read-only architecture audit; no implementation or runtime execution
**Core asserted by task:** `h3-c04-core-v1.0.1`, SHA-256 `329f8d03235b0c705a7bde4dee0d867cd58a5ac286d071dac1df886c6991bb5f`
**Scoped locator contract asserted by task:** `8dcbaaff709457652c9bc46ccf627f3854ae4f66`
**Dependency:** H3-C03 HARD_BUILD
**Audit base:** `9095573c3090700859a8c7f445b545f2daa9a358`
**Audit branch:** `codex/h3-c04-restart-recovery-prebuild-audit-20261004`

## Scope and binding observations

This audit specifies future deterministic oracles against the current persistent index architecture. It does not add a journal or run the future C04 tests.

The checkout materializes H3-C04 `h3-c04-core-v1.0.0` at `.orchestration/remaining-work/prompts/H3-C04/core.md`, SHA-256 `09bd7709be3d908aeb750ac4c6f1e1d6ea1994ec56b8bcdb5e8d233d35bec0f7`. That is not the task-supplied v1.0.1 digest. Treat the user-supplied v1.0.1 digest as the audit contract; before C04 build dispatch, materialize and verify that exact core or reconcile this provenance delta. No file found in the checkout or examined temporary core copy matched the supplied v1.0.1 digest.

The current tree has no `src/vip_fvs/multi_source_lifecycle.py` and no persisted multi-source reconciliation operation plan to replay. The C03 core defines the needed plan semantics (exact locator keys; UNCHANGED/ADDED/CHANGED/REMOVED; add/change before remove; same-digest replacement dependency). Therefore this audit can freeze restart oracles and C03 handoff requirements, but cannot certify a concrete C03-produced plan or H3-C03 BUILD_GREEN candidate. C04 execution remains gated on that HARD_BUILD output.

The locator fingerprint resolves in the Git object database to “Locator source observation semantics v1.” It states that a stored path is an occurrence observation at `T_obs`, not content identity or proof of current bytes; `source_sha256` and the verified snapshot are content authority. This audit applies that rule to replay: a restart must not silently refresh `source_locations.last_observed_*` from a mutable external path while completing an old journal operation.

## Existing persistence architecture

### SQLite transaction boundaries

- `open_or_create_generation()` validates the generation manifest against the supplied `GenerationSpec` before opening/creating database state (`experiments/persistent_local_index/storage.py:154-190`). `generation_state` pins `generation_id` and `space_id` (`:230-257`). A journal must bind to both identities and refuse mismatch before scheduling any action.
- `append_source_segment()` first appends vector bytes and `fsync`s the file, then commits `source_objects`, `samples`, and authoritative row/byte counters together in one SQLite transaction (`storage.py:401-496`). The manifest’s `committed_rows` is refreshed only after the SQLite commit and is only a mirror (`:493-510`). SQLite is the linearization authority; vectors appended before commit are an uncommitted tail.
- `remove_source_location()` deletes the exact path association and, when it was the last reference, marks its object `SUPERSEDED` and samples inactive inside one SQLite transaction (`indexer.py:342-393`). Replaying removal is state-idempotent for an absent path.
- Location upsert is a separate SQLite transaction after index/reuse (`indexer.py:238-243, 301-304`). C03 sequences additions/changes before removals so same-digest moves do not transiently lose their last location.

### Vector-tail recovery and authority ordering

`reconcile_vector_tail()` checks SQLite row/byte alignment, refuses a manifest mirror ahead of SQLite, refuses a vector file shorter than committed bytes, truncates a longer physical file to the SQLite committed length and fsyncs it, then repairs a stale-lower manifest mirror (`storage.py:332-377`). The ordinary writer invokes this under the generation writer lock before processing work (`indexer.py:533-545`). For a manifest-bound source path it also runs before duplicate-location upsert (`indexer.py:238-243`) and before append (`:277-303`).

Required restart order: validate/read the journal; acquire the existing generation writer lock; open the exact generation/space; reconcile vector tail from SQLite; only then inspect committed operation effects and dispatch pending work. On any failure in tail reconciliation, do not execute or mark any journal operation complete. The journal must never infer commit state from vector length alone, “COMPLETE” metadata alone, or the manifest mirror.

### Manifest, generation, and semantic-space identity

Multi-source manifests have closed top-level and entry fields, canonical entry order, a SHA-256 digest over canonical body bytes, and canonical serialized bytes checked on load (`src/vip_fvs/source_adapter.py:102-137, 263-309`). The current index result carries the manifest digest and the generation/space IDs (`src/vip_fvs/multi_source_index.py:32-39, 201-205`). The index generation manifest separately pins generation and semantic-space fields. A journal identity must bind **both** previous and current manifest digests plus `generation_id` and `space_id`; the operation plan digest and schema/version must also be pinned. Matching only the current manifest or generation ID is insufficient.

### Source-location lifecycle and locator observation

`source_locations` is keyed by exact stored path string; `_upsert_location()` writes the current `stat()` size/mtime and a new observation time (`indexer.py:322-339`). The multi-source engine authorizes before reading, verifies the path is regular and its bytes match the manifest digest, then hands the manifest path plus expected digest to the engine (`src/vip_fvs/multi_source_index.py:105-165`). Exact locator lookup deliberately does not normalize paths (`source_adapter.py:122-126`).

This creates a replay seam that must be tested: a retried manifest-bound index can call `_upsert_location()` and refresh last-observed metadata from the path as it exists now. For an operation whose location side effect already committed but whose journal completion did not, C04 must detect the exact committed `(locator, source_sha256)` association after SQLite tail reconciliation and finish the journal record without re-upserting it. For an operation with no committed effect, retry must use the journaled locator/revision/digest contract, revalidate bytes for use, and must not overwrite a prior stored observation with current-path metadata as a side effect of recovery. If the existing C03/H3-B02 APIs cannot preserve this rule, record a contract delta and resolve the seam before implementation; do not weaken locator semantics.

### Existing idempotency seams

- Re-indexing a complete digest can return `REUSED_DUPLICATE` or `SKIPPED_UNCHANGED`; location upsert makes the requested path point to that digest (`indexer.py:221-246`).
- C03’s planned lifecycle API makes add/change operations precede removals, dependency-gates a replacement removal, and treats identical digest at a new path as a new location that may reuse the object. The deterministic planner and executor are not present in this checkout.
- Removing an absent exact path returns `removed=False`; repeated removals preserve committed counts, rows, and vector bytes (existing test `experiments/persistent_local_index/tests/test_source_lifecycle.py:655-704`). A last-location removal deactivates visibility without deleting append-only vector bytes (`indexer.py:365-390`).
- File-backed atomic writing exists for generation manifests (`model_space.py:243-272`) and append-only receipt/decision artifacts (`src/vip_fvs/real_receipt.py:203-225`, `src/vip_fvs/human_decision.py:193-227`). The coordinator also writes stage/run JSON (`src/vip_fvs/coordinator.py:26-30`), but uses direct `Path.write_text()` with no temp-file replace or fsync, so it is not a crash-safe journal pattern. No file-backed per-operation restart journal exists. These patterns do not by themselves define journal identity, state transitions, replay, or corruption handling.

## Journal byte and operation-ID oracle

Proposed closed journal envelope for the future schema/oracle: `schema_version`, `identity`, `run_status`, `operations`. `identity` has exactly `previous_manifest_digest`, `current_manifest_digest`, `generation_id`, `space_id`, `operation_plan_digest`. Each ordered operation record has exactly `operation_id`, `action`, `locator`, `old_revision_id`, `new_revision_id`, `old_source_sha256`, `new_source_sha256`, `dependencies`, `status`, `attempts`, `result`, `error`. `run_status` is derived from operation states and is not a second source of completion authority. Reject unknown/missing fields, duplicate JSON keys, invalid enum values, invalid digest formats, duplicate operation IDs, noncanonical plan order, identity mismatch, and noncanonical bytes.

Canonical bytes oracle: UTF-8 JSON, sorted object keys, compact separators `(',', ':')`, `ensure_ascii=False`, deterministic array order from C03 plan order, no timestamps/PID/temp paths/random values, and exactly one trailing LF. Two independent constructions from identical frozen inputs must produce byte-for-byte identical journal files and digest. A state transition may change only the specified status/result/error fields and derived journal digest; it may not regenerate operation IDs or reorder records.

Operation-ID preimage: domain/version `vip_fvs.multi_source_operation.v1` plus canonical JSON containing `previous_manifest_digest`, `current_manifest_digest`, `generation_id`, `space_id`, `action`, exact locator string, `old_revision_id`, `new_revision_id`, `old_source_sha256`, and `new_source_sha256`; absent-side values are explicit JSON `null`. Hash the UTF-8 canonical preimage with SHA-256 and encode lowercase hex. No path resolve/normalization, current stat, wall clock, attempt count, Python repr, or dictionary insertion order may enter the preimage. The four requested semantic dimensions—action, locator, old/new digest, old/new revision—must all affect identity; context identity prevents cross-generation/pair collisions.

Concrete fixture oracle (all hashes below are literal fixture values): previous manifest digest=`b` repeated 64; current manifest digest=`c` repeated 64; generation=`gen-001`; space=`space-001`; one `ADDED` action at exact locator `/media/a.mov`; new revision=`rev-new`; new source digest=`a` repeated 64; old-side fields null. Canonical operation preimage bytes are `{"action":"ADDED","current_manifest_digest":"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc","domain":"vip_fvs.multi_source_operation.v1","generation_id":"gen-001","locator":"/media/a.mov","new_revision_id":"rev-new","new_source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","old_revision_id":null,"old_source_sha256":null,"previous_manifest_digest":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","space_id":"space-001"}` (no trailing LF); expected operation ID is `77d51ace50d6bc1672735115eff3b09206e241fd1a36e12d56c74ee5f6f3acaa`. Canonical one-operation plan bytes are `{"operations":[{"action":"ADDED","locator":"/media/a.mov","new_revision_id":"rev-new","new_source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","old_revision_id":null,"old_source_sha256":null}]}`; expected plan digest is `49eb8d9ad97fe8a3008825a9dd94fdccd5b3bd731075f72733e40d4e2c3fe368`.

The expected initial one-operation journal bytes are exactly:

```json
{"identity":{"current_manifest_digest":"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc","generation_id":"gen-001","operation_plan_digest":"49eb8d9ad97fe8a3008825a9dd94fdccd5b3bd731075f72733e40d4e2c3fe368","previous_manifest_digest":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","space_id":"space-001"},"operations":[{"action":"ADDED","attempts":0,"dependencies":[],"error":null,"locator":"/media/a.mov","new_revision_id":"rev-new","new_source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","old_revision_id":null,"old_source_sha256":null,"operation_id":"77d51ace50d6bc1672735115eff3b09206e241fd1a36e12d56c74ee5f6f3acaa","result":null,"status":"PENDING"}],"run_status":"PENDING","schema_version":"vip_fvs.multi_source_run_journal.v1"}
```

The file bytes are that one line plus `0a`; their SHA-256 is `e4fe6cf7563e91136c58366f4ea358e23fdda5ac5bb821436ccb4c4003137650`. Keep a literal golden fixture for each enum transition too; only the designated status/result/error/attempt fields may change, while identity and operation IDs remain byte-identical.

State transitions are `PENDING -> RUNNING -> COMPLETE|FAILED|DEFERRED`. Persist `RUNNING` and increment `attempts` before invoking the operation; `attempts` therefore counts durably started invocations, and a crash after that write but before function entry still consumes one attempt. Restart of `RUNNING` must reconcile SQLite then read back the exact effect: if committed, write COMPLETE without re-invocation; if absent, invoke the same operation ID again and increment attempts in the next durable RUNNING state. Do not manufacture a new operation ID for a retry. On action error, write FAILED or DEFERRED with a bounded stable error code and explicit retry eligibility before moving on.

Oracle: fixed fixture inputs produce checked-in expected preimage bytes, IDs, initial journal bytes, and each transition’s bytes. Permuting input object-construction order without changing canonical C03 plan order yields identical bytes. Changing any one identity input changes the relevant operation ID or fails journal identity validation. Duplicate operation IDs are rejected, not silently deduplicated.

## Exact replay/crash test oracles

The machine-readable `crash-matrix.json` lists each test’s injection seam, bytes/state durable before injection, expected restart action, and fail condition. The core crash seams are:

1. after initial journal temp file is flushed/fsynced but before atomic replace;
2. after RUNNING and the incremented attempt count are durably published, immediately before action invocation;
3. after action side effect returns/commits but before COMPLETE journal publication;
4. after COMPLETE journal publication;
5. while writing status transition temp bytes, before fsync / replace;
6. after replace but before parent-directory fsync;
7. after a failure/deferred result is persisted, then restart;
8. before replay action, after injected SQLite tail corruption requiring reconciliation failure.

Initial/transition publication should use same-directory temporary file, full write, flush+file fsync, `os.replace`, then parent-directory fsync. On load, only the canonical target is current; orphan temp files are ignored and never promoted by guesswork. If the platform/filesystem cannot honor the durability contract, fail closed and document platform scope.

## C03 dependency requirements before C04 implementation

H3-C03 must deliver an exact, immutable operation plan for the previous/current canonical manifest pair, deterministic action ordering, exact locator strings, revision/content/digest provenance, and same-digest move dependency edges. Each plan operation needs a stable key/payload that C04 can embed without recomputing a different plan on restart. A completed replacement must be distinguishable from refused/failed/deferred replacement before its dependent remove is released. The C03 result must carry exact previous/current manifest digests plus generation/space identity and be reproducible on restart.

H3-B02 exact-path removal and H3-C02 indexing must expose observable committed-state seams so C04 can distinguish “side effect committed, journal pending” from “side effect not committed.” The minimum usable evidence is a read from SQLite under the generation lock after tail recovery. Status text returned before/after a crash is not authoritative evidence.

If C03 plan operation equality or order changes for the same manifest pair, C04 journal reuse refuses with a plan identity mismatch. If scoped locator semantics change, the C04 journal contract must be reconciled against the supplied locator-contract fingerprint before dispatch; no implicit path canonicalization is allowed.

## Future write paths (audit boundary)

The planned C04 feature may add a journal module/schema/tests and a C04 run receipt. It should not change vector, sample, source-object, source-location, manifest, or search authority merely to make a journal state appear complete. Any required storage/indexer change must be a narrowly justified compatibility seam with a new dependent candidate generation and explicit contract delta. This audit itself changes documentation artifacts only.

## Problems and limitations

- **PROBLEM-C04-AUDIT-001 — Core provenance mismatch:** supplied v1.0.1 SHA is not the materialized v1.0.0 core SHA. The exact supplied core is not available in the inspected checkout; dispatch must verify or restore it.
- **PROBLEM-C04-AUDIT-002 — C03 BUILD_GREEN not observed in this checkout:** deterministic lifecycle implementation/plan is absent. The matrix therefore specifies prerequisites but does not claim runnable C04 behavior or unlock C04 implementation.
- **PROBLEM-C04-AUDIT-003 — Restart location observation refresh seam:** existing complete-digest reuse can call `_upsert_location()` and refresh observation fields. C04 must avoid repeating a committed side effect or the predecessor API must expose a preserve-observation path; verify this adversarially before marking C04 green.

No tests were run: this is a design-only, read-only prebuild audit. Documentation/JSON consistency and Git whitespace checks are performed before push.
