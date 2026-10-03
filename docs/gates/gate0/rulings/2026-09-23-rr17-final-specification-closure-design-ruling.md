# Gate-0 RR17 Final Specification-Closure Design Ruling — Revision 18

**Decision record:** `GATE0-RR17-FINAL-SPECIFICATION-CLOSURE-DESIGN-RULING-2026-09-23`  
**Role:** forward-only successor architecture/specification authority record for bounded Revision-18 closure
of `RR17-2-F01` and `RR17-2-F02`.  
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
| `decision_record_id` | `string` | `"GATE0-RR17-FINAL-SPECIFICATION-CLOSURE-DESIGN-RULING-2026-09-23"` |
| `record_class` | `string` | `"DESIGN_AUTHORITY_RECORD"` |
| `decision_scope` | `string` | `"REPOSITORY_LOCAL_GATE0_REV18_RR17_FINAL_SPECIFICATION_CLOSURE_ONLY"` |
| `decision_time` | `string` | `"2026-09-23"` |
| `authority` | `string` | `"EXPLICIT_OWNER_USER_DELEGATION_ARCHITECTURE_SPECIFICATION_CONVERGENCE_ONLY"` |
| `authority_evidence_class` | `string` | `"EXPLICIT_CURRENT_OWNER_DELEGATION_ARCHITECTURE_SPECIFICATION_REMEDIATION_ONLY+DURABLY_RECORDED_OWNER_DECISIONS+INDEPENDENT_RR17_REVIEW+RR17_MODERATOR_CONVERGENCE+REPOSITORY_RESOLVABLE"` |
| `supersedes` | `string` | `"GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20"` |
| `supersession_scope` | `string` | `"REVISION_18_RR17_FINAL_SPECIFICATION_CLOSURE_AND_DIRECTLY_DEPENDENT_PROVISIONS_ONLY"` |
| `governed_spec_path` | `string` | `"docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md"` |
| `governed_spec_blob` | `string` | `"21e651503bff6dc2b369ad45923d16a3af8adf1c"` |
| `review_subject_predecessor` | `string` | `"dc861c25600335c5b23fc7b09ea4fec51ef34144"` |
| `predecessor_revision_id` | `string` | `"REVISION 17 — RR16 REVIEW-REMEDIATION SUCCESSOR"` |
| `predecessor_spec_blob` | `string` | `"6be127319148c38aa8ebcbeb07055eff932e96e4"` |
| `predecessor_successor_record_id` | `string` | `"GATE0-RR16-INDEPENDENT-REVIEW-REMEDIATION-DESIGN-RULING-2026-09-23"` |
| `predecessor_successor_record_path` | `string` | `"docs/gates/gate0/rulings/2026-09-23-rr16-independent-review-remediation-design-ruling.md"` |
| `predecessor_successor_record_blob` | `string` | `"2aaa56f0e3fc911321a558c36c00787d0e280a6b"` |
| `predecessor_freeze_commit` | `string` | `"a2e92a9d145eea700152eec980f36d1efa90b231"` |
| `rr17_1_review_commit` | `string` | `"c4abb77e957de9fcedfb3f075d17a303fd63def9"` |
| `rr17_1_review_path` | `string` | `"docs/agent-runs/run-20260923-gate0-rev17-independent-review-v1/lanes/RR17-1-authority-c2-evidence.md"` |
| `rr17_1_review_blob` | `string` | `"8febd9b8c8aabc5e86f70e6803cd6a7ab677de70"` |
| `rr17_1_verdict` | `string` | `"PASS"` |
| `rr17_2_review_commit` | `string` | `"970aed4566f291d3f4a5b4560af0d56f3b91b9b1"` |
| `rr17_2_review_path` | `string` | `"docs/agent-runs/run-20260923-gate0-rev17-independent-review-v1/lanes/RR17-2-stable-census.md"` |
| `rr17_2_review_blob` | `string` | `"495050d1ac7f223322ebb0b82758f540f1dedd53"` |
| `rr17_2_verdict` | `string` | `"BLOCKED"` |
| `rr17_2_material_findings` | `array` | `["RR17-2-F01","RR17-2-F02"]` |
| `rr17_3_review_commit` | `string` | `"0e953d185a5550aa5e7a2787b6d24a1a9dee3fa0"` |
| `rr17_3_review_path` | `string` | `"docs/agent-runs/run-20260923-gate0-rev17-independent-review-v1/lanes/RR17-3-macho-header.md"` |
| `rr17_3_review_blob` | `string` | `"b47f7a42fbc3fa5c2785aa01d3463539c8a16f78"` |
| `rr17_3_verdict` | `string` | `"PASS"` |
| `rr17_moderator_convergence_commit` | `string` | `"159d36666bdd42b3bc02d299bf295b3840e67055"` |
| `rr17_moderator_convergence_path` | `string` | `"docs/agent-runs/run-20260923-gate0-rev17-independent-review-v1/moderator-convergence-and-rev18-direction.md"` |
| `rr17_moderator_convergence_blob` | `string` | `"deac5f778d8e0b7afa26aec8e3093056378cf046"` |
| `remediation_findings` | `array` | `["RR17-2-F01","RR17-2-F02"]` |
| `rr17_2_f01_status` | `string` | `"CLOSED_IN_CANDIDATE"` |
| `rr17_2_f02_status` | `string` | `"CLOSED_IN_CANDIDATE"` |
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
| `path_canonicalization_max_symlink_hops_v1` | `integer` | `32` |
| `path_canonicalization_hop_limit_reason` | `string` | `"CANONICALIZATION_FAILURE_HOP_LIMIT"` |
| `python_native_stable_census_policy` | `string` | `"PYTHON_NATIVE_CLOSURE_STABLE_CENSUS_V1"` |
| `m1r_native_candidate_classifier` | `string` | `"M1R_NATIVE_CANDIDATE_CLASSIFIER_V1"` |
| `macho_native_container_parse_entry` | `string` | `"MACHO_NATIVE_CONTAINER_PARSE_V1"` |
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
| `independent_certification_claimed` | `boolean` | `false` |

