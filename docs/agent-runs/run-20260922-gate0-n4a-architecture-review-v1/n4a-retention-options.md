# Gate-0 N4a Retention Architecture Review

Date: 2026-09-22

Status: `READY_FOR_OWNER_ARCHITECTURE_DECISION`

Review branch: `review/gate0-n4a-retention-architecture-v1`

## 1. Scope and non-authorization

This is a narrow architecture / authority review of the certified Revision-7 evidence-DAG design.

This memo does **not**:

- edit Revision-7;
- edit the current implementation plan;
- edit Gate-0 controller state;
- implement code;
- execute build or signing;
- run Stage B;
- call a provider or model;
- authorize Generation-B execution;
- create or alter a runtime policy decision;
- promote Gate 0;
- modify canonical `main`.

Its sole question is how a later repository-only verifier can lawfully re-establish the N4a event-level facts required by `P3a`, `P3b`, `P4`, and Tier-1 rows 2 and 4.

## 2. Verified current authority

The following repository identities were independently re-read before this review:

| Surface | Verified identity / state |
|---|---|
| Gate-0 controller | `controller/gate0/portfolio-v1@246bc4abadbc74a7ff0690cd45b7b606c5354bbc` |
| Static-lint adjudication | `planning/chatgpt-first-remaining-work-v1@56bae5eb9ff5b6c4781911a1c36913ae4d02a234` |
| Certified Revision-7 design | `9c9d1f7e63b7015cf628aadfd493210a430c02f7` |
| Revision-7 design blob | `c2011ad8874a24d8d3459e20cf6d89d53472ccc1` |
| Current plan branch | `chatgpt/gate0-plan-revision-v1@a44f5085b08e467468a4023068fd50144c1981ff` |
| Current plan blob | `de45e6c4129b18f8ebff3bba7a3022e920fe6b49` |
| Diagnostic memo | `docs/agent-runs/run-20260922-nw-g0-plan-revision-v1/static-lint-diagnostic-gr02-if02.md` |
| Canonical main observed at review start | `12e3b199591511f46c9e885008ad69237f462fb7` |

The adjudication classifies `SPL1-IF-02` as `ARCHITECTURE_OR_AUTHORITY_GAP`: Revision-7 has no retained N4a primitive/home from which a later repository-only verifier can independently rederive the event-level facts. It explicitly forbids solving the problem by silently inventing a plan-level field/artifact/edge/node or by weakening the Tier-1 row semantics.

The selected pre-existing architecture is A′: a privacy-reduced, content-addressed build-output projection absorbed by existing node `S9`. The design ruling also fixes the privacy rule that only the governed minimal `S9` projection is tracked and that the complete signed application is not retained.

## 3. Exact problem statement

Revision-7 preserves the expected inputs but not the N4a event primitive.

Before N4a:

- `S1` retains the exact canonical renderer-effective input snapshot, including the effective write root.
- `S2` retains the exact rendered entitlement bytes intended for signing.
- `S3` retains the declared output root and its closed-vocabulary provenance token.
- `S7` freezes `S1`–`S4` as the pre-build anchor.

After N4a:

- `S9` retains the verifier-owned privacy-reduced projection of the signed build output.
- `S8` is the later verifier entitlement extraction.
- `S11` retains predicate and gate results.
- `S12` retains reproducibility evidence.
- `S10` retains post-seal object identities.
- `S13` is the durable package.

None of those surfaces currently retains the primitive observation that connects the past N4a event to the frozen inputs.

The missing event facts are:

1. the actual N4a renderer handoff consumed frozen `S1`, not a re-run or substitute input;
2. because that handoff was the exact `S1`, its effective write root was the frozen effective root, while the retained `S1` / `S3` pair independently satisfies the declared-root/provenance relationship required by `P3b`;
3. the exact entitlement bytes presented at the signer boundary were the frozen `S2`.

A final signed output, a deterministic re-render, or a predicate result can be consistent with those facts without proving that the historical N4a event actually occurred that way.

Therefore the missing object is **event evidence**, not another output-equivalence check.

## 4. Evidence law for any acceptable solution

Any acceptable design must satisfy all of the following:

