# Gate-0 RR14 Specification-Closure Remediation Design Ruling — Revision 15

**Decision record:** `GATE0-RR14-SPECIFICATION-CLOSURE-REMEDIATION-DESIGN-RULING-2026-09-22`  
**Role:** successor architecture/specification authority record for the bounded Revision-15 closure of the six independently verified RR14 specification defects.  
**Authority limit:** architecture/specification convergence only. This record is not implementation authorization, an implementation plan, runtime policy, profile-freeze authorization, build/sign authorization, Generation-B authorization, live Stage-B authorization, provider/model authorization, dependency-install authorization, protected-media authorization, Gate promotion, or cryptographic owner attestation.

## 1. Formal decision-record identity

The table below is normative. The labelled canonical JSON projection immediately following it MUST contain exactly the same field-name set and typed values. Missing, added or changed fields invalidate the projection.

| Field | Value |
|---|---|
| `decision_record_id` | `GATE0-RR14-SPECIFICATION-CLOSURE-REMEDIATION-DESIGN-RULING-2026-09-22` |
| `record_class` | `DESIGN_AUTHORITY_RECORD` |
| `decision_scope` | `REPOSITORY_LOCAL_GATE0_REV15_RR14_SPECIFICATION_CLOSURE_REMEDIATION_ONLY` |
| `decision_time` | `2026-09-22` |
| `authority` | `EXPLICIT_OWNER_USER_DELEGATION_ARCHITECTURE_SPECIFICATION_CONVERGENCE_ONLY` |
| `authority_evidence_class` | `EXPLICIT_CURRENT_OWNER_DELEGATION+DURABLY_RECORDED_OWNER_DECISIONS+INDEPENDENT_RR14_MODERATOR_CONVERGENCE+REPOSITORY_RESOLVABLE` |
| `supersedes` | `GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20` |
| `supersession_scope` | `REVISION_15_RR14_SPECIFICATION_CLOSURE_AND_DIRECTLY_DEPENDENT_PROVISIONS_ONLY` |
| `governed_spec_path` | `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` |
| `review_subject_predecessor` | `0d7e093d3651ed6d8ea1ac241291c5e964792d35` |
| `predecessor_revision_id` | `REVISION 14 — M1R RUNTIME-CLOSURE REMEDIATION SUCCESSOR` |
| `predecessor_spec_blob` | `71f20ebc9a20992396cd508d1ae555d991096b55` |
| `predecessor_successor_record_id` | `GATE0-RR13-M1R-RUNTIME-CLOSURE-REMEDIATION-DESIGN-RULING-2026-09-22` |
| `predecessor_successor_record_path` | `docs/gates/gate0/rulings/2026-09-22-rr13-m1r-runtime-closure-remediation-design-ruling.md` |
| `predecessor_successor_record_blob` | `1d7ec387334edd8878aef887d75233bb7456586e` |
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
  "decision_record_id": "GATE0-RR14-SPECIFICATION-CLOSURE-REMEDIATION-DESIGN-RULING-2026-09-22",
  "record_class": "DESIGN_AUTHORITY_RECORD",
  "decision_scope": "REPOSITORY_LOCAL_GATE0_REV15_RR14_SPECIFICATION_CLOSURE_REMEDIATION_ONLY",
  "decision_time": "2026-09-22",
  "authority": "EXPLICIT_OWNER_USER_DELEGATION_ARCHITECTURE_SPECIFICATION_CONVERGENCE_ONLY",
  "authority_evidence_class": "EXPLICIT_CURRENT_OWNER_DELEGATION+DURABLY_RECORDED_OWNER_DECISIONS+INDEPENDENT_RR14_MODERATOR_CONVERGENCE+REPOSITORY_RESOLVABLE",
  "supersedes": "GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20",
  "supersession_scope": "REVISION_15_RR14_SPECIFICATION_CLOSURE_AND_DIRECTLY_DEPENDENT_PROVISIONS_ONLY",
  "governed_spec_path": "docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md",
  "review_subject_predecessor": "0d7e093d3651ed6d8ea1ac241291c5e964792d35",
  "predecessor_revision_id": "REVISION 14 — M1R RUNTIME-CLOSURE REMEDIATION SUCCESSOR",
  "predecessor_spec_blob": "71f20ebc9a20992396cd508d1ae555d991096b55",
  "predecessor_successor_record_id": "GATE0-RR13-M1R-RUNTIME-CLOSURE-REMEDIATION-DESIGN-RULING-2026-09-22",
  "predecessor_successor_record_path": "docs/gates/gate0/rulings/2026-09-22-rr13-m1r-runtime-closure-remediation-design-ruling.md",
  "predecessor_successor_record_blob": "1d7ec387334edd8878aef887d75233bb7456586e",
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