**Canonical machine-readable projection:**

```json
{
  "decision_record_id": "GATE0-RR17-FINAL-SPECIFICATION-CLOSURE-DESIGN-RULING-2026-09-23",
  "record_class": "DESIGN_AUTHORITY_RECORD",
  "decision_scope": "REPOSITORY_LOCAL_GATE0_REV18_RR17_FINAL_SPECIFICATION_CLOSURE_ONLY",
  "decision_time": "2026-09-23",
  "authority": "EXPLICIT_OWNER_USER_DELEGATION_ARCHITECTURE_SPECIFICATION_CONVERGENCE_ONLY",
  "authority_evidence_class": "EXPLICIT_CURRENT_OWNER_DELEGATION_ARCHITECTURE_SPECIFICATION_REMEDIATION_ONLY+DURABLY_RECORDED_OWNER_DECISIONS+INDEPENDENT_RR17_REVIEW+RR17_MODERATOR_CONVERGENCE+REPOSITORY_RESOLVABLE",
  "supersedes": "GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20",
  "supersession_scope": "REVISION_18_RR17_FINAL_SPECIFICATION_CLOSURE_AND_DIRECTLY_DEPENDENT_PROVISIONS_ONLY",
  "governed_spec_path": "docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md",
  "governed_spec_blob": "21e651503bff6dc2b369ad45923d16a3af8adf1c",
  "review_subject_predecessor": "dc861c25600335c5b23fc7b09ea4fec51ef34144",
  "predecessor_revision_id": "REVISION 17 — RR16 REVIEW-REMEDIATION SUCCESSOR",
  "predecessor_spec_blob": "6be127319148c38aa8ebcbeb07055eff932e96e4",
  "predecessor_successor_record_id": "GATE0-RR16-INDEPENDENT-REVIEW-REMEDIATION-DESIGN-RULING-2026-09-23",
  "predecessor_successor_record_path": "docs/gates/gate0/rulings/2026-09-23-rr16-independent-review-remediation-design-ruling.md",
  "predecessor_successor_record_blob": "2aaa56f0e3fc911321a558c36c00787d0e280a6b",
  "predecessor_freeze_commit": "a2e92a9d145eea700152eec980f36d1efa90b231",
  "rr17_1_review_commit": "c4abb77e957de9fcedfb3f075d17a303fd63def9",
  "rr17_1_review_path": "docs/agent-runs/run-20260923-gate0-rev17-independent-review-v1/lanes/RR17-1-authority-c2-evidence.md",
  "rr17_1_review_blob": "8febd9b8c8aabc5e86f70e6803cd6a7ab677de70",
  "rr17_1_verdict": "PASS",
  "rr17_2_review_commit": "970aed4566f291d3f4a5b4560af0d56f3b91b9b1",
  "rr17_2_review_path": "docs/agent-runs/run-20260923-gate0-rev17-independent-review-v1/lanes/RR17-2-stable-census.md",
  "rr17_2_review_blob": "495050d1ac7f223322ebb0b82758f540f1dedd53",
  "rr17_2_verdict": "BLOCKED",
  "rr17_2_material_findings": [
    "RR17-2-F01",
    "RR17-2-F02"
  ],
  "rr17_3_review_commit": "0e953d185a5550aa5e7a2787b6d24a1a9dee3fa0",
  "rr17_3_review_path": "docs/agent-runs/run-20260923-gate0-rev17-independent-review-v1/lanes/RR17-3-macho-header.md",
  "rr17_3_review_blob": "b47f7a42fbc3fa5c2785aa01d3463539c8a16f78",
  "rr17_3_verdict": "PASS",
  "rr17_moderator_convergence_commit": "159d36666bdd42b3bc02d299bf295b3840e67055",
  "rr17_moderator_convergence_path": "docs/agent-runs/run-20260923-gate0-rev17-independent-review-v1/moderator-convergence-and-rev18-direction.md",
  "rr17_moderator_convergence_blob": "deac5f778d8e0b7afa26aec8e3093056378cf046",
  "remediation_findings": [
    "RR17-2-F01",
    "RR17-2-F02"
  ],
  "rr17_2_f01_status": "CLOSED_IN_CANDIDATE",
  "rr17_2_f02_status": "CLOSED_IN_CANDIDATE",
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
  "path_canonicalization_max_symlink_hops_v1": 32,
  "path_canonicalization_hop_limit_reason": "CANONICALIZATION_FAILURE_HOP_LIMIT",
  "python_native_stable_census_policy": "PYTHON_NATIVE_CLOSURE_STABLE_CENSUS_V1",
  "m1r_native_candidate_classifier": "M1R_NATIVE_CANDIDATE_CLASSIFIER_V1",
  "macho_native_container_parse_entry": "MACHO_NATIVE_CONTAINER_PARSE_V1",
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
  "cryptographic_owner_attestation_claimed": false,
  "independent_certification_claimed": false
}
```

