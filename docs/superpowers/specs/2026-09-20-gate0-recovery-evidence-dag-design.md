
# Gate-0 Recovery **Evidence DAG** — Design Specification — **REVISION 12 — RR11 OWNER-DECISION REMEDIATION SUCCESSOR**

**Run:** `run-20260922-gate0-rev12-remediation-v1`  
**Author:** ChatGPT Gate-0 Revision-12 owner-decision remediation author (GPT-5.6 Sol / High), sole writer on
`chatgpt/gate0-rev12-owner-decision-remediation-v1` under explicit owner architecture/specification
authority only.  
**Revision identity:** **REVISION 12 — RR11 OWNER-DECISION REMEDIATION SUCCESSOR**. Revision 11 at
`11f210a59175bc351aab766ba1a78a8035bdb72b`, spec blob
`5808c520de1dbdd7a8823381abe1ce98b1cb7752`, is the immediate frozen review predecessor; it remains
historical candidate/review evidence and is not rewritten. Revision 7 remains the certified semantic
predecessor; failed Revisions 8–10 remain historical review evidence.  
**Revision-12 author base:** exactly `11f210a59175bc351aab766ba1a78a8035bdb72b`; Revision-11 freeze,
RR11 reviewer, moderator and canonical-main commits are not substituted as the branch base.  
**Owner-approved architecture decision:** decision
`GATE0-RR11-DEPENDENCY-CLOSURE-OWNER-DECISION-2026-09-22` at separately pinned commit
`164bec97f720683504bc740c6b4a0abccc85def9`, blob
`0e4bfa5acb8791dbb9c032d7668fb3e2d6a6eada`.  
**Self-identity:** eventual Revision-12 review-subject SHA/spec blob are deliberately absent and are
recorded forward-only after creation.  
**Current successor design-authority candidate:**
`docs/gates/gate0/rulings/2026-09-22-rr11-owner-approved-dependency-closure-design-ruling.md`,
decision id `GATE0-RR11-OWNER-APPROVED-DEPENDENCY-CLOSURE-DESIGN-RULING-2026-09-22`.  
**Selected architecture:** `G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1`; `OD_1_B_ONLY`;
future security baseline `VERIFIER_DERIVED_ENTITLEMENT_POLICY_CLOSURE_V1`.

**Status:** `GATE0_RECOVERY_EVIDENCE_DAG_SPEC_REVISION_DRAFT`. Design/specification review candidate
only. It is not implementation, an implementation plan, runtime policy, Gate promotion or independent
certification. No `otool`, dependency scan, build/sign, Generation B, live Stage B, provider/model
activity, dependency/model download or protected-media activity is claimed.
---

## 1. Authority, revision identity, and scope

