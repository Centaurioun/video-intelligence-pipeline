# Gate-0 Revision-10 Independent-Review Remediation — Revision-11 Design Ruling

**Status:** `DURABLE_DESIGN_DECISION_RECORD — REVISION-11 CANDIDATE` — **design/specification
authority only**. This record is not independent certification, implementation authorization, an
implementation plan, a runtime policy decision, Generation-B authorization, live Stage-B authorization,
Gate promotion, or cryptographic owner attestation.

## 1. Formal decision-record identity

| Field | Value |
|---|---|
| `decision_record_id` | `GATE0-REV10-INDEPENDENT-REVIEW-REMEDIATION-DESIGN-RULING-2026-09-22` |
| `record_class` | `DESIGN_AUTHORITY_RECORD` |
| `decision_scope` | repository-local Gate-0 architecture/specification remediation for the recovery Evidence-DAG specification only |
| `decision_time` | `2026-09-22` |
| `authority` | explicit owner/user delegation of architecture/specification convergence to the sole Revision-11 remediation author, exercising the same repository-local design authority class as the root ruling and the owner-delegated moderator convergence; no implementation, runtime-policy, execution, signing, provider/model, protected-media or Gate-promotion authority is included |
| `authority_evidence_class` | `DURABLY_RECORDED_DESIGN_DECISION+REPOSITORY_RESOLVABLE` |
| `supersedes` | `GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20` |
| `supersession_scope` | only the explicitly named future-generation OD-1/B1 and directly dependent successor-design provisions stated in this record; historical evidence and unaffected predecessor decisions remain preserved |
| `governed_spec_path` | `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` |
| `review_subject_predecessor` | failed Revision-10 subject `47f4456ef813c081f26297237a0801358b5da7fe` |
| `cryptographic_owner_attestation_claimed` | `false` |
| `runtime_policy_decision` | `SEPARATE_FUTURE_PRE_EXECUTION_ARTIFACT` |
| `implementation_authorized` | `false` |

The `authority` field records the existing explicit owner/user delegation for
architecture/specification convergence. That delegation is durably reflected by the owner-delegated
moderator convergence at
`review/gate0-rev8-moderator-convergence-v1@778079793affc04dfefd41f90b2da18fbd0ee41a`,
`docs/agent-runs/run-20260922-gate0-rev10-independent-review-v1/moderator-convergence-and-rev11-direction.md`,
blob `8003799e84682e11945b48dd6c2ad7d350c4d59c`. The authority is deliberately scoped to
design/specification only and is at least equal in design class to the direct owner-delegated
repository-local design authority declared by the root ruling. No cryptographic owner act is claimed.

**Canonical machine-readable projection:**

```json
{
  "decision_record_id": "GATE0-REV10-INDEPENDENT-REVIEW-REMEDIATION-DESIGN-RULING-2026-09-22",
  "record_class": "DESIGN_AUTHORITY_RECORD",
  "authority": "EXPLICIT_OWNER_USER_DELEGATION_ARCHITECTURE_SPECIFICATION_CONVERGENCE_ONLY",
  "authority_evidence_class": "DURABLY_RECORDED_DESIGN_DECISION+REPOSITORY_RESOLVABLE",
  "cryptographic_owner_attestation_claimed": false,
  "decision_time": "2026-09-22",
  "supersedes": "GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20",
  "governed_spec_path": "docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md",
  "od_1_successor": "OD_1_B_ONLY",
  "historical_b1_future_pass_condition": false,
  "entitlement_policy_closure": "VERIFIER_DERIVED_ENTITLEMENT_POLICY_CLOSURE_V1",
  "dependency_membership_authority": "VERIFIER_DERIVED_BEFORE_S1_FREEZE",
  "c2_amendment_required": false,
  "runtime_generation_policy_decision": "SEPARATE_FUTURE_PRE_EXECUTION_ARTIFACT",
  "implementation_authorized": false
}
```

This record deliberately contains no SHA, tree id, blob id, or digest of itself. Its repository identity
is recorded forward-only by the Revision-11 authoring evidence after the object exists.

## 2. Authority chain and historical preservation

The complete design lineage consumed by this successor is:

1. root ruling:
   `GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20`,
   `docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md`,
   blob `8259d48aac1bac40878a5288fc70e95f353431ac`;
2. historical B+D1 ruling:
   `docs/gates/gate0/rulings/2026-09-22-n4a-boundary-primitive-design-ruling.md`,
   blob `82f035fbe45f4af99a72174b7af7bdb54609789e`;
