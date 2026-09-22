# Gate-0 RR16 Independent-Review Remediation Design Ruling — Revision 17

**Decision record:** `GATE0-RR16-INDEPENDENT-REVIEW-REMEDIATION-DESIGN-RULING-2026-09-23`  
**Role:** forward-only successor architecture/specification authority record for bounded Revision-17 closure of
`RR16-2-F01`, `RR16-2-F02`, and `RR16-3-F01`.  
**Authority limit:** architecture/specification remediation only. This record is not implementation
authorization, an implementation plan, runtime policy, profile-freeze authorization, host-scan
authorization, build/sign authorization, Generation-B authorization, live Stage-B authorization,
provider/model authorization, dependency-install/download authorization, protected-media authorization,
Gate promotion, canonical-main mutation, Gate-0-controller mutation, or cryptographic owner attestation.

## 1. Formal decision-record identity

The table below is normative. The labelled canonical JSON projection immediately following it MUST contain
exactly the same field-name set and typed values. Each table value is a JSON literal; the `Type` column
states the intended JSON type. Missing, added or changed fields invalidate the projection.

| Field | Type | JSON-literal value |
|---|---|---|
| `decision_record_id` | `string` | `"GATE0-RR16-INDEPENDENT-REVIEW-REMEDIATION-DESIGN-RULING-2026-09-23"` |
| `record_class` | `string` | `"DESIGN_AUTHORITY_RECORD"` |
| `decision_scope` | `string` | `"REPOSITORY_LOCAL_GATE0_REV17_RR16_INDEPENDENT_REVIEW_REMEDIATION_ONLY"` |
| `decision_time` | `string` | `"2026-09-23"` |
| `authority` | `string` | `"EXPLICIT_OWNER_USER_DELEGATION_ARCHITECTURE_SPECIFICATION_CONVERGENCE_ONLY"` |
| `authority_evidence_class` | `string` | `"EXPLICIT_CURRENT_OWNER_DELEGATION_ARCHITECTURE_SPECIFICATION_REMEDIATION_ONLY+DURABLY_RECORDED_OWNER_DECISIONS+INDEPENDENT_RR16_REVIEW+RR16_MODERATOR_CONVERGENCE+REPOSITORY_RESOLVABLE"` |
| `supersedes` | `string` | `"GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20"` |
| `supersession_scope` | `string` | `"REVISION_17_RR16_REVIEW_REMEDIATION_AND_DIRECTLY_DEPENDENT_PROVISIONS_ONLY"` |
| `governed_spec_path` | `string` | `"docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md"` |
| `governed_spec_blob` | `string` | `"6be127319148c38aa8ebcbeb07055eff932e96e4"` |
| `review_subject_predecessor` | `string` | `"948f726f144dc591eb7629ff417a199870b3bcbf"` |
| `predecessor_revision_id` | `string` | `"REVISION 16 — REV15 PRE-REVIEW MECHANICAL-CORRECTION SUCCESSOR"` |
| `predecessor_spec_blob` | `string` | `"3f5afcee6fd001d692367cf75c4949efabf6af3a"` |
| `predecessor_successor_record_id` | `string` | `"GATE0-REV15-PRE-REVIEW-MECHANICAL-CORRECTION-DESIGN-RULING-2026-09-23"` |
| `predecessor_successor_record_path` | `string` | `"docs/gates/gate0/rulings/2026-09-23-rev15-pre-review-mechanical-correction-design-ruling.md"` |
| `predecessor_successor_record_blob` | `string` | `"b0a749b03cda474783d820fcfa26261378728fbd"` |
| `predecessor_freeze_commit` | `string` | `"ff74daa9902553a569e93fc6b4274876ce5a823f"` |
| `rr16_1_review_commit` | `string` | `"ee13c979deb9f7a2a5d7e1ec8e4eda252886b980"` |
| `rr16_1_review_path` | `string` | `"docs/agent-runs/run-20260923-gate0-rev16-independent-review-v1/lanes/RR16-1-authority-c2-evidence.md"` |
| `rr16_1_review_blob` | `string` | `"60dc69c84a9964bf84ee91f065c3695f0bd99c0f"` |
| `rr16_1_verdict` | `string` | `"PASS"` |
| `rr16_2_review_commit` | `string` | `"5d91dabf820402e14f4a8a1a5c83a77816af0f45"` |
| `rr16_2_review_path` | `string` | `"docs/agent-runs/run-20260923-gate0-rev16-independent-review-v1/lanes/RR16-2-m1r-runtime.md"` |
| `rr16_2_review_blob` | `string` | `"a446bf497d75887ed36c36e1adf28e8c1901a377"` |
| `rr16_2_verdict` | `string` | `"BLOCKED"` |
| `rr16_2_material_findings` | `array` | `["RR16-2-F01","RR16-2-F02"]` |
| `rr16_3_review_commit` | `string` | `"eebb158d463bf4e529e622177080c2da5d290c26"` |
| `rr16_3_review_path` | `string` | `"docs/agent-runs/run-20260923-gate0-rev16-independent-review-v1/lanes/RR16-3-macho-structure.md"` |
| `rr16_3_review_blob` | `string` | `"7bb51e7e18cef878413ecf5a020e10c90e9a5038"` |
| `rr16_3_verdict` | `string` | `"BLOCKED"` |
| `rr16_3_material_findings` | `array` | `["RR16-3-F01"]` |
| `rr16_moderator_convergence_commit` | `string` | `"f5655988c093db258006b98090da95fa55c85fd0"` |
| `rr16_moderator_convergence_path` | `string` | `"docs/agent-runs/run-20260923-gate0-rev16-independent-review-v1/moderator-convergence-and-rev17-direction.md"` |
| `rr16_moderator_convergence_blob` | `string` | `"32f09a56678c6009d789d0d9590f33e5ee70268a"` |
| `remediation_findings` | `array` | `["RR16-2-F01","RR16-2-F02","RR16-3-F01"]` |
| `rr16_2_f01_status` | `string` | `"CLOSED_IN_CANDIDATE"` |
| `rr16_2_f02_status` | `string` | `"CLOSED_IN_CANDIDATE"` |
| `rr16_3_f01_status` | `string` | `"CLOSED_IN_CANDIDATE"` |
| `new_architecture_decision_required` | `boolean` | `false` |
| `option_a_owner_decision_id` | `string` | `"GATE0-RR11-DEPENDENCY-CLOSURE-OWNER-DECISION-2026-09-22"` |
| `option_a_owner_decision_commit` | `string` | `"164bec97f720683504bc740c6b4a0abccc85def9"` |
| `option_a_owner_decision_path` | `string` | `"docs/agent-runs/run-20260922-gate0-rev11-independent-review-v1/owner-approved-architecture-decision.md"` |
| `option_a_owner_decision_blob` | `string` | `"0e4bfa5acb8791dbb9c032d7668fb3e2d6a6eada"` |
| `a2r_owner_decision_id` | `string` | `"GATE0-RR12-A2R-SEED-AUTHORITY-OWNER-DECISION-2026-09-22"` |
| `a2r_owner_decision_commit` | `string` | `"3f8f2fa98d97f8720c4a1a9687dcaab5a29225cd"` |
| `a2r_owner_decision_path` | `string` | `"docs/agent-runs/run-20260922-gate0-rev12-independent-review-v1/owner-approved-a2r-seed-authority-decision.md"` |
| `a2r_owner_decision_blob` | `string` | `"591c525ce8d517d8d44e2fa9f8803a19167c2102"` |
| `m1r_owner_decision_id` | `string` | `"GATE0-RR13-M1R-RUNTIME-CLOSURE-OWNER-DECISION-2026-09-22"` |
| `m1r_owner_decision_commit` | `string` | `"e7c3bb00fe6133d709506ab441ea1489bc20eaa8"` |
| `m1r_owner_decision_path` | `string` | `"docs/agent-runs/run-20260922-gate0-rev13-independent-review-v1/owner-approved-m1r-runtime-closure-decision.md"` |
| `m1r_owner_decision_blob` | `string` | `"ccd39d7f31241514e50156a8a68a4d7765d079d2"` |
| `dependency_architecture` | `string` | `"G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1"` |
| `seed_authority` | `string` | `"G0-SEED-AUTHORITY-A2R-FROZEN-NATIVE-RUNTIME-PROFILE-V1"` |
| `runtime_closure_refinement` | `string` | `"G0-A2R-M1R-PERMISSION-NATIVE-CLOSURE-KEG-ROOT-V1"` |
| `python_base_runtime_root_identity` | `string` | `"PYTHON_BASE_RUNTIME_ROOT_V1"` |
| `generation_namespace_identity` | `string` | `"GENERATION_NAMESPACE_V1"` |
| `run_scoped_venv_root_identity` | `string` | `"RUN_SCOPED_VENV_ROOT_V1"` |
| `python_native_runtime_closure_format` | `string` | `"PYTHON_NATIVE_RUNTIME_CLOSURE_V1"` |
| `path_canonicalization_policy` | `string` | `"PATH_CANONICALIZATION_V1"` |
| `python_native_stable_census_policy` | `string` | `"PYTHON_NATIVE_CLOSURE_STABLE_CENSUS_V1"` |
| `macho_container_slice_policy` | `string` | `"MACHO_CONTAINER_SLICE_POLICY_V1"` |
| `macho_header64_table` | `string` | `"TABLE-MACHO-HEADER64-V1"` |
| `macho_header64_size_v1` | `integer` | `32` |
| `load_command_region_start_v1` | `integer` | `32` |
| `macho_load_command_policy` | `string` | `"MACHO_LOAD_COMMAND_POLICY_V1"` |
| `macho_load_command_structure_table` | `string` | `"TABLE-MACHO-LOAD-COMMAND-STRUCTURE-V1"` |
| `python_native_closure_baseline` | `string` | `"NOT_OBSERVED"` |
| `generation_b_eligibility` | `string` | `"BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE"` |
| `ffmpeg_keg_root_identity` | `string` | `"HOMEBREW_FFMPEG_KEG_ROOT_V1"` |
| `optional_tool_seed_registry_v1` | `array` | `[]` |
| `python_profile` | `string` | `"CPython-3.14.7/arm64/python@3.14"` |
| `python_executable_sha256` | `string` | `"87d4df53fd91304be5bac391fb204643c36b7df2023c04a0953bcbc7d4fdf634"` |
| `python_lock_path` | `string` | `"requirements/gate0-macos-stage-a.lock"` |
| `python_lock_sha256` | `string` | `"d20752c0a55fa9552303bce6372fdb2172934bd95ec21e26463af997d77adfbc"` |
| `ffmpeg_profile` | `string` | `"FFmpeg-9.0.1/arm64"` |
| `ffmpeg_executable_sha256` | `string` | `"9f5ddd4f8b36eb07b0c5d60ab6ea1e618bedd70bc45feab82b4dc23be1596ad1"` |
| `ffprobe_profile` | `string` | `"FFprobe-9.0.1/arm64"` |
| `ffprobe_executable_sha256` | `string` | `"0ecd5e1affb1466b129b4f65bee261e9ab625c4d4a2e7c3e9089f63d44808605"` |
| `supported_execution_architecture` | `string` | `"arm64"` |
| `od_1_successor` | `string` | `"OD_1_B_ONLY"` |
| `historical_b1_future_pass_condition` | `boolean` | `false` |
| `c2_amendment_required` | `boolean` | `false` |
| `runtime_policy_decision` | `string` | `"SEPARATE_FUTURE_PRE_EXECUTION_ARTIFACT"` |
| `implementation_authorized` | `boolean` | `false` |
| `implementation_plan_modification_authorized` | `boolean` | `false` |
| `profile_freeze_measurement_authorized` | `boolean` | `false` |
| `venv_provisioning_authorized` | `boolean` | `false` |
| `host_runtime_scan_authorized` | `boolean` | `false` |
| `otool_authorized` | `boolean` | `false` |
| `file_tool_authorized` | `boolean` | `false` |
| `homebrew_query_authorized` | `boolean` | `false` |
| `pip_authorized` | `boolean` | `false` |
| `dependency_install_authorized` | `boolean` | `false` |
| `dependency_download_authorized` | `boolean` | `false` |
| `build_sign_authorized` | `boolean` | `false` |
| `generation_b_authorized` | `boolean` | `false` |
| `live_stage_b_authorized` | `boolean` | `false` |
| `provider_model_activity_authorized` | `boolean` | `false` |
| `network_egress_authorized` | `boolean` | `false` |
| `protected_media_authorized` | `boolean` | `false` |
| `runtime_policy_approved` | `boolean` | `false` |
| `gate_promotion_authorized` | `boolean` | `false` |
| `canonical_main_mutation_authorized` | `boolean` | `false` |
| `gate0_controller_mutation_authorized` | `boolean` | `false` |
| `cryptographic_owner_attestation_claimed` | `boolean` | `false` |

