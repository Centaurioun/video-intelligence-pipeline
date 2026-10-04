# Gate-0 Rev15 Pre-Review Mechanical-Correction Design Ruling — Revision 16

**Decision record:** `GATE0-REV15-PRE-REVIEW-MECHANICAL-CORRECTION-DESIGN-RULING-2026-09-23`  
**Role:** successor architecture/specification authority record for one forward-only Revision-16 mechanical count/self-consistency correction.  
**Authority limit:** architecture/specification correction only. This record is not implementation authorization, an implementation plan, runtime policy, profile-freeze authorization, build/sign authorization, Generation-B authorization, live Stage-B authorization, provider/model authorization, dependency-install authorization, protected-media authorization, Gate promotion, or cryptographic owner attestation.

## 1. Formal decision-record identity

The table below is normative. The labelled canonical JSON projection immediately following it MUST contain exactly the same field-name set and typed values. Missing, added or changed fields invalidate the projection.

| Field | Value |
|---|---|
| `decision_record_id` | `GATE0-REV15-PRE-REVIEW-MECHANICAL-CORRECTION-DESIGN-RULING-2026-09-23` |
| `record_class` | `DESIGN_AUTHORITY_RECORD` |
| `decision_scope` | `REPOSITORY_LOCAL_GATE0_REV16_REV15_PRE_REVIEW_MECHANICAL_CORRECTION_ONLY` |
| `decision_time` | `2026-09-23` |
| `authority` | `EXPLICIT_OWNER_USER_DELEGATION_ARCHITECTURE_SPECIFICATION_CONVERGENCE_ONLY` |
| `authority_evidence_class` | `EXPLICIT_CURRENT_OWNER_DELEGATION_ARCHITECTURE_SPECIFICATION_CORRECTION_ONLY+DURABLY_RECORDED_OWNER_DECISIONS+INDEPENDENT_RR14_MODERATOR_CONVERGENCE+BINDING_REV15_PRE_REVIEW_MECHANICAL_BLOCKER+REPOSITORY_RESOLVABLE` |
| `supersedes` | `GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20` |
| `supersession_scope` | `REVISION_16_REV15_PRE_REVIEW_MECHANICAL_COUNT_SELF_CONSISTENCY_AND_DIRECTLY_DEPENDENT_PROVISIONS_ONLY` |
| `governed_spec_path` | `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` |
| `governed_spec_blob` | `3f5afcee6fd001d692367cf75c4949efabf6af3a` |
| `review_subject_predecessor` | `55b3375c841820f0b5f88d35f7c9a184d1cd7635` |
| `predecessor_revision_id` | `REVISION 15 — RR14 SPECIFICATION-CLOSURE SUCCESSOR` |
| `predecessor_spec_blob` | `78dbd0d5bd72a3bd1430c7fc52dec289b12dfe8f` |
| `predecessor_successor_record_id` | `GATE0-RR14-SPECIFICATION-CLOSURE-REMEDIATION-DESIGN-RULING-2026-09-22` |
| `predecessor_successor_record_path` | `docs/gates/gate0/rulings/2026-09-22-rr14-specification-closure-remediation-design-ruling.md` |
| `predecessor_successor_record_blob` | `a4f6eec5e315a7b377dd2f76edd6127e03a3a57b` |
| `pre_review_blocker_commit` | `9bda1d56d37f6596e6744dc85b50fdb17194e43a` |
| `pre_review_blocker_path` | `docs/agent-runs/run-20260922-gate0-rev15-independent-review-v1/pre-review-mechanical-intake-blocker.md` |
| `pre_review_blocker_blob` | `0678e5b3ca3bdf8203e187eafb0acf6fdac08be0` |
| `pre_review_blocker_finding_id` | `PR15-F01-ADVERSARIAL-ROW-COUNT-SELF-INCONSISTENCY` |
| `correction_kind` | `MECHANICAL_COUNT_SELF_CONSISTENCY_ONLY` |
| `rr14_moderator_convergence_commit` | `0e44fa59022fd22c833539211f9dbaf63af8510d` |
| `rr14_moderator_convergence_path` | `docs/agent-runs/run-20260922-gate0-rev14-independent-review-v1/moderator-convergence-and-rev15-direction.md` |
| `rr14_moderator_convergence_blob` | `3aa01a6aa09230962180770b58792feb9028530f` |
| `option_a_owner_decision_id` | `GATE0-RR11-DEPENDENCY-CLOSURE-OWNER-DECISION-2026-09-22` |
| `option_a_owner_decision_commit` | `164bec97f720683504bc740c6b4a0abccc85def9` |
| `option_a_owner_decision_path` | `docs/agent-runs/run-20260922-gate0-rev11-independent-review-v1/owner-approved-architecture-decision.md` |
| `option_a_owner_decision_blob` | `0e4bfa5acb8791dbb9c032d7668fb3e2d6a6eada` |
| `a2r_owner_decision_id` | `GATE0-RR12-A2R-SEED-AUTHORITY-OWNER-DECISION-2026-09-22` |
| `a2r_owner_decision_commit` | `3f8f2fa98d97f8720c4a1a9687dcaab5a29225cd` |
| `a2r_owner_decision_path` | `docs/agent-runs/run-20260922-gate0-rev12-independent-review-v1/owner-approved-a2r-seed-authority-decision.md` |
| `a2r_owner_decision_blob` | `591c525ce8d517d8d44e2fa9f8803a19167c2102` |
| `m1r_owner_decision_id` | `GATE0-RR13-M1R-RUNTIME-CLOSURE-OWNER-DECISION-2026-09-22` |
| `m1r_owner_decision_commit` | `e7c3bb00fe6133d709506ab441ea1489bc20eaa8` |
| `m1r_owner_decision_path` | `docs/agent-runs/run-20260922-gate0-rev13-independent-review-v1/owner-approved-m1r-runtime-closure-decision.md` |
| `m1r_owner_decision_blob` | `ccd39d7f31241514e50156a8a68a4d7765d079d2` |
| `dependency_architecture` | `G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1` |
| `seed_authority` | `G0-SEED-AUTHORITY-A2R-FROZEN-NATIVE-RUNTIME-PROFILE-V1` |
| `runtime_closure_refinement` | `G0-A2R-M1R-PERMISSION-NATIVE-CLOSURE-KEG-ROOT-V1` |
| `python_base_runtime_root_identity` | `PYTHON_BASE_RUNTIME_ROOT_V1` |
| `generation_namespace_identity` | `GENERATION_NAMESPACE_V1` |
| `run_scoped_venv_root_identity` | `RUN_SCOPED_VENV_ROOT_V1` |
| `python_native_runtime_closure_format` | `PYTHON_NATIVE_RUNTIME_CLOSURE_V1` |
| `python_native_closure_baseline` | `NOT_OBSERVED` |
| `generation_b_eligibility` | `BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE` |
| `ffmpeg_keg_root_identity` | `HOMEBREW_FFMPEG_KEG_ROOT_V1` |
| `macho_container_slice_policy` | `MACHO_CONTAINER_SLICE_POLICY_V1` |
| `macho_load_command_policy` | `MACHO_LOAD_COMMAND_POLICY_V1` |
| `macho_load_command_structure_table` | `TABLE-MACHO-LOAD-COMMAND-STRUCTURE-V1` |
| `optional_tool_seed_registry_v1` | `[]` |
| `python_profile` | `CPython-3.14.7/arm64/python@3.14` |
| `python_executable_sha256` | `87d4df53fd91304be5bac391fb204643c36b7df2023c04a0953bcbc7d4fdf634` |
| `python_lock_path` | `requirements/gate0-macos-stage-a.lock` |
| `python_lock_sha256` | `d20752c0a55fa9552303bce6372fdb2172934bd95ec21e26463af997d77adfbc` |
| `ffmpeg_profile` | `FFmpeg-9.0.1/arm64` |
| `ffmpeg_executable_sha256` | `9f5ddd4f8b36eb07b0c5d60ab6ea1e618bedd70bc45feab82b4dc23be1596ad1` |
| `ffprobe_profile` | `FFprobe-9.0.1/arm64` |
| `ffprobe_executable_sha256` | `0ecd5e1affb1466b129b4f65bee261e9ab625c4d4a2e7c3e9089f63d44808605` |
| `supported_execution_architecture` | `arm64` |
| `od_1_successor` | `OD_1_B_ONLY` |
| `historical_b1_future_pass_condition` | `false` |
| `c2_amendment_required` | `false` |
| `runtime_policy_decision` | `SEPARATE_FUTURE_PRE_EXECUTION_ARTIFACT` |
| `implementation_authorized` | `false` |
| `implementation_plan_modification_authorized` | `false` |
| `profile_freeze_measurement_authorized` | `false` |
| `venv_provisioning_authorized` | `false` |
| `dependency_install_authorized` | `false` |
| `build_sign_authorized` | `false` |
| `generation_b_authorized` | `false` |
| `live_stage_b_authorized` | `false` |
| `provider_model_activity_authorized` | `false` |
| `dependency_download_authorized` | `false` |
| `protected_media_authorized` | `false` |
| `gate_promotion_authorized` | `false` |
| `cryptographic_owner_attestation_claimed` | `false` |

