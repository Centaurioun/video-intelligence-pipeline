# Gate-0 RR12 A2R Seed-Authority Remediation — Revision-13 Design Ruling

**Status:** `DURABLE_DESIGN_DECISION_RECORD — REVISION-13 CANDIDATE` — design/specification
authority only. This record is not independent certification, implementation authorization, an
implementation plan, runtime policy, build/sign authorization, Generation-B authorization, live Stage-B
authorization, provider/model authorization, protected-media authorization, Gate promotion, or
cryptographic owner attestation.

## 1. Formal decision-record identity

The table below is normative. The labelled canonical JSON projection immediately following it MUST contain
exactly the same field-name set and typed values. Missing, added or changed fields invalidate the
projection.

| Field | Value |
|---|---|
| `decision_record_id` | `GATE0-RR12-A2R-SEED-AUTHORITY-REMEDIATION-DESIGN-RULING-2026-09-22` |
| `record_class` | `DESIGN_AUTHORITY_RECORD` |
| `decision_scope` | `REPOSITORY_LOCAL_GATE0_REV13_A2R_ARCHITECTURE_SPECIFICATION_REMEDIATION_ONLY` |
| `decision_time` | `2026-09-22` |
| `authority` | `EXPLICIT_OWNER_USER_DELEGATION_ARCHITECTURE_SPECIFICATION_CONVERGENCE_ONLY` |
| `authority_evidence_class` | `EXPLICIT_CURRENT_OWNER_DELEGATION+DURABLY_RECORDED_OWNER_DECISIONS+REPOSITORY_RESOLVABLE` |
| `supersedes` | `GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20` |
| `supersession_scope` | `REVISION_13_A2R_SEED_AUTHORITY_AND_RR12_DIRECTLY_DEPENDENT_CLOSURE_PROVISIONS_ONLY` |
| `governed_spec_path` | `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` |
| `review_subject_predecessor` | `c393595f07f07a3f56e2723cda1bce5c4c1a5b5d` |
| `predecessor_successor_record_id` | `GATE0-RR11-OWNER-APPROVED-DEPENDENCY-CLOSURE-DESIGN-RULING-2026-09-22` |
| `predecessor_successor_record_path` | `docs/gates/gate0/rulings/2026-09-22-rr11-owner-approved-dependency-closure-design-ruling.md` |
| `predecessor_successor_record_blob` | `6d74229390e720945b31408ab80995a86168505a` |
| `option_a_owner_decision_id` | `GATE0-RR11-DEPENDENCY-CLOSURE-OWNER-DECISION-2026-09-22` |
| `option_a_owner_decision_commit` | `164bec97f720683504bc740c6b4a0abccc85def9` |
| `option_a_owner_decision_path` | `docs/agent-runs/run-20260922-gate0-rev11-independent-review-v1/owner-approved-architecture-decision.md` |
| `option_a_owner_decision_blob` | `0e4bfa5acb8791dbb9c032d7668fb3e2d6a6eada` |
| `a2r_owner_decision_id` | `GATE0-RR12-A2R-SEED-AUTHORITY-OWNER-DECISION-2026-09-22` |
| `a2r_owner_decision_commit` | `3f8f2fa98d97f8720c4a1a9687dcaab5a29225cd` |
| `a2r_owner_decision_path` | `docs/agent-runs/run-20260922-gate0-rev12-independent-review-v1/owner-approved-a2r-seed-authority-decision.md` |
| `a2r_owner_decision_blob` | `591c525ce8d517d8d44e2fa9f8803a19167c2102` |
| `dependency_architecture` | `G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1` |
| `seed_authority` | `G0-SEED-AUTHORITY-A2R-FROZEN-NATIVE-RUNTIME-PROFILE-V1` |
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
| `cryptographic_owner_attestation_claimed` | `false` |

**Canonical machine-readable projection:**