Revision 15 preserves Revision 14 and its ruling as historical review evidence. It does not reopen Option A, A2R, M1R, C², OD-1, P19/P20, the frozen implementation plan, or any execution-authority boundary.

The independently adjudicated RR14 closure scope is exactly:
`RR14-2-F01`, `RR14-2-F02`, `RR14-2-F03`, `RR14-2-F04`, `RR14-3-F01`, and `RR14-3-F02`.

Each repair MUST remain specification closure inside the three immutable owner decisions. No repair may authorize implementation, runtime-policy approval, venv provisioning, dependency installation/download, profile-freeze measurement, build/sign, Generation B, live Stage B, provider/model activity, protected/archive media, or Gate promotion.

## 3. Successor decisions to be encoded in the governed Revision-15 specification

Revision 15 binds the exact moderator-adjudicated mechanics:

- generation-derived `GENERATION_NAMESPACE_V1` and `RUN_SCOPED_VENV_ROOT_V1`, with exclusive one-generation verifier reservation and fail-closed collision/reuse/alias handling;
- exhaustive bounded Python-root enumeration, closed symlink/cross-root scope law, and exact lossless UTF-8 path identity;
- exact active-state S4 key sets with rejection of every undeclared/duplicate/alias/missing/wrong-type/conflicting member;
- complete FAT32/FAT64 outer structural grammar with mathematical-integer validation, metadata disjointness, nonzero slices, opaque unrelated payloads, permitted gaps/trailing bytes, and selected-arm64 inner/outer equality;
- project-owned `TABLE-MACHO-LOAD-COMMAND-STRUCTURE-V1`, one complete structural row for every accepted numeric load-command row, with parser-library behavior non-normative.

The numeric `MACHO_LOAD_COMMAND_POLICY_V1` dispositions remain unchanged by default. Unknown numeric values remain `REJECT_UNSUPPORTED` without stripping `LC_REQ_DYLD`.

## 4. Preserved evidence lifecycle

`PYTHON_NATIVE_CLOSURE_BASELINE = NOT_OBSERVED`.

`GENERATION_B_ELIGIBILITY = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`.

A future profile-freeze sequence remains: separate owner authorization → actual local measurement → genuinely `MEASURED` digest/count → later narrow owner-approved seed-profile record → only then usable baseline authority.

This ruling performs and authorizes none of those acts.

## 5. Frozen lower-authority plan

The implementation plan remains frozen at blob
`827ad4e19f56812562dc93376a36f33204800a8d`.
It is stale lower-authority material. Revision 15 neither modifies nor executes it.

## 6. Certification boundary

This ruling is an author-produced successor candidate. It is not independent certification. Independent Revision-15 review is required before any later owner/integration action.


## 7. Binding Revision-15 closure decisions

### DR15-01 — generation-derived run-scoped venv binding

The existing P2 verifier-derived `generation_identity` determines exactly:
`/private/tmp/vip-gate0/<generation_identity>` and
`/private/tmp/vip-gate0/<generation_identity>/runtime/python-venv`.
The namespace must be exclusively verifier-reserved for exactly one generation. Pre-existing collision,
reuse, symlink/alias substitution, another-generation ownership, non-derived locator, or inability to
establish exclusive verifier ownership fails. This binding is not seed authority and authorizes no
directory creation, venv provisioning, package installation or profile-freeze measurement.

### DR15-02 — exhaustive bounded enumeration and cross-root scope

