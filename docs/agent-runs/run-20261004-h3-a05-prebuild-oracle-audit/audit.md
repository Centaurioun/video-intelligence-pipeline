# H3-A05 Tasks 7–8 Prebuild Oracle and Interface Audit

## Receipt

| Field | Value |
|---|---|
| TASK | H3-A05-TASK7-8-PREBUILD-ORACLE-AND-INTERFACE-AUDIT |
| STATUS | A05_PREBUILD_ORACLES_READY |
| BASE_CONTROLLER | `940ac4ec3f2404b0b999688a3ce12c1724382d40` |
| A04_DEPENDENCY | `56e6b975840a067c9ee66e15086d24d1a660d78e` |
| A04_TREE | `ec8b12370f72d1dce351860e612614304987fb50` (the commit's exact tree) |
| Frozen Core | `h3-a05-core-v1.0.0`, SHA-256 `e50bebd47d9af0c5bc080c36b354235518f48990de679d260c2b8330b0698dae` |

This is a static audit of the exact A04 product candidate tree plus the frozen successor specification/plan blobs named by the core. No test command was run. Existing behavior is not called GREEN here. No product/test/atlas/overlay files were changed.

## Scope and sources

Inspected:

- A04 tree `ec8b123…`: `src/gate0/feasibility/macos_stage_b_evidence_boundary.py`, `macos_stage_b_evidence_projection.py`, `macos_stage_b_evidence_constants.py`, `macos_stage_b_evidence_git.py`, `macos_stage_b_evidence_anchor.py`, and `tests/gate0/unit/test_evidence_boundary.py`.
- Successor spec blob `d3d7a4611e375317e651049bceb345fe0d879744` and plan blob `5770a349b2b052e201d9c49b78092cb41bb38d39`.
- Task-4 amendment blob `bb2a6ccb28ce6a09f3e6aa2481f20faa54d63d96` for scope/context only.
- Frozen Core `h3-a05-core-v1.0.0`.

The exact A04 commit tree does not contain `macos_stage_b_evidence_seal.py` or `tests/gate0/unit/test_evidence_seal.py`; these are planned creation points, not omitted inspections. The candidate tree is not an ancestor of the controller commit. It was inspected as the separately named HARD_BUILD_DEPENDENCY; the implementation branch for this audit is based on the controller SHA.

## Task 7 interface map

### Existing N4A handoff and aliases

`N4ASealHandoff` is a frozen dataclass in `macos_stage_b_evidence_constants.py` with exactly four fields: `measured_primitive`, `capability`, `projection`, and `source_application`. `N4AProductionResult` has the additive `n4b_handoff` field in addition to the legacy primitive/capability/application/S2 fields. `measure_and_handoff_n4a(...)` in `evidence_boundary.py` constructs the primitive once (after the one signer observation), captures/projects the source, constructs the handoff, calls `_bind_n4a_handoff`, and returns the result. Existing tests inspect the five-field result contract, exact object aliases, weakref registration, and one measurement-leaf call in `test_evidence_boundary.py` (notably the tests near its end).

Source anchors in A04 tree: `constants.py` result/handoff declarations at lines 103 and 147–152; boundary registry/lock at lines 32–41, bind/claim/legacy consumer at lines 267–353, and measurement/handoff construction at lines 572–605; current handoff/result tests at `test_evidence_boundary.py` lines 1178 onward.

### Registry and one-shot lifecycle

`evidence_boundary.py` owns `_REGISTRY` and the one module-level `_REGISTRY_LOCK`. A capability record is an eight-tuple. Slot 4 is the shared `used` bit; slot 5 holds the compatibility primitive while available; slot 6 holds `(weakref.ref(handoff), lifecycle_token)`; slot 7 holds the capability lifecycle token. `_bind_n4a_handoff` validates exact capability, exact handoff type and field aliases, exact registered source application/context/generation, and unused capability before installing the non-owning weakref.

`_claim_n4a_lifecycle(capability, repository_context, *, claimant, handoff=None)` is already the intended atomic claim helper. It validates the exact capability/context/generation/lifecycle, requires the slot-4 state to be unused, accepts only `legacy_consume` with no handoff or `n4b_seal` with a handoff, then performs claim under `_REGISTRY_LOCK`.

- Legacy winner: `_take_compatibility_primitive(record)` reads slot 5, and the same critical section marks used and clears slot 5. `_consume_n4a_primitive(...)` is the legacy wrapper and returns that exact primitive.
- N4B winner: the helper validates `record[6]` and requires the weakref referent `is handoff`; it marks used and clears slot 5 without calling `_take_compatibility_primitive`. It returns `None`; `seal_n4b` must use the exact `handoff.measured_primitive` and `handoff.projection` after the claim.
- Losing or malformed exact-instance claim: raises `EvidenceDagError`; the used bit prevents either path from subsequently winning.

The shared helper already serializes race outcomes. A Task-7 API seam remains: `seal_n4b(s7, handoff)` has no context parameter, while `_claim_n4a_lifecycle` requires the exact `VerifiedRepositoryContext`. `S7AnchorCreateResult` does not carry that context. The implementation must resolve the exact context safely from the registered handoff/capability without reading slot 5, or add a narrow boundary-owned handoff-claim wrapper. Avoid duplicating the claim state or moving the lock/registry into `evidence_seal.py`.

### Projection access and serialization inputs

`SignedImageProjection` is frozen and contains seven explicit byte members, measurement digests, special-slot state, stable CodeDirectory identity, and canonical identity JSON bytes. The seven byte fields map to the fixed B paths listed under Task 8. The digests and identity serializer inputs are not substitutes for the seven byte payloads. The N4B path must serialize primitive fields from `handoff.measured_primitive` and projection values from `handoff.projection` only; it must not rerun `N4ABoundaryPrimitive(...)`, call projection parsing/materialization to recreate it, or use slot 5 as a fallback.

The literal projection member inventory and identity path mapping are in A04 `macos_stage_b_evidence_projection.py` lines 589–608; the source dataclass field inventory is `constants.py` lines 114–126.

## Task 7 RED oracles

The named RED cases below are required as tests before behavior-changing Task-7 implementation. They are test designs, not observed failures. The new test file and `seal_n4b` API are absent from the A04 tree, so these exact oracles are currently not executable there.

| Oracle | Required setup and assertion | False-green to prevent |
|---|---|---|
| `test_legacy_primitive_claim_first_blocks_n4b` | Create one valid handoff/capability; consume via `_consume_n4a_primitive`; then `seal_n4b(s7, same_handoff)` refuses and produces no B. Confirm the legacy call returned `handoff.measured_primitive` by identity. | Two independent used flags or an N4B bypass around the shared claim. |
| `test_n4b_claim_first_blocks_legacy_primitive_consume` | Seal a valid handoff; then legacy consume refuses; successful result must bind the exact handoff. | N4B failed to consume the same claim. |
| `test_concurrent_legacy_and_n4b_claims_allow_at_most_one` | Synchronize both callers at a barrier against one live capability; collect outcomes without ordering assumptions; assert exactly one succeeds at most (for valid callers, one success and one governed refusal), and no two B/primitive successes. Optional supplemental schedules may exercise each winner. | Sequential-only coverage or checking only one predetermined winner. |
| `test_n4b_claim_never_calls_compatibility_primitive_reader` | Replace `_take_compatibility_primitive` with a raising spy; valid N4B seal succeeds. | Hidden helper call that happens not to change output. |
| `test_n4b_path_never_reads_compatibility_primitive_slot` | Instrument the slot-access seam/record access; poison access to index 5 while allowing legacy tests to use it; successful N4B sealing observes zero slot-5 reads. | A code path that reads slot 5 directly instead of calling the named reader. |
| `test_n4b_succeeds_with_compatibility_slot_cleared` | Clear slot 5 before a valid exact N4B claim; `seal_n4b(s7, handoff)` still succeeds from the handoff payload and returns the planned `SealResult`. | A hidden compatibility-slot fallback or a test that observes no read but never proves successful sealing without the slot. |
| `test_n4b_claim_requires_exact_registered_handoff` | Submit a copied handoff, a reconstructed value-equal handoff, a handoff with the wrong capability, and a handoff whose registered weakref is dead; each refuses without consuming the live original (except the dead-referent case, which is itself unclaimable). The original exact live object must be required by `registered_handoff_ref() is handoff`. | Dataclass value equality, ID equality, or a handoff not registered to this exact capability. |
| `test_n4b_serializes_handoff_primitive_without_recomputation` | Spy on `N4ABoundaryPrimitive` construction/measurement inputs and use distinctive handoff primitive values; assert serialized identity/manifest bytes derive from the exact supplied object and construction/measurement call count does not increase. | Recomputing values that happen to be equal. |
| `test_wrong_primitive_or_projection_alias_refuses` | For exact live registration, exercise copied/reconstructed handoff aliases or deliberately inconsistent primitive/projection fixtures; refusal occurs before B creation. Preserve the valid original when an impostor is supplied. | Dataclass value equality or independently selected payloads accepted in place of the registered handoff. |
| `test_valid_handoff_claim_precedes_content_validation` | Make an exact registered handoff with malformed projection content; claim succeeds first, later validation refuses, retry with corrected contents also refuses, and no B exists. | Validation-before-claim permitting content retries, or partial output on failure. |

### Required Task-7 ordering

Task 7 owns the shared claim integration and must reach focused GREEN before any behavior-changing Task-8 implementation begins. Task-8 oracle/test-design only may proceed concurrently with a Task-7 writer. Do not interleave a B-tree writer with a failing/unverified Task-7 lifecycle implementation.

## Task 8 interface map: S7 and B tree seams

### Existing S7/read/verification seams

- `S7AnchorCreateResult` has `commit_sha`, `tree_sha`, `parent_commit_sha`, and anchored artifact records.
- The A04 candidate’s anchor verifier validates the exact S7 anchor and expected artifact set. `evidence_git.py` exposes read/validation operations including `_run_git(argv, cwd)`, `object_type`, `read_blob_at`, `commit_parent`, `commit_tree`, `strict_ancestor`, and `additive_mdrt_paths`.
- The boundary’s build-context creation validates `anchor.commit_sha == repository_context.evaluation_commit` and calls `verify_s7_anchor(...)`. The S7 tree/commit therefore has established exact identity and validation seams.
- The A04 tree has no existing B/S9 writer or `seal_n4b`; generic bounded `_run_git` exists, but no dedicated `hash-object`/`mktree`/`commit-tree` write wrapper was found. Task 7 creates `seal_n4b(...)->SealResult` in this module; Task 8 owns the exact additive-tree, committed-blob readback, and refusal-atomicity oracles/behavior. The plan does not name another writer path for either task.

### Required B invariants

Successful B is one commit with exactly `parent(B) == s7.commit_sha`. Its tree is exactly the S7 tree plus these eight flat, fixed projection paths below the literal `S9/` prefix:

1. `S9/executable-code-region.bin`
2. `S9/Info.plist`
3. `S9/CodeResources`
4. `S9/superblob-index.bin`
5. `S9/CodeDirectory`
6. `S9/Entitlements.blob`
7. `S9/DER-Entitlements.blob`
8. `S9/identity.json`

`S9/` is the concrete frozen path prefix: the A04 projection module's `_IDENTITY_SOURCE_MEMBER_MAPPING["identity"]` is `S9/identity.json`, and the successor spec names the files beneath the existing generation-scoped S9 directory. Do not add a caller-selected path, another generation-id directory component, or a different root. The S9 content remains scoped by the exact generation-bound S7/B lineage.

The first seven committed blobs must be reread from the B tree and compared byte-for-byte with their corresponding explicit `handoff.projection` byte fields. `identity.json` must be canonical and derived from the handoff primitive/projection measurement identity under the frozen spec. Inherited S7 tree entries (path, mode/type, object ID) remain byte/object-identical. Requirements and CMS preimage bytes are excluded; only the specified digests remain. `identity.json` cannot contain B’s own commit/tree IDs or post-B-only identity. B must not retain a complete app, app path, handoff source link, capability/lifecycle tokens, registry content, or other private values.

### Task 8 RED oracles

Run these only after Task 7 is GREEN and before Task-8 product behavior changes. The current A04 tree has no seal module/tests, so no observed RED/GREEN claim is made.

| Oracle | Required assertion | False-green to prevent |
|---|---|---|
| `test_b_parent_is_exact_s7` | Assert B has exactly one parent and it is `s7.commit_sha`; also assert B’s tree is a descendant addition from this exact S7. | Merely checking S7 is an ancestor or using a different S7 with matching files. |
| `test_b_adds_exact_eight_fixed_projection_paths` | Compare full B-vs-S7 path/mode/type/object map; additions equal the literal eight-name set, with no missing, extra, renamed, nested, or symlink entries. | Count-only assertion, caller-provided path list, or paths accidentally inherited. |
| `test_inherited_s7_entries_are_unchanged` | Compare every inherited S7 tree entry’s path, mode/type, and object ID byte-for-byte/object-for-object against B. | Checking only that old paths remain. |
| `test_committed_blobs_match_handoff_projection_bytes` | Reopen each of the seven byte-member blobs via B’s tree object IDs and compare exact bytes to the corresponding handoff field; independently validate canonical `identity.json`. | Testing pre-commit staging buffers instead of committed objects, or hashes/counts only. |
| `test_b_contains_no_commit_tree_or_post_b_self_reference` | Parse committed `identity.json` and reject commit/tree identifiers or post-B identities; check only the allowed handoff identity fields. | Self-reference hidden in arbitrary nested JSON or alternate identifier keys. |
| `test_refused_seal_leaves_no_partial_b` | For each refusal class (invalid S7, malformed primitive/projection, invalid member, Git/plumbing refusal, readback mismatch), assert no B commit/ref and no partially published candidate/tree; only unreachable immutable blobs may be left if object writes precede final commit, unless plan requires zero object residue. | Checking only returned error while leaving a discoverable partial result. |

Clarify the final oracle mechanically: the frozen requirement is no partial B commit/tree/result publication. Git content-addressed blob objects written before rejection may remain unreachable in the object database; the test should distinguish unreachable loose objects from a visible partial B unless the implementation plan expressly requires object-database rollback.

## Existing partial implementation (not GREEN)

- **Present:** frozen exact `N4ASealHandoff` data shape; N4A handoff construction; capability-bound weakref registration; shared one-shot used bit; both `legacy_consume` and `n4b_seal` claimant branches; exact `is` handoff referent validation; claim-first state transition; legacy compatibility-slot reader seam; N4A alias/one-measurement tests.
- **Not present in A04 tree:** `macos_stage_b_evidence_seal.py`, `tests/gate0/unit/test_evidence_seal.py`, public `seal_n4b`, B staging/tree/commit construction, B parent/tree verification, committed blob reread or partial-B refusal tests, and the named Task-7/8 RED cases.
- **Status discipline:** inspection of existing test source establishes assertions in source only. The exact tests were not run in this read-only audit; no behavior is labeled GREEN. A04’s existing claim code is a promising partial implementation that the required exact claim-order/race/slot tests must exercise.

## Minimal product writer paths

1. **Task 7:** `src/gate0/feasibility/macos_stage_b_evidence_seal.py` (create `seal_n4b` and its handoff-only `SealResult` path) is the primary new writer. `src/gate0/feasibility/macos_stage_b_evidence_boundary.py` is a conditional shared-surface writer only if the Task-7 implementation cannot safely resolve/claim the exact context through the existing helper; prefer a narrow boundary-owned adapter or a minimal helper signature adjustment while preserving the single `_REGISTRY_LOCK`, record layout, one used bit, and legacy contract. Do not modify projection parsing/measurement or constants unless an exact consumer/contract delta proves it necessary.
2. **Task 8:** `src/gate0/feasibility/macos_stage_b_evidence_seal.py` only, extending the Task-7 module to enforce the exact additive B tree, committed-object readback, and refusal atomicity. Reuse the existing bounded Git subprocess seam if compatible with plan/authority. Any need to write `evidence_git.py` is an explicit shared-surface delta to adjudicate before editing; it is not necessary to split the single B implementation by helper ownership.

Tests belonging to later implementation are outside this audit’s write scope. Frozen plan Task 7 names `tests/gate0/unit/test_evidence_seal.py` (create) and `tests/gate0/unit/test_evidence_boundary.py` (modify for cross-consumer claim order/race coverage); Task 8 modifies `tests/gate0/unit/test_evidence_seal.py`. The audit itself does not edit those files.

## Parallel test-design lanes during Task-7 writer work

These can run concurrently with a single Task-7 product writer because they are read-only/test-design and must not edit product paths:

- **T7-claim race/slot oracle lane:** design barrier-controlled dual-claim tests, poison/spy slot-5 access, and verify wrong/dead/copied handoff impostors preserve the original capability.
- **T7 serialization/refusal lane:** specify exact spies proving handoff primitive identity/no recomputation, projection source exclusivity, claim-before-content-validation and no B publication on invalid payload.
- **T8 tree oracle lane (read-only, may start immediately):** specify the S7-vs-B full path/mode/type/OID map, exact eight addition paths, parent check, and inherited-entry equality assertions against Git object APIs.
- **T8 committed-byte/privacy oracle lane (read-only, may start immediately):** map each projection field to its fixed path, required committed-blob reread, canonical identity allowlist/denylist, and partial-B refusal cases.

The Task-8 test-design lanes are independent of the Task-7 product writer and can proceed in parallel. Actual Task-8 test edits and any B-tree behavior change wait until Task 7 GREEN. No child writer may overlap on `evidence_seal.py`, and none of these lanes may change tests during this prebuild audit.

## Verification and disposition

- Static refs verified from the supplied commit/tree/blob IDs; A04 candidate tree matches A04 commit exactly.
- Test execution: **NOT RUN** (read-only audit; no RED/GREEN claim).
- Product/test/atlas/overlay edits: **none**.
- `git diff --cached --check`: PASS. High-confidence staged secret scan in `scripts/verify-workspace.sh`: PASS. Workspace verifier overall: FAIL for `local branch is not main` and `reference-pack source/map integrity status is INPUT_NOT_AVAILABLE`; all other reported checks passed. This is an execution-branch audit artifact, not a canonical-main verification claim.
- Independent review: see `audit-review.md` if present.
- Problems: no implementation blocker established by this audit; note the `seal_n4b(s7, handoff)` to exact-context claim adapter seam before Task 7 coding. Preserve as an interface question in the writer’s compact handoff if unresolved.
- Next action: controller marks H3-A05 READY, then start BUILD. Task 7 must reach GREEN before behavior-changing Task 8 begins; read-only Task-8 oracle design may overlap Task-7 implementation.