**Canonical machine-readable projection:**

```json
{
  "decision_record_id": "GATE0-REV15-PRE-REVIEW-MECHANICAL-CORRECTION-DESIGN-RULING-2026-09-23",
  "record_class": "DESIGN_AUTHORITY_RECORD",
  "decision_scope": "REPOSITORY_LOCAL_GATE0_REV16_REV15_PRE_REVIEW_MECHANICAL_CORRECTION_ONLY",
  "decision_time": "2026-09-23",
  "authority": "EXPLICIT_OWNER_USER_DELEGATION_ARCHITECTURE_SPECIFICATION_CONVERGENCE_ONLY",
  "authority_evidence_class": "EXPLICIT_CURRENT_OWNER_DELEGATION_ARCHITECTURE_SPECIFICATION_CORRECTION_ONLY+DURABLY_RECORDED_OWNER_DECISIONS+INDEPENDENT_RR14_MODERATOR_CONVERGENCE+BINDING_REV15_PRE_REVIEW_MECHANICAL_BLOCKER+REPOSITORY_RESOLVABLE",
  "supersedes": "GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20",
  "supersession_scope": "REVISION_16_REV15_PRE_REVIEW_MECHANICAL_COUNT_SELF_CONSISTENCY_AND_DIRECTLY_DEPENDENT_PROVISIONS_ONLY",
  "governed_spec_path": "docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md",
  "governed_spec_blob": "3f5afcee6fd001d692367cf75c4949efabf6af3a",
  "review_subject_predecessor": "55b3375c841820f0b5f88d35f7c9a184d1cd7635",
  "predecessor_revision_id": "REVISION 15 — RR14 SPECIFICATION-CLOSURE SUCCESSOR",
  "predecessor_spec_blob": "78dbd0d5bd72a3bd1430c7fc52dec289b12dfe8f",
  "predecessor_successor_record_id": "GATE0-RR14-SPECIFICATION-CLOSURE-REMEDIATION-DESIGN-RULING-2026-09-22",
  "predecessor_successor_record_path": "docs/gates/gate0/rulings/2026-09-22-rr14-specification-closure-remediation-design-ruling.md",
  "predecessor_successor_record_blob": "a4f6eec5e315a7b377dd2f76edd6127e03a3a57b",
  "pre_review_blocker_commit": "9bda1d56d37f6596e6744dc85b50fdb17194e43a",
  "pre_review_blocker_path": "docs/agent-runs/run-20260922-gate0-rev15-independent-review-v1/pre-review-mechanical-intake-blocker.md",
  "pre_review_blocker_blob": "0678e5b3ca3bdf8203e187eafb0acf6fdac08be0",
  "pre_review_blocker_finding_id": "PR15-F01-ADVERSARIAL-ROW-COUNT-SELF-INCONSISTENCY",
  "correction_kind": "MECHANICAL_COUNT_SELF_CONSISTENCY_ONLY",
  "rr14_moderator_convergence_commit": "0e44fa59022fd22c833539211f9dbaf63af8510d",
  "rr14_moderator_convergence_path": "docs/agent-runs/run-20260922-gate0-rev14-independent-review-v1/moderator-convergence-and-rev15-direction.md",
  "rr14_moderator_convergence_blob": "3aa01a6aa09230962180770b58792feb9028530f",
  "option_a_owner_decision_id": "GATE0-RR11-DEPENDENCY-CLOSURE-OWNER-DECISION-2026-09-22",
  "option_a_owner_decision_commit": "164bec97f720683504bc740c6b4a0abccc85def9",
  "option_a_owner_decision_path": "docs/agent-runs/run-20260922-gate0-rev11-independent-review-v1/owner-approved-architecture-decision.md",
  "option_a_owner_decision_blob": "0e4bfa5acb8791dbb9c032d7668fb3e2d6a6eada",
  "a2r_owner_decision_id": "GATE0-RR12-A2R-SEED-AUTHORITY-OWNER-DECISION-2026-09-22",
  "a2r_owner_decision_commit": "3f8f2fa98d97f8720c4a1a9687dcaab5a29225cd",
  "a2r_owner_decision_path": "docs/agent-runs/run-20260922-gate0-rev12-independent-review-v1/owner-approved-a2r-seed-authority-decision.md",
  "a2r_owner_decision_blob": "591c525ce8d517d8d44e2fa9f8803a19167c2102",
  "m1r_owner_decision_id": "GATE0-RR13-M1R-RUNTIME-CLOSURE-OWNER-DECISION-2026-09-22",
  "m1r_owner_decision_commit": "e7c3bb00fe6133d709506ab441ea1489bc20eaa8",
  "m1r_owner_decision_path": "docs/agent-runs/run-20260922-gate0-rev13-independent-review-v1/owner-approved-m1r-runtime-closure-decision.md",
  "m1r_owner_decision_blob": "ccd39d7f31241514e50156a8a68a4d7765d079d2",
  "dependency_architecture": "G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1",
  "seed_authority": "G0-SEED-AUTHORITY-A2R-FROZEN-NATIVE-RUNTIME-PROFILE-V1",
  "runtime_closure_refinement": "G0-A2R-M1R-PERMISSION-NATIVE-CLOSURE-KEG-ROOT-V1",
  "python_base_runtime_root_identity": "PYTHON_BASE_RUNTIME_ROOT_V1",
  "generation_namespace_identity": "GENERATION_NAMESPACE_V1",
  "run_scoped_venv_root_identity": "RUN_SCOPED_VENV_ROOT_V1",
  "python_native_runtime_closure_format": "PYTHON_NATIVE_RUNTIME_CLOSURE_V1",
  "python_native_closure_baseline": "NOT_OBSERVED",
  "generation_b_eligibility": "BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE",
  "ffmpeg_keg_root_identity": "HOMEBREW_FFMPEG_KEG_ROOT_V1",
  "macho_container_slice_policy": "MACHO_CONTAINER_SLICE_POLICY_V1",
  "macho_load_command_policy": "MACHO_LOAD_COMMAND_POLICY_V1",
  "macho_load_command_structure_table": "TABLE-MACHO-LOAD-COMMAND-STRUCTURE-V1",
  "optional_tool_seed_registry_v1": [],
  "python_profile": "CPython-3.14.7/arm64/python@3.14",
  "python_executable_sha256": "87d4df53fd91304be5bac391fb204643c36b7df2023c04a0953bcbc7d4fdf634",
  "python_lock_path": "requirements/gate0-macos-stage-a.lock",
  "python_lock_sha256": "d20752c0a55fa9552303bce6372fdb2172934bd95ec21e26463af997d77adfbc",
  "ffmpeg_profile": "FFmpeg-9.0.1/arm64",
  "ffmpeg_executable_sha256": "9f5ddd4f8b36eb07b0c5d60ab6ea1e618bedd70bc45feab82b4dc23be1596ad1",
  "ffprobe_profile": "FFprobe-9.0.1/arm64",
  "ffprobe_executable_sha256": "0ecd5e1affb1466b129b4f65bee261e9ab625c4d4a2e7c3e9089f63d44808605",
  "supported_execution_architecture": "arm64",
  "od_1_successor": "OD_1_B_ONLY",
  "historical_b1_future_pass_condition": false,
  "c2_amendment_required": false,
  "runtime_policy_decision": "SEPARATE_FUTURE_PRE_EXECUTION_ARTIFACT",
  "implementation_authorized": false,
  "implementation_plan_modification_authorized": false,
  "profile_freeze_measurement_authorized": false,
  "venv_provisioning_authorized": false,
  "dependency_install_authorized": false,
  "build_sign_authorized": false,
  "generation_b_authorized": false,
  "live_stage_b_authorized": false,
  "provider_model_activity_authorized": false,
  "dependency_download_authorized": false,
  "protected_media_authorized": false,
  "gate_promotion_authorized": false,
  "cryptographic_owner_attestation_claimed": false
}
```

