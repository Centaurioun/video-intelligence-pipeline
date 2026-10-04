# H3-C02 Locator Observation Semantics Implementation Plan

> **For agentic workers:** Use `superpowers:executing-plans` only after the owner separately authorizes the relevant milestone. Do not treat this plan or its approval artifact as implementation authorization.

**Goal:** Reconcile locator association with the approved T_obs occurrence semantics while preserving digest authority, deterministic duplicate/location lifecycle, and at-use byte verification.

**Architecture:** `source_sha256` remains the identity of verified snapshot bytes. `source_locations` records a last-observed locator occurrence and its captured metadata, without claiming that a mutable external path still contains those bytes. Pre-association filesystem checks are best-effort change-detection guards; every later read/probe/decode/render from an external locator must independently verify the expected digest at use time.

**Tech Stack:** Python 3, SQLite, pytest, existing `persistent_local_index` and `vip_fvs` adapters; no schema migration is expected.

**Spec:** `.orchestration/remaining-work/runs/H3-C02/locator-provenance-design-reconciliation-v2.md` at approved design HEAD `41fc53f81e7b6d019bb44127f2f8379744238a11`.

## Global Constraints

- `source_sha256` and verified private snapshot bytes remain immutable content authority.
- `source_locations` is an ingestion-occurrence / last-observed locator projection, not a continuous assertion about current path bytes.
- Pre-association stat/fingerprint checks detect already-observable change; they do not provide cross-system atomicity with SQLite.
- `_upsert_location` persists captured T_obs metadata and does not stat replacement bytes at association-write time.
- Every external-media use re-verifies bytes against its expected digest at the use boundary. Because hashing a mutable path and then asking a separate tool to reopen it leaves a TOCTOU window, any operation that makes a `MEASURED` byte claim must consume a private verified snapshot or a stable file handle bound to the checked bytes. If a consumer cannot provide that binding, it must refuse or refrain from claiming `MEASURED` authority; a pre-check plus post-check can detect some changes but cannot prove which bytes a tool consumed.
- Keep the current `source_locations` schema unless a concrete compatibility requirement proves expansion necessary.
- Do not alter source media, silently canonicalize paths, or infer occurrence identity from a content digest.
- No provider/cloud calls, model downloads, archive scans, production export, Gate promotion, canonical-main integration, or schema migration is authorized by this plan.
- The currently approved task scope is only this design record, this plan, and the owner-approval receipt. Each future milestone below needs its own authorization before execution.

## Review Focus

- Mutation after final guard but before SQLite association must be described honestly as an unavoidable cross-system race; association retains the earlier T_obs metadata and any later read refuses mismatched bytes.
- A metadata-only stat match is not byte proof; byte digest verification is required at use time and where the current contract already requires a digest gate.
- Reused duplicate digests must preserve distinct locator occurrences and deterministic path-key behavior.
- Restart, path replacement, removal, and last-location supersession must not rewrite an old observation or deactivate a digest that still has another locator.
- C05 retrieval remains `MATCHED` and read-only; it cannot promote cached index/path metadata to `MEASURED` source-byte evidence.

---

## Current Behavior Map (baseline for execution)

The exact baseline is the approved design commit above. Re-check these files and hashes at each milestone launch; a changed consumed surface requires contract/Frozen Core reconciliation before implementation.