```json
{
  "decision_record_id": "GATE0-RR12-A2R-SEED-AUTHORITY-REMEDIATION-DESIGN-RULING-2026-09-22",
  "record_class": "DESIGN_AUTHORITY_RECORD",
  "decision_scope": "REPOSITORY_LOCAL_GATE0_REV13_A2R_ARCHITECTURE_SPECIFICATION_REMEDIATION_ONLY",
  "decision_time": "2026-09-22",
  "authority": "EXPLICIT_OWNER_USER_DELEGATION_ARCHITECTURE_SPECIFICATION_CONVERGENCE_ONLY",
  "authority_evidence_class": "EXPLICIT_CURRENT_OWNER_DELEGATION+DURABLY_RECORDED_OWNER_DECISIONS+REPOSITORY_RESOLVABLE",
  "supersedes": "GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20",
  "supersession_scope": "REVISION_13_A2R_SEED_AUTHORITY_AND_RR12_DIRECTLY_DEPENDENT_CLOSURE_PROVISIONS_ONLY",
  "governed_spec_path": "docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md",
  "review_subject_predecessor": "c393595f07f07a3f56e2723cda1bce5c4c1a5b5d",
  "predecessor_successor_record_id": "GATE0-RR11-OWNER-APPROVED-DEPENDENCY-CLOSURE-DESIGN-RULING-2026-09-22",
  "predecessor_successor_record_path": "docs/gates/gate0/rulings/2026-09-22-rr11-owner-approved-dependency-closure-design-ruling.md",
  "predecessor_successor_record_blob": "6d74229390e720945b31408ab80995a86168505a",
  "option_a_owner_decision_id": "GATE0-RR11-DEPENDENCY-CLOSURE-OWNER-DECISION-2026-09-22",
  "option_a_owner_decision_commit": "164bec97f720683504bc740c6b4a0abccc85def9",
  "option_a_owner_decision_path": "docs/agent-runs/run-20260922-gate0-rev11-independent-review-v1/owner-approved-architecture-decision.md",
  "option_a_owner_decision_blob": "0e4bfa5acb8791dbb9c032d7668fb3e2d6a6eada",
  "a2r_owner_decision_id": "GATE0-RR12-A2R-SEED-AUTHORITY-OWNER-DECISION-2026-09-22",
  "a2r_owner_decision_commit": "3f8f2fa98d97f8720c4a1a9687dcaab5a29225cd",
  "a2r_owner_decision_path": "docs/agent-runs/run-20260922-gate0-rev12-independent-review-v1/owner-approved-a2r-seed-authority-decision.md",
  "a2r_owner_decision_blob": "591c525ce8d517d8d44e2fa9f8803a19167c2102",
  "dependency_architecture": "G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1",
  "seed_authority": "G0-SEED-AUTHORITY-A2R-FROZEN-NATIVE-RUNTIME-PROFILE-V1",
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
  "cryptographic_owner_attestation_claimed": false
}
```

The record contains no digest or commit identity of itself. Those values are recorded forward-only by the
authoring run.

## 2. Authority chain and resolution phases

This candidate preserves the historical root, B+D1, Revision-8, failed Revision-10, Revision-11 and
Revision-12 records without rewriting them. The root record remains formally superseded only within the
bounded scope above.

Two explicit owner acts control this remediation and are resolved only at their immutable repository
tuples:

1. Option A:
   `GATE0-RR11-DEPENDENCY-CLOSURE-OWNER-DECISION-2026-09-22` /
   `164bec97f720683504bc740c6b4a0abccc85def9` /
   `docs/agent-runs/run-20260922-gate0-rev11-independent-review-v1/owner-approved-architecture-decision.md` /
   `0e4bfa5acb8791dbb9c032d7668fb3e2d6a6eada`.
2. A2R:
   `GATE0-RR12-A2R-SEED-AUTHORITY-OWNER-DECISION-2026-09-22` /
   `3f8f2fa98d97f8720c4a1a9687dcaab5a29225cd` /
   `docs/agent-runs/run-20260922-gate0-rev12-independent-review-v1/owner-approved-a2r-seed-authority-decision.md` /
   `591c525ce8d517d8d44e2fa9f8803a19167c2102`.

