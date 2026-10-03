# Revision-8 Phase 1 — Specification Delta Map

**Run:** `run-20260922-gate0-evidence-dag-spec-revision8`  
**Phase:** `REVISION-8 PHASE 1 — FORMAL SUCCESSOR DESIGN RULING + SPEC DELTA MAP`  
**Status:** `READY_FOR_SPEC_EDIT_PHASES`  
**Working branch:** `chatgpt/gate0-evidence-dag-spec-revision8-v1`  
**Exact branch base:** `246bc4abadbc74a7ff0690cd45b7b606c5354bbc`

This document is a **delta map only**. It does not edit the Revision-7 specification, does not edit the
implementation plan, does not implement code, and does not authorize or execute build/sign, Generation B,
live Stage B, or provider/model activity.

## 1. Frozen inputs and approved delta

| Subject | Frozen identity |
|---|---|
| Gate-0 controller base | `controller/gate0/portfolio-v1@246bc4abadbc74a7ff0690cd45b7b606c5354bbc` |
| Certified Revision-7 spec commit | `9c9d1f7e63b7015cf628aadfd493210a430c02f7` |
| Revision-7 spec blob at the controller base | `c2011ad8874a24d8d3459e20cf6d89d53472ccc1` |
| Revision-7 implementation-plan blob at the controller base | `827ad4e19f56812562dc93376a36f33204800a8d` |
| Predecessor design-ruling blob at the controller base | `8259d48aac1bac40878a5288fc70e95f353431ac` |
| N4a architecture review | `review/gate0-n4a-retention-architecture-v1@87397176cea1c33d0bf4b1a48743dde0f1f6b74e` |
| Owner approval | `planning/chatgpt-first-remaining-work-v1@aca402721f94672d61e14cda04b4678795ba6a87` |
| Approved token | `G0-N4A-OPTION-B-D1` |
| Successor ruling | `docs/gates/gate0/rulings/2026-09-22-n4a-boundary-primitive-design-ruling.md` |

The approved delta is narrow: retain a verifier-measured N4a boundary primitive inside existing
`S9/identity.json`; preserve `S7` as the exact-preimage home; add `S9 ⟸ S1 / RECORDS_IDENTITY`;
retain the existing `S9 ⟸ S2 / RECORDS_IDENTITY`; make Tier-1 rows 2 and 4 phase/evidence-source
explicit; and preserve the truth conditions of `P3a`, `P3b`, and `P4`.

## 2. Normative-surface delta map

`CHANGE_REQUIRED` means Revision 8 must edit that surface to represent B+D1 or a mechanically necessary
consequence. `VERIFY_NO_CHANGE` means the surface must be re-inspected after the edits but its normative
rule/count is expected to remain unchanged. `NOT_APPLICABLE` means the approved delta does not reach the
surface.