3. Revision-8 convergence ruling:
   `docs/gates/gate0/rulings/2026-09-22-rev8-review-convergence-design-ruling.md`,
   blob `9570052f5b3af5a180f13bbdcd1dc246566e2c1d`;
4. failed Revision-10 successor ruling:
   `docs/gates/gate0/rulings/2026-09-22-rev9-targeted-review-successor-design-ruling.md`,
   blob `92d16cfdcb3bf72eb701a51c09c7cbbc5104830b`;
5. current owner-delegated moderator convergence:
   `review/gate0-rev8-moderator-convergence-v1@778079793affc04dfefd41f90b2da18fbd0ee41a`,
   blob `8003799e84682e11945b48dd6c2ad7d350c4d59c`;
6. this Revision-11 successor record.

The failed Revision-10 ruling is preserved exactly as failed historical review evidence. This record does
not rewrite it, retroactively validate it, or claim that its omitted formal fields were present.

The root ruling's §6 forward-only supersession protocol is satisfied by this record's own
`decision_record_id`, explicit `supersedes` field naming the root decision-record id, design
`authority` at least equal in class to the root design authority, and repository-resolvable tracked
path. Supersession is limited: unaffected root, B+D1 and Revision-8 decisions remain governing historical
design authority where they do not conflict with the explicitly selected successor rules below.

## 3. Binding Revision-11 design decisions

### DR11-01 — formal OD-1/B1 successor

The already-selected successor remains `OD_1_B_ONLY`. Historical B1

`c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`

remains immutable historical evidence and is not a future Generation-B pass condition. The historical
codes `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` and `BASELINE_ANCHOR_NOT_APPLIED` are not restored
as live gates. No runtime A/B selector exists.

The replacement future-generation security baseline remains
`VERIFIER_DERIVED_ENTITLEMENT_POLICY_CLOSURE_V1`.

### DR11-02 — candidate-time authority is distinct from future controller evaluation

Candidate/review-time static authority verification may resolve this record and its predecessor chain on
the candidate lineage, verify their blobs, verify the formal supersession fields, and verify immutable
authority objects.

That does **not** authorize substituting the candidate, reviewer, sibling branch, mutable worktree, or
later ref for the future Gate-0 controller evaluation point.

Only after an independently reviewed successor is later approved and integrated into the governing
controller lineage may a future Generation-B evaluation freeze
`base_controller_commit`. At that future evaluation point, N1/P17/P19 arm (d) derives
`commit_id = base_controller_commit` and resolves the exact
`commit_id:repository_path` bytes. The current pre-integration controller
`246bc4abadbc74a7ff0690cd45b7b606c5354bbc` is not claimed to contain this record.

The arm-(d) lifecycle is therefore preserved and non-circular; only phase-specific availability claims are
corrected.

### DR11-03 — one production measure-and-handoff boundary, one post-measurement core

There remains exactly one governed production N4a measure-and-handoff boundary for each exact S1/S2
handoff. The production boundary has one governed measurement call site per handoff. The exact return from
that call site enters one production post-measurement core:

`measurement result => invocation-private continuity state => single-use capability`.

Tier-1 sentinel testing must invoke the same production boundary entry point, the same governed
measurement call site, and the same post-return core/code identity used by production. The only test
substitution permitted is the leaf internal measurement primitive at that exact call site.

After the measurement call returns, no branch may depend on test mode, oracle identity, measurer type,
environment, build feature, provider type, runtime adapter, alternate helper, or any other discriminator.
No alternate scalar source, post-return recomputation path, or test-only capability constructor may exist.

Tier-1 must mechanically establish the shared code identity and must include mutations/falsifiers in which
a production/test path split, post-return recomputation, or alternate scalar helper makes the capability
check fail.

This decision creates no new retained witness, DAG node, runtime nonce, sixth primitive field, or
cryptographic attestation.

### DR11-04 — test oracle is production-unreachable

The sentinel/oracle implementation is test-surface only. Production `src/` and `scripts/` surfaces
must expose no oracle/measurer selector through CLI, environment variables, artifact/schema fields,
runtime-policy fields, producer fields, build/runtime-adapter configuration, or production feature/config
switches.

A Tier-1 test process may instrument or monkeypatch only the governed leaf internal measurement primitive
at the exact production call site. Generation-B production configuration cannot request or select a
different measurer.

Tier-1 must enumerate and inspect all production activation surfaces above. It must also falsify:

- duplicate/copy of a current-invocation capability;
- second consumption after the first successful consumption;
- stale duplicate consumption after the original was consumed.

Every case fails closed.