- The primitive is created by the verifier-owned N4a boundary, not by the producer.
- No producer-authored path selects the measurement subject.
- The primitive records observations/commitments, not `SATISFIED` / `PASS` booleans.
- Its durable copy is content-addressed in Git and later reachable from the evidence package.
- A later verifier can recompute the relevant comparisons from retained repository bytes.
- Exact preimages already retained elsewhere are not duplicated without a reason.
- The full signed application is never retained.
- No human-readable certificate identity, email address, personal name, designated-requirement expression, or standalone team identifier is introduced.
- Raw discovery bytes, raw-discovery hashes/fingerprints, and untracked scratch are not promoted.
- A missing, malformed, cross-generation, non-resolvable, or mismatching primitive fails closed.
- The primitive contains no value that depends on `B`'s own commit SHA, tree SHA, or its own blob id, avoiding self-reference.
- `S10` remains the forward-only home for `B`'s commit/tree/member object identities.
- Later repository-only verification does not claim to re-observe the past event. It independently re-evaluates the predicates from a durable contemporaneous measurement primitive.

Evidence strength remains explicit:

- the N4a boundary measurements are `MEASURED` observations by the verifier role;
- later equality/rebinding against retained `S1` / `S2` is a deterministic comparison over those retained observations;
- no predicate result is promoted into its own primitive evidence.

## 5. Option comparison

| Option | Architecture | P3a/P3b/P4 preserved? | Later repo-only rederivation? | Privacy | Structural cost | Disposition |
|---|---|---|---|---|---|---|
| **A** | Add a dedicated retained N4a primitive artifact/node | Yes, if verifier-owned and content-addressed | Yes | Can be minimal | New node, rank/edge/count/package changes; conflicts with the prior zero-new-node A′ choice unless explicitly superseded | **Technically viable but not preferred** |
| **B** | Extend verifier-owned `S9/identity.json` with a minimal N4a primitive subrecord | Yes | Yes | Minimal; no new personal values | One existing-node schema extension plus dependency/Tier-1 changes | **Recommended** |
| **C** | Change rows 2/4 to infer from post-seal/final output equivalence | No | No for the original event facts | Minimal | Small mechanically, but semantic weakening | **Rejected** |
| **D0** | Runtime verifier records only a PASS/boolean attestation; later verifier trusts it | Nominally asserted, not independently rederived | No | Minimal | Small | **Rejected** |
| **D1** | Runtime verifier captures non-boolean primitive evidence; later verifier independently recomputes bindings | Yes | Yes, within the repository evidence model | Minimal | Verification-semantics clarification; must be paired with A or B for storage | **Viable; recommended as the verification model used by B** |

## 6. Option A — dedicated privacy-minimal N4a primitive

### 6.1 Shape

A dedicated artifact could be introduced as a new node, for example a semantic node named `N4A_BOUNDARY_PRIMITIVE` without reusing the historically dropped `S5` / `S6` identifiers.

Its minimum useful content is the same primitive content proposed for Option B:

- schema discriminator/version;
- SHA-256 and byte count of the exact canonical `S1` byte sequence presented through the verifier-owned renderer handoff;
- SHA-256 and byte count of the exact `S2` entitlement byte sequence presented through the verifier-owned signer handoff.

The new node would not retain:

- a producer path;
- the scratch destination path;
- a capability token;
- raw discovery;
- the complete signed app;
- certificate CN/email/personal name;
- a predicate result boolean.

### 6.2 Exact bytes versus digests

Exact duplicate copies of `S1` and `S2` are unnecessary because their exact preimages already exist byte-for-byte in `S7`.

For these two handoff facts, a domain-defined SHA-256 commitment plus byte count is sufficient **only because**:

1. the exact referenced preimages are already durably retained;
2. the commitment is measured by the verifier over the exact object handed through the governed boundary;
3. the later verifier recomputes the commitment from the retained preimage;
4. the event record is content-addressed and generation-bound.

Retaining a second copy of the same bytes would not by itself prove that the copy was actually handed to the renderer or signer. The evidentiary gain comes from verifier-owned contemporaneous capture at the boundary, not from duplication.

If the future runtime can expose only a mutable caller-selected path and cannot guarantee that the measured bytes are the same immutable bytes consumed by the child process, the event must fail closed; neither a digest nor a duplicate copy cures that TOCTOU problem.

### 6.3 Ownership, creation and retention