| Surface | Current behavior and relevant seam |
|---|---|
| `experiments/persistent_local_index/indexer.py` | `index_one_source` hashes `video` after a stat fingerprint, then has a COMPLETE-object duplicate fast path. If manifest-bound it runs `_verify_manifest_source_location` (stat/hash/stat) before association, but `_upsert_location` re-stats `location_path` and timestamps at write time. The new-object path probes/samples the supplied `video`, stages frames/thumbnails/vectors, checks `video` fingerprint+digest and, if manifest-bound, checks `location_path`; it then appends the vector segment and upserts location in the DB transaction. `_copy_source_snapshot` captures bytes/digest and pre/post stat; `index_multi_source_manifest` supplies a manifest-bound source wrapper so ingestion is against snapshot bytes while `source_location_path` identifies the external locator. `remove_source_location` deletes the exact `str(Path)` key and supersedes/deactivates the object and its samples only after the last row is removed. |
| `experiments/persistent_local_index/storage.py` | `source_locations(path PRIMARY KEY, source_sha256 FK, last_observed_size, last_observed_mtime_ns, last_observed_at)` already names the latter fields as observations. SQLite owns index commit state; no source-locator migration is implied by the approved semantics. |
| `src/vip_fvs/multi_source_index.py` | Calls the mandatory authorizer before inspecting the entry; checks regular-file status and hashes current bytes against the manifest digest, then delegates to the semantic engine with `_ManifestBoundSource(path, digest)`. Reports refusal on mismatches before/after engine work. This wrapper check is not a lock over later operations. |
| `src/vip_fvs/real_source_service.py` | Validates exact prepare authorization, calls `probe_real_source`, rechecks the binding before and after local semantic retrieval, then calls the refinement adapter on the external source path. Keep the staged authorization and identity checks; ensure each consumer operation is bound to expected `source_sha256`, not merely path equality. |
| `tests/vip_fvs/integration/test_multi_source_indexing.py` | Existing snapshot-mutation test expects no source object/location/sample or committed rows. Existing association-write test mutates the path inside a monkeypatched `_upsert_location` and asserts `location is None or location digest == current path digest`; that oracle assumes current-path/continuous-binding semantics and must be replaced. The file already supplies synthetic media seams suitable for deterministic tests. |
| H3-C03 core | Requires exact-locator deterministic reconciliation, additions/changes before removals, duplicate-byte new locations, defer-removal when replacement alias fails, and last-location deactivation. It consumes indexer/storage fingerprints. A semantic delta requires marking the core dirty and issuing a successor/reconciliation before C03 launch. |
| H3-C04 core | Requires restartable manifest-pair journal and idempotent add/change/remove, with SQLite still authoritative. It consumes indexer/storage and C03 contracts; reconciliation must preserve captured-observation semantics across retries and must never turn a stale path into source-byte evidence. |
| H3-C05 v1.0.1 core | Requires read-only retrieval, exact manifest resolution by locator AND digest, duplicate-locator disambiguation, `MATCHED`, `binding_eligible=False`; it consumes `CANONICAL_CONTRACTS.md`. C05 cannot probe/decode/refine/render or claim current source bytes during query, and will need a consumed-contract reconciliation after amendment. |

## Proposed Contract Amendments (proposals only; do not apply in this task)

The following exact semantic clauses are proposed for the separate contract-amendment milestone. The quoted text is proposal text, not an applied contract.

### `docs/architecture/CANONICAL_CONTRACTS.md`

Extend §1 after the Source occurrence row with:

> **Locator observations.** A stored locator/path is an occurrence observation over a named ingestion observation window. A `source_locations`-style row records the digest of bytes read from that locator into the verified private snapshot during that window, together with filesystem metadata captured for the observation. Pre/post fingerprints can detect some changes during the window, but do not prove a simultaneous or atomic binding between the external path, those bytes, and a database commit. The row is a last-observed projection, not a lease, lock, watcher, or assertion that the mutable locator still resolves to those bytes. `source_sha256` and verified snapshot bytes remain content authority. A later use of an external locator must verify current bytes against the expected digest; any operation claiming `MEASURED` byte authority must then consume those same verified bytes through a private snapshot or stable file handle. A separate path hash before a tool opens the path does not prove which bytes that tool consumed. Missing, unreadable, or mismatching bytes fail closed.

This preserves conceptual-contract scope and does not prescribe SQL columns or storage implementation. The observation window wording is deliberately weaker than a claim that byte reads and `stat()` are simultaneous or atomic.

### `docs/architecture/ASTRA_DECISION_REGISTER.md`

Amend D05’s existing “Specification may select storage without changing meanings” clause by appending:

> A persisted locator association is an occurrence/last-observed projection, not a continuous byte binding; verified digest authority comes from read bytes, and external media must be reverified at each use. Filesystem stat/fingerprint checks detect observable change but do not provide atomicity with a database commit. A `MEASURED` operation must consume the exact verified bytes through a private snapshot or stable handle; hashing a mutable path before a separate tool open is not proof of the bytes consumed.

Do not change D05’s frozen path-versus-digest identity decision or its status.

### `docs/implementation-spec-v1.1.md`

