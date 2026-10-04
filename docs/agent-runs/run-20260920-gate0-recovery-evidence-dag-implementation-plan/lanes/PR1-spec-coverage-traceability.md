# PR1 — Spec-Coverage / Traceability Review Memo

**Verdict: `PR1_BLOCKED`**

**Lane identity**

| Field | Value |
|---|---|
| run_id | `run-20260920-gate0-recovery-evidence-dag-implementation-plan` |
| lane_id | `PR1-spec-coverage-traceability` |
| Lane branch | `agent/run-20260920-gate0-recovery-evidence-dag-implementation-plan/PR1-spec-coverage-traceability` |
| Plan freeze commit | `7e849a4f76060b05961c2b6041a267db6fb0f6bf` |
| Lane worktree | `<lane-root>/run-20260920-gate0-recovery-evidence-dag-implementation-plan/lanes/PR1-spec-coverage-traceability` |
| Write mode | `REVIEW_ONLY` — exactly one file (this memo) |
| Model contract | deepseek-flash / high — **not self-escalated**, no nested delegation |

---

## 1. Freeze identity verification

```
$ git -C . rev-parse 7e849a4f76060b05961c2b6041a267db6fb0f6bf
7e849a4f76060b05961c2b6041a267db6fb0f6bf
$ git -C . rev-parse 7e849a4f76060b05961c2b6041a267db6fb0f6bf:docs/superpowers/plans/2026-09-20-gate0-recovery-evidence-dag-implementation-plan.md
827ad4e19f56812562dc93376a36f33204800a8d          # == asserted blob
$ git -C . hash-object docs/superpowers/plans/2026-09-20-gate0-recovery-evidence-dag-implementation-plan.md
827ad4e19f56812562dc93376a36f33204800a8d          # worktree == freeze, byte-identical
$ shasum -a 256 docs/superpowers/plans/2026-09-20-gate0-recovery-evidence-dag-implementation-plan.md
2cedb5833f6f957ac842a216b028d828227d5c5c0ac4ba97f59eb2dc5779a51d
$ wc -l < docs/superpowers/plans/2026-09-20-gate0-recovery-evidence-dag-implementation-plan.md
4763
$ git -C . diff 7e849a4f76060b05961c2b6041a267db6fb0f6bf --stat
(empty)
```

Plan blob `827ad4e1…` ✅, 4763 lines ✅, worktree clean against the freeze ✅.

Certified spec subject:

```
$ git -C . rev-parse 9c9d1f7e63b7015cf628aadfd493210a430c02f7:docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
c2011ad8874a24d8d3459e20cf6d89d53472ccc1          # == asserted blob
$ git show 9c9d1f7e:…/2026-09-20-gate0-recovery-evidence-dag-design.md | wc -l
1494                                              # == plan's claim
$ … | shasum -a 256
c74615e36ab334f4e17e014336211a98e2c8eb09e45dd4215688324f04aafc1b  # == plan line 17
```

---

## 2. Mechanically re-derived spec counts (from the certified subject)

Rows counted as pipe-rows minus header minus separator. Script: `/tmp` scratch, no repo writes.

| Spec concept | Spec declares (§3.3 / §14.2) | **Mechanically counted** | Plan's assumption | Match |
|---|---|---|---|---|
| `TABLE-NODES` rows | 12 | **12** | 12 (`NODE_IDS` 12-tuple) | ✅ |
| `TABLE-STAGES` rows | 9 (`N0`…`N8`) | **9** | 9 (`STAGE_IDS`) | ✅ |
| `TABLE-EDGES` rows | 28 | **28** (ids 1–28) | 28 (`TABLE_EDGES`, `len==28` asserted) | ✅ |
| `TABLE-NONEDGES` rows | 3 | **3** | 3 | ✅ |
| `TABLE-PREDICATES` rows | 29 | **29 data rows / 29 ids** (31 raw pipe-rows incl. header+separator) | **31** (`assert len(...) == 31`, Self-Review A "29 rows across 31 ids") | ❌ **plan is wrong; spec carries 29** |
| `TABLE-CODES` rows | 29 | **29** | 29 | ✅ |
| `TABLE-VERIFICATION-CHECKS` rows | 21 (`V-1`…`V-21`) | **21** | `V-18` only, by design | ✅ |
| `TABLE-TIER1-GATE` rows | 21 (18 capability + 1 aggregate + 1 closure + 1 re-verification) | **21** (18/1/1/1) | 21 (`TIER1_ROWS`, kinds asserted 18/1/1/1) | ✅ |

Predicate ids present in the certified spec, exhaustively:

```
P1 P2 P3a P3b P4 P5a P5b P6 P7 P8 P9 P10 P11 P12 P13 P14 P15 P16 P17
P18a P18b P18c P19 P20 P21 P22 P23 P24 P25      -> 29 ids, 29 rows
```

**The task brief's premise of "31 predicate ids" is not carried by the certified spec.** 25 base ids
`P1`…`P25`, with `P3`→`P3a/P3b` (+1), `P5`→`P5a/P5b` (+1), `P18`→`P18a/P18b/P18c` (+2) = **29**. The
literal `31` is the raw markdown pipe-row count (29 data rows + 1 header + 1 separator). The plan has
codified this off-by-two as a hard assertion (§6, defect **A**).

Plan ↔ spec registry fidelity (the parts that *are* right):

* `PREDICATE_FAILURE_CODES`: 29 entries; id set == spec predicate id set; code set == `TABLE-CODES`
  set; predicate→code map **identical to the spec's §5.2 cells, zero diffs**.
* `TIER1_ROWS`: 21 rows; capability rows name exactly the spec's `(P…)` sets, row 19 = `("P22",)`,
  row 20 = `("P23",)`, row 21 = `()`.
* `NODE_RANKS` == spec §4.3 exactly (`S0`:0, `S1/S3/S4`:1, `S2`:2, `S7`:3, `S9`:4, `S8`:5, `S11`:6,
  `S12`:7, `S10`:8, `S13`:9; 10 distinct values).
* `S1_FIELDS` == spec §12.2 exactly (8 read roots + 2 dependency lists + `roots.output`; sorted keys,
  one trailing LF) — 11 fields.
* `MEASUREMENT_ONLY_DIGEST_KEYS` == spec §9.5's "exactly two members" ✅.
* `SPECIAL_SLOT_DISPOSITION` == spec §8.3 exactly: −1/−3/−5/−7 retained, −2 elided, **−4/−6 unbound
  all-zero** ✅.