Owner: verifier role.

Creation time: N4a, at the exact renderer and signer handoff boundaries.

Durability time: no later than N4b, before any N5 measurement. The durable home must be a tracked Git object inherited by `S13`.

### 6.4 Graph consequence

A genuinely separate node requires:

- a new `TABLE-NODES` row;
- a rank between the frozen pre-build inputs and downstream verification;
- explicit edges from the primitive to the retained inputs it records;
- downstream edges from `S9` / verification consumers as appropriate;
- count/check updates for node/rank/edge closure;
- package-membership updates.

A standalone commit inserted between `S7` and `S9` is especially unattractive because Revision-7 fixes `parent(B) = S7`. Preserving that law would require the new artifact to be folded into `B` anyway or would require a larger topology revision.

### 6.5 Authority consequence

Option A requires:

- Revision-7 spec revision: **YES**
- new owner ruling: **YES**
- node-table change: **YES**
- edge-table change: **YES**
- schema change: **YES**
- predicate wording change: **NO semantic weakening required**
- Tier-1 table change: **YES**
- privacy-rule change: **NO in substance**, but the prior design ruling that only the governed minimal `S9` projection is tracked would need explicit supersession or amendment.

### 6.6 Assessment

Option A is technically viable, but it recreates a structure the earlier A′ architecture deliberately avoided. It should be reconsidered only if the N4a primitive cannot be coherently absorbed into the existing verifier-owned `S9` seal.

## 7. Option B — extend existing S9 schema

### 7.1 Best existing home

`S9` is the architecturally coherent home.

Reasons:

1. `S9` is verifier-owned.
2. `S9` is created at N4b immediately after N4a and before N5.
3. Its `identity.json` is already the lawful home for post-build derived values that are known before commit `B` exists.
4. `S9` is content-addressed as commit `B`.
5. `S13` inherits `S9` byte-for-byte.
6. The earlier architecture review explicitly selected A′ because verifier-owned build-boundary evidence could be absorbed by existing `S9` without a new node.
7. Extending `S11` would be self-referential because `S11` contains predicate results.
8. Extending `S10` would be temporally late and would confuse the forward-only identity home with event evidence.
9. Extending only the ledger would weaken the evidence graph into a bookkeeping surface rather than a governed content-addressed artifact.

### 7.2 Minimal schema delta

Add one closed nested object to `S9/identity.json`, conceptually:

`n4a_boundary_primitive`

with exactly:

| Field | Meaning |
|---|---|
| `format` | fixed schema discriminator, e.g. `N4A_BOUNDARY_PRIMITIVE_V1` |
| `renderer_input_sha256` | SHA-256 measured by the verifier over the exact canonical `S1` bytes passed through the governed renderer input boundary |
| `renderer_input_octets` | byte count of that exact renderer input |
| `signer_entitlements_sha256` | SHA-256 measured by the verifier over the exact entitlement bytes passed through the governed signer boundary |
| `signer_entitlements_octets` | byte count of that exact signer input |

No additional path, token, raw-discovery value, certificate identity, or result boolean is needed.

Existing `identity.json` fields already bind `B` to parent `S7` and the authority context. The parent relationship makes the exact `S1`, `S2`, and `S3` preimages generation-specific without duplicating them in this subrecord.

### 7.3 How P3a is later rederived

The later verifier:

1. resolves `B` from the governed repository identities, never from a caller path;
2. reads `identity.json` from `B`;
3. follows `parent(B) = S7`;
4. reads exact `S1` bytes from `S7`;
5. recomputes SHA-256 and byte count of `S1`;
6. requires exact agreement with the retained N4a renderer-handoff commitment.

The architecture also requires that the runtime boundary producing the commitment be the sole admissible renderer-input channel. If the implementation exposes a bypass/re-discovery channel, the capability check fails closed. Thus the retained commitment is evidence of the actual event, while interface closure proves that the committed handoff is the governed renderer input.

### 7.4 How P3b is later rederived

No separate raw write-root field is needed in `S9`.

The later verifier:

1. establishes by the P3a procedure that the N4a renderer handoff was exact `S1`;
2. parses the effective write root from that retained exact `S1`;
3. reads exact `S3` from the same parent `S7`;
4. re-executes the existing unique-resolution / declared-root / provenance-token checks.