In the source identity/provenance section following “A path is a locator, not identity” (currently near §2, confirm at launch), add an implementation rule:

> Locator association rows record the digest of bytes read from that locator into the verified private snapshot during the ingestion observation window, together with metadata captured for the window. Pre/post stat/fingerprint checks may detect change but do not prove simultaneous or atomic binding between the external path, read bytes, and database commit. Persist captured observation metadata; do not re-stat the locator while writing the association. Any later external-media read, probe, decode, refinement, preview, or render must re-verify the current locator bytes against the exact expected `source_sha256` at that use boundary. If the operation makes a `MEASURED` byte claim, it must consume those verified bytes through a private snapshot or stable file handle; a separate path hash followed by a tool reopening the mutable path does not prove what the tool consumed. A stale/unverified locator cannot support a `MEASURED` byte claim. Keep storage schema unchanged unless an independently reviewed requirement proves a new durable field is necessary.

Add a note that the implementer must inventory consumers repo-wide and bind each media operation to the verified bytes it consumes; an earlier service guard is insufficient for a separately callable adapter, while a path hash immediately before a separate tool open is not a stable byte binding.

## Authorization and Milestone Boundaries

Execute only one milestone per separately authorized task. Dependencies are explicit; completing one does not silently authorize the next.

### Milestone 0 — Design recording (authorized by this task)

Files: create only this plan and `.orchestration/remaining-work/runs/H3-C02/locator-observation-v2-owner-approval.json`. Do not change Atlas, Frozen Cores, contracts, code, or tests. Record design identity and owner approval provenance. Review the plan independently. Push only these authorized files on the exact design branch after verification.

### Milestone 1 — Contract amendment (requires separate owner authorization)

Files: only `docs/architecture/CANONICAL_CONTRACTS.md`, `docs/architecture/ASTRA_DECISION_REGISTER.md`, and `docs/implementation-spec-v1.1.md`, plus an authorized compact amendment receipt if requested by the owner. Apply only the proposed clauses above. Do not edit code, tests, Atlas, or Frozen Cores. Verify the three files’ exact deltas and check cross-references. This milestone makes the semantic contract explicit; it does not fix the product implementation.

### Milestone 2 — Frozen Core successor/reconciliation (requires separate owner authorization)

Files: versioned successor/reconciliation artifacts for H3-C02, H3-C03, H3-C04, and H3-C05 under `.orchestration/remaining-work/prompts/` and their governed run records. Preserve current cores unchanged as historical inputs. Recompute exact consumed-contract fingerprints; update C03/C04 dependency and lifecycle assumptions and C05’s current-manifest/digest binding and non-reading behavior. Mark affected in-flight descendants stale/dirty through governed Atlas overlay only if separately authorized. Do not edit product code or canonical contracts in this milestone. Verify core schemas, unique ownership, dependency DAG references, allowed paths, test hooks, and fingerprints mechanically.

### Milestone 3 — Product repair (requires separate owner authorization after Milestones 1–2)

**Smallest implementation write domain:**

- `experiments/persistent_local_index/indexer.py`
- `tests/vip_fvs/integration/test_multi_source_indexing.py`
- only if consumer inventory demonstrates a missing at-use digest gate or stable-byte binding, the specific consumer module(s) in `src/vip_fvs/real_source_probe.py`, `src/vip_fvs/refinement_adapter.py`, `src/vip_fvs/local_preview.py`, `src/vip_fvs/real_preview_verifier.py`, `src/vip_fvs/real_source_service.py`, `src/vip_fvs/coordinator.py`, and/or `src/gate3/container.py`, `src/gate3/refinement.py`, `src/gate3/discriminating.py`, `src/gate3/qc.py`, `src/gate3/functional_prototype.py`, `src/gate3/verify.py`, with a matching focused test for each changed consumer.

Do not modify `storage.py` or schema by default. Do not change C03/C04/C05 implementation files unless their separately reconciled Frozen Core explicitly includes that work and the owner authorizes the expanded exact paths. Each conditional consumer path above enters the write set only if the separate product-repair authorization names it; an inventory finding outside that authorization becomes a separately scoped product-repair milestone, not implied permission. Use one candidate writer for shared `indexer.py`; do not overlap writers on these paths.

## Exact TDD Sequence and Oracles (Milestone 3 only)

