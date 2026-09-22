# Gate-0 Recovery **Evidence DAG** — Design Specification — **REVISION 9 — REVISION-8 REVIEW REMEDIATION SUCCESSOR**

**Run:** `run-20260922-gate0-rev8-remediation-v1`  
**Author:** ChatGPT Gate-0 Revision-8 remediation author (GPT-5.6 Sol / High), operating only within the
owner-delegated specification-remediation scope on
`chatgpt/gate0-rev8-remediation-v1`.  
**Revision identity:** **REVISION 9 — REVISION-8 REVIEW REMEDIATION SUCCESSOR**. It preserves the certified
Revision-7 architecture, the historical `G0-N4A-OPTION-B-D1` amendment, and applies only the frozen
Revision-8 review-convergence decisions AD-R8-01, AD-R8-02 and AD-R8-03 plus mechanically necessary
closure repairs.  
**Immediate historical predecessor:** the failed frozen **Revision 8** review subject
`e70b46aa3607d8719f06eecb0828f53b066ace0d`, spec blob
`db7436be7e538fb2d1dc401db900109567c45cd7`. It remains immutable historical evidence and is not
relabelled as certified.  
**Certified semantic predecessor:** **Revision 7**, frozen at commit
`9c9d1f7e63b7015cf628aadfd493210a430c02f7` with spec blob
`c2011ad8874a24d8d3459e20cf6d89d53472ccc1`, disposition
`GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_CERTIFIED`.  
**Remediation branch base SHA:** `e70b46aa3607d8719f06eecb0828f53b066ace0d`. The live Gate-0 controller
was independently re-resolved before authoring as `246bc4abadbc74a7ff0690cd45b7b606c5354bbc`; neither it nor
canonical `main` is mutated by this specification-remediation branch.  
**Revision-9 self-identity is deliberately absent from this file.** This document carries **no eventual
Revision-9 commit SHA, tree SHA, blob id, or digest of its own revision**. Those identities do not exist
until a later freeze and may be recorded only forward in run/review evidence after they exist.  
**Canonical `main`:** not modified by this revision-authoring branch.  
**Architecture authority:** `docs/audits/2026-09-20-gate0-build-output-identity-architecture-review.md`.  
**Predecessor design authority:** `docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md`
(decision-record id `GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20`), preserved for every
decision not expressly amended by the successor ruling.  
**Immediate design predecessor:**
`docs/gates/gate0/rulings/2026-09-22-n4a-boundary-primitive-design-ruling.md`
(decision-record id `GATE0-N4A-BOUNDARY-PRIMITIVE-DESIGN-RULING-2026-09-22`), preserving the historical
`G0-N4A-OPTION-B-D1` amendment.  
**Current convergence successor design authority:**
`docs/gates/gate0/rulings/2026-09-22-rev8-review-convergence-design-ruling.md`
(decision-record id `GATE0-REV8-REVIEW-CONVERGENCE-DESIGN-RULING-2026-09-22`), freezing AD-R8-01,
AD-R8-02 and AD-R8-03.  
**Selected architecture:** **A′** — privacy-reduced, content-addressed, CodeDirectory-anchored build-output
evidence projection, **absorbed by the existing node `S9`**. Revision 9 does **not** replace A′.

**Status:** `GATE0_RECOVERY_EVIDENCE_DAG_SPEC_REVISION_DRAFT`. This is a **design specification draft / review candidate**, not a certification, not an implementation plan, not an implementation
authorization, and not a runtime policy decision for any generation. Candidate-freeze state, if reached
after author verification, is recorded **forward only outside this file**; this specification never carries
its own eventual commit/tree/blob identity. **No `PASS` is claimed** for Gate 0, Stage B, independent
Revision-9 remediation review, or any generation, and no runtime test is claimed to have been executed.

---

## 1. Authority, revision identity, and scope

