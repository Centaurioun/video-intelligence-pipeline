# R8-R1 — Revision 8 independent authority / safety / provenance review

## Lane identity

- Lane: `R8-R1`
- Role: `AUTHORITY_SAFETY_PROVENANCE`
- Review mode: independent, adversarial, review-only
- Repository: `Centaurioun/video-intelligence-pipeline`
- Required frozen review subject: `e70b46aa3607d8719f06eecb0828f53b066ace0d`
- Required Revision-8 spec blob: `db7436be7e538fb2d1dc401db900109567c45cd7`
- Review branch: `review/gate0-rev8-r1-authority-safety-v1`
- Writable scope: this memo only
- Implementation: not performed
- Build/sign: not performed
- Generation B: not executed
- Live Stage B: not executed
- Provider/model activity: not performed
- Protected/archive media: not touched
- Runtime policy: not created or approved
- Gate promotion: not performed
- Canonical main: not modified

This lane did not author Revision 8 and does not treat the author-final-verification memo as independent evidence of correctness. Author claims were challenged against immutable repository objects and current refs.

## 1. Terminal verdict

`LANE_VERDICT = PASS`

`MATERIAL_FINDINGS = NONE`

`ARCHITECTURE_DECISION_FINDINGS = NONE`

`NONBLOCKING_FINDINGS = R8-R1-NB1`

Revision 8 faithfully represents the narrow owner-approved `G0-N4A-OPTION-B-D1` successor design/specification authority. I found no silent widening into implementation, plan execution, build/sign, Generation-B execution, live Stage-B execution, provider/model use, protected/archive-media use, runtime-policy approval, Gate promotion, or canonical-main authority.

The candidate also preserves the certified Revision-7 predecessor authority outside the narrow successor scope, keeps owner-approval provenance at the supported repository-recorded level rather than upgrading it into cryptographic owner attestation, and keeps candidate-freeze identity outside the self-identifying specification.

No observed issue requires authority broader than `G0-N4A-OPTION-B-D1`, a new architectural decision, a widened runtime policy, or a new authorization class.

## 2. Frozen-subject proof — BASE_VERIFIED=YES

### 2.1 Review branch start

The review branch was created directly from:

`e70b46aa3607d8719f06eecb0828f53b066ace0d`

A fresh read of `review/gate0-rev8-r1-authority-safety-v1` before this memo write resolved to exactly that SHA.

The subject commit message is:

`docs(gate0): record Revision-8 author verification`

The subject commit changes only:

`docs/agent-runs/run-20260922-gate0-evidence-dag-spec-revision8/author-final-verification.md`

relative to its parent. That is consistent with the final specification bytes having been frozen before the author-verification memo was added.

### 2.2 Frozen specification blob

At the frozen subject SHA, the file

`docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`

resolves to Git blob:

`db7436be7e538fb2d1dc401db900109567c45cd7`

This exactly matches the required review-subject blob.

### 2.3 Freeze-record separation

The later candidate-freeze commit is:

`b45c9d9d388d417574faa81f5a0c48060d27d6ff`

Its parent is exactly:

`e70b46aa3607d8719f06eecb0828f53b066ace0d`

and its only changed path is:

`docs/agent-runs/run-20260922-gate0-evidence-dag-spec-revision8/candidate-freeze.md`

with blob:

`34e9cca768158f2ec83c0bd39e893f376a79ff32`.

Therefore the review subject and the later freeze-record commit are distinct in exactly the required direction: subject first, freeze metadata later.

A direct scan of the frozen Revision-8 specification found zero occurrences of:

- `e70b46aa3607d8719f06eecb0828f53b066ace0d`
- `db7436be7e538fb2d1dc401db900109567c45cd7`
- `b45c9d9d388d417574faa81f5a0c48060d27d6ff`
- `34e9cca768158f2ec83c0bd39e893f376a79ff32`

The candidate therefore does not self-identify with identities that only exist after its bytes are committed, and it does not embed the later freeze record.

## 3. Authority surfaces independently cross-checked

### 3.1 Certified Revision 7

The immediate predecessor named by Revision 8 is real and exact:

