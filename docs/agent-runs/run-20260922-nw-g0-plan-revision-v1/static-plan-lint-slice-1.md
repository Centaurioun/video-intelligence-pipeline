# NW-G0 Static Plan Lint — Slice 1

STATIC_PLAN_LINT_SLICE_1=FAIL

Scope: static plan-text analysis only. No implementation, pytest, build/sign, Stage-B execution, provider/model call, authority/safety lint, Six-Cycle, plan edit, matrix edit, or plan freeze was performed.

BRANCH=chatgpt/gate0-plan-revision-v1
SUBJECT_HEAD=70929dbce2d1413c838190e1178110fddd0b73d4
PLAN_PATH=docs/superpowers/plans/2026-09-20-gate0-recovery-evidence-dag-implementation-plan.md
PLAN_BLOB=0918e431d6084bb37fd955f7bc1c2219c5ebde77

## Result summary

- GREEN_REACHABILITY=FAIL
- INTERFACE_CONSISTENCY=FAIL
- PUBLIC_API_FAIL_CLOSED=PASS
- FINDINGS=SPL1-GR-01,SPL1-GR-02,SPL1-GR-03,SPL1-IF-01,SPL1-IF-02,SPL1-IF-03

## 1. GREEN reachability

| Surface | Result | Static conclusion |
|---|---|---|
| Task 7 slot -2 / `elided_digests` | PASS | The corrected test explicitly requires `-2 not in kinds` and reads `projection.elided_digests["requirements_blob_sha256"]`; it no longer indexes a nonexistent slot -2 projection member. |
| Task 7 unbound -4/-6 | PASS | The corrected test iterates each unbound slot, checks `ALL_ZERO`, and uses quantified member assertions; no leaked generator variable remains. |
| Task 8 finalized-S10 P5b falsifier | PASS | The positive case binds S10 to the actual B record and each negative mutates `seal_commit`, `seal_tree`, or `member_blob_ids`, all of which are directly tested by the shown evaluator. |
| Task 11 `RecordedValue` constructor | PASS | The corrected adversarial constructor uses the declared six positional fields; no `digest=` constructor argument remains. |
| Task 14 Tier-1 / row 21 | FAIL | See SPL1-GR-01 and SPL1-GR-02. |
| Task 15 stage/package tests | FAIL | See SPL1-GR-02 and SPL1-GR-03. |

### SPL1-GR-01 — row-19 evidence digest uses a non-canonical/non-JSON `range`

**Plan location:** Task 14, `_row_record` and `evaluate_tier1_gate`, especially the row-19 call around plan line 3777.

The plan computes row evidence digests through `canonical_bytes(...)`, but row 19 supplies:

```python
{"rows": range(1,19)}
```

The repository's current canonical JSON helper recursively normalizes mappings and list/tuple values, then calls `json.dumps`; a Python `range` object is not JSON serializable. Therefore the shown production `evaluate_tier1_gate` cannot reach a normal row-19 result as written. This blocks the Task-14 production-gate tests and every Task-15 path that invokes the real gate.

**Smallest correction:** replace the range object in the canonical-input record with a JSON-canonical value such as `list(range(1, 19))` or `tuple(range(1, 19))`, and add a direct test that `evaluate_tier1_gate` reaches row 19 without serialization error.

### SPL1-GR-02 — positive portable row-21/N5 paths require an exact B1 preimage that the plan does not provide

**Plan locations:**
- Task 9: `evaluate_p7(s8_bytes)` and the explicit statement that the synthetic `PAYLOAD` intentionally does **not** match B1.
- Task 14: `test_row21_rederives_only_from_retained_b_and_s13`.
- Task 15: `test_seal_and_measure_have_no_caller_projection_capture_or_path_surface` and `test_results_and_package_enforce_n6_order_gate_and_package_predicates`.

The current plan correctly makes B1 immutable: `evaluate_p7` can return SATISFIED only when the exact S8 bytes hash to the certified B1 constant. The plan also states that all new synthetic fixtures are built under `tmp_path` and do not read untracked `.stage-b-build/` scratch, while the only preserved signed-app cross-check is optional/read-only in Task 3.

However:
- row 21's positive test requires `reverification_row_21(...) == SATISFIED`, and the shown row-21 implementation requires `sha256(S8) == B1_S8_EXTRACTION_SHA256`;
- Task 15's `measure()` requires `evaluate_p7(s8)` to be SATISFIED before reaching N5;
- the `run_to_n5` / measure-positive portable fixtures therefore need exact B1 S8 bytes.

No byte-exact B1 S8 preimage fixture, tracked path, fixture bytes, or other authorized deterministic source for those bytes is specified in the current plan. A hash alone cannot supply that preimage, and substituting synthetic bytes would violate the immutable-B1 rule.