| Item | Identity | State |
|---|---|---|
| Shared contracts (DO NOT MODIFY) | `docs/architecture/CANONICAL_CONTRACTS.md`, blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` | byte-unchanged |
| Governing C² specification | `docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md` rev-6, FINAL-OWNER-APPROVED, blob `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` | byte-unchanged |
| Frozen v3 implementation plan | `docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md` rev-9, blob `f6b89017f61ffc5dce4e6b1f2fe9929b268b353f` | byte-unchanged |
| Historical recovery design | `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md`, blob `1454b4649872905ef49d12191ddfaf6e96d0481d` | byte-unchanged; not patched again |
| **Failed immediate historical predecessor** | Revision 8 at `e70b46aa3607d8719f06eecb0828f53b066ace0d`, spec blob `db7436be7e538fb2d1dc401db900109567c45cd7` | independently reviewed failed candidate; immutable historical evidence, not certified |
| **Certified semantic predecessor** | Revision 7 at `9c9d1f7e63b7015cf628aadfd493210a430c02f7`, spec blob `c2011ad8874a24d8d3459e20cf6d89d53472ccc1`; evidence: `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision7/ledger.md` and `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision7/certification-closeout.md` | certified predecessor; historical evidence preserved by reference |
| **Predecessor design authority for unaffected decisions** | `docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md`, decision-record id `GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20` | remains governing except to the limited extent expressly superseded by the 2026-09-22 successor ruling |
| **Immediate design predecessor** | `docs/gates/gate0/rulings/2026-09-22-n4a-boundary-primitive-design-ruling.md`, decision-record id `GATE0-N4A-BOUNDARY-PRIMITIVE-DESIGN-RULING-2026-09-22` | preserved historical B+D1 successor authority; superseded only within the explicit convergence scope |
| **Current convergence successor design authority** | `docs/gates/gate0/rulings/2026-09-22-rev8-review-convergence-design-ruling.md`, decision-record id `GATE0-REV8-REVIEW-CONVERGENCE-DESIGN-RULING-2026-09-22` | current design authority for AD-R8-01..03 and directly dependent remediation semantics |
| **Owner-delegated convergence direction** | `docs/agent-runs/run-20260922-gate0-rev8-independent-review-v1/owner-delegated-architecture-direction.md` at `review/gate0-rev8-moderator-convergence-v1@94809512f5ff9f4d34d0869a3e25ad6efe75786d`, blob `8f1120cca42e3391219b0f221f540823f2a90700` | explicit conversational delegation durably recorded; **cryptographic owner attestation is not claimed** |
| **Repository-recorded owner approval** | `docs/agent-runs/run-20260922-chatgpt-first-remaining-work-execution-v1/g0-n4a-option-b-d1-owner-approval.md` at `planning/chatgpt-first-remaining-work-v1@aca402721f94672d61e14cda04b4678795ba6a87` | explicit owner architecture approval is recorded; **cryptographic owner attestation is not claimed** |
| Architecture authority; revision-1 failure record; revision-2 blocker register; local-defect interaction matrix; 227-row prior-findings matrix; formal state surface | `docs/audits/2026-09-20-gate0-build-output-identity-architecture-review.md`; `docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-final-review-closeout.md`; `docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-revision-closeout.md`; `docs/agent-runs/run-20260920-gate0-build-output-identity-architecture-review/lanes/LANE-F-local-defect-interaction.md`; `docs/agent-runs/run-20260920-gate0-recovery-evidence-architecture-reset/lanes/LANE-F-findings-matrix.md`; `docs/gates/gate0/COORDINATOR_STATE.md` | preserved historical/current repository evidence; not rewritten by this revision slice |

### 1.1 Revision identity and predecessor

This section contains **only** what is needed to interpret the **current** normative artifact. It is
deliberately small. It is **not** a change log, and it is **not** an exhaustive defect/change table.

**A. Current revision.** **REVISION 9 — REVISION-8 REVIEW REMEDIATION SUCCESSOR.**

**B. Immediate historical predecessor.** Failed frozen **Revision 8** — review-subject commit
`e70b46aa3607d8719f06eecb0828f53b066ace0d`, frozen spec blob
`db7436be7e538fb2d1dc401db900109567c45cd7`. Its failed independent-review evidence is preserved and is
not upgraded to certification.

**C. Certified semantic predecessor.** Revision 7's recorded disposition is
`GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_CERTIFIED`. Its frozen subject is
`9c9d1f7e63b7015cf628aadfd493210a430c02f7`, spec blob
`c2011ad8874a24d8d3459e20cf6d89d53472ccc1`; durable sources are
`docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision7/ledger.md` and
`docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision7/certification-closeout.md`.
Revision 9 preserves those certified semantics except where later owner-authorized design rulings
explicitly supersede a bounded point. It does **not** rewrite, reinterpret or erase Revision-7 or failed
Revision-8 evidence.

**D. History policy — normative.** **THE CURRENT SPECIFICATION SHALL NOT CONTAIN A MANUALLY MAINTAINED
EXHAUSTIVE CHANGED-SECTION LIST.** Exact change history — which files and sections changed in which
revision, and every per-revision defect register — is **repository history and run evidence**, obtained
from Git and from each turn's run ledger, audit reports and certification closeouts. This specification may
name **its own revision number**, **its immediate predecessor**, **the predecessor's disposition** and
**durable evidence paths**; it must **not** normatively duplicate the full diff, and it must **not** turn
this rule into a counted list of the sections it affects. The same discipline governs **mutable
repository-wide statistics** (file counts, byte counts, per-command line offsets and similar
whole-repository measures): they are run/audit evidence, they are not asserted here as current, and a
figure that is not a property of a table in this document belongs in the run ledger or audit rather than in
normative text.

**E. Historical evidence.** Revision-7 certification evidence and all prior remediation/certification
findings — including the `MB-*` register, the `MB-A…H` residual family, the `P-MB-*` prior-material
set, and the `MC-*`/`RC-*` architecture-reset families — remain preserved **by reference** in their
named frozen closeouts, ledgers and Git history. Historical audit records, including the failed Revision-8 subject and its independent-review evidence, are not rewritten by Revision 9;
§16.2 continues to define the two deterministic closure domains already present in the predecessor.

**F. Explicit non-claims.** This section does **not** claim, and no other section of this specification may
claim, that all changed sections are enumerated here, that every historical finding is restated, or that a
repository commit cryptographically attests the owner's approval. The normative specification describes
the **current** design; historical audits and frozen closeouts describe how it was reached. The historical
`DR-1`…`DR-9` decisions remain current normative content through their predecessor design record except
where the historical B+D1 ruling expressly amends the narrow N4a boundary-primitive subject; `DR-10`
records that historical amendment, while `DR-11`…`DR-13` below record the frozen Revision-8 review
convergence decisions without silently renumbering or reinterpreting `DR-1`…`DR-10`.

### 1.2 Scope

This specification does **not** authorize implementation; implementation-plan creation, modification, or
execution; build or signing execution; Generation-B execution; live Stage-B execution; provider or model
calls; dependency or model downloads; protected/archive-media processing; a runtime policy decision; or
Gate promotion. This Revision-9 remediation candidate is **not independently certified**; candidate-freeze state, if any,
is recorded forward-only in the run evidence and is not self-asserted by this file.

It does **not** rewrite the C² specification, the revision-9 plan, the historical recovery design,
historical audit records, or `COORDINATOR_STATE.md`. It does **not** claim cryptographic owner
attestation. The repository-recorded owner approval authorizes the successor **architecture/specification
amendment only**; it is not implementation authorization and is not runtime policy approval.

**Nothing in this specification may be read as a runtime policy decision.** The future Generation-B
runtime policy decision remains a **separate pre-execution artifact** under `CANONICAL_CONTRACTS.md` §5
and is not created, implied or pre-empted here (§10.1).

---

## 2. Selected architecture, successor design authority, and the `OD-1(a)`-only scope

### 2.1 Three non-collapsible principles

*(P-A)* A path is not identity: the measurement subject is never selected by a producer-authored path or a
caller-supplied argument. *(P-B)* A digest is identity only for the bytes actually measured: an independent
expected identity must exist for those bytes. *(P-C)* Retention is what makes later re-measurement
possible: the measured bytes need a durable, independently re-resolvable home.

**A′ remains selected.** Revision 9 does **not** replace or reopen architecture A′. The tracked object
created at the build boundary remains **`SIGNED_BUILD_OUTPUT_EVIDENCE_SEAL`** — a privacy-reduced,
content-addressed projection absorbed by existing node `S9`. The exact signed output may exist
transiently at `N4a`, but the naive complete signed `.app` byte tree and exact signed bundle remain
**prohibited from tracked retention**. The seal permanently retains only the governed privacy-minimal
evidence required for later independent verification.

Revision 9 preserves the historical owner-approved `G0-N4A-OPTION-B-D1` amendment **within A′** and applies
three frozen review-convergence decisions: AD-R8-01, AD-R8-02 and AD-R8-03. The N4a event primitive remains
absorbed into existing `S9`; no new DAG node is introduced. The exact `S1` renderer handoff and exact `S2`
signer-entitlement handoff are measured by the verifier-owned boundary while `S7` remains their durable
exact-preimage home. AD-R8-01 separates the transient event-time N5 `codesign` subject from durable commit
`B`; AD-R8-02 makes exact S1 paths non-personal by construction under one verifier-materialized canonical
execution root; AD-R8-03 assigns the P17 authority-record digest to ordinary P20 Mode A through existing
P19 arm (d). The truth conditions of `P3a`, `P3b`, and `P4` remain unchanged. The complete signed
application remains prohibited from tracked retention.

### 2.2 Design authority and the applied decisions

Revision 9 has a **three-record design-authority chain**:

1. root predecessor authority
   `docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md`
   (`GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20`) continues to govern every unaffected
   decision;
2. immediate design predecessor
   `docs/gates/gate0/rulings/2026-09-22-n4a-boundary-primitive-design-ruling.md`
   (`GATE0-N4A-BOUNDARY-PRIMITIVE-DESIGN-RULING-2026-09-22`) preserves the owner-approved
   `G0-N4A-OPTION-B-D1` amendment; and
3. current convergence successor authority
   `docs/gates/gate0/rulings/2026-09-22-rev8-review-convergence-design-ruling.md`
   (`GATE0-REV8-REVIEW-CONVERGENCE-DESIGN-RULING-2026-09-22`) supersedes the immediate design predecessor
   **only within AD-R8-01..03 and their directly dependent remediation semantics**.

Architecture A′ is therefore amended narrowly, not replaced. Both predecessor rulings remain immutable
historical authority records and continue to govern every unaffected decision.

| Decision | Application in this revision |
|---|---|
| **DR-1 / `OD-1 = (a)`** | The governing recovery path retains and applies **B1**. The governing baseline object is the verifier-derived `codesign` entitlement extraction from the signed build output. Generation-local reproducibility does **not** replace B1 and is strictly weaker (§11) |
| **DR-2 / `OD-4`** | `B1` is the byte-exact equality of `sha256(S8_VERIFIER_EXTRACTION_BYTES)` with the normative constant; the extraction is retained as post-build evidence with the derivation and retention semantics of §8.4 |
| **DR-3 / `OD-6`** | Generation B **must not** execute before the required Tier-1 machine enforcement exists and verifies. There is no procedural Tier-0 Generation-B execution path (§14.2) |
| **DR-4 / `OD-8`** | YES for the **design scope** of the required verifier/allowlist strengthening, including the production host surface required to make verifier-derived bundle evidence real. No implementation is authorized by this revision |
| **DR-5 / `OD-9`** | YES, **only** for the governed privacy-reduced build-output evidence projection defined by A′. Tracking the naive complete signed `.app` bundle is **not** authorized |
| **DR-6 / `OPEN-B2`** | `GENERATION_SCOPED_ONLY`. `STANDING` is not a member of any vocabulary, predicate or branch in this specification; the structural proof is §12.4 |
| **DR-7 / `OD-C1`** | Track **only** the governing minimal projection. No human-readable certificate common name, email address, personal name, designated-requirement expression, or redundant standalone team-identifier field may appear in new tracked evidence (§12) |
| **DR-8** | Generation A remains sealed historical failure and is never laundered |
| **DR-9** | This specification supports **`OD-1(a)` only** — historical **B1 retained and mandatory** |
| **DR-10 / `G0-N4A-OPTION-B-D1`** | Historical B+D1 amendment preserved: within existing A′, retain the N4a boundary primitive in existing verifier-owned `S9` with **no new node**; the verifier-owned boundary measures the exact `S1` renderer handoff and exact `S2` signer-entitlement handoff, while `S7` remains their exact-preimage home. `P3a`/`P3b`/`P4` truth conditions remain unchanged. |
| **DR-11 / AD-R8-01** | N5 operational `codesign` extraction uses the verifier-owned transient sealed signed application produced at N4a as its event-time subject. Commit `B` remains the durable privacy-reduced seal/projection and identity anchor, not the operational `codesign` subject. Exact captured S8 bytes are retained in S13 and later B1 hashes those retained bytes without re-running `codesign`. |
| **DR-12 / AD-R8-02** | Generation-B-capable rendering uses exactly `VERIFIER_MATERIALIZED_CANONICAL_ROOT_V1`: `/private/tmp/vip-gate0/<generation_identity>/root`; every renderer-consumed path in S1 is absolute, verifier-materialized and inside that root, with no user/home prefix, producer alias or outside-root indirection. |
| **DR-13 / AD-R8-03** | P19 remains four classes and P20 remains two modes. The current successor authority-record bytes and P17 digest resolve through existing arm (d) and are ordinary Mode-A `RETAINED_OBJECT` evidence. No design-record exemption survives. |

**Historical numbering is preserved.** `DR-10` is the historical B+D1 successor decision. `DR-11`…`DR-13`
are the convergence successor decisions. They do not renumber, reinterpret or republicate earlier decisions.

**`OD-1(a)`-only is a structural property of this revision, not a promise.** Revision 9 deliberately
carries **no** live `OD-1(b)` branch:

1. there is **no** generation-scoped owner-ruling artifact, **no** owner delta artifact, **no** ruling
   resolver, **no** branch selector, and **no** supersession machinery;
2. **no** producer-authored field can disable, weaken or re-target B1;
3. **no** field in any artifact of this design carries `od_1_reading`, `baseline_policy`,
   `supersession_permitted`, `generation_applicability`, `scope`, or a `STANDING` token;
4. the historical discussion of `OD-1(b)`, of the former nodes `S5`/`S6` and of supersession deltas is
   preserved **by reference only**, at
   `docs/audits/2026-09-20-gate0-build-output-identity-architecture-review.md` and
   `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`'s revision-2 history. It is
   **non-normative history** and must not be re-admitted as executable structure without a new owner
   ruling and a new specification revision.

**Reconsideration trigger.** A future desire to use `OD-1(b)` requires **both** a new owner ruling
recorded as its own durable decision record **and** a new revision of this specification that defines the
machinery it needs: `FUTURE_OD1_B_REQUIRES_NEW_OWNER_RULING_AND_SPEC_REVISION` (predecessor design record
§6.3).

**No conflict with higher authority.** Neither the shared contracts, governing C² revision, nor frozen
revision-9 plan is amended by `G0-N4A-OPTION-B-D1` or AD-R8-01..03. The convergence decisions remain
inside A′'s privacy-reduced evidence architecture and authorize neither execution nor a policy branch.

### 2.3 Provenance of the design decisions — stated honestly

The predecessor `DR-1`…`DR-9` provenance remains the repository-resolvable design authority recorded
in `GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20`.

For `DR-10 / G0-N4A-OPTION-B-D1`, the historical owner approval remains **explicitly repository-recorded**
in `docs/agent-runs/run-20260922-chatgpt-first-remaining-work-execution-v1/g0-n4a-option-b-d1-owner-approval.md`
at `planning/chatgpt-first-remaining-work-v1@aca402721f94672d61e14cda04b4678795ba6a87`.

For `DR-11`…`DR-13`, the owner/user explicitly delegated the necessary resolution path during moderator
convergence. That delegation is durably recorded in
`docs/agent-runs/run-20260922-gate0-rev8-independent-review-v1/owner-delegated-architecture-direction.md`
at `review/gate0-rev8-moderator-convergence-v1@94809512f5ff9f4d34d0869a3e25ad6efe75786d`, blob
`8f1120cca42e3391219b0f221f540823f2a90700`; the current convergence ruling is repository-resolvable at
its declared tracked path.

The supported claim is **repository-recorded explicit historical B+D1 approval plus durably recorded
owner delegation for the convergence decisions and repository-resolvable successor design authority**.
**`CRYPTOGRAPHIC_OWNER_ATTESTATION` is not claimed and must never be claimed.**

Owner/delegated architecture direction, runtime policy approval, and implementation authorization are
**distinct authority acts**. This revision records only specification/design authority. It creates no
runtime `ALLOW`, no Generation-B policy decision, no implementation authorization, and no execution
authority.

**State-surface preservation.** Historical state-surface records are not rewritten here.
`docs/gates/gate0/COORDINATOR_STATE.md` remains outside this revision-authoring slice. Revision 9 derives
its design authority from the three-record chain above and does not infer runtime state from a historical
coordinator entry.

---

## 3. Artifact model

### 3.1 Nodes

`S0`…`S13` are retained from the architecture authority, **minus the two `OD-1(b)`-only nodes `S5` and
`S6`, which this revision does not define.** Every node has exactly one creating stage and exactly one owner. Every node
names at least one consumer in its own `TABLE-NODES` row; for the terminal retention surface `S13` those
consumers are the tracked run ledger and later audits, resolved by path. Rank is the dependency position (§4.3).

| ID | Semantic name | Purpose | Created at | Owner | Identity / digest home | Rank | Named consumer(s) |
|---|---|---|---|---|---|---|---|
| `S0` | `HISTORICAL_HEAD` | pre-existing substantive head plus Generation A's sealed terminal record; ancestry anchor | by reference | repository history | its commit SHA | 0 | `S7` (parent), `S10` (named commit) |
| `S1` | `EFFECTIVE_RENDER_INPUT_SNAPSHOT` | deterministic, canonical, privacy-minimal representation of **exactly** the inputs the renderer consumes, including the effective write root; all path-valued entries obey `VERIFIER_MATERIALIZED_CANONICAL_ROOT_V1` (§12.2) | `N2` | producer | bytes pinned in `S7`; N5 anchor digest recorded in `S11`; N4a renderer-handoff commitment retained in `S9` | 1 | `S2` (renders from), `S7` (contains bytes), `S9` (records the N4a renderer-handoff commitment), `S11`, `S12` |
| `S2` | `RENDERED_ENTITLEMENTS` | the exact rendered entitlement bytes intended for signing | `N2` | producer | bytes pinned in `S7`; N5 anchor digest recorded in `S11`; N4a signer-handoff commitment and sealed-payload binding retained in `S9` | 2 | `S7`, `S9`, `S11`, `S12` |
| `S3` | `RUN_CONFIG` | exact `argv`; the **declared** output root and its **closed-vocabulary provenance token**; `execution_mode`; `target_safety_validation_ref`; and the **echoed** verifier-derived authority tuple. `S3` carries **no** copy, digest, path reference or subtree of `S1` (§4.5) | `N2` | producer | bytes pinned in `S7`; digest recorded in `S11` | 1 | `S7`, `S11` |
| `S4` | `SOURCE_IDENTITY` | **pre-build, bundle-independent** tool/source blobs and version identity, plus the **pre-build declared** signing-policy values (bundle identifier, and the signing-identity policy the renderer and signer consume). **No post-build value may appear in `S4`** (§12.4) | `N1` | producer | bytes pinned in `S7`; digest recorded in `S11` | 1 | `S7`, `S11` |
| `S7` | `PREBUILD_ANCHOR` — commit `A` | content-addressed commit of the immutable pre-build set | `N3` | producer (commit creation only; content is `S1`…`S4`) | its own commit SHA, assigned by the container; no path inside its tree records it | 3 | `S9` (parent), `S13` (parent and contains bytes), `S10` |
| `S9` | `SIGNED_BUILD_OUTPUT_EVIDENCE_SEAL` — commit `B` | the privacy-reduced projection of the build output `N4a` produced, plus the durable verifier-owned `n4a_boundary_primitive` event commitments; commit `B` is the **durable repository seal/projection and identity anchor**, not N5's operational `codesign` subject | `N4b` | **verifier** | its own commit SHA is recorded forward in `S10` (`TABLE-EDGES` row 23); `identity.json` carries the pre-`B` `SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY` and verifier-owned `n4a_boundary_primitive`; `S10` remains the forward-only home for `B` commit/tree/member identities; §8.6 | 4 | `S11`, `S13` (parent), `S10` |
| `S8` | `S8_VERIFIER_EXTRACTION_BYTES` | **the exact verifier-derived operational entitlement extraction bytes captured at N5 from the transient sealed signed application produced by this generation's N4a**, retained byte-exact | `N5` | **verifier** | digest recorded in `S10`; bytes and digest retained in `S13`'s tree | 5 | `S11`, `S12`, `S13` |
| `S11` | `VERIFICATION_RECORD` | predicate results; anchored-set re-check; authority echo-coherence result; B1 result; the gate record; the design-record record required by `P17` | `N6a` | producer | digest recorded in `S10` | 6 | `S10`, `S12`, `S13` |
| `S12` | `REPRODUCIBILITY_ATTESTATION` | deterministic re-render proof; non-vacuity controls | `N6b` | producer | digest recorded in `S10` | 7 | `S10`, `S13` |
| `S10` | `RESULT_MANIFEST` | **the post-seal identity home** — `B`'s commit SHA, `B`'s tree SHA and the member blob ids — created **last** among result artifacts; self-excluding | `N6c` | producer | self-excluding; integrity comes from `S13`'s tree | 8 | `S13` |
| `S13` | `EVIDENCE_PACKAGE` — commit `E` | pure-addition descendant of `S7`; the retention and audit surface | `N7` | producer | content-addressed commit SHA, recorded forward only in the tracked run ledger | 9 | the tracked run ledger and later audits (by path) |

**Canonical anchor-digest homes and N4a event commitments are distinct.** `S1`…`S4` are pinned by
the `S7` commit; the verifier's **N5 anchor-digest records** for those artifacts are recorded in `S11`,
and `S10` is not a second anchor-digest home for them. The `S12 ⟸ S2` `RECORDS_DIGEST` relation names
the canonical `S11` digest for reproducibility accounting. Revision 9 preserves two
**contemporaneous N4a event commitments** in `S9.identity.json.n4a_boundary_primitive`:
`renderer_input_sha256` over the exact `S1` renderer handoff and `signer_entitlements_sha256` over the
exact `S2` signer handoff, each with its octet count. Those values are not duplicate N5 anchor-digest
fields; they exist to bind the historical handoff event and are consumed by `P3a`/`P3b`/`P4`.
Accordingly `S9 ⟸ S1` and `S9 ⟸ S2` are `RECORDS_IDENTITY` event-binding dependencies. The separate
`S8 ⟸ S2` `RECORDS_IDENTITY` relation continues to bind the sealed entitlement payload through the
parsed-equality rule of `P8`. `S8`, `S9` and `S11`/`S12` are recorded in `S10`.

**No path inside `S7`'s tree records `S7`'s own SHA**, and no path inside `B`'s tree records `B`'s own SHA
or `B`'s tree SHA: such an artifact would have to contain the hash of the commit or tree containing it,
which has no fixed point. Their identities are recorded forward only, in `S10` and — for the package commit — in
the tracked run ledger.

### 3.2 Conditional nodes, dropped nodes, counts

**This revision declares no conditional node.** Every row of `TABLE-NODES` is always present. The
`OD-1(b)`-only nodes `S5` (`OWNER_RULING`) and `S6` (`OWNER_DELTA`) are **not defined** and are preserved
by reference only (§2.2). `S7`'s Git tree **is** the anchor manifest, so no separate manifest artifact is defined.

### 3.3 Declared counts — derived echoes, not normative authority

**Every count in the table below is a non-normative *echo* of its declared authority, which is a table in
this document for every row except the two whose authority is a set declared in prose** — the
`Conditional nodes` set of §3.2 and the `Rank groups` set of the §4.3 rank assignment, both still checked
by their own `Checked by` row. The
normative content of each closure surface is that authority itself; the count exists only so a reader can
see the shape, and each declared value is independently re-derived from its authority by **the count-bearing
check named in its own `Checked by` cell** — not by a single blanket check. **No declared count may be treated as the authority for its own
table, and — as a general rule for every derived fact in this document — a value that can be derived from
a normative table must not be restated in prose unless a named mechanical check re-derives it from that
table.** If a later revision adds or removes a row, the table changes and the echo is corrected by
re-derivation — never the reverse. The stable table identities are defined in §17.

| Quantity | Declared echo | Authority for the echo | Checked by |
|---|---|---|---|
| Nodes | **12** | row count of `TABLE-NODES` (§3.1) | `V-1` |
| Conditional nodes | **0** | §3.2 | `V-2` |
| Stages | **9** (`N0`…`N8`) | row count of `TABLE-STAGES` (§4.1) | `V-2` |
| Sub-stages | **5** (`N4a`, `N4b`, `N6a`, `N6b`, `N6c`) | row count of the §4.2 sub-stage table | `V-2` |
| Rank groups | **10** (ranks `0`…`9`) | distinct ranks in §4.3 | `V-3` |
| Dependency edges | **28** | row count of `TABLE-EDGES` (§4.4) | `V-4` |
| Declared non-edges | **3** | row count of `TABLE-NONEDGES` (§4.5) | `V-6` |
| Predicates | **29** (`P1`…`P25`, with sub-identifiers `P3a`/`P3b`, `P5a`/`P5b` and `P18a`/`P18b`/`P18c`) | row count of `TABLE-PREDICATES` (§5.2) | `V-8` |
| Distinct failure codes | **29** | row count of `TABLE-CODES` (§13.1) | `V-11` |
| Verification checks | **21** (`V-1`…`V-21`) | row count of `TABLE-VERIFICATION-CHECKS` (§15) | `V-13` |
| Tier-1 gate rows | **21** | row count of `TABLE-TIER1-GATE` (§14.2) | `V-14` |
| Load-bearing machine-readable tables | **8** | row count of the table directory in §17 (each row names one stable table id) | `V-15` |

---

## 4. Stage order, rank model, and the explicit edge table

### 4.1 The nine stages

| Stage | Action | Writes | Fails closed on |
|---|---|---|---|
| **N0** | Record `S0` (pre-existing head plus Generation A's sealed terminal record), by reference | nothing | — |
| **N1** | Freeze `S4`, then verify the **verifier-derived authority tuple** of §7.2 and record the generation's echo-coherence result | `S4` | `AUTHORITY_ECHO_MISMATCH` |
| **N2** | Under `VERIFIER_MATERIALIZED_CANONICAL_ROOT_V1`, capture exact renderer-effective `S1`; render `S2` from `S1` **only**; write `S3` | `S1`, `S2`, `S3` | `RENDER_INPUT_NOT_FROZEN`, `OUTPUT_ROOT_AMBIGUOUS`, `GENERATION_IDENTITY_COLLISION`, `RAW_DISCOVERY_RETAINED` |
| **N3** | Freeze `S7` (commit `A`, parent `S0`) adding **exactly** `{S1,S2,S3,S4}`; re-read every anchored path from the commit object | `S7` | `PREBUILD_ANCHOR_NOT_FROZEN` |
| **N4** | Build/sign through the verifier-owned immutable handoff boundary: measure the exact `S1` renderer handoff and exact `S2` signer-entitlement handoff (SHA-256 plus octet count), pass those same immutable byte objects onward, then seal in sub-order `N4a ≺ N4b` (§4.2) | `S9` (the destination is scratch, never a tracked path) | `RENDER_INPUT_NOT_FROZEN`, `SIGNING_ENTITLEMENTS_NOT_FROZEN`, `SIGNING_IDENTITY_DRIFT`, `BUILD_OUTPUT_SEAL_NOT_FROZEN`, `SEAL_PROJECTION_ELISION_INVALID` |
| **N5** | Verifier measurement on two explicit surfaces: operational `codesign -d --entitlements :-` extraction from the verifier-owned transient sealed signed application produced by this generation's N4a, plus repository-object re-reads from durable commit `B` for projection/identity checks; capture exact `S8`, digest it, and apply entitlement-key closure | `S8` | `SIGNED_BYTES_NOT_VERIFIER_DERIVED`, `FROZEN_EVIDENCE_MUTATED_BY_BUILD`, `ENTITLEMENT_ALLOWLIST_VIOLATION`, `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` |
| **N6** | Result artifacts in sub-order `N6a ≺ N6b ≺ N6c` (§4.2) | `S11`, `S12`, `S10` | `ANCHOR_DIGEST_NOT_RECORDED`, `RENDER_NOT_BYTE_REPRODUCIBLE`, `REPRODUCIBILITY_PROOF_VACUOUS`, `RESULT_MANIFEST_NOT_FINAL`, `AUTHORITY_CONSUMPTION_NOT_RECORDED` |
| **N7** | Commit `S13` `EVIDENCE_PACKAGE`, parent `S9` | `S13` | `EVIDENCE_PACKAGE_NOT_ADDITIVE`, `EVIDENCE_NOT_RETAINED`, `EVIDENCE_REFERENCE_UNRESOLVED` |
| **N8** | Generation-B execution gate — the eligibility precondition of §14 | nothing | `GENERATION_B_TIER1_GATE_UNMET` |

**That table is `TABLE-STAGES`.** `N8` creates no artifact and produces no evidence; it is an explicit, named,
mechanically evaluated precondition, so that "Generation B must not execute" is a checkable statement
rather than a sentence in a document. It is evaluated **before entry** to any Generation-B lifecycle and
**re-asserted before `N7`**.

### 4.2 Sub-stages

| Sub-stage | Artifact | Constraint |
|---|---|---|
| `N4a` | (the verifier-owned transient sealed signed application) | **BUILD / SIGN + CONTEMPORANEOUS HANDOFF MEASUREMENT**: the verifier-owned boundary holds the exact immutable `S1` byte object passed to the renderer, computes `renderer_input_sha256` and `renderer_input_octets` over that exact object, and passes that same immutable object onward; it likewise holds the exact immutable `S2` byte object passed to the signer, computes `signer_entitlements_sha256` and `signer_entitlements_octets` over that exact object, and passes that same immutable object onward. The four results are returned only through the verifier-private, single-use, current-invocation continuity handle `N4A_TO_N4B_SAME_INVOCATION_CONTINUITY`; they must not come from producer input, build-script output, runtime-adapter return metadata, caller-supplied path, scratch metadata, ledger row, predicate result, recomputation from S7, a prior generation, or injected matching scalars. The handle is ephemeral control-flow state, not a DAG node or retained artifact. If exact-object identity or current-invocation continuity cannot be guaranteed — including any mutable-path substitution or TOCTOU window — N4a fails closed under the existing `RENDER_INPUT_NOT_FROZEN` / `SIGNING_ENTITLEMENTS_NOT_FROZEN` semantics and no S9 seal may be emitted. The sealed signed application remains verifier-controlled and transient through N5 so it can be the lawful event-time `codesign` subject; it is never a tracked evidence home. |
| `N4b` | `S9` `SIGNED_BUILD_OUTPUT_EVIDENCE_SEAL` | **SEAL**: accepts only the unconsumed verifier-private `N4A_TO_N4B_SAME_INVOCATION_CONTINUITY` handle produced by this exact N4a invocation and serializes its four already-measured values, with the fixed primitive format discriminator, into `S9/identity.json` **before commit `B` exists**. Direct scalar parameters, S7 recomputation, cached/prior-generation handles, producer/build/runtime-adapter values, and matching-value injection are inadmissible. N4b consumes the handle exactly once and does not re-measure the historical handoff. The seal must complete before launch, retry, entitlement extraction used as evidence, post-build verifier measurement, or repeatability walk. `N5` may perform later integrity observations but is not retrospective proof of which objects crossed the N4a handoff. |
| `N6a` | `S11` `VERIFICATION_RECORD` | may record `S1`…`S4`, `S7`, `S8`, `S9` and the design-record values required by `P17`; **must not** record `S10` or `S12` |
| `N6b` | `S12` `REPRODUCIBILITY_ATTESTATION` | may record `S1`, `S2`, `S8`, `S11`; **must not** record `S10` |
| `N6c` | `S10` `RESULT_MANIFEST` | may record `S0`, `S7`, `S8`, `S9` (commit SHA, tree SHA, member blob ids), `S11`, `S12` and the design-record values required by `P17`; **must exclude itself and `S13`'s commit SHA** |

`N2` creates three artifacts with an internal dependency (`S2 ⟸ S1`) but no sub-stage split: `S1` is
captured and frozen **before** `S2` is rendered, and `S3` is written from producer-authored values and
verifier-derived echoes only. This intra-stage order is stated because revision 1 created three artifacts
inside `N2` with an unmodelled dependency.

### 4.3 Notation law and rank assignment

Two relations are used, with disjoint symbols. The character `→` is **forbidden** in normative statements.

| Relation | Symbol | Reading | Law |
|---|---|---|---|
| **DEPENDENCY EDGE** | `C ⟸ P` | "`C` depends on `P`": `C`'s bytes depend on `P`'s identity or bytes | requires `rank(P) < rank(C)` |
| **EXECUTION ORDER** | `X ≺ Y` | "`X` is created or executed strictly before `Y`" | total over stages and sub-stages |

A dependency edge is **not** an execution-order statement, and an execution order does not by itself
create a dependency. **Ranks.** `0`: `S0`. `1`: `S1`, `S3`, `S4`. `2`: `S2`. `3`: `S7`. `4`: `S9`.
`5`: `S8`. `6`: `S11`. `7`: `S12`. `8`: `S10`. `9`: `S13`. That is the complete rank-group set; `V-3` re-derives its cardinality from this statement.

**Why the rank values survive the removal of `S5`/`S6` unchanged.** `S2` must outrank both of its
dependencies' positions, `S7` is `S0`'s child, and the seal/result chain is fixed by the architecture
authority's own topological order. Re-numbering the ranks would be a **cosmetic** change that would
falsify every rank value already verified by the architecture authority and by the revision-2 certifiers,
for no closure benefit. The rank values are therefore **retained as verified**; removing `S5` and `S6`
simply removes two members from rank `0` and rank `1` and leaves the ten distinct rank values `0`…`9`
intact and contiguous. `V-3` checks the declared group count against the table, and `V-4`/`V-5` check
rank discipline per edge.

### 4.4 Dependency edge table (`TABLE-EDGES`) — the sole graph of record

No dependency may be inferred from prose: this table **is** the sole graph of record. Rows that existed
in revision 2 only for the `OD-1(b)` branch are removed; the surviving table is the complete graph.

| # | CONSUMER | CONSUMED | EDGE_TYPE | CONSUMER_RANK | CONSUMED_RANK | CHECK |
|---|---|---|---|---|---|---|
| 1 | `S2` | `S1` | `RENDERS_FROM` | 2 | 1 | PASS |
| 2 | `S7` | `S0` | `PARENT_OF` | 3 | 0 | PASS |
| 3 | `S7` | `S1` | `CONTAINS_BYTES` | 3 | 1 | PASS |
| 4 | `S7` | `S2` | `CONTAINS_BYTES` | 3 | 2 | PASS |
| 5 | `S7` | `S3` | `CONTAINS_BYTES` | 3 | 1 | PASS |
| 6 | `S7` | `S4` | `CONTAINS_BYTES` | 3 | 1 | PASS |
| 7 | `S9` | `S7` | `PARENT_OF` | 4 | 3 | PASS |
| 8 | `S9` | `S2` | `RECORDS_IDENTITY` | 4 | 2 | PASS |
| 9 | `S8` | `S2` | `RECORDS_IDENTITY` | 5 | 2 | PASS |
| 10 | `S11` | `S1` | `RECORDS_DIGEST` | 6 | 1 | PASS |
| 11 | `S11` | `S2` | `RECORDS_DIGEST` | 6 | 2 | PASS |
| 12 | `S11` | `S3` | `RECORDS_DIGEST` | 6 | 1 | PASS |
| 13 | `S11` | `S4` | `RECORDS_DIGEST` | 6 | 1 | PASS |
| 14 | `S11` | `S7` | `NAMES_COMMIT` | 6 | 3 | PASS |
| 15 | `S11` | `S8` | `RECORDS_DIGEST` | 6 | 5 | PASS |
| 16 | `S11` | `S9` | `NAMES_COMMIT` | 6 | 4 | PASS |
| 17 | `S12` | `S1` | `RENDERS_FROM` | 7 | 1 | PASS |
| 18 | `S12` | `S2` | `RECORDS_DIGEST` | 7 | 2 | PASS |
| 19 | `S12` | `S8` | `RECORDS_DIGEST` | 7 | 5 | PASS |
| 20 | `S12` | `S11` | `RECORDS_DIGEST` | 7 | 6 | PASS |
| 21 | `S10` | `S0` | `NAMES_COMMIT` | 8 | 0 | PASS |
| 22 | `S10` | `S7` | `NAMES_COMMIT` | 8 | 3 | PASS |
| 23 | `S10` | `S9` | `NAMES_COMMIT` | 8 | 4 | PASS |
| 24 | `S10` | `S8` | `RECORDS_DIGEST` | 8 | 5 | PASS |
| 25 | `S10` | `S11` | `RECORDS_DIGEST` | 8 | 6 | PASS |
| 26 | `S10` | `S12` | `RECORDS_DIGEST` | 8 | 7 | PASS |
| 27 | `S13` | `S7` | `CONTAINS_BYTES` | 9 | 3 | PASS |
| 28 | `S9` | `S1` | `RECORDS_IDENTITY` | 4 | 1 | PASS |

`S13` also stands in `PARENT_OF` and `CONTAINS_BYTES` relations to `S9`, and `CONTAINS_BYTES` to `S8`,
`S11`, `S12` and `S10`; those are **package-membership and history relations declared in §9.6**, not
additional dependency edges, and they are deliberately **not** rows of this table — the table records only
dependencies that constrain rank. Declaring them here would double-count the graph or imply rank
constraints that the packaging rule, not the dependency law, supplies.

### 4.5 Declared non-edges at shared ranks (`TABLE-NONEDGES`)

Two nodes of equal rank are **mutually independent by construction**: neither `X ⟸ Y` nor `Y ⟸ X` is
representable. Every equal-rank pair must therefore appear here with a basis.

| # | `X` | `Y` | RANK | INDEPENDENCE_BASIS |
|---|---|---|---|---|
| 1 | `S1` | `S3` | 1 | `S1` is the captured render input. `S3` carries producer-authored `argv`, the declared output root and provenance token, `execution_mode`, `target_safety_validation_ref`, and the echoed verifier-derived authority tuple; it embeds neither `S1`'s bytes nor its digest. Agreement of declared with effective root is a **predicate**, not a dependency. |
| 2 | `S1` | `S4` | 1 | `S4` is tool/source identity and declared signing-identity values; `S1` is render inputs. Disjoint field sets. |
| 3 | `S3` | `S4` | 1 | Run configuration vs tool/source and signing identity. Disjoint field sets. |

`S0` is alone at rank `0`, and ranks `2` through `9` each hold exactly one node, so there is no further
equal-rank pair. The declared non-edge set in `TABLE-NONEDGES` is therefore complete, and `V-6` checks that
the declared set equals the mechanically enumerated equal-rank pair set — including that the two cardinalities
agree.

### 4.6 Acyclicity consequence

Every dependency edge strictly decreases rank, and rank is a strict total order. A cycle would require a
strictly decreasing sequence returning to its start, which is impossible: the dependency graph is a DAG
**by construction**. This is what makes the historical mutual digest cycle unrepresentable.

---

## 5. Predicates

### 5.1 Tier vocabulary

Exactly four tier classes are declared, and no other tier label is admissible. `MACHINE_AVAILABLE_NOW`, `MACHINE_REQUIRES_TIER1` and `DOCUMENT_CHECK` label §5.2's predicate rows and `TABLE-VERIFICATION-CHECKS`'s rows; `NOT_OBSERVED` is an availability condition, not an evidence class.

| Class | Meaning |
|---|---|
| `MACHINE_AVAILABLE_NOW` | The deterministic check, **every tool it needs**, and **an instance of its subject** all exist in the repository at this base. At this base the class has **no members** among §5.2's predicates. |
| `MACHINE_REQUIRES_TIER1` | The check is deterministic in form, but at least one required implementation component does not exist at this base. **Such a predicate must never be described as enforced.** |
| `DOCUMENT_CHECK` | Checkable against this specification's own text by static inspection: counts, closure tables, vocabulary closure, key uniqueness, placeholder absence. |
| `NOT_OBSERVED` | An availability/status condition: the measurement was not taken. It is not an evidence class. |

A `DOCUMENT_CHECK` subject (§15) is this document's own text, which exists at this base. The
`MACHINE_AVAILABLE_NOW` emptiness claim above is scoped to **§5.2's predicate rows** only; §15's
`DOCUMENT_CHECK` rows are a different subject surface and are not predicates.

### 5.2 Predicate table

| # | Predicate | Stage | Class | Failure code |
|---|---|---|---|---|
| **P1** | **Verifier-derived authority binding and echo coherence.** The verifier derives the authority tuple of §7.2 from repository authority **before `N1`**, and `S3`'s echoed values equal the verifier-derived values exactly; `S3` never defines them | `N1`, re-asserted `N5` | `MACHINE_REQUIRES_TIER1` | `AUTHORITY_ECHO_MISMATCH` |
| **P2** | **Generation identity derivation and separation.** The generation identity is **verifier-derived**, never producer-chosen: `generation_identity = H(base_controller_commit ‖ applicable_spec_blob ‖ applicable_plan_blob ‖ generation_ordinal)`, where `generation_ordinal` is one plus the number of distinct generation identities already recorded in committed result manifests reachable from the current evaluation point. `S3` records it as an **echo**; a mismatch, or a reused identity, fails closed | `N2` | `MACHINE_REQUIRES_TIER1` | `GENERATION_IDENTITY_COLLISION` |
| **P3a** | **Capture-boundary coherence — render input.** **Truth condition unchanged:** the renderer consumed the frozen `S1` and nothing else. At `N4a` the verifier-owned boundary measures SHA-256 and octet count over the exact immutable `S1` object actually handed to the renderer and hands onward that same object; at `N4b` those values are retained in `S9.identity.json.n4a_boundary_primitive`. Later repository-only verification resolves governed `B`, reads the retained primitive, resolves parent `S7`, reads exact `S1`, recomputes SHA-256 + octet count and compares them. That later computation re-evaluates the durable binding; it does **not** physically re-observe historical `N4a`, and output equivalence alone is not evidence that the renderer consumed `S1` | `N2`, `N4a`, `N5` | `MACHINE_REQUIRES_TIER1` | `RENDER_INPUT_NOT_FROZEN` |
| **P3b** | **Capture-boundary coherence — write root.** **Truth condition unchanged:** the effective write root from the actual frozen `S1` resolves uniquely and agrees with `S3`'s declared root and provenance token. Later repository-only verification first establishes the `N4a` renderer-handoff binding to exact `S1` under `P3a`; then it parses the effective write root from that retained `S1`, reads `S3` from the **same parent `S7`**, and reruns the existing unique-resolution / declared-root / provenance-token comparison. No `S9 ⟸ S3` dependency and no root-specific duplicate primitive field is created | `N2`, `N4a`, `N5` | `MACHINE_REQUIRES_TIER1` | `OUTPUT_ROOT_AMBIGUOUS` |
| **P4** | **Sign-time byte binding.** **Truth condition unchanged:** the exact signer-handoff entitlement bytes equal frozen `S2` byte-for-byte, and the renderer consumed frozen `S1`. At `N4a` the verifier-owned boundary measures SHA-256 + octet count over the exact immutable `S2` object actually handed to the signer; `N4b` retains those values in the N4a primitive. Later repository-only verification compares `signer_entitlements_sha256` and `signer_entitlements_octets` against exact `S2` in parent `S7` and also requires the `P3a` renderer-input binding. It does not infer signer input from the final signed output | `N4a` | `MACHINE_REQUIRES_TIER1` | `SIGNING_ENTITLEMENTS_NOT_FROZEN` |
| **P5a** | **Seal freeze.** Commit `B` exists with `parent(B) = S7` and tree equal to `S7`'s tree plus exactly the projection paths, and every projection member re-read from the commit object equals the sealed bytes | `N4b` | `MACHINE_REQUIRES_TIER1` | `BUILD_OUTPUT_SEAL_NOT_FROZEN` |
| **P5b** | **Post-seal identity home.** `S10` records `B`'s commit SHA, `B`'s tree SHA and the member blob ids. **No member of `B`'s own tree carries `B`'s own SHA or tree SHA** (§8.6) | `N6c` | `MACHINE_REQUIRES_TIER1` | `SEAL_IDENTITY_HOME_INCOMPLETE` |
| **P6** | **Verifier-derived event-time extraction binding.** N5's operational `codesign -d --entitlements :-` subject is exactly the verifier-owned, generation-scoped, transient sealed signed application produced by this generation's N4a. No caller-supplied argument, producer-authored path, commit-B path reconstruction or alternate bundle may select it. Commit `B` remains the durable privacy-reduced seal/projection and identity anchor for repository-only checks; it is not the operational `codesign` subject | `N5` | `MACHINE_REQUIRES_TIER1` | `SIGNED_BYTES_NOT_VERIFIER_DERIVED` |
| **P7** | **B1 byte-exact.** At N5, `sha256(S8_VERIFIER_EXTRACTION_BYTES)` captured from the lawful transient event-time subject equals the normative constant of §10.3. Later repository-only B1 re-verification hashes the retained exact S8 bytes in S13 and does **not** re-run `codesign` against B. **Unconditional in this revision**: no field, echo, artifact or environment can parameterize, disable or weaken it | `N5`; later audit over retained S8 | `MACHINE_REQUIRES_TIER1` | `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` |
| **P8** | **Exact `S8` retention.** The exact `S8_VERIFIER_EXTRACTION_BYTES` captured at `N5` from the lawful transient event-time subject are retained byte-exact in `S13`'s tree, and `parsed(S8) == parsed(EMBEDDED_ENTITLEMENT_PAYLOAD)`. The payload-to-`S8` **transformation** is optional/extra/non-load-bearing and is not a gate (§8.4) | `N5`, `N7` | `MACHINE_REQUIRES_TIER1` | `S8_NOT_RETAINED_EXACTLY` |
| **P9** | **Baseline application completeness.** B1 is recorded as an applied result in `S11`, carrying the normative constant and the measured digest | `N6a` | `MACHINE_REQUIRES_TIER1` | `BASELINE_ANCHOR_NOT_APPLIED` |
| **P10** | **Entitlement key closure.** Every key in the verifier-derived extraction is in `PERMITTED_ENTITLEMENT_KEYS`, and no `PROHIBITED_ENTITLEMENT_KEYS` key is present | `N5` | `MACHINE_REQUIRES_TIER1` | `ENTITLEMENT_ALLOWLIST_VIOLATION` |
| **P11** | **Signing-identity derived-value drift.** The **pre-build declared** values in `S4` (bundle identifier and signing policy) equal the verifier's own re-read of the sealed bundle, and the **post-build** derived values live only in the seal's `identity.json`, never in `S4`. The team identifier's status is fixed by the single normative privacy rule of §12.4 and is not restated here; no human-readable field participates | `N4a`, `N5` | `MACHINE_REQUIRES_TIER1` | `SIGNING_IDENTITY_DRIFT` |
| **P12** | **Seal projection integrity.** Every superblob member is retained byte-exact or elided-with-digest, and every elided member's recorded digest equals its slot or declared derived binding. **In the supported seal schema (`nSpecialSlots = 7`), the two unbound special slots −4 and −6 are additionally required to be all-zero entries carrying no object binding; a non-zero −4 or −6 is outside the supported projection contract and fails this predicate** (§8.3, §8.7) | `N4b`, `N5` | `MACHINE_REQUIRES_TIER1` | `SEAL_PROJECTION_ELISION_INVALID` |
| **P13** | **Privacy projection scan.** No **declared or textual** retained member — and no elided member's recorded name — contains a forbidden personal-data field class (§12.4). The opaque `CodeDirectory` byte blob is out of scope of this scan by construction, because it cannot be elided and is the identity pre-image | `N4b`, `N5` | `MACHINE_REQUIRES_TIER1` | `SEAL_PROJECTION_PRIVACY_VIOLATION` |
| **P14** | **Reproducibility byte equality.** A re-render from `S1` is byte-identical to `S2` | `N6b` | `MACHINE_REQUIRES_TIER1` | `RENDER_NOT_BYTE_REPRODUCIBLE` |
| **P15** | **Reproducibility non-vacuity.** An effective-field perturbation diverges; a non-effective perturbation does not | `N6b` | `MACHINE_REQUIRES_TIER1` | `REPRODUCIBILITY_PROOF_VACUOUS` |
| **P16** | **Result finalization order.** `S11 ≺ S12 ≺ S10`; `S10` excludes itself and `S13`'s commit SHA | `N6a`–`N6c` | `MACHINE_REQUIRES_TIER1` | `RESULT_MANIFEST_NOT_FINAL` |
| **P17** | **Design-record record.** `S10` and `S11` record the **current convergence successor** `decision_record_id` selected by the §2.2/§7.2 authority chain and the digest of that successor record's exact bytes as resolved at `N1` through existing P19 arm (d), together with this generation's **own** provenance acknowledgement that its authority tuple was derived from that record at `N1`. The convergence successor's declared predecessor/supersession relation must resolve to the preserved 2026-09-22 B+D1 design predecessor, and that predecessor must resolve to the preserved 2026-09-20 root design authority; no separate producer-selectable branch is created. Every generation records this independently for itself: no generation's record is keyed to, exhausted by, or resolved through another generation's evidence. `P17` is a **record-honesty predicate and never a branch selector** | `N1` pre-check, `N6c` | `MACHINE_REQUIRES_TIER1` | `AUTHORITY_CONSUMPTION_NOT_RECORDED` |
| **P18a** | **Anchor byte equality.** For every path in the closed anchor set, `sha256(worktree) == sha256(git cat-file -p S7:p)`; the anchor commit exists with the required parent and exact added set | `N3` | `MACHINE_REQUIRES_TIER1` | `PREBUILD_ANCHOR_NOT_FROZEN` |
| **P18b** | **Frozen-evidence immutability.** Every anchored path still equals its bytes in `S7` after the build | `N5` | `MACHINE_REQUIRES_TIER1` | `FROZEN_EVIDENCE_MUTATED_BY_BUILD` |
| **P18c** | **Anchor digest recording.** `S11` records each anchored input's digest | `N6a` | `MACHINE_REQUIRES_TIER1` | `ANCHOR_DIGEST_NOT_RECORDED` |
| **P19** | **Reference closure.** Every declared reference resolves to exactly one arm of §9.4, with the reference class tagged | `N5`, `N6c`, `N7` | `MACHINE_REQUIRES_TIER1` | `EVIDENCE_REFERENCE_UNRESOLVED` |
| **P20** | **Retention closure.** Every recorded evidence value — every digest, and every commit, tree or blob identity — recorded in this generation's own artifacts (`S8`, `S9`, `S11`, `S12`, `S10`) is assigned by the **verifier** to exactly one applicable retention mode declared by §9.5 and satisfies it: **A** `RETAINED_OBJECT` — the referenced object/pre-image resolves through the applicable §9.4 retained-object arm; or **B** `RETAINED_SEAL_TIME_MEASUREMENT_ONLY` — the measurement record itself resolves to the retained `S9`/`S13` evidence surface, while the underlying pre-image is explicitly and lawfully unretained. No artifact field, label or narrative selects a mode. **Recorded slot state is not a recorded evidence value:** the all-zero unbound special-slot entries −4 and −6 of the supported seal schema (§8.3) are recorded structural slot state, bind no referenced object and carry no pre-image identity, and are therefore **outside this predicate's domain** — neither a Mode A object nor a Mode B measurement, with no third mode created for them. `EVIDENCE_NOT_RETAINED` fires when a value satisfies neither mode | `N7` | `MACHINE_REQUIRES_TIER1` | `EVIDENCE_NOT_RETAINED` |
| **P21** | **Additive package.** `git diff --diff-filter=MDRT --name-only` is empty for `S7`..`S9`, `S9`..`S13` and `S7`..`S13`, and every `S7`/`S9` path is byte-identical in `S13`'s tree | `N7` | `MACHINE_REQUIRES_TIER1` | `EVIDENCE_PACKAGE_NOT_ADDITIVE` |
| **P22** | **Tier-1 gate (aggregate).** The truth condition remains the conjunction of prerequisite rows 1–18 of `TABLE-TIER1-GATE`. For **pre-entry eligibility**, rows 2 and 4 contribute their verifier-bound capability arms only; this proves the implementation can enforce the handoff laws and does **not** claim that a future `N4a` event occurred. For a generation-specific re-assertion before `N7`, and for later audit of retained generation evidence, rows 2 and 4 additionally satisfy their retained-event-evidence arms from `S9` + parent `S7`. A capability result and a generation-specific event result may never be substituted for or mixed with one another as though they were the same observation. Row 19 records this phase-aware conjunction | before entry, re-asserted before `N7` | `MACHINE_REQUIRES_TIER1` | `GENERATION_B_TIER1_GATE_UNMET` |
| **P23** | **Gate-coverage closure.** Every `MACHINE_REQUIRES_TIER1` predicate of `TABLE-PREDICATES` **other than the coverage predicate `P23` itself** is named by at least one `TABLE-TIER1-GATE` row. `P23`'s own coverage obligation is discharged by row 20 of that table, the single closure row, which names `P23`; the domain therefore excludes `P23` so that the coverage predicate is never its own coverage obligation | before entry, re-asserted before `N7` | `MACHINE_REQUIRES_TIER1` | `GATE_COVERAGE_INCOMPLETE` |
| **P24** | **Envelope-reference acceptance.** `S3`'s `execution_mode` and `target_safety_validation_ref` are present and are accepted by the governing C² rev-6 / rev-9 envelope checks; this design binds them to the governing contract, not to a branch of its own | `N2`, `N5` | `MACHINE_REQUIRES_TIER1` | `ENVELOPE_REFERENCE_NOT_ACCEPTED` |
| **P25** | **Raw-discovery and personal-path prohibition.** No raw host discovery bytes, digest or fingerprint, and no personal field, appears in any tracked artifact of this generation, **including the tracked run ledger**. Exact S1 path values must satisfy `VERIFIER_MATERIALIZED_CANONICAL_ROOT_V1`; a concrete local username/home prefix, outside-root path, producer/caller-selected alias, or indirection resolving outside the canonical root fails closed **before tracked generation evidence is committed** | `N1`–`N7` | `MACHINE_REQUIRES_TIER1` | `RAW_DISCOVERY_RETAINED` |

**Tier labelling is honest, not generous.** `MACHINE_AVAILABLE_NOW` requires the check, all its tools **and
an instance of its subject** to exist in the repository at this base. At this base **the class has no
members**: every governed subject is created by a generation that has never run, and `MEASURED` shows the
`O_EXCL` destination, the seal, the design-record consumption record, the generation-identity derivation
and the allowlist-closure code all absent. Every predicate in §5.2 is therefore
`MACHINE_REQUIRES_TIER1`, and none is described as enforced anywhere in this document.

**Target safety is not a predicate of this revision.** `TARGET_SAFETY_NOT_VALIDATED` is **removed**: the
existing verifier derivation `derive_target_safety_state` takes no inventory parameter and never compares
an inventory (`MEASURED`), so a `VALIDATED` state cannot be reached from a seal-derived inventory that
comes into existence during the same generation. Target safety remains governed by C² rev-6 §11.5 / `C15`,
and §14.4 states the re-entry trigger.

---

## 6. Structural invariants

The invariants below hold, each restating a rule already given above so that a reviewer can cite one name:

**I-1** dependency rank discipline (§4.4 is the complete edge set and every row satisfies
`CONSUMER_RANK > CONSUMED_RANK`); **I-2** same-rank independence (every equal-rank pair is a declared
non-edge, §4.5); **I-3** closed anchor set and per-hop additivity (the anchored set is **exactly**
`{S1,S2,S3,S4}`, and `git diff --diff-filter=MDRT --name-only` is empty for `S7`..`S9`, `S9`..`S13` **and**
`S7`..`S13`, so a modification in `S9` restored in `S13` is still caught); **I-4** additive chain (every
`S7` path is byte-identical in `S9`'s and `S13`'s trees; every `S9` path in `S13`'s); **I-5** no hybrid
artifact (no path is written at two stages); **I-6** **no branch selector** (this revision has no
producer- or owner-selectable security branch and no supersession machinery; B1 is unconditional);
**I-7** no future reference (no artifact's bytes depend on a later **rank** — ranks are finer than stages,
so this also governs the `S2 ⟸ S1` order inside `N2`); **I-8** verifier-derived security truth;
**I-9** two-surface measurement discipline: N5 operational `codesign` observes only the verifier-owned transient sealed signed application produced by the current N4a, while later repository-only checks use only the retained subjects that actually exist in `B`/`S13`; neither surface is substituted for the other; **I-10** byte/semantic discipline
(§11); **I-11** evidence minimization (§12.1); **I-12** no unbound normative field (every field of every
declared schema in this document is consumed by a named predicate or by a named stage obligation).

---

## 7. Authority model — verifier-derived values and producer echoes

### 7.1 The rule

**Authority values come only from repository authority.** The governing spec blob, the governing plan
blob, the design-record identity, the base controller commit and the repository state are read by the
**verifier** from the repository at the evaluation point. `S3` may **ECHO** these values; it may **never
DEFINE** them. Any `S3` mismatch **fails closed**. A producer cannot select a different policy by changing
a generation id, a spec blob, a plan blob, a ruling reference, or a branch token — because there is no
branch token, and because every value it could name is compared against a verifier-derived value by `P1`
and `P2`.

### 7.2 The verifier-derived authority tuple

The tuple is derived **before `N1`**, from repository authority only:

| Term | Source of truth | Producer may |
|---|---|---|
| `base_controller_commit` | the resolved controller-branch commit at which this generation is evaluated | echo only |
| `applicable_spec_blob` | `git rev-parse <base_controller_commit>:docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` | echo only |
| `applicable_plan_blob` | `git rev-parse <base_controller_commit>:docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md` | echo only |
| `design_record_blob` | `git rev-parse <base_controller_commit>:docs/gates/gate0/rulings/2026-09-22-rev8-review-convergence-design-ruling.md` — the current convergence successor authority selected by §2.2 | echo only |
| `generation_ordinal` | one plus the number of distinct generation identities already recorded in committed result manifests reachable from the evaluation point | echo only |

The current authority path for `design_record_blob` is
`docs/gates/gate0/rulings/2026-09-22-rev8-review-convergence-design-ruling.md`; its reference form is
`(authority_ref, repository_path, blob_id, commit_id, strict_ancestry, decision_record_id)`, where
`authority_ref` is a normative constant naming that tracked authority path. The verifier also resolves the current convergence successor's immediate design predecessor to
`docs/gates/gate0/rulings/2026-09-22-n4a-boundary-primitive-design-ruling.md`, then resolves that record's
root predecessor to `docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md`, and
requires both limited supersession relations to agree with §2.2. This predecessor-chain validation adds
**no** producer-authored selector and no second `S3` authority-choice field.

### 7.3 `S3`'s echo set

`S3` echoes exactly: `base_controller_commit`, `applicable_spec_blob`, `applicable_plan_blob`,
`design_record_blob`, `decision_record_id`, `generation_identity`, `generation_ordinal`, plus its own
producer-authored `argv`, declared output root and provenance token, `execution_mode`, and
`target_safety_validation_ref`. Here
`design_record_blob` and `decision_record_id` mean the **current successor authority** resolved by §7.2;
the predecessor chain is verifier-resolved from that authority record and is not a producer-selected echo.
**The producer authors only `argv`, the declared output root and token, `execution_mode`, and
`target_safety_validation_ref`.** Everything else in `S3` is an echo, `P1` compares every echo against the
verifier-derived value, and `P2` fails closed on identity collision. `P24` binds both envelope fields to the
governing C²/rev-9 acceptance checks.

### 7.4 No security-relevant value is producer-authored

`MEASURED` by construction: the only producer-authored values in `S3` are `argv`, the declared output root
and its provenance token, `execution_mode`, and `target_safety_validation_ref`. None selects a design or
security branch. The declared output root and provenance token are checked by `P3b`. `execution_mode` and
`target_safety_validation_ref` are checked by `P24` against the governing C²/rev-9 envelope. `argv` is
ordinary exact run configuration: its bytes are captured at N2 and protected by the S3/S7 anchoring and
immutability obligations `P18a`/`P18b`; **P3a/P3b do not claim to inspect `argv`**. **No field of this
design admits a `STANDING` value, and there is no branch to elect.**

---

## 8. The build-output seal

### 8.1 `N4a` — build/sign destination and verifier-owned handoff boundary

Before the build/sign step, `VERIFIER_MATERIALIZED_CANONICAL_ROOT_V1` is already in force. The verifier
constructs `/private/tmp/vip-gate0/<generation_identity>/root`, materializes the renderer-visible local
layout under it, rejects any S1 path outside that generation root or any indirection resolving outside it,
and hands the renderer the exact canonical S1 bytes. This is a representation/execution boundary, not a
tracked evidence home; §12.2 is the complete path contract.

The build/sign step writes the signed bundle **directly into a destination the verifier constructs**:
generation-scoped, created with an exclusive-create (`O_EXCL`) no-overwrite discipline that fails if it
already exists. The destination is **never** supplied by a caller `--app`-style argument and **never**
derived from a producer-authored `S3` value; that selection channel is **removed**. The build root remains
a scratch root, and the build must never be pointed at a tracked evidence path. The three simultaneous
preconditions of the historical `RD-1` rule are retained: the build root is a scratch root; the destination
is the verifier-constructed sealed destination; the build is invoked from the canonical script copy.
Satisfying only some of them makes B1 false on an honest bundle.

**The N4a handoff is verifier-owned and identity preserving.** For the renderer, the boundary holds the
exact immutable `S1` byte object that will be consumed, computes SHA-256 and octet count over that exact
object as `renderer_input_sha256` and `renderer_input_octets`, and passes **that same immutable object**
onward. For the signer, it holds the exact immutable `S2` entitlement byte object that will be consumed,
computes SHA-256 and octet count over that exact object as `signer_entitlements_sha256` and
`signer_entitlements_octets`, and passes **that same immutable object** onward.

Those four values are contemporaneous **verifier measurements**. They are not accepted from producer
input, build-script output, runtime-adapter return metadata, a caller-supplied path, scratch metadata, a
ledger row, a predicate result, S7 recomputation, a prior generation, or injected matching scalars.

**Same-invocation continuity is a required control-flow property, not a sixth primitive field.** N4a
creates a verifier-private, opaque, single-use `N4A_TO_N4B_SAME_INVOCATION_CONTINUITY` handle containing
exactly the four measurement results and bound internally to the current verifier invocation/generation.
Only N4b in that same invocation can consume it, exactly once. N4b has no alternate scalar-input API and
may not reconstruct those values from retained preimages or any producer/build/runtime-adapter surface.
The handle is not serialized, is not a DAG node, is not retained, and is not a security-policy selector.
Tier-1 row 5 names the adversarial capability obligation that proves this dataflow mechanically.

Measuring bytes before or after an uncontrolled mutable-path window is not equivalent: if the boundary
cannot guarantee that the immutable object measured is the object actually consumed, or if N4b cannot
prove current-invocation continuity of the handle, the governed seal is not emitted.

### 8.2 `N4b` — the seal act, and what the seal can contain

`N4b` is `N4a`'s **terminal seal act** and must precede launch, retry, entitlement extraction used as
evidence, post-build verifier measurement, and the repeatability walk. It re-reads every governed
post-build field from the produced bundle (code slots, special slots, `codeLimit`, page size, bundle
identifier, elided-blob digests); **consumes the current invocation's single-use `N4A_TO_N4B_SAME_INVOCATION_CONTINUITY` handle and serializes
those already-measured N4a boundary values without re-measuring, replaying or injecting the historical
handoff**; builds the privacy-reduced projection of §8.3; commits it as
**commit `B`** with `parent(B) = S7`, adding exactly the projection paths and nothing else; and re-reads
every projection member from the commit object, comparing it to the sealed bytes. Failure at any seal step
is `BUILD_OUTPUT_SEAL_NOT_FROZEN`.

**The seal manifest carries only pre-`B` values.** `identity.json` is a member of `B`'s own tree, so it
**cannot** carry `B`'s commit SHA, `B`'s tree SHA, or `identity.json`'s own blob id. It records the
CodeDirectory identity class, `codeLimit`, page size, **the bound special-slot digests and the unbound
all-zero special-slot state as two distinguished kinds** (§8.3), the elided-blob digests, the bundle
identifier, the generation's verifier-derived authority tuple, `B`'s **parent** commit SHA (`S7`), the
projection path list, and exactly one verifier-owned nested object named
`n4a_boundary_primitive`. `B`'s own commit SHA, `B`'s tree SHA and the member blob ids are recorded
**forward only**, in `S10` (§8.6) and in the tracked run ledger.

**Closed `n4a_boundary_primitive` schema.** The nested object contains **exactly five fields**:

| Field | Required value / meaning |
|---|---|
| `format` | fixed discriminator `N4A_BOUNDARY_PRIMITIVE_V1` |
| `renderer_input_sha256` | verifier-measured SHA-256 over the exact immutable `S1` renderer-handoff bytes |
| `renderer_input_octets` | verifier-measured octet count of that exact `S1` handoff |
| `signer_entitlements_sha256` | verifier-measured SHA-256 over the exact immutable `S2` signer-entitlement handoff bytes |
| `signer_entitlements_octets` | verifier-measured octet count of that exact `S2` handoff |

All five fields are known before `B` exists. The two SHA-256 values are contemporaneous event
commitments to exact preimages already retained in parent `S7`; the two octet counts are structural
companions to those measured byte sequences. No sixth primitive field is authorized. In particular the
nested object may contain **no** path, scratch reference, destination/capability token, raw discovery,
raw-discovery hash or fingerprint, certificate identity, team-id convenience field, runtime-policy
selector, predicate-result boolean, `B` commit SHA, `B` tree SHA, or `identity.json` blob id.

**"The slot digests" is a two-kind field set, never an undifferentiated list of seven raw entries.** The
recorded special-slot values divide into: **(i) BOUND SPECIAL-SLOT DIGESTS** — the four retained-object
slot digests (−1, −3, −5, −7) and the one lawful-elision digest (−2), each of which is a digest of an
object that slot binds — and **(ii) UNBOUND ALL-ZERO SPECIAL-SLOT ENTRIES** — slots −4 and −6, recorded as
structural slot **state** (the declared, measured all-zero entry), each binding **no** referenced object.
An unbound entry is **not** a digest of an evidence object and **must never** be represented as one; it is
not placed in Mode A or Mode B and lies outside `P20`'s evidence-value domain (§8.7, §9.5). No other
reading of any unqualified "slot digests" phrase in this document is admissible.

### 8.3 Retained projection (byte-exact)

`MEASURED` at this base against the preserved local Stage-B fixture `.stage-b-build/StageBSandboxRunner.app`
(3 regular files, 4 directories, 0 symlinks).

| # | Retained byte-exact | Bytes | Why |
|---|---|---|---|
| 1 | executable code region `[0, codeLimit)` | 259,392 | makes the 16 code-slot digests independently re-verifiable |
| 2 | `Contents/Info.plist` | 514 | bound by CodeDirectory special slot −1 |
| 3 | `Contents/_CodeSignature/CodeResources` | 2,200 | bound by CodeDirectory special slot −3 |
| 4 | superblob structural index (`12 + 5×8 = 52`) | 52 | makes the projection reconstructible and every elision auditable |
| 5 | `CodeDirectory` | 892 | `sha256(CodeDirectory)` **is** the signing-time-stable CodeDirectory identity (§8.5); it cannot be elided because it is the identity pre-image |
| 6 | `Entitlements` blob (8-byte blob header + the 803-byte payload) | 811 | the sealed entitlement payload; bound by special slot −5 |
| 7 | `DER-Entitlements` blob | 481 | bound by CodeDirectory special slot −7 |
| 8 | `identity.json` — a canonical, deterministic manifest whose field set **is** the enumeration of §8.2, including the closed five-field `n4a_boundary_primitive`. **No personal value.** | `NOT_OBSERVED` | declared projection manifest; it is the **only** lawful home for post-build derived values *that are computable before `B` exists*, including the already-measured N4a primitive |
| | **Total, byte-exact members 1–7** | **264,342** | ≈ 69 KB compressed at zlib level 6 |
| | **Total including the revised `identity.json`** | **`NOT_OBSERVED`** | no authorized canonical Revision-9 manifest instance exists from which to compute a lawful current byte total; no hypothetical manifest size or total is promoted to `MEASURED`. The zlib-level-6 figure for members 1–7 alone remains `NOT_OBSERVED` as a compression observation |

**Superblob structure, measured and stated exactly.** `MEASURED`: `LC_CODE_SIGNATURE` declares
`dataoff = 259,392`, `datasize = 20,464`, and that **region** ends at EOF. Inside it, the superblob
`0xfade0cc0` has length `7,248` and count `5`; the five blob headers begin at offsets `52`, `944`,
`1,164`, `1,975` and `2,456`, and the last blob ends at offset `7,248` — i.e. at `259,392 + 7,248`
absolute. The superblob therefore **does not** end at EOF: the remaining `20,464 − 7,248 = 13,216` bytes
of the region are **zero padding**, measured all-zero. This revision does not claim otherwise, and the
padding carries no evidence value.

**Superblob index format, measured and stated exactly.** The retained structural index is **`12 + 5×8`**
bytes: a 12-byte superblob header followed by five 8-byte entries. **Each index entry carries only
`(type, offset)`.** No index entry carries a length. Each blob's length is **derived** from its own
8-byte blob header, or equivalently from the next entry's offset, or — for the final entry — from the
superblob's declared length. Because the length is not in the index, an elided blob's **length** remains
recoverable from the surrounding offsets even though its own header bytes are not retained; an elided
blob's **internal magic** is not recoverable, and this revision does not claim it is.

**Projection path convention.** The projection is committed **flat** under a single generation-scoped
directory in commit `B`'s tree, one regular file per member above, with a declared, deterministic file
name per member and **no** captured directory hierarchy, symlink, xattr or ACL. `CodeResources` and
`Info.plist` are retained as bytes but are **not** re-materialised at their bundle-relative paths; the
mapping from member file name to bundle-relative path is recorded in `identity.json`.

`MEASURED` supporting figures: the `CodeDirectory` uses SHA-256 (`hashType = 2`, `hashSize = 32`),
`nCodeSlots = 16`, `nSpecialSlots = 7`, `codeLimit = 259392`, page size `2^14 = 16384`; the code slots
cover `[0, 259392)`, i.e. everything except the signature region.

**Special-slot disposition — all seven entries, for this supported seal schema.** The supported seal
schema of this design has `nSpecialSlots = 7`, and every one of the seven special-slot entries therefore
has an **explicit** disposition. This enumeration is exhaustive over the seven positions; it declares the
disposition of each, and it is not a table of evidence values:

- **−1 — `BOUND_RETAINED_OBJECT`.** `Contents/Info.plist`; slot digest equals `sha256(Info.plist)`; the
  pre-image is retained byte-exact (§8.3 row 2). Retention **Mode A**.
- **−2 — `BOUND_ELIDED_MEASUREMENT`.** The `Requirements` blob; the slot digest **is** the recorded
  `requirements_blob_sha256`; the pre-image is **lawfully elided** and its digest is bound by `P12`
  (§8.7). Retention **Mode B**.
- **−3 — `BOUND_RETAINED_OBJECT`.** `Contents/_CodeSignature/CodeResources`; slot digest equals
  `sha256(CodeResources)`; pre-image retained byte-exact (§8.3 row 3). Retention **Mode A**.
- **−4 — `UNBOUND_SPECIAL_SLOT`.** In this supported seal schema the entry **MUST** be **all-zero**. It
  binds **NO** referenced object. It is **NOT** a recorded evidence digest and **NOT** a pre-image
  identity. It is outside Mode A, outside Mode B, and outside `P20`'s evidence-value domain (§9.5). It is
  recorded only as structural slot state (§8.2).
- **−5 — `BOUND_RETAINED_OBJECT`.** The `Entitlements` blob; slot digest equals `sha256(Entitlements
  blob)`; pre-image retained byte-exact (§8.3 row 6). Retention **Mode A**.
- **−6 — `UNBOUND_SPECIAL_SLOT`.** In this supported seal schema the entry **MUST** be **all-zero**, with
  the same disposition as −4: no referenced object, not a recorded evidence digest, outside Mode A,
  outside Mode B, outside `P20`'s domain, recorded only as structural slot state.
- **−7 — `BOUND_RETAINED_OBJECT`.** The `DER-Entitlements` blob; slot digest equals `sha256(DER blob)`;
  pre-image retained byte-exact (§8.3 row 7). Retention **Mode A**.

`MEASURED` on the preserved local fixture, read-only: slot **−4 = `ALL_ZERO`** and slot **−6 =
`ALL_ZERO`**, while −1, −2, −3, −5 and −7 are non-zero and each equals the `sha256` of exactly the pre-image
named above. **No universal Apple-platform meaning is claimed for −4 or −6.** The normative statement is
scoped to **this** supported seal schema: for this schema, slots −4 and −6 are **required** to be all-zero
unbound entries. If either is **non-zero**, the seal is **outside the supported projection contract** and
**fails closed** under the existing seal/elision predicate: `P12` (§5.2) is the predicate, and
`SEAL_PROJECTION_ELISION_INVALID` (§13.1) is its failure code. No new predicate id and no new failure code
is introduced for this rule.

### 8.4 `S8` — the exact retained verifier extraction

**`EMBEDDED_ENTITLEMENT_PAYLOAD`** is the **803-byte payload** of the sealed `Entitlements` blob of §8.3
row 6 (the blob is 811 bytes: an 8-byte blob header plus the payload), retained byte-exact in `B`'s tree.
`MEASURED`: that payload is **byte-identical** to the standalone rendered entitlement file
(`sha256 3a2c93d0…`), which reconciles the two representations by definition and closes the historical
two-representations-of-one-policy splice.

**Event-time subject law.** The operational N5 subject for `codesign -d --entitlements :-` is the exact
verifier-owned, generation-scoped, transient sealed signed application produced by this generation's N4a.
It remains under verifier control through N5, is not selected by a caller or producer, is not commit `B`,
and is never a tracked evidence home. Commit `B` is the durable privacy-reduced seal/projection and
identity anchor used for repository-only checks that its retained tree can actually support. After N5 has
captured S8 and completed the required event-time observations, the transient complete application may be
discarded; tracked retention of it remains prohibited.

**`S8_VERIFIER_EXTRACTION_BYTES`** is **the exact bytes the verifier captures at `N5`** from that lawful
event-time subject by the operational `codesign -d --entitlements :-` extraction, defined byte-operationally
and **independently of how the capture was redirected** (the producer's own capture merges stderr): the whitespace-stripped
`<?xml`…`</plist>` slice plus **one** trailing newline. Those **exact captured bytes are retained
byte-exact**; `B1` hashes **those retained bytes**; and the embedded entitlement payload is **separately
retained and bound**. `S8`'s identity is therefore a property of the **retained bytes**, **not** of any
regeneration from the payload. `MEASURED`: the slice is 767 bytes plus the newline = **768 bytes**, and
its sha256 **is**
`c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`.

**The load-bearing model is exact-byte retention.** `S8`'s **exact bytes** are written at `N5` and
retained byte-exact in `S13`'s tree; they are **not** a member of commit `B`. The lawful binding is stated
in two parts, keeping byte identity and parsed equality **distinct**:

1. **B1** evaluates `sha256(S8_VERIFIER_EXTRACTION_BYTES)` byte-exactly against the normative constant
   (§10.2), on the bytes as retained. Later repository-only re-measurement of B1 is a `sha256` over the **retained** S8 bytes in S13, not a
   re-derivation and not a `codesign` re-execution against B;
2. **`parsed(S8_VERIFIER_EXTRACTION_BYTES) == parsed(EMBEDDED_ENTITLEMENT_PAYLOAD)`** — `MEASURED` true on
   the fixture; and the retained `Entitlements` **blob** is bound to the `CodeDirectory` entitlement
   special slot (`-5`) — `MEASURED` true on the fixture. **Precision:** the slot's pre-image is the
   **811-byte blob**, not the 803-byte payload; `EMBEDDED_ENTITLEMENT_PAYLOAD` is `blob[8:]`. The bare
   sentence "the payload is bound by special slot −5" is therefore imprecise and must not be used:
   the payload is bound **transitively** through the blob it is a suffix of.

**The payload-to-`S8` exact byte transformation is OPTIONAL / EXTRA evidence.** A deterministic exact
transformation from the retained payload to the exact `S8` bytes was demonstrated on **one** retained
fixture during revision 2: normalise the DTD URL
`http://www.apple.com/DTDs/PropertyList-1.0.dtd` to `https://…`, collapse every inter-tag whitespace run
(`>\s+<`) to `><`, strip trailing whitespace, and append one newline — 768 bytes whose sha256 is the B1
constant. It is recorded as `MATCHED` on one fixture and classified **`NON_LOAD_BEARING`**, and that
classification is now **consistent everywhere**:

- it is **NOT** required by `N8` (the gate has no row for it);
- it is **NOT** required for later B1 re-measurement, because the exact `S8` bytes are themselves retained
  and B1 is a digest over those retained bytes;
- it is **NOT** a Generation-B gate, and no predicate, failure code, gate row or verification check
  depends on it;
- no algorithm is frozen by this specification. A future revision that wishes to make any transformation
  load-bearing must freeze the algorithm *and* demonstrate it on a second, independent fixture.

### 8.5 Signing-time-stable CodeDirectory identity

The retained CodeDirectory digest is **stable against CMS signing-time variation when all CodeDirectory
inputs remain identical**. It is **not** universally "re-sign invariant", and that phrase must not be used:
a changed `Requirements` blob, entitlement set, code page, or other CodeDirectory input **may change the
digest**. The precise term is **`SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY`** — `sha256(CodeDirectory)`
together with `codeLimit`, the page size, and the code-slot and special-slot digest sets, as sealed.
`MEASURED`: the fixture's value is `7620baf7f1883f4778da1f1b4d99d7b54b5e11ccaf15c3c90102d29ef358b8bc`.
Byte-reproducibility of a signed bundle is unsatisfiable by construction, because the CMS `SignedData`
carries an authenticated `signingTime` attribute and there is no `SOURCE_DATE_EPOCH` equivalent for
`codesign`.