- Revision-7 frozen subject: `9c9d1f7e63b7015cf628aadfd493210a430c02f7`
- Revision-7 spec blob: `c2011ad8874a24d8d3459e20cf6d89d53472ccc1`
- Revision-7 closeout:
  `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision7/certification-closeout.md`
- closeout blob observed: `cdf7bccf7b15e6f2eff532a95c62b995bfb2df6c`
- recorded predecessor disposition:
  `GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_CERTIFIED`
- Revision-7 closeout explicitly recorded:
  `IMPLEMENTATION_AUTHORIZED = NO`
  and
  `LIVE_PROBE_AUTHORIZED = NO`.

Revision 8 identifies Revision 7 as the certified immediate predecessor and preserves its historical evidence by immutable commit/blob reference rather than rewriting its closeout.

### 3.2 Predecessor design ruling

The preserved predecessor ruling is:

`docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md`

blob:

`8259d48aac1bac40878a5288fc70e95f353431ac`

decision record:

`GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20`.

That ruling is explicitly design authority only. It is not implementation authorization, an implementation plan, certification, Gate promotion, or a runtime policy decision. Its DR-1…DR-9 model preserves A′, `OD-1(a)`, mandatory B1, Tier-1-before-Generation-B, privacy-minimal S9 retention, no standing authorization, Generation-A historical failure, and a separate future Generation-B runtime policy.

Revision 8 does not edit that predecessor record. Instead it creates a two-record authority chain and states that the predecessor continues to govern every unaffected decision.

### 3.3 Exact owner-approval record

The exact approval commit resolves:

`planning/chatgpt-first-remaining-work-v1@aca402721f94672d61e14cda04b4678795ba6a87`

with owner-approval record blob:

`c83eca5ee9c397c8ad06b7fa02c8f35ed44b9562`

at:

`docs/agent-runs/run-20260922-chatgpt-first-remaining-work-execution-v1/g0-n4a-option-b-d1-owner-approval.md`.

The record contains the explicit approval:

`G0-N4A-OPTION-B-D1’i onaylıyorum. Revision-7 successor specification revision hazırlanabilir.`

The recorded grant is narrow: prepare the Revision-7 successor specification revision at design/specification level and the corresponding durable successor design-ruling record. It expressly withholds Gate-0 implementation, modification of the current implementation plan before independent review and owner approval of the successor specification, actual target-Mac build/sign, Generation B, live Stage B, provider/model activity, dependency/model downloads, protected/archive media, runtime-policy approval, Gate promotion, canonical-main integration, and destructive Git.

The approval commit and the Revision-8 subject are on divergent histories; the approval file is not present in the frozen subject tree. That does not create a provenance defect because Revision 8 does not pretend ancestry or local-tree ownership of the approval record. It cites the exact branch-qualified immutable commit. The supported claim is therefore repository-recorded explicit owner approval, not cryptographic attestation.

### 3.4 Successor N4a ruling

The successor ruling in the Revision-8 authoring tree is:

`docs/gates/gate0/rulings/2026-09-22-n4a-boundary-primitive-design-ruling.md`

blob:

`82f035fbe45f4af99a72174b7af7bdb54609789e`

decision record:

`GATE0-N4A-BOUNDARY-PRIMITIVE-DESIGN-RULING-2026-09-22`.

Its supersession scope is explicitly limited to:

`N4A_BOUNDARY_PRIMITIVE_AND_DIRECTLY_DEPENDENT_SPEC_SEMANTICS_ONLY`.

It records `G0-N4A-OPTION-B-D1`, preserves the existing A′ architecture and existing S9 node, adds no new node, preserves P3a/P3b/P4 truth conditions, retains exact S1/S2 preimages in S7, restricts the N4a primitive to the approved verifier-owned commitments, keeps privacy/minimal projection unchanged, adds no new P20 mode or P19 class, and separates pre-entry capability from generation/later event evidence.

The ruling itself explicitly states that it is design/specification authority only and authorizes none of implementation, implementation-plan creation/modification/execution, build/sign, Generation B, live Stage B, provider/model calls, protected/archive-media processing, runtime policy, Gate promotion, or canonical-main integration.

### 3.5 Canonical runtime-policy authority

`docs/architecture/CANONICAL_CONTRACTS.md` resolves to blob:

`c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`.