* `FORBIDDEN_PERSONAL_CLASSES` (5) == spec §12.4's prohibited classes ✅.
* `FORBIDDEN_CLAIMS` (8) == spec §10.5's eight never-to-be-written sentences, verbatim ✅.
* `REFERENCE_CLASSES` (4) / `RESOLUTION_ARMS` (4) == spec §9.4 ✅.
* `DESIGN_DECISION_RECORD_ID` == spec §2.2 ✅.
* `B1_S8_EXTRACTION_SHA256` == spec §8.4 / §10.2 constant `c6e5d058…a0e4` ✅; `S8_EXTRACTION_BYTES = 768` ✅.

---

## 3. Per-requirement coverage table (`TABLE-PREDICATES` + `TABLE-TIER1-GATE`)

Mechanically produced: every `file::test` reference in the plan's *Implementation Traceability* table
(lines 239–305) was resolved against the actual `def test_…` definitions in the plan's Step-1 code
blocks (107 test functions across 17 task test files + the shared fixture task). "OK (Tn)" = the test
is defined in task *n* and in the file the row cites.

| Spec requirement | Owning task (plan) | Cited test | Resolves? | Owning-task impl present? |
|---|---|---|---|---|
| `TABLE-NODES` S0…S13 | 1, 6, 8, 12, 13 | `test_evidence_dag_constants.py`, `…_anchor.py`, `…_seal.py`, `…_results.py`, `…_package.py` | file-level ✅ | ✅ |
| `TABLE-STAGES` N0…N8 + sub-stage order | 15 | `test_evidence_dag_orchestrator.py` | file-level ✅ (4 defs) | ✅ |
| `TABLE-EDGES` / `TABLE-NONEDGES` rank discipline | 1, 15 | `test_edge_and_nonedge_tables_match_the_certified_design`; `test_stage_machine_refuses_out_of_order_transitions` | OK (T1); OK (T15) | ✅ |
| `P1` authority echo coherence | 4 | `test_evidence_dag_authority.py` | file-level ✅ | ✅ `evaluate_p1` |
| `P2` generation identity | 4 | `test_generation_identity_is_derived_and_collision_fails_closed` | OK (T4) | ✅ `evaluate_p2` — **test contradictory, defect C** |
| `P3a` render-input boundary | 5 | `test_p3a_fails_when_render_input_is_not_the_frozen_s1` | OK (T5) | ✅ `evaluate_p3a` |
| `P3b` write-root boundary | 5 | `test_p3b_fails_when_declared_root_disagrees_with_effective_root` | OK (T5) | ✅ `evaluate_p3b` |
| `P4` sign-time byte binding | 5 | `test_p4_fails_when_scratch_bytes_differ_from_s2` | OK (T5) | ✅ `evaluate_p4` |
| `P5a` seal freeze | 8 | `test_p5a_fails_when_projection_member_diverges_from_commit_object` | OK (T8) | ✅ `evaluate_p5a` |
| `P5b` post-seal identity home | 8, 12 | `test_evidence_dag_seal.py`, `test_evidence_dag_results.py::test_p5b_requires_commit_tree_and_member_blob_ids` | ⚠️ **file mis-cited** — def lives in `test_evidence_dag_seal.py` (T8) | ✅ `evaluate_p5b` |
| `P6` verifier-derived measurement subject | 8, 15 | `test_measurement_subject_is_the_seal_commit_and_no_path_argument` | OK (T8) | ✅ `evaluate_p6` |
| `P7` `B1` byte-exact on retained `S8` | 9 | `test_b1_uses_the_retained_bytes_with_an_injected_expected_value` | OK (T9) | ✅ `evaluate_p7` |
| `P8` exact `S8` retention + parsed equality | 9 | `test_parsed_equality_is_separate_from_byte_identity` | OK (T9) | ✅ `evaluate_p8` — **unguarded `extract_s8_bytes`, defect F** |
| `P9` baseline application record | 12 | `test_evidence_dag_results.py::test_p9_records_the_applied_b1_result` | ⚠️ **file+tasks mis-cited** — def lives in `test_evidence_dag_s8.py` (**T9**) | ✅ `evaluate_p9` (T9) |
| `P10` entitlement key closure | 3, 10 | `test_entitlement_key_closure_against_the_declared_allowlist` | OK (T3) | ❌ **no `evaluate_p10` exists; only helper `entitlement_key_closure` (wrong return type); not registered — gap G1** |
| `P11` signing-identity derived-value drift | 5, 7 | `test_p11_fails_on_prebuild_declared_bundle_identifier_drift` | OK (T7) | ✅ `evaluate_p11` |
| `P12` seal projection integrity (−4/−6 all-zero) | 7 | `test_evidence_dag_projection.py` | file-level ✅ (9 defs) | ✅ `evaluate_p12` — **tests reference non-existent members, defects D/E** |
| `P13` privacy projection scan | 7 | `test_p13_flags_forbidden_personal_classes_in_declared_members` | OK (T7) | ⚠️ `evaluate_p13` scans the opaque `CodeDirectory`, contra spec §12.4 item 8 |
| `P14` reproducibility byte equality | 12 | `test_p14_and_p15_encode_reproducibility_and_non_vacuity` | OK (T12) | ✅ |
| `P15` reproducibility non-vacuity | 12 | `test_p14_and_p15_encode_reproducibility_and_non_vacuity` | OK (T12) | ✅ |
| `P16` result finalization order | 12 | `test_p16_enforces_result_order_and_self_exclusion` | OK (T12) | ✅ |
| `P17` design-record record (per generation) | 4, 12 | `test_p17_requires_the_record_and_the_generations_own_acknowledgement` | OK (T12) | ✅ `evaluate_p17` |
| `P18a`/`P18b`/`P18c` anchor | 6 | `test_evidence_dag_anchor.py` | file-level ✅ (5 defs) | ✅ |
| `P19` reference closure | 10 | `test_evidence_dag_references.py` | file-level ✅ (5 defs) | ✅ `evaluate_p19` |
| `P20` retention closure | 11 | `test_evidence_dag_retention.py` | file-level ✅ (7 defs) | ⚠️ `evaluate_p20` — **Mode B cond. 3 unimplementable, defect M** |
| `P21` additive package | 13 | `test_evidence_dag_package.py` | file-level ✅ (4 defs) | ❌ **`evaluate_p21` omits `--diff-filter=MDRT`, defect G** |
| `P22` Tier-1 aggregate | 14 | `test_p22_is_the_conjunction_of_capability_rows` | OK (T14) | ✅ `evaluate_p22` |
| `P23` gate-coverage closure (non-recursive) | 14 | `test_p23_domain_excludes_itself_and_closes_over_every_other_predicate` | OK (T14) | ❌ **`evaluate_p23` guard set is capability-only, defect H** |
| `P24` envelope-reference acceptance | 5 | `test_p24_rejects_unknown_execution_mode_and_missing_target_safety_ref` | OK (T5) | ⚠️ `evaluate_p24` exists but **not registered — gap G2** |
| `P25` raw-discovery prohibition | 13 | `test_p25_rejects_raw_discovery_digest_in_package_or_ledger` | OK (T13) | ✅ `evaluate_p25` |
| `V-18` (implementation-side) | 11 | `test_v18_rejects_declared_selector_fields` | OK (T11) | ⚠️ **Class B only; Class A unmapped — gap G3** |
| `TABLE-CODES` 29 codes ↔ predicates | 1 | `test_predicate_and_code_registries_are_bijective` | OK (T1) | ❌ **defect A** |
| `TABLE-TIER1-GATE` rows 1–18 | 14 | `test_every_capability_row_has_a_named_check_and_expected_result` | OK (T14) | ✅ registry complete |
| `TABLE-TIER1-GATE` rows 19/20/21 | 14 | `test_row_kinds_partition_18_capability_1_aggregate_1_closure_1_reverification` | OK (T14) | ✅ |
| `S7`→`S9`→`S13` topology | 6, 8, 13 | `test_package_parents_are_anchor_then_seal_and_adds_result_paths` | OK (T13) | ❌ same P21 defect G |
| `B1` constant + §8.4/§8.5/§10.2 | 1, 3, 9 | `test_b1_constant_is_the_normative_value`; `test_code_directory_identity_is_the_sha256_of_the_directory_blob` | OK (T1); OK (T3) | ⚠️ T3 fixture broken, defect B |
| exact `S8` capture definition | 9 | `test_capture_is_the_stripped_plist_slice_plus_one_newline` | OK (T9) | ✅ |
| `parsed(S8) == parsed(EMBEDDED_ENTITLEMENT_PAYLOAD)` | 9 | `test_parsed_equality_is_separate_from_byte_identity` | OK (T9) | ✅ |
| `NON_LOAD_BEARING` payload→`S8` transform | 9 | `test_transform_is_inert_and_never_consulted_by_b1` | OK (T9) | ✅ |
| seven special slots incl. −4/−6 | 1, 3, 7 | `test_special_slot_disposition_is_exhaustive`; `test_special_slot_digests_match_named_preimages`; `test_p12_fails_closed_when_unbound_slot_minus_four_is_non_zero` | OK (T1); ⚠️ OK (T3) fixture broken; OK (T7) | ✅ |
| §12.4/§12.5/§12.6 privacy | 1, 7, 13 | `test_p13_flags_…`; `test_p25_rejects_raw_discovery_digest_…` | OK (T7); OK (T13) | ⚠️ §12.5/§12.6 are statements with no runtime home |
| §9.7 entitlement allowlist | 1, 3 | `test_entitlement_allowlists_match_the_governing_contract`; `test_entitlement_key_closure_against_the_declared_allowlist` | OK (T1); OK (T3) | ✅ constants; ⚠️ no predicate |
| §10.5 never-to-be-written sentences | 1 | `test_forbidden_personal_classes_and_claims_are_registered` | OK (T1) | ✅ |
| §16.2 two closure domains | Planning only, no runtime surface | — | declared gap | declared gap |
| **capability 1** derive authority tuple | 4 | `test_authority_tuple_is_derived_from_repository_authority` | OK (T4) | ✅ |
| **capability 2** frozen input passthrough | 5 | `test_s1_is_canonical_and_closed_over_the_renderer_effective_fields` | OK (T5) | ✅ |
| **capability 3** generation identity separation | 4 | `test_generation_identity_is_derived_and_collision_fails_closed` | OK (T4) | ✅ (test defect C) |
| **capability 4** sign-time byte binding | 5 | `test_p4_fails_when_scratch_bytes_differ_from_s2` | OK (T5) | ✅ |
| **capability 5** `O_EXCL` + seal + identity home | 8 | `test_evidence_dag_seal.py` | file-level ✅ | ✅ |
| **capability 6** verifier measurement from `S9` | 8 | `test_measurement_subject_is_the_seal_commit_and_no_path_argument` | OK (T8) | ✅ |
| **capability 7** exact `S8` retention + `B1` | 9 | `test_evidence_dag_s8.py` | file-level ✅ | ✅ |
| **capability 8** baseline application record | 12 | `test_evidence_dag_results.py::test_p9_records_the_applied_b1_result` | ⚠️ **file mis-cited** — def in `test_evidence_dag_s8.py` (T9) | ✅ (T9) |
| **capability 9** entitlement key closure | 3, 10 | `test_evidence_dag_macho.py`, `test_evidence_dag_references.py` | file-level ✅ | ❌ **gap G1 (no P10 predicate, unregistered → row 9 permanently NOT_OBSERVED)** |
| **capability 10** signing-identity derived-value | — | — | ❌ **MISSING from the plan's per-capability enumeration** (17 of 18 listed) | ✅ registry row 10 = `P11` exists; P11 row covers it |
| **capability 11** canonical projection + elision + privacy | 7 | `test_evidence_dag_projection.py` | file-level ✅ | ✅ |
| **capability 12** reproducibility equality + non-vacuity | 12 | `test_evidence_dag_results.py` | file-level ✅ | ✅ |
| **capability 13** result order + manifest record | 12 | `test_p16_enforces_result_order_and_self_exclusion` | OK (T12) | ✅ |
| **capability 14** anchor equality/immutability/recording | 6 | `test_evidence_dag_anchor.py` | file-level ✅ | ✅ |
| **capability 15** reference resolution incl. commit objects | 10 | `test_commit_and_tree_arm_resolves_from_the_object_database` | OK (T10) | ✅ |
| **capability 16** package retention + additivity | 11, 13 | `test_evidence_dag_package.py`, `test_evidence_dag_retention.py` | file-level ✅ | ❌ P21 defect G |
| **capability 17** envelope-reference acceptance | 5 | `test_p24_rejects_unknown_execution_mode_and_missing_target_safety_ref` | OK (T5) | ⚠️ gap G2 (unregistered → row 17 permanently NOT_OBSERVED) |
| **capability 18** raw-discovery prohibition | 13 | `test_p25_rejects_raw_discovery_digest_in_package_or_ledger` | OK (T13) | ✅ |
| **capability 19 (aggregate)** Tier-1 conjunction | 14 | `test_p22_is_the_conjunction_of_capability_rows` | OK (T14) | ✅ |
| **capability 20 (closure)** gate-coverage closure | 14 | `test_p23_domain_excludes_itself_and_closes_over_every_other_predicate` | OK (T14) | ❌ defect H |
| **row 21** `S9` later re-measurement | 14 | `test_row_21_reverifies_from_the_seal_tree_without_codesign` | OK (T14) | ✅ `reverification_row_21` |