Because the N4a handoff is bound to the whole exact `S1`, the effective write root used by that handoff is bound without duplicating an absolute path in a second artifact.

This is more privacy-minimal than writing the absolute root again or inventing a new root-specific digest whose scalar preimage would need separate retention semantics.

### 7.5 How P4 is later rederived

The later verifier:

1. reads exact `S2` from parent `S7`;
2. recomputes SHA-256 and byte count;
3. compares both with `signer_entitlements_sha256` and `signer_entitlements_octets`;
4. also performs the P3a binding above, because P4 includes the renderer-input clause.

This does not infer signer input from the final signed output. It compares a contemporaneous verifier-owned signer-boundary measurement with the already retained exact intended bytes.

### 7.6 Why hashes are sufficient here

The digest fields are not substitutes for absent preimages. Their exact preimages are already retained in `S7`.

The later verifier therefore holds both:

- the durable exact preimage (`S1` or `S2`), and
- the durable content commitment measured at N4a.

That is materially different from retaining only an orphan digest of scratch bytes.

The byte count is retained as a cheap structural guard and to make the event record explicit about the measured byte sequence. SHA-256 remains the cryptographic content-binding mechanism already used throughout the design; no stronger claim than the repository's existing content-identity trust model is introduced.

### 7.7 Creation law

The critical rule is about *where the numbers come from*.

The fields must be generated by the verifier-owned boundary from the exact immutable byte object that it passes onward.

They must **not** be accepted as parameters from:

- the producer;
- the build script;
- the runtime adapter result;
- a caller-supplied path;
- an existing predicate result;
- a ledger row.

If the actual runtime API cannot give the verifier identity-preserving control over the consumed byte object and instead leaves a mutable-path substitution window, N4a must fail closed. The specification must not manufacture confidence by hashing before or after an uncontrolled window.

### 7.8 Temporal and self-reference consistency

All five proposed fields are known before `B` exists.

Therefore:

- they can be placed in `identity.json` before `B` is committed;
- they do not contain `B`'s own commit SHA;
- they do not contain `B`'s tree SHA;
- they do not contain `identity.json`'s own blob id;
- `S10` remains the forward-only home for those post-`B` identities;
- no temporal inversion is introduced.

### 7.9 Dependency-edge consequence

A schema extension that serializes an identity derived from the N4a `S1` handoff makes `S9`'s bytes directly depend on `S1`.

Therefore the revised sole graph of record should add at least:

- `S9 ⟸ S1` with an identity-recording edge semantics consistent with the existing `S9 ⟸ S2` `RECORDS_IDENTITY` edge.

The existing `S9 ⟸ S2` edge already covers the new signer-input commitment.

No new `S9 ⟸ S3` edge is required **if no S3-derived value is serialized into the new subrecord**. P3b can be re-executed later from `S1` and `S3` already retained in the common parent `S7`. If a future revision chooses to serialize an S3-derived commitment, then an explicit S9-to-S3 edge becomes mandatory.

### 7.10 Retention and privacy consequence

The two SHA-256 values have retained preimages in `S7` and therefore belong to the ordinary retained-object case, not the measurement-only elision exception.

No privacy-rule widening is needed:

- no full app is retained;
- no raw discovery is retained;
- no path is duplicated;
- no certificate identity is added;
- no standalone team identifier is added;
- no scratch reference becomes durable.

The new fields satisfy the existing admission rule because they are consumed directly by P3a/P3b/P4 re-verification.

### 7.11 Tier-1 consequence: phase-sensitive verification without weakening

The current table combines an entry-time capability gate with later re-assertion.

The revised specification should make the two phases explicit for rows 2 and 4:

**Pre-entry capability evaluation**

- row 2 proves the implementation has a verifier-owned, no-re-discovery renderer handoff and fails a forced bypass/re-render attempt;
- row 4 proves the signer boundary measures the actual signer input and fails a substituted signer input;
- this phase does not claim that a future N4a event has already occurred.

**Generation re-assertion / later repository-only evaluation**

- row 2 additionally rederives P3a/P3b from `S9.n4a_boundary_primitive` plus parent `S7`;
- row 4 additionally rederives P4 from that same primitive plus exact `S2` in `S7`;
- absence or mismatch of the primitive is fail-closed;
- no runtime re-execution is required for the later read-only audit.