### 8.6 `S9` identity and event-evidence homes — no conflation

`S9` carries **two identity concepts and one distinct event-evidence concept**. They have different
homes and must never be conflated.

1. **Repository object identity — forward only.** Commit `B`'s SHA is the lawful durable **repository seal/identity subject** for checks over B's retained
   projection, resolved from the object database; it is **not** N5's operational `codesign` subject; because a commit SHA is not a pure content digest, `B`'s
   **tree** SHA and every member **blob id** are also recorded. **All three are recorded in `S10`** — an
   artifact created after `B` exists — and in the tracked run ledger. They are not fields of
   `S9/identity.json`.
2. **CodeDirectory structural identity.** The
   `SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY` of §8.5 is retained in `S9/identity.json` because it is
   computable from the produced bundle **before** `B` exists and is re-derivable from `B`'s retained
   bytes.
3. **N4a event-binding commitments.** The verifier-measured
   `renderer_input_sha256` / `renderer_input_octets` and
   `signer_entitlements_sha256` / `signer_entitlements_octets`, together with fixed
   `format = N4A_BOUNDARY_PRIMITIVE_V1`, are retained at
   `S9.identity.json.n4a_boundary_primitive`. They are contemporaneous verifier-measured evidence about
   the N4a handoff. They are **not `B`'s identity**, are **not CodeDirectory structural identity**, and
   are **not predicate results**.