**Smallest correction:** either pin an already-authorized, byte-exact B1 S8 fixture with explicit provenance/path/digest and use it in the portable positive fixtures, or change the affected portable tests so they do not claim a B1-SATISFIED path. Do not manufacture or retarget B1.

### SPL1-GR-03 — Task 15 uses undeclared load-bearing result/subject/token symbols

**Plan location:** Task 15 minimal orchestrator and its RED tests, around plan lines 3880–4180.

The exact Task-15 excerpt uses load-bearing symbols whose schema/definition is not declared anywhere in the current plan:
- `PackageOutcome(...)` is returned on every package path, while the test consumes `final_gate_state`, `p19`, `p20`, `p21`, and `p25`; no `PackageOutcome` class/interface or field contract is defined.
- `VerifierBoundSubject(...)` is instantiated by `seal()` and consumed by Task 16's extractor, but no exact class definition/field contract is given.
- `verifier_token` is passed as `token_factory=verifier_token` but is not defined.
- The Task-15 RED excerpt additionally names local test helpers such as `_call_with_minimal_args`, `_fresh_run_to_n3`, `_rerender`, `_effective`, and `_non_effective` without a fixture/helper contract.

This violates the plan's own deterministic symbol-order rule that load-bearing symbols be defined in an earlier task or in the same task before first use, and leaves GREEN reachability dependent on invention by the implementer.

**Smallest correction:** declare the exact private dataclass/function/helper contracts in Task 15 before their first use, including the complete `PackageOutcome` field/default contract and `VerifierBoundSubject` fields, and specify the RED-test helper/fixture behavior needed to reach each asserted branch.

## 2. Producer / consumer interface consistency

| Interface | Result | Static conclusion |
|---|---|---|
| Task 4 authority → Task 5 S3 echo → Task 15 → Tier-1 | PASS | Authority derivation takes only `store,evaluation_commit`; S3 carries the full echo; Task 15 freezes the evaluation commit and Task-14 row 1 re-derives authority. No S7/caller ancestry input is exposed. |
| Task 5 P3b / P24 | PASS | `evaluate_p3b(s1_bytes,s3_bytes)` consumes the declared root/provenance token; `evaluate_p24(store,s3_bytes,*,evaluation_commit)` resolves the tracked artifact and calls the existing `validate_target_safety_artifact`. The current repository validator returns a validated artifact mapping with the `configuration_binding` fields the plan consumes. |
| Task 7 projection → Task 8 seal → Task 12 S10 → P5b | PASS for seal identity chain | Task-8 `SealRecord` fields match Task-12 S10 `seal_commit`, `seal_tree`, and `member_blob_ids`; P5b consumes those exact fields. Separate Task-7 scan-kind mismatch is SPL1-IF-01. |
| Task 9 B1/P9 ↔ Task 12 S11 ↔ Task 15 results | PASS for field/schema wiring | Task-9 `baseline_application_record` emits `constant/measured_sha256/applied/result`; Task 12 stores that object unchanged and Task 15 supplies `measurement["baseline"]` plus `measurement_subject_commit`. Portable positive-fixture reachability remains blocked by SPL1-GR-02. |
| Task 8 destination → Task 15 handoff → Task 16 adapter → Task 15 seal/measure | PASS for immediate in-memory handoff | The production stage API issues and immediately forwards a capability-bearing destination; `seal()` and `measure()` expose no caller projection/capture/path selector. Final retained Tier-1 consumption of N4a evidence is separately incomplete under SPL1-IF-02. |
| Task 10 P19 → Task 11 P20 → Task 13 P25 → Task 15 N7 closure | FAIL | P19/P25 signatures line up, but P20's field-type registry weakens several recorded Git-object identities to generic structured values; see SPL1-IF-03. |
| Task 14 Tier-1 → Task 12 S11 gate record → Task 15 results/package/CLI | FAIL | Final/read-only Tier-1 rows 2/4 consume a verifier N4a primitive record for which no retained producer/home exists; see SPL1-IF-02. Task-14 row-19 serialization also fails under SPL1-GR-01. |

### SPL1-IF-01 — Task 7 closed scan-kind contract omits a kind emitted by its producer

**Plan location:** Task 7 interface and `projection_scan_surfaces`, around plan lines 1942 and 2123–2146.

The interface declares:

```text
kind in {"TEXT","JSON","PLIST","NAME_SET","OPAQUE_BINARY"}
```

but `projection_scan_surfaces` emits:

```python
ScanSurface("Entitlements.blob", "PLIST_BLOB", ...)
```

and `_semantic_privacy_violation` contains a dedicated `PLIST_BLOB` branch. The producer therefore emits a value outside its own declared closed type vocabulary.

**Smallest correction:** either add `PLIST_BLOB` to the declared closed `ScanSurface.kind` vocabulary and test the exact set, or normalize the entitlement blob before surface construction and emit the already-declared `PLIST` kind.

### SPL1-IF-02 — final/read-only Tier-1 expects an N4a primitive record that no retained producer emits