**Canonical machine-readable projection:**

```json
{
  "decision_record_id": "GATE0-RR16-INDEPENDENT-REVIEW-REMEDIATION-DESIGN-RULING-2026-09-23",
  "record_class": "DESIGN_AUTHORITY_RECORD",
  "decision_scope": "REPOSITORY_LOCAL_GATE0_REV17_RR16_INDEPENDENT_REVIEW_REMEDIATION_ONLY",
  "decision_time": "2026-09-23",
  "authority": "EXPLICIT_OWNER_USER_DELEGATION_ARCHITECTURE_SPECIFICATION_CONVERGENCE_ONLY",
  "authority_evidence_class": "EXPLICIT_CURRENT_OWNER_DELEGATION_ARCHITECTURE_SPECIFICATION_REMEDIATION_ONLY+DURABLY_RECORDED_OWNER_DECISIONS+INDEPENDENT_RR16_REVIEW+RR16_MODERATOR_CONVERGENCE+REPOSITORY_RESOLVABLE",
  "supersedes": "GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20",
  "supersession_scope": "REVISION_17_RR16_REVIEW_REMEDIATION_AND_DIRECTLY_DEPENDENT_PROVISIONS_ONLY",
  "governed_spec_path": "docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md",
  "governed_spec_blob": "6be127319148c38aa8ebcbeb07055eff932e96e4",
  "review_subject_predecessor": "948f726f144dc591eb7629ff417a199870b3bcbf",
  "predecessor_revision_id": "REVISION 16 — REV15 PRE-REVIEW MECHANICAL-CORRECTION SUCCESSOR",
  "predecessor_spec_blob": "3f5afcee6fd001d692367cf75c4949efabf6af3a",
  "predecessor_successor_record_id": "GATE0-REV15-PRE-REVIEW-MECHANICAL-CORRECTION-DESIGN-RULING-2026-09-23",
  "predecessor_successor_record_path": "docs/gates/gate0/rulings/2026-09-23-rev15-pre-review-mechanical-correction-design-ruling.md",
  "predecessor_successor_record_blob": "b0a749b03cda474783d820fcfa26261378728fbd",
  "predecessor_freeze_commit": "ff74daa9902553a569e93fc6b4274876ce5a823f",
  "rr16_1_review_commit": "ee13c979deb9f7a2a5d7e1ec8e4eda252886b980",
  "rr16_1_review_path": "docs/agent-runs/run-20260923-gate0-rev16-independent-review-v1/lanes/RR16-1-authority-c2-evidence.md",
  "rr16_1_review_blob": "60dc69c84a9964bf84ee91f065c3695f0bd99c0f",
  "rr16_1_verdict": "PASS",
  "rr16_2_review_commit": "5d91dabf820402e14f4a8a1a5c83a77816af0f45",
  "rr16_2_review_path": "docs/agent-runs/run-20260923-gate0-rev16-independent-review-v1/lanes/RR16-2-m1r-runtime.md",
  "rr16_2_review_blob": "a446bf497d75887ed36c36e1adf28e8c1901a377",
  "rr16_2_verdict": "BLOCKED",
  "rr16_2_material_findings": [
    "RR16-2-F01",
    "RR16-2-F02"
  ],
  "rr16_3_review_commit": "eebb158d463bf4e529e622177080c2da5d290c26",
  "rr16_3_review_path": "docs/agent-runs/run-20260923-gate0-rev16-independent-review-v1/lanes/RR16-3-macho-structure.md",
  "rr16_3_review_blob": "7bb51e7e18cef878413ecf5a020e10c90e9a5038",
  "rr16_3_verdict": "BLOCKED",
  "rr16_3_material_findings": [
    "RR16-3-F01"
  ],
  "rr16_moderator_convergence_commit": "f5655988c093db258006b98090da95fa55c85fd0",
  "rr16_moderator_convergence_path": "docs/agent-runs/run-20260923-gate0-rev16-independent-review-v1/moderator-convergence-and-rev17-direction.md",
  "rr16_moderator_convergence_blob": "32f09a56678c6009d789d0d9590f33e5ee70268a",
  "remediation_findings": [
    "RR16-2-F01",
    "RR16-2-F02",
    "RR16-3-F01"
  ],
  "rr16_2_f01_status": "CLOSED_IN_CANDIDATE",
  "rr16_2_f02_status": "CLOSED_IN_CANDIDATE",
  "rr16_3_f01_status": "CLOSED_IN_CANDIDATE",
  "new_architecture_decision_required": false,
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
  "path_canonicalization_policy": "PATH_CANONICALIZATION_V1",
  "python_native_stable_census_policy": "PYTHON_NATIVE_CLOSURE_STABLE_CENSUS_V1",
  "macho_container_slice_policy": "MACHO_CONTAINER_SLICE_POLICY_V1",
  "macho_header64_table": "TABLE-MACHO-HEADER64-V1",
  "macho_header64_size_v1": 32,
  "load_command_region_start_v1": 32,
  "macho_load_command_policy": "MACHO_LOAD_COMMAND_POLICY_V1",
  "macho_load_command_structure_table": "TABLE-MACHO-LOAD-COMMAND-STRUCTURE-V1",
  "python_native_closure_baseline": "NOT_OBSERVED",
  "generation_b_eligibility": "BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE",
  "ffmpeg_keg_root_identity": "HOMEBREW_FFMPEG_KEG_ROOT_V1",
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
  "host_runtime_scan_authorized": false,
  "otool_authorized": false,
  "file_tool_authorized": false,
  "homebrew_query_authorized": false,
  "pip_authorized": false,
  "dependency_install_authorized": false,
  "dependency_download_authorized": false,
  "build_sign_authorized": false,
  "generation_b_authorized": false,
  "live_stage_b_authorized": false,
  "provider_model_activity_authorized": false,
  "network_egress_authorized": false,
  "protected_media_authorized": false,
  "runtime_policy_approved": false,
  "gate_promotion_authorized": false,
  "canonical_main_mutation_authorized": false,
  "gate0_controller_mutation_authorized": false,
  "cryptographic_owner_attestation_claimed": false
}
```