### DR11-05 — verifier-derived dependency inventory and S1 provenance

Under `VERIFIER_DERIVED_DEPENDENCY_INVENTORY_V1`, dependency-list membership, cardinality and order are verifier-derived before S1 is frozen.

The verifier independently derives the exact ordered dependency inventory from the exact
verifier-governed tool/runtime subjects used for the generation under one closed deterministic
dependency-discovery/materialization contract. Existing discovery behavior is implementation context, not
producer authority. Producer-authored raw discovery or a producer-proposed list shape is never accepted as
the normative inventory.

For each dependency family, the verifier's event-time contract derives one ordered, duplicate-free
inventory, assigns each derived member its zero-based indexed canonical role, lawfully materializes it
under the generation root, constructs the effective S1 dependency lists from that verifier-derived
inventory, and only then freezes S1. Producer/caller input may neither add, remove, reorder, duplicate nor
choose the cardinality of those roles.

S1 is therefore a **verifier-produced canonical projection of the exact renderer-effective inputs**.
Authorized/configured external inputs may affect what the verifier lawfully observes and derives, but the
producer does not author the final S1 permission set. Exact S1 remains anchored in the existing S7 lineage,
and P3a still proves that the renderer consumed exact frozen S1.

No raw host-discovery bytes, digest or fingerprint are newly retained. No new evidence node exists. This
design does not authorize network egress, provider/model activity, dependency/model download,
protected/archive-media copying, source mutation or broader materialization. If a required dependency
cannot lawfully be materialized at its exact canonical role, the generation is ineligible.

Later audit may reconstruct expected entitlement policy from retained exact S1 and exact S8. It may not
claim to physically re-observe the historical host dependency discovery that produced event-time S1.

Tier-1 must reject, at minimum: one extra valid canonical dependency index, one missing index, reordered
entries, a duplicate entry, unauthorized large-cardinality expansion, and any producer-proposed
dependency list that differs from the verifier-derived inventory.

### DR11-06 — type-strict plist semantic equality

`VERIFIER_DERIVED_ENTITLEMENT_POLICY_CLOSURE_V1` uses type-strict plist semantics:

- plist Boolean remains Boolean;
- Boolean `true` is not numeric `1`;
- arrays remain arrays;
- strings compare exactly after the governed canonical path normalization;
- scalar/collection coercion is forbidden;
- key set and value set are both exact.

Tier-1 includes wrong-type fixtures and every wrong-type substitution fails closed.

## 4. Preserved contracts

The following remain unchanged in truth:

- P3a: exact frozen-S1 renderer handoff;
- P3b: exact effective output-root/declaration coherence on the P3a-bound S1;
- P4: exact S2 signer handoff plus required P3a binding;
- P8: exact S8 retention and exact signed embedded-payload relation;
- P14/P15: same-S1 deterministic renderer byte reproducibility and non-vacuity;
- complete signed application remains transient and prohibited from tracked retention;
- P19 remains exactly four reference classes;
- P20 remains exactly two retention modes;
- Mode-B remains exactly the two existing measurement-only keys;
- the existing five-field N4a primitive remains closed.

The governing C² rev-6 blob
`f0d070f6e34ca107c03c8cfd35b79b246110f4a0` is not modified.
`C2_AMENDMENT_REQUIRED=NO`. Same-S1 / unchanged-renderer byte reproducibility is preserved. C² §28 is
not reinterpreted as requiring every lawful future generation to equal the historical B1 literal.

The frozen recovery Evidence-DAG implementation plan remains byte-unchanged at
`827ad4e19f56812562dc93376a36f33204800a8d`. It is stale lower-authority material and is not approved
or executable by this record.

## 5. Runtime-policy and execution boundary

This record cannot be consumed as runtime `ALLOW`. The future Generation-B runtime policy decision
remains a separate pre-execution artifact under the canonical contracts and governing C² architecture.

Nothing in this record authorizes:

- implementation or implementation-plan modification/execution;
- build/sign or `codesign`;
- Generation B or live Stage B;
- provider/model calls, network egress, or downloads;
- protected/archive-media processing or source mutation;
- runtime-policy approval;
- Gate promotion;
- canonical-main mutation.

## 6. Review status and forward-only identity

This ruling is authored as the Revision-11 candidate design authority under the explicit owner/user
delegation above. It is **not independently certified** by its author. Its blob and introducing commit are
recorded forward-only by the authoring run, and the candidate is handed to a separate independent
Revision-11 review.

If independent review identifies a concrete contradiction with governing C² or authority beyond the
bounded decisions above, it must be escalated rather than silently amended.