The record contains no digest or commit identity of itself. Those forward-only values belong in authoring
run evidence after commit creation.

## 2. Binding remediation scope

This successor repairs exactly the two moderator-accepted Revision-17 specification-closure findings:

1. `RR17-2-F01` — one `PATH_CANONICALIZATION_V1` invocation owns the hard project constant
   `PATH_CANONICALIZATION_MAX_SYMLINK_HOPS_V1 = 32`. The resolver checks the bound immediately before
   target expansion, increments only when expansion is permitted, preserves repeated-pathname
   `SYMLINK_CYCLE` precedence before the bound, and returns exact
   `CANONICALIZATION_FAILURE_HOP_LIMIT` rather than performing expansion 33. The exact hop-limit token is
   a reason/subtype of the existing `CANONICALIZATION_FAILURE` terminal family and P25 failure path; it is
   not a new DAG node, evidence class, predicate or global failure-code family.
2. `RR17-2-F02` — `M1R_NATIVE_CANDIDATE_CLASSIFIER_V1(bytes)` is the sole arbitrary-file classifier
   used by Census A/B, while `MACHO_NATIVE_CONTAINER_PARSE_V1(bytes)` is the closed parser entry for a
   subject already entering native parsing. Unlisted ordinary-file prefixes are `NON_NATIVE`; unlisted or
   listed-rejected encodings at native-parser entry fail `REJECT_UNSUPPORTED`. A listed-supported malformed
   candidate remains fail-closed and never degrades to `NON_NATIVE`.

No new architecture choice is made. Option A, A2R and M1R are not reopened. No C² amendment is made.

## 3. Formal supersession and predecessor separation

`supersedes` remains exactly
`GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20`, preserving the root formal supersession
protocol.

The immediate predecessor is separately pinned as Revision 17:

- review subject `dc861c25600335c5b23fc7b09ea4fec51ef34144`;
- spec blob `6be127319148c38aa8ebcbeb07055eff932e96e4`;
- ruling id `GATE0-RR16-INDEPENDENT-REVIEW-REMEDIATION-DESIGN-RULING-2026-09-23`;
- ruling path `docs/gates/gate0/rulings/2026-09-23-rr16-independent-review-remediation-design-ruling.md`;
- ruling blob `2aaa56f0e3fc911321a558c36c00787d0e280a6b`.

The later Revision-17 freeze commit is metadata only and is not substituted for the frozen review subject.
RR17 reviewer/moderator branches remain separately pinned evidence and are not imported as candidate
ancestry.

## 4. Preserved owner decisions and RR17 PASS surfaces

The binding owner choices remain exactly:

1. `G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1`;
2. `G0-SEED-AUTHORITY-A2R-FROZEN-NATIVE-RUNTIME-PROFILE-V1`;
3. `G0-A2R-M1R-PERMISSION-NATIVE-CLOSURE-KEG-ROOT-V1`.

Revision 18 preserves RR17-1's independently closed formal supersession/projection, three-phase authority
separation, owner-decision fidelity, C² no-amendment, graph/predicate/code mechanics, P19/P20,
evidence/profile-freeze lifecycle, privacy/later-audit honesty and frozen-plan integrity. It also preserves
all RR17-3 PASS surfaces: eight-row/32-byte Header64 grammar, magic/endian and CPU rules, raw
filetype/flags/reserved semantics, offset-32 command anchor, ncmds/sizeofcmds closure, FAT origins/grammar,
54/43/43 command closure, accepted↔structure bijection and same-byte/context semantics.

## 5. Stable-census and Domain-P consequence

Census A and Census B invoke exactly the same `M1R_NATIVE_CANDIDATE_CLASSIFIER_V1`.
`NON_NATIVE → NON_NATIVE` may pass despite ordinary content mutation;
`NON_NATIVE → NATIVE_MEMBER`, `NATIVE_MEMBER → NON_NATIVE`,
`NATIVE_MEMBER → NATIVE_MEMBER` with digest mutation, or either census producing
`UNSUPPORTED_MACHO_CANDIDATE` fails.

Domain-P native membership still additionally requires successful stable census, classifier result
`NATIVE_MEMBER`, canonical native-manifest membership, and exact future owner-pinned baseline equality.
A `NON_NATIVE` file inside an authorized root is not a native seed.

The Census-A/B namespace rows, raw symlink-target bytes, absolute roots, traversal state and ordinary
non-native content remain transient-only validation material. No new retained census artifact or P19/P20
surface is created.

## 6. Future-format non-authority

The M1R wrapper's `NON_NATIVE` treatment of an unlisted ordinary first-four-byte value does not recognize
or authorize a future native encoding. No parser library, OS update, Homebrew update, runtime policy or
producer configuration may promote it to `NATIVE_MEMBER`. New native magic requires normal
design-authority revision of the closed project container table.

## 7. Evidence and execution state

`PYTHON_NATIVE_CLOSURE_BASELINE = NOT_OBSERVED`.

`GENERATION_B_ELIGIBILITY = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`.

`OPTIONAL_TOOL_SEED_REGISTRY_V1 = []`.

No real profile-freeze measurement, venv provisioning, host scan, dependency operation, build/sign,
Generation B, live Stage B, provider/model activity or protected-media processing is performed or
authorized here. Synthetic path/census/Mach-O fixtures are future Tier-1 capability evidence only and are
not event evidence or runtime authority.

## 8. C² and frozen lower-authority plan

Governing C² remains blob
`f0d070f6e34ca107c03c8cfd35b79b246110f4a0`.

`C2_AMENDMENT_REQUIRED = NO`.

The recovery implementation plan remains byte-unchanged:

`docs/superpowers/plans/2026-09-20-gate0-recovery-evidence-dag-implementation-plan.md`

blob `827ad4e19f56812562dc93376a36f33204800a8d`.

It remains stale lower-authority material and is neither modified nor executed by this ruling.

## 9. Certification boundary

This ruling and its governed Revision-18 specification are author-side remediation candidates only. The two
finding statuses `CLOSED_IN_CANDIDATE` are candidate dispositions, not independent certification. A fresh
reviewer must start from the later frozen Review Subject, not from the metadata-only freeze commit.

This ruling authorizes no implementation, plan execution, profile-freeze measurement, runtime policy,
Gate promotion or real-media activity.