This is a strengthening/clarification of evidence sourcing, not a weakening of P3a/P3b/P4.

### 7.12 Authority consequence

Option B requires:

- Revision-7 spec revision: **YES**
- new owner ruling: **YES**
- node-table change: **NO**
- edge-table change: **YES** — at minimum `S9 ⟸ S1`
- schema change: **YES** — closed `S9/identity.json` field set
- predicate wording change: **NO semantic predicate change is required**
- Tier-1 table change: **YES** — rows 2 and 4 must name the durable primitive and distinguish entry capability from generation re-assertion
- privacy-rule change: **NO**

Because the existing certified spec freezes exact counts, the spec revision must also update every mechanically derived node/edge/table-count echo and verification check affected by the added edge/schema field. That bookkeeping is part of the future spec revision, not this memo.

## 8. Option C — revise Tier-1 semantics to use post-seal equivalence

Candidate forms include:

- infer P4 from the final embedded entitlements;
- infer P3a from reproducibility `P14`;
- infer P3a/P3b from `S9` output equivalence;
- accept S11's recorded predicate result in place of the event primitive.

These are not equivalent evidence.

A deterministic re-render shows that `S1` *can* produce `S2`. It does not prove the historical N4a render *did* consume `S1`.

The signed output can contain entitlements equal to `S2` while still failing to prove which exact byte object was handed to the signer.

The sealed output can be consistent with the expected write root without proving the N4a handoff used that root/provenance path.

Therefore output equivalence cannot prove the original event-level claims.

### Authority consequence

A genuine Option C adoption would require:

- Revision-7 spec revision: **YES**
- owner ruling: **YES**
- node change: **NO**
- edge change: possibly **NO**
- schema change: possibly **NO**
- predicate wording change: **YES**
- Tier-1 table change: **YES**
- privacy-rule change: **NO**

But those changes would weaken or replace P3a/P3b/P4 rather than preserve them. Option C is rejected for this mission.

Reconsideration trigger: only an explicit owner decision that the original event-level guarantees are no longer required, followed by a deliberate specification revision that says so. It must never occur as a plan-level shortcut.

## 9. Option D — split runtime event verification from later read-only verification

### 9.1 D0: boolean/result attestation

A runtime verifier could evaluate P3a/P3b/P4 and later retain only:

- `P3a = SATISFIED`;
- `P3b = SATISFIED`;
- `P4 = SATISFIED`.

That is not independent later verification.

It asks the later verifier to trust the conclusion it is supposed to verify and is therefore equivalent to using the S11 result as its own primitive.

**D0 is rejected.**

### 9.2 D1: primitive-bound runtime measurement plus later rederivation

A legitimate split is:

1. at N4a, the verifier measures the exact renderer and signer handoff subjects;
2. at N4b, those non-boolean primitive measurements become content-addressed retained evidence;
3. later, a repository-only verifier independently re-executes the comparisons against retained `S1`, `S2`, and `S3`.

This is independent verification in the only defensible retrospective sense: the later verifier does not trust the prior predicate result and does not infer from final output; it independently evaluates the predicate over durable contemporaneous event evidence.

It is **not** independent physical re-observation of a past event, which is impossible after the transient event has ended.

Cryptographic/content-addressed binding is sufficient only when the retained subject is the primitive measurement itself and its exact comparison preimages remain resolvable. It is not sufficient for a free-floating boolean.

D1 therefore needs a durable home. Paired with Option B, it is coherent and minimal.

### Authority consequence

D1 paired with B requires the same Revision-7 / owner / schema / edge / Tier-1 changes as Option B. D1 alone, without A or B, is incomplete because it has no durable primitive home.

## 10. Rejected alternatives

The following are explicitly rejected:

### R1 — S11 predicate result as primitive evidence

Rejected as self-referential. A result cannot be the primitive from which that same result is independently rederived.

Reconsider only if S11 is split into a lower-ranked primitive-evidence artifact and a later result artifact — which would itself be a new architecture requiring owner/spec revision and would be structurally inferior to S9 absorption.

### R2 — infer signer input from final signed output

Rejected. Final-output equality does not establish the historical signer-input handoff.