The CMS blob digest is **not** signing-time stable — it changes on every re-sign — so it remains a
retain-only seal-time measurement (`RETAINED_SEAL_TIME_MEASUREMENT_ONLY`, §8.7) and must never be used as
a stable identity term.

**Self-reference prohibition.** `B`'s identity is established by the commit object that *is* `B`.
`B` does not need to contain its own name, and no member of `B` may attempt to. No path inside commit
`B` may contain `B`'s own commit SHA, `B`'s own tree SHA, or a blob id that only becomes known after
`B` exists, where doing so requires a self-reference or fixed point. The N4a primitive does not weaken
that rule: all five of its fields are known before `B` exists.

### 8.7 Elided members, and the two-class re-verifiability statement

| Elided | Bytes | Binding retained | What a later auditor can and cannot do |
|---|---|---|---|
| `Requirements` blob | 220 | its `sha256` **is** CodeDirectory special slot −2 | The auditor can verify that the **recorded** digest equals the digest bound into the retained `CodeDirectory`. The elided bytes are gone: the auditor **cannot** recompute the digest from the object and **cannot** read the designated-requirement expression. |
| `CMS-Signature` blob | 4,792 | an exact digest recorded in the seal; the CMS signs the `CodeDirectory`, not vice versa, so it is not self-anchorable | The auditor can compare the **recorded** digest only. Later semantic inspection of the CMS blob — including the certificate chain, the leaf common name, and any email address — is **unavailable by design**. |

**A retained digest of an elided object is evidence of the digest recorded at seal time.** It is **not**
evidence that a later auditor can reconstruct or semantically inspect the elided bytes. That sentence is
normative and forbids the opposite claim; the retained projection's **members and recorded evidence values**
divide into exactly two re-verifiability classes, and those two classes are total over **that** subject.
They are **not** a classification of the seven CodeDirectory special-slot positions: the unbound all-zero
entries −4 and −6 (§8.3) are neither a retained object nor a recorded evidence digest, so they lie outside
this partition, while their all-zero **state** is itself re-derivable from the retained `CodeDirectory`.
**The special-slot disposition is exhaustive over all seven positions and is stated once, in §8.3.**

| Class | Members | Meaning |
|---|---|---|
| `INDEPENDENTLY_RE_VERIFIABLE_FROM_RETAINED_BYTES` | the CodeDirectory identity `sha256(CodeDirectory)`; the 16 code slots recomputed against the retained code region; special slots −1, −3, −5, −7 recomputed against retained members, plus the all-zero unbound-slot state of −4 and −6 read back from the retained `CodeDirectory`; every retained member digest; `parsed(S8) == parsed(EMBEDDED_ENTITLEMENT_PAYLOAD)`; the **retained exact `S8` bytes** and their `sha256`; the bundle identifier and the team identifier, both re-read from the retained `CodeDirectory`; B1, re-evaluated as a digest over the **retained exact `S8` bytes**; and the N4a `renderer_input_sha256` / `renderer_input_octets` commitment recomputed against exact `S1` in parent `S7`, plus the N4a `signer_entitlements_sha256` / `signer_entitlements_octets` commitment recomputed against exact `S2` in parent `S7` | Pure arithmetic over retained bytes and retained contemporaneous commitments. **No `codesign` re-execution and no certificate are required.** |
| `RETAINED_SEAL_TIME_MEASUREMENT_ONLY` | the two recorded elided-member digests of §12.4 — the `Requirements` blob digest, which **is** CodeDirectory special slot −2, and the `CMS-Signature` blob digest — these being the entire membership of `MEASUREMENT_ONLY_DIGEST_KEYS` (§9.5); the `CMS-Signature` elided bytes themselves; and the CMS `signingTime` and the certificate chain, neither of which is recorded as a digest value and both of which are therefore outside `P20`'s domain | Recorded at seal time and re-checkable **as recorded values** only. Reconstructing the underlying bytes, or inspecting them semantically, is impossible from the retained projection. **No `P20` obligation is created for the CMS `signingTime` or the certificate chain**, because neither is a recorded digest. |

**N4a evidentiary limit.** A later auditor may read the retained commitment from `S9`, read exact `S1` or
`S2` from parent `S7`, recompute SHA-256 and octet count, and compare those results to the primitive. That
is an independent re-evaluation of the binding against durable contemporaneous verifier evidence; it is
**not** a physical re-observation of the historical N4a event and must never be described as one. The two
N4a SHA-256 commitments therefore belong to the retained-preimage class above and **not** to
`MEASUREMENT_ONLY_DIGEST_KEYS`.

**The phrase "re-derivation of `S8` from the retained payload" is not used in this revision**, because it
would describe the optional transformation of §8.4 rather than the retained exact bytes. What is
re-verifiable is the **retained `S8`**; what is optional is the transformation.

---

## 9. Anchor, sign boundary, result order, package rule, references

### 9.1 Pre-build anchor `S7`

`S7` is **one commit** whose parent is `S0`'s commit, adding **exactly** the four paths `{S1, S2, S3, S4}`.
The anchor set is the **normative verifier constant** `{S1, S2, S3, S4}` — not "the set of paths the commit
happens to add" — and the mechanical check is bidirectional. No manifest lives inside that set, and no
member of it hashes itself. `S7`'s SHA is recorded **forward only**: its lawful in-graph home is `S10`
(rank 3 < 8) and the tracked run ledger, and it is also the package-parent rule. Immediately after creating
`S7`, every anchored path is re-read from the commit object and compared to the working tree; failure is
`PREBUILD_ANCHOR_NOT_FROZEN`.

### 9.2 Sign boundary

Build and sign operate **only** from a scratch build root, into the verifier-constructed sealed
destination. The bytes the signer consumes must equal `S2` byte-for-byte, and the render must have consumed
the frozen `S1` only — never a freshly re-run discovery. **N4a contemporaneously measures the exact
immutable `S1` and `S2` handoff subjects that it passes onward; N4b retains those commitments in
`S9.identity.json.n4a_boundary_primitive` before `B` exists.**

After build/sign, `N5` may re-read **all** anchored inputs from the commit object for mutation and
integrity checks. That later read is **not** retrospective observation of which bytes crossed the
historical N4a handoff. Later event-binding verification instead reads the contemporaneous commitment from
`S9`, reads the corresponding exact preimage from parent `S7`, recomputes SHA-256 and octet count, and
compares them. Final-output equality by itself is **not** proof of historical handoff identity.
**No pre-build artifact is rewritten.** The truth conditions of `P3a`, `P3b`, and `P4` are unchanged
by this evidence-source clarification.

### 9.3 Result order

The execution order inside the result boundary is `measurement (S8) ≺ S11 ≺ S12 ≺ S10 ≺ S13`. No result
artifact may name a later-ranked value (`I-7`), and `P16` enforces the governed result-order instances. `S10` is self-excluding and excludes `S13`'s commit SHA;
that SHA does not exist at `N6c`, so the rule is enforced structurally by `S10`'s field list and
mechanically by `P16`.

### 9.4 Reference classes and resolution arms (`P19`)

No class may be resolved by pretending it is another. **Every reference declares its class tag**, and an
untagged reference fails `P19`.