The record contains no digest or commit identity of itself. Those forward-only values belong in the authoring run evidence after commit creation.

## 2. Binding scope

This successor repairs only `PR15-F01-ADVERSARIAL-ROW-COUNT-SELF-INCONSISTENCY`. Revision 15 is preserved as historical review evidence and is not rewritten. The correction re-derives the finished successor's `TABLE-TIER1-ADVERSARIAL-MATRIX` data-row count and reconciles the §3.3 echo, V-14 closure evidence, author verification and terminal handoff to that fresh result.

No legitimate adversarial row may be deleted, rewritten or excluded merely to recover the stale Revision-15 value. No new architecture decision is made. C² is unchanged.

## 3. Formal supersession and predecessor separation

`supersedes` remains exactly `GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20`, preserving the root formal supersession protocol.

The immediate predecessor successor-record is separately named as Revision 15:
- id: `GATE0-RR14-SPECIFICATION-CLOSURE-REMEDIATION-DESIGN-RULING-2026-09-22`;
- path: `docs/gates/gate0/rulings/2026-09-22-rr14-specification-closure-remediation-design-ruling.md`;
- blob: `a4f6eec5e315a7b377dd2f76edd6127e03a3a57b`.

The corrected governed specification is pinned by `governed_spec_blob`. The Revision-15 ruling, author memo, freeze record and moderator blocker are historical objects and are not mutated.

