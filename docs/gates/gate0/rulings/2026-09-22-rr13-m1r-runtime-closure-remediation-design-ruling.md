# Gate-0 RR13 M1R Runtime-Closure Remediation — Revision-14 Design Ruling

**Status:** `DURABLE_DESIGN_DECISION_RECORD — REVISION-14 CANDIDATE` — design/specification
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

## 2. Authority chain and resolution phases

This candidate preserves Revision 13 and its ruling as historical review evidence. Its exact author base
is the Revision-13 review subject `7360cfb98c619eb21850405c3da613906a595c0a`; the Revision-13 freeze
commit, RR13 reviewer heads, moderator head, owner-decision commits and canonical main are not candidate
ancestry.

Three explicit owner decisions govern and resolve only at the immutable tuples in §1: Option A
`G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1`; A2R
`G0-SEED-AUTHORITY-A2R-FROZEN-NATIVE-RUNTIME-PROFILE-V1`; and M1R
`G0-A2R-M1R-PERMISSION-NATIVE-CLOSURE-KEG-ROOT-V1`. M1R is closed owner authority. This ruling does
not choose M2/M3, reopen Option A/A2R, restore automatic toolchain drift, or invent another architecture.

Authority resolution remains three-phase: candidate-lineage objects from the Revision-14 candidate;
separately pinned owner/review/convergence objects only at their immutable commit/path/blob tuples; and
future P19(d) controller authority only after independent review, later owner approval and integration.
No candidate/reviewer/moderator/owner-decision commit substitutes for that future controller.

## 3. Binding Revision-14 decisions

### DR14-01 — Python base and run-scoped root identity

The frozen Python subject remains CPython `3.14.7`, native `arm64`, Homebrew formula
`python@3.14`, executable SHA-256
`87d4df53fd91304be5bac391fb204643c36b7df2023c04a0953bcbc7d4fdf634`.
After canonical realpath resolution that exact subject must reside under
`/opt/homebrew/Cellar/python@3.14/<versioned-keg>/...`; the containing canonical formula keg is
`PYTHON_BASE_RUNTIME_ROOT_V1`. This coherence/provenance root never replaces the frozen
version/architecture/digest checks. Exact bytes copied outside the formula domain fail. No historical keg
id is fabricated.

An eligible run-scoped venv is verifier-controlled for the candidate generation; its Python entrypoint
resolves to the exact frozen base subject; it binds lock
`requirements/gate0-macos-stage-a.lock` / SHA-256
`d20752c0a55fa9552303bce6372fdb2172934bd95ec21e26463af997d77adfbc`; and, once an owner-pinned
baseline exists, it exactly satisfies it. Its absolute path grants no authority and historical Stage-A
venv paths are not reusable. No provisioning/install is authorized.

### DR14-02 — permission-shaping native closure and absent baseline

`PYTHON_NATIVE_RUNTIME_CLOSURE_V1` covers only canonical regular native Mach-O objects in the exact
base-runtime and eligible run-scoped-venv roots. Directory symlinks do not enlarge roots; canonicalization
precedes membership; suffixes do not establish native status. Pure-Python/data/metadata/cache files are
outside this permission-shaping contract.

Each canonical row contains scope tag `BASE_RUNTIME` or `RUN_SCOPED_VENV`, canonical root-relative
UTF-8 path, and exact-byte SHA-256. Rows sort scope/path/digest bytewise; duplicates fail. The governed
specification owns the exact binary serialization. Profile identity is format token + member count +
SHA-256 of exact serialization. Raw manifest, absolute personal roots and native bytes are not retained
merely by this design.

Repository evidence contains no measured authoritative profile digest/count. Therefore
`PYTHON_NATIVE_CLOSURE_BASELINE = NOT_OBSERVED` and
`GENERATION_B_ELIGIBILITY = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`. A future local profile-freeze
measurement needs separate owner authorization, actual MEASURED digest/count, and then a later narrow
owner-approved seed-profile record. This ruling authorizes none of those acts.