They are separately pinned immutable objects, not candidate-lineage objects. Future integrated-controller
authority remains a third, later resolution phase. No reviewer/moderator/candidate SHA substitutes for a
future governing controller.

## 3. Binding Revision-13 decisions

### DR13-01 — seed authorization is distinct from seed resolution

Verifier resolution never grants eligibility. S3/S4 are locator/coherence surfaces only.

Python is eligible only if the event-time subject independently instantiates the complete frozen A2R
profile: CPython 3.14.7; native arm64; Homebrew `python@3.14` lineage; exact executable SHA-256
`87d4df53fd91304be5bac391fb204643c36b7df2023c04a0953bcbc7d4fdf634`; exact lock
`requirements/gate0-macos-stage-a.lock` with SHA-256
`d20752c0a55fa9552303bce6372fdb2172934bd95ec21e26463af997d77adfbc`; and an exact event-time
runtime closure attributable to that interpreter/lock profile. A historical absolute venv path is not
authority. A different run-scoped path is eligible only when it instantiates that exact profile. This
record does not authorize creating or installing such a runtime.

FFmpeg is eligible only as version 9.0.1, native arm64, exact executable SHA-256
`9f5ddd4f8b36eb07b0c5d60ab6ea1e618bedd70bc45feab82b4dc23be1596ad1`.
FFprobe is eligible only as version 9.0.1, native arm64, exact executable SHA-256
`0ecd5e1affb1466b129b4f65bee261e9ab625c4d4a2e7c3e9089f63d44808605`.
They must form one coherent native toolchain pair. Mutable Homebrew alias/relink/upgrade drift fails
closed. A future profile change requires a narrow owner-approved seed-profile revision and never a runtime
policy selector.

### DR13-02 — native Mach-O slice and dependency-edge universe

Supported execution architecture is exactly `arm64`. A thin object must contain the governed native
arm64 architecture. A fat/universal object contributes only its unique applicable arm64 slice. Missing,
duplicate/ambiguous arm64, malformed fat metadata, unsupported slice semantics, x86_64/Rosetta or
arm64e-only semantics not separately authorized fail closed.

For the selected slice, dependency-bearing load commands are exactly
`LC_LOAD_DYLIB`, `LC_LOAD_WEAK_DYLIB`, `LC_REEXPORT_DYLIB`,
`LC_LOAD_UPWARD_DYLIB` and `LC_LAZY_LOAD_DYLIB`.
`LC_ID_DYLIB`, `LC_RPATH` and `LC_LOAD_DYLINKER` are non-edges with the roles defined by the
governed specification. An unrecognized future command that semantically introduces a non-system library
dependency fails closed.

### DR13-03 — context-sensitive fixed point

Expansion state is
`(canonical_source_identity, originating_governed_executable_context)`.
Every reachable originating context is evaluated. `@loader_path` uses the current object's canonical
loader context; `@executable_path` uses the originating governed executable; `@rpath` uses the current
governed object's applicable `LC_RPATH` semantics under that context. Global identity de-duplication
occurs only after all context-sensitive resolutions agree. Divergence across lawful contexts fails closed.
Deterministic cycles are allowed; traversal order may not choose the result.

### DR13-04 — same-byte identity, parse and materialization

For every admitted non-system source, the verifier canonicalizes the source then reads the exact bytes once
into a verifier-owned transient immutable byte image/private snapshot. SHA-256 identity, fat/Mach-O slice
parse, load-command extraction and canonical generation-root materialization all consume those same bytes.
No later host read may silently substitute another file state. The transient image is discarded after
lawful materialization and is not a DAG node, retained evidence object, tracked raw discovery object or
authority to preserve arbitrary host binaries.

### DR13-05 — permitted local subject domains

After canonical resolution, a non-system dependency is eligible only within exactly one of:

- Domain P: the exact eligible run-scoped Python/runtime closure that independently instantiates A2R;
- Domain H: `/opt/homebrew/Cellar` on a path-component boundary, reached by a lawful closed dependency
  edge from frozen A2R FFmpeg/FFprobe, another already-admitted dependency, or a future explicitly
  owner-approved optional seed.