The record contains no digest or commit identity of itself. Those forward-only values belong in authoring
run evidence after commit creation.

## 2. Binding remediation scope

This successor repairs exactly the three moderator-accepted Revision-16 specification-closure findings:

1. `RR16-2-F01` — `PATH_CANONICALIZATION_V1` makes symlink canonicalization total at the project
   semantics layer, including explicit cycle, dangling, canonicalization-failure, regular-file, directory
   and unsupported-object outcomes.
2. `RR16-2-F02` — `PYTHON_NATIVE_CLOSURE_STABLE_CENSUS_V1` adds future project-writer/verifier
   quiescence plus Census A/B namespace equality, native classification stability, native digest stability
   and Census-A immutable-byte continuation. It remains bounded to the two M1R roots and does not claim
   full Python content attestation or an atomic historical filesystem snapshot.
3. `RR16-3-F01` — `TABLE-MACHO-HEADER64-V1` owns the exact 32-byte little-endian `MH_MAGIC_64`
   selected-thin layout, raw-field behavior and command-region anchor at byte 32.

No new architecture choice is made. Option A, A2R and M1R are not reopened. No C² amendment is made.

## 3. Formal supersession and predecessor separation

`supersedes` remains exactly
`GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20`, preserving the root formal supersession
protocol.