**No cited test name is absent from the plan.** The three non-OK citations are file/task attribution
errors (P5b, P9 ×2), not missing tests. No test body is a placeholder (`TBD`/`TODO`/`pass`).

Representative quoted rows (task item 3):

> `| `P9` baseline application record | 12 | `test_evidence_dag_results.py::test_p9_records_the_applied_b1_result` |`
> — plan line 254. The test is actually defined at plan line 2716 inside **Task 9**,
> `tests/gate0/unit/test_evidence_dag_s8.py`, whose `evaluate_p9` is the implementation.

> `| `P10` entitlement key closure | 3, 10 | `test_evidence_dag_macho.py::test_entitlement_key_closure_against_the_declared_allowlist` |`
> — plan line 255. The owning code is plan line 1200 `def entitlement_key_closure(keys) ->
> tuple[frozenset[str], frozenset[str]]` — **not a predicate and never registered**.

> `| `P23` gate-coverage closure (non-recursive) | 14 | `test_p23_domain_excludes_itself_and_closes_over_every_other_predicate` |`

---

## 4. Named mechanisms — task + failing-without-it test?

| Mechanism | Implemented in | Test that fails without it | Verdict |
|---|---|---|---|
| **`A′` selected architecture, `OD-1(a)`-only** | no dedicated task; asserted in *Global Constraints* (line 39). Realized structurally: no branch selector, no supersession, no `STANDING`, no `generation_applicability` | Only Task 11 `evaluate_v18` + `test_v18_rejects_declared_selector_fields` — and that covers **Class B (retention selectors) only** | ⚠️ **partial — no guard for A′/V-18 Class A (gap G3)** |
| **`B1` and the exact constant** | Task 1 `B1_S8_EXTRACTION_SHA256`; Task 9 `evaluate_p7`/`CONSTANT` | `test_b1_constant_is_the_normative_value`; `test_b1_uses_the_retained_bytes_with_an_injected_expected_value` | ✅ value byte-exact vs §8.4/§10.2 |
| **Exact `S8` retention** | Task 9 (`S8_PACKAGE_PATH`, `evaluate_p8`, `extract_s8_bytes`) | `test_capture_is_the_stripped_plist_slice_plus_one_newline`; `test_parsed_equality_is_separate_from_byte_identity` | ⚠️ `evaluate_p8` raises on non-plist bytes (defect F) |
| **`parsed(S8) == parsed(EMBEDDED_ENTITLEMENT_PAYLOAD)`** | Task 9 (`evaluate_p8` compares `parse_entitlement_keys`) | `test_parsed_equality_is_separate_from_byte_identity` | ✅ kept distinct from byte identity |
| **`NON_LOAD_BEARING` transform** | Task 9 `payload_to_s8_reference`; **no gate row, no predicate, no registry entry** | `test_transform_is_inert_and_never_consulted_by_b1` | ✅ matches §8.4's "not required by `N8`" |
| **`P12` (incl. −4/−6 all-zero)** | Task 7 `evaluate_p12` (also fails `SEAL_PROJECTION_ELISION_INVALID` on `nSpecialSlots != 7`, D9) | `test_p12_holds_for_the_supported_schema`; `test_p12_fails_closed_when_unbound_slot_minus_four_is_non_zero` | ⚠️ impl correct; two sibling tests reference members that do not exist (D/E) |
| **`P17` per-generation design-record record** | Task 12 `evaluate_p17` (checks `decision_record_id`, digest, `acknowledged_at=="N1"` on both `S10` and `S11`) | `test_p17_requires_the_record_and_the_generations_own_acknowledgement` | ✅ |
| **`P20` two modes + exact 2-member closed set** | Task 11 `RETENTION_MODES` (2), `MEASUREMENT_ONLY_DIGEST_KEYS` = `{requirements_blob_sha256, cms_signature_blob_sha256}` (2, exact); no third mode; −4/−6 outside the domain | `test_measurement_only_set_is_exactly_two_members`; `test_unbound_slot_state_is_outside_p20_and_is_not_a_third_mode`; `test_p20_rejects_a_non_zero_unbound_slot` | ❌ **Mode B condition 3 (`proven-absent pre-image`) is not implemented** — `_preimage_exists` compares **SHA-256** evidence digests to **git SHA-1** blob ids, so it can never match (defect M); both Mode-A-refusal tests therefore fail |
| **`P22` aggregate** | Task 14 `evaluate_p22` over capability rows 1–18 | `test_p22_is_the_conjunction_of_capability_rows` | ✅ logic correct |
| **`P23` non-recursive closure** | Task 14 `evaluate_p23` with `set(ids) - {"P23"} - guarded` | `test_p23_domain_excludes_itself_and_closes_over_every_other_predicate` | ❌ guard set is `kind=="capability"` only ⇒ `P22` (named by aggregate row 19) is reported unguarded (defect H) |
| **`V-18`** | Task 11 `evaluate_v18` — name-token match over `FORBIDDEN_FIELD_TOKENS` (the spec's 5 canonical stems) + `_assert_closed_manifest` | `test_v18_rejects_declared_selector_fields` | ⚠️ **Class B only**; spec V-18 Class A (`od_1_reading`, `baseline_policy`, `supersession_permitted`, `generation_applicability`, `scope`, `STANDING`; no branch selector / supersession machinery in `TABLE-EDGES`, `TABLE-PREDICATES`, §6, `TABLE-CODES`) has **no implementation and no test** (gap G3) |
| **`S7`/`S9`/`S13` topology** | Task 6 `create_anchor` (`parent = S0`, exactly 4 paths), Task 8 `create_seal_commit` (`parent = S7`), Task 13 `create_evidence_package` (`parent = S9`) | `test_create_anchor_records_identity_and_exact_added_set`; `test_seal_commit_parents_the_anchor_and_records_member_blob_ids`; `test_package_parents_are_anchor_then_seal_and_adds_result_paths` | ⚠️ topology built; P21 half of the package test fails (G) |
| **Seven special slots incl. −4/−6 all-zero** | Task 1 `SPECIAL_SLOT_DISPOSITION`; Task 3 parser `special_slot_digests`; Task 7 `unbound_state`/`evaluate_p12` | `test_special_slot_disposition_is_exhaustive`; `test_special_slot_digests_match_named_preimages`; `test_p12_fails_closed_when_unbound_slot_minus_four_is_non_zero`; `test_unbound_slots_are_all_zero_and_code_slots_recompute` | ⚠️ disposition table ✅; parser tests broken by the fixture (defect B) |
| **Privacy §12.4/§12.5/§12.6** | Task 1 `FORBIDDEN_PERSONAL_CLASSES`; Task 7 `evaluate_p13`; Task 13 `evaluate_p25` (scan of every package path **+ ledger**) | `test_p13_flags_forbidden_personal_classes_in_declared_members`; `test_p25_rejects_raw_discovery_digest_in_package_or_ledger` | ⚠️ §12.4 ✅; §12.5/§12.6 are honest-statement sections with **no distinct runtime home**; `evaluate_p13` also scans the opaque `CodeDirectory`, contra §12.4 item 8 |
| **Reference resolution (4 classes / 4 arms)** | Task 10 `REFERENCE_CLASSES`, `RESOLUTION_ARMS`, `resolve_reference`, `evaluate_p19`; untagged ⇒ fails | `test_path_arm_resolves_inside_the_package_tree`, `test_blob_arm_resolves_a_path_independent_blob`, `test_commit_and_tree_arm_resolves_from_the_object_database`, `test_authority_arm_requires_the_full_tuple`, `test_p19_fails_on_dangling_and_untagged_references` | ✅ all four arms individually tested + closure |
| **Package additivity** | Task 13 `create_evidence_package` / `evaluate_p21` (per-hop + byte-identity of every `S7`/`S9` path in `S13`) | `test_p21_fails_on_modification_between_anchor_and_seal`; `test_p21_fails_when_seal_path_changes_between_seal_and_package` | ❌ implementation omits `--diff-filter=MDRT` (defect G) |
| **Entitlement allowlist constants** | Task 1 `ENTITLEMENT_PERMITTED_KEYS` (3) / `ENTITLEMENT_PROHIBITED_KEYS` (4) == §9.7 | `test_entitlement_allowlists_match_the_governing_contract`; `test_entitlement_key_closure_against_the_declared_allowlist` | ✅ constants; ❌ no predicate surface (G1) |

---

## 5. Spec widening

**No normative widening found in any task's runtime surface.** Specifically checked and clean:

* No new node, stage, sub-stage, rank or rank value: `NODE_IDS`/`STAGE_IDS`/`SUBSTAGE_IDS`/`NODE_RANKS`
  are strict echoes of spec §3.1/§4.1/§4.2/§4.3.
* No new predicate id beyond the spec's 29; no new failure code beyond `TABLE-CODES`'s 29 (registry is
  a **strict bijection** with the spec, verified cell-by-cell).
* No new gate row: `TIER1_ROWS` = the spec's 21 rows, 18/1/1/1, with the spec's exact `(P…)` sets.
* No producer-selectable branch: no `od_1_reading`, `baseline_policy`, `supersession_permitted`,
  `generation_applicability`, `scope` or `STANDING` field is introduced; `S3` keeps only the spec's
  producer-authored fields (`argv`, declared root, provenance token, `execution_mode`).
* `evaluate_p24` reuses the **existing** `macos_stage_b_v3_schema.EXECUTION_MODES`
  (`{"STAGE_A_AND_STAGE_B", "STAGE_B_NETWORK_EVIDENCE_ONLY"}`, verified present in the base repo at
  `src/gate0/feasibility/macos_stage_b_v3_schema.py:25`) rather than inventing a vocabulary.
* `canonical_text`/`canonical_bytes` (used by D1/D7) exist in the base tree
  (`src/gate0/canonical_json.py:22,28`) — no new dependency.

**Judgement of D1–D9** (plan lines 219–229):

| # | Decision | Judgement | Reasoning |
|---|---|---|---|
| D1 | `P2` hash = `sha256` over `canonical_bytes([...])` | **Internal choice** | Spec P2 writes `H(…)` without fixing `H` or the encoding. |
| D2 | `generation_ordinal` domain = ancestors of the evaluation point's **`S7`** commit | **Internal choice, but temporally incoherent** | Spec §7.2 requires the tuple to be derived **before `N1`**; `S7` is created at `N3` (§4.1). Also `derive_authority` defaults `ancestry_commit=None` ⇒ ordinal is **always 1** in the derived tuple, so nothing enforces the traversal in the main path. Not widening, but a real defect of the implementation home (see §7). |
| D3 | projection member file names | **Internal choice** | Spec §8.3 fixes only that a deterministic name exists per member. |
| D4 | `FORBIDDEN_PERSONAL_CLASSES` (5 classes) | **Internal choice, faithfully scoped** | Exactly the 5 classes §12.4 prohibits. |
| D5 | `PLACEHOLDER_TOKENS` for a plan-side scanner; V-20 not re-implemented | **Internal choice** | V-20 is a spec-document check over the spec's own text. |
| D6 | `IDENTITY_MANIFEST_FIELDS` names + JSON types | **Internal choice** | §8.2 enumerates the field set; §8.3 explicitly asserts no field cardinality. |
| D7 | `S1` canonical serialization | **Restatement, not a choice** | Byte-identical to §12.2's rule (UTF-8, no BOM, sorted keys, no insignificant whitespace, one trailing LF). |
| D8 | `P20` Mode B condition-3 universe | **Internal choice that breaks the rule** | Restricting to `git ls-files -s` blob ids is allowed, but the impl compares them to SHA-256 evidence digests ⇒ condition 3 is vacuous (defect M). |
| D9 | seal-schema scope (`nSpecialSlots == 7`, else `SEAL_PROJECTION_ELISION_INVALID`) | **Internal choice, faithfully scoped** | §8.3 says exactly this and introduces no new code. |

**One addition worth flagging as *not* widening but *not* spec-derived:** Task 1 pins
`PRESERVED_FIXTURE_CODE_DIRECTORY_SHA256` (plan line 463), a fixture measurement not carried by the
certified spec's §8.5 text. It is a test-side constant on the gitignored preserved fixture, so it adds
no normative surface — but it is another spec-silent constant in a plan whose Self-Review B claims
completeness.

---

## 6. Gate-1/2/3 leakage

**`GATE_LEAKAGE = NONE`.**

Term-by-term scan (`grep -ci`) over all 4763 lines: `ffmpeg` 2 / `ffprobe` 2 — only as the spec-mandated
`S1` read-root keys `roots.ffmpeg`, `roots.ffprobe` (§12.2); `model` 9 — only `roots.model`, "no model
download", "model weights"; `provider` 6, `network` 18, `media` 3, `archive` 3, `promotion` 3, `export` 2
— **all inside prohibition text** ("no provider/cloud call", "no Gate promotion", "no protected media",
"no network") except `export GATE0_PY` (a shell env var); `vector` 0, `cas` 3 — all three are `re.IGNORECASE` (×2) and the prose "In that case" (×1), i.e. **no
content-addressed-storage surface**, `sqlite` 0, `scheduler` 0, `asr` 0, `vdf` 0, `requests` 0, `urllib` 0;
`http` 3 — all the plist DTD URL **string literal** in the `NON_LOAD_BEARING` transform and the fixture
payload. `test_*` files contain no network client import.

Task 16 (the only task touching the build boundary) modifies `scripts/stage-b-build-app.sh:4–19` and is
explicitly gated: *"EXECUTION REQUIRES EXPLICIT IMPLEMENTATION-TURN AUTHORIZATION … uses a stubbed
`swift`/`codesign` shim on `PATH` and never build or sign a real bundle."* It is confined to `N4a`,
which the certified spec itself defines (§8.1). Not leakage into another gate.

The plan creates no persistence/CAS, no vector store, no UI, no export/render path, no scheduler, and
does not add any Evidence-DAG predicate to `V3_PREDICATE_ORDER` (line 208).

---

## 7. Internal consistency defects (the blockers)

These are the adversarial findings. Each is a Step-1 test that **cannot pass** against the plan's own
Step-3 implementation, or an implementation that cannot satisfy the spec's requirement — i.e. the plan's
own `GREEN` gates are unreachable as frozen. Two were confirmed by executing the plan's code verbatim in
a scratch interpreter.

**A — Task 1 predicate-registry count is 31 vs an implementation and spec of 29.** *(confirmed by execution)*

```python
def test_predicate_and_code_registries_are_bijective():
    codes = [C.PREDICATE_FAILURE_CODES[p] for p in C.EVIDENCE_DAG_PREDICATE_IDS]
    assert len(C.EVIDENCE_DAG_PREDICATE_IDS) == 31          # P1..P25 with P3a/P3b/P5a/P5b/P18a..c
    assert len(set(codes)) == len(codes) == 29             # TABLE-CODES has 29 rows
```

`PREDICATE_FAILURE_CODES` (plan lines 566–596) has **29** entries and
`EVIDENCE_DAG_PREDICATE_IDS = tuple(PREDICATE_FAILURE_CODES)`. Executed: `len == 31` → `False`,
`len == 29` → `True`. Step 4's "PASS (11 passed)" is unachievable; the only way to satisfy the assertion
as written is to invent two predicate ids the certified spec does not carry — i.e. spec widening.
Self-Review A ("all 29 rows across 31 ids", "Gap count: 0") propagates the same error.

**B — Task 3 `signed_image_builder` fixture cannot produce the values its own parser tests assert.** *(confirmed by execution)*

```python
value = b"\0" * 32 if (slot in (-4, -6) and not unbound_nonzero) else \
    hashlib.sha256(blob).hexdigest().encode()
cd[hash_offset + slot * 32:hash_offset + (slot + 1) * 32] = value
```

`.hexdigest().encode()` is **64 ASCII bytes**, slice-assigned into a **32-byte** slot ⇒ the `bytearray`
resizes. Executed: CodeDirectory length 852 → **1012** (Δ +160) while the declared `size` field stays
852. Also `ident_offset = 48` collides with the `teamOffset` field (read at CD offset 48): the field
reads `1869768494` and `_c_string` returns `""`. Consequences:

* `test_special_slot_digests_match_named_preimages` — parser reads
  `6539376539383130326237386261336633333538336165393531326534646232` but the test expects
  `0dd8b30af202f01b34f3706924fad77b5e0cb8561352b1720ed27d7a804bd194` → **FAIL**.
* `test_parser_reads_code_directory_fields` — `fields.team_identifier == "TEAMID1234"` → **FAIL**.
* `test_unbound_slots_are_all_zero_and_code_slots_recompute` — code slots are stored as 64-byte ASCII hex
  digests and the array is resized, so re-computation cannot match → **FAIL**.

(Step 4 claims "PASS (6 passed)" but **7** tests are defined — the task itself is internally miscounted.)

**C — Task 4 generation-identity test cannot reach `derive_authority` at all.** *(static, definitive)*

```python
second = authority_repo.create_commit(tree, (head,), "second")
later = derive_authority(authority_repo, second)
```

`tree` contains only `{"S10/result-manifest.json": manifest}`, so the 5 `AUTHORITY_PATHS` are absent at
`second`; `_resolve` raises `ValueError("AUTHORITY_PATH_UNRESOLVED:…")` → **uncaught FAIL**. Even if the
tree were complete, `evaluate_p2` recomputes with `ordinal = 1 + |recorded|` = 2 while
`later.generation_identity` used ordinal 1, so it returns `FAILED(GENERATION_IDENTITY_COLLISION)` — but
the test asserts `[0] == "SATISFIED"` → **FAIL**.

**D/E — Task 7 tests reference projection members that `build_projection` never creates.** *(static, definitive)*

```python
kinds = {member.slot: member.kind for member in projection.members}
assert kinds[-2] == "ELIDED_WITH_DIGEST"
...
for slot in (-4, -6):
    member = next(m for m in projection.members if m.slot == slot)
```

`build_projection` (plan lines 2214–2231) emits exactly 7 members with slots `None, -1, -3, None, None,
-5, -7` — no member carries `-2`, `-4` or `-6`. So `kinds[-2]` → `KeyError` and both `next(...)` calls →
`StopIteration`: `test_projection_retains_and_elides_exactly_the_designed_members` and
`test_unbound_slot_state_cannot_reference_a_preimage` both **FAIL**.

**F — Task 9/K `evaluate_p8` raises instead of failing closed on non-plist retained bytes.** *(static)*

```python
s8_bytes = store.read_bytes(package_commit, S8_PACKAGE_PATH)
if extract_s8_bytes(s8_bytes) != s8_bytes:   # extract_s8_bytes raises ValueError("S8_SLICE_ABSENT")
```

`extract_s8_bytes` raises when `<?xml`/`</plist>` is absent, and nothing catches it. Both
`test_p8_fails_when_the_exact_s8_bytes_are_not_retained` (Task 9, stores `b"parsed-only-record"`) and
`test_s8_byte_mismatch_and_parsed_entitlement_mismatch_are_distinct_codes` (Task 17, stores
`b"not-the-retained-slice"`) assert the code `S8_NOT_RETAINED_EXACTLY` and instead get a `ValueError`.

**G — P21 omits the spec's `--diff-filter=MDRT`, so no additive package can pass.** *(static, definitive)*

Spec P21: "`git diff --diff-filter=MDRT --name-only` is empty for `S7`..`S9`, `S9`..`S13` and
`S7`..`S13`". Plan:

```python
for left, right in ((anchor_commit, seal_commit), (seal_commit, package_commit),
                    (anchor_commit, package_commit)):
    if store.diff_name_status(left, right):
        return failed("EVIDENCE_PACKAGE_NOT_ADDITIVE", ...)
```

`GitObjectStore.diff_name_status` runs plain `git diff --name-status -z left right` (plan line 834) —
**no filter** — and returns `{"path": "A"}` for additions (Task 2's own test asserts `"b.txt": "A"`).
An additive package necessarily *adds* paths, so the dict is non-empty and P21 fails for every legitimate
package. Breaks `test_package_parents_are_anchor_then_seal_and_adds_result_paths` (Task 13) and
`test_post_seal_mutation_is_caught_per_hop` (Task 17), each of which asserts `[…][0] == "SATISFIED"`.
It also makes Tier-1 capability row 16 (P20, P21) permanently unsatisfiable.

**H — P23's guard set excludes the aggregate row, so the closure predicate fails on a conformant table.** *(confirmed by execution)*

```python
guarded = {pred for row in rows if row["kind"] == "capability" for pred in row["predicates"]}
unguarded = sorted(set(predicate_ids) - {"P23"} - guarded)
```

Capability rows cover 27 of 29 ids; `P22` is named only by the **aggregate** row 19, so it is returned
unguarded. Executed against the plan's own `TIER1_ROWS`: result
`('FAILED', 'P22', 'GATE_COVERAGE_INCOMPLETE')`, while
`test_p23_domain_excludes_itself_and_closes_over_every_other_predicate` asserts
`== ("SATISFIED", None, None)` → **FAIL**. Spec P23's domain excludes only `P23` itself, and row 19
names `P22`; the implementation is wrong (or the test's expectation is, in which case P23 is not tested
at all).

**I — the predicate registry does not cover the certified predicate set.** *(static, definitive)*

`test_registry_covers_every_certified_predicate_id` asserts
`set(REGISTRY) == set(EVIDENCE_DAG_PREDICATE_IDS)`. Two independent failures:

1. `REGISTRY` is a module-level `{}` populated lazily by `_register_all()`, which is called only inside
   `evaluate_tier1_gate()`. The assertion runs before any such call ⇒ `set() != 29 ids` → **FAIL**.
2. Even when populated, `register_predicates` (plan lines 4164–4188) registers only **25** ids:
   `P1, P2, P3a, P3b, P4, P5a, P5b, P6, P7, P8, P9, P11, P12, P13, P14, P15, P16, P17, P18a, P18b, P18c,
   P19, P20, P21, P25`. **`P10`, `P22`, `P23`, `P24` are never registered.**

**M — P20 Mode B condition 3 ("proven-absent pre-image") is unimplementable as coded, and both of its tests fail.** *(static + environment check)*

```python
def _preimage_exists(store, digest, *, package_commit, anchor_commit) -> bool:
    for commit in (package_commit, anchor_commit):
        for path in store.list_tree(commit):
            if store.blob_at(commit, path) == digest:
                return True
    for commit, blob_id in store.tracked_blob_ids(anchor_commit).items():
        if blob_id == digest:
            return True
    return False
```

`store.blob_at` returns a **git SHA-1** blob id (40 hex; verified in this environment: default
`init.defaultObjectFormat` is unset, `git hash-object` → `45b983be…57` while
`sha256(b"hi\n")` = `98ea6e4f…e4`), whereas `P20`'s recorded values are **SHA-256** digests (64 hex).
The comparison can never be true, so condition 3 is vacuous and Mode B is granted for any of the two
closed keys with a matching elision binding. Consequently
`test_mode_b_is_refused_when_a_retained_preimage_exists` (Task 11) and
`test_retention_laundering_and_missing_evidence_stay_closed` (Task 17) — both asserting
`assign_retention_mode(...) is None` — **FAIL**, and the spec's anti-laundering guarantee for Mode B is
not implemented. (D8's stated universe is fine; the equality domain is wrong.)

**N — bookkeeping: Step-4/Step-5 expected test counts do not match the Step-1 code.** Declared
per-task `def test_` counts vs "Expected: PASS (N passed)": Task 3 **7 vs 6**, Task 9 **7 vs 8**,
Task 12 **4 vs 5**. The cumulative ladder (…1119, 1126, 1133) also skips Task 16's 3 tests
(1126 + 3 + 7 = 1136, not 1133), and the total code contains **107** new tests where the ladder adds
**105**. Non-blocking on its own, but exactly the "task/test matrix inconsistency" class.

**O — write-scope contradiction between Task 16 and the plan's own File Structure.** The *Modify* table
(lines 190–196) lists only `tests/gate0/conftest.py`, `scripts/stage-b-build-app.sh` and `.gitignore`,
and *Leave unchanged (explicitly)* (line 206) says "**every existing test file**". Task 16 Step 5
(lines 4440–4451) instead authorizes editing the pre-existing
`tests/gate0/unit/test_stage_b_build_script.py` ("update that test in this task") and includes it in the
`git add` list. A child implementation lane following the File Structure table would be forbidden from
making the edit Task 16 requires.

---

## 8. Residual gap list

**Load-bearing requirements with no implementation home**

* **G1 — `P10` (entitlement key closure) has no predicate implementation.** No `evaluate_p10` exists
  anywhere in the plan. The only code is `entitlement_key_closure(keys) -> tuple[frozenset, frozenset]`
  (Task 3), which returns a tuple of key sets, not a `PredicateResult`, and is never registered. Spec
  Tier-1 capability row 9 names `P10`; `evaluate_tier1_gate` reads `REGISTRY["P10"]`, so **row 9 is
  permanently `NOT_OBSERVED`** and `P22` can never be `SATISFIED`.
* **G2 — `P24` is implemented (`evaluate_p24`, Task 5) but never registered**, so **Tier-1 row 17 is
  permanently `NOT_OBSERVED`** and `P22` can never be `SATISFIED`. (Same for `P22`/`P23`'s absence from
  `REGISTRY`, which breaks only the registry-coverage test.)
* **G3 — `V-18` Class A (security-branch selectors) is unmapped.** No task implements or tests the
  prohibition on `od_1_reading`, `baseline_policy`, `supersession_permitted`, `generation_applicability`,
  `scope`, `STANDING`, or on branch-selector/supersession machinery in `TABLE-EDGES`,
  `TABLE-PREDICATES`, §6 and `TABLE-CODES`. Only Class B is implemented. `A′`/`OD-1(a)`-only therefore
  has no behavioural guard.
* **§12.5/§12.6** (honest statement of what is not retained; scope of the guarantee and the `MB-13`
  historical residual) are bundled into the §12.4 traceability row and have **no distinct runtime home**
  and no distinct test. This is arguably correct (they are statements), but the row implies coverage.
* **`§16.2`** two deterministic closure domains are explicitly declared "Planning only" with no runtime
  surface — a self-declared gap, consistent with the spec (§16.2's instrument is deliberately not a
  `TABLE-VERIFICATION-CHECKS` row).

**Predicates / gate rows with no passing test as frozen**

* `P2` (defect C), `P8` (defect F), `P10` (G1/no predicate), `P12` (defects D/E), `P20` (defect M),
  `P21` (defect G), `P23` (defect H) — see §7.
* Gate rows **9** (P10) and **17** (P24): unsatisfiable ⇒ `P22` (`GENERATION_B_TIER1_GATE_UNMET`)
  structurally unreachable, which contradicts the plan's own Task 17 Step 5 expectation that
  `tier1-gate` "prints `NOT_OBSERVED` and exits `20` (capabilities absent at this base)". The correct
  diagnosis is not "capabilities absent at this base" but "two capabilities are not implemented".
* The plan's **per-capability enumeration** in *Implementation Traceability* (lines 285–304) lists
  **17** of the spec's 18 capability rows — **spec gate row 10 (signing-identity derived-value, `P11`) is
  missing** from that enumeration. `P11` itself is still covered by line 256 and by gate row 10 in
  `TIER1_ROWS`, so this is a documentation incompleteness, not a coverage hole.

**The plan's `Gap count: 0` (Self-Review A) is not supported.** Written as "(all 29 rows across 31 ids)"
it is also arithmetically inconsistent with the certified spec and with its own Step-3 code.

---

## 9. Envelope

```
PR1_VERDICT = PR1_BLOCKED
PLAN_BLOB   = 827ad4e19f56812562dc93376a36f33204800a8d
PLAN_SHA256 = 2cedb5833f6f957ac842a216b028d828227d5c5c0ac4ba97f59eb2dc5779a51d
PLAN_LINES  = 4763
SPEC_SUBJECT = 9c9d1f7e63b7015cf628aadfd493210a430c02f7
SPEC_BLOB    = c2011ad8874a24d8d3459e20cf6d89d53472ccc1
SPEC_LINES   = 1494

UNMAPPED_LOAD_BEARING_REQUIREMENTS = P10 (no evaluate_p10; Tier-1 capability row 9 unsatisfiable);
  P24 (implemented but unregistered; Tier-1 capability row 17 unsatisfiable);
  V-18 Class A (security-branch selector class: od_1_reading, baseline_policy,
  supersession_permitted, generation_applicability, scope, STANDING; no branch-selector /
  supersession-machinery check over TABLE-EDGES, TABLE-PREDICATES, §6, TABLE-CODES);
  §12.5 / §12.6 (statement sections with no distinct runtime home);
  §16.2 (self-declared planning-only)

UNMAPPED_PREDICATES = NONE (all 29 predicate ids carry a traceability row naming an owning task and a
  test that exists in the plan; P10's row names a test that exists but exercises a non-predicate helper)

UNMAPPED_TIER1_GATE_ROWS = 10 (P11) — absent from the plan's per-capability enumeration only; P11 is
  separately owned (Task 7) and present in TIER1_ROWS, so this is a documentation omission, not a
  coverage hole. Rows 9 (P10) and 17 (P24) are enumerated but unsatisfiable (see above).

SPEC_WIDENING = NONE (no new node/stage/sub-stage/rank/predicate/failure code/gate row/producer-selectable
  branch; D1–D9 all judged internal implementation choices except D2 and D8, which are internal choices
  whose implementation is defective rather than widening)

GATE_LEAKAGE = NONE

MATERIAL_BLOCKERS =
  A. Task 1 test asserts len(EVIDENCE_DAG_PREDICATE_IDS) == 31; implementation and certified spec are 29
     (executed). Satisfying it as written would add two non-spec predicate ids.
  B. Task 3 conftest signed_image_builder stores 64-byte ASCII hexdigests into 32-byte CodeDirectory
     digest slots (bytearray 852->1012, declared size stale) and collides ident_offset with teamOffset
     (executed): 3 of 7 parser tests cannot pass.
  C. Task 4 test_generation_identity_is_derived_and_collision_fails_closed cannot pass: derive_authority
     raises AUTHORITY_PATH_UNRESOLVED at `second`, and evaluate_p2 would return FAILED where the test
     asserts SATISFIED.
  D/E. Task 7 tests index projection.members at slots -2/-4/-6, which build_projection never creates
     (KeyError / StopIteration).
  F. evaluate_p8 calls extract_s8_bytes unguarded, so non-plist retained bytes raise ValueError instead of
     returning S8_NOT_RETAINED_EXACTLY (breaks a Task 9 and a Task 17 test).
  G. evaluate_p21 uses unfiltered git diff --name-status (no --diff-filter=MDRT, contra spec P21), so no
     additive package can satisfy P21 (breaks Task 13 and Task 17 tests; Tier-1 row 16 unsatisfiable).
  H. evaluate_p23 guards only capability rows, so P22 (named by aggregate row 19) is reported unguarded:
     returns ('FAILED','P22','GATE_COVERAGE_INCOMPLETE') where the test asserts SATISFIED (executed).
  I. test_registry_covers_every_certified_predicate_id cannot pass: REGISTRY is empty at assertion time,
     and register_predicates omits P10, P22, P23, P24 (25 of 29 registered).
  M. P20 Mode B condition 3 is not implemented: _preimage_exists compares SHA-256 evidence digests to git
     SHA-1 blob ids, so the proven-absent-pre-image arm is vacuous and both Mode-A-refusal tests fail.
  N. Step-4 expected pass counts disagree with the Step-1 code (Task 3: 6 vs 7; Task 9: 8 vs 7;
     Task 12: 5 vs 4); the cumulative ladder skips Task 16's 3 tests and totals 105 vs 107 actual tests.
  O. Task 16 authorizes editing the pre-existing tests/gate0/unit/test_stage_b_build_script.py, which the
     plan's own File Structure table and "Leave unchanged (explicitly)" list forbid.
  => The plan's own RED/GREEN gates are unreachable as frozen in at least Tasks 1, 3, 4, 7, 9, 11, 13, 14,
     15 and 17. The plan's Self-Review claim "Gap count: 0" is not supported. A remediation generation
     (plan revision) is required before this plan can be accepted for implementation.

EFFECTIVE_MODEL = deepseek-flash (reasoningEffort=high), observed from this session's own metadata at
  <user-home>/.dsh/sessions/<repo-slug>/a4a5c4d4-147d-4aa0-8ae3-b86c02dca077/session.v3.jsonl.zstd
  (fields "model": "deepseek-flash", "reasoningEffort": "high"); matches the assigned contract.
```

---

### Method and limits

* Read-only, local `git` reads only; no build, no signing, no probe, no network, no dependency install.
* Spec and plan rows were extracted and counted mechanically (scratch dir `/tmp/pr1.0rUhwD`, outside the
  repository); the plan's own Task 1 / Task 3 fixture / Task 14 code was executed verbatim in a scratch
  CPython to confirm defects A, B and H. Defects C, D, E, F, G, I, M are established by direct reading of
  the plan's own code (no execution needed for the conclusion).
* I did not implement or repair anything. No file in the worktree other than this memo was created or
  modified; the plan was not touched.