The two canonical Python roots are disjoint and non-nested. Every entry beneath every real directory is
recursively enumerated lstat-first. Directory symlinks fail and are not traversed; dangling and unsupported
filesystem entries fail. File symlinks produce no alias row and are classified by the one authorized root
that owns their canonical regular-file target. Repeated aliases collapse before serialization. Hardlink
pathnames remain pathname subjects. Canonical relative path identity is exact lossless UTF-8 with no
Unicode normalization or case folding.

### DR15-03 — exact S4 key sets

`NOT_OBSERVED` has exactly the 20 non-baseline-value keys named by the governed spec.
`MEASURED_AND_OWNER_PINNED` has exactly those keys plus both baseline digest/count keys. Every undeclared,
duplicate, alias, missing, wrong-type or conflicting member fails. S4 remains non-authoritative.

### DR15-04 — complete FAT outer grammar

Supported FAT32/FAT64 big-endian containers use fixed 8-byte headers and respectively 20-byte/32-byte
entries. All disk fields decode at declared widths; validation arithmetic uses mathematical non-negative
integers. `nfat_arch >= 1`; complete table fit, positive slice size, metadata disjointness, in-file ranges,
pairwise disjoint ranges, exact alignment and FAT64 reserved-zero are mandatory. Gaps/trailing bytes are
permitted and ignored. Non-selected architecture payloads are opaque after outer validation. Exactly one
allowed ARM64 slice is selected and its supported thin inner CPU type/subtype must equal the outer entry.

### DR15-05 — complete accepted-command structural grammar

The numeric `MACHO_LOAD_COMMAND_POLICY_V1` remains unchanged: 54 numeric rows, unknown values default
`REJECT_UNSUPPORTED` without stripping `LC_REQ_DYLD`. The governed spec adds project-owned
`TABLE-MACHO-LOAD-COMMAND-STRUCTURE-V1` with exactly one structural row for every accepted numeric value.
No accepted command may defer well-formedness to parser/library defaults. All fixed sizes, count formulas,
lc_str offsets/NULs, reserved/padding bytes, command-region bounds and trailing-byte laws are project-owned.

For accepted `SUPPORTED_NONEDGE` commands containing references to other file regions, Revision 15 uses
external-reference policy **A**: V1 command structural validity checks command-local fields/ranges only and
deliberately does not dereference/validate the referenced external data as part of command validity. This
preserves dependency-edge scope and removes parser-strictness divergence without adding an external-content
dependency contract.

## 8. Preservation rulings

RR14-1 PASS and RR14-4 PASS are preserved. C² remains unamended. No DAG node, stage, rank, predicate,
failure code, P19 class, P20 mode, retained raw native-closure artifact, runtime selector or optional seed
is introduced. `OPTIONAL_TOOL_SEED_REGISTRY_V1 = []`. Historical B1 is not a future pass condition and
`OD_1_B_ONLY` remains fixed.

The frozen implementation plan remains blob
`827ad4e19f56812562dc93376a36f33204800a8d` and is neither modified nor executed.

## 9. RR14 finding disposition

| Finding | Candidate disposition |
|---|---|
| `RR14-2-F01` | `CLOSED_IN_CANDIDATE` |
| `RR14-2-F02` | `CLOSED_IN_CANDIDATE` |
| `RR14-2-F03` | `CLOSED_IN_CANDIDATE` |
| `RR14-2-F04` | `CLOSED_IN_CANDIDATE` |
| `RR14-3-F01` | `CLOSED_IN_CANDIDATE` |
| `RR14-3-F02` | `CLOSED_IN_CANDIDATE` |

No row requires a new owner architecture decision. These are author-side candidate dispositions and do
not self-certify independent closure.

## 10. Evidence / execution boundary

`PYTHON_NATIVE_CLOSURE_BASELINE = NOT_OBSERVED`.
`GENERATION_B_ELIGIBILITY = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`.

The only lawful future baseline sequence remains: separate owner authorization → actual local measurement
→ genuinely MEASURED digest/count → later narrow owner-approved seed-profile record → event-time exact
recomputation. This ruling performs and authorizes none of those acts.

Independent Revision-15 review is required.