Use generated bytes and monkeypatched media operations; no actual archive media, provider, cloud, model, or heavyweight runtime use. Keep the existing focused command and add only authorized tests. Each RED must fail due to the intended behavior, then run GREEN after the smallest repair.

### Oracle A — Mutation detected before association: no row

1. In `tests/vip_fvs/integration/test_multi_source_indexing.py`, adapt `test_indexer_refuses_locator_change_after_snapshot_without_persisting_source_rows` (or retain it as the pre-association case): complete snapshot-based synthetic probe/sample/embed setup, mutate/replace the external locator before the final pre-association guard, then assert `FAILED` with `SOURCE_CHANGED_DURING_INDEXING`, zero `source_locations` rows for that locator, zero committed source samples/vectors, and no false `MEASURED` result.
2. Run the one test against the old implementation and confirm a behavior failure (RED).
3. Keep the final fingerprint/digest guard before persistence, clarifying in comments/error contract that it detects observed change only; it is not an atomicity claim.
4. Run the focused test (GREEN), then the module’s focused integration suite.

### Oracle B — Valid historical association, then path changes: row remains, at-use refuses

1. Replace `test_locator_change_at_association_write_is_not_committed_as_authorized_digest` with a test that injects path replacement after the final guard and before the DB association write. Assert the association row retains the authorized digest AND the exact pre-mutation captured `last_observed_size`, `last_observed_mtime_ns`, and `last_observed_at` values. Do not assert that the row matches the current replacement bytes or disappears.
2. Demonstrate RED on current `_upsert_location`: it re-stats the replacement and writes replacement metadata / new observation time alongside the old digest.
3. Change the observation capture flow so `_upsert_location` accepts a frozen observation value (digest, size, mtime_ns, observed_at) captured with the validated bytes and only inserts those values. Keep in-memory stat/fingerprint values for the guard; do not add them to SQLite absent a proved requirement.
4. Add/use an at-use regression proving `assert_source_unchanged` or the relevant adapter rejects the changed path with `SOURCE_DIGEST_MISMATCH` before media access. Assert the old location row remains a truthful historical observation after refusal.
5. Run the focused pair of tests (GREEN) and the full multi-source indexing integration module.

### Oracle C — Duplicate bytes / multiple locators remain deterministic

1. Add a synthetic test with two distinct locator strings containing the same payload/digest. Run the same sorted manifest twice. Assert deterministic outcomes (`INDEXED` for the first new content, then `REUSED_DUPLICATE` for the second new locator, then `SKIPPED_UNCHANGED` for already-associated locators), exactly one content object/vector segment, exactly one row per distinct path, and captured metadata corresponding to each path’s own observation.
2. Confirm RED if either path is collapsed, object rows duplicated, or order varies; implement no path canonicalization or digest-based occurrence collapse.
3. Verify bytewise manifest ordering and exact `str(Path)` key convention remain intact. Run duplicate test (GREEN), then relevant duplicate/lifecycle regressions in `experiments/persistent_local_index/tests/test_source_lifecycle.py` and the multi-source integration module.

### Oracle D — Removal and last-location semantics preserved

1. Use the duplicate setup; remove locator A and assert its exact row disappears while locator B remains, object state stays `COMPLETE`/active and samples stay active. Remove B and assert object becomes `SUPERSEDED`/inactive and samples inactive. Repeat removal and assert idempotent `removed=False` behavior.
2. Add restart coverage: close/reopen generation between observations/removal; no path re-stat or replacement digest silently rewrites the historical association during restart. Removal addresses the stored locator key and uses the existing writer lock/transaction.
3. For H3-C03 reconciliation, verify add/change completes before last-location removal; failed replacement defers dependent removal, while unrelated safe removals may continue. Do not implement these C03 features in C02; they are C03 successor requirements.
4. Run focused removal tests, then `PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/integration/test_multi_source_indexing.py experiments/persistent_local_index/tests/test_source_lifecycle.py`.

### At-use consumer TDD gates