| Class | Denotes | Resolution mechanism |
|---|---|---|
| `PATH_REFERENCE` | a repository path expected in a commit's tree | `git cat-file -e <commit>:<path>`, then blob comparison |
| `FILE_BLOB_REFERENCE` | a blob identity independent of any path | `git hash-object` on the artifact, compared to the recorded blob id |
| `COMMIT_OBJECT_REFERENCE` | a commit identity (e.g. `S0`, `S7`, `S9`), or the tree-object identity of such a commit (e.g. commit `B`'s tree SHA) | `git cat-file -e <sha>^{commit}` — or, for a tree identity, `git cat-file -e <sha>^{tree}` — plus reachability from a durable ref. **A commit or tree SHA is never resolved by `git ls-files`; it is not a file.** |
| `AUTHORITY_DESIGN_RECORD_REFERENCE` | the current convergence design record of §2.2, at the §7.2 authority path | resolve the full tuple of §7.2: `(authority_ref, repository_path, blob_id, commit_id, strict_ancestry, decision_record_id)`; read the immutable authority-record bytes at `commit_id:repository_path`; require their blob identity to equal `blob_id`; and, when P17 supplies the recorded byte digest, require `sha256(exact authority-record bytes)` to equal that digest |

`P19` resolves every declared reference to exactly one of four arms: **(a)** a path present in `S13`'s
tree; **(b)** a tracked repository path that already existed at `S7`, with `git hash-object` compared to
the tree's blob id rather than to a path string; **(c)** a commit-object identity, and the tree-object
identity of such a commit, resolved from the object database and reachable from a durable ref; **(d)** the
authority design-record reference resolving by the full tuple of §7.2 **including the immutable
record bytes and, where P17 records it, the digest of those exact bytes**. This specification deliberately does
**not** assert a universal "everything must exist in `S13`" rule, because the design record is
intentionally external to the generation. No reference may
resolve to an untracked path, to scratch, or to an unresolvable authority value.

### 9.5 Retention rule (`P20`)

**Two retention modes, exactly one assignment per recorded value.** **`P20` applies to RECORDED EVIDENCE
VALUES.** Every recorded evidence value — every digest, and every commit, tree or blob identity — recorded
in **this generation's own artifacts** (`S8`, `S9`, `S11`, `S12`, `S10`) is assigned by the **verifier** to
exactly one applicable mode below, and `P20` holds only if the assigned mode is satisfied. No artifact
field, label, flag or narrative selects, proposes or exempts a mode: the assignment is a total function of
the recorded value, the sealed superblob structure and the closed set declared below. A value satisfying
neither mode fails `EVIDENCE_NOT_RETAINED`.

**An all-zero unbound special-slot entry is recorded slot state, not a recorded evidence value.** In the
supported seal schema the two unbound special slots −4 and −6 are **required** to be all-zero and bind no
referenced object (§8.3). Their all-zero entry is recorded as structural slot **state** — not as a digest
of an evidence object and not as a pre-image identity — so it is **outside `P20`'s domain** and is neither
Mode A nor Mode B. This keeps the two-mode partition **total over recorded evidence values** without
inventing a third retention mode; the retained bytes at those two positions remain governed by `P12`.

**Mode A — `RETAINED_OBJECT` (attempted first for every value).** The referenced object/pre-image resolves
to a retained home by arm (a), (b), (c) or (d) of §9.4 under that object's own declared reference class.
`COMMIT_OBJECT_REFERENCE` values are exempt from path resolution by construction — they resolve under arm
(c). The ephemeral scratch directory, the build-products directory and the sealed destination are **never**
an acceptable home for retained evidence: the destination holds the transient build output, and the durable
home of the governed projection is commit `B`'s tree, inherited by `S13`.

**The authority design record and N4a boundary commitments use ordinary Mode A; no new mode or reference
class exists.** The immutable current convergence design-record bytes are a retained repository authority
object resolved by existing arm (d). The P17 digest recorded in S10/S11 is therefore ordinary Mode-A
`RETAINED_OBJECT` evidence: arm (d) resolves the exact authority-record bytes and the verifier recomputes
and compares their SHA-256. There is no exemption and no mode-less authority-record value.

**N4a boundary commitments use ordinary Mode A.**
`renderer_input_sha256` is Mode-A retained-object evidence because its exact `S1` preimage is retained
in parent `S7`. `signer_entitlements_sha256` is Mode-A retained-object evidence because its exact
`S2` preimage is retained in parent `S7`. A later verifier reads the commitment from `S9`, resolves
the already-declared retained `S1` or `S2` bytes in `S7`, recomputes SHA-256 and octet count, and
compares the result. Neither digest is Mode B, neither is an orphan digest, and neither creates a new
`P19` reference class. The primitive `format` field and the two octet-count fields are ordinary
retained `S9` structured scalar fields; no digest-preimage or reference-class semantics are invented for
those scalar metadata fields.

**Mode B — `RETAINED_SEAL_TIME_MEASUREMENT_ONLY` (the closed exception).** The underlying elided bytes are
**intentionally not retained** and must not be required to resolve. A recorded digest is in mode B only if
**all three** conditions hold:

1. **Closed membership.** Its recorded key is a member of the closed, verifier-derived, **exhaustive** set
   `MEASUREMENT_ONLY_DIGEST_KEYS`, whose entire declared membership is exactly two members:
   `requirements_blob_sha256` — the elided `Requirements` blob digest, bound as CodeDirectory special slot
   −2 — and `cms_signature_blob_sha256` — the elided `CMS-Signature` blob digest. That constant is the sole
   authority for its own membership, and it is **not** a field of any artifact.
   **No artifact of this design carries a retention-mode, class or exemption field**, because `P20`'s mode
   assignment is **derived by the verifier** and is **never producer-selected**. The instrument that tests
   this schema-semantics prohibition is the `DOCUMENT_CHECK` `V-18` (§15), whose retention-mode selector
   class covers exactly this rule. The `I-12` and `V-12` instruments retain their own field-consumer
   purposes and are **not** relied on for it: a `retention_mode`-style field consumed by `P20` would
   satisfy `I-12` and would not contradict `V-12`, so neither of them proves this property, and this
   specification claims no such proof from them.
   The CMS `signingTime` and the certificate chain are **not** members: neither is recorded as a digest
   value in this generation's own artifacts, so neither is inside `P20`'s domain at all.
2. **Lawful elision.** `P12` holds for the corresponding superblob member: the member is
   elided-with-digest and the recorded digest equals its slot or declared derived binding (§8.7). A digest
   that is not the lawful elision digest of a superblob member is never admissible in mode B.
3. **Proven-absent pre-image.** The verifier demonstrates that no path in `S13`'s tree and no tracked
   repository path hashes to the recorded digest. If such a pre-image exists, the value resolves under mode
   A and mode B is **refused**; the two modes are therefore mutually exclusive by construction, and an
   ordinary retained-object digest cannot escape pre-image resolution by being labelled measurement-only.

What mode B retains is the **measurement record**, not the object. The measured subject, the measurement
class, the digest algorithm, the digest value, the reason the pre-image is intentionally elided and the
seal-subject identity are all recorded explicitly in the seal's `identity.json`, a member of commit `B`'s
tree inherited by `S13`; that record resolves by arm (a) and survives into `S13` via `S9`. The retained
measurement record is evidence of **what was measured at seal time**. It is **not** evidence that a later
auditor can recompute the digest. Mode B is a **measurement-record resolution**; wherever `P20`'s result is
recorded it is recorded as such, it is never reported as retained-object resolution, and the two are never
conflated.

**Git object identities.** `S10` records commit `B`'s commit SHA, commit `B`'s tree SHA and every member
blob id (`P5b`, §8.6). These are object-database identities, recorded under `P5b` and not declared as §9.4
references, so `P19`'s class-tag rule does not apply to them and no fifth reference class exists. Each
resolves by its own object type: a commit identity, and the tree identity of such a commit, as a
`COMMIT_OBJECT_REFERENCE` under arm (c); and a member blob identity through the projection path that
carries it, under arm (a) (§9.6). A tree identity is never resolved by pretending it is a path, a blob or a
commit.

**Authority-record Mode-A rule.** The `AUTHORITY_DESIGN_RECORD_REFERENCE` and the P17 digest of the
current successor design-record bytes are inside P20's total partition and use Mode A. Existing arm (d)
resolves the immutable authority-record preimage and its recorded byte digest. Neither value is exempt
from pre-image resolution; neither creates a third mode or fifth reference class.

### 9.6 Evidence package `S13`

`S13` is a pure-addition descendant with `parent(S9) = S7` and `parent(S13) = S9`. Mechanically,
`git diff --diff-filter=MDRT --name-only S7 S13` is **empty**, and so are `S7..S9` and `S9..S13`; every
path in `S7`'s tree and in `S9`'s tree exists in `S13`'s tree with an identical blob. No modification,
deletion, rename or type-change of a pre-build or sealed path is allowed at either hop. **Package
membership is declared, not implied:** `S8`, `S11`, `S12` and `S10` are committed into `S13`'s tree as new
paths, so §9.5 arm (a) can retain them; `S10` is created last among them and its tree entry therefore
post-dates the other three in execution order while remaining additive. `S13`'s own commit SHA is recorded
forward only, in the tracked run ledger — a commit cannot carry its own SHA.

### 9.7 Entitlement allowlist — declared constants

Two closed constants are declared. Their authority is the governing C² specification rev-6 and the
entitlement renderer it declares `MUST NOT CHANGE` (`scripts/stage-b-render-entitlements.py`); they are
**not** inferred from the measured bundle.

```
PERMITTED_ENTITLEMENT_KEYS = {
  "com.apple.security.app-sandbox",
  "com.apple.security.temporary-exception.files.absolute-path.read-only",
  "com.apple.security.temporary-exception.files.absolute-path.read-write",
}
PROHIBITED_ENTITLEMENT_KEYS = {          # must be absent or false
  "com.apple.security.network.client",
  "com.apple.security.network.server",
  "com.apple.security.temporary-exception.network.client",
  "com.apple.security.temporary-exception.network.server",
}
```

`MEASURED`: the unchanged renderer emits exactly the three permitted keys and no other, and the sealed
entitlement payload's parsed key set is exactly that set. The four prohibited keys are the closed
"documented network exception" set of the approved platform contract — C² rev-6 §7.1 items 3 and 4, and
its implementation in `src/gate0/feasibility/macos_stage_b_verdict.py`
(`DOCUMENTED_NETWORK_EXCEPTION_ENTITLEMENT_KEYS`, `PROHIBITED_NETWORK_ENTITLEMENT_KEYS`); C² §15.3's `N20`
row makes their presence a security failure. C² rev-6 §28 requires a byte-identical rendered entitlement
policy and forbids outgoing/incoming network entitlement widening. `P10` is unconditional and evaluated on
every generation. On `OD-1(a)` B1 remains the byte-exact anti-widening predicate and `P10` adds a
key-closure control; **neither substitutes for the other**, and a passing `P10` never weakens B1. The
permit set must **never** be defined from `S2`, `S8`, or the measured bundle.

---

## 10. B1, the design record, and the runtime-policy boundary

### 10.1 The future Generation-B runtime policy decision is separate

Under `CANONICAL_CONTRACTS.md` §5 a **policy decision** is a runtime-scoped artifact: policy decision id,
authority, decision time, expiry, named source revisions and occurrence contexts, sensitivity/consent
state, purpose, allowed artifact types, processing boundary, approval reference, retention rule, egress
manifest digest and limits, and `decision ∈ {ALLOW, DENY, EXPIRED, REVOKED}`. **This specification does
not create, imply, or pre-empt that artifact.** It remains a separate **pre-execution** obligation of the
future Generation-B turn, and no field in this design may be consumed as one. The durable **design**
record of §2.2 is a design-authority record, not a policy decision, and claims no `ALLOW`.

### 10.2 B1 model and the shape-versus-provenance limit

`B1` is the byte-exact equality of `sha256(S8_VERIFIER_EXTRACTION_BYTES)` with
`c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`. The constant is **normative
authority**: no artifact field supplies, overrides or parameterizes the expected value, and no producer
action can disable it. `B1` is evaluated on the **verifier-derived** extraction, never on a
producer-authored declaration. Generation-local reproducibility (`bytes(re-render) == S2`) is **necessary
but strictly weaker** than B1 and has no substitution relation to it.

That the post-build artifacts are separate objects from the pre-build set is a **shape** property carrying
**no** provenance guarantee. Only `P5a`, `P6`, `P12` and `P19` together make `S8` and the seal trustworthy.
This must never be paraphrased as "because they are separate, they are sound".

### 10.3 The supported owner-binding claim

The supported owner-binding claim for the design record is exactly **`DURABLY_RECORDED_DESIGN_DECISION` +
`REPOSITORY_RESOLVABLE`**. **`TAMPER_PROOF_OWNER_SIGNATURE` and `CRYPTOGRAPHIC_OWNER_ATTESTATION` are not
made and must never be made**, because the repository cannot cryptographically attest an owner act.
`MEASURED`: `commit.gpgsign=true` is configured while recent commits are unsigned,
`gpg.ssh.allowedSignersFile` is unconfigured, and commit identity does not separate the actors.

### 10.4 Recording of the design record

The design record's `decision_record_id`, resolved repository blob identity, and P17 byte digest
`sha256(exact authority-record bytes)` are recorded/resolved without conflation: `S10` and `S11` record the
`decision_record_id` and P17 byte digest, while P19 arm (d) resolves the exact bytes and their repository
blob identity (`P17`, §9.4–§9.5). The record is recorded **per generation and independently**: every
generation records (i) the `decision_record_id`, (ii) `sha256(exact authority-record bytes)` as the P17
Mode-A digest, and (iii) the current generation's own
provenance acknowledgement that its authority tuple was derived from that record at `N1` via the
`AUTHORITY_DESIGN_RECORD_REFERENCE` tuple of §7.2. There is **no first-consuming-generation semantics**,
no keyed one-shot consumption, **no digest of any other generation's `S10`**, and no requirement to resolve
another generation's `S10`. Each generation does this for itself; no generation's record is keyed to,
exhausted by, or conditional on another generation's. `MEASURED` at this base: no generation has ever run,
so every future generation records its own values independently.

The design record remains **`DURABLY_RECORDED_DESIGN_DECISION` + `REPOSITORY_RESOLVABLE`** and remains
**non-runtime-authority**: it is a provenance record, not an execution authority, and no field of it may be
consumed as a runtime `ALLOW` (design record §2.2; §10.1). A later generation resolves the same
`decision_record_id` and proceeds under `OD-1(a)` regardless: **record-honesty, never a branch selector**,
because there is no branch. The failure code is `AUTHORITY_CONSUMPTION_NOT_RECORDED`, and it fails closed
on the **record**, never on B1.

**Why the removed cross-generation digest is not a gap.** Requiring a later generation to record the digest
of an earlier generation's `S10` would be a value `P20` could not lawfully require: §9.4's arms resolve
against this generation's own `S13` tree (arm a), paths that already existed at this generation's `S7`
(arm b), the object database (arm c) and the design record (arm d) alone. A prior generation's artifact
would be reachable, if at all, only by the arm-(b) coincidence that its package commit happens to be an
ancestor of this generation's `S7` — a condition this specification does not state and does not impose, and
one that is false whenever the prior package is not merged. Requiring it would make `P20` fail closed on an
honest later generation; it is therefore removed rather than repaired.

### 10.5 What must never be said

Until §14.2 lands and verifies, any description of Generation B must say **"not V1-protected, not
allowlist-protected"**. Producer-authored truth must never substitute for verifier-derived truth. The
sentences "the exact signed bundle is retained", "no team identifier is retained anywhere", "the
superblob ends exactly at EOF", "the retained index carries each blob's length", "because they are
separate, they are sound", "the signature protects the bundle", "B1 may be parameterized by a
generation-scoped ruling", and "the `I-12` or `V-12` instruments prove the no-producer-selected-retention
rule" are all **false about this design** and must never be written.

---

## 11. Byte discipline

| Relation | Lawful form | Forbidden substitution |
|---|---|---|
| Scratch signing bytes vs frozen render | **byte-exact**: `bytes(scratch) == S2` | parsed equality |
| Anchored path vs commit object | **byte-exact**: `sha256(worktree) == sha256(git cat-file -p S7:p)` | parsed equality |
| B1 baseline | **byte-exact** on the **retained** `S8_VERIFIER_EXTRACTION_BYTES` | any structural or key-set equivalence |
| Sealed extraction vs embedded payload | **parsed equality** only: `parsed(S8) == parsed(EMBEDDED_ENTITLEMENT_PAYLOAD)` | raw-byte equality across the serialization boundary |
| Retained member vs commit object | **byte-exact**: re-read from `B`'s tree | reading the mutable destination |
| Generation-local reproducibility | `bytes(re-render) == S2` — necessary, strictly weaker than B1 | presenting it as a satisfier of B1 |
| Payload-to-`S8` transformation | **optional extra evidence**; `MATCHED` on one fixture only | presenting it as a B1 satisfier, an `N8` requirement, or a re-measurement requirement |

---

## 12. Privacy and retention

### 12.1 Admission rule (`I-11`)

A field may enter tracked evidence **only if** it is (1) consumed by a named governing predicate; (2)
consumed by the renderer, build or sign boundary; (3) required to reproduce a governed output; **or** (4)
required for provenance under frozen authority. Anything else is excluded, whatever a capture tool
happened to emit.

### 12.2 `S1` — the closed render-input field set

`S1` contains **only** the renderer-effective values, canonically represented: the **eight named read
roots** the renderer reads — `roots.worktree`, `roots.worktree_src`, `roots.python`, `roots.python_runtime`,
`roots.model`, `roots.synthetic`, `roots.ffmpeg`, `roots.ffprobe` — resolved exactly as the renderer
resolves them and in the renderer's own order; the two dependency-root lists the renderer reads
(`tool_dependency_roots`, `python_dependency_roots`), in consumed order with each entry resolved
identically; and the **effective write root** (`roots.output`), i.e. the renderer's own resolved output
root. `S3` records the declared root and its provenance token, and `OUTPUT_ROOT_AMBIGUOUS` fails closed when
they disagree. **That is the complete set of discovery-document keys the renderer consumes — three groups
and nothing else**, matching `scripts/stage-b-render-entitlements.py`'s consumed keys exactly. In particular
`S1` carries **no** digest, copy or fingerprint of raw discovery bytes. Canonical representation: UTF-8, no
BOM, keys sorted lexicographically, no insignificant whitespace, one trailing newline.

**`VERIFIER_MATERIALIZED_CANONICAL_ROOT_V1` is the single path contract.** For a Generation-B-capable
execution the verifier constructs exactly
`/private/tmp/vip-gate0/<generation_identity>/root`, using the verifier-derived generation identity, and
materializes the renderer-visible execution layout beneath it before S1 is frozen. Every path-valued S1
entry — all named read roots, every dependency-root-list member and `roots.output` — is an absolute path
that is a descendant of that exact generation root. The renderer actually consumes those canonical
absolute paths. Producer/caller-selected aliases are inadmissible, and symlinks or other indirections that
resolve outside the generation root are inadmissible. Scratch/staging is not made authoritative or durable
by this rule; it only provides the non-personal execution layout. A generation whose renderer-effective S1
contains a concrete local username/home prefix, an outside-root path, or an outside-root indirection fails
closed under P25 **before tracked generation evidence is committed**. There is no post-hoc redaction.

**Every path value in `S1` is stored already resolved to an absolute path.** The renderer normalises each
consumed path through `pathlib.Path.expanduser()` before use, so a `~`-bearing or otherwise unresolved value
would make the renderer's result depend on the ambient `HOME` value. This specification removes that
dependence by construction: `S1` is the renderer-effective set, an unresolved value is not admitted, and for
an already-absolute path `expanduser()` is the identity. No path value with a `~` prefix or a variable token
is canonical in `S1`, and `P3a` fails closed on a render input that is not the frozen `S1`. Because `S1`
carries the effective write root and only resolved absolute path values, the renderer's **document** input is
fully frozen, and `S2` depends on `S1` alone (`TABLE-EDGES` row 1) — which is why `S2` has no dependency on
`S3`.

### 12.3 Raw host discovery — including the tracked ledger

Raw host discovery output is **NOT** a tracked Generation-B evidence artifact and is **NOT** required as
byte-exact package content. **No raw-discovery bytes, digest, fingerprint, or personal field may appear in
ANY tracked artifact, including the tracked run ledger.** A diagnostic raw-discovery hash, if computed,
remains **local and untracked**; it is never copied into the ledger and is never a package reference. The
generation's renderer **MUST** consume the frozen `S1` directly and must not re-run discovery as its render
input. The historical privacy finding is recorded **by reference**; **no personal value is transcribed into
this specification or into any remediation-lane memo.** `P25` enforces this over the generation's tracked
artifacts (`TABLE-PREDICATES`).

### 12.4 Signing identity in tracked evidence

A signing identity participates in exactly one governed check (`P11`) and is admitted only in a
privacy-minimal derived form.

| Field class | Retention |
|---|---|
| bundle identifier | retained in `S4` (non-personal, pre-build declared; consumed by `P11`) |
| `SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY` | retained in the seal's `identity.json` (consumed by `P5a`, `P11`); it is post-build and must not appear in `S4` |
| Requirements blob digest (special slot −2) and CMS blob digest | retained in the seal's `identity.json` as a **digest**, each under its own name (consumed by `P12`); post-build, never in `S4` |
| human-readable certificate common name | **NOT RETAINED** — in any artifact, in any generation, for any reason |
| email address | **NOT RETAINED** |
| personal name | **NOT RETAINED** |
| designated-requirement expression | **NOT RETAINED** — only its CodeDirectory slot digest |
| certificate-subject digest as a proxy for that expression | **NOT RETAINED** — the digest of the elided blob is recorded under its own name and never described as a subject digest; the CMS digest is also **not** signing-time stable and must not be used as a stable identity term |
| team identifier as a **declared, textual or convenience** field | **NOT RETAINED** — no standalone team-identifier field, and no declared or textual team-identifier value in any tracked artifact. This row states the **declared/textual/convenience** rule only; the **structural residual** is stated once, in the paragraph immediately below, and is **not** negated here |

**THE NORMATIVE PRIVACY RULE — stated once, here, and referenced elsewhere (`MEASURED`).** The team
identifier **is structurally embedded** inside the retained `CodeDirectory` blob: the 10-character value at
`teamOffset`, byte-equal to the value `codesign` reports. The `CodeDirectory` **is** the identity
pre-image, so it **cannot be elided**, and a team identifier inside it **cannot be erased** without
destroying the identity the whole architecture rests on. The privacy rule is therefore **minimization, not
fictional byte erasure**: what is prohibited is every **standalone, declared, textual or convenience**
team-identifier field; what is **disclosed as an unavoidable structural residual** is any team-identifier
byte structurally contained in the retained `CodeDirectory`. **This specification does not claim, and no
artifact of this design may claim, that the retained projection "carries no team identifier": that claim is
false and must never be written.** Every other statement of the signing-identity privacy rule in this
document, in the ledger and in the closeout is a **reference to this paragraph**, not a second statement of
it.

What this specification claims, and what `P13` enforces within its stated domain, is narrower and true.
**The normative privacy rule is stated once, in the paragraph above**; this list enumerates the classes
that rule prohibits and adds no second rule of its own:

1. there is **no separate human-readable or personal signing-identity record**;
2. there is **no certificate common name**;
3. there is **no email address**;
4. there is **no personal name**;
5. there is **no designated-requirement expression**;
6. there is **no redundant standalone team-identifier field** merely for convenience;
7. the team identifier is **not duplicated** into `identity.json`;
8. `P13`'s scan domain is the **declared and textual projection members plus the elided members' recorded
   names** — **not** the opaque `CodeDirectory` byte blob, which is precisely where the structural
   embedding lives.

The net-new-exposure argument is unaffected by that rule: the team identifier was already inside the signed
executable's signature in every historical artifact of this pipeline, and the projection introduces no new
occurrence of it.

`P13` evaluates the projection for the forbidden classes above, within that stated domain. `MEASURED`: the
repository's implemented secret scan matches credential patterns only and has **no** email or personal-name
pattern, so a leak of the personal-value class would be invisible to the existing audit; that is recorded
as a forward-compliance obligation, not a solved problem. **C² tension, resolved explicitly.** C² rev-6 §28
requires the designated-requirement *form* to be preserved across a bounded re-sign. This revision honours
that at the **code-signing layer** — the CodeDirectory special slot −2 binds the same Requirements blob, so
a byte-identical rendered entitlement policy and an unchanged designated-requirement binding both hold —
while **not** retaining the human-readable expression in tracked evidence. What is absent is only the
human-readable rendering, which no predicate needs.

**Structural vocabulary proof (`MB-7`).** The `GENERATION_SCOPED_ONLY` property is proved
**structurally**, never by a literal `grep`:

1. **Schema/domain inspection.** No declared field of §7.2, §7.3, §7.4, §9.7 or §12 has a `scope` field or
   a `STANDING` member; the closed vocabularies of this revision contain no such token, and there is no
   `scope` union in which one could live.
2. **Predicate inspection.** No predicate of §5.2 reads a `scope` value, a `STANDING` token, or a branch
   token; `P1` and `P2` compare only the §7.2 terms against verifier-derived values.
3. **Branch inspection.** This revision declares no branch selector, no ruling artifact, no supersession
   delta and no resolver; `I-6` states the property as an invariant, so there is no execution arm that
   could handle `STANDING`.

Occurrences of the token in historical or discussion prose are **irrelevant** to the property and are not
evidence about it. The revision-2 instrument — a literal `grep` whose declared result was 0 hits while its
own commit contained 14 — is **deleted**, and no replacement literal `grep` is used.

### 12.5 Honest statement of what is not retained

Raw discovery bytes, the Requirements blob, the CMS blob and its certificate chain, and the human-readable
signing identity are **not retained**, and later semantic inspection of those objects is **unavailable by
design**. Of that list only two have a retained digest form, and they are the **only** members of
`MEASUREMENT_ONLY_DIGEST_KEYS` (§9.5): the elided `Requirements` blob digest and the elided `CMS-Signature`
blob digest are retained seal-time measurements (§8.7), not reconstruction inputs. Raw discovery bytes,
the certificate chain and the human-readable signing identity are retained **neither as bytes nor in any
digest form**. The team identifier is **not** in that list: the normative privacy rule of §12.4 states its
structural residual once and governs here.

### 12.6 Scope of this privacy guarantee, and the historical residual (`MB-13`)

**The guarantee is a minimization guarantee, not a claim of byte erasure.** **Its scope is stated exactly
once, in this sentence:** the Generation-B evidence package and seal (`S13`, `S9`); this specification and
the C² rev-6 contract it defers to; the design-ruling record of §2.2 and the formal state surface; and the
operational run artifacts authored by this turn and by later turns, **including the tracked run ledger**.
No other sentence in this document states, narrows or widens that scope; every later scope reference points
back to this sentence. Within those surfaces the retained projection is the closed set of bytes and digests
required by a named predicate: no human-readable certificate common name,
email address, personal name, or designated-requirement expression is retained in any declared, textual or
structured field; no standalone team-identifier field is retained for convenience; and the two
personal-data-bearing signature components — the `Requirements` blob and the `CMS-Signature` blob — are
elided with digests retained only as seal-time measurements, so later semantic inspection of those objects
is unavailable by design. **The guarantee does not assert the absence of the team identifier from the
projection.** The single normative statement of that rule, and of the structural residual it discloses, is
§12.4; it is referenced here and not restated.

**The scope of this guarantee is the single statement made above; it is not restated here.**
**Historical review and audit documents are preserved evidence and are not silently rewritten.** Any
personal-value or local-user-path appearance inside a historical review/audit memo is recorded as
**`HISTORICAL_AUDIT_PRIVACY_RESIDUAL`**: disclosed, scoped out of the guarantee, and **not** repaired by
history rewriting.

**Forward rule, binding from the remediation turn onward:** new and modified tracked documents use
`<repo-root>` and `<user-home>` placeholders; no concrete local username, home-directory prefix, or
personal signing value is transcribed into any new tracked document. Every new or modified file of the
remediation turn is mechanically scanned for the local-user-path class **before** the candidate is
committed, and the scan result is recorded in the remediation run evidence. For future governed generation
artifacts, §12.2 is stronger: exact S1 path bytes are never redacted after use; instead the verifier makes
them non-personal by construction under `VERIFIER_MATERIALIZED_CANONICAL_ROOT_V1`, and P25 rejects a
concrete personal home prefix, outside-root path or producer/caller alias before tracked generation
evidence is committed.

**Why this closes the blocker.** `MB-13` is closed by **truthful scope**, **no new recurrence**, and
**durable residual disclosure** — not by rewriting history. The revision-2 finding was that the run's own
artifacts contained the class while the disclosure named only historical occurrences. This revision states
the scope correctly, admits no new occurrence, and records the existing ones in the run ledger.

---

## 13. Failure model

### 13.1 Failure vocabulary (`TABLE-CODES`) — one semantic condition per row

The **authority of this vocabulary is this table**. Its declared count in §3.3 is a derived echo, checked
by `V-11`, which counts its rows.

| Code | One semantic condition | Evaluated at | Reachable because | Resulting branch |
|---|---|---|---|---|
| `AUTHORITY_ECHO_MISMATCH` | an echoed authority value in `S3` differs from the verifier-derived value of §7.2 | `N1`, `N5` | a producer echo may disagree | fail closed |
| `AUTHORITY_CONSUMPTION_NOT_RECORDED` | `S10`/`S11` do not record the design record's `decision_record_id`, the P17 `sha256(exact authority-record bytes)` Mode-A digest resolved through arm (d), or this generation's own provenance acknowledgement of its `N1` authority derivation | `N1` pre-check, `N6c` | a recording step may be omitted | fail closed on the record; B1 unaffected |
| `GENERATION_IDENTITY_COLLISION` | the verifier-derived generation identity is reused by a committed generation | `N2` | an identity may be reused | fail closed |
| `RENDER_INPUT_NOT_FROZEN` | the render input is not the frozen `S1` | `N2`, `N4a`, `N5` | discovery may be re-run | fail closed |
| `OUTPUT_ROOT_AMBIGUOUS` | the effective write root has no unique recorded source, or disagrees with `S3` | `N2` | two sources may disagree | fail closed |
| `PREBUILD_ANCHOR_NOT_FROZEN` | `S7` was not created as specified, or an anchored digest read from it disagrees | `N3` | the commit may be absent or wrong | fail closed |
| `FROZEN_EVIDENCE_MUTATED_BY_BUILD` | an anchored path differs from its bytes in `S7` | `N5` | a build may write a tracked path | fail closed |
| `ANCHOR_DIGEST_NOT_RECORDED` | `S11` does not record each anchored input's digest | `N6a` | a recording step may be omitted | fail closed |
| `BUILD_OUTPUT_SEAL_NOT_FROZEN` | commit `B` was not created as specified, or a projection member re-read from it disagrees | `N4b` | the seal may be absent or divergent | fail closed |
| `SEAL_IDENTITY_HOME_INCOMPLETE` | `S10` omits `B`'s commit SHA, `B`'s tree SHA or a member blob id, or a member of `B`'s own tree carries `B`'s own SHA or tree SHA | `N6c` | a recording step may be omitted, or a self-reference may be attempted | fail closed |
| `SIGNING_ENTITLEMENTS_NOT_FROZEN` | the scratch signing bytes differ from `S2` | `N4a`, `N5` | a swapped render is constructible | fail closed |
| `SIGNING_IDENTITY_DRIFT` | the derived signing-identity values differ from the verifier's re-read of `B` | `N4a`, `N5` | a substituted identity is constructible | fail closed |
| `SIGNED_BYTES_NOT_VERIFIER_DERIVED` | N5 operational `codesign` extraction was not taken from this generation's verifier-owned transient sealed signed application, or a caller/producer/alternate path selected the subject | `N5` | a swapped or caller-selected bundle is constructible | fail closed |
| `ENTITLEMENT_ALLOWLIST_VIOLATION` | a key in the extraction is outside `PERMITTED_ENTITLEMENT_KEYS`, or a `PROHIBITED_ENTITLEMENT_KEYS` key is present | `N5` | a widened entitlement set is constructible | fail closed |
| `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` | B1's byte-exact equality fails on the retained `S8` bytes | `N5` | a changed entitlement policy is constructible | fail closed |
| `S8_NOT_RETAINED_EXACTLY` | the exact `S8` bytes are not retained in `S13`'s tree, or `parsed(S8)` differs from `parsed(EMBEDDED_ENTITLEMENT_PAYLOAD)` | `N7` | a lossy or parsed-only retention is constructible | fail closed |
| `BASELINE_ANCHOR_NOT_APPLIED` | `S11` records no applied B1 result | `N6a` | a recording omission is constructible | fail closed |
| `SEAL_PROJECTION_ELISION_INVALID` | a superblob member is neither retained nor elided-with-digest; or an elided member's digest does not equal its slot or derived binding; or, in the supported seal schema (`nSpecialSlots = 7`), an unbound special slot −4 or −6 is non-zero rather than the required all-zero entry | `N4b`, `N5` | a miscounted or mislabelled projection is constructible, and a non-zero unbound slot is constructible | fail closed |
| `SEAL_PROJECTION_PRIVACY_VIOLATION` | a retained projection member contains a forbidden personal-data field class | `N4b`, `N5` | a projection may include a personal value | fail closed |
| `RENDER_NOT_BYTE_REPRODUCIBLE` | a re-render from `S1` is not byte-identical to `S2` | `N6b` | a non-deterministic renderer is constructible | fail closed |
| `REPRODUCIBILITY_PROOF_VACUOUS` | an effective-field perturbation did not diverge, or a non-effective one did | `N6b` | a vacuous proof is constructible | fail closed |
| `RESULT_MANIFEST_NOT_FINAL` | `S10` was not created last among result artifacts, or includes itself or `S13`'s commit SHA | `N6c` | a misordered or malformed manifest is constructible | fail closed |
| `EVIDENCE_PACKAGE_NOT_ADDITIVE` | `S13` modifies, deletes, renames or type-changes a path of `S7` or `S9` | `N7` | a non-additive diff is constructible | fail closed |
| `EVIDENCE_NOT_RETAINED` | a value recorded in this generation's own artifacts is assigned to no retention mode of §9.5; or is assigned to `RETAINED_OBJECT` and resolves to no retained home under arm (a), (b), (c) or (d) of §9.4; or is claimed in `RETAINED_SEAL_TIME_MEASUREMENT_ONLY` outside the closed set `MEASUREMENT_ONLY_DIGEST_KEYS`, or without its `P12` elision binding, or while a retained pre-image exists | `N7` | a scratch-only home, a missing required digest, and a foreign or mislabelled digest are each constructible, and each satisfies neither mode | fail closed |
| `EVIDENCE_REFERENCE_UNRESOLVED` | a declared reference resolves to no arm of §9.4 | `N7` | a dangling reference is constructible | fail closed |
| `RAW_DISCOVERY_RETAINED` | raw-discovery bytes, a raw-discovery digest or fingerprint, or a personal field appears in a tracked artifact of this generation, including the tracked ledger; or exact S1 contains a concrete local username/home prefix, an outside-canonical-root path, a producer/caller alias, or an indirection resolving outside the canonical root | `N1`–`N7` | a capture tool may emit one | fail closed |
| `GENERATION_B_TIER1_GATE_UNMET` | a §14.2 prerequisite does not exist or does not verify | `N8` | the capabilities are absent at this base (`MEASURED`) | Generation B blocked |
| `GATE_COVERAGE_INCOMPLETE` | a `MACHINE_REQUIRES_TIER1` predicate of §5.2 is named by no §14.2 row | `N8` | a predicate may be added without a gate row | Generation B blocked |
| `ENVELOPE_REFERENCE_NOT_ACCEPTED` | `S3`'s `execution_mode` or `target_safety_validation_ref` is absent, or is rejected by the governing C² rev-6 / rev-9 envelope checks | `N2`, `N5` | a producer may write an envelope value the governing contract does not accept | fail closed |

**Removed from the code vocabulary, relative to revision 2.** Every code whose condition existed only for
the `OD-1(b)` branch is removed with its machinery: `OWNER_RULING_ABSENT`, `OWNER_RULING_AMBIGUOUS`,
`OWNER_RULING_UNRESOLVABLE`, `OWNER_RULING_DIGEST_MISMATCH`, `OWNER_RULING_INAPPLICABLE`,
`OWNER_RULING_NOT_EFFECTIVE`, `OWNER_RULING_ALREADY_CONSUMED`, `OWNER_RULING_BRANCH_CONFLICT`,
`OWNER_RULING_SUPERSEDED_AFTER_FREEZE`, `OWNER_RULING_SUPERSESSION_INCOMPLETE`, and
`SUPERSESSION_DELTA_INVALID`. With the branch and the resolver gone, each names an unreachable condition.

**Also removed, for reachability reasons carried from revision 2.** `OWNER_RULING_NOT_PRIOR` and
`OWNER_RULING_SCOPE_MISMATCH` (already removed in revision 2: the condition was unreachable once
enumeration replaced reference-resolution). `TARGET_SAFETY_NOT_VALIDATED` — its condition is reachable,
but the predicate that would evaluate it is **not implementable**, so retaining the code would have made
the gate fail closed on a capability that cannot exist (§14.4).

**Added to the code vocabulary, relative to revision 2.** **Seven** codes are new, and they are
exactly: `AUTHORITY_ECHO_MISMATCH` (the producer-echo divergence condition, the `MC-3`/`RC-C` closure),
`AUTHORITY_CONSUMPTION_NOT_RECORDED` (the design-record consumption record),
`ENVELOPE_REFERENCE_NOT_ACCEPTED` (envelope-reference acceptance), `GATE_COVERAGE_INCOMPLETE` (the
gate-coverage closure condition), `RAW_DISCOVERY_RETAINED` (the previously prose-only §12.3 prohibition,
now coded and predicate-backed), `S8_NOT_RETAINED_EXACTLY` (exact `S8` retention), and
`SEAL_IDENTITY_HOME_INCOMPLETE` (the post-seal identity home). **Eleven** codes are removed. Both
cardinalities are re-derived mechanically from the revision-2 and the current `TABLE-CODES` sets —
thirty-three rows minus eleven removed plus seven added equals the twenty-nine rows of `TABLE-CODES` — and
are asserted from prose nowhere. These two lists are **historical vocabulary bookkeeping** relative to
revision 2; they are **not** a changed-section list and make no claim about any other revision. The
declared code count of §3.3 remains a derived echo of `TABLE-CODES`, checked by `V-11`, which counts rows
and makes no claim about this list.

### 13.2 No false single-stage invariant

A code **may** be evaluated and re-asserted at multiple stages, and that is intentional: fail-closed
conditions on the authority binding are re-asserted after the anchor freeze so that a post-freeze
divergence cannot pass. This specification therefore does **not** claim "every failure code appears at
exactly one stage", and it makes no completeness claim by literal-identifier search.

---

## 14. Implementation boundary, the `N8` gate, and target safety

### 14.1 This specification authorizes nothing

It defines the target architecture and does not authorize the implementation phase of §14.2, a plan, a
generation execution, a live probe, a widening, a Gate promotion, or any runtime policy decision.

### 14.2 `N8` — required Tier-1 implementation phase

**`GENERATION B MUST NOT EXECUTE` until every row of `TABLE-TIER1-GATE` exists and verifies.** Each row is evaluated by a **named command with an expected result**; a producer-authored boolean, prose statement, or caller-supplied path
satisfies no row. The gate is evaluated **before entry** and re-asserted before `N7`. Its evaluator is the
**verifier role**, and its result is recorded as `tier1_gate_state` in `S11` and as the pre-entry record in
the tracked run ledger. Neither record carries a personal value. **This table is the authority for the
gate's row count**; §3.3's declared value is a derived echo, re-derived from this table by `V-14` and
deliberately not restated here. Every `MACHINE_REQUIRES_TIER1` predicate of `TABLE-PREDICATES` other than
`P23` is named by at least one row, and the check that no predicate is unguarded is `V-10`. This table has **four declared row kinds**, and every row belongs to exactly one of them: **capability**
rows (1–18), which each name at least one predicate id of `TABLE-PREDICATES` and together form the domain
of `P22`; **rows 2 and 4 are phase-aware within that same capability-row kind** — their pre-entry arms prove
enforcement capability only, while generation-specific re-assertion/later audit additionally requires the
retained N4a event evidence declared in those rows; row 5 additionally carries the named
`N4A_TO_N4B_SAME_INVOCATION_CONTINUITY` capability obligation that mechanically rejects alternate N4b
value sources without adding a predicate or DAG node; the single **aggregate** row (row 19), which names `P22`; the single **closure** row (row 20),
which names `P23`; and the single **re-verification** row (row 21), whose requirement is `§8.7`/`I-9`
rather than a §5.2 predicate, so it names **no** predicate id and is deliberately outside `P22`'s
capability domain. `V-10` and `P23` measure predicate-to-row coverage, not row-to-predicate coverage, so
row 21's existence is a requirement of §8.7 and of this table rather than of any predicate. The
`Exists today` column is an **availability disclosure**, not a §5.1 class label: `NO` means the capability
does not exist at this base, and `PARTIAL` means some git mechanics exist but the named resolver or
generator does not. **A pre-entry capability PASS is never evidence that a future N4a event already
occurred.** Generation-specific retained-event checks are evaluated only when their `S9`/`S7` subject
exists; missing, malformed, mismatching or cross-generation evidence fails closed.

| # | Prerequisite | Machine check | Expected | Exists today |
|---|---|---|---|---|
| 1 | Verifier-derived authority binding and echo coherence (`P1`) | derive the §7.2 tuple from repository authority; then substitute each echoed value in `S3` with a divergent value | derivation succeeds; every substitution ⇒ `AUTHORITY_ECHO_MISMATCH` | NO (the tuple derivation does not exist) |
| 2 | Phase-aware frozen effective-input binding (`P3a`, `P3b`) | **PRE-ENTRY CAPABILITY:** prove a verifier-owned exact renderer-input handoff exists, with no producer/caller re-discovery channel and no mutable-path substitution channel; force a bypass/re-render attempt. **GENERATION / LATER REPOSITORY:** resolve governed `B`, read `S9.identity.json.n4a_boundary_primitive`, resolve parent `S7`, recompute SHA-256 + octet count over exact `S1`, then parse its effective write root and compare with `S3` from the same `S7` under the existing unique-resolution / declared-root / provenance-token law | pre-entry: governed handoff succeeds and forced bypass/re-render fails closed, without claiming an `N4a` event; generation/later: exact S1 commitment matches and `P3b` comparison passes, else `RENDER_INPUT_NOT_FROZEN` / `OUTPUT_ROOT_AMBIGUOUS`; missing, malformed, mismatching or cross-generation retained evidence fails closed | NO (`stage-b-build-app.sh:11` re-runs discovery inline) |
| 3 | Generation-identity derivation and separation (`P2`) | recompute the identity derivation; then reuse a committed identity | recomputation equals the `S3` echo; reuse ⇒ `GENERATION_IDENTITY_COLLISION` | NO (`GENERATION_IDENTITY_COLLISION` matches no implementation file) |
| 4 | Phase-aware sign-time byte binding (`P4`) | **PRE-ENTRY CAPABILITY:** prove the verifier controls the signer-input measurement boundary, measures the exact immutable object consumed by the signer, and rejects substitution. **GENERATION / LATER REPOSITORY:** resolve governed `B`, compare `signer_entitlements_sha256` + `signer_entitlements_octets` in the N4a primitive against exact `S2` in parent `S7`, and require the row-2 / `P3a` renderer-input binding | pre-entry: exact-object measurement capability succeeds and substitution fails closed, without claiming an `N4a` event; generation/later: signer commitment matches exact `S2` and required `P3a` binding passes, else `SIGNING_ENTITLEMENTS_NOT_FROZEN` / `RENDER_INPUT_NOT_FROZEN`; final signed output alone is insufficient | NO |
| 5 | Verifier-constructed `O_EXCL` destination, same-invocation N4a→N4b continuity, and build-output seal `S9` as commit `B` (`P5a`, `P5b`; named obligation `N4A_TO_N4B_SAME_INVOCATION_CONTINUITY`) | start twice against one destination; require N4b to accept only the opaque single-use handle returned by the immediately preceding N4a invocation; prove there is no scalar/metadata alternate input; then adversarially attempt **(a)** recomputation from S7 in N4b, **(b)** replay of a prior-generation handle, **(c)** injected matching scalars/forged handle, and **(d)** producer/build/runtime-adapter sourcing; finally serialize the current handle, create `B`, re-read every projection member, and verify `S10` carries B's commit/tree/member identities | second start fails closed; alternate scalar/metadata source is structurally absent or refused; each of the four adversarial source substitutions is refused before B is emitted; the current invocation's four N4a results are exactly the four serialized primitive values; byte-equality for every projection member, else `BUILD_OUTPUT_SEAL_NOT_FROZEN` | NO (`O_EXCL` and the named continuity control match no implementation file) |
| 6 | Verifier-owned N5 event-time subject, no caller/producer-selected subject (`P6`) | prove the operational `codesign` subject is the transient sealed signed application returned by this generation's N4a lifecycle; attempt a deliberately substituted/caller-selected bundle and require no CLI or producer field that can retarget the subject; separately verify B remains only the durable projection/identity anchor | substituted or retargeted event-time subject ⇒ `SIGNED_BYTES_NOT_VERIFIER_DERIVED`; no claim that `codesign` can run against B | NO |
| 7 | Exact `S8` retention and B1 (`P7`, `P8`) | pinned-input run; then re-measure B1 from the retained `S13` bytes alone, with `codesign` unavailable | `sha256(S8)` equals the constant on the retained bytes, else `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE`; `parsed` equality holds | NO |
| 8 | Baseline application record (`P9`) | inspect `S11` on a pinned-input run | B1 row present, else `BASELINE_ANCHOR_NOT_APPLIED` | NO |
| 9 | Entitlement key closure (`P10`) | fixtures with one permitted-set-violating key and each of the four prohibited network keys | `ENTITLEMENT_ALLOWLIST_VIOLATION` in every case | NO |
| 10 | Signing-identity derived-value check (`P11`) | fixture with a substituted pre-build declared value, and one with a post-build value wrongly placed in `S4` | `SIGNING_IDENTITY_DRIFT` | NO |
| 11 | Canonical projection, elision-digest computation and privacy scan (`P12`, `P13`) | reconstruct the projection manifest from the produced bundle; require the −2 slot and CMS digests to equal the declared elision digests; require the unbound special slots −4 and −6 to be all-zero; run the closed personal-value scan over declared and textual members | every superblob member accounted; digest equality, else `SEAL_PROJECTION_ELISION_INVALID`; zero forbidden classes, else `SEAL_PROJECTION_PRIVACY_VIOLATION` | NO |
| 12 | Reproducibility byte equality and non-vacuity (`P14`, `P15`) | re-render from `S1`; then perturb one effective and one non-effective field | byte-equality with `S2`, else `RENDER_NOT_BYTE_REPRODUCIBLE`; divergence pattern as specified, else `REPRODUCIBILITY_PROOF_VACUOUS` | NO |
| 13 | Result finalization order and manifest record (`P16`, `P17`) | create result artifacts out of order; omit the design-record consumption record | `RESULT_MANIFEST_NOT_FINAL`; `AUTHORITY_CONSUMPTION_NOT_RECORDED` | NO |
| 14 | Anchor byte equality, immutability and digest recording (`P18a`, `P18b`, `P18c`) | compare every anchored path against `git cat-file -p S7:<path>`; omit one digest from `S11` | agreement, else `FROZEN_EVIDENCE_MUTATED_BY_BUILD` / `PREBUILD_ANCHOR_NOT_FROZEN`; omission ⇒ `ANCHOR_DIGEST_NOT_RECORDED` | NO |
| 15 | Reference resolution including commit-object identities and authority-record bytes/digest (`P19`) | fixture package with one reference of each of the four classes, one dangling reference, and one untagged reference; for arm (d), resolve the authority tuple, read the immutable record bytes, require the declared blob id, and compare the P17 SHA-256 digest of those exact bytes | each tagged class resolves; arm (d) resolves both exact authority-record bytes and recorded digest; dangling, digest-mismatching or untagged ⇒ `EVIDENCE_REFERENCE_UNRESOLVED` | PARTIAL — git mechanics exist, the arm-(c) and arm-(d) resolvers do not |
| 16 | Package retention and additivity (`P20`, `P21`) | per-hop diffs `S7`..`S9`, `S9`..`S13`, `S7`..`S13`; §9.5 mode assignment over the staged package: assign every value recorded in `S8`/`S9`/`S11`/`S12`/`S10`, resolve mode A under arm (a)/(b)/(c)/(d), otherwise verify mode B's three conditions (closed membership in `MEASUREMENT_ONLY_DIGEST_KEYS`, `P12` elision binding, proven-absent pre-image) | empty diffs, else `EVIDENCE_PACKAGE_NOT_ADDITIVE`; **every value outside `MEASUREMENT_ONLY_DIGEST_KEYS` resolves as a retained object** (retained-object resolution) and **exactly the two enumerated elided-member digests resolve as retained measurement records** (retained measurement-record resolution), the two resolution kinds reported separately, else `EVIDENCE_NOT_RETAINED` | PARTIAL — git mechanics exist, no generator |
| 17 | Envelope-reference acceptance (`P24`) | `S3`'s `execution_mode` and `target_safety_validation_ref` present and accepted by the governing envelope checks | acceptance, else `ENVELOPE_REFERENCE_NOT_ACCEPTED` | NO |
| 18 | Raw-discovery and canonical-path privacy prohibition (`P25`) | scan every tracked artifact of a fixture generation, including the run ledger, for raw-discovery bytes, digests, fingerprints and personal fields; construct S1 fixtures containing a concrete local home prefix, an outside-root path, a producer/caller alias and an indirection resolving outside `/private/tmp/vip-gate0/<generation_identity>/root` | clean fixture has zero forbidden occurrences and all S1 paths are verifier-materialized descendants of the canonical root; each adversarial path fixture fails before tracked generation evidence is committed with `RAW_DISCOVERY_RETAINED` | NO (`grep` finds no implementation) |
| 19 | Phase-aware Tier-1 gate conjunction over every prerequisite row above (`P22`) | **PRE-ENTRY:** evaluate the conjunction of rows 1–18 using the pre-entry capability arms of rows 2 and 4. **GENERATION RE-ASSERTION / LATER AUDIT:** evaluate the same row-1-through-row-18 conjunction, but rows 2 and 4 additionally require their retained-event-evidence arms from the generation's own `S9` + parent `S7`. Never combine a pre-entry capability result with generation-specific event evidence as though they were one observation | every prerequisite row applicable to the phase exists and verifies, else `GENERATION_B_TIER1_GATE_UNMET`; pre-entry success makes no claim that future N4a occurred, and a retained-generation audit cannot substitute capability-only evidence for rows 2/4 event binding | NO (the capabilities are absent at this base, `MEASURED`) |
| 20 | Gate-coverage closure (`P23`) | mechanically enumerate the `MACHINE_REQUIRES_TIER1` rows of `TABLE-PREDICATES` **other than `P23` itself**, and require each to be named by at least one other row of this table | zero unguarded predicates, else `GATE_COVERAGE_INCOMPLETE` | NO |
| 21 | Later retained-evidence re-measurement checks (§8.7) | from `B`'s tree recompute only the projection members B actually retains (member digests, CodeDirectory identity, code slots, special slots −1/−3/−5/−7, and all-zero −4/−6 state); separately read the **retained exact S8 bytes from S13** and re-measure their digest/B1. Do not claim to re-run `codesign` against B or to re-observe historical N5 | every re-derivable B member matches; retained S8 digest/B1 matches from S13; zero `codesign` re-execution claims | NO |

`P23`'s gate-coverage clause is what makes this table complete rather than illustrative: a predicate that
no row names is a capability with no gate, and the check fails closed on it. `P22` is the conjunction of
rows 1–18 of this table and is named by the aggregate row; `P23` is named by the closure row. `P23`'s
coverage domain excludes `P23` itself, and `P22`'s domain excludes the aggregate and closure rows, so **no
predicate is ever its own gate** and the model is **non-recursive**. All 29 predicates of
`TABLE-PREDICATES` are named by some row of this table. This is **not** a no-code
Tier-0 generation. It requires code, hence a new substantive candidate and its own certification, and it
must land **before** any Generation-B freeze.

### 14.3 Present-state honesty — GR-02 remains `NOT_OBSERVED`

This Revision-9 remediation authoring turn is **static specification work**. It does not execute `N4a`, `N5`,
build/sign, live Stage B, or a Generation-B lifecycle, and it does not create `S8`, `S9` or `S13`
runtime evidence.

**No authorized exact B1 `S8` preimage is declared as a current runtime subject for this revision.**
Therefore no B1-`SATISFIED` `N5` event is claimed, and the runtime subject required by Tier-1 row 21
remains **`NOT_OBSERVED`**. The row-21 `Exists today` value remains `NO`. Static specification
inspection, historical fixture observations, or a pre-entry capability result cannot upgrade that state to
runtime-proven `SATISFIED`.

A future exact `S8` subject becomes admissible only after separately authorized `N5` execution captures it
from the lawful verifier-owned transient N4a event-time subject and it is lawfully retained byte-exact in
`S13`; only then may the corresponding repository-only retained-byte re-measurement be performed, without
claiming that `codesign` can be re-run from B. Likewise, the pre-entry arms of rows 2 and 4 prove **capability only**; their generation-event
arms require the generation's own retained `S9` primitive plus parent-`S7` preimages.

Historical implementation-gap measurements from earlier certified/reviewed revisions remain preserved in
those revisions' ledgers and closeouts and are not relabelled as current runtime measurements here. The
current successor design-authority path of §7.2 being repository-resolvable is a **static authority fact**,
not runtime evidence and not a runtime policy `ALLOW`.

### 14.4 Target safety — the orphan code removed and deferred

`TARGET_SAFETY_NOT_VALIDATED` is **removed**: the orphan code and its claim are deleted from this
specification, and target safety is deferred to the governing existing contract.

**Why the alternative is impossible, measured.** The alternative would have defined a predicate by which
the verifier derives `target_safety_state` from the referenced validation attempt **and** the seal-derived
signed entitlement inventory. Three measured facts close that path:

1. `derive_target_safety_state(*, artifact, receipt_intent_label, run_config_digest,
   receipt_schema_version, now)` takes **no inventory parameter** and never compares an inventory; it only
   requires that the artifact's `configuration_binding.entitlement_inventory_digest` **is a digest**.
2. The C07 entitlement-inventory check is consumed by the **offline producer**
   `scripts/target-safety-validate.py`, which runs **before** the generation; it defaults to `NOT_OBSERVED`
   / `SIGNED_BUNDLE_NOT_PRESENT` when no inventory is supplied.
3. The only verifier-derived signed inventory in A′ comes from seal `B` at `N4b`, i.e. **during** the
   generation.

The offline artifact therefore cannot bind a digest of an inventory that does not yet exist, and
`derive_target_safety_state` — which returns `VALIDATED` only when every required check is `PASS` — can
never return `VALIDATED` in A′. Installing a predicate on that basis would have installed a **false
prerequisite** that blocks Generation B forever while claiming to gate it.

**What replaces it.** Target safety remains governed by C² rev-6 §11.5 and `C15`
(blob `f0d070f6e34ca107c03c8cfd35b79b246110f4a0`), including the `target_safety_validation_ref` reference
carried in `S3` and the derived `VALIDATED` | `STALE` | `NOT_OBSERVED` vocabulary; this specification
asserts **no** target-safety result of its own and creates no predicate, node or failure code for it.

**Re-entry trigger.** If any future stage launches the application, this specification must be re-entered
with (i) a new predicate whose subject is the seal-derived inventory, (ii) a named failure code, and (iii)
an explicit statement of which artifact is the inventory's lawful home — because the temporal ordering
above must then be re-solved, not assumed. No orphan failure code remains in §13.1.

---

## 15. Verification strategy

`V-1`…`V-21`. Each check states its class, drawn **only** from the four §5.1 labels, with the single declared exception that `V-21`'s class is `MACHINE_AVAILABLE_NOW` because its subject already exists at this base; no §5.2 predicate row uses that label. `DOCUMENT_CHECK`
checks are executable against this document's own text; `MACHINE_REQUIRES_TIER1` checks require the §14.2
capabilities and **were not executed in this turn**. There is no fifth label. **This table is the authority
for the check count**; §3.3's declared value is a derived echo checked by `V-13`.

| # | Check | Method | Expected | Class |
|---|---|---|---|---|
| V-1 | Node count self-consistency | mechanically count the `S`-rows of §3.1 and compare with §3.3's declared node echo | equal | `DOCUMENT_CHECK` |
| V-2 | Stage, sub-stage and conditional-node counts | count the `N`-rows of §4.1 and §4.2, and the conditional nodes declared in §3.2; compare each with §3.3 | all equal | `DOCUMENT_CHECK` |
| V-3 | Rank-group count | count distinct ranks in §4.3 and compare with §3.3; also require every rank value used in §4.4 to appear in §4.3 | equal; zero undeclared ranks | `DOCUMENT_CHECK` |
| V-4 | **Edge-table rank validation** | for every §4.4 row require `CONSUMER_RANK > CONSUMED_RANK`, `CONSUMER != CONSUMED`, no repeated ordered pair, and that both rank cells name members of the rank set of §4.3; require the row count to equal §3.3's declared edge echo | row count equal; zero violations | `DOCUMENT_CHECK` |
| V-5 | No self edge, no future edge, no duplicate ordered pair | scan §4.4 for `CONSUMER == CONSUMED`, `CONSUMER_RANK ≤ CONSUMED_RANK`, and repeated ordered pairs | zero | `DOCUMENT_CHECK` |
| V-6 | **Non-edge completeness and declaration** | enumerate every unordered pair sharing a rank in §4.3 and require it to appear exactly once in §4.5; require the §4.5 row count to equal §3.3's declared non-edge echo | set equality; count equal | `DOCUMENT_CHECK` |
| V-7 | **Predicate-to-code and code-to-predicate closure** | every §5.2 row names **exactly one** code defined in §13.1, and every §13.1 row is named by **exactly one** §5.2 predicate | zero gaps; zero orphans; no many-to-one mapping | `DOCUMENT_CHECK` |
| V-8 | Predicate count self-consistency | mechanically count the `P`-rows of §5.2 and compare with §3.3's declared predicate echo | equal | `DOCUMENT_CHECK` |
| V-9 | **Code vocabulary uniqueness** | one code row of `TABLE-CODES` = exactly one code token; no duplicate code token; each code row's `Evaluated at`, `Reachable because` and `Resulting branch` cells are non-empty. The instrument counts **rows and tokens**, and makes **no** claim about how many code names happen to contain a digit | zero duplicates; zero empty cells | `DOCUMENT_CHECK` |
| V-10 | **Tier-1 gate coverage and tier honesty** | every `MACHINE_REQUIRES_TIER1` predicate of §5.2 is named by ≥1 §14.2 row; every §5.2 class is one of the four §5.1 labels; no §5.2 row is `MACHINE_AVAILABLE_NOW`; no §5.2 row is described as enforced; rows 2 and 4 must distinguish pre-entry capability from generation/later retained-event evidence; row 5 must name `N4A_TO_N4B_SAME_INVOCATION_CONTINUITY` and enumerate rejection of S7 recomputation, prior-generation replay, matching-value injection and producer/build/runtime-adapter sourcing; and no capability result may be stated as observation of a future `N4a` event | zero unguarded; zero label violations; zero enforcement claims; named row-5 continuity obligation present with all four adversarial source classes; zero capability/event conflations | `DOCUMENT_CHECK` |
| V-11 | Failure-code count self-consistency | mechanically count the code-rows of §13.1 **by row, not by token shape**, and compare with §3.3's declared code echo | equal | `DOCUMENT_CHECK` |
| V-12 | **Reachability and consumer closure** | every §13.1 row has a non-empty `Reachable because` cell; every field declared in the schema tables/prose of §7.2, §7.3, §7.4, the **closed §8.2 `identity.json` / `n4a_boundary_primitive` schema**, §9.7 and §12.4 names a predicate or a stage obligation that exists in this document; specifically `S3.target_safety_validation_ref` must resolve to P24, `S3.argv` must resolve to N2 recording plus P18a/P18b anchoring rather than a fictitious P3a/P3b check, and the five N4a primitive fields must resolve to the N4a/N4b schema obligation and the `P3a`/`P3b`/`P4` retained-event consumers as applicable; and every §3.1 node names ≥1 consumer in its own row | zero empty cells; zero unbound fields; all five N4a primitive fields bound to named obligations/consumers; zero nodes without a named consumer | `DOCUMENT_CHECK` |
| V-13 | Verification-check count self-consistency | mechanically count the `V`-rows of §15 and compare with §3.3's declared check echo | equal | `DOCUMENT_CHECK` |
| V-14 | Tier-1 gate row count self-consistency | mechanically count the rows of §14.2 and compare with §3.3's declared gate-row echo | equal | `DOCUMENT_CHECK` |
| V-15 | Table count self-consistency | mechanically count the load-bearing machine-readable tables named in §17 | equal to §3.3's declared echo | `DOCUMENT_CHECK` |
| V-16 | **`S7`/`S9`/`S13` topology and self-identity** | `parent(S9) = S7`, `parent(S13) = S9`, the three `git diff --diff-filter=MDRT --name-only` ranges are empty, and **no path inside `B`'s tree carries `B`'s commit SHA or tree SHA**; those values appear only in `S10` | empty for all three ranges; zero self-reference in `B` | `MACHINE_REQUIRES_TIER1` |
| V-17 | **Reference-resolution model** | §9.4 declares exactly four reference classes and arms (a)–(d); commit/tree identities resolve only under arm (c), while arm (d) resolves the authority tuple, immutable authority-record bytes and P17 digest of those exact bytes. No rule resolves a commit SHA as a file path and no fifth class exists | present; arm (d) byte/digest semantics explicit; no fifth class | `DOCUMENT_CHECK` |
| V-18 | **Verifier-derived security truth is not producer-selectable — security-branch selectors and retention-mode selectors** | inspect **every declared field** of §7.2, §7.3, §7.4, §12 and every declared schema in this document (including the §8.2 `identity.json` field enumeration), reading each field's **declared purpose** — its declared name, type, value source and consumer — and test **two forbidden selector classes**. **Class A — security-branch selectors:** require that no field is named or typed `od_1_reading`, `baseline_policy`, `supersession_permitted`, `generation_applicability`, `scope`, or `STANDING`, and that no branch selector and no supersession machinery exists in `TABLE-EDGES`, `TABLE-PREDICATES`, §6 or `TABLE-CODES`. **Class B — retention-mode selectors:** require **zero declared artifact fields whose declared purpose is to select, propose, declare, override or exempt a `P20` retention mode/class** for any recorded value, whether or not the field's name contains any listed token. This clause additionally fails closed on promoting the verifier-derived constant `MEASUREMENT_ONLY_DIGEST_KEYS` into an artifact-carried, producer-supplied or policy-supplied field, and on consuming the future runtime policy decision's own `retention rule` field of §10.1 as a `P20` mode — that field is a runtime **policy** field of a separate artifact, not a `P20` evidence-value mode selector, and it is outside Class B's subject. Canonical forbidden selector names/stems are listed **for deterministic scanning only** — `retention_mode`, `retention_class`, `retention_exemption`, `measurement_only_mode`, `evidence_retention_class` — and that scan result is **necessary but not sufficient**: **string matching alone does not define semantics**. The governing requirement is the schema semantics that a `P20` mode is **derived by the verifier** and is **never producer-selected** (§9.5). Class B does not overlap `V-12`: `V-12` asks whether a declared field is **consumed**, while Class B asks whether it **selects**, so a field may satisfy `V-12` and fail Class B; Revision 9 preserves `V-12`'s inspection domain to the closed §8.2 schema without changing this semantic separation | **zero bound occurrences** for Class A; **zero declared artifact fields** of Class B, producible by the schema-semantics test above. The instrument remains **field-scoped, not text-scoped**: a listed token may occur as an ordinary prose word, and such an occurrence is not an assertion and is outside the domain, exactly as §12.4 states for the structural-vocabulary proof | `DOCUMENT_CHECK` |
| V-19 | **Authority echo, Mode-A design-record binding and runtime-policy separation** | §7 declares that authority values are verifier-derived and that S3 only echoes the **current convergence successor** design-record id/blob selected by the §2.2 three-record authority chain; both predecessors remain verifier-resolved history, not producer branches; §9.4/§9.5 require the current authority-record bytes and P17 digest to resolve as ordinary Mode A through existing arm (d); §10.1 declares the future runtime policy decision a separate artifact and no architecture approval is consumed as runtime `ALLOW` | three-record successor chain present and cited; arm-(d) Mode-A binding explicit; producer choice/exemption absent; runtime-policy separation explicit | `DOCUMENT_CHECK` |
| V-20 | Placeholder scan | normative closed token set: `UNFILLED_WORK_MARKER_TOKENS = {TODO, TBD, FIXME, XXX}`. Run a deterministic literal-token scanner with each of those four tokens supplied as a separate pattern argument, plus the empty-heading test. The scan domain is this document's text **excluding the whole of this row's own cells**, because this row necessarily declares the tokens. A heading is empty only when followed by no paragraph before the next heading at the same or shallower level | zero occurrences of any member of `UNFILLED_WORK_MARKER_TOKENS` outside this row's own cells; zero empty headings | `DOCUMENT_CHECK` |
| V-21 | Authority immutability and successor resolution | `git hash-object` the four immutable authorities of §1 (`CANONICAL_CONTRACTS.md`, C² rev-6, the revision-9 plan, the historical recovery design) and compare with the §1 blobs; require the §7.2 current-convergence-successor authority path to resolve; then resolve its declared 2026-09-22 immediate design predecessor and that record's 2026-09-20 root predecessor, requiring both limited supersession relations to agree with §2.2 | four immutable blobs match; convergence-successor path resolves; both predecessor paths resolve; both limited supersession relations agree with §2.2 | `MACHINE_AVAILABLE_NOW` (the immutable subject files and all three repository design-record paths exist on the Revision-9 remediation branch; this is static authority resolution, not runtime evidence) |

**Honest limits.** The `DOCUMENT_CHECK` class verifies this specification's internal consistency; it is
not a runtime certification. `V-16` requires the §14.2 capabilities and was **not** executed. `V-20`
cannot be satisfied by the repository's implemented secret scan, which matches credential shapes only; the
personal-value class is a forward-compliance obligation whose historical occurrences are disclosed in
§12.6 rather than claimed clean. Because revision 1 shows that a count check can pass while the invariant
it names is falsified, `V-4` and `V-5` are bound to `TABLE-EDGES` — the sole graph of record — and not to
prose "consumed by" cells. Every row of `TABLE-VERIFICATION-CHECKS` whose subject is a table is bound to
**that table by identity**, and every count-bearing row (`V-1`, `V-2`, `V-3`, `V-4`, `V-6`, `V-8`,
`V-11`, `V-13`, `V-14`, `V-15`) **re-counts the table it names** and compares the result with §3.3's
echo. A row whose method cannot produce its expected result is not admissible; `V-9` carries no
token-shape literal, and `V-10`'s expected result is produced by the corrected `P22`/`P23` model, so no
row of this table makes a claim its own instrument cannot derive.

---

## 16. Historical finding coverage

The full 227-row matrix is **referenced, not copied**:
`docs/agent-runs/run-20260920-gate0-recovery-evidence-architecture-reset/lanes/LANE-F-findings-matrix.md`.
It is **referenced evidence only**, and it is **not** an input to any normative set-algebra instrument of
this specification.

| Class | Representative members | Structural rule in this revision |
|---|---|---|
| **RC-A** — unbounded artifact-graph coupling | `MC-1`; `MB-1`, `RD-7`, `E-33`; `CY-2`…`CY-6` | `I-1` (dependency rank discipline) realised by `TABLE-EDGES`, and `I-2` (same-rank independence) realised by `TABLE-NONEDGES`; the anchor set is a verifier constant (`I-3`); no separate anchor artifact (§3.2) |
| **RC-B** — mutation-after-freeze via hybrid artifacts | `MC-2`; `MB-4`, `RD-2` | `I-4`, `I-5`, `P18a`–`P18c`, `P21`; the additive chain `S7` ≺ `S9` ≺ `S13` (§9.6) |
| **RC-C** — producer election of a security branch | `MC-3`; `O-14`/`O-15` write-only fields | **Structurally eliminated**: there is no branch to elect. §2.2 removes the selector machinery, `I-6` states the property, and `P1`/`P2` bind every authority value to a verifier-derived value |
| **RC-D** — a record asserts completeness it lacks | `MC-4`, `MC-5`; `MB-1`, `MB-2`, `R1-BLOCKER-1` | The two deterministic closure domains of §16.2 with a declared normalization key — the instrument is the **membership check over two finite literal sets run against this run's ledger**, as §16.2's own text states, and it is deliberately **not** a row of `TABLE-VERIFICATION-CHECKS`; §13.2 refuses the false single-stage invariant; §15 labels every check's class and refuses results it cannot produce |
| **RC-E** — descriptive-artifact creep | cumulative | §17 line and scope discipline; historical artifacts referenced rather than reproduced |

### 16.1 Explicit accounting for `MC-1`…`MC-5` and `N-12`

| Finding | Disposition in this revision |
|---|---|
| `MC-1` — the mutual digest cycle made the anchor uncreatable | **Structurally eliminated**: the separate anchor artifact is dropped, the anchor set is a verifier constant, and the edge table forbids the edge (§3.2, §4.4, §4.6) |
| `MC-2` — a frozen manifest re-verified after a hybrid artifact was rewritten | **Structurally eliminated**: no in-anchor manifest, no hybrid path, additive chain checked per hop (§3.2, §9.6, `I-4`, `I-5`, `P18a`–`P18c`, `P21`) |
| `MC-3` — the branch selector was producer-authored and bound by nothing | **Structurally eliminated in this revision**: the selector, the owner-ruling artifact, the delta artifact and the resolver do not exist. B1 is unconditional (`I-6`, `P7`), and every remaining authority value is verifier-derived with a fail-closed echo check (`P1`, `P2`) |
| `MC-4` — a reported finding had no disposition while two surfaces asserted completeness | **Handled by two explicitly enumerated closure domains** with a declared normalization key (§16.2), not by a literal-identifier grep and not by an unbounded historical union |
| `MC-5` — a false "exactly one canonical stage" assertion with a recorded `PASS` | **Not inherited and repaired**: many-to-many stage evaluation is declared intentional, `V-10` forbids describing a `MACHINE_REQUIRES_TIER1` predicate as enforced, every count-bearing check re-counts its own table, and `V-4`/`V-5` use the sole graph of record (§13.2, §15) |
| `N-12` — identity-code ambiguity | **Structurally resolved**: one identity concept, `GENERATION_IDENTITY_COLLISION`, defined in §13.1 and evaluated at `N2` by `P2`; the term "namespace reuse" is not used |

### 16.2 Deterministic closure domains

This specification defines **exactly two** closure domains, both explicitly enumerated, with a declared
normalization key. **Neither is a union over historical review comments**, and the 227-row matrix is not
an input to either.

| Domain | Definition | Members | Normalization key | Disposition duty |
|---|---|---|---|---|
| **`PRIOR_MATERIAL_SET`** | exactly the `P-MB-1`…`P-MB-18` groups enumerated in the named final-review closeout `docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-final-review-closeout.md` | exactly **18** | the literal `P-MB-<n>` identifier of that closeout | the remediation run ledger disposes **every** member |
| **`CURRENT_REMEDIATION_SET`** | exactly the `MB-1`…`MB-13` material blockers enumerated in the named revision-2 closeout `docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-revision-closeout.md` | exactly **13** | the literal `MB-<n>` identifier of that closeout | the remediation run ledger disposes **every** member |

The closure requirement is: **every member of both domains carries exactly one disposition row** in the
remediation run ledger, and no disposition row names an identifier outside the two domains. The
instrument is a **membership check over two finite literal sets**, not a set difference over an unbounded
comment universe; it is therefore deterministically runnable by inspection of two named documents and one
ledger, and its normalization key is the identifier literal itself. Lane-local finding identifiers from
historical review memos are **not** normalized, **not** unioned, and **not** required to appear.

---

## 17. Scope, size discipline, and disposition

**Line budget, stated honestly.** The target for this revision is **600–900 lines**. This revision's frozen
artifact is **longer than that target**, and this section does not claim otherwise. The overage is
deliberate and is recorded as a justified exception in this run's ledger; the exact line count is a
**measurement of this revision's frozen artefact**, recorded there and in the turn's closeout, and is
deliberately **not** asserted here, because a later edit could falsify a literal. The reason for the
overage is structural rather than narrative: the load-bearing content is the set of machine-readable
tables enumerated in the directory below; that directory is the authority for the count, §3.3 echoes it and
`V-15` re-derives it from the directory itself, and the count is deliberately **not** restated here. Those
tables are precisely the closure surface that the `P-MB` and `MB` groups require.

**Table directory — the authority for §3.3's load-bearing-table echo.** Each row names one stable table
identity. `V-15` counts the rows of this directory and compares the result with §3.3's declared echo; the
row counts of the individual tables are **not** restated here. **Section numbers are navigational prose,
not authority.** The `Section (navigational)` column of this directory, and an inline section number
written beside a table identity elsewhere in this document, are navigational aids only: they are **not**
themselves authority, they may drift as the document is reorganised, and no closure duty attaches to them.

| Stable table id | Table | Section (navigational) |
|---|---|---|
| `TABLE-NODES` | artifact-model node table | §3.1 |
| `TABLE-STAGES` | the stage table and the sub-stage table | §4.1, §4.2 |
| `TABLE-EDGES` | dependency edge table — the sole graph of record; realises invariant `I-1` | §4.4 |
| `TABLE-NONEDGES` | declared non-edges at shared ranks; realises invariant `I-2` | §4.5 |
| `TABLE-PREDICATES` | predicate table | §5.2 |
| `TABLE-CODES` | failure vocabulary | §13.1 |
| `TABLE-TIER1-GATE` | the `N8` required Tier-1 implementation phase | §14.2 |
| `TABLE-VERIFICATION-CHECKS` | verification checks | §15 |

Compressing the load-bearing tables into prose is the exact defect `P-MB-3` identified, where a
"consumed by" cell could not be resolved by the check that named it. Prose has been reduced to the
minimum that keeps each table interpretable; `RC-E` (descriptive-artifact creep) is addressed by **not**
embedding the 227-row finding matrix, the historical certification transcripts, the owner-decision texts,
or any repeated evidence narrative — all are referenced by path and blob. Relative to revision 2, the whole
`OD-1(b)`-branch machinery is absent — the two conditional nodes `S5`/`S6`, ten dependency edges and four
declared non-edges are not defined — while the design-authority, verifier-derivation, privacy-disclosure
and closure-domain text that `MB-1`…`MB-13` require is present. The predicate and failure-code deltas are
**not** restated here: they are derived from `TABLE-PREDICATES` and `TABLE-CODES`, and the revision-2
comparison is recorded in §13.1 and in the run ledger. The net line delta against revision 2 is likewise
recorded in the run ledger, not asserted here. **Nothing in this paragraph is a changed-section list**; it
names no revision-7 edit, and §1.1's history policy governs.

A future revision **must not add a node, a stage, a rank, a predicate, a code, a check or a gate row
without naming what it replaces, or why the addition is necessary.**

The Revision-9 / Revision-8-remediation **author-side** terminal disposition is recorded outside this
self-identifying artifact in this run's author-verification / candidate-freeze evidence. Its permitted
author outcomes are `READY_FOR_INDEPENDENT_REV8_REMEDIATION_REVIEW` or
`REV8_REMEDIATION_AUTHOR_VERIFICATION_FAIL`. A frozen review candidate is still
**not independently certified**, does not become owner-approved for implementation by being frozen, and
does not authorize plan writing or runtime execution.

**This specification does not authorize implementation, does not invoke plan writing, and is not a
certification.**