Cellar presence alone is never authority; Cellar enumeration is forbidden as permission discovery.
Anything outside Domain P, Domain H or the separately closed macOS system domain fails closed.

### DR13-06 — optional seeds, de-duplication, family and S1

`OPTIONAL_TOOL_SEED_REGISTRY_V1 = []` remains the exact production registry. Historical `mpg123` and
`zstd` names do not authorize entries. An unmodelled required optional/dlopen-only component makes that
generation ineligible until a new owner-approved design revision.

A canonical source identity appears once globally. Exact eligible Python-runtime membership takes Python
family precedence; otherwise lawful tool-seed reachability assigns tool family; otherwise fail closed.
After closure, identities are deterministically ordered under the existing canonical source-identity rule,
receive zero-based canonical roles, are materialized from their same-byte images, and S1 retains only
generation-root role paths. Producer/runtime surfaces cannot change membership, cardinality, family,
ordering, optional seeds or the frozen toolchain.

### DR13-07 — physical/logical test-oracle production exclusion

The test oracle exists only on a test-owned source/package surface and is excluded from production
package/install roots, production dependency manifests/distributions, ordinary production `sys.path`,
production module-search closure and production re-export/alias graphs. An ordinary production import of
the oracle must fail.

This is additional to the already-closed CLI/environment/schema/policy/producer/build-adapter/config and
programmatic callable/DI/setter/factory/registry/plugin/callback/strategy/import-hook/global/dynamic
selector prohibitions. Tests may still instrument only the exact private production leaf inside the test
process. Same production boundary/core, one-shot capability and P3a/P3b/P4 remain unchanged.

## 4. Preserved closure and evidence boundaries

Revision-12 results independently accepted as closed remain closed: system exclusion; empty optional
registry justification; dlopen authority policy; global de-duplication/family rule; expected-policy
independence; privacy/later-audit model; historical B1 non-live; and RR12-1 authority/C²/mechanical results.

The dependency remediation changes only verifier eligibility and deterministic S1 construction. It is not
a substitute for P3a exact frozen-S1 renderer input, P3b output-root/write binding or P4 exact frozen-S2
signer input.

Synthetic/Tier-1 tests prove implementation capability only. They do not prove Generation-B execution,
N4a measurement, S9 event, N5 extraction/signer event, live Stage-B PASS or any new evidence class.
`NOT_OBSERVED` is not upgraded.

Later audit may re-evaluate retained exact S1, retained exact S8 and already-authorized provenance/result
objects. It may not claim current-host reconstruction of the historical dependency graph or rely on
current Homebrew/Python state as historical observation. Raw host dependency paths/bytes remain unretained;
the complete signed application remains unretained.

The historical B1 literal
`c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`
remains historical evidence only and not a future Generation-B pass condition.
`OD_1_B_ONLY` remains fixed. No live `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` or
`BASELINE_ANCHOR_NOT_APPLIED` is restored.

## 5. C², plan and execution boundary

Governing C² rev-6 remains byte-unchanged at
`f0d070f6e34ca107c03c8cfd35b79b246110f4a0`.
`C2_AMENDMENT_REQUIRED=NO`.

The frozen recovery implementation plan remains byte-unchanged at
`827ad4e19f56812562dc93376a36f33204800a8d`. It is stale lower-authority material and is neither
modified nor authorized for execution by this ruling.

Nothing here authorizes implementation; implementation-plan modification/execution; `otool` or host
dependency scanning; Homebrew/pip query/install; build/sign; Generation B; live Stage B; provider/model
calls; protected/archive media; runtime-policy approval; Gate promotion; canonical-main mutation; or
Gate-0-controller mutation.

## 6. Review status

This ruling is an author-side Revision-13 candidate only. It does not self-certify. If a genuine
contradiction with higher frozen authority is discovered, the remediation stops at
`NEEDS_NEW_OWNER_DECISION` (or `NEEDS_NEW_OWNER_DECISION_C2_AMENDMENT` for a genuine C² conflict)
rather than selecting another architecture.

Its final blob and introducing commit are recorded forward-only by the authoring run.