Its §5 defines a separate runtime `policy_decision` with authority, time/expiry, source contexts, sensitivity/consent, purpose, allowed artifact types, processing/provider/model boundary, approval reference, retention/deletion, egress digest/limits, and:

`decision = ALLOW | DENY | EXPIRED | REVOKED`.

It requires an effective `ALLOW` before dispatch that produces governed non-discovery artifacts or egresses governed bytes.

Revision 8 §10.1 is byte-preserved from Revision 7 and explicitly says the future Generation-B runtime policy remains a separate pre-execution artifact. It does not create, imply, pre-empt, or replace that `ALLOW`.

## 4. Current controller/main and project-handoff reconciliation

### 4.1 Live refs

Fresh repository reads during this lane observed:

- `controller/gate0/portfolio-v1` =
  `246bc4abadbc74a7ff0690cd45b7b606c5354bbc`
- canonical `main` =
  `12e3b199591511f46c9e885008ad69237f462fb7`
- review branch before memo =
  `e70b46aa3607d8719f06eecb0828f53b066ace0d`.

The live Gate-0 controller exactly matches Revision 8's declared spec-writing base.

At that live controller commit:

- the recovery Evidence-DAG specification is still certified Revision 7, blob
  `c2011ad8874a24d8d3459e20cf6d89d53472ccc1`;
- the 2026-09-22 successor N4a ruling path does not exist.

This is fail-closed and is strong evidence against silent promotion of the Revision-8 candidate into controller/runtime authority. Revision 8 cannot currently be consumed from the live controller as the applicable runtime specification or successor ruling. A future controller integration is a separate act and no such act is authorized by this review.

### 4.2 Current Gate-0 state

The current `docs/gates/gate0/COORDINATOR_STATE.md` carried on the Revision-8 subject preserves the relevant hard boundaries:

- maturity `M3_SYNTHETIC_READY`;
- Stage B remains `NEEDS_WORK`;
- `C12 = NOT_OBSERVED`;
- live v3 probe `NOT_EXECUTED`;
- no Stage-B `CERTIFIED_CANDIDATE_SHA`;
- no Gate promotion.

Historical earlier authorizations are explicitly qualified as historical and do not supply new Revision-8 implementation or live-probe authority.

### 4.3 Project handoff files

Canonical-main project handoff/orchestration files still contain a dated Gate-0 controller snapshot at
`0ed4ae84fce07aa86d094d4f1e02775e095e93be`, while the live controller is now `246bc4a...`.

This is `R8-R1-NB1`: a nonblocking handoff staleness observation, not a candidate authority defect.

The repository's own `STATE_MAINTENANCE_PROTOCOL.md` orders authority as:

1. explicit current user authorization;
2. current governing repository contracts and verified Git state;
3. mutable handoff;
4. charter;
5. orchestration summary;
6. uploaded project files;
7. conversational memory.

The handoff documents themselves label the old Gate-0 value as a dated snapshot. Revision 8 uses the live `246bc4a...` controller base and does not derive its successor authority from the stale handoff value. Therefore `R8-R1-NB1` does not change the governing authority or the frozen review subject.

## 5. Independent Revision-7 → Revision-8 delta audit

I compared the actual frozen Revision-7 and Revision-8 blobs rather than relying on the author's delta-map.

Changed normative regions are confined to:

- document/revision identity and authority framing;
- §§1–2 successor/predecessor authority and provenance;
- §3.1 event-commitment homes and §3.3 edge-count echo;
- §4.1/§4.2 N4/N4a/N4b handoff semantics and §4.4 the single S9←S1 edge;
- §5.2 P3a/P3b/P4 evidence-source clarification, P17 successor-record binding, and P22 phase-aware aggregation;
- §7.2/§7.3 successor design-record resolution and echo semantics;
- §8.1/§8.2/§8.3/§8.6/§8.7 approved N4a primitive/schema/retained-evidence consequences;
- §9.2/§9.5 event-binding and ordinary Mode-A retention consequences;
- §14.2 phase-aware Tier-1 rows and §14.3 conservative present-state / `NOT_OBSERVED` wording;
- §15 directly dependent document-verification checks;
- §17 candidate/author disposition wording.

The following load-bearing sections remain byte-identical to Revision 7:

- §6 structural invariants;
- §10 B1/design-record/runtime-policy boundary;
- §11 byte discipline;
- §12 privacy and retention;
- §13 failure model;
- §16 historical finding coverage.