| Revision-7 normative surface | Classification | Revision-8 reason / required treatment |
|---|---|---|
| Header — revision identity/status/run identity | `CHANGE_REQUIRED` | Identify Revision 8 as a successor draft; do not carry Revision-7 current-revision wording forward. |
| Header — immediate predecessor | `CHANGE_REQUIRED` | Immediate predecessor becomes certified Revision 7, frozen at commit `9c9d1f…` / blob `c2011ad…`. |
| Header — architecture/design authority reference | `CHANGE_REQUIRED` | Cite the 2026-09-22 successor ruling as current narrow amendment authority while retaining the 2026-09-20 ruling as predecessor authority for unaffected decisions. |
| §1 authority table — immutable shared/C²/rev-9/historical authorities | `VERIFY_NO_CHANGE` | B+D1 does not amend those authorities; their byte identities remain subjects of the existing immutability discipline. |
| §1 authority table — durable design authority row | `CHANGE_REQUIRED` | Add/replace the current design-authority reference so the successor ruling and its limited supersession relation are explicit. |
| §1.1 revision/predecessor history | `CHANGE_REQUIRED` | Revision 8 must name Revision 7 as immediate predecessor without introducing an exhaustive changed-section list. |
| §1.1 history-policy rule | `VERIFY_NO_CHANGE` | The rule against embedding a manually maintained exhaustive change log in the normative spec remains valid; this delta map is deliberately outside the spec. |
| §1.2 non-authorization scope | `VERIFY_NO_CHANGE` | Continue to forbid implementation, plan authorization, live probe/generation execution, runtime policy inference, and cryptographic owner-attestation claims. |
| §2.1 A′ object/privacy principles | `VERIFY_NO_CHANGE` | Existing privacy-reduced `S9` architecture remains selected; B+D1 does not reinstate full-app retention. |
| §2.2 design-authority reference | `CHANGE_REQUIRED` | Resolve current design authority through the successor record while preserving unaffected predecessor DR-1…DR-9. |
| §2.2 applied design decisions | `CHANGE_REQUIRED` | Add only the owner-approved B+D1 amendment: N4a primitive in existing `S9`, no new node, new `S9 ⟸ S1` edge, retained predicates, and phase-explicit Tier-1 evidence sourcing. Do not reopen unrelated DR decisions. |
| §2.3 provenance / no cryptographic owner attestation | `CHANGE_REQUIRED` | Record repository-resolvable explicit owner approval of `G0-N4A-OPTION-B-D1`; continue to state that cryptographic owner attestation is not claimed. |
| `TABLE-NODES` — node set/cardinality | `VERIFY_NO_CHANGE` | No new node; the set remains the 12-node Revision-7 set. |
| `TABLE-NODES` — `S1` named consumers | `CHANGE_REQUIRED` | `S9` becomes a direct consumer because `S9` records the N4a renderer-handoff identity commitment. |
| `TABLE-NODES` — `S2` | `VERIFY_NO_CHANGE` | `S2` already names `S9` as consumer and remains the exact signer-intended preimage retained in `S7`. |
| `TABLE-NODES` — `S7` purpose/home | `VERIFY_NO_CHANGE` | `S7` remains the exact-preimage home for `S1`, `S2`, and `S3`; no duplication is authorized. |
| `TABLE-NODES` — `S9` purpose / identity-digest home | `CHANGE_REQUIRED` | Extend purpose/home wording to include the verifier-owned N4a boundary primitive inside `identity.json`, distinct from `B`'s own post-creation identities. |
| `TABLE-NODES` — `S11` purpose | `VERIFY_NO_CHANGE` | `S11` remains a predicate/result record; it must not be promoted into primitive event evidence. |
| §3.2 conditional/dropped-node law | `VERIFY_NO_CHANGE` | No conditional node and no resurrected `S5`/`S6`; B+D1 uses existing `S9`. |
| §3.3 node echo | `VERIFY_NO_CHANGE` | Remains 12. |
| §3.3 conditional-node/stage/sub-stage/rank echoes | `VERIFY_NO_CHANGE` | No node, stage, sub-stage, or rank is added. |
| §3.3 dependency-edge echo | `CHANGE_REQUIRED` | `TABLE-EDGES` grows by exactly one approved edge, so the derived echo changes from 28 to 29. |
| §3.3 non-edge/predicate/code/check/gate-row/table-directory echoes | `VERIFY_NO_CHANGE` | Expected to remain 3 / 29 / 29 / 21 / 21 / 8; each must be re-derived rather than copied. |
| `TABLE-STAGES` — N4 action/fail-closed description | `CHANGE_REQUIRED` | N4 must acknowledge verifier boundary capture during N4a and durable serialization into `S9` at N4b without changing the stage topology. |
| §4.2 — N4a creation law | `CHANGE_REQUIRED` | State that the verifier measures SHA-256 + octet count on the exact immutable `S1` and `S2` byte objects at the renderer/signer handoff; no producer/caller/predicate-result source is admissible. |
| §4.2 — N4b creation law | `CHANGE_REQUIRED` | Seal the already measured primitive into the closed `S9/identity.json` before `B` exists; do not invent a separate artifact. |
| §4.3 rank assignment | `VERIFY_NO_CHANGE` | `rank(S1)=1` and `rank(S9)=4`; the new dependency obeys `1 < 4`. No rank insertion/renumbering is necessary. |
| `TABLE-EDGES` | `CHANGE_REQUIRED` | Add `S9 ⟸ S1 / RECORDS_IDENTITY`; retain existing `S9 ⟸ S2 / RECORDS_IDENTITY`. No `S9 ⟸ S3` because no S3-derived field is serialized. |
| `TABLE-NONEDGES` | `VERIFY_NO_CHANGE` | The new relation connects different ranks and creates no new equal-rank pair. |
| §4.6 DAG/acyclicity consequence | `VERIFY_NO_CHANGE` | New edge remains strictly rank-decreasing from consumer to consumed and introduces no cycle. |
| `P3a` | `VERIFY_NO_CHANGE` | Truth condition remains “renderer input is frozen `S1` and nothing else”; only durable evidence/re-verification source changes. |
| `P3b` | `VERIFY_NO_CHANGE` | Truth condition remains unique effective root agreeing with `S3` root/provenance; later verification obtains the effective root from exact retained `S1` after P3a rebinding. |
| `P4` | `VERIFY_NO_CHANGE` | Truth condition remains exact signer bytes equal `S2` plus frozen-`S1` renderer binding. |
| `P5a` seal freeze | `VERIFY_NO_CHANGE` | Existing closed-seal freeze rule already applies to the revised `identity.json`; no new predicate is needed. |
| `P9` / `S11` applied-result semantics | `VERIFY_NO_CHANGE` | Results may still be recorded in `S11`, but those results are not substituted for boundary primitive evidence. |
| `P12` | `VERIFY_NO_CHANGE` | New N4a commitments are not new superblob elisions and do not change the seven-slot projection-integrity truth condition. |
| `P13` | `VERIFY_NO_CHANGE` | New fields contain digests/counts/schema discriminator only; the existing privacy scan/minimization rule remains sufficient and is not widened. |
| `P17` design-record record | `CHANGE_REQUIRED` | The generation must record the current successor design-record id/blob resolved through the amended authority chain; the record-honesty truth condition itself is unchanged. |
| `P19` reference closure | `VERIFY_NO_CHANGE` | No new reference class: the boundary SHA-256/count fields are evidence values, not a fifth reference type. |
| `P20` retention closure truth condition | `VERIFY_NO_CHANGE` | Existing two-mode rule remains complete. The two new SHA-256 values are Mode A because exact `S1`/`S2` preimages are retained in `S7`; no new mode is allowed. |
| `P21` additive package | `VERIFY_NO_CHANGE` | New primitive lives inside `S9` before `B` is committed and is inherited byte-for-byte by `S13`; package topology is unchanged. |
| `P22` aggregate gate wording | `CHANGE_REQUIRED` | Clarify that rows 2 and 4 have pre-entry capability checks and generation/repository re-verification checks while the aggregate truth remains conjunction of rows 1–18. |
| `P23` gate-coverage closure | `VERIFY_NO_CHANGE` | No predicate or gate row is added; rows 2 and 4 continue to cover P3a/P3b/P4. |
| Structural invariant `I-1` | `VERIFY_NO_CHANGE` | Same rank-discipline invariant; re-evaluate it over 29 edges. |
| Structural invariant `I-7` | `VERIFY_NO_CHANGE` | Primitive values are known before `B` exists and carry no later identity. |
| Structural invariant `I-12` | `VERIFY_NO_CHANGE` | New schema fields must each be consumed by P3a/P3b/P4 re-verification or a named schema/stage obligation; invariant wording need not change. |
| §7.1 authority rule | `VERIFY_NO_CHANGE` | Producer still cannot define security authority. |
| §7.2 `design_record_blob` / design-record path | `CHANGE_REQUIRED` | Resolve the successor ruling as the current design authority while preserving the predecessor chain. |
| §7.3 `S3` design-record echo | `CHANGE_REQUIRED` | Echo the current successor `decision_record_id`/blob selected by §7.2; producer authority remains echo-only. |
| §8.1 N4a build/sign boundary | `CHANGE_REQUIRED` | Add the identity-preserving verifier handoff/capture law; a mutable caller-selected or rediscovered handoff is inadmissible. |
| §8.2 `S9/identity.json` closed schema | `CHANGE_REQUIRED` | Add closed `n4a_boundary_primitive` with exactly `format`, renderer SHA-256/octet count, and signer-entitlements SHA-256/octet count. |
| §8.2 self-reference prohibition | `VERIFY_NO_CHANGE` | Primitive fields are known pre-`B`; none may carry `B` commit/tree/blob self-identities. |
| §8.3 retained-projection row 8 (`identity.json`) | `CHANGE_REQUIRED` | The closed field enumeration now includes the boundary primitive; row 8 must remain the lawful home for pre-`B` derived values. |
| §8.3 computed `identity.json` / total-byte figures | `CHANGE_REQUIRED` | The existing 759-byte manifest and 265,101-byte computed total become stale when fields are added. Revision 8 must recompute or remove/qualify them; it must not relabel an uninstantiated value as `MEASURED`. |
| §8.3 members 1–7 byte totals | `VERIFY_NO_CHANGE` | The N4a primitive changes only `identity.json`; retained byte members 1–7 do not change. |
| §8.6 `S9` identity homes | `CHANGE_REQUIRED` | Distinguish N4a event commitments from repository-object identity and CodeDirectory structural identity; `S10` remains the only forward home for `B` commit/tree/member ids. |
| §8.7 re-verifiability classification | `CHANGE_REQUIRED` | Add the two N4a SHA-256 commitments to the independently re-verifiable retained-preimage case; they are not measurement-only elision digests. |
| §9.1 `S7` anchor | `VERIFY_NO_CHANGE` | Exact `S1`/`S2`/`S3` preimages remain frozen in `S7`. |
| §9.2 sign-boundary wording | `CHANGE_REQUIRED` | Replace any implication that N5 can retrospectively observe “bytes used” with re-evaluation from the contemporaneous N4a primitive plus retained `S7` preimages. |
| §9.4 reference classes / P19 arms | `VERIFY_NO_CHANGE` | Existing four classes suffice; no new arm/class is introduced. |
| §9.5 Mode A wording | `CHANGE_REQUIRED` | Explicitly classify renderer/signature boundary digests as ordinary retained-object commitments whose exact preimages resolve in `S7`; Mode B's closed two-member exception is unchanged. |
| §9.5 Mode B / `MEASUREMENT_ONLY_DIGEST_KEYS` | `VERIFY_NO_CHANGE` | Remains exactly the two lawfully elided Requirements/CMS digest keys; N4a digests must not enter this set. |
| §9.6 `S13` package topology | `VERIFY_NO_CHANGE` | `parent(S9)=S7`, `parent(S13)=S9`, and additive inheritance remain unchanged. |
| §10.1 runtime-policy separation | `VERIFY_NO_CHANGE` | Successor design authority is still not a runtime policy decision or runtime `ALLOW`. |
| §10 B1 semantics | `VERIFY_NO_CHANGE` | N4a boundary evidence does not alter B1 or its normative constant. |
| §12.1 evidence minimization | `VERIFY_NO_CHANGE` | Two digests + two counts + discriminator are the approved minimal event primitive; no duplicate preimages/full app are added. |
| §12.3 raw-discovery prohibition | `VERIFY_NO_CHANGE` | Primitive must not carry raw discovery, its digest/fingerprint, or a caller-selected discovery path. |
| §12.4 signing-identity privacy rule | `VERIFY_NO_CHANGE` | No CN/email/personal name/designated-requirement expression/standalone team id is added; structural CodeDirectory residual rule is unchanged. |
| §12.5 not-retained declaration | `VERIFY_NO_CHANGE` | Requirements/CMS/raw discovery and other intentionally unretained bytes remain unchanged; N4a exact preimages are already retained in `S7`. |
| §12.6 privacy-guarantee scope | `VERIFY_NO_CHANGE` | No scope widening is needed; revised `S9` remains inside the existing governed package/seal scope. |
| `TABLE-CODES` / failure vocabulary | `VERIFY_NO_CHANGE` | No new semantic failure condition is introduced. Existing P3a/P3b/P4 and seal/retention failures fail closed on absent/mismatching evidence. |
| §14.1 implementation boundary | `VERIFY_NO_CHANGE` | Revision 8 still authorizes no implementation, plan, execution, live probe, runtime policy decision, or promotion. |
| `TABLE-TIER1-GATE` row 2 | `CHANGE_REQUIRED` | Split semantics explicitly into pre-entry renderer-handoff capability and generation/later repo-only P3a/P3b recomputation from `S9` + `S7`. |
| `TABLE-TIER1-GATE` row 4 | `CHANGE_REQUIRED` | Split semantics explicitly into pre-entry signer-handoff measurement capability and generation/later repo-only P4 recomputation from `S9` + exact `S2` in `S7`. |
| §14.2 gate preamble / row-kind semantics | `CHANGE_REQUIRED` | Distinguish capability proof from generation-specific evidence re-assertion so pre-entry checks do not falsely claim a future N4a event already occurred. |
| `TABLE-TIER1-GATE` row 19 aggregate | `CHANGE_REQUIRED` | Clarify phase-sensitive aggregation/re-assertion while retaining the same rows-1–18 conjunction and existing P22 failure semantics. |
| `TABLE-TIER1-GATE` row 20 coverage | `VERIFY_NO_CHANGE` | Predicate coverage set is unchanged. |
| `TABLE-TIER1-GATE` row 21 S9 structural re-measurement | `VERIFY_NO_CHANGE` | Row 21 remains structural re-measurement of the retained seal; event-truth re-derivation belongs explicitly in rows 2 and 4 rather than being silently folded into row 21. |
| Tier-1 gate-row count | `VERIFY_NO_CHANGE` | No row is added or removed; remains 21 after re-derivation. |
| Later repository-only verification wording (cross-cutting §8.7/§9.2/§14.2) | `CHANGE_REQUIRED` | State that later verification recomputes from retained primitive + `S7` bytes and never trusts `S11` predicate results as primitive evidence or claims to re-observe N4a. |
| `V-1`/node-count check | `VERIFY_NO_CHANGE` | Node count remains 12. |
| `V-3` rank check | `VERIFY_NO_CHANGE` | Rank set remains 0…9. |
| `V-4`/`V-5` edge/rank checks | `VERIFY_NO_CHANGE` | Instruments remain valid; they must re-evaluate the 29-row `TABLE-EDGES` and the updated §3.3 edge echo. |
| `V-6` non-edge closure | `VERIFY_NO_CHANGE` | Same equal-rank pair set. |
| `V-7`/`V-8` predicate-code/count checks | `VERIFY_NO_CHANGE` | No predicate/code row is added or removed. |
| `V-9` code uniqueness | `VERIFY_NO_CHANGE` | Failure vocabulary cardinality/uniqueness is unchanged. |
| `V-10` Tier-1 coverage/honesty | `VERIFY_NO_CHANGE` | Rows 2/4 still cover existing predicates; phase semantics must remain honestly labelled as capability vs evidence re-verification. |
| `V-11` code-count check | `VERIFY_NO_CHANGE` | Still 29 code rows. |
| `V-12` field-consumer closure | `CHANGE_REQUIRED` | Extend its declared-field inspection domain to include the §8.2 closed `identity.json` schema so every new primitive field is mechanically shown to have a named consumer/obligation. |
| `V-13` check-count echo | `VERIFY_NO_CHANGE` | No verification row is added; remains 21. |
| `V-14` gate-row count | `VERIFY_NO_CHANGE` | Remains 21. |
| `V-15` load-bearing-table count | `VERIFY_NO_CHANGE` | No new machine-readable table; remains 8. |
| `V-16` topology/self-identity | `VERIFY_NO_CHANGE` | Existing no-self-reference rule remains sufficient; new fields contain no `B` self-identity. |
| `V-18` selector/retention-mode schema scan | `VERIFY_NO_CHANGE` | It already includes §8.2; rerun it against the new fields to prove no security/retention selector was introduced. |
| `V-19` authority/runtime-policy separation | `VERIFY_NO_CHANGE` | Instrument shape remains valid; its §2.2 subject now resolves through the successor authority record. |
| `V-21` authority immutability/path resolution | `VERIFY_NO_CHANGE` | The four immutable authority blobs remain unchanged; the design-record path resolved through §7.2 becomes the successor path without changing the check's rule. |
| `TABLE-VERIFICATION-CHECKS` row count | `VERIFY_NO_CHANGE` | V-12 wording changes but no new check row is required. |
| §17 machine-readable table directory | `VERIFY_NO_CHANGE` | Same eight stable table identities; `TABLE-EDGES` changes internally but no table is added. |
| §17 future-revision addition discipline | `VERIFY_NO_CHANGE` | No new node/stage/rank/predicate/code/check/gate row is being added; the approved edge/schema edit is already justified by this successor ruling. |
| Historical finding/closure-domain sections | `VERIFY_NO_CHANGE` | B+D1 does not rewrite historical review evidence or reopen prior closure sets. |
| Final spec disposition wording | `CHANGE_REQUIRED` | Revision-8 draft/review disposition must be its own current state and must not inherit Revision-7's terminal wording as if unchanged. |

