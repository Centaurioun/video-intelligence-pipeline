# Gate-0 RR13 M1R Runtime-Closure Remediation — Revision-14 Design Ruling

**Status:** `DURABLE_DESIGN_DECISION_RECORD — REVISION-14 CANDIDATE SKELETON` — design/specification
authority only. This record is not independent certification, implementation authorization, an
implementation plan, runtime policy, profile-freeze authorization, build/sign authorization, Generation-B
authorization, live Stage-B authorization, provider/model authorization, protected-media authorization,
Gate promotion, or cryptographic owner attestation.

## 1. Formal decision-record identity

The table below is normative. The labelled canonical JSON projection immediately following it MUST contain
exactly the same field-name set and typed values. Missing, added or changed fields invalidate the projection.

| Field | Value |
|---|---|
| `decision_record_id` | `GATE0-RR13-M1R-RUNTIME-CLOSURE-REMEDIATION-DESIGN-RULING-2026-09-22` |
| `record_class` | `DESIGN_AUTHORITY_RECORD` |
| `decision_scope` | `REPOSITORY_LOCAL_GATE0_REV14_M1R_ARCHITECTURE_SPECIFICATION_REMEDIATION_ONLY` |
| `decision_time` | `2026-09-22` |
| `authority` | `EXPLICIT_OWNER_USER_DELEGATION_ARCHITECTURE_SPECIFICATION_CONVERGENCE_ONLY` |
| `authority_evidence_class` | `EXPLICIT_CURRENT_OWNER_DELEGATION+DURABLY_RECORDED_OWNER_DECISIONS+REPOSITORY_RESOLVABLE` |
| `supersedes` | `GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20` |
| `supersession_scope` | `REVISION_14_M1R_RUNTIME_CLOSURE_AND_RR13_DIRECTLY_DEPENDENT_CLOSURE_PROVISIONS_ONLY` |
| `governed_spec_path` | `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` |
| `review_subject_predecessor` | `7360cfb98c619eb21850405c3da613906a595c0a` |
| `predecessor_successor_record_id` | `GATE0-RR12-A2R-SEED-AUTHORITY-REMEDIATION-DESIGN-RULING-2026-09-22` |
| `predecessor_successor_record_path` | `docs/gates/gate0/rulings/2026-09-22-rr12-a2r-seed-authority-remediation-design-ruling.md` |
| `predecessor_successor_record_blob` | `96889dd8a309e5056dd8cdea7ebae9a867eae6f8` |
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
| `python_native_runtime_closure_format` | `PYTHON_NATIVE_RUNTIME_CLOSURE_V1` |
| `python_native_closure_baseline` | `NOT_OBSERVED` |
| `generation_b_eligibility` | `BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE` |
| `ffmpeg_keg_root_identity` | `HOMEBREW_FFMPEG_KEG_ROOT_V1` |
| `macho_container_slice_policy` | `MACHO_CONTAINER_SLICE_POLICY_V1` |
| `macho_load_command_policy` | `MACHO_LOAD_COMMAND_POLICY_V1` |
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
  "decision_record_id": "GATE0-RR13-M1R-RUNTIME-CLOSURE-REMEDIATION-DESIGN-RULING-2026-09-22",
  "record_class": "DESIGN_AUTHORITY_RECORD",
  "decision_scope": "REPOSITORY_LOCAL_GATE0_REV14_M1R_ARCHITECTURE_SPECIFICATION_REMEDIATION_ONLY",
  "decision_time": "2026-09-22",
  "authority": "EXPLICIT_OWNER_USER_DELEGATION_ARCHITECTURE_SPECIFICATION_CONVERGENCE_ONLY",
  "authority_evidence_class": "EXPLICIT_CURRENT_OWNER_DELEGATION+DURABLY_RECORDED_OWNER_DECISIONS+REPOSITORY_RESOLVABLE",
  "supersedes": "GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20",
  "supersession_scope": "REVISION_14_M1R_RUNTIME_CLOSURE_AND_RR13_DIRECTLY_DEPENDENT_CLOSURE_PROVISIONS_ONLY",
  "governed_spec_path": "docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md",
  "review_subject_predecessor": "7360cfb98c619eb21850405c3da613906a595c0a",
  "predecessor_successor_record_id": "GATE0-RR12-A2R-SEED-AUTHORITY-REMEDIATION-DESIGN-RULING-2026-09-22",
  "predecessor_successor_record_path": "docs/gates/gate0/rulings/2026-09-22-rr12-a2r-seed-authority-remediation-design-ruling.md",
  "predecessor_successor_record_blob": "96889dd8a309e5056dd8cdea7ebae9a867eae6f8",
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
  "python_native_runtime_closure_format": "PYTHON_NATIVE_RUNTIME_CLOSURE_V1",
  "python_native_closure_baseline": "NOT_OBSERVED",
  "generation_b_eligibility": "BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE",
  "ffmpeg_keg_root_identity": "HOMEBREW_FFMPEG_KEG_ROOT_V1",
  "macho_container_slice_policy": "MACHO_CONTAINER_SLICE_POLICY_V1",
  "macho_load_command_policy": "MACHO_LOAD_COMMAND_POLICY_V1",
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

The record contains no digest or commit identity of itself. Those values are recorded forward-only by the
authoring run.

## 2. Authority chain and bounded scope

This Revision-14 successor preserves Revision 13 and its ruling as historical review evidence. It resolves
Option A, A2R, and M1R only at their separately pinned immutable owner-decision tuples above. Reviewer and
moderator objects are evidence and adjudication inputs, not candidate ancestry or future runtime authority.

M1R is closed owner authority. This successor may encode its already-approved native-runtime closure and
coherent-keg semantics and repair the directly dependent RR13 specification findings. It may not choose
M2/M3, reopen Option A/A2R, broaden runtime authority, approve runtime policy, or authorize execution.

## 3. Revision-14 binding direction

Revision 14 will preserve all independently accepted Revision-13 authority, C², oracle-isolation,
context-sensitive resolution, fixed-point, same-byte, system-domain, optional-registry, de-duplication,
family/order, privacy and later-audit surfaces while making the owner-approved M1R rules mechanically
single-valued.

The finished ruling will bind the governed specification's exact definitions of
`PYTHON_BASE_RUNTIME_ROOT_V1`, `PYTHON_NATIVE_RUNTIME_CLOSURE_V1`,
`HOMEBREW_FFMPEG_KEG_ROOT_V1`, the closed S4 A2R/M1R echo schema,
`MACHO_CONTAINER_SLICE_POLICY_V1`, and `MACHO_LOAD_COMMAND_POLICY_V1`.

## 4. Baseline and execution boundary

The current authoritative native-closure baseline is `NOT_OBSERVED`. No digest or member count is
inferred from the lock, historical Stage-A prose, or a historical virtual-environment path. Generation B
remains `BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE` until a separately authorized future local
profile-freeze measurement yields MEASURED digest/count and a later narrow owner-approved seed-profile
record pins them.

This ruling authorizes none of those future operations. It also authorizes no host/runtime inspection,
Homebrew/pip operation, dependency installation, implementation-plan mutation/execution, implementation,
build/sign, Generation B, live Stage B, provider/model activity, protected/archive-media operation,
runtime-policy decision, Gate promotion, canonical-main mutation, or Gate-0-controller mutation.

## 5. Review status

This is the Checkpoint-A skeleton on the isolated Revision-14 author branch. It does not self-certify and
does not claim closure before the governed specification and final ruling are mechanically reverified.