The lock is authorized package-policy input; the native profile is measured installed permission-shaping
surface. Neither implies the other or full Python software-supply-chain integrity. Pure-Python/data
integrity is outside this contract.

### DR14-03 — Domain P under M1R

Python roots are bounded scan containers, not lexical permission grants. Python native seed membership is
exactly the identity set represented by the verifier-recomputed owner-pinned M1R profile. Addition,
removal, relocation, replacement or byte mutation changes the profile and fails. While the baseline is
`NOT_OBSERVED`, Generation B has no verified Domain-P native seed authority and remains ineligible.
Graph-derived targets outside those roots still require Domain H or system rules.

### DR14-04 — coherent FFmpeg/FFprobe subject

`HOMEBREW_FFMPEG_KEG_ROOT_V1` requires canonical paths
`/opt/homebrew/Cellar/ffmpeg/<keg-id>/bin/ffmpeg` and
`/opt/homebrew/Cellar/ffmpeg/<same-keg-id>/bin/ffprobe`, making the shared canonical keg the coherent
event-time subject. FFmpeg still must be `9.0.1` / `arm64` /
`9f5ddd4f8b36eb07b0c5d60ab6ea1e618bedd70bc45feab82b4dc23be1596ad1`; FFprobe still must be
`9.0.1` / `arm64` /
`0ecd5e1affb1466b129b4f65bee261e9ab625c4d4a2e7c3e9089f63d44808605`.
Exact copies elsewhere fail; different kegs fail; `/opt/homebrew/opt/ffmpeg` is locator only; relink or
upgrade drift never updates authority. No historical keg id is fabricated.

### DR14-05 — closed S4 A2R/M1R echo

`TABLE-S4-A2R-M1R-ECHO-SCHEMA` is the complete typed security echo object. It covers frozen
Python/lock/base-root identity, M1R format and baseline state, baseline digest/count only when a future
measured owner-pinned baseline exists, FFmpeg/ffprobe identities, coherent keg-root identity, native
architecture and optional-seed registry. Missing active-state field, extra security field, wrong type or
conflict fails. Echoes remain non-authoritative. In `NOT_OBSERVED`, digest/count keys are absent rather
than null, empty, zero or synthetic.

### DR14-06 — closed native container/slice policy

`MACHO_CONTAINER_SLICE_POLICY_V1` is self-contained and project-owned. Only the exact container
magic/endianness rows in the governed specification receive their declared disposition; unlisted
encodings cannot be admitted. Before slice selection the entire fat table is validated for header/table
fit, checked arithmetic, entry fit, range overflow/bounds, no overlaps and mechanical alignment.
Unrelated slices are structurally validated but never contribute edges.

For `CPU_TYPE_ARM64`, supported raw subtypes are exactly
`CPU_SUBTYPE_ARM64_ALL = 0` and `CPU_SUBTYPE_ARM64_V8 = 1`, with no feature bits.
`CPU_SUBTYPE_ARM64E = 2`, feature-bit variants and unknown subtypes fail. Exactly one supported arm64
slice is required; zero or more than one fails, with no parser preference.

### DR14-07 — closed numeric load-command policy

`MACHO_LOAD_COMMAND_POLICY_V1` is the normative project-owned numeric table. Every exact uint32 value
maps to exactly one of `DEPENDENCY_EDGE`, `SUPPORTED_NONEDGE`, or `REJECT_UNSUPPORTED`.
The approved dependency edges remain exactly `LC_LOAD_DYLIB`, `LC_LOAD_WEAK_DYLIB`,
`LC_REEXPORT_DYLIB`, `LC_LOAD_UPWARD_DYLIB`, and `LC_LAZY_LOAD_DYLIB`.
`LC_ID_DYLIB`, `LC_RPATH` and `LC_LOAD_DYLINKER` retain non-edge roles; `LC_LOADFVMLIB` is
explicitly rejected. Every absent numeric value is automatically `REJECT_UNSUPPORTED` regardless of
parser recognition, symbolic name, `LC_REQ_DYLD`, or guessed semantics. External headers may explain
the numbers but the governed specification owns runtime policy.