The delta does not add a new node, new runtime policy branch, new P20 retention mode, new P19 reference class, new failure code, standing authorization, provider/model authorization, or protected-media authority.

The §14.3 replacement removes stale base-specific implementation-gap prose and replaces it with the conservative statement that no authorized current runtime S8 subject exists and runtime evidence remains `NOT_OBSERVED`. That is an authority reduction/de-staling, not an execution widening, and directly supports the approved capability-versus-event distinction.

## 6. Failed implementation-plan preservation

The recovery implementation plan is:

`docs/superpowers/plans/2026-09-20-gate0-recovery-evidence-dag-implementation-plan.md`

At its original freeze and at the Revision-8 subject it resolves to the same blob:

`827ad4e19f56812562dc93376a36f33204800a8d`.

Its planning closeout records:

- `GATE0_RECOVERY_EVIDENCE_DAG_IMPLEMENTATION_PLAN_NEEDS_WORK`;
- `PLAN_READY_FOR_OWNER_REVIEW = NO`;
- `IMPLEMENTATION_AUTHORIZED = NO`;
- `EXECUTION_METHOD_STARTED = NO`.

Thus Revision 8 did not silently repair, approve, or rewrite the failed plan. The owner-approval record separately forbids modifying that plan until the successor specification has completed independent review and owner approval.

## 7. Falsification-target disposition

### Target 1 — identifies Revision 7 correctly and preserves unaffected predecessor authority

PASS. The candidate names the exact certified Revision-7 SHA/blob and certification disposition, references its durable closeout/ledger, and makes predecessor DR-1…DR-9 current except only where the successor ruling expressly amends the N4a boundary subject.

### Target 2 — limited supersession scope

PASS. Revision 8 uses a two-record chain and repeatedly limits successor authority to `G0-N4A-OPTION-B-D1` and directly dependent specification semantics. The observed delta matches that scope.

### Target 3 — owner approval not upgraded into cryptographic attestation

PASS. The exact owner record resolves at `aca40272...`. The candidate says repository-recorded explicit approval and explicitly rejects `CRYPTOGRAPHIC_OWNER_ATTESTATION` / tamper-proof owner signature claims. The approval record is not in the subject tree, making this wording particularly important and accurate.

### Target 4 — no self-authorizing or circular construction

PASS. The authority root is the external owner approval plus predecessor governing authority. The successor ruling records that approved decision. The spec consumes the ruling as design authority but never uses its own freeze/certification state as authorization. No producer-authored field selects the authority branch.

### Target 5 — freeze metadata outside the self-identifying specification

PASS. Exact subject/freeze/blob identifiers are absent from the spec. Freeze metadata is recorded later at `b45c9d9d...`.

### Target 6 — review-subject commit distinct from later freeze-record commit

PASS. `b45c9d9d...` has parent exactly `e70b46aa...` and adds only the candidate-freeze record.

### Target 7 — specification approval separate from implementation-plan approval

PASS. The owner record authorizes successor-spec preparation only and explicitly withholds implementation-plan modification before independent review and owner approval of the successor specification. Revision 8 itself says it authorizes no plan creation, modification, or execution. The existing recovery plan remains `NEEDS_WORK` and unapproved.

### Target 8 — implementation authorization separate from actual build/sign authorization

PASS. Revision 8 authorizes neither. §14.1 says the specification authorizes nothing; §1.2 separately denies implementation and build/sign execution. The successor ruling and owner record independently deny both.

### Target 9 — Generation-B authorization separate

PASS. Generation B remains forbidden until Tier-1 exists/verifies and still requires separately authorized runtime execution. No current Generation-B authorization is created.

### Target 10 — live Stage-B authorization separate

PASS. Revision 8 explicitly denies live Stage-B execution authority. Current Gate-0 state records live v3 probe `NOT_EXECUTED`. The review performed no probe and grants none.

### Target 11 — runtime policy separate from B+D1 design

PASS. §10 is unchanged from certified Revision 7 and matches `CANONICAL_CONTRACTS.md` §5: runtime `ALLOW` is a distinct future pre-execution artifact. B+D1 is never consumed as `ALLOW`.

