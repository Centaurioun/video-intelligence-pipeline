# Gate-0 RR11 Owner-Decision Remediation — Revision-12 Design Ruling

**Status:** `DURABLE_DESIGN_DECISION_RECORD — REVISION-12 CANDIDATE` — **design/specification
authority only**. This record is not independent certification, implementation authorization, an
implementation plan, a runtime policy decision, build/sign authorization, Generation-B authorization,
live-Stage-B authorization, provider/model authorization, protected-media authorization, Gate promotion,
or cryptographic owner attestation.

## 1. Formal decision-record identity

The table below is the normative formal record. The canonical JSON projection immediately following it
must contain **exactly the same field-name set and values**. A missing field—including
`supersession_scope`—an extra field, a changed type or a changed value makes the projection invalid.

| Field | Value |
|---|---|
| `decision_record_id` | `GATE0-RR11-OWNER-APPROVED-DEPENDENCY-CLOSURE-DESIGN-RULING-2026-09-22` |
| `record_class` | `DESIGN_AUTHORITY_RECORD` |
| `decision_scope` | `REPOSITORY_LOCAL_GATE0_ARCHITECTURE_SPECIFICATION_REMEDIATION_ONLY` |
| `decision_time` | `2026-09-22` |
| `authority` | `EXPLICIT_OWNER_USER_DELEGATION_ARCHITECTURE_SPECIFICATION_CONVERGENCE_ONLY` |
| `authority_evidence_class` | `DURABLY_RECORDED_DESIGN_DECISION+REPOSITORY_RESOLVABLE` |
| `supersedes` | `GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20` |
| `supersession_scope` | `BOUNDED_FUTURE_OD1_B1_AND_DIRECTLY_DEPENDENT_SUCCESSOR_DESIGN_PROVISIONS_ONLY` |
| `governed_spec_path` | `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` |
| `review_subject_predecessor` | `11f210a59175bc351aab766ba1a78a8035bdb72b` |
| `owner_decision_id` | `GATE0-RR11-DEPENDENCY-CLOSURE-OWNER-DECISION-2026-09-22` |
| `owner_decision_commit` | `164bec97f720683504bc740c6b4a0abccc85def9` |
| `owner_decision_path` | `docs/agent-runs/run-20260922-gate0-rev11-independent-review-v1/owner-approved-architecture-decision.md` |
| `owner_decision_blob` | `0e4bfa5acb8791dbb9c032d7668fb3e2d6a6eada` |
| `dependency_architecture` | `G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1` |
| `od_1_successor` | `OD_1_B_ONLY` |
| `historical_b1_future_pass_condition` | `false` |
| `entitlement_policy_closure` | `VERIFIER_DERIVED_ENTITLEMENT_POLICY_CLOSURE_V1` |
| `optional_seed_registry` | `EMPTY_CLOSED_SET` |
| `c2_amendment_required` | `false` |
| `runtime_policy_decision` | `SEPARATE_FUTURE_PRE_EXECUTION_ARTIFACT` |
| `implementation_authorized` | `false` |
| `cryptographic_owner_attestation_claimed` | `false` |

**Canonical machine-readable projection:**

```json
{
  "decision_record_id": "GATE0-RR11-OWNER-APPROVED-DEPENDENCY-CLOSURE-DESIGN-RULING-2026-09-22",
  "record_class": "DESIGN_AUTHORITY_RECORD",
  "decision_scope": "REPOSITORY_LOCAL_GATE0_ARCHITECTURE_SPECIFICATION_REMEDIATION_ONLY",
  "decision_time": "2026-09-22",
  "authority": "EXPLICIT_OWNER_USER_DELEGATION_ARCHITECTURE_SPECIFICATION_CONVERGENCE_ONLY",
  "authority_evidence_class": "DURABLY_RECORDED_DESIGN_DECISION+REPOSITORY_RESOLVABLE",
  "supersedes": "GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20",
  "supersession_scope": "BOUNDED_FUTURE_OD1_B1_AND_DIRECTLY_DEPENDENT_SUCCESSOR_DESIGN_PROVISIONS_ONLY",
  "governed_spec_path": "docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md",
  "review_subject_predecessor": "11f210a59175bc351aab766ba1a78a8035bdb72b",
  "owner_decision_id": "GATE0-RR11-DEPENDENCY-CLOSURE-OWNER-DECISION-2026-09-22",
  "owner_decision_commit": "164bec97f720683504bc740c6b4a0abccc85def9",
  "owner_decision_path": "docs/agent-runs/run-20260922-gate0-rev11-independent-review-v1/owner-approved-architecture-decision.md",
  "owner_decision_blob": "0e4bfa5acb8791dbb9c032d7668fb3e2d6a6eada",
  "dependency_architecture": "G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1",
  "od_1_successor": "OD_1_B_ONLY",
  "historical_b1_future_pass_condition": false,
  "entitlement_policy_closure": "VERIFIER_DERIVED_ENTITLEMENT_POLICY_CLOSURE_V1",
  "optional_seed_registry": "EMPTY_CLOSED_SET",
  "c2_amendment_required": false,
  "runtime_policy_decision": "SEPARATE_FUTURE_PRE_EXECUTION_ARTIFACT",
  "implementation_authorized": false,
  "cryptographic_owner_attestation_claimed": false
}
```