| Item | Identity | State |
|---|---|---|
| Shared contracts | `docs/architecture/CANONICAL_CONTRACTS.md`, blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` | byte-unchanged |
| C² rev-6 | `docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md`, blob `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` | byte-unchanged; amendment not required |
| Frozen C² v3 plan | `docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md`, blob `f6b89017f61ffc5dce4e6b1f2fe9929b268b353f` | byte-unchanged |
| Frozen recovery plan | `docs/superpowers/plans/2026-09-20-gate0-recovery-evidence-dag-implementation-plan.md`, blob `827ad4e19f56812562dc93376a36f33204800a8d` | byte-unchanged; stale lower-authority material; not approved/executable |
| Historical recovery design | `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md`, blob `1454b4649872905ef49d12191ddfaf6e96d0481d` | byte-unchanged |
| Certified semantic predecessor | Revision 7 `9c9d1f7e63b7015cf628aadfd493210a430c02f7`, blob `c2011ad8874a24d8d3459e20cf6d89d53472ccc1` | certified historical authority |
| Failed Revision 8 | frozen failed subject/review | preserved; not certified |
| Failed Revision 9 | `44efd6276193590f21ad17620ed8e33111ee579a`, blob `b241a73a80a51ab2bc477dae0730e62beaf8c65f` | preserved |
| Failed Revision 10 | `47f4456ef813c081f26297237a0801358b5da7fe`, blob `da2ee29b7162bf6f4c9bd9ca9eac841374a3c6cb` | preserved failed predecessor |
| **Revision-11 review subject** | `11f210a59175bc351aab766ba1a78a8035bdb72b`, spec blob `5808c520de1dbdd7a8823381abe1ce98b1cb7752` | immediate partially failed predecessor; historical candidate/review evidence |
| Root ruling | `docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md`, blob `8259d48aac1bac40878a5288fc70e95f353431ac` | preserved except formal limited supersession |
| B+D1 ruling | `docs/gates/gate0/rulings/2026-09-22-n4a-boundary-primitive-design-ruling.md`, blob `82f035fbe45f4af99a72174b7af7bdb54609789e` | preserved |
| Revision-8 convergence ruling | `docs/gates/gate0/rulings/2026-09-22-rev8-review-convergence-design-ruling.md`, blob `9570052f5b3af5a180f13bbdcd1dc246566e2c1d` | preserved |
| Failed Revision-10 ruling | `docs/gates/gate0/rulings/2026-09-22-rev9-targeted-review-successor-design-ruling.md`, blob `92d16cfdcb3bf72eb701a51c09c7cbbc5104830b` | preserved failed historical record |
| Revision-11 ruling | `docs/gates/gate0/rulings/2026-09-22-rev10-independent-review-remediation-design-ruling.md`, blob `699fa924bdd9a5a229b44e96e7c9d56aa5728958` | preserved historical candidate/review evidence; not rewritten |
| **Revision-12 successor ruling** | `docs/gates/gate0/rulings/2026-09-22-rr11-owner-approved-dependency-closure-design-ruling.md`, id `GATE0-RR11-OWNER-APPROVED-DEPENDENCY-CLOSURE-DESIGN-RULING-2026-09-22` | formal successor candidate |
| **Owner-approved architecture decision** | `review/gate0-rev8-moderator-convergence-v1@164bec97f720683504bc740c6b4a0abccc85def9`, path `docs/agent-runs/run-20260922-gate0-rev11-independent-review-v1/owner-approved-architecture-decision.md`, blob `0e4bfa5acb8791dbb9c032d7668fb3e2d6a6eada` | separately pinned immutable owner decision; not asserted to be in candidate tree |
| RR11-1 | `review/gate0-rev11-r1-authority-c2-v1@4d3aed7138825f335c1949ed27eb9f270f9178af`, memo blob `07b9b291d310e60e88dc9b6b51f0ea730e1ff33d` | PASS; NB01/NB02 accepted for successor correction |
| RR11-2 | `review/gate0-rev11-r2-measurement-origin-v1@0ed0cb421debac4626c8748d072833edd80cffd9`, memo blob `60652d7889ae3cdb63452b05b0bc843f2c637f47` | BLOCKED only on `RR11-2-F01` |
| RR11-3 | `review/gate0-rev11-r3-policy-privacy-v1@377678169d1ae26c6dfe2741fc656fea81caa0e4`, memo blob `cbece883cb897ec2209c280aa63e4bb9308832b5` | architecture decision requested by `RR11-3-AD-01`; owner decision now supplies it |

### 1.1 Revision identity and history policy

**Current revision:** **REVISION 12 — RR11 OWNER-DECISION REMEDIATION SUCCESSOR**.

Revision 11 is preserved exactly as the immediate frozen review subject. Its independently closed areas
remain inherited; its RR11 findings are repaired forward only. Failed Revisions 8–10 remain preserved and
Revision 7 remains the certified semantic predecessor. No failed or partial review is upgraded or rewritten.

The new Revision-12 successor ruling satisfies the root §6 forward-only formal shape and also closes
`RR11-1-NB01`: the normative formal record and its labelled canonical machine-readable projection carry
the same complete field set, including `supersession_scope`, and Tier/static review requires exact
field/value equality between them.

The explicit owner architecture decision is not claimed to have a cryptographic owner signature. Its
authority is the repository-resolvable explicit owner decision at the immutable commit/path/blob tuple
shown above.

### 1.2 Scope and explicit non-authorization

This specification authorizes no implementation or implementation-plan change/execution, build/sign,
Generation B, live Stage B, provider/model call, network egress, dependency/model download,
protected/archive-media processing, runtime-policy decision, Gate promotion, canonical-main mutation,
Gate-0 controller mutation or destructive cleanup.

Runtime policy remains a separate future pre-execution artifact under `CANONICAL_CONTRACTS.md` §5.
Nothing here is runtime `ALLOW`.

C² is not modified. The owner-approved dependency closure changes only how lawful S1 dependency
membership is verifier-derived before renderer use. Same-S1/unchanged-renderer reproducibility remains
required; C² §28 is not read as a universal requirement that every future lawful generation equal
historical B1.

## 2. Selected architecture, successor design authority, and the `OD_1_B_ONLY` scope

### 2.1 Owner-selected architecture and bounded remediation

A′ remains the surrounding evidence-DAG shape; the complete signed application remains transient through
N5 and prohibited from tracked retention. Revision 12 additionally consumes the explicit owner-selected
dependency architecture:

`G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1`

The owner choice is closed for this remediation. Options B/C and any unapproved fourth architecture are
not reconsidered.

Revision 12 applies only:

- **RD12-01:** verifier-owned exact event-time FFmpeg/FFprobe/Python seed subjects bound to existing S3/S4
  generation identity surfaces;
- **RD12-02:** one deterministic Mach-O dependency fixed-point closure, closed macOS system-domain
  exclusion, global cross-family de-duplication, deterministic family assignment and canonical ordering;
- **RD12-03:** a closed design-authority optional-seed registry; current registry is the empty set because
  repository history proves special handling for `mpg123`/`zstd` but does not retain
  component-specific evidence sufficient to grant either as a required optional entitlement seed;
- **RD12-04:** production oracle/measurer unreachability includes programmatic production interfaces as
  well as configuration/data surfaces;
- **RD12-05:** formal-record projection equality and phase-correct separately pinned authority-object
  resolution;
- **RD12-06:** all independently closed Revision-11 truth conditions and privacy/evidence boundaries are
  preserved.

No new DAG node, retained witness, primitive field, runtime nonce, cryptographic attestation, P19 class or
P20 mode is introduced.

### 2.2 Design-authority chain and applied decisions

The normative design lineage for this successor is:

1. root ruling;
2. B+D1 ruling;
3. Revision-8 convergence ruling;
4. failed Revision-10 ruling (historical only);
5. Revision-11 successor ruling and frozen Revision-11 review subject (historical candidate/review evidence);
6. the three independently pinned RR11 review memos;
7. the explicit owner decision
   `GATE0-RR11-DEPENDENCY-CLOSURE-OWNER-DECISION-2026-09-22` at
   `164bec97f720683504bc740c6b4a0abccc85def9` /
   `docs/agent-runs/run-20260922-gate0-rev11-independent-review-v1/owner-approved-architecture-decision.md` /
   `0e4bfa5acb8791dbb9c032d7668fb3e2d6a6eada`;
8. current Revision-12 successor ruling
   `docs/gates/gate0/rulings/2026-09-22-rr11-owner-approved-dependency-closure-design-ruling.md`.

The separately pinned owner decision is resolved at its own immutable repository commit; it is not
pretended to be in the Revision-12 candidate tree. Future controller authority resolution is a third,
later phase (§7).

| Decision family | Revision-12 application |
|---|---|
| historical DR-1/DR-2/DR-9 | OD-1(a)/B1 historical state preserved; future universal-B1 role formally superseded |
| DR-3 / `OD-6` | Tier-1 must verify before Generation B |
| DR-5 / `OD-9` | privacy-reduced tracked projection only; complete app not retained |
| DR-6 / `OPEN-B2` | generation-scoped only; no standing runtime authority |
| DR-10 / B+D1 | existing S9 primitive; P3a/P3b/P4 truth unchanged |
| AD-R8-01..03 | N5 subject, generation root, P19/P20 structure preserved |
| AD-R9-01 + RD11-03/04 + RD12-04 | exact same production post-measurement core; fixed private leaf primitive; production-unreachable test oracle; single-use closure |
| AD-R9-02 + RD11-01 | `OD_1_B_ONLY` fixed by formal successor |
| AD-R9-03 + RD11-05/06 + RD12-01/02/03 | expected policy and dependency inventory verifier-derived; deterministic seed/graph/family/order contract; type-strict equality |
| AD-R9-04 | generation isolation and canonical role paths preserved |
| AD-R9-05 + RD11-02 + RD12-05 | deterministic arm (d); candidate/pinned/future-controller phases separated |
| owner decision `GATE0-RR11-DEPENDENCY-CLOSURE-OWNER-DECISION-2026-09-22` | exact architecture `G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1`; no implementation/runtime authority |

### 2.3 `OD_1_B_ONLY` is fixed design, not runtime branching

There are no S5/S6 nodes, A/B selector, baseline field, `od_1_reading`, runtime authority election or
OD-1(a) fallback.

Historical B1
`c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`
remains historical evidence only, never a future pass condition. The future baseline remains
`VERIFIER_DERIVED_ENTITLEMENT_POLICY_CLOSURE_V1`.

### 2.4 Provenance stated honestly

The explicit owner decision is repository-resolvable at the separately pinned tuple in §2.2. Supported
claim: an explicit owner-approved architecture/specification direction was durably recorded and is
repository-resolvable. No cryptographic owner attestation is claimed.

Design authority, independent review, later owner approval of this successor, runtime policy,
implementation authorization and execution authorization remain separate acts.

## 3. Artifact model

### 3.1 Nodes

`S0`…`S13` are retained from the architecture authority, **minus the two `OD-1(b)`-only nodes `S5` and
`S6`, which this revision does not define.** Every node has exactly one creating stage and exactly one owner. Every node
names at least one consumer in its own `TABLE-NODES` row; for the terminal retention surface `S13` those
consumers are the tracked run ledger and later audits, resolved by path. Rank is the dependency position (§4.3).

| ID | Semantic name | Purpose | Created at | Owner | Identity / digest home | Rank | Named consumer(s) |
|---|---|---|---|---|---|---|---|
| `S0` | `HISTORICAL_HEAD` | pre-existing substantive head plus Generation A's sealed terminal record; ancestry anchor | by reference | repository history | its commit SHA | 0 | `S7` (parent), `S10` (named commit) |
| `S1` | `EFFECTIVE_RENDER_INPUT_SNAPSHOT` | verifier-produced deterministic canonical privacy-minimal projection of **exactly** renderer-effective inputs, including effective write root and verifier-derived dependency inventories; all paths obey §12.2 | `N2` | **verifier** | bytes pinned in `S7`; N5 anchor digest in `S11`; N4a renderer-handoff commitment in `S9` | 1 | `S2`, `S7`, `S9`, `S11`, `S12` |
| `S2` | `RENDERED_ENTITLEMENTS` | the exact rendered entitlement bytes intended for signing | `N2` | producer | bytes pinned in `S7`; N5 anchor digest recorded in `S11`; N4a signer-handoff commitment and sealed-payload binding retained in `S9` | 2 | `S7`, `S9`, `S11`, `S12` |
| `S3` | `RUN_CONFIG` | exact `argv`; the **declared** output root and its **closed-vocabulary provenance token**; `execution_mode`; `target_safety_validation_ref`; and the **echoed** verifier-derived authority tuple. `S3` carries **no** copy, digest, path reference or subtree of `S1` (§4.5) | `N2` | producer | bytes pinned in `S7`; digest recorded in `S11` | 1 | `S7`, `S11` |
| `S4` | `SOURCE_IDENTITY` | **pre-build, bundle-independent** tool/source blobs and version identity, plus the **pre-build declared** signing-policy values (bundle identifier, and the signing-identity policy the renderer and signer consume). **No post-build value may appear in `S4`** (§12.4) | `N1` | producer | bytes pinned in `S7`; digest recorded in `S11` | 1 | `S7`, `S11` |
| `S7` | `PREBUILD_ANCHOR` — commit `A` | content-addressed commit of the immutable pre-build set | `N3` | producer (commit creation only; content is `S1`…`S4`) | its own commit SHA, assigned by the container; no path inside its tree records it | 3 | `S9` (parent), `S13` (parent and contains bytes), `S10` |
| `S9` | `SIGNED_BUILD_OUTPUT_EVIDENCE_SEAL` — commit `B` | the privacy-reduced projection of the build output `N4a` produced, plus the durable verifier-owned `n4a_boundary_primitive` event commitments; commit `B` is the **durable repository seal/projection and identity anchor**, not N5's operational `codesign` subject | `N4b` | **verifier** | its own commit SHA is recorded forward in `S10` (`TABLE-EDGES` row 23); `identity.json` carries the pre-`B` `SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY` and verifier-owned `n4a_boundary_primitive`; `S10` remains the forward-only home for `B` commit/tree/member identities; §8.6 | 4 | `S11`, `S13` (parent), `S10` |
| `S8` | `S8_VERIFIER_EXTRACTION_BYTES` | **the exact verifier-derived operational entitlement extraction bytes captured at N5 from the transient sealed signed application produced by this generation's N4a**, retained byte-exact | `N5` | **verifier** | digest recorded in `S10`; bytes and digest retained in `S13`'s tree | 5 | `S11`, `S12`, `S13` |
| `S11` | `VERIFICATION_RECORD` | predicate results; anchored-set re-check; authority echo-coherence result; **`VERIFIER_DERIVED_ENTITLEMENT_POLICY_CLOSURE_V1` application/result**; the gate record; the design-record record required by `P17` | `N6a` | producer | digest recorded in `S10` | 6 | `S10`, `S12`, `S13` |
| `S12` | `REPRODUCIBILITY_ATTESTATION` | deterministic re-render proof; non-vacuity controls | `N6b` | producer | digest recorded in `S10` | 7 | `S10`, `S13` |
| `S10` | `RESULT_MANIFEST` | **the post-seal identity home** — `B`'s commit SHA, `B`'s tree SHA and the member blob ids — created **last** among result artifacts; self-excluding | `N6c` | producer | self-excluding; integrity comes from `S13`'s tree | 8 | `S13` |
| `S13` | `EVIDENCE_PACKAGE` — commit `E` | pure-addition descendant of `S7`; the retention and audit surface | `N7` | producer | content-addressed commit SHA, recorded forward only in the tracked run ledger | 9 | the tracked run ledger and later audits (by path) |

**Canonical anchor-digest homes and N4a event commitments are distinct.** `S1`…`S4` are pinned by
the `S7` commit; the verifier's **N5 anchor-digest records** for those artifacts are recorded in `S11`,
and `S10` is not a second anchor-digest home for them. The `S12 ⟸ S2` `RECORDS_DIGEST` relation names
the canonical `S11` digest for reproducibility accounting. Revision 12 preserves the two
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
historical runtime branch-selection nodes `S5` (`OWNER_RULING`) and `S6` (`OWNER_DELTA`) remain **not defined**. Revision 12 is OD-1(b)-only by design authority, not by a runtime branch or selector; those historical nodes remain preserved by reference only (§2.3). `S7`'s Git tree **is** the anchor manifest, so no separate manifest artifact is defined.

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
| Load-bearing machine-readable tables | **9** | row count of the table directory in §17 (each row names one stable table id) | `V-15` |

---

## 4. Stage order, rank model, and the explicit edge table

### 4.1 The nine stages

| Stage | Action | Writes | Fails closed on |
|---|---|---|---|
| **N0** | Record `S0` (pre-existing head plus Generation A's sealed terminal record), by reference | nothing | — |
| **N1** | Freeze `S4`, then verify the **verifier-derived authority tuple** of §7.2 and record the generation's echo-coherence result | `S4` | `AUTHORITY_ECHO_MISMATCH` |
| **N2** | Under `VERIFIER_MATERIALIZED_CANONICAL_ROOT_V1` + `G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1`, verifier resolves S3/S4-coherent event-time seeds, derives dependency membership/cardinality/family/order by the closed Mach-O fixed-point contract, lawfully materializes fixed/indexed roles, constructs and freezes verifier-produced `S1`, renders `S2` from `S1` only, writes `S3`; producer-proposed dependency universes/lists are never authoritative | `S1`, `S2`, `S3` | `RENDER_INPUT_NOT_FROZEN`, `OUTPUT_ROOT_AMBIGUOUS`, `GENERATION_IDENTITY_COLLISION`, `DEPENDENCY_INVENTORY_DERIVATION_INVALID` |
| **N3** | Freeze `S7` (commit `A`, parent `S0`) adding **exactly** `{S1,S2,S3,S4}`; re-read every anchored path from the commit object | `S7` | `PREBUILD_ANCHOR_NOT_FROZEN` |
| **N4** | Build/sign through the verifier-owned immutable handoff boundary: measure the exact `S1` renderer handoff and exact `S2` signer-entitlement handoff (SHA-256 plus octet count), pass those same immutable byte objects onward, then seal in sub-order `N4a ≺ N4b` (§4.2) | `S9` (the destination is scratch, never a tracked path) | `RENDER_INPUT_NOT_FROZEN`, `SIGNING_ENTITLEMENTS_NOT_FROZEN`, `SIGNING_IDENTITY_DRIFT`, `BUILD_OUTPUT_SEAL_NOT_FROZEN`, `SEAL_PROJECTION_ELISION_INVALID` |
| **N5** | Verifier measurement on two explicit surfaces: operational `codesign -d --entitlements :-` extraction from the verifier-owned transient sealed signed application produced by this generation's N4a, plus repository-object re-reads from durable commit `B`; capture exact `S8`, retain its digest, evaluate exact signed-payload binding, `VERIFIER_DERIVED_ENTITLEMENT_POLICY_CLOSURE_V1`, and entitlement-key closure | `S8` | `SIGNED_BYTES_NOT_VERIFIER_DERIVED`, `FROZEN_EVIDENCE_MUTATED_BY_BUILD`, `ENTITLEMENT_POLICY_CLOSURE_DIVERGENCE`, `ENTITLEMENT_ALLOWLIST_VIOLATION` |
| **N6** | Result artifacts in sub-order `N6a ≺ N6b ≺ N6c` (§4.2) | `S11`, `S12`, `S10` | `ANCHOR_DIGEST_NOT_RECORDED`, `POLICY_CLOSURE_RESULT_NOT_RECORDED`, `RENDER_NOT_BYTE_REPRODUCIBLE`, `REPRODUCIBILITY_PROOF_VACUOUS`, `RESULT_MANIFEST_NOT_FINAL`, `AUTHORITY_CONSUMPTION_NOT_RECORDED` |
| **N7** | Commit `S13` `EVIDENCE_PACKAGE`, parent `S9` | `S13` | `EVIDENCE_PACKAGE_NOT_ADDITIVE`, `EVIDENCE_NOT_RETAINED`, `EVIDENCE_REFERENCE_UNRESOLVED` |
| **N8** | Generation-B execution gate — the eligibility precondition of §14 | nothing | `GENERATION_B_TIER1_GATE_UNMET` |

**That table is `TABLE-STAGES`.** `N8` creates no artifact and produces no evidence; it is an explicit, named,
mechanically evaluated precondition, so that "Generation B must not execute" is a checkable statement
rather than a sentence in a document. It is evaluated **before entry** to any Generation-B lifecycle and
**re-asserted before `N7`**.

### 4.2 Sub-stages

| Sub-stage | Artifact | Constraint |
|---|---|---|
| `N4a` | (the verifier-owned transient sealed signed application) | **BUILD/SIGN + ORIGIN-PRESERVING MEASURE-AND-HANDOFF.** One production boundary entry point owns both governed handoffs; each S1/S2 handoff has exactly one governed call site to one fixed private internal measurement primitive. No production caller supplies/selects that primitive. Its return enters the same production post-return `measurement result => continuity state => capability` core in test and production. Tier-1 may substitute only that exact private leaf inside the test process; the oracle remains outside production. After return no branch may depend on test/oracle/measurer/environment/build/provider/runtime-adapter/config/helper discriminators, and no alternate scalar source/recomputation may exist. Same immutable object proceeds onward. Capability is opaque, invocation-bound, verifier-private, single-use, unretained and not a node. Failure closes under existing P3a/P4 codes and emits no S9. |
| `N4b` | `S9` `SIGNED_BUILD_OUTPUT_EVIDENCE_SEAL` | **SEAL.** Accept only the fresh capability from the immediately preceding production boundary and serialize its four values once. Copies share one consumption state: duplicate/current copy, second use after success and stale duplicate all fail. N4b has no oracle awareness, scalar/recompute/metadata channel or selectable measurer. Production surfaces expose no measurer selector through configuration/data **or programmatic production interfaces** (§8.1); row 5 and `TABLE-TIER1-ADVERSARIAL-MATRIX` mechanically falsify callable/DI/setter/factory/registry/callback/global/import-selector variants. Oracle is capability evidence only, never Generation-B config/retained/event evidence. |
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
intact and contiguous. `V-3` checks the declared group count against this complete rank-group statement, and `V-4`/`V-5` check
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
| **P3b** | **Capture-boundary coherence — exact canonical write role.** **Truth condition unchanged:** the effective write root from the actual frozen `S1` is exactly the verifier-assigned `roots.output` canonical role of §12.2, resolves uniquely, and agrees with `S3`'s declared root and provenance token. Later repository-only verification first establishes the `N4a` renderer-handoff binding to exact `S1` under `P3a`; then it parses that exact canonical write role from retained `S1`, reads `S3` from the **same parent `S7`**, and reruns the existing unique-resolution / declared-root / provenance-token comparison. No `S9 ⟸ S3` dependency and no root-specific duplicate primitive field is created | `N2`, `N4a`, `N5` | `MACHINE_REQUIRES_TIER1` | `OUTPUT_ROOT_AMBIGUOUS` |
| **P4** | **Sign-time byte binding.** **Truth condition unchanged:** the exact signer-handoff entitlement bytes equal frozen `S2` byte-for-byte, and the renderer consumed frozen `S1`. At `N4a` the verifier-owned boundary measures SHA-256 + octet count over the exact immutable `S2` object actually handed to the signer; `N4b` retains those values in the N4a primitive. Later repository-only verification compares `signer_entitlements_sha256` and `signer_entitlements_octets` against exact `S2` in parent `S7` and also requires the `P3a` renderer-input binding. It does not infer signer input from the final signed output | `N4a` | `MACHINE_REQUIRES_TIER1` | `SIGNING_ENTITLEMENTS_NOT_FROZEN` |
| **P5a** | **Seal freeze.** Commit `B` exists with `parent(B) = S7` and tree equal to `S7`'s tree plus exactly the projection paths, and every projection member re-read from the commit object equals the sealed bytes | `N4b` | `MACHINE_REQUIRES_TIER1` | `BUILD_OUTPUT_SEAL_NOT_FROZEN` |
| **P5b** | **Post-seal identity home.** `S10` records `B`'s commit SHA, `B`'s tree SHA and the member blob ids. **No member of `B`'s own tree carries `B`'s own SHA or tree SHA** (§8.6) | `N6c` | `MACHINE_REQUIRES_TIER1` | `SEAL_IDENTITY_HOME_INCOMPLETE` |
| **P6** | **Verifier-derived event-time extraction binding.** N5's operational `codesign -d --entitlements :-` subject is exactly the verifier-owned, generation-scoped, transient sealed signed application produced by this generation's N4a. No caller-supplied argument, producer-authored path, commit-B path reconstruction or alternate bundle may select it. Commit `B` remains the durable privacy-reduced seal/projection and identity anchor for repository-only checks; it is not the operational `codesign` subject | `N5` | `MACHINE_REQUIRES_TIER1` | `SIGNED_BYTES_NOT_VERIFIER_DERIVED` |
| **P7** | **Verifier-derived entitlement-policy closure.** Exact frozen S1 is a verifier-produced canonical projection whose dependency membership/cardinality/family/order was independently derived under `G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1` before freeze. Expected policy derives from canonical S1 roles + frozen renderer/schema semantics, never S2/S8/bundle/producer/config/discovery metadata. `parsed(exact S8)` must equal expected policy under **type-strict plist semantics**: Boolean is Boolean (`true` ≠ numeric `1`), arrays remain arrays with renderer-defined order, strings compare exactly after governed path normalization, no scalar/collection coercion, exact key/value sets. Path/key/type widening fails | `N5`; later retained S1+S8 audit | `MACHINE_REQUIRES_TIER1` | `ENTITLEMENT_POLICY_CLOSURE_DIVERGENCE` |
| **P8** | **Exact `S8` retention.** The exact `S8_VERIFIER_EXTRACTION_BYTES` captured at `N5` from the lawful transient event-time subject are retained byte-exact in `S13`'s tree, and `parsed(S8) == parsed(EMBEDDED_ENTITLEMENT_PAYLOAD)`. The payload-to-`S8` **transformation** is optional/extra/non-load-bearing and is not a gate (§8.4) | `N5`, `N7` | `MACHINE_REQUIRES_TIER1` | `S8_NOT_RETAINED_EXACTLY` |
| **P9** | **Policy-closure result completeness.** `S11` records application/result of `VERIFIER_DERIVED_ENTITLEMENT_POLICY_CLOSURE_V1` for this generation, including predicate id/result and the governing successor design-record identity. The record is a **RESULT surface**, never primitive event evidence and never an expected-policy input | `N6a` | `MACHINE_REQUIRES_TIER1` | `POLICY_CLOSURE_RESULT_NOT_RECORDED` |
| **P10** | **Entitlement key closure.** Every key in the verifier-derived extraction is in `PERMITTED_ENTITLEMENT_KEYS`, and no `PROHIBITED_ENTITLEMENT_KEYS` key is present | `N5` | `MACHINE_REQUIRES_TIER1` | `ENTITLEMENT_ALLOWLIST_VIOLATION` |
| **P11** | **Signing-identity derived-value drift.** The **pre-build declared** values in `S4` (bundle identifier and signing policy) equal the verifier's own re-read of the sealed bundle, and the **post-build** derived values live only in the seal's `identity.json`, never in `S4`. The team identifier's status is fixed by the single normative privacy rule of §12.4 and is not restated here; no human-readable field participates | `N4a`, `N5` | `MACHINE_REQUIRES_TIER1` | `SIGNING_IDENTITY_DRIFT` |
| **P12** | **Seal projection integrity.** Every superblob member is retained byte-exact or elided-with-digest, and every elided member's recorded digest equals its slot or declared derived binding. **In the supported seal schema (`nSpecialSlots = 7`), the two unbound special slots −4 and −6 are additionally required to be all-zero entries carrying no object binding; a non-zero −4 or −6 is outside the supported projection contract and fails this predicate** (§8.3, §8.7) | `N4b`, `N5` | `MACHINE_REQUIRES_TIER1` | `SEAL_PROJECTION_ELISION_INVALID` |
| **P13** | **Privacy projection scan.** No **declared or textual** retained member — and no elided member's recorded name — contains a forbidden personal-data field class (§12.4). The opaque `CodeDirectory` byte blob is out of scope of this scan by construction, because it cannot be elided and is the identity pre-image | `N4b`, `N5` | `MACHINE_REQUIRES_TIER1` | `SEAL_PROJECTION_PRIVACY_VIOLATION` |
| **P14** | **Reproducibility byte equality.** A re-render from `S1` is byte-identical to `S2` | `N6b` | `MACHINE_REQUIRES_TIER1` | `RENDER_NOT_BYTE_REPRODUCIBLE` |
| **P15** | **Reproducibility non-vacuity.** An effective-field perturbation diverges; a non-effective perturbation does not | `N6b` | `MACHINE_REQUIRES_TIER1` | `REPRODUCIBILITY_PROOF_VACUOUS` |
| **P16** | **Result finalization order.** `S11 ≺ S12 ≺ S10`; `S10` excludes itself and `S13`'s commit SHA | `N6a`–`N6c` | `MACHINE_REQUIRES_TIER1` | `RESULT_MANIFEST_NOT_FINAL` |
| **P17** | **Design-record record.** S10/S11 record the current Revision-12 successor id and SHA-256 of exact authority bytes resolved at the future N1 controller evaluation through P19(d), plus provenance acknowledgement. The candidate-time chain distinguishes candidate-lineage records from separately pinned immutable owner/reviewer authority objects. Candidate/reviewer/moderator refs never substitute for future controller evaluation. P17 is record honesty, not runtime authority | `N1` pre-check, `N6c` | `MACHINE_REQUIRES_TIER1` | `AUTHORITY_CONSUMPTION_NOT_RECORDED` |
| **P18a** | **Anchor byte equality.** For every path in the closed anchor set, `sha256(worktree) == sha256(git cat-file -p S7:p)`; the anchor commit exists with the required parent and exact added set | `N3` | `MACHINE_REQUIRES_TIER1` | `PREBUILD_ANCHOR_NOT_FROZEN` |
| **P18b** | **Frozen-evidence immutability.** Every anchored path still equals its bytes in `S7` after the build | `N5` | `MACHINE_REQUIRES_TIER1` | `FROZEN_EVIDENCE_MUTATED_BY_BUILD` |
| **P18c** | **Anchor digest recording.** `S11` records each anchored input's digest | `N6a` | `MACHINE_REQUIRES_TIER1` | `ANCHOR_DIGEST_NOT_RECORDED` |
| **P19** | **Reference closure.** Every declared reference resolves to exactly one arm of §9.4, with the reference class tagged | `N5`, `N6c`, `N7` | `MACHINE_REQUIRES_TIER1` | `EVIDENCE_REFERENCE_UNRESOLVED` |
| **P20** | **Retention closure.** Every recorded evidence value — every digest, and every commit, tree or blob identity — recorded in this generation's own artifacts (`S8`, `S9`, `S11`, `S12`, `S10`) is assigned by the **verifier** to exactly one applicable retention mode declared by §9.5 and satisfies it: **A** `RETAINED_OBJECT` — the referenced object/pre-image resolves through the applicable §9.4 retained-object arm; or **B** `RETAINED_SEAL_TIME_MEASUREMENT_ONLY` — the measurement record itself resolves to the retained `S9`/`S13` evidence surface, while the underlying pre-image is explicitly and lawfully unretained. No artifact field, label or narrative selects a mode. **Recorded slot state is not a recorded evidence value:** the all-zero unbound special-slot entries −4 and −6 of the supported seal schema (§8.3) are recorded structural slot state, bind no referenced object and carry no pre-image identity, and are therefore **outside this predicate's domain** — neither a Mode A object nor a Mode B measurement, with no third mode created for them. `EVIDENCE_NOT_RETAINED` fires when a value satisfies neither mode | `N7` | `MACHINE_REQUIRES_TIER1` | `EVIDENCE_NOT_RETAINED` |
| **P21** | **Additive package.** `git diff --diff-filter=MDRT --name-only` is empty for `S7`..`S9`, `S9`..`S13` and `S7`..`S13`, and every `S7`/`S9` path is byte-identical in `S13`'s tree | `N7` | `MACHINE_REQUIRES_TIER1` | `EVIDENCE_PACKAGE_NOT_ADDITIVE` |
| **P22** | **Tier-1 gate (aggregate).** The truth condition remains the conjunction of prerequisite rows 1–18 of `TABLE-TIER1-GATE`. For **pre-entry eligibility**, rows 2 and 4 contribute their verifier-bound capability arms only; this proves the implementation can enforce the handoff laws and does **not** claim that a future `N4a` event occurred. For a generation-specific re-assertion before `N7`, and for later audit of retained generation evidence, rows 2 and 4 additionally satisfy their retained-event-evidence arms from `S9` + parent `S7`. A capability result and a generation-specific event result may never be substituted for or mixed with one another as though they were the same observation. Row 19 records this phase-aware conjunction | before entry, re-asserted before `N7` | `MACHINE_REQUIRES_TIER1` | `GENERATION_B_TIER1_GATE_UNMET` |
| **P23** | **Gate-coverage closure.** Every `MACHINE_REQUIRES_TIER1` predicate of `TABLE-PREDICATES` **other than the coverage predicate `P23` itself** is named by at least one `TABLE-TIER1-GATE` row. `P23`'s own coverage obligation is discharged by row 20 of that table, the single closure row, which names `P23`; the domain therefore excludes `P23` so that the coverage predicate is never its own coverage obligation | before entry, re-asserted before `N7` | `MACHINE_REQUIRES_TIER1` | `GATE_COVERAGE_INCOMPLETE` |
| **P24** | **Envelope-reference acceptance.** `S3`'s `execution_mode` and `target_safety_validation_ref` are present and are accepted by the governing C² rev-6 / rev-9 envelope checks; this design binds them to the governing contract, not to a branch of its own | `N2`, `N5` | `MACHINE_REQUIRES_TIER1` | `ENVELOPE_REFERENCE_NOT_ACCEPTED` |
| **P25** | **Verifier-derived S1 dependency provenance, closure and privacy.** Before S1 freeze the verifier resolves exact governed FFmpeg/FFprobe/Python seed subjects against S3/S4, applies the closed `G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1` Mach-O fixed-point algorithm, applies the closed optional-seed registry, system exclusion, global de-duplication, deterministic family assignment and UTF-8 bytewise canonical-source-identity ordering, then materializes canonical roles. Unresolved/ambiguous seed or edge, `@rpath` ambiguity, required optional-seed failure, family ambiguity, outside-domain target, unlawful materialization, open-ended host scan, producer population change, or raw/private discovery retention fails closed. Later audit may verify retained S1 but may not claim historical host graph re-observation | `N2`–`N7`; later retained audit | `MACHINE_REQUIRES_TIER1` | `DEPENDENCY_INVENTORY_DERIVATION_INVALID` |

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
artifact (no path is written at two stages); **I-6** **no runtime baseline selector** (OD-1(b) is fixed by successor design authority; no producer, owner-field, policy-field or generation artifact can select historical B1, OD-1(a), or another baseline; `VERIFIER_DERIVED_ENTITLEMENT_POLICY_CLOSURE_V1` is unconditional for future Generation-B eligibility);
**I-7** no future reference (no artifact's bytes depend on a later **rank** — ranks are finer than stages,
so this also governs the `S2 ⟸ S1` order inside `N2`); **I-8** verifier-derived security truth;
**I-9** two-surface measurement discipline: N5 operational `codesign` observes only the verifier-owned transient sealed signed application produced by the current N4a, while later repository-only checks use only the retained subjects that actually exist in `B`/`S13`; neither surface is substituted for the other; **I-10** byte/semantic discipline
(§11); **I-11** evidence minimization (§12.1); **I-12** no unbound normative field (every field of every
declared schema in this document is consumed by a named predicate or by a named stage obligation).

---


## 7. Authority model — verifier-derived values and producer echoes

### 7.1 Three distinct authority-resolution phases

**Phase A — candidate-lineage static objects.** Static review resolves objects actually present at the
Revision-12 candidate SHA from that exact candidate tree. This includes the current specification, the new
Revision-12 ruling, and predecessor repository objects that are present at that SHA. Their existence is
not inferred from another branch.

**Phase B — separately pinned immutable repository authority/review objects.** Objects that live on
separate branches are resolved only from their explicit immutable commit + repository path + required blob
tuple. The owner-decision tuple is fixed in §2.2. The RR11 reviewer memos are likewise resolved at their
individually pinned heads. Such an object is never described as being “on candidate lineage” unless the
repository ancestry/tree actually establishes that fact.

**Phase C — future integrated-controller evaluation.** Only after independent review, later owner approval
and integration may a future evaluator freeze the then-governing Gate-0 controller commit as
`base_controller_commit`. No candidate, reviewer, moderator, sibling, mutable worktree or symbolic
“latest” ref substitutes for that future commit.

### 7.2 Future verifier-derived authority tuple

At the future post-integration evaluation point, before N1:

| Term | Source | Producer may |
|---|---|---|
| `base_controller_commit` | exact governing Gate-0 controller commit frozen at evaluation | echo only |
| `applicable_spec_blob` | exact spec blob at that commit | echo only |
| `applicable_plan_blob` | `git rev-parse <base_controller_commit>:docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md` | echo only |
| `design_record_blob` | exact blob at `<base_controller_commit>:docs/gates/gate0/rulings/2026-09-22-rr11-owner-approved-dependency-closure-design-ruling.md` | echo only |
| `generation_ordinal` | one plus distinct committed generation identities reachable from evaluation point | echo only |

P19 arm (d) remains exactly
`(authority_ref, repository_path, blob_id, commit_id, strict_ancestry, decision_record_id)`:

1. `repository_path` is the Revision-12 ruling path;
2. `authority_ref` names that path;
3. `commit_id = base_controller_commit`, never candidate/reviewer/moderator/sibling/later ref;
4. `blob_id` resolves from exact `commit_id:repository_path`;
5. `strict_ancestry` requires one N1 controller resolution, equality to `commit_id`, successful
   ancestry test and re-confirmed equality;
6. parsed id must equal
   `GATE0-RR11-OWNER-APPROVED-DEPENDENCY-CLOSURE-DESIGN-RULING-2026-09-22`;
7. the candidate-time/static authority check has already resolved the root, B+D1, Revision-8,
   failed-Revision-10 and Revision-11 historical rulings plus the separately pinned owner decision and
   RR11 evidence; P19(d) does not pretend those separate pinned objects were newly integrated.

The current pre-integration controller is not claimed to contain this ruling.

### 7.3 Candidate/review-time static check

Candidate-lineage verification resolves the candidate's exact specification and new ruling and verifies
the ruling's full normative formal field table. The labelled canonical machine-readable projection must
have **exactly the same field-name set and values** as that formal table; omission of
`supersession_scope` or any other formal field fails the static check. `supersedes` must name
`GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20`.

Separately pinned verification resolves the owner decision at exactly
`164bec97f720683504bc740c6b4a0abccc85def9` +
`docs/agent-runs/run-20260922-gate0-rev11-independent-review-v1/owner-approved-architecture-decision.md` +
`0e4bfa5acb8791dbb9c032d7668fb3e2d6a6eada`, and resolves each RR11 memo at its declared immutable
head/path/blob tuple.

The frozen recovery plan must remain
`827ad4e19f56812562dc93376a36f33204800a8d`.

Unavailable until future integration: deriving a Generation-B `base_controller_commit` that contains
the Revision-12 ruling. No candidate/reviewer/moderator ref substitutes.

### 7.4 S3/S4 seed locators, echoes and producer boundary

Future S3 echoes authority tuple/generation values plus its existing producer fields. Tool/runtime path
values in S3/argv may be **candidate locators only**; they never define entitlement identity or population.

S4 remains the pre-build, bundle-independent home for exact tool/source blob and version identity. P25
requires the verifier-resolved FFmpeg, FFprobe and Python executable identities to agree exactly with the
governed S4 identities and to be coherent with the S3 execution configuration. A mutable alias that
resolves to a different or ambiguous version-specific subject, or a configured locator that disagrees with
S4, makes the generation ineligible.

Producer does not author S1, dependency membership/cardinality/order, seed identity, family assignment,
optional-seed population, canonical-role assignment, authority tuple, expected policy, retention mode,
historical baseline or oracle/measurer selection.

`OD_1_B_ONLY`, `G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1` and
`VERIFIER_DERIVED_ENTITLEMENT_POLICY_CLOSURE_V1` are verifier/design constants, not artifact selectors.

## 8. The build-output seal


### 8.1 `N4a` — exact production post-measurement core and test-only leaf oracle

Exactly one production measure-and-handoff boundary entry point owns both handoffs; each exact S1/S2
handoff has one governed leaf measurement call site. The governed production boundary contains one fixed
**private internal leaf measurement primitive**. No production caller selects, replaces or supplies that
primitive. The primitive return enters one and only one production post-return core:

`measurement return => invocation-private continuity state => N4A_TO_N4B_SAME_INVOCATION_CONTINUITY`.

Test and production invoke the same boundary, call site and post-return code identity. Tier-1 may
instrument/monkeypatch **only that exact private leaf primitive and only inside the test process**. The test
oracle implementation remains outside the production surface. The exact immutable handoff object,
production boundary entry point, governed call site and post-return core remain production objects/code;
the test may not swap a handoff object, boundary, core or capability constructor.

After the primitive returns, neither control flow nor data flow may branch on test mode, oracle identity,
measurer type, environment, build feature, provider type, runtime adapter, feature/config switch, strategy
or helper. No alternate scalar source, recomputation, metadata interception or second constructor exists.

Tier-1 must mechanically prove same-code identity and include mutations that introduce (a) test/production
path split, (b) post-return recomputation, and (c) alternate scalar helper; each mutation must fail.

**Production unreachability has two mandatory negative-inspection domains.**

**A — configuration/data surfaces:** production CLI; environment; artifact/schema; runtime-policy;
producer fields; build/runtime-adapter configuration; feature/config switches.

**B — programmatic production interface surfaces:** function/method signatures; constructor parameters;
callable/dependency-injection parameters; setters; mutators; factories; registries; plugin/provider maps;
callbacks/hooks; strategy objects; public or internal production APIs accepting a measurer/helper;
production module-loader/import hooks; production-accessible mutable globals containing a measurer/helper;
generic production configuration objects carrying callable/helper identity; dynamic production dispatch
tables; and any equivalent production-reachable selector.

Production `src/` and `scripts/` must expose no governed way to choose the measurement primitive through
either domain. Tier-1 must scan both domains and must include at minimum mutations equivalent to:

- `measure_and_handoff(..., measurer=...)`;
- `set_measurement_primitive(fn)`;
- `MEASURER_REGISTRY[...]`.

Each mutation must make the negative inspection fail. This contract does not claim arbitrary malicious
source editing is impossible; it closes governed production interfaces.

The four retained primitive values remain exactly renderer SHA/octet and signer-entitlement SHA/octet.
No new field, witness, node, nonce or cryptographic attestation is introduced. Sentinel success is
implementation-capability evidence only, never evidence that N4a/Generation B occurred.

### 8.2 `N4b` — one-shot seal act and closed primitive

Production N4b accepts only the fresh capability from the immediately preceding production boundary.
All references/copies share one consumption state; exactly one use may succeed. Duplicate/current copy,
second use after successful consumption, and stale duplicate after original consumption all fail before B.

N4b has no oracle awareness, public/production scalar constructor, recomputation path, cached/prior handle,
alternate helper or producer/build/runtime-adapter source. It serializes the four values once, builds the
privacy-reduced projection and commits B with `parent(B)=S7`.

`identity.json.n4a_boundary_primitive` remains closed:

| Field | Meaning |
|---|---|
| `format` | `N4A_BOUNDARY_PRIMITIVE_V1` |
| `renderer_input_sha256` | exact governed S1 measurement-call return |
| `renderer_input_octets` | matching octet return |
| `signer_entitlements_sha256` | exact governed S2 measurement-call return |
| `signer_entitlements_octets` | matching octet return |

No sixth field, oracle marker/sentinel, selector, path, capability token or self-dependent identity is
authorized. Test instrumentation changes only leaf returns; N4b has no test branch.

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
| | **Total including the revised `identity.json`** | **`NOT_OBSERVED`** | no authorized canonical Revision-12 manifest instance exists from which to compute a lawful current byte total; no hypothetical manifest size or total is promoted to `MEASURED`. The zlib-level-6 figure for members 1–7 alone remains `NOT_OBSERVED` as a compression observation |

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


### 8.4 `S8` — exact retained verifier extraction and historical-B1 boundary

`EMBEDDED_ENTITLEMENT_PAYLOAD` is the payload of the retained Entitlements blob in B. The CodeDirectory
special slot −5 binds the complete Entitlements blob; the payload is transitively bound as its suffix.

The lawful N5 operational `codesign -d --entitlements :-` subject is the exact verifier-owned,
generation-scoped, transient sealed signed application produced by the current N4a lifecycle. It remains
under verifier control through N5, is never selected by a caller/producer, is not commit B and is not a
tracked complete-app evidence home.

`S8_VERIFIER_EXTRACTION_BYTES` is the exact byte slice captured at N5 under the already-frozen operational
extraction rule; those exact bytes are retained byte-for-byte in S13. P8 keeps two distinct duties:

1. exact S8 byte retention; and
2. `parsed(S8_VERIFIER_EXTRACTION_BYTES) == parsed(EMBEDDED_ENTITLEMENT_PAYLOAD)`.

Revision 12 does **not** infer exact S8 bytes from the payload and does not make a payload→S8 transform
load-bearing.

**Historical B1 evidence is preserved, but no longer a future predicate.** On the preserved historical
fixture, the historical S8 extraction was measured as 768 bytes with SHA-256

`c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`.

That is truthful historical evidence and remains auditable wherever the historical retained bytes exist.
It is **not** the Revision-12 expected digest for every future generation and is not consumed by P7, P9,
N8 or a runtime selector.

Future anti-widening is instead §10.3's
`VERIFIER_DERIVED_ENTITLEMENT_POLICY_CLOSURE_V1`: independently derive the expected semantic policy from
exact frozen S1 + closed canonical roles + frozen renderer/schema semantics, then compare the parsed exact
S8 policy against that expected policy. P8 separately proves the observed S8 is the policy embedded in the
signed subject.

The previously demonstrated payload-to-S8 exact transformation remains optional historical extra evidence
only. It is not a Generation-B gate, not a policy-closure satisfier and not a substitute for retaining
exact S8.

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
| `INDEPENDENTLY_RE_VERIFIABLE_FROM_RETAINED_BYTES` | the CodeDirectory identity `sha256(CodeDirectory)`; the 16 code slots recomputed against the retained code region; special slots −1, −3, −5, −7 recomputed against retained members, plus the all-zero unbound-slot state of −4 and −6 read back from the retained `CodeDirectory`; every retained member digest; `parsed(S8) == parsed(EMBEDDED_ENTITLEMENT_PAYLOAD)`; the **retained exact `S8` bytes** and their `sha256`; the bundle identifier and the team identifier, both re-read from the retained `CodeDirectory`; `VERIFIER_DERIVED_ENTITLEMENT_POLICY_CLOSURE_V1`, re-evaluated from retained exact `S1` plus retained exact `S8` under §10.3; and the N4a `renderer_input_sha256` / `renderer_input_octets` commitment recomputed against exact `S1` in parent `S7`, plus the N4a `signer_entitlements_sha256` / `signer_entitlements_octets` commitment recomputed against exact `S2` in parent `S7` | Pure arithmetic over retained bytes and retained contemporaneous commitments. **No `codesign` re-execution and no certificate are required.** |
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

Every declared reference carries exactly one class tag; an untagged or multiply-resolved reference fails
P19.

| Class | Denotes | Resolution mechanism |
|---|---|---|
| `PATH_REFERENCE` | repository path expected in a commit tree | `git cat-file -e <commit>:<path>`, then blob comparison |
| `FILE_BLOB_REFERENCE` | blob identity independent of path | `git hash-object` on the artifact, compared with recorded blob id |
| `COMMIT_OBJECT_REFERENCE` | commit identity or such a commit's tree identity | object-database type check plus reachability from a durable ref; never `git ls-files` |
| `AUTHORITY_DESIGN_RECORD_REFERENCE` | current successor design record of §2.2 | resolve the **verifier-derived six-element tuple of §7.2**, read exact bytes at `commit_id:repository_path`, require their blob id to equal `blob_id`, require `strict_ancestry=true`, require embedded `decision_record_id` equality, and when P17 records the byte digest require `sha256(exact bytes)` equality |

The four resolution arms remain exactly: **(a)** path in S13; **(b)** tracked path that existed at S7 with
object comparison; **(c)** commit/tree object identity from the object database; **(d)** the authority
record through the deterministic tuple above.

For arm (d), `commit_id` is **exactly the frozen `base_controller_commit`** and not an introducing commit,
reviewer branch, mutable working-tree head or later ref. `strict_ancestry` has the single deterministic
meaning defined in §7.2. Independent implementers given the same frozen evaluation commit therefore derive
the same record bytes/blob and P17 preimage. No producer field selects tuple values.

No reference may resolve to untracked scratch, build output, a mutable current ref, or an unresolved
authority value.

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
class exists.** The immutable current Revision-12 successor design-record bytes are a retained repository authority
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
every generation. `P10` remains an independent exact-key closure defence. It neither substitutes for nor defines `P7`: `P7` independently derives the complete expected key/value policy from exact `S1` and frozen design semantics, while `P10` separately refuses any key outside `PERMITTED_ENTITLEMENT_KEYS` and every prohibited network key. The permit set and expected policy must **never** be defined from `S2`, `S8`, the measured bundle, or producer/build/runtime metadata.

---


## 10. Historical B1, successor policy closure, design record, and runtime-policy boundary

### 10.1 Future Generation-B runtime policy remains separate

Under `CANONICAL_CONTRACTS.md` §5, a runtime policy decision is a separate pre-execution artifact with its
own authority/lifecycle/processing/retention/egress fields and
`decision ∈ {ALLOW, DENY, EXPIRED, REVOKED}`. This specification creates none of those decisions and no
design record or S11 result may be consumed as runtime `ALLOW`.

### 10.2 Historical B1 — preserved evidence, superseded future role

Historical B1 is the truthful historical equality:

`sha256(historical S8_VERIFIER_EXTRACTION_BYTES) ==
c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`.

Its historical extraction and measurements remain immutable evidence. Revision 12 does not erase,
relabel false or rewrite them.

The historical role that is now superseded is **universal future Generation-B exact-S8 pass condition**.
Repeated lawful generations have distinct generation identities; the verifier-owned canonical path values
therefore differ; the unchanged renderer serializes those absolute paths; exact S2→signer and signed
payload→S8 semantics therefore make one fixed cross-generation S8 byte literal unsatisfiable.

No predicate, failure code, Tier-1 row, S11 result, producer field, runtime policy field or fallback in
Revision 12 treats historical B1 as the current security baseline.

### 10.3 `VERIFIER_DERIVED_ENTITLEMENT_POLICY_CLOSURE_V1`

Exact S1 entering policy closure is already the verifier-produced canonical projection from §12.2.
Dependency membership, cardinality, family assignment and ordering were derived under
`G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1` before S1 freeze, not selected by producer.

Verifier validates fixed roles, output role, both dependency lists, their exact event-time derived
membership/cardinality/family/order projection, indexed role values and global duplicate absence. Then
expected plist is constructed from canonical S1 roles plus frozen renderer/schema semantics:

- `com.apple.security.app-sandbox` = plist Boolean `true`;
- read-only = array of strings exactly equal to unchanged renderer
  `sorted(set(role_path + "/"))` over fixed read roles + verifier-derived dependency roles;
- read-write = array exactly `[canonical roots.output + "/"]`;
- no other key.

Equality is type-strict: Boolean `true` ≠ numeric `1`; array ≠ scalar; strings compare exactly after
governed normalization; renderer-defined array order is exact; no truthiness/numeric/scalar-collection
coercion. Expected policy cannot be seeded from S2, S8, bundle, producer/raw producer discovery,
build/runtime-adapter metadata, caller plist, baseline selector, configured tool locator, producer
dependency proposal, host-wide scan, optional-seed injection or traversal-order artifact.

P7 requires exact type-strict semantic equality with parsed exact retained S8. P10 independently closes
key/network vocabulary. P3a/P3b/P14/P15/P4/P8 retain the exact S1→S2→signer→payload→S8 chain.

**Later audit honesty:** read exact retained verifier-produced S1 and S8 and reconstruct expected policy.
Retained event-time P25/S11 provenance may establish that the event-time verifier reported PASS under the
governing algorithm. Later audit must not claim physical re-observation of the historical host dependency
graph, current-host recreation of that graph, or current `otool` output as proof of the historical event.
No raw host-discovery bytes/path/digest/fingerprint are retained for such a claim.

### 10.4 Supported owner-binding claim and P17 record

The supported authority claim is exactly `DURABLY_RECORDED_DESIGN_DECISION +
REPOSITORY_RESOLVABLE`. `TAMPER_PROOF_OWNER_SIGNATURE` and
`CRYPTOGRAPHIC_OWNER_ATTESTATION` are not claimed.

Each generation independently records in S10/S11 the current successor `decision_record_id`, the P17
SHA-256 of the exact authority-record bytes, and its own N1 authority-derivation acknowledgement. P19
arm (d) resolves those exact bytes at the deterministic `commit_id:repository_path` tuple of §7.2 and P20
treats the P17 digest as ordinary Mode-A retained-object evidence.

This is record honesty, never a baseline selector and never runtime authority.

### 10.5 Statements prohibited by this design

Until Tier-1 exists and verifies, Generation B must be described as not protected by the not-yet-landed
Revision-12 enforcement. Producer truth never substitutes for verifier truth. It is false to claim that:

- the complete signed application is retained;
- historical B1 is the future universal pass condition;
- a runtime field may select OD-1(a) versus OD-1(b);
- any arbitrary descendant of the generation root is an admissible entitlement path;
- key-only allowlisting substitutes for exact path/value closure;
- a fresh capability wrapper by itself proves measurement-result origin;
- the test-only sentinel oracle is generation event evidence;
- the repository cryptographically attests the owner's architecture act.


## 11. Byte and semantic discipline

| Relation | Lawful form | Forbidden substitution |
|---|---|---|
| Scratch signing bytes vs frozen render | **byte-exact:** signer handoff bytes equal exact S2 | parsed equality |
| Anchored path vs commit object | **byte-exact:** retained-object digest equality | parsed equality |
| Same-S1 re-render | **byte-exact:** `bytes(re-render(S1)) == S2` | comparing only parsed plists |
| Observed signed policy vs expected policy | **semantic exact key/value closure:** `parsed(S8) == verifier_derived_expected_policy(S1)` | historical fixed digest; key-only equality; broad-path acceptance |
| S8 vs embedded signed entitlement payload | **parsed equality** plus exact S8 byte retention | pretending serialization bytes must equal |
| Retained projection member vs B object | **byte-exact** re-read from B | reading mutable scratch destination |
| Historical B1 | preserved historical digest fact only | treating the historical literal as a future Generation-B predicate |
| Payload→S8 transformation | optional historical extra evidence only | using it instead of exact S8 retention/P8/P7 |

## 12. Privacy and retention

### 12.1 Admission rule (`I-11`)

A field may enter tracked evidence **only if** it is (1) consumed by a named governing predicate; (2)
consumed by the renderer, build or sign boundary; (3) required to reproduce a governed output; **or** (4)
required for provenance under frozen authority. Anything else is excluded, whatever a capture tool
happened to emit.


### 12.2 `S1` — verifier-produced canonical projection and dependency inventory

S1 contains only renderer-effective values: eight required fixed read roots, required
`tool_dependency_roots` and `python_dependency_roots` lists (possibly empty), and required output root.
S1 is verifier-produced; it contains no raw host discovery, host source locator or producer-selected
permission shape.

`GENERATION_ROOT = /private/tmp/vip-gate0/<generation_identity>/root`.

Before S1 freeze the verifier performs:

1. `G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1`: resolve the closed seed subjects and derive one
   deterministic global dependency inventory;
2. `VERIFIER_MATERIALIZED_CANONICAL_ROOT_V1`: lawfully materialize fixed/indexed roles, construct S1,
   and freeze it.

#### 12.2.1 Closed seed-subject authority

**Tool-family seed subjects are only:**

- the exact verifier-resolved event-time FFmpeg executable/installation identity;
- the exact verifier-resolved event-time FFprobe executable/installation identity;
- the optional tool seed subjects admitted by the closed registry of §12.2.5.

An S3/argv/operator path is a locator/echo only. For FFmpeg and FFprobe the verifier:

1. resolves every symlink/alias to the exact existing event-time executable;
2. identifies the version-specific installation subject containing that executable;
3. computes the transient canonical source identity defined below;
4. requires exact agreement with the corresponding pre-build tool/source blob and version identity in S4
   and coherence with the S3 execution configuration;
5. rejects any mismatch, missing identity, multiple possible version-specific subjects or unresolved
   mutable alias.

A path such as `/opt/homebrew/opt/<formula>/...` is never the final seed identity. Its exact
version-specific resolved subject is the only eligible subject.

**Python/runtime seed subject is only** the exact verifier-resolved Python executable actually governing
the generation plus the exact versioned runtime installation/root associated with that executable. The
configured path is a locator only. The verifier resolves aliases, derives the exact executable identity
and runtime root, requires agreement with S4's pre-build tool/source identity and coherence with S3's
execution configuration, and rejects missing, mismatching or non-unique resolution.

No producer-provided alternative executable becomes eligible merely because the verifier can resolve its
path.

For an admitted Mach-O file, its **canonical source identity** is transiently represented as the
unambiguous tuple

`MACHO_SOURCE_ID_V1(canonical_absolute_event_time_path, sha256_exact_file_bytes)`.

The canonical source-identity comparison string is the UTF-8 encoding of

`canonical_absolute_event_time_path + "\\n" + lowercase_sha256_hex`.

The path and digest are derivation-only and are not retained in tracked evidence. Exact S4 identities
remain governed by their existing retention/provenance rules.

#### 12.2.2 One normative deterministic Mach-O graph algorithm

The verifier applies exactly this algorithm to every closed seed and every admitted non-system dependency:

1. parse the governed Mach-O object's load-command dependency metadata and its ordered `LC_RPATH`
   metadata; runtime tracing and directory recursion are not authority;
2. enumerate dependency install-name edges from that object deterministically;
3. resolve each install name:
   - an absolute path is resolved as that exact path;
   - `@loader_path` is anchored to the directory of the current Mach-O object;
   - `@executable_path` is anchored to the exact originating governed seed executable context; if the
     same node is reached from multiple executable contexts, all resolutions must collapse to the same
     canonical source identity or the edge is ambiguous;
   - `@rpath` is expanded only against that object's governed `LC_RPATH` entries in load-command order.
     Tokens inside an `LC_RPATH` entry are resolved under the same
     `@loader_path`/`@executable_path` rules. Environment variables, current working directory,
     `DYLD_*` additions, arbitrary package prefixes and host-wide search paths do not extend this list;
4. for `@rpath`, zero existing canonical targets is unresolved; more than one distinct canonical source
   identity is ambiguous; multiple syntactic candidates collapsing to one canonical source identity are
   one target;
5. canonicalize the exact event-time target, require a regular readable Mach-O subject within the permitted
   local subject domain, and derive its canonical source identity;
6. classify the target under the closed system-domain rule of §12.2.4;
7. for each non-system target, add the dependency node/edge and recursively inspect it;
8. continue until a fixed point. A visited set keyed by canonical source identity prevents re-expansion;
9. after fixed point, globally de-duplicate by canonical source identity, assign family under §12.2.6,
   order under §12.2.7 and materialize.

For deterministic inspection, a node's edge records are normalized by the pair
`(raw_install_name_utf8_bytes, resolved_canonical_source_identity_utf8_bytes)` before traversal.
Traversal order therefore cannot change final membership, family or canonical role order.

A cycle whose nodes and edges all resolve uniquely is lawful and collapses through the visited set. A
cycle containing an unresolved or ambiguous target fails closed.

An unresolved edge, ambiguous edge, ambiguous `@rpath`, non-Mach-O non-system target where a Mach-O
dependency is required, or target outside the permitted local subject domain makes the generation
ineligible.

#### 12.2.3 No open-ended host discovery authority

The dependency universe is the transitive closure of the closed seeds under §12.2.2—nothing else.
Recursive scans of a tool/runtime directory, “all dylibs under prefix”, current-host package enumeration,
runtime loader traces, and “whatever the discovery script returns” are not entitlement authority.

The historical `scripts/stage-b-discover-host.py` behavior is implementation context only and does not
define this contract.

#### 12.2.4 Closed macOS system-domain exclusion

After canonical target resolution, exactly these path domains are classified as macOS system dependencies
for this design:

- `/usr/lib` and descendants on a path-component boundary;
- `/System/Library` and descendants on a path-component boundary.

A target in those domains is classified as observed system dependency and receives no dependency
entitlement role; traversal does not recurse through it. No producer field, mount, symlink, package root,
environment variable or arbitrary host prefix may declare another path “system”.

System exclusion is a policy classification. It is not an assertion that the excluded library was absent
or unobserved.

#### 12.2.5 Closed optional/dlopen seed registry

Open-ended optional/dlopen discovery is prohibited.

The design-authority production registry is exactly:

`OPTIONAL_TOOL_SEED_REGISTRY_V1 = []`

Repository history proves explicit special-case discovery code for Homebrew `mpg123` and `zstd`, and a
later signed synthetic run proves that tool-dependency entitlement roots were added in that epoch.
However, the retained repository evidence does not attribute a required optional/dlopen load or failure to
either component individually. Raw discovery/load evidence was not retained. Therefore neither component
is granted a Revision-12 optional seed merely for historical compatibility.

This is an evidence statement, not a claim that `mpg123` or `zstd` is unnecessary. If future evidence
shows that either or another component must be admitted, adding a semantic component/package role requires
a new design-authority revision.

The generic registry law is nevertheless fixed for future design revisions: every design-authorized
required optional entry must name a semantic component/package role, and the verifier must resolve that
role to exactly one version-specific event-time subject. Zero candidates or more than one distinct
candidate is fail-closed. A “latest Cellar directory” glob or host-presence rule is never authority.
Every admitted optional seed enters the same §12.2.2 closure.

Tier-1 exercises the resolver's missing/ambiguous mechanics with a **test-only synthetic registry fixture**;
that fixture is not a production registry entry and cannot create an entitlement role.

#### 12.2.6 Deterministic family assignment and global de-duplication

The same canonical source identity appears at most once in the total dependency inventory.

After graph closure, family assignment is:

1. if the canonical dependency path lies within the exact governed Python runtime installation subject on
   a path-component boundary, assign `python_dependency_roots`;
2. otherwise, if it is reachable from FFmpeg, FFprobe or a design-authorized optional tool seed, assign
   `tool_dependency_roots`;
3. if both rules appear applicable, rule 1 has precedence **only** when the exact canonical target is
   inside the governed Python runtime root; otherwise any unresolved classification conflict is ambiguous
   and fails closed;
4. a dependency that satisfies neither rule is ineligible.

Reachability from multiple seeds does not duplicate the identity. Cross-family duplicate roles are
forbidden.

#### 12.2.7 Canonical ordering, roles and S1 projection

After fixed-point closure, system exclusion, global de-duplication and family assignment, each family is
ordered by **UTF-8 bytewise ascending canonical source-identity comparison string** from §12.2.1.
Zero-based indices are assigned in that order.

| S1 role | Exact relative path beneath `GENERATION_ROOT` |
|---|---|
| `roots.worktree` | `roots/worktree` |
| `roots.worktree_src` | `roots/worktree-src` |
| `roots.python` | `roots/python` |
| `roots.python_runtime` | `roots/python-runtime` |
| `roots.model` | `roots/model` |
| `roots.synthetic` | `roots/synthetic` |
| `roots.ffmpeg` | `roots/ffmpeg` |
| `roots.ffprobe` | `roots/ffprobe` |
| `roots.output` | `roots/output` |
| `tool_dependency_roots[i]` | `dependency-roots/tool/<i>` |
| `python_dependency_roots[i]` | `dependency-roots/python/<i>` |

`i` is canonical unsigned base-10. Both lists are always present. S1 stores only
`GENERATION_ROOT` canonical role paths—not host source paths, source digests or graph records.

Producer/caller/runtime policy/configuration cannot add, remove, reorder, duplicate, choose cardinality,
choose family, choose optional-seed population or substitute another dependency universe. All fixed roles
and output exist exactly once. Stored paths equal `GENERATION_ROOT` + exact role path.

Before freeze, aliases/symlinks/outside-root indirection are rejected. One extra valid index, missing
index, reorder, duplicate, 1,000-entry producer expansion, cross-family duplicate, ambiguous family,
unauthorized optional seed, open-ended scan or any producer proposal differing from verifier derivation
fails P25 before tracked evidence.

Renderer behavior remains unchanged: resolve canonical generation-root role paths, add trailing slash to
reads, `sorted(set(...))`, one output write value.

This contract authorizes no protected/archive copy, dependency download, egress or source mutation. If a
required dependency cannot be lawfully materialized at its exact role, the generation is ineligible.

### 12.3 Raw host discovery — including the tracked ledger

Raw host discovery output is **NOT** a tracked Generation-B evidence artifact and is **NOT** required as
byte-exact package content. Event-time verifier dependency derivation may transiently inspect exact governed
host/tool subjects under §12.2, but raw bytes/paths are not retained. **No raw-discovery bytes, digest, fingerprint, or personal field may appear in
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
| `AUTHORITY_CONSUMPTION_NOT_RECORDED` | `S10`/`S11` omit the current successor `decision_record_id`, P17 Mode-A digest of the exact arm-(d) authority-record bytes, or this generation's N1 authority-derivation acknowledgement | `N1` pre-check, `N6c` | a recording step may be omitted | fail closed on the record; policy closure unaffected |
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
| `ENTITLEMENT_POLICY_CLOSURE_DIVERGENCE` | independently verifier-derived expected policy from exact S1/closed roles/frozen renderer semantics differs from parsed exact S8 in any key or value, or the expected value was sourced from an inadmissible observed/producer/build/runtime surface | `N5`; later audit | a key/value widening or wrong expected-policy source is constructible | fail closed |
| `S8_NOT_RETAINED_EXACTLY` | the exact `S8` bytes are not retained in `S13`'s tree, or `parsed(S8)` differs from `parsed(EMBEDDED_ENTITLEMENT_PAYLOAD)` | `N7` | a lossy or parsed-only retention is constructible | fail closed |
| `POLICY_CLOSURE_RESULT_NOT_RECORDED` | `S11` records no application/result for `VERIFIER_DERIVED_ENTITLEMENT_POLICY_CLOSURE_V1` under the current successor authority | `N6a` | a result-recording omission is constructible | fail closed |
| `SEAL_PROJECTION_ELISION_INVALID` | a superblob member is neither retained nor elided-with-digest; or an elided member's digest does not equal its slot or derived binding; or, in the supported seal schema (`nSpecialSlots = 7`), an unbound special slot −4 or −6 is non-zero rather than the required all-zero entry | `N4b`, `N5` | a miscounted or mislabelled projection is constructible, and a non-zero unbound slot is constructible | fail closed |
| `SEAL_PROJECTION_PRIVACY_VIOLATION` | a retained projection member contains a forbidden personal-data field class | `N4b`, `N5` | a projection may include a personal value | fail closed |
| `RENDER_NOT_BYTE_REPRODUCIBLE` | a re-render from `S1` is not byte-identical to `S2` | `N6b` | a non-deterministic renderer is constructible | fail closed |
| `REPRODUCIBILITY_PROOF_VACUOUS` | an effective-field perturbation did not diverge, or a non-effective one did | `N6b` | a vacuous proof is constructible | fail closed |
| `RESULT_MANIFEST_NOT_FINAL` | `S10` was not created last among result artifacts, or includes itself or `S13`'s commit SHA | `N6c` | a misordered or malformed manifest is constructible | fail closed |
| `EVIDENCE_PACKAGE_NOT_ADDITIVE` | `S13` modifies, deletes, renames or type-changes a path of `S7` or `S9` | `N7` | a non-additive diff is constructible | fail closed |
| `EVIDENCE_NOT_RETAINED` | a value recorded in this generation's own artifacts is assigned to no retention mode of §9.5; or is assigned to `RETAINED_OBJECT` and resolves to no retained home under arm (a), (b), (c) or (d) of §9.4; or is claimed in `RETAINED_SEAL_TIME_MEASUREMENT_ONLY` outside the closed set `MEASUREMENT_ONLY_DIGEST_KEYS`, or without its `P12` elision binding, or while a retained pre-image exists | `N7` | a scratch-only home, a missing required digest, and a foreign or mislabelled digest are each constructible, and each satisfies neither mode | fail closed |
| `EVIDENCE_REFERENCE_UNRESOLVED` | a declared reference resolves to no arm of §9.4 | `N7` | a dangling reference is constructible | fail closed |
| `DEPENDENCY_INVENTORY_DERIVATION_INVALID` | the closed P25 dependency-inventory contract fails: seed identity/coherence is missing, mismatching or ambiguous; a Mach-O edge/`@rpath` is unresolved or ambiguous; a target is outside the permitted local domain; a required optional registry entry is absent/ambiguous; family assignment or global de-duplication is ambiguous; lawful materialization fails; an open-ended host/tree/runtime scan or producer/config surface shapes membership; S1 population/order differs from derivation; or raw/private discovery data is retained | `N1`–`N7` | a dependency universe, path, graph edge, optional seed, family assignment, materialization or tracked projection can violate the closed verifier derivation | fail closed |
| `GENERATION_B_TIER1_GATE_UNMET` | a §14.2 prerequisite does not exist or does not verify | `N8` | the capabilities are absent at this base (`MEASURED`) | Generation B blocked |
| `GATE_COVERAGE_INCOMPLETE` | a `MACHINE_REQUIRES_TIER1` predicate of §5.2 is named by no §14.2 row | `N8` | a predicate may be added without a gate row | Generation B blocked |
| `ENVELOPE_REFERENCE_NOT_ACCEPTED` | `S3`'s `execution_mode` or `target_safety_validation_ref` is absent, or is rejected by the governing C² rev-6 / rev-9 envelope checks | `N2`, `N5` | a producer may write an envelope value the governing contract does not accept | fail closed |


**Historical code-vocabulary deltas are repository history, not current authority.** Revision 12 does not
restate the old add/remove arithmetic because the live authority is `TABLE-CODES` itself. The table has a
one-to-one relation with `TABLE-PREDICATES`, checked by V-7; V-11 re-counts it against §3.3. Historical
owner-ruling branch codes remain absent because Revision 12 contains no runtime branch machinery.
`TARGET_SAFETY_NOT_VALIDATED` remains absent for the previously recorded reachability reason in §14.4.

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
retained N4a event evidence declared in those rows; row 5 additionally carries the named `N4A_TO_N4B_SAME_INVOCATION_CONTINUITY` capability obligation and its test-only non-content sentinel oracle, mechanically distinguishing direct measurement-operation-result flow from equal-value recomputation without adding a predicate, retained field or DAG node; the single **aggregate** row (row 19), which names `P22`; the single **closure** row (row 20),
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
| 5 | Origin-sensitive N4a→N4b continuity plus build-output seal (`P5a`, `P5b`; `N4A_TO_N4B_SAME_INVOCATION_CONTINUITY`) | invoke exact production boundary/call site with the same immutable handoff object; substitute only the exact private leaf primitive in test process; prove same post-return code identity. Reject post-return discriminator and alternate scalar source. Mutate production/test split, recomputation and alternate helper. **Negative-scan A:** CLI/env/artifact-schema/runtime-policy/producer/build-adapter/feature-config surfaces. **Negative-scan B:** signatures/constructors/callable-DI parameters/setters/mutators/factories/registries/plugin-provider maps/callbacks/hooks/strategy objects/public-internal measurer APIs/module-loader-import hooks/mutable production measurer globals/generic callable-config/dynamic dispatch/equivalents. Explicit falsifiers include `measure_and_handoff(..., measurer=...)`, `set_measurement_primitive(fn)`, and `MEASURER_REGISTRY[...]`. Reject prior replay, forged capability, duplicate/current copy, second use after success, stale duplicate. Verify B projection/S10 | only exact production core with fixed private leaf passes; every split/recompute/helper/programmatic-or-data selector/replay/copy/reuse fails before B; test oracle remains outside production and no sentinel is retained/event evidence | NO |
| 6 | Verifier-owned N5 event-time subject, no caller/producer-selected subject (`P6`) | prove the operational `codesign` subject is the transient sealed signed application returned by this generation's N4a lifecycle; attempt a deliberately substituted/caller-selected bundle and require no CLI or producer field that can retarget the subject; separately verify B remains only the durable projection/identity anchor | substituted or retargeted event-time subject ⇒ `SIGNED_BYTES_NOT_VERIFIER_DERIVED`; no claim that `codesign` can run against B | NO |
| 7 | Exact S8 retention and verifier-derived entitlement-policy closure (`P7`, `P8`) | lawful verifier-produced S1/S8 fixture; independently derive expected policy. Falsify path/key widening plus **wrong types**: Boolean true→numeric 1, array→scalar, string→non-string, scalar/collection coercion, wrong array order. Require exact S8 and parsed S8==embedded payload | lawful fixture closes exact type-strict policy/P8; every path/key/type mutation ⇒ `ENTITLEMENT_POLICY_CLOSURE_DIVERGENCE`; lossy S8 ⇒ `S8_NOT_RETAINED_EXACTLY` | NO |
| 8 | Policy-closure application/result record (`P9`) | inspect S11 after a lawful fixture and then omit the P7 application/result row | current `VERIFIER_DERIVED_ENTITLEMENT_POLICY_CLOSURE_V1` result present; omission ⇒ `POLICY_CLOSURE_RESULT_NOT_RECORDED`; S11 result is never accepted as expected-policy or primitive event evidence | NO |
| 9 | Entitlement key closure (`P10`) | fixtures with one permitted-set-violating key and each of the four prohibited network keys | `ENTITLEMENT_ALLOWLIST_VIOLATION` in every case | NO |
| 10 | Signing-identity derived-value check (`P11`) | fixture with a substituted pre-build declared value, and one with a post-build value wrongly placed in `S4` | `SIGNING_IDENTITY_DRIFT` | NO |
| 11 | Canonical projection, elision-digest computation and privacy scan (`P12`, `P13`) | reconstruct the projection manifest from the produced bundle; require the −2 slot and CMS digests to equal the declared elision digests; require the unbound special slots −4 and −6 to be all-zero; run the closed personal-value scan over declared and textual members | every superblob member accounted; digest equality, else `SEAL_PROJECTION_ELISION_INVALID`; zero forbidden classes, else `SEAL_PROJECTION_PRIVACY_VIOLATION` | NO |
| 12 | Reproducibility byte equality and non-vacuity (`P14`, `P15`) | re-render from `S1`; then perturb one effective and one non-effective field | byte-equality with `S2`, else `RENDER_NOT_BYTE_REPRODUCIBLE`; divergence pattern as specified, else `REPRODUCIBILITY_PROOF_VACUOUS` | NO |
| 13 | Result finalization order and manifest record (`P16`, `P17`) | create result artifacts out of order; omit the design-record consumption record | `RESULT_MANIFEST_NOT_FINAL`; `AUTHORITY_CONSUMPTION_NOT_RECORDED` | NO |
| 14 | Anchor byte equality, immutability and digest recording (`P18a`, `P18b`, `P18c`) | compare every anchored path against `git cat-file -p S7:<path>`; omit one digest from `S11` | agreement, else `FROZEN_EVIDENCE_MUTATED_BY_BUILD` / `PREBUILD_ANCHOR_NOT_FROZEN`; omission ⇒ `ANCHOR_DIGEST_NOT_RECORDED` | NO |
| 15 | Reference resolution including deterministic authority arm (d) (`P19`) | fixture package with all four classes; for arm (d) freeze the evaluation controller commit, derive `commit_id = base_controller_commit`, derive `blob_id` from `commit_id:repository_path`, require `strict_ancestry=true` under §7.2, parse exact `decision_record_id`, and compare P17 SHA-256 of those exact bytes; then substitute a reviewer/sibling/later ref and each tuple component | each class resolves exactly once; independent derivation yields the same arm-(d) tuple/bytes; substituted ref/tuple/digest or untagged/dangling reference ⇒ `EVIDENCE_REFERENCE_UNRESOLVED` | PARTIAL — git mechanics exist, arm-(d) resolver does not |
| 16 | Package retention and additivity (`P20`, `P21`) | per-hop diffs `S7`..`S9`, `S9`..`S13`, `S7`..`S13`; §9.5 mode assignment over the staged package: assign every value recorded in `S8`/`S9`/`S11`/`S12`/`S10`, resolve mode A under arm (a)/(b)/(c)/(d), otherwise verify mode B's three conditions (closed membership in `MEASUREMENT_ONLY_DIGEST_KEYS`, `P12` elision binding, proven-absent pre-image) | empty diffs, else `EVIDENCE_PACKAGE_NOT_ADDITIVE`; **every value outside `MEASUREMENT_ONLY_DIGEST_KEYS` resolves as a retained object** (retained-object resolution) and **exactly the two enumerated elided-member digests resolve as retained measurement records** (retained measurement-record resolution), the two resolution kinds reported separately, else `EVIDENCE_NOT_RETAINED` | PARTIAL — git mechanics exist, no generator |
| 17 | Envelope-reference acceptance (`P24`) | `S3`'s `execution_mode` and `target_safety_validation_ref` present and accepted by the governing envelope checks | acceptance, else `ENVELOPE_REFERENCE_NOT_ACCEPTED` | NO |
| 18 | Verifier-derived S1 dependency closure + raw-discovery/canonical-role privacy (`P25`) | from fixed synthetic S3/S4 seed identities run the §12.2 seed resolver and Mach-O fixed-point closure. Falsify mutable FFmpeg alias target change; FFmpeg/FFprobe/Python S4 mismatch; Python runtime ambiguity; direct/transitive/duplicate/cycle edges; unresolved/ambiguous edge; `@loader_path`; `@executable_path`; `@rpath` unique/ambiguous cases; system-domain exclusion; non-system inclusion; optional-registry resolver missing/ambiguous test fixture; unauthorized optional seed; latest-directory-glob attempt; producer extra/missing/reorder/duplicate/1,000 expansion; cross-family duplicate/ambiguous family; open-ended tree scan; unlawful/outside-domain materialization; raw/personal/home/outside-root/alias/descendant/ancestor/symlink/wildcard tracked paths | lawful closed derivation passes; each ambiguity/selector/population/order/path/privacy attack fails before tracked evidence with `DEPENDENCY_INVENTORY_DERIVATION_INVALID`; no raw discovery retained; current production optional registry is exactly empty | NO |
| 19 | Phase-aware Tier-1 gate conjunction over every prerequisite row above (`P22`) | **PRE-ENTRY:** evaluate the conjunction of rows 1–18 using the pre-entry capability arms of rows 2 and 4. **GENERATION RE-ASSERTION / LATER AUDIT:** evaluate the same row-1-through-row-18 conjunction, but rows 2 and 4 additionally require their retained-event-evidence arms from the generation's own `S9` + parent `S7`. Never combine a pre-entry capability result with generation-specific event evidence as though they were one observation | every prerequisite row applicable to the phase exists and verifies, else `GENERATION_B_TIER1_GATE_UNMET`; pre-entry success makes no claim that future N4a occurred, and a retained-generation audit cannot substitute capability-only evidence for rows 2/4 event binding | NO (the capabilities are absent at this base, `MEASURED`) |
| 20 | Gate-coverage closure (`P23`) | mechanically enumerate the `MACHINE_REQUIRES_TIER1` rows of `TABLE-PREDICATES` **other than `P23` itself**, and require each to be named by at least one other row of this table | zero unguarded predicates, else `GATE_COVERAGE_INCOMPLETE` | NO |
| 21 | Later retained-evidence re-measurement checks (§8.7) | from B remeasure retained subjects; from S13 read exact S8; from parent S7 read exact verifier-produced S1; reconstruct §10.3 expected policy and re-run type-strict P7/P8. Confirm event-time provenance result but **do not claim historical host dependency re-observation**; historical B1 metadata only; no `codesign` on B/N5 re-observation claim | retained checks match; zero host-reobservation, B1-as-gate or `codesign`-reexecution claims | NO |

### 14.2.1 Revision-12 Tier-1 adversarial matrix (`TABLE-TIER1-ADVERSARIAL-MATRIX`)

This matrix is a required deterministic falsifier surface for rows 5 and 18. It is implementation-capability
testing only; it creates no Generation-B event evidence and may use only synthetic fixtures.

| Domain | Deterministic case | Required outcome |
|---|---|---|
| Seed identity | FFmpeg mutable alias resolves to one versioned S4-coherent subject | PASS with resolved subject; alias string itself is not authority |
| Seed identity | mutable alias target changed after governed identity freeze | fail P25 |
| Seed identity | configured FFmpeg subject disagrees with S4 | fail P25 |
| Seed identity | configured FFprobe subject disagrees with S4 | fail P25 |
| Seed identity | Python executable alias disagrees with S4 | fail P25 |
| Seed identity | Python runtime root has multiple eligible versioned subjects | fail P25 |
| Mach-O graph | one direct non-system dependency | included once |
| Mach-O graph | transitive non-system dependency | included by fixed-point closure |
| Mach-O graph | same canonical dependency reachable twice | one global identity only |
| Mach-O graph | fully resolved cycle | fixed-point PASS; no duplicate |
| Mach-O graph | unresolved dependency edge | fail P25 |
| Mach-O graph | edge resolves to multiple canonical targets | fail P25 |
| Mach-O graph | unique `@loader_path` target | deterministic PASS |
| Mach-O graph | unique `@executable_path` target | deterministic PASS |
| Mach-O graph | unique `@rpath` target under governed LC_RPATH set | deterministic PASS |
| Mach-O graph | `@rpath` yields multiple distinct canonical targets | fail P25 |
| Mach-O graph | canonical target under `/usr/lib` or `/System/Library` | observed/classified system; no dependency role |
| Mach-O graph | canonical non-system target in permitted local domain | included and recursed |
| Optional seeds | every production-registry entry resolves exactly once | PASS; current production registry is empty |
| Optional seeds | test-only registry fixture has required semantic seed missing | resolver fails closed; fixture never becomes production authority |
| Optional seeds | test-only registry fixture resolves to multiple versioned candidates | resolver fails closed |
| Optional seeds | producer/environment/run-config attempts new optional seed | fail P25 |
| Optional seeds | resolver uses “latest Cellar directory” glob as authority | fail P25 |
| Inventory | producer supplies one extra canonical index | fail P25 |
| Inventory | producer omits one derived index | fail P25 |
| Inventory | producer reorders derived identities | fail P25 |
| Inventory | producer duplicates an identity | fail P25 |
| Inventory | producer expands list to 1,000 entries | fail P25 |
| Inventory | same identity is proposed in both families | verifier precedence/de-dup applies; unresolved classification fails |
| Inventory | dependency cannot be uniquely assigned a family | fail P25 |
| Oracle isolation | callable `measurer` parameter added to production boundary | row 5 negative scan fails |
| Oracle isolation | production setter hook added | row 5 negative scan fails |
| Oracle isolation | production factory accepting measurer added | row 5 negative scan fails |
| Oracle isolation | production registry added | row 5 negative scan fails |
| Oracle isolation | callback/plugin map selects helper | row 5 negative scan fails |
| Oracle isolation | mutable production global holds selectable measurer | row 5 negative scan fails |
| Oracle isolation | production module-loader/import selector added | row 5 negative scan fails |

`P23`'s gate-coverage clause is what makes this table complete rather than illustrative: a predicate that
no row names is a capability with no gate, and the check fails closed on it. `P22` is the conjunction of
rows 1–18 of this table and is named by the aggregate row; `P23` is named by the closure row. `P23`'s
coverage domain excludes `P23` itself, and `P22`'s domain excludes the aggregate and closure rows, so **no
predicate is ever its own gate** and the model is **non-recursive**. All 29 predicates of
`TABLE-PREDICATES` are named by some row of this table. This is **not** a no-code
Tier-0 generation. It requires code, hence a new substantive candidate and its own certification, and it
must land **before** any Generation-B freeze.


### 14.3 Present-state honesty — Generation-B runtime evidence remains `NOT_OBSERVED`

Revision-12 authoring is static specification work. It does not execute N4a, N5, build/sign, Generation B
or live Stage B and creates no runtime S8/S9/S13 evidence.

No authorized current-generation S8 subject exists in this authoring turn. Therefore neither P7 policy
closure nor any N5 event is claimed `SATISFIED` at runtime. Pre-entry Tier-1 capability tests — including
the test-only sentinel oracle — prove implementation capability only and can never be substituted for a
generation event.

The historical B1 fixture and literal remain historical evidence only. Their existence does not upgrade
the Revision-12 future runtime state. A future generation may produce admissible S8 only after separately
authorized N4a/N5 execution and exact retention; later repository audit may then re-derive policy closure
from retained S1/S8 without claiming physical re-observation of N5.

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

`V-1`…`V-21`. Each check states its class, drawn **only** from the four §5.1 labels. `DOCUMENT_CHECK`
checks are executable against this document's text and the phase-correct candidate-lineage or separately pinned immutable repository objects declared by §7.1; `MACHINE_REQUIRES_TIER1` checks require the §14.2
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
| V-10 | **Tier-1 gate coverage, tier honesty and origin-sensitive continuity** | require coverage/closed labels; row 5 must bind exact production boundary/call-site/post-return code identity with leaf-only substitution, forbid post-return discriminators/alternate source, require split/recompute/helper mutations, and enumerate **both** configuration/data and programmatic production selector domains; `TABLE-TIER1-ADVERSARIAL-MATRIX` must contain every required oracle falsifier. Test duplicate/current/second-use/stale-duplicate capability cases; oracle remains test-surface capability evidence only | zero coverage/tier defects; same-production-core + fixed-private-leaf + production-unreachability obligations explicit; every required programmatic selector falsifier present; zero capability/event conflation | `DOCUMENT_CHECK` |
| V-11 | Failure-code count self-consistency | mechanically count the code-rows of §13.1 **by row, not by token shape**, and compare with §3.3's declared code echo | equal | `DOCUMENT_CHECK` |
| V-12 | **Reachability and consumer closure** | every §13.1 row has a non-empty `Reachable because` cell; every field declared in the schema tables/prose of §7.2, §7.3, §7.4, the **closed §8.2 `identity.json` / `n4a_boundary_primitive` schema**, §9.7 and §12.4 names a predicate or a stage obligation that exists in this document; specifically `S3.target_safety_validation_ref` must resolve to P24, `S3.argv` must resolve to N2 recording plus P18a/P18b anchoring rather than a fictitious P3a/P3b check, and the five N4a primitive fields must resolve to the N4a/N4b schema obligation and the `P3a`/`P3b`/`P4` retained-event consumers as applicable; and every §3.1 node names ≥1 consumer in its own row | zero empty cells; zero unbound fields; all five N4a primitive fields bound to named obligations/consumers; zero nodes without a named consumer | `DOCUMENT_CHECK` |
| V-13 | Verification-check count self-consistency | mechanically count the `V`-rows of §15 and compare with §3.3's declared check echo | equal | `DOCUMENT_CHECK` |
| V-14 | Tier-1 gate row count self-consistency | mechanically count the rows of §14.2 and compare with §3.3's declared gate-row echo | equal | `DOCUMENT_CHECK` |
| V-15 | Table count self-consistency | mechanically count the load-bearing machine-readable tables named in §17, including `TABLE-TIER1-ADVERSARIAL-MATRIX` | equal to §3.3's declared echo | `DOCUMENT_CHECK` |
| V-16 | **`S7`/`S9`/`S13` topology and self-identity** | `parent(S9) = S7`, `parent(S13) = S9`, the three `git diff --diff-filter=MDRT --name-only` ranges are empty, and **no path inside `B`'s tree carries `B`'s commit SHA or tree SHA**; those values appear only in `S10` | empty for all three ranges; zero self-reference in `B` | `MACHINE_REQUIRES_TIER1` |
| V-17 | **Reference-resolution model** | §9.4 declares exactly four reference classes/arms; arm (c) alone resolves commit/tree identities; arm (d) derives the six-element authority tuple under §7.2, with `commit_id=base_controller_commit`, deterministic `strict_ancestry`, exact `commit_id:repository_path` bytes/blob and P17 digest. No commit is resolved as a file and no fifth class exists | four classes; deterministic arm-(d) values; exact byte/digest binding; no fifth class | `DOCUMENT_CHECK` |
| V-18 | **Verifier-derived security truth is not producer-selectable** | inspect schemas/fields/graph/predicates: zero selectors for OD-1/B1/expected policy/canonical roles/dependency seeds-membership-cardinality-family-order/optional registry/P20/oracle. Require §12.2's exact S3/S4 seed coherence, deterministic Mach-O closure, closed system domains, closed optional registry, global de-dup/family/order and verifier-produced S1. Require `TABLE-TIER1-ADVERSARIAL-MATRIX` coverage of seed/graph/optional/inventory attacks | zero producer/runtime security selectors; single-valued dependency algorithm; zero producer-authored dependency universe/population or oracle source | `DOCUMENT_CHECK` |
| V-19 | **Successor authority, Mode-A design-record binding and runtime-policy separation** | candidate-lineage: new ruling formal table and canonical machine projection must have exact field/value equality and `supersedes` root. Separately pinned: resolve owner decision and RR11 evidence at explicit commit/path/blob tuples. Future: §7.2/P19(d) resolves the new ruling only from future integrated-controller evaluation. Runtime policy remains separate | formal/projection equality; pinned tuples resolve; future-controller substitution prohibited; no runtime-policy/baseline conflation | `DOCUMENT_CHECK` |
| V-20 | Placeholder scan | normative closed token set: `UNFILLED_WORK_MARKER_TOKENS = {TODO, TBD, FIXME, XXX}`. Run a deterministic literal-token scanner with each of those four tokens supplied as a separate pattern argument, plus the empty-heading test. The scan domain is this document's text **excluding the whole of this row's own cells**, because this row necessarily declares the tokens. A heading is empty only when followed by no paragraph before the next heading at the same or shallower level | zero occurrences of any member of `UNFILLED_WORK_MARKER_TOKENS` outside this row's own cells; zero empty headings | `DOCUMENT_CHECK` |
| V-21 | **Phase-correct authority immutability and frozen-plan preservation** | re-resolve candidate-lineage contracts/C²/plans/historical design/root/B+D1/Rev8/failed-Rev10/Rev11/new ruling from the candidate SHA; resolve the owner decision and RR11 memos only at their separately pinned immutable commit/path/blob tuples; verify formal supersession/projection equality. **Do not derive future `base_controller_commit` or require the current pre-integration controller to contain the new ruling** | all candidate objects and separately pinned objects match in their correct domains; frozen recovery plan remains `827ad4e19f56812562dc93376a36f33204800a8d`; no candidate/reviewer/moderator substitute for future controller | `DOCUMENT_CHECK` |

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
| **RC-C** — producer election of a security branch | `MC-3`; `O-14`/`O-15` write-only fields | **Structurally eliminated**: OD-1(b) is fixed by current design authority and there is no runtime branch to elect. §2.3 excludes selector machinery, `I-6` states the property, and P1/P2 bind authority values while P7 derives policy truth independently |
| **RC-D** — a record asserts completeness it lacks | `MC-4`, `MC-5`; `MB-1`, `MB-2`, `R1-BLOCKER-1` | The two deterministic closure domains of §16.2 with a declared normalization key — the instrument is the **membership check over two finite literal sets run against this run's ledger**, as §16.2's own text states, and it is deliberately **not** a row of `TABLE-VERIFICATION-CHECKS`; §13.2 refuses the false single-stage invariant; §15 labels every check's class and refuses results it cannot produce |
| **RC-E** — descriptive-artifact creep | cumulative | §17 line and scope discipline; historical artifacts referenced rather than reproduced |

### 16.1 Explicit accounting for `MC-1`…`MC-5` and `N-12`

| Finding | Disposition in this revision |
|---|---|
| `MC-1` — the mutual digest cycle made the anchor uncreatable | **Structurally eliminated**: the separate anchor artifact is dropped, the anchor set is a verifier constant, and the edge table forbids the edge (§3.2, §4.4, §4.6) |
| `MC-2` — a frozen manifest re-verified after a hybrid artifact was rewritten | **Structurally eliminated**: no in-anchor manifest, no hybrid path, additive chain checked per hop (§3.2, §9.6, `I-4`, `I-5`, `P18a`–`P18c`, `P21`) |
| `MC-3` — the branch selector was producer-authored and bound by nothing | **Structurally eliminated in this revision**: the runtime selector, owner-ruling artifact, delta artifact and branch resolver do not exist. `OD_1_B_ONLY` is design-fixed, historical B1 is not a future predicate, and `VERIFIER_DERIVED_ENTITLEMENT_POLICY_CLOSURE_V1` is verifier-derived (`I-6`, `P7`, `P1`, `P2`) |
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

### 16.3 RR11 successor closure

| Finding | Revision-12 design disposition |
|---|---|
| `RR11-1-NB01` | formal record and canonical machine-readable projection require exact field/value equality, including `supersession_scope` (§7.3, V-19/V-21) |
| `RR11-1-NB02` | candidate-lineage, separately pinned immutable objects and future integrated-controller evaluation are three distinct resolution phases (§7.1–§7.3, V-21) |
| `RR11-2-F01` | production oracle/measurer negative inspection now covers both configuration/data and programmatic production interfaces, with explicit selector falsifiers (§8.1, row 5, §14.2.1, V-10) |
| `RR11-3-AD-01` | owner-selected `G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1` closes seed identity, Mach-O graph, system exclusion, optional registry, cross-family de-duplication, family assignment, ordering and fail-closed semantics (§12.2, P25, row 18, §14.2.1, V-18) |

These are author-side design dispositions only. Independent Revision-12 review remains required.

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
| `TABLE-TIER1-ADVERSARIAL-MATRIX` | deterministic Revision-12 seed/graph/optional/inventory/oracle falsifiers | §14.2.1 |
| `TABLE-VERIFICATION-CHECKS` | verification checks | §15 |

Compressing the load-bearing tables into prose is the exact defect `P-MB-3` identified, where a
"consumed by" cell could not be resolved by the check that named it. Prose has been reduced to the
minimum that keeps each table interpretable; `RC-E` (descriptive-artifact creep) is addressed by **not**
embedding the 227-row finding matrix, the historical certification transcripts, the owner-decision texts,
or any repeated evidence narrative — all are referenced by path and blob. Historical runtime OD-1 branch machinery remains absent — the conditional S5/S6 ruling/delta nodes are not defined. Current `OD_1_B_ONLY` is fixed by design authority and needs no runtime selector. The design-authority, verifier-derivation, privacy-disclosure and closure-domain text remains present. The predicate and failure-code deltas are
**not** restated here: they are derived from `TABLE-PREDICATES` and `TABLE-CODES`, and the revision-2
comparison is recorded in §13.1 and in the run ledger. The net line delta against revision 2 is likewise
recorded in the run ledger, not asserted here. **Nothing in this paragraph is a changed-section list**; it
names no revision-7 edit, and §1.1's history policy governs.

A future revision **must not add a node, a stage, a rank, a predicate, a code, a check or a gate row
without naming what it replaces, or why the addition is necessary.**

The Revision-12 remediation successor **author-side** terminal disposition is recorded outside this self-identifying artifact in this run's author-verification / candidate-freeze evidence. Its permitted author outcomes are `READY_FOR_INDEPENDENT_REV12_REVIEW` or `REV12_REMEDIATION_AUTHOR_VERIFICATION_FAIL`. A frozen review candidate is still
**not independently certified**, does not become owner-approved for implementation by being frozen, and
does not authorize plan writing or runtime execution.

**This specification does not authorize implementation, does not invoke plan writing, and is not a
certification.**