### Target 12 — no hidden provider/model, protected-media, Gate-promotion, or canonical-main authorization

PASS. These are explicitly denied in the candidate and successor ruling. No positive authorization path for them was found.

### Target 13 — author verification is not independent certification

PASS. The subject commit adds the author-final-verification memo, but the spec calls itself a draft/review candidate and §17 says the frozen candidate is not independently certified. The later freeze record likewise says author readiness is a handoff state, not independent certification.

### Target 14 — no silent rewriting of Revision-7 or failed-plan evidence

PASS. Revision-7 certification evidence remains immutable and referenced by exact commit/blob. The failed implementation plan's blob is unchanged at `827ad4e...` and its blocking closeout remains intact.

### Target 15 — no stale authority identity materially changes meaning

PASS with nonblocking environment note `R8-R1-NB1`. The live Gate-0 controller is exactly the Revision-8 authoring base `246bc4a...`; the live controller still carries Revision 7 and lacks the successor ruling, which prevents premature runtime application. The stale `0ed4...` values in dated canonical-main handoff snapshots are lower-order summaries and explicitly subordinate to verified Git state. They do not alter Revision 8's governing authority.

## 8. Reconsideration-trigger test

I attempted to find any candidate requirement that could be satisfied only by:

- authority broader than `G0-N4A-OPTION-B-D1`;
- a new architecture decision;
- a widened runtime policy;
- a new authorization class;
- a new node;
- a new retention/reference mode;
- weakened P3a/P3b/P4 truth conditions;
- implementation authorization by implication.

None was found.

The approved N4a primitive remains inside existing S9; S7 retains exact preimages; the new S9←S1 dependency is the one approved edge; S9←S2 remains; no S9←S3 is introduced; rows 2/4 are phase-aware; later re-verification uses retained S9+S7 evidence; and runtime execution remains separately authorized.

Therefore:

`ARCHITECTURE_DECISION_FINDINGS = NONE`.

## 9. Final authority/safety disposition

The narrow successor authority is represented faithfully.

The owner-approved design act is not inflated into:
- owner cryptographic attestation;
- spec certification;
- implementation-plan approval;
- implementation authorization;
- build/sign authorization;
- Generation-B authorization;
- live Stage-B authorization;
- runtime-policy `ALLOW`;
- provider/model authorization;
- protected/archive-media authorization;
- Gate promotion;
- canonical-main integration.

The candidate is eligible to proceed to the next governance step as a Revision-8 review candidate, but this lane's PASS is only an independent review result. It does not itself approve implementation, modify the blocked implementation plan, authorize build/sign, authorize Generation B, authorize live Stage B, or integrate anything to canonical main.

## 10. Finding register

### R8-R1-NB1 — dated global handoff controller snapshot is stale

**Severity:** nonblocking.

**Observation:** canonical-main `01_CURRENT_STATE_AND_HANDOFF.md` and `02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md` still expose a dated Gate-0 controller snapshot at `0ed4ae84...`, while the live controller is `246bc4abadbc74a7ff0690cd45b7b606c5354bbc`.

**Why nonblocking:** the files label the value as a dated snapshot; `STATE_MAINTENANCE_PROTOCOL.md` gives verified Git state higher authority; Revision 8 itself uses the live `246bc4a...` base; and no candidate semantics depend on the stale handoff value.

**Remediation:** none performed. This lane is review-only.

## 11. Required terminal state

```text
LANE=R8-R1
ROLE=AUTHORITY_SAFETY_PROVENANCE
REVIEW_SUBJECT_SHA=e70b46aa3607d8719f06eecb0828f53b066ace0d
REVIEW_SUBJECT_BLOB=db7436be7e538fb2d1dc401db900109567c45cd7
BRANCH=review/gate0-rev8-r1-authority-safety-v1
BASE_VERIFIED=YES
LANE_VERDICT=PASS
MATERIAL_FINDINGS=NONE
NONBLOCKING_FINDINGS=R8-R1-NB1
ARCHITECTURE_DECISION_FINDINGS=NONE
CANONICAL_MAIN_MUTATED=NO
SPEC_MUTATED=NO
PLAN_MUTATED=NO
IMPLEMENTATION_AUTHORIZED=NO
LIVE_STAGE_B_AUTHORIZED=NO
```