**Plan locations:**
- Task 14 row table: row 2 requires the “verifier N4a handoff primitive record”; row 4 requires the signer-input digest from that same primitive record (around plan lines 3598 and 3600).
- Task 14 `load_tier1_context(store, *, evaluation_commit, package_commit=None, ledger_commit=None)` is the sole production context constructor and is specified to re-read governed subjects from Git.
- Task 15 `n4a_handoff()` stores the `BuildHandoffRecord` only in `self.artifacts["n4a"]` (around line 4003).
- Task 12 S11/S10 schemas and Task 13 ledger schemas contain no N4a handoff primitive record or signer-input digest.

The final package gate and read-only CLI call `evaluate_tier1_gate` with repository commits only. They cannot access Task-15's private in-memory `self.artifacts["n4a"]`. Thus rows 2 and 4 require data that no retained artifact/ledger producer supplies, and a fresh verifier cannot derive those rows from the stated production context.

**Smallest correction:** identify the already-authorized retained evidence home for the verifier-derived N4a primitive record/signer-input digest and wire its exact schema into the producer plus `load_tier1_context`. If Revision 7 provides no such retained home, do not invent one in implementation; the plan must instead revise the row derivation within governing authority or escalate for architecture/authority review.

### SPL1-IF-03 — P20 downgrades recorded Git object identities to generic structured values

**Plan locations:** Task 11 `EXACT_TYPED_FIELDS` / `WILDCARD_TYPED_FIELDS` and collector fallback, around plan lines 2960–3002; producer fields in Task 7 identity manifest and Task 12 S10/S11.

The collector explicitly falls back to:

```python
classification = (field_path[-1], "retained_structured_value")
```

for every known-schema scalar not listed in the typed registries. The registries type `seal_commit`, `seal_tree`, `member_blob_ids`, and `measurement_subject_commit`, but omit other recorded Git object identities produced by the plan, including representative examples:
- S9/identity `parent_commit` and nested authority-tuple object IDs;
- S10 `s0_commit` and `anchor_commit`;
- S10/S11 nested authority-tuple commit/blob IDs;
- measurement-record `seal_parent`.

Those values are therefore checked only by re-reading the structured artifact, rather than by the Git-object retention/reachability logic used for `commit_oid`, `tree_oid`, and `blob_oid`. That is inconsistent with the plan's stated total P20 closure over recorded evidence values and its own object-identity retention rule.

**Smallest correction:** make the closed field registry semantic and exhaustive for every Git OID-bearing path across S9/S10/S11/S12, classify each as the correct `commit_oid` / `tree_oid` / `blob_oid`, and add falsifiers for unreachable/orphan object identities outside the already-tested `seal_commit`/`seal_tree` pair.

## 3. Public production API fail-closed signature check

Result: **PASS** for the requested caller-control surfaces.

| Prohibited caller-control surface | Static result |
|---|---|
| caller ancestry/S7 for generation ordinal | PASS — `derive_generation_ordinal(store,evaluation_commit)`, `derive_authority(store,evaluation_commit)`, and `EvidenceDagRun.authority(self)` expose no ancestry/S7 selector. |
| caller expected B1 digest | PASS — production `evaluate_p7(s8_bytes)` has no expected-digest parameter; the plan contains no `expected_sha256` P7 surface. |
| caller recorded-value subset for P20 | PASS — `evaluate_p20(store,*,package_commit,seal_commit)` derives the domain internally. |
| caller retention/elision override for P20 | PASS — no public P20 value-list, mode, elision-binding, exemption, unbound-state, or durable-ref override parameter is exposed. |
| caller Tier-1 result/status map | PASS — `evaluate_tier1_gate(store,*,evaluation_commit,package_commit=None,ledger_commit=None)` has no row/status/result-map input; synthetic aggregation is explicitly private/test-only. |
| caller arbitrary N5 capture bytes/path | PASS — `EvidenceDagRun.measure(self)` takes no capture/path argument; `capture_s8_bytes(capture)` is explicitly a pure parser, not the production subject-selection API. |
| caller-selected build destination as authoritative evidence | PASS — `EvidenceDagRun.n4a_handoff(build_root,runtime_adapter)` issues the destination internally and forwards the exact capability-bearing object; it accepts no raw destination argument. |
| optional/missing ledger for P25 | PASS — `evaluate_p25(..., ledger_commit, generation_identity)` requires `ledger_commit`; unresolved/mismatched/missing ledger state maps fail-closed. |

## Terminal static-lint disposition

GREEN_REACHABILITY=FAIL
INTERFACE_CONSISTENCY=FAIL
PUBLIC_API_FAIL_CLOSED=PASS

FINDINGS=SPL1-GR-01,SPL1-GR-02,SPL1-GR-03,SPL1-IF-01,SPL1-IF-02,SPL1-IF-03

PLAN_CHANGED=NO
MATRIX_CHANGED=NO