The record contains no digest of itself. Its blob and introducing commit are recorded forward-only by the
authoring run.

## 2. Authority chain and phase-correct repository resolution

This successor preserves the root, B+D1, Revision-8, failed Revision-10 and Revision-11 records as
historical authority/evidence where they do not conflict with the explicitly superseding provisions here.
Revision 11 is not rewritten.

The explicit architecture act is:

- decision id:
  `GATE0-RR11-DEPENDENCY-CLOSURE-OWNER-DECISION-2026-09-22`;
- immutable commit:
  `164bec97f720683504bc740c6b4a0abccc85def9`;
- path:
  `docs/agent-runs/run-20260922-gate0-rev11-independent-review-v1/owner-approved-architecture-decision.md`;
- blob:
  `0e4bfa5acb8791dbb9c032d7668fb3e2d6a6eada`.

It explicitly selected:

`G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1`.

Three resolution phases are normative:

1. **candidate-lineage:** objects actually present in the Revision-12 candidate tree are resolved at the
   candidate SHA;
2. **separately pinned immutable repository objects:** the owner decision and RR11 reviewer evidence are
   resolved only at their declared immutable commit/path/blob tuples; they are not falsely described as
   candidate-lineage objects;
3. **future integrated controller:** only after independent review, later owner approval and integration
   may P19(d) bind the then-governing `base_controller_commit`. No candidate/reviewer/moderator SHA
   substitutes.

This closes `RR11-1-NB02` without changing the future controller authority model.

## 3. Binding Revision-12 decisions

### DR12-01 — exact verifier-owned event-time seed subjects

Tool-family production seeds are only the verifier-resolved exact event-time FFmpeg and FFprobe
executable/installation identities plus the closed optional registry of DR12-03. Python-family seed is the
exact verifier-resolved Python executable actually governing the generation and its exact versioned runtime
installation/root.

Configured/operator paths are locators/echoes, not final identities. Symlinks and mutable Homebrew
`opt` aliases must resolve to exact version-specific subjects. Seed identities must agree exactly with
the pre-build S4 tool/source blob and version identity and be coherent with S3 execution configuration.
Missing, mismatching or ambiguous identity makes the generation ineligible.

No new DAG node is created.

### DR12-02 — one deterministic Mach-O closure and deterministic family/order

Every admitted Mach-O seed/node is traversed under one fixed-point algorithm that:

- reads governed Mach-O dependency load commands;
- deterministically resolves absolute paths, `@loader_path`, `@executable_path` and `@rpath`;
- uses only the governed object's `LC_RPATH` semantics for `@rpath`;
- canonicalizes each event-time target;
- excludes only the closed macOS system domains `/usr/lib` and `/System/Library`;
- recursively traverses every admitted non-system Mach-O dependency;
- uses a visited set keyed by canonical source identity;
- allows fully resolved cycles;
- fails on unresolved/ambiguous edges or `@rpath` targets.

Runtime tracing, arbitrary directory recursion, host-prefix enumeration and open-ended tree scans are not
entitlement authority.

After closure, the same canonical source identity appears at most once globally. A dependency inside the
exact governed Python runtime installation belongs to the Python/runtime family. Otherwise a dependency
reachable from FFmpeg/FFprobe/a design-authorized optional tool seed belongs to the tool family. An
unresolved family conflict fails closed.

Each family is ordered by UTF-8 bytewise ascending canonical source-identity string, receives zero-based
roles and is materialized under the generation root. S1 contains only generation-root canonical role
paths, never host source paths.

### DR12-03 — closed optional/dlopen registry

The Revision-12 production registry is exactly the empty set:

`OPTIONAL_TOOL_SEED_REGISTRY_V1 = []`.

Repository history records special-case Homebrew discovery for `mpg123` and `zstd` and records a
successful signed synthetic run after tool-dependency entitlement roots were added. It does not retain
component-specific evidence showing that either component was individually required as an optional/dlopen
seed. Neither is therefore granted a Revision-12 production seed merely for historical compatibility.

This does not claim either component is unnecessary. A future non-empty optional registry requires a new
design-authority revision.

For any future design-authorized registry entry, the semantic package/component role must resolve to
exactly one version-specific event-time subject; absence or ambiguity fails closed. “Latest directory”
globs are never authority.

### DR12-04 — programmatic oracle/measurer selection is closed

Revision 11's same-production-core, exact call-site, leaf-only test substitution, one-shot capability and
P3a/P3b/P4 truth remain unchanged.