The immediate predecessor is separately pinned as Revision 16:

- review subject `948f726f144dc591eb7629ff417a199870b3bcbf`;
- spec blob `3f5afcee6fd001d692367cf75c4949efabf6af3a`;
- ruling id `GATE0-REV15-PRE-REVIEW-MECHANICAL-CORRECTION-DESIGN-RULING-2026-09-23`;
- ruling path `docs/gates/gate0/rulings/2026-09-23-rev15-pre-review-mechanical-correction-design-ruling.md`;
- ruling blob `b0a749b03cda474783d820fcfa26261378728fbd`.

The later Revision-16 freeze commit is metadata only and is not substituted for the frozen review subject.
RR16 reviewer/moderator branches remain separately pinned evidence and are not imported as candidate
ancestry.

## 4. Preserved owner decisions and RR16-1 PASS surfaces

The binding owner choices remain exactly:

1. `G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1`;
2. `G0-SEED-AUTHORITY-A2R-FROZEN-NATIVE-RUNTIME-PROFILE-V1`;
3. `G0-A2R-M1R-PERMISSION-NATIVE-CLOSURE-KEG-ROOT-V1`.

Revision 17 preserves RR16-1's independently closed formal supersession/projection, three-phase authority
separation, owner-decision fidelity, C² no-amendment, graph/predicate/code mechanics, P19/P20, evidence
lifecycle, profile-freeze separation, privacy/later-audit honesty and frozen-plan integrity. It also
preserves the RR16-3 surfaces already independently closed: FAT outer grammar, opaque unrelated slices,
ARM64 ALL/V8 subtype policy, numeric load-command policy, all accepted command structural rows, `lc_str`
and variable-layout laws, external-reference policy, context fixed point and same-byte semantics.