No reconsideration trigger is identified while P4 remains an event-level predicate.

### R3 — use untracked `.stage-b-build` or other scratch

Rejected. Scratch is neither durable nor repository-only resolvable and is explicitly excluded by the retention model.

No reconsideration trigger is identified under the current repository-as-durable-memory architecture.

### R4 — retain complete signed application

Rejected by the governing privacy ruling and unnecessary for this gap. It would also retain certificate-related personal data that the selected A′ architecture deliberately excludes.

Reconsideration would require a new privacy architecture and owner ruling, not this N4a gap.

### R5 — retain raw producer-authored app/output paths as the event subject

Rejected. It restores producer subject selection and reopens the exact authority defect the verifier-constructed destination architecture removed.

No reconsideration trigger is identified.

### R6 — retain a destination capability token

Rejected. A capability token proves possession/association at most; it does not prove renderer-input or signer-input byte identity, and it creates an unnecessary durable secret-like value.

No reconsideration trigger is identified.

### R7 — duplicate exact S1/S2 bytes as "N4a evidence" without verifier-owned handoff capture

Rejected. A copy proves only that those bytes existed, which S7 already proves. It does not prove the historical consumer received them.

Reconsider only if exact duplicate bytes are required for a future boundary mechanism whose consumed object cannot otherwise be content-addressed, and only with a new proof that duplication actually closes the event binding rather than merely adding storage.

### R8 — weaken P3a/P3b/P4 silently

Rejected. Any future semantic weakening requires explicit owner decision and a new certified specification.

## 11. Recommended architecture candidate

**Recommended option: B, using D1 as its verification model.**

The candidate is:

> At N4a, the verifier-owned boundary measures only the exact `S1` renderer input and exact `S2` signer-entitlement input that it actually passes onward. At N4b, those measurements are frozen as a small closed `n4a_boundary_primitive` subrecord inside existing verifier-owned `S9/identity.json`, which is committed as `B` and inherited by `S13`. A later repository-only verifier resolves `B` without a caller path, reads exact `S1`/`S2`/`S3` from parent `S7`, recomputes the N4a bindings, and independently re-evaluates P3a/P3b/P4. S11 may record the resulting predicate outcomes but is never the evidence source.

This candidate preserves:

- **P3a**: actual renderer handoff is content-bound to frozen `S1`;
- **P3b**: actual renderer handoff is bound to the `S1` containing the effective root, and the later verifier independently rechecks its relationship to `S3`;
- **P4**: actual signer handoff is content-bound to exact frozen `S2`, and the renderer clause is rechecked through the P3a binding;
- **Tier-1 row 2**: capability enforcement at entry plus generation-specific retained-event reassertion;
- **Tier-1 row 4**: capability enforcement at entry plus generation-specific retained-event reassertion;
- **verifier ownership**: the producer supplies no commitment value;
- **no producer-selected subject**: later resolution begins from governed Git identity, not a caller path;
- **fail-closed behavior**: missing/malformed/mismatched event primitive fails;
- **privacy minimization**: no new raw path or personal signing identity;
- **no whole-app retention**;
- **temporal ordering**: all primitive fields exist before `B`, with `S10` still forward-only;
- **S10/S13 non-self-reference**;
- **read-only later verification**;
- **Git/content-addressed durability**;
- **no scratch dependency**;
- **no inference from final output alone**.

## 12. Exact authority/spec changes required if the owner selects B

A future, separately authorized specification revision would need to make all of the following explicit.

### 12.1 Design ruling

Create a new durable owner/design ruling that:

- selects S9 absorption for the N4a primitive;
- states that this is an amendment/supersession only to the extent necessary to add the primitive to the governed minimal S9 projection;
- preserves the ban on complete-app retention;
- preserves runtime-policy separation;
- preserves no provider/model/build/sign authorization;
- preserves the existing privacy prohibition.

### 12.2 TABLE-NODES

No new node.

Amend the `S9` purpose/schema description so its verifier-owned seal includes the N4a boundary primitive.

### 12.3 TABLE-EDGES

Add at least:

- `S9 ⟸ S1` / `RECORDS_IDENTITY`.

Keep the existing `S9 ⟸ S2` identity edge.

Do not add `S9 ⟸ S3` unless the revised S9 schema actually serializes an S3-derived value.