## 3. Bounded hidden-consequence consistency pass

| Question | Answer | Reason |
|---|---|---|
| Does adding `S9 ⟸ S1` alter rank validity? | **NO** | `rank(S1)=1`, `rank(S9)=4`; the dependency satisfies the existing strict rank law. Rank groups remain 10. |
| Does the new `S9` field create any self-reference? | **NO** | The discriminator, two SHA-256 values, and two octet counts are all known before commit `B` exists and contain no `B` commit/tree/blob identity or `identity.json` self-id. |
| Do the two new SHA-256 values fall under existing P20 Mode A because `S1`/`S2` exact preimages are retained? | **YES** | Exact `S1` and `S2` bytes are retained in `S7` and inherited into the additive evidence lineage; these are not orphan/elided digests. |
| Is any new P19 reference class needed? | **NO** | The primitive stores evidence values, not a new reference type; existing retained-object resolution is sufficient for the preimages. |
| Is any privacy-rule widening needed? | **NO** | The approved primitive adds no personal/certificate/raw-discovery/path/full-app value. Existing minimization and complete-app prohibition remain intact. |
| Is any new failure code actually required? | **NO** | The primitive exists to re-establish existing P3a/P3b/P4 truths; their existing fail-closed codes remain the governing semantic outcomes. Seal/retention failures remain covered by existing seal/retention predicates. |
| Does any count/table echo necessarily change? | **YES — dependency-edge echo only.** | `TABLE-EDGES` changes from 28 to 29 rows. Node, rank, non-edge, predicate, code, verification-check, Tier-1-row, and table-directory counts do not change. The old computed `identity.json` byte-size/total is separately stale because the closed schema grows. |

## 4. Phase-1 ruling

The approved B+D1 architecture is representable without an additional owner decision.

Required architecture-level answers for the next spec-edit phase are therefore:

- `NEW_NODE_REQUIRED=NO`
- `EDGE_CHANGE_REQUIRED=YES`
- `SCHEMA_CHANGE_REQUIRED=YES`
- `PREDICATE_TRUTH_CONDITIONS_CHANGED=NO`
- `TIER1_ROWS_2_4_CHANGE_REQUIRED=YES`
- `P20_NEW_MODE_REQUIRED=NO`
- `PRIVACY_RULE_WIDENING_REQUIRED=NO`
- `NEW_FAILURE_CODE_REQUIRED=NO`

No Revision-7 specification edit and no implementation-plan edit is part of this phase.