## 5. Stable-census authority boundary

The Census-A/Census-B namespace rows, raw symlink-target bytes, absolute Python roots and traversal state
are transient validation material only. They are not a DAG node, retained evidence artifact, P19 class or
new permission source. The existing M1R native manifest remains the durable authorized projection.

Project-writer quiescence is a future eligibility invariant. This ruling authorizes no permission change,
mount, lock, directory creation, venv provisioning, package installation, host scan or profile-freeze
measurement. It does not claim external/root host mutation is impossible; it claims only the explicit
two-observation detection semantics defined in the governed spec.

## 6. Mach-O factual provenance and runtime independence

The governed project table is normative. Apple XNU
`EXTERNAL_HEADERS/mach-o/loader.h` blob
`4d1b930c3dcee476538d4cb022e3cffb2d3a50e2` corroborates the standard eight-field
`mach_header_64` sequence, but no mutable external header or generic parser is runtime authority.
`filetype`, `flags` and `reserved` remain decoded raw u32 metadata with no independent V1 rejection.

## 7. Evidence and execution state

`PYTHON_NATIVE_CLOSURE_BASELINE = NOT_OBSERVED`.

`GENERATION_B_ELIGIBILITY = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`.

`OPTIONAL_TOOL_SEED_REGISTRY_V1 = []`.

No real profile-freeze measurement, venv provisioning, host scan, dependency operation, build/sign,
Generation B, live Stage B, provider/model activity or protected-media processing is performed or
authorized here. Synthetic census/Mach-O fixtures are future Tier-1 capability evidence only and are not
event evidence.

## 8. C² and frozen lower-authority plan

Governing C² remains blob
`f0d070f6e34ca107c03c8cfd35b79b246110f4a0`.

`C2_AMENDMENT_REQUIRED = NO`.

The recovery implementation plan remains byte-unchanged:

`docs/superpowers/plans/2026-09-20-gate0-recovery-evidence-dag-implementation-plan.md`

blob `827ad4e19f56812562dc93376a36f33204800a8d`.

It remains stale lower-authority material and is neither modified nor executed by this ruling.

## 9. Certification boundary

This ruling and its governed Revision-17 specification are author-side remediation candidates only. The
three finding statuses `CLOSED_IN_CANDIDATE` are candidate dispositions, not independent certification.
A fresh reviewer must start from the later frozen Review Subject, not from the metadata-only freeze commit.

This ruling authorizes no implementation, plan execution, profile-freeze measurement, runtime policy,
Gate promotion or real-media activity.