## 4. Preserved owner decisions and substantive closure

The three owner decisions remain binding and are not reopened:

1. `G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1`;
2. `G0-SEED-AUTHORITY-A2R-FROZEN-NATIVE-RUNTIME-PROFILE-V1`;
3. `G0-A2R-M1R-PERMISSION-NATIVE-CLOSURE-KEG-ROOT-V1`.

Revision 16 preserves, without independently certifying, Revision 15's generation-bound `RUN_SCOPED_VENV_ROOT_V1`; exhaustive bounded enumeration; directory/file symlink law; disjoint root/scope assignment; exact S4 active-state key sets; FAT metadata/range/opaque-unrelated-slice law; mathematical-integer arithmetic; numeric `MACHO_LOAD_COMMAND_POLICY_V1`; `TABLE-MACHO-LOAD-COMMAND-STRUCTURE-V1`; accepted-command/structural-validator bijection; context-sensitive path resolution; same-byte identity/parse/materialization; Domain P/H; empty optional registry; and privacy/later-audit model.

P19 reference-class semantics and P20 two-mode retention semantics are preserved. `OD_1_B_ONLY` remains fixed. Historical B1 remains historical and is not a future pass condition.

## 5. Mechanical correction law

The author must locate the finished successor's `TABLE-TIER1-ADVERSARIAL-MATRIX` by its stable heading and the following `§14.3` boundary; count every pipe-table row within that bounded section; exclude exactly the Markdown header and alignment/separator rows; include all real data rows across internal blank lines, repeated categories and appended categories; and exclude prose after the final table row.