The governed production N4a boundary has one fixed private internal leaf measurement primitive. No
production caller selects it. The test harness may instrument that exact leaf only inside the test process,
and the test oracle implementation remains outside production.

Mechanical negative inspection covers both:

- configuration/data surfaces: CLI, environment, artifact/schema, runtime policy, producer fields,
  build/runtime-adapter configuration and feature/config switches;
- programmatic production surfaces: signatures, constructors, callable/DI parameters, setters, mutators,
  factories, registries, plugin/provider maps, callbacks/hooks, strategy objects, public/internal measurer
  APIs, module-loader/import hooks, mutable production measurer/helper globals, generic callable/helper
  config, dynamic dispatch tables and equivalents.

Falsifiers such as `measure_and_handoff(..., measurer=...)`,
`set_measurement_primitive(fn)`, or `MEASURER_REGISTRY[...]` must fail Tier-1. The claim is bounded to
governed production interfaces; it is not a proof against arbitrary malicious source editing.

This closes `RR11-2-F01`.

### DR12-05 — non-lossy successor projection

The §1 formal field table and canonical machine projection are exact field/value mirrors. Static review
must compare their complete key sets and typed values. A machine-only consumer therefore receives the
same bounded `supersession_scope` as the normative record.

This closes `RR11-1-NB01`.

## 4. Dependency fail-closed and privacy law

At minimum, generation is ineligible if:

- a seed locator cannot resolve uniquely;
- a mutable alias cannot resolve to one version-specific subject;
- FFmpeg/FFprobe/Python resolved identity disagrees with S3/S4;
- a Mach-O edge is unresolved or ambiguous;
- `@rpath` resolution is ambiguous;
- a design-required optional seed is absent or ambiguous;
- family assignment is ambiguous;
- a dependency cannot be lawfully materialized;
- a dependency maps outside the permitted local subject domain;
- a producer attempts to alter inventory membership/cardinality/family/order;
- an open-ended host/tree/runtime scan is used as authority.

Raw dependency graph bytes, raw host source paths, raw `otool` output, Homebrew Cellar enumeration,
discovery fingerprints and personal paths are not newly retained. Event-time inspection is transient.
Existing S7/S11/S13 evidence surfaces remain the model; no new retained discovery artifact is authorized.

Later audit may verify retained exact S1, retained exact S8, expected entitlement-policy reconstruction and
already-authorized event-time result/provenance records. It may not claim that a later host re-observed the
historical graph or that current `otool` output proves the historical event.

## 5. Preserved Revision-11 contracts and C²

Unchanged in truth:

- formal forward-only root supersession;
- candidate-time versus future-controller separation, now made phase-correct for separately pinned objects;
- C² rev-6 remains unchanged with `C2_AMENDMENT_REQUIRED=NO`;
- Evidence-DAG graph mechanics and additive topology;
- P19 remains four reference classes;
- P20 remains two retention modes;
- Mode B remains exactly the existing two measurement-only keys;
- historical B1 remains non-live;
- `OD_1_B_ONLY` remains fixed with no runtime selector;
- type-strict plist equality;
- same-production-core oracle test;
- leaf-only test substitution;
- one-shot capability;
- P3a/P3b/P4 truth;
- capability-versus-event separation;
- privacy projection;
- complete signed application non-retention.

The dependency revision changes only how lawful S1 dependency membership is verifier-derived before freeze;
the renderer's same-S1 semantics are unchanged. No C² amendment is introduced.

## 6. Historical B1 and frozen implementation plan

Historical B1 remains exactly:

`c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`.

It is historical evidence only and not a future Generation-B pass condition. The historical live codes
`BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` and `BASELINE_ANCHOR_NOT_APPLIED` are not resurrected.
The successor remains `OD_1_B_ONLY`; no runtime A/B selector exists.

The frozen recovery implementation plan remains byte-unchanged at
`827ad4e19f56812562dc93376a36f33204800a8d`. It is stale lower-authority material, not approved for
execution, and is not revised by this ruling.

## 7. Runtime-policy and execution boundary

This record cannot be consumed as runtime `ALLOW`. Future Generation-B runtime policy remains a separate
pre-execution artifact under canonical contracts and C².

Nothing in this record authorizes:

- implementation or implementation-plan modification/execution;
- `otool`, dependency scanning, build/sign or `codesign`;
- Generation B or live Stage B;
- provider/model calls, network egress, model/dependency downloads;
- protected/archive-media processing or source mutation;
- runtime-policy approval;
- Gate promotion;
- canonical-main or Gate-0-controller mutation.

## 8. Review status and forward-only identity

This ruling is authored as a Revision-12 candidate under the explicit owner architecture decision. It is
not independently certified by its author. Its blob and introducing commit are recorded forward-only by
the authoring run.

If independent review identifies a contradiction requiring a genuinely new owner decision, the candidate
must stop at `NEEDS_NEW_OWNER_DECISION`; this ruling does not choose another dependency architecture.