Update all mechanically derived edge-count echoes/checks.

### 12.4 S9 identity.json schema

Extend the closed field enumeration with exactly the minimal N4a boundary subrecord specified in §7.2 of this memo.

No path/token/personal-value field is added.

### 12.5 P3a/P3b/P4

Do **not** weaken their truth conditions.

The spec may add an evidence-source clause saying that generation-specific retrospective evaluation consumes the retained S9 N4a primitive plus S7 preimages. That is an evidentiary clarification, not a replacement of the predicates.

### 12.6 TABLE-TIER1-GATE

Revise rows 2 and 4 to distinguish:

- pre-entry capability enforcement; and
- pre-N7 / later generation-specific re-verification from retained N4a primitive evidence.

Absence of a generation-specific primitive after N4a is not `SATISFIED`.

### 12.7 Retention / P20

Keep the existing two-mode retention law.

The new N4a SHA-256 commitments have retained preimages in S7 and therefore must resolve as ordinary retained-object evidence, not as a new measurement-only exception.

No new retention mode or producer-selectable retention selector is permitted.

### 12.8 Privacy

No privacy-rule change is required.

The new record contains only content commitments and byte counts for already-retained S1/S2 data. It must not duplicate absolute paths, raw discovery, or signing identity.

## 13. Unresolved questions

These questions require the future owner/spec revision to choose precise wording; they are not implementation decisions made here.

1. **Digest sufficiency wording.** The recommended design treats SHA-256 + byte count as the N4a event commitment because the exact S1/S2 preimages are already retained. The revised spec should explicitly state this evidentiary model so "byte-for-byte" is not later misread as requiring a second duplicate preimage.
2. **Boundary atomicity.** The future implementation must demonstrate that the verifier computes each commitment over the exact immutable object handed to the consumer, with no mutable-path substitution window. If the platform adapter cannot provide that property, the architecture must return for reconsideration rather than record a weaker event.
3. **Tier-1 phase vocabulary.** Revision-7 needs one unambiguous vocabulary for entry-time capability evaluation versus generation-specific re-assertion so a pre-entry test cannot be mistaken for evidence that a future N4a event already occurred.
4. **S9 schema naming.** The exact field names may change in the spec revision, but the semantic field set must remain closed and minimal.

None of these questions requires implementation or runtime execution to decide.

## 14. Owner-decision surface

The owner decision requested by this memo is narrow:

**Decision B — accept or reject the following architecture candidate:**

- retain the N4a primitive inside existing verifier-owned `S9/identity.json`;
- retain only verifier-measured SHA-256 + byte-count commitments for the exact S1 renderer handoff and exact S2 signer-entitlement handoff;
- use existing parent `S7` as the durable exact-preimage source for S1/S2/S3;
- add the required S9-to-S1 dependency edge;
- preserve P3a/P3b/P4 truth conditions;
- revise Tier-1 rows 2 and 4 only to make entry-capability versus generation-reassertion evidence sourcing explicit;
- preserve current privacy rules and complete-app prohibition;
- require later repository-only verification to recompute from the retained primitive rather than trust S11.

If accepted, the next authorized artifact would be a **Revision-7 successor specification revision**, not an implementation-plan edit and not implementation.

## 15. Terminal review state

- `G0_N4A_ARCH_REVIEW_STATUS = READY_FOR_OWNER_ARCHITECTURE_DECISION`
- `VIABLE_OPTIONS = A, B, D1`
- `REJECTED_OPTIONS = C, D0, R1-R8`
- `RECOMMENDED_OPTION = B`
- `REQUIRES_SPEC_REVISION = YES`
- `REQUIRES_OWNER_RULING = YES`
- `REQUIRES_NODE_CHANGE = NO` for the recommended option
- `REQUIRES_EDGE_CHANGE = YES`
- `REQUIRES_SCHEMA_CHANGE = YES`
- `REQUIRES_PREDICATE_OR_TIER1_CHANGE = YES` because Tier-1 rows 2 and 4 require explicit evidence-source/phase revision; P3a/P3b/P4 themselves need no semantic weakening
- `IMPLEMENTATION_PLAN_EDITED = NO`
- `REVISION7_SPEC_EDITED = NO`
- `CANONICAL_MAIN_CHANGED = NO`