The resulting count is derived from the finished successor text and only then echoed into §3.3. The counter must not use a hard-coded expected total.

V-14 remains the normative document-check closure: Tier-1 gate row count equals its §3.3 echo; adversarial data-row count equals its §3.3 echo; numeric-policy fixture closure holds; and the accepted-policy ↔ structure-row ↔ structural-fixture closure holds.

## 6. Evidence and authorization state

`PYTHON_NATIVE_CLOSURE_BASELINE = NOT_OBSERVED`.

`GENERATION_B_ELIGIBILITY = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`.

No profile-freeze measurement is performed or authorized here. No new `MEASURED` baseline, digest or member count is created. Future profile-freeze measurement still requires separate explicit owner authorization and later owner pinning.

Every negative authorization boolean in the formal record remains `false`. This ruling introduces no implementation, implementation-plan modification/execution, host/runtime scan, `otool`, `/usr/bin/file`, Homebrew query, pip operation, venv provisioning, dependency install/download, build/sign, Generation B, live Stage B, provider/model activity, protected/archive-media processing, runtime-policy approval, Gate promotion or destructive-cleanup authority.

## 7. Frozen lower-authority plan

The recovery implementation plan remains byte-unchanged:

`docs/superpowers/plans/2026-09-20-gate0-recovery-evidence-dag-implementation-plan.md`

blob `827ad4e19f56812562dc93376a36f33204800a8d`.

It is not modified or executed by this correction.

## 8. Certification boundary

This ruling and its governed specification are author-side Revision-16 candidates only. They do not self-certify the preserved Revision-15 substantive closure surfaces. Independent review must start from the later frozen Review Subject, not from the metadata-only freeze commit.

Permitted author terminal states are `READY_FOR_INDEPENDENT_REV16_REVIEW` or `MECHANICAL_CORRECTION_NOT_CLOSED`.