For each direct external-media consumer listed below, add a test that changes/replaces the file after upstream validation and asserts either (a) the consumer refuses the digest mismatch before use, or (b) it creates a private snapshot whose digest matches the expected value and passes that snapshot/stable handle—not the mutable locator—to the parser/probe/decoder/render tool. Inject a second mutation after snapshot verification and prove the tool still receives the verified snapshot bytes. A post-operation path rehash can reject some changes but cannot establish what a separately opened tool input contained. Avoid a global wrapper only: separately callable functions need their own expected-digest parameter and local verification/binding. No `MEASURED` byte claim may rest on the pre-check alone.

## At-Use External-Media Consumer Inventory

This is a source inventory, not a claim that every path currently comes from `source_locations`. For every C02-derived or manifest-bound path, bind its expected digest through the entire call. Audit these modules before implementation and record exact caller-to-consumer flow and focused test:

| Consumer | Media use requiring a current digest check | Current evidence / plan treatment |
|---|---|---|
| `experiments/persistent_local_index/indexer.py` via `index_multi_source_manifest` | Source hash, snapshot copy, probe/sample/decode. Probe/sample must consume the verified snapshot for manifest-bound ingestion; locator recheck remains a change guard. | Snapshot flow exists; change guard exists; association metadata is currently re-statted. Fix both association paths and preserve the external locator expected digest. |
| `src/vip_fvs/real_source_probe.py:probe_real_source` | Reads source bytes and invokes ffprobe on the external path, then reads again. | It already hashes before/after and after artifact publication, but its public binding must be carried to later independent users. Test replacement at probe boundary. |
| `src/vip_fvs/refinement_adapter.py:refine_retrieval_candidate` | Calls `parse_iso_bmff_timing(path)` on the external media. | Hashes before/after parsing against hit digest when available; make expected digest mandatory for C02/manifest-bound callers and test replacement immediately before parser invocation. |
| `src/vip_fvs/real_source_service.py:prepare_real_source` | Orchestrates probe, retrieval, then refinement; has path/digest identity checks and `assert_source_unchanged` around retrieval. | Keep service sequencing, but do not treat its earlier guard as a substitute for the refinement adapter’s own use-boundary check. |
| `src/vip_fvs/local_preview.py:LocalPreviewAdapter.render_preview` | Runs ffprobe and ffmpeg against `source`, producing a preview. | Reads/verifies before probe and re-reads after render, but must bind the verified digest to the source authorization and check immediately before tool use; replacement during tool execution must fail the result. Test both refusal points. |
| `src/vip_fvs/real_preview_verifier.py:verify_preview` | Independently hashes source and may invoke ffprobe for source timing; reads the path at verification time. | Checks the artifact source digest against current bytes. Preserve exact authorization/refinement digest binding and test stale locator refuses before source probe. |
| `src/vip_fvs/coordinator.py` legacy/pilot path | Reads source for digest and invokes timing parser/refinement; downstream pipeline may use measured source path. | Audit whether this flow is C02/manifest-backed; if yes, require exact expected digest at every parse/probe. If it is a separately authorized source binding, preserve that contract and document the non-C02 source. |
| `src/gate3/container.py:parse_iso_bmff_timing` | Opens/parses an arbitrary caller-supplied media path and is used by refinement, QC, verification, and discriminating utilities. | This is a low-level independently callable parser. A C02-fed path must carry an expected digest to this boundary or be verified in a wrapper that cannot be bypassed by that call path; do not make all parser inputs implicitly C02-authorized. |
| `src/gate3/refinement.py` | Calls `parse_iso_bmff_timing` for source refinement/admission at more than one path. | Audit exact callers and expected source digest in the authority record; require boundary verification for C02-fed paths. |
| `src/gate3/discriminating.py` | `discriminate` / related media timing helper calls `parse_iso_bmff_timing(path)`. | Treat as a direct consumer when its path can originate from a C02 locator; verify expected digest before parser use or document its disjoint fixture/prototype source contract. |
| `src/gate3/qc.py` | Parses `inputs[0]` through `parse_iso_bmff_timing` for QC. | A prior producer-side hash is not enough for an independently invoked QC path; bind expected digest at this consumer if it can receive C02-derived source media. |
| `src/gate3/verify.py` | Parses and hashes a named `container_path`. | Verify caller provenance and expected digest binding; a verifier’s current hash is measured only for the bytes it actually reads. Include in later scope only if it can consume a C02 locator. |
| `src/gate3/functional_prototype.py` (`measure_source`, `render_media_ffmpeg`) | Invokes ffprobe/ffmpeg directly on named source paths. | Prototype is preserved snapshot. Do not edit by default; inventory ownership/authority, and any later C02-fed path must have an explicit expected-digest gate before both source measurement and render. |
| `src/vip_fvs/multi_source_index.py` | Pre-index authorization and digest check, then delegates against `_ManifestBoundSource`. | Current precheck is not atomic with engine execution; engine must verify snapshot/manifest digest and keep source-location observation separate. |
| H3-C05 `query-multi` | Reads index/manifest metadata, not source media by frozen contract. | Must stay read-only and `MATCHED`; it cannot claim source bytes are currently present. At-use verification happens only when a later consumer actually reads media. |