### DR14-08 — context, same-byte, optional and privacy closure preserved

Expansion state remains
`(canonical_source_identity, originating_governed_executable_context)`. Existing deterministic
`@loader_path`, `@executable_path`, `@rpath`, all-context agreement, fixed-point/cycle,
de-duplication and family/order rules remain, with Python-family membership now requiring exact M1R
profile membership.

Each admitted source still uses one verifier-owned transient immutable byte image for SHA, Mach-O
container/slice parse, load-command parse and materialization; no second host read may substitute bytes.
System exclusion remains canonical `/usr/lib` and `/System/Library`.
`OPTIONAL_TOOL_SEED_REGISTRY_V1 = []`; historical mpg123/zstd names grant no seed. Raw host paths,
closure manifests, transient bytes and complete signed apps are not newly retained.

## 4. RR13 finding disposition

| Finding | Revision-14 candidate disposition |
|---|---|
| `RR13-3-AD-01` | `CLOSED_IN_CANDIDATE` by owner-approved M1R root/venv/native-profile authority and absent-baseline lifecycle |
| `RR13-3-AD-02` | `CLOSED_IN_CANDIDATE` by `HOMEBREW_FFMPEG_KEG_ROOT_V1` plus retained A2R checks |
| `RR13-3-F01` | `CLOSED_IN_CANDIDATE` by the closed typed S4 echo schema |
| `RR13-4-F01` | `CLOSED_IN_CANDIDATE` by closed container/structural/subtype policy |
| `RR13-4-F02` | `CLOSED_IN_CANDIDATE` by closed numeric command table + default reject |
| `RR13-2-N01` | `CLOSED_IN_CANDIDATE` by fresh Revision-14 matrix derivation; historical Rev13 evidence is not rewritten |

These are author-side dispositions only; independent Revision-14 review is required.

## 5. Preserved oracle, evidence and experimental boundaries

RR13-1 PASS and RR13-2 PASS are preserved. The test oracle remains physically/logically absent from
ordinary production package/install/source roots, dependency manifests, production `sys.path`/module
search, ordinary import resolution and re-export/alias graphs. Programmatic selector closure, same
production core, fixed private leaf, one-shot capability and P3a/P3b/P4 capability-versus-event separation
remain unchanged.

Synthetic Tier-1 fixtures may contain synthetic roots, native manifests and expected profile values to
test algorithms. They are not profile-freeze measurements, host observations or runtime authority. They
do not create MEASURED Gate-0 evidence or authorize Generation B.

Later audit may re-evaluate retained exact S1/S8 and already-authorized provenance/results. It may not
claim historical host graph/native-profile re-observation from current host state.

## 6. C², implementation plan and execution boundary

C² rev-6 remains byte-unchanged at
`f0d070f6e34ca107c03c8cfd35b79b246110f4a0`; `C2_AMENDMENT_REQUIRED=NO`.

The frozen implementation plan remains byte-unchanged at
`827ad4e19f56812562dc93376a36f33204800a8d`. It is stale lower-authority material and is neither
modified nor authorized for execution.

Nothing here authorizes implementation, implementation-plan modification/execution, profile-freeze
measurement, `otool`, `file`, host runtime/dependency scan, Homebrew/pip query/install, build/sign,
Generation B, live Stage B, provider/model activity, dependency/model download, protected/archive media,
runtime-policy approval, Gate promotion, canonical-main mutation or Gate-0-controller mutation.

Historical B1 remains non-live and not a future pass condition. `OD_1_B_ONLY` remains fixed. P19 remains
four classes; P20 remains two modes.

## 7. Review status

This ruling is an author-side Revision-14 candidate only. It does not self-certify. A genuine conflict
with higher authority requires `NEEDS_NEW_OWNER_DECISION`; this record does not select another
architecture.

Its final blob and introducing review-subject commit are recorded forward-only by the authoring run.