Completeness check performed for this plan: searched `src/` and `experiments/` for `parse_iso_bmff_timing`, `probe_real_source`, `refine_retrieval_candidate`, `render_media_ffmpeg`, `sample_one_pass`, and `probe_stream`, then followed the direct call sites. The inventory includes the direct source-path callers found by that pass. At the future product-repair launch, repeat the search because intervening changes may add callers; include every new direct consumer before declaring verification complete. Cached thumbnails and stored vectors are derived artifacts, not reads of the original external locator; their own provenance/availability remains governed by the index contract.

## Exact Verification (Milestone 3 only)

After implementation, run these checks from the execution branch and record full commands/results in the implementation receipt:

1. `PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/integration/test_multi_source_indexing.py experiments/persistent_local_index/tests/test_source_lifecycle.py` — focused oracle and lifecycle regression.
2. Run focused unit/integration tests for every consumer changed in the at-use matrix, including `tests/vip_fvs/unit/test_real_source_probe.py`, `tests/vip_fvs/unit/test_real_source_service.py`, and the corresponding local-preview/refinement/real-preview tests as discoverable at launch.
3. Run the current C03/C04/C05-specific regression entrypoints only after their Frozen Core successor establishes the exact accepted interfaces. Verify C03 same-digest move/removal; C04 restart/replay; C05 query remains no-read/no-probe/no-decode/no-refine/no-render and `MATCHED`.
4. Run `git diff --check` and inspect `git diff --name-only`; every changed path must be in that milestone’s authorized write set.
5. Verify unchanged schema: compare `SCHEMA_SQL` and database schema assertions; no migration is expected. Check that no code/comment/test calls a pre-association stat “atomic,” “race-free,” or proof of continuing locator validity.
6. Re-run the repo-wide consumer search and confirm every direct external-media consumer is either outside this contract’s input path with evidence for that boundary, or verifies the expected digest and binds any `MEASURED` operation to those exact bytes through a private snapshot/stable handle. Where stable binding is unavailable, verify that the consumer refuses or emits no `MEASURED` byte claim.

Tests above are future implementation instructions, not executed in the currently authorized design-recording task.

## Plan Self-Review / Coverage

- **TOCTOU honesty:** explicitly covers both SQLite association and the separate hash-then-tool-open race; strict `MEASURED` use requires a private verified snapshot or stable handle, and mutation after a best-effort check is not represented as impossible.
- **Evidence-class honesty:** immutable snapshot/read digest anchors byte claims; locator rows and stat metadata remain observations. An earlier successful check is not a measurement of later bytes.
- **C03/C04/C05 compatibility:** C03 add-before-remove and duplicate semantics, C04 replay semantics, C05 read-only MATCHED semantics are explicit and trigger core reconciliation before launch.
- **Restart/removal:** restart is an explicit Oracle D check; removal remains exact-key and last-location behavior is preserved.
- **At-use completeness:** multiple independent probe/refinement/render/verify consumers are listed, plus a mandatory source search before declaring closure.
- **Schema:** current table fields are sufficient for captured T_obs metadata; no schema change is in the write domain.
- **Placeholders:** no future API shape is assumed as already implemented; any consumer interface addition is bound to its focused test and later authorization.

## Execution Handoff

Plan status: `PLAN_READY_FOR_OWNER_REVIEW`. Review and approve the separate contract-amendment milestone before any implementation task. Then authorize Frozen Core successor/reconciliation, product repair, and exact verification as separately bounded tasks. The present approval receipt authorizes no milestone beyond design recording and plan creation.
