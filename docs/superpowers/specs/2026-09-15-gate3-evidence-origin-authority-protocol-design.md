# Gate-3 Evidence-Origin Authority Protocol — Design Specification

**Artifact status:** `DESIGN_SPEC — APPROVED ARCHITECTURE, AWAITING OWNER REVIEW`
**Gate:** Gate 3 — Editing / QC
**Maturity at entry:** `M1_CONTRACTED` (unchanged; ceiling `M3_SYNTHETIC_READY`)
**Supersedes:** nothing. This specification is **additive**. It does not rewrite the Gen-1 or Gen-2
freeze/evidence artifacts, the round-1 or re-certification evidence, or any canonical contract.
**This artifact authorizes no implementation.** It is a design specification only.

> **Non-claim.** Static design only. No production code, test, schema, script, canonical contract or
> `main` write is authorized or performed by this artifact. `RT-01`–`RT-04` are **not** authorized and
> were **not** executed. No maturity promotion, no Gate promotion, no production or real-media
> authority, no provider/cloud/model call.

---

## 1. Context and Problem Statement

Gate 3 ("Editing / QC") converts semantic/measured candidate evidence into source-native
deterministic refinements, an editorial plan, a rendered output, and a technical-QC / receipt
projection. Two bounded remediation generations (Gen-1, Gen-2) were executed against the
selected-candidate substrate. Both ended in a blocked certification.

Gen-2's fresh three-lane certification ran a full green verification surface — `73` test modules,
`667` executed tests, runner exit `0`, `verify-gate3: PASS`, static checks `OVERALL: PASS` — and the
adversarial lane still produced **11 EXPLOIT results from a 62-attack corpus**. The root independently
reproduced three load-bearing blockers. **Green test surfaces and architectural correctness are
therefore demonstrated to be independent in this codebase.**

The problem this design addresses is **not** "three bugs". The problem is that Gate 3 has no shared
admission property for authority-bearing records. Each consumer seam implements a *partial* check of
its own, so authority can be created from caller-authored record **shape** rather than from
attributable, replayable **evidence origin**. Every generation that closed the seams a certifier
reached left the property unexpressed, and the next seam reopened the same class.

### 1.1 Verified Gen-2 failure class

Independently reproduced at the certified Gen-2 bytes (see §2 for exact SHAs):

| ID | Defect | Verified evidence | Authority defeated |
| --- | --- | --- | --- |
| `GEN2-BLK-1` | A fabricated nine-scalar `MATCHED` support record with no byte authority, no C2 entry and no mapping is admitted for a technical `PASS`. | `may_consume_for_pass → True`; `QCReport(technical).status → PASS` | FR-14; FR-06 |
| `GEN2-BLK-2` | T8 DTS evidence is enforced only in the `source_frame` domain, so a `source_pts` entry over bytes measuring `has_b_frames=1, pts_equals_dts=False` binds with the DTS evidence deleted. | Deleting `dts_ticks` from a reorder-byte `source_pts` binding entry leaves `is_binding_eligible` **True** | Frozen invariant T8 (owner-ratified scope, §14); FR-02 |
| `GEN2-BLK-3` | A six-scalar bare caller `dict` licenses a cross-space FR-12 `DUPLICATE`. | `determine_relations([...],[bare]) → RELATIONS_RECORDED, ['DUPLICATE']`; adding any of `artifact_type`, `digest`, `parents`, `retention`, `availability`, `producer_attempt_id`, `mapping_artifact_ref` changes **nothing** — those keys are never read | FR-12; FR-04 |
| `ADJ-1` | `refinement_id` does not content-address the evidence, so records with the same apparent ID and different evidence are indistinguishable. | Three records sharing one `refinement_id` — honest, `dts_ticks` deleted, `dts_ticks=[999999]` — are **all** binding-eligible, with three different C2-entry digests | FR-11; "same-ID/different-evidence" distinguishability |

`ADJ-1` was discovered during the architecture adjudication (not previously reported) and is the
reason this design must treat the class as larger than the three reported blockers.

### 1.2 The missing property, stated once

Authority-bearing consumer seams in the Gen-2 code enforce these obligations **inconsistently and
partially**:

| Seam | Enforced | Not enforced |
| --- | --- | --- |
| FR-14 QC support (`evidence.py`) | class/method/replay shape; attestation covers the **subject key**; declared digest == resolved digest; `MEASURED` → byte authority | that a `MATCHED` record's **own match evidence** is attributable; that a verifier observed the **evidence** rather than only the subject |
| FR-02 T8 (`refinement.py`) | requirement re-derived from measured bytes; declared reorder facts must match measurement | **presence** of the required evidence in the `source_pts` domain |
| FR-12 relation (`relations.py`) | hop/method/param/sample/residual types; recomputed `validate_hop` status; declared domain pair connectivity | that the mapping **is an artifact at all**, is bound to a producer, or is replayable |
| FR-11 identity (`refinement.py`) | digest closure over attempt + revision + stream + interval + domain + **source bytes** | the **evidence content** the identity denotes |

The correct reading of this evidence is **one missing admission property, instantiated per artifact
type** — not three unrelated defects, and not one universal record. The existing codebase already
implements the property correctly in one place (`verified_measurement_artifact(...,
require_resolved_bytes=True)` re-hashes the named bytes), which proves the substrate can express it.

**Classification: MIXED — the load-bearing problem is an architectural admission/provenance gap.**
Bounded companion defects (`MAJOR-A1` CLI/attempt identity; the `source_pts` T8 presence check) ride
along. `MAJOR-A2` (run evidence) and `B55` (principal authority) are **capability decisions** taken
by the owner in §3, not defects to patch.

### 1.3 Repository state this design starts from

| Field | Value | Status |
| --- | --- | --- |
| Certified Gen-2 production code | `a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932` | VERIFIED |
| Gen-2 evidence tip (design base) | `96b1ba41f52e34fd4c7b6bdafce895cb4703960a` | VERIFIED |
| Relationship | `96b1ba4` is a **descendant** of `a4fb19f4` whose tip is docs-only: `git diff --name-only a4fb19f4 96b1ba4 -- src tests schemas scripts` is **empty**. The production payload at both is byte-identical. | VERIFIED |
| Superseded selected branch | `experiment/gate3-selected-candidate-v1` @ `1ac03aa` | VERIFIED — **21 commits behind, pre-Gen-2** |
| Canonical contract blob | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` | VERIFIED unchanged |
| Certification status | `STATIC_RE_CERTIFICATION_BLOCKED_AFTER_GEN2` | VERIFIED |

---

## 2. Governing Authority and Base Succession

### 2.1 Authority hierarchy (highest first)

1. **Owner instruction for this epoch** (the architecture ruling that approved this design and
   refined OD-1…OD-7).
2. **Canonical shared contracts** — `docs/architecture/CANONICAL_CONTRACTS.md`
   (blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`) and `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`.
   **Read-only. Not modified by this design.**
3. **`docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_AUTHORIZATION.md`** — write scope and
   non-authorizations.
4. **`docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md`** — binding execution contract;
   §2 frozen invariants; §3 evidence discipline; §4 FR-01…FR-15; §10 static-certification gate.
5. **`docs/superpowers/specs/2026-09-13-gate3-editing-qc-approved-design.md`** and its
   **owner-resolutions addendum** — approved architecture baseline `36f50020…`; T1–T11.
6. **Frozen tests and fixtures.** Governing authority is **above** tests. Where a frozen test encodes
   an under-specified property, the test is **re-shaped under owner authority** — never deleted and
   never weakened to preserve a defect.
7. **This specification** — a design artifact. It creates no authority until implemented and
   independently certified.

**Design §10** (`Emission / consumption rules`) explicitly authorizes Gate 3 to impose **stricter
local** requirements on "what Gate 3 consumes for bindings / status projections / technical `PASS`",
and design §22.2 already **rejected** rejecting evidence at ingress in favour of *"evidence-preserving
admission plus a provenance-based binding bar"*. This design **implements that already-approved bar**.
It is not a new architecture.

### 2.2 Base and branch succession

* `experiment/gate3-selected-candidate-v1` is **preserved as historical selected-candidate lineage**
  and is **superseded as the future implementation base**. It must **not** be rewritten, reset,
  force-updated or destroyed.
* `gen2/integration` is **immutable historical certification evidence** and must not be rewritten.
* **The authoritative future implementation base is:**
  * evidence tip `96b1ba41f52e34fd4c7b6bdafce895cb4703960a`
  * production payload `a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932`
  * relationship: docs-only descendant; `src/`, `tests/`, `schemas/`, `scripts/` byte-identical.
* **This design spec branch:** `planning/gate3-authority-protocol-v1`, created from exact
  `96b1ba41f52e34fd4c7b6bdafce895cb4703960a`. **Docs-only.**
* **Recommended future implementation branch (NOT created by this artifact):**
  `experiment/gate3-authority-protocol-v1`, to be created from the same exact base **after** the design
  and the implementation plan are approved.

### 2.3 Rulings carried from the architecture adjudication

Owner decisions **OD-1…OD-7** from the Post-Gen-2 Architecture Adjudication are **superseded/refined**
by the owner architecture ruling as follows. Where this table and the ruling differ, **the ruling
governs**.

| Original | Adjudication position | Owner resolution | Status |
| --- | --- | --- | --- |
| **OD-1** Gen-3 base ref | Ambiguous; selected branch stale | Base is `96b1ba4` / `a4fb19f4`; selected branch superseded; planning branch from `96b1ba4` | **CLOSED** (§2.2) |
| **OD-2** T8 scope | Recommended both-domains; owner ratification requested | **RATIFIED both domains**, stream-conditioned, *"does NOT mean `source_pts` universally requires complete frame enumeration"* | **CLOSED** (§14) |
| **OD-3** authority amendment | Approve bounded protocol under design §10 | **APPROVED** under bounds A–E | **CLOSED** (§4, §6) |
| **OD-4** identity strategy | Separate `evidence_digest`, do not move `refinement_id` | **APPROVED** as stated | **CLOSED** (§15, §16) |
| **OD-5** per-module run evidence | Not currently required by frozen text; owner to decide | **OWNER CHOICE: authorize a bounded per-module execution evidence surface** — no residual | **CLOSED** (§17, §18) |
| **OD-6** B55 principal authority | Accept as documented boundary; record M4 prerequisite | **Refined + naming FINAL:** `export_eligible` is the **authority-bearing** actual production/export authority; `export_plan_structurally_valid` is the **separate** structural property; `export_plan_structurally_valid ≠ export_eligible` and the former may be `true` while the latter is `false`. Bare principal strings are **not** evidence-backed; actual export authority **fails closed / is unreachable**; frozen positive tests requiring a bare struct literal to become production-authorized are **re-shaped under owner authority**; real-human principal attestation is a later capability | **CLOSED** (§20.3) |
| **OD-7** tail extent | `last_frame_extent` non-binding; leave as-is | **APPROVED** as stated; no FR-03 reopening | **CLOSED** (§21) |

---

## 3. Owner Rulings Recorded

This section records each ruling verbatim in intent, so the specification is self-contained and no
future implementer must recover it from chat history.

* **R-1 Architecture.** Approach B is approved: a **bounded Gate-3-local artifact-borne
  authority/admission protocol**. Classification remains **MIXED**, with the load-bearing problem an
  architectural admission/provenance gap. Candidate-A remains the selected substrate.
* **R-2 What it is not.** Not a universal provenance super-record; not a new evidence class; not a
  repository-global admissibility matrix; not a stored `authoritative=true` field; not a
  capability/HMAC trust-root system; not a seam-by-seam Gen-3 patch set.
* **R-3 What it is.** **One shared set of authority-admission obligations, implemented once, with
  domain-specific adapters for existing Gate-3 artifact types.**
* **R-4 (bound E applied).** The protocol must cover, as applicable: (1) origin resolution; (2) subject
  binding; (3) verifier/producer attribution or delegation; (4) replay/recomputation; (5) evidence
  distinguishability / content binding. **A consumer must derive admissibility.** **Caller-provided
  scalar equality alone is never sufficient authority.** Missing / unresolvable / mismatched
  provenance **fails closed**.
* **R-5 Base succession.** As §2.2.
* **R-6 T8 scope.** As §14.
* **R-7 Bounds A–E.** No universal record; no stored authority flag; shape-only remains shape-only;
  no new evidence class; every obligation must map to a governing FR/T requirement or a reproduced
  authority escape.
* **R-8 Evidence identity.** Do not change the `refinement_id` preimage. Use a separate
  evidence-binding identity. As §15/§16.
* **R-9 MATCHED authority (correction).** A byte-bound `MEASURED`/C2 record does **not** become
  authoritative `MATCHED` evidence merely because `evidence_class` is changed to `MATCHED`. An honest
  positive `MATCHED` control must be re-shaped to contain or resolve (1) the underlying
  byte-bound/source evidence for the subjects **and** (2) an authoritative Match/relation/mapping
  artifact proving why those subjects are matched/comparable. **Do not weaken FR-14 to keep the old
  fixture green.** As §10.
* **R-10 Mapping / FR-12.** A bare scalar mapping dictionary cannot authorize cross-space
  Match/`DUPLICATE`/`OVERLAP`. Artifact provenance is **additional** admission authority and does
  **not** replace T10 verification. An FR-04 `unverified` mapping can **never** authorize FR-12
  comparability. As §11.
* **R-11 QC / FR-14.** As §13.
* **R-12 FR-07 run evidence.** As §17/§18.
* **R-13 FR-07 CLI / attempt identity.** As §19.
* **R-14 B55 / real authority (naming FINAL).** As §20.3: `export_eligible` is the authority-bearing
  actual production/export authority; `export_plan_structurally_valid` is the separate structural
  property; the former may be `false` while the latter is `true`.
* **R-15 Tail extent.** As §21.
* **R-16 Candidate-A.** Retained. **Reconsideration trigger:** if the design or later implementation
  proves the protocol cannot be expressed without changing canonical contracts, T1–T11, the evidence
  classes, or introducing a new trust root — **STOP** and reopen Candidate-A / subsystem architecture
  rather than forcing the amendment. As §33.

---

## 4. Non-Goals

This design explicitly does **not**:

1. Introduce a universal provenance super-record or a single shared artifact type.
2. Introduce a sixth evidence class, or alter the five canonical classes
   (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`) or the
   `NOT_OBSERVED` state marker.
3. Create a repository-global producer→evidence-class admissibility matrix (rejected by design §22.1
   and by canonical-contract ownership).
4. Persist a generic `authoritative: true` or equivalent self-asserted status field.
5. Introduce a capability/HMAC token system, a signing key, or any new trust root.
6. Build a real-human principal registry, principal attestation subsystem, or policy-decision store.
7. Build a general CI framework, metrics platform, database, or telemetry subsystem.
8. Change `T1`–`T11` text, canonical contracts, or the `refinement_id` preimage.
9. Redesign tail semantics or make `last_frame_extent` authoritative.
10. Widen real-media, production, provider, model, or protected-archive authority.
11. Add third-party dependencies, a lockfile change, or network access.
12. Authorize runtime certification, maturity promotion, or Gate promotion.
13. Implement anything. This artifact is a specification.

---

## 5. Authority Hierarchy Inside the Protocol

The protocol introduces a strict separation that must be mechanically enforced (§5.4).

### 5.1 Three tiers of assertion

| Tier | Meaning | Who may rely on it |
| --- | --- | --- |
| **Shape** | The record declares a well-typed, internally consistent structure. | Schema validation, producer/schema-agreement checks, diagnostics. **Never** binding, Match, QC-PASS, or receipt authority. |
| **Admissibility** | Origin resolution + subject binding + attribution + replay + evidence identity all succeed for the consuming context. | The specific consumer that requested it, for the specific subject, in the specific domain. |
| **Structural export-plan validity** (`export_plan_structurally_valid`) | A plan's chain is internally valid and syntactically export-shaped. | Structure/diagnostic consumers only. **Distinct from** — and never a substitute for — `export_eligible` (§20.3). |

### 5.2 Absolute rules

* `is_structurally_eligible` and every equivalent structural/schema predicate **never** confer
  authority. This preserves the Gen-2 `is_structurally_eligible` / `is_binding_eligible` split exactly
  and generalizes it.
* **Caller-provided scalar equality is necessary and never sufficient.** A declared digest equal to a
  previously resolved digest is not evidence: it must be *re-derived from a resolved origin*.
* Missing, unresolvable, unreadable, mismatched or stale provenance **fails closed**. There is **no**
  "assume honest" branch and **no** branch in which a missing artifact degrades to shape-only
  admission.
* `unknown` / `NOT_OBSERVED` origin is always a refusal for authority purposes.
* The protocol **never** mutates a record and **never** stores an admissibility verdict.

### 5.3 Fail-closed reason vocabulary

**Rule: reuse an existing reason token when one already exists for the condition. Do not proliferate
arbitrary reason strings.**

The protocol's refusal reasons are drawn from the existing vocabulary where it already covers the
condition, and adds only these **new** tokens (each mapped to an obligation):

| New token | Obligation | Meaning |
| --- | --- | --- |
| `AUTHORITY_ORIGIN_UNRESOLVED` | origin | **Fallback only.** No origin reference exists **and** no more specific condition applies. Prefer `AUTHORITY_ORIGIN_NOT_PRESENT`, `AUTHORITY_ORIGIN_KIND_NOT_ADMITTED` or `AUTHORITY_ORIGIN_RESOLUTION_FAILED:<reason>` whenever one of them is exact. |
| `AUTHORITY_ORIGIN_NOT_PRESENT` | origin | The origin reference is absent, empty or the wrong type. |
| `AUTHORITY_ORIGIN_KIND_NOT_ADMITTED` | origin | The origin kind cannot authorize this consumer (e.g. a scalar mapping for FR-12). |
| `AUTHORITY_ORIGIN_RESOLUTION_FAILED:<existing-reason>` | origin | The origin named something but its own verification refused; the nested existing reason is preserved verbatim. |
| `AUTHORITY_SUBJECT_MISMATCH:<field>` | subject binding | Re-derived value differs from the declared value. |
| `AUTHORITY_ATTRIBUTION_NOT_INDEPENDENT` | attribution | The measuring/verifying path is not distinct from the producing path. |
| `AUTHORITY_EVIDENCE_NOT_OBSERVED` | attribution | No verifier observation covers the consumed **evidence**. |
| `AUTHORITY_REPLAY_FAILED` | replay | Recomputation produced a different result. |
| `AUTHORITY_EVIDENCE_DIGEST_ABSENT` | identity | No evidence identity present where required. |
| `AUTHORITY_EVIDENCE_DIGEST_MISMATCH` | identity | Declared evidence identity ≠ recomputed evidence identity. |
| `AUTHORITY_ORIGIN_CYCLE` | origin | Bounded origin traversal detected a cycle. |
| `AUTHORITY_ORIGIN_DEPTH_EXCEEDED` | origin | Bounded origin traversal exceeded the depth bound. |

Existing tokens that **must be reused** rather than duplicated: `MEASUREMENT_ARTIFACT_*` (via
`verified_measurement_artifact`), `BINDING_ENTRY_NAMES_*`, `NAMED_BYTES_NOT_PRESENT`,
`PERSISTED_MEASUREMENT_ARTIFACT_NOT_PRESENT`, `PERSISTED_MEASUREMENT_ARTIFACT_UNREADABLE`,
`CANDIDATE_SHA_UNBOUND`, `RUN_MANIFEST_*`, `SUITE_COMPLETENESS_NOT_DERIVED:*`,
`VERIFIER_ATTEMPT_ID_UNBOUND`, `VERIFIER_ATTEMPT_ID_NOT_BOUND_TO_RUN_ATTEMPT`,
`ATTESTATION_INVALID`, `SUBJECT_NOT_COVERED`, `NAMED_INPUT_DIGEST_MISMATCH`,
`QC_SOURCE_DIGEST_CONTRADICTS_ATTESTATION`, `TAIL_NOT_BINDING_ELIGIBLE`, `RESOURCE_EVIDENCE_*`.

### 5.4 L — Preventing accidental fallback to structural checks

Four mechanical guards, all design requirements:

1. **No authority function may call a structural predicate.** The Gen-2 precedent is explicit
   (`refinement.py` documents that `is_structurally_eligible` "must never be used to grant binding").
   The design requires this to be enforced as an **AST-level static check** in the existing Gate-3
   static-check surface: no module under the authority protocol may reach a `*_structural*` predicate
   on an authority path.
2. **Authority functions take an explicit consumer context.** A single `admit(record, *, consumer,
   subject, domain)` entry point. There is no implicit "default consumer", so a new call site cannot
   silently inherit a weaker rule.
3. **Origins are typed.** Resolution returns a typed origin object, never a bare dict or a truthy
   value, so `if origin:` cannot be mistaken for "admitted".
4. **Refusal is the default.** Every obligation returns an explicit reason; success requires all
   obligations to return success. An unimplemented origin kind returns
   `AUTHORITY_ORIGIN_KIND_NOT_ADMITTED`, never a pass.

---

## 6. The Admission Obligations (normative)

These are the **only** obligations. Each is justified by a reproduced escape (§1.1) or a governing
requirement. No obligation may be added without one (bound E).

| # | Obligation | Contract | Justification |
| --- | --- | --- | --- |
| **O-1** | **Origin resolution** — `resolve_origin(record, consumer) → Origin \| Refusal` | The record must name an origin of a kind this consumer admits; resolution must succeed. | `GEN2-BLK-1` (no origin), `GEN2-BLK-3` (scalar mapping), FR-01 |
| **O-2** | **Subject binding** — `bind_subject(record, origin) → ok \| Refusal` | Every authority-bearing declared value (source digest, stream index, interval endpoints, domain, counts) must be **re-derived from the origin** and compared. Equality of caller scalars is not sufficient. | FR-01, FR-02, T2, T5, MAJOR-B |
| **O-3** | **Attribution / delegation** — `bind_attribution(record, origin, verification) → ok \| Refusal` | The measuring/verifying path must be distinct from the producing path, and the verification must observe the record's **evidence**, not only its subject key. | FR-06, design §11 ("self-declared `method_kind`/`replay_availability` is NOT, by itself, sufficient"), `GEN2-BLK-1` (subject-only attestation observation) |
| **O-4** | **Replay / recomputation** — `replay(origin) → facts \| Refusal` | The origin's asserted content must be recomputable: re-hash named bytes; recompute the transform; re-derive via the verifier; re-read the runner record. | FR-01, FR-04, T10, FR-08 |
| **O-5** | **Evidence identity** — `evidence_digest(record) → hex` | The identity must content-address the record's **evidence**, so same-ID/different-evidence is representable and detectable. | `ADJ-1`, FR-11 |

**Composition rule.** `admit(...)` succeeds **iff** every obligation applicable to that
`(consumer, domain, evidence_class)` triple succeeds. Applicability is tabulated in §7.2. An
obligation is never skipped because its input is absent — absence is a refusal.

---

## 7. Obligation Applicability and the `Origin` Model

### 7.1 A — What is an origin, per domain artifact?

An **origin** is *the thing that can independently reproduce the assertion*. It is a typed,
resolvable reference — never a scalar and never a self-declared flag.

| Domain artifact | Origin kind | Resolves to | Replay method |
| --- | --- | --- | --- |
| C2 refinement / measurement evidence | `named_bytes` | A container path whose bytes are re-hashed and re-measured. | `parse_iso_bmff_timing` |
| C2 refinement (derived from a prior measurement) | `measurement_artifact` | A persisted, canonical measurement-artifact file. | `verified_measurement_artifact(..., require_resolved_bytes=True)` |
| Mapping artifact (FR-04 / FR-12) | `mapping_artifact` | A mapping artifact record with its provenance header and its own transform evidence. | `validate_hop` recomputation + transform-evidence digest |
| MATCHED support (FR-14) | `match_relation` | The **relation/mapping artifact** that establishes *why* the subjects are matched or comparable, **plus** a resolvable subject origin for each subject. | Mapping/relation replay + per-subject `named_bytes` replay |
| Verifier attestation (FR-06) | `verifier_re_derivation` | A verifier run's observations over named bytes. | Re-run the re-derivation; compare observation set |
| Run / module execution evidence (FR-07/FR-08) | `runner_execution_record` | A persisted, attempt-bound per-module execution collection. | Re-read, re-hash, re-derive aggregates |
| Editorial principal (B55) | **`none` — deliberately unavailable at this maturity** | — | — (§20) |

**An origin is never a caller-authored authority boolean.** The `Origin` object carries
`(kind, ref, resolved_digest, resolved_at_consumer_time)`; `resolved_digest` is computed **by the
consumer during resolution**, never read from the record.

### 7.2 Applicability table

| Consumer | Domain | `MEASURED` | `MATCHED` |
| --- | --- | --- | --- |
| Binding eligibility (FR-01/FR-11) | `source_pts` / `source_frame` | O-1,2,3,4,5 | *not admitted* (a `MATCHED` record cannot bind a source edit; design §9) |
| Technical QC PASS (FR-14) | any | O-1,2,3,4,5 | O-1,2,3,4,5 — where O-1 requires `match_relation`, not `named_bytes` |
| FR-12 relation licensing | cross-space | *n/a* | O-1,2,3,4,5 on the **mapping** |
| Plan pinning (FR-11) | any | O-1,2,3,4,5 | O-1,2,3,4,5 |
| Receipt claimability (FR-07) | run | *n/a* | O-1,2,3,4,5 on run/module evidence |
| Structural/schema/diagnostic | any | **none** | **none** |

### 7.3 B — Can an origin reference another origin? Bounded traversal.

**Yes, exactly one level of indirection is admitted, and no more.**

* A refinement's origin may be a `measurement_artifact`, whose own origin is the `named_bytes` it was
  measured from. That is **depth 1** (record → artifact → bytes). The bytes are terminal.
* A `MATCHED` support's origin is `match_relation`, which requires a subject origin for each subject
  (depth 1) and a mapping artifact (depth 1). Mapping artifacts are terminal for the relation
  obligation.
* **Terminal origin kinds:** `named_bytes` (content-addressed by re-hashing) and
  `runner_execution_record` (content-addressed by digest, and itself the runner's own output).
* **Depth bound: 2** (record → intermediate artifact → terminal). Traversal beyond the bound returns
  `AUTHORITY_ORIGIN_DEPTH_EXCEEDED`.
* **Cycle refusal:** traversal carries a visited set of `(origin_kind, origin_ref, digest)` triples.
  Revisiting returns `AUTHORITY_ORIGIN_CYCLE`.
* **No unbounded provenance chains.** This is a deliberate anti-over-engineering bound: it is the
  smallest bound that expresses the two real indirections the codebase already has.

---

## 8. Cross-Domain Fail-Closed Semantics

Uniform across every obligation, so there is one behaviour to certify:

| Condition | Result |
| --- | --- |
| Origin reference absent / empty / wrong type | `AUTHORITY_ORIGIN_NOT_PRESENT` |
| Origin names a kind the consumer does not admit | `AUTHORITY_ORIGIN_KIND_NOT_ADMITTED` |
| Origin names something unresolvable (missing file, unreadable, no bytes for a declared digest) | `AUTHORITY_ORIGIN_RESOLUTION_FAILED:<nested existing reason>` |
| Declared value ≠ re-derived value | `AUTHORITY_SUBJECT_MISMATCH:<field>` |
| Measuring path == producing path | `AUTHORITY_ATTRIBUTION_NOT_INDEPENDENT` |
| Verification covers the subject but not the consumed evidence | `AUTHORITY_EVIDENCE_NOT_OBSERVED` |
| Replay yields different content | `AUTHORITY_REPLAY_FAILED` |
| Evidence identity required but absent | `AUTHORITY_EVIDENCE_DIGEST_ABSENT` |
| Declared evidence identity ≠ recomputed | `AUTHORITY_EVIDENCE_DIGEST_MISMATCH` |
| Origin record is stale (bound to a different run attempt than the consuming run) | `AUTHORITY_SUBJECT_MISMATCH:run_attempt` |
| Duplicate module execution records for one module | `AUTHORITY_SUBJECT_MISMATCH:module` (§17) |
| Traversal depth exceeded / cycle | `AUTHORITY_ORIGIN_DEPTH_EXCEEDED` / `AUTHORITY_ORIGIN_CYCLE` |

**No condition produces an exception.** Gen-2's `B44`/`B45` showed unhandled `KeyError`/`AttributeError`
escaping `determine_relations`; the protocol requires every obligation to be total and to return a
reason.

---

## 9. MEASURED Admission

### 9.1 Positive path

A `MEASURED` C2 refinement is admitted for binding/QC/plan-pinning when:

1. **O-1 Origin.** The C2 binding entry names a byte authority: either `named_bytes` (a
   `container_path`) or a `measurement_artifact_path`/inline persisted measurement artifact. The
   declared derivation must be a byte-binding derivation.
2. **O-2 Subject.** The consumer re-measures the origin and compares, exactly and type-aware:
   `source_bytes_sha256`, selected `stream_index`, the retained `pts_ticks` enumeration, `nb_frames`,
   `media_timescale`, `duration_consistency`; and the record's `start_ticks`/`end_ticks` in the
   record's **own** domain (`source_pts` endpoints must be enumerated members or the stream tail;
   `source_frame` endpoints must be bounded retained presentation ordinals — `0 <= start < end <=
   retained`; tail ends must equal the domain-correct measured end).
3. **O-3 Attribution.** The verification path must differ from the producing entry point; where the
   record declares a producer/verifier identity, they must be distinct.
4. **O-4 Replay.** The origin must re-hash to the declared digest and re-measure to the declared
   facts. A digest naming no bytes is a caller table and is refused.
5. **O-5 Identity.** `evidence_digest` (§15) must be present and must recompute.

### 9.2 Preserved Gen-2 gains (not regressed)

The following verified Gen-2 behaviours are **retained unchanged in effect**: named-byte
re-measurement; persisted-measurement-artifact verification with `require_resolved_bytes=True`;
exact-integer (non-bool, non-float) stream/nb_frames/tick identity; `source_frame` retained-ordinal
bounds; the domain-correct tail-end comparison; and `is_structurally_eligible` remaining shape-only.

### 9.3 T8 evidence presence

See §14 — a distinct obligation applied in **both** binding domains.

---

## 10. MATCHED Admission

### 10.1 The corrected model (owner ruling R-9)

A `MATCHED` support item is admissible for a technical `PASS` **only** when its admission chain
resolves **both**:

1. **Subject/source evidence** for each subject of the match — i.e. a resolvable origin for each
   subject refinement, admitted under §9; **and**
2. **An attributable `match_relation` origin** — a Match/relation/mapping artifact that establishes
   *why* those subjects are matched or comparable, admitted under §11.

**A byte-bound `MEASURED`/C2 record does not become authoritative `MATCHED` evidence because its
`evidence_class` field is changed to `MATCHED`.** Relabelling is a shape change and is refused for the
same reason a fabricated nine-field record is refused.

### 10.2 E — What exact artifact proves MATCHED semantics?

The `match_relation` origin. Its minimal required content, expressed using the existing artifact
vocabulary rather than a new type:

* `mapping_id` / artifact reference of the mapping artifact that establishes comparability or
  correspondence between the two coordinate spaces (or, for a same-space match, an explicit
  `same_space` declaration naming the shared coordinate-space key);
* the **subjects**: the two compared assertion/refinement identities;
* the **relation** the match asserts (`DUPLICATE` / `OVERLAP` / correspondence) and the interval(s);
* the **T10 evidence** for any cross-space claim: transform parameters, `validated_sample`, `residual`,
  `reconstruction`, and the recomputed FR-04 status (§11);
* a provenance header: `artifact_type`, `digest`, `parents`, `producer_attempt_id`, `retention`,
  `availability`.

Where the two subjects are in the **same** coordinate space, no cross-space mapping is required, but
the same-space declaration must name the shared coordinate-space key, and that key must be re-derived
from the subjects rather than taken from the match record.

### 10.3 What this changes for the existing positive control

The Gen-2 positive control `test_matched_deterministic_replayable_support_is_admissible` relabels a
byte-bound record. Because the relabelled record carries its C2 evidence and no match artifact, it
does **not** satisfy §10.1(2). The control is therefore **re-shaped under owner authority** (R-9): it
becomes a genuine two-subject match with (a) resolvable subject origins and (b) a `match_relation`
artifact. **FR-14 is not weakened to keep the old fixture green.** The old relabel-only construction
is retained as a **negative** control (§28).

---

## 11. Mapping / FR-12 Admission

### 11.1 Required admission

An authority-bearing mapping must **resolve to an attributable mapping artifact**. The following are
**all** required:

| Requirement | Where it lives |
| --- | --- |
| Artifact identity | `mapping_id` |
| Artifact type | `artifact_type == "mapping_artifact"` |
| Producer attempt identity | `producer_attempt_id` |
| Parent/source bindings | `parents` (non-empty) |
| Mapping evidence digest | the artifact's **existing** `digest` field, whose projection is defined by §15.2/§15.3 and which is therefore the mapping's `evidence_digest`. **One digest, not two** — see §22. |
| Exact domain pair | `from_domain`/`to_domain`, or the hop-derived pair |
| Transform parameters | `method`, `params`, `mapping_form` |
| Sampled round-trip evidence | `validated_sample`, `residual` |
| Reconstructed status | recomputed `validate_hop ∈ {exact, quantized}` |
| Availability/replay status | `availability`, `retention` — present where governing authority requires; absence is a refusal for admission, not a default |

`schemas/gate3/mapping_artifact.json` **already requires** the provenance header. The defect was that
the FR-12 consumer **never read it**. The design makes the consumer read and verify it.

### 11.2 T10 is not replaced

**Artifact provenance is additional admission authority; it does not replace T10 verification.** The
recomputation of FR-04 status via `validate_hop` from the artifact's own transform evidence remains
**required**, exactly as Gen-2 established. A mapping with impeccable provenance but a recomputed
status of `unverified` **cannot** authorize FR-12 comparability. A mapping whose recomputed status is
`exact`/`quantized` but whose provenance does not resolve **cannot** authorize it either. Both are
required.

### 11.3 F — Proving the mapping used is the mapping verified

The consumer must not verify mapping A and then compare using mapping B. The protocol requires:

* the mapping is resolved **once** into a typed `Origin` carrying its recomputed evidence digest;
* `bind_subject` re-derives the **declared domain pair and transform evidence** from that resolved
  origin and compares them to what the consumer is about to use;
* the relation record emitted for `DUPLICATE`/`OVERLAP` carries the resolved
  `mapping_artifact_ref`, `mapping_id` **and** `evidence_digest` of the mapping actually used;
* a mismatch (verified digest ≠ used digest) returns `AUTHORITY_EVIDENCE_DIGEST_MISMATCH`.

This closes the "same apparent ID, different mapping" substitution that `ADJ-1` describes for
identities generally.

---

## 12. Verifier / FR-06 Interaction

### 12.1 G — What does a verifier attestation observe?

**Both, and the distinction is load-bearing.**

* **The subject** — the refinement/assertion being re-derived (start/end endpoints, source bytes,
  stream identity, tail identity). This is what Gen-2's `_re_derive` already observes.
* **The consumed evidence** — for every support item consumed for an authority projection, the
  attestation must carry an observation that names the **evidence artifact or evidence identity** the
  item contributes, and records that the verifier re-derived or re-resolved it.

A verifier attestation that observes **only** the subject cannot make a `MATCHED` support item
admissible: the subject's source/stream/endpoints may be perfectly honest while the *match claim* is
fabricated. This is precisely `GEN2-BLK-1`: the fabricated record copied an honest
`refinement_id`, so every Gen-2 check that looked only at the subject passed.

**Minimal representation change.** Design preference: extend the existing `observations[]` entries
with an evidence reference rather than adding a parallel observation stream. Each observation gains a
`observed_evidence_ref` (the evidence identity of the artifact/record it re-derived) in addition to
its existing subject facts. `schemas/gate3/verifier_attestation.json` is unchanged in `required`;
the field is added as an **optional property** (properties-only, no `enum`/`const`, `required` and
`additionalProperties: false` unchanged — the same discipline as Gen-2's `R-07.b` tail fields).

### 12.2 Independence

* `verifier_entry_point_id` must differ from the producing entry point; the verifier must not be a
  producing entry point. This is existing FR-06 behaviour and is retained.
* `independent_of_producer` remains **attestation-bound** (never report-level), per the Gen-2
  candidate-B "REJECT" disposition in the execution contract §5.
* **Honest limitation, stated rather than papered over:** `independent_of_producer` and entry-point
  identity are **structural checks, not cryptographic guarantees**. Design §11 discloses this. This
  design does **not** claim to close it and does **not** introduce a trust root to close it (bound: no
  capability/HMAC system).

### 12.3 Attestation admissibility

An attestation is itself an authority-bearing record. It is admitted under the same obligations: its
origin is `verifier_re_derivation` over named bytes, and its `evidence_digest` recomputes over its
observation set. An attestation that cannot be replayed is **not** admissible evidence.

---

## 13. QC / FR-14 Consumption

### 13.1 Requirement

Every support record used to derive a technical QC `PASS` must **itself** be independently
admissibly verified **for the authority it contributes**.

It is insufficient that:

* the subject refinement is verified;
* scalar fields happen to equal a verified subject;
* the caller knows the correct source digest;
* `method_kind == "deterministic"`;
* `replay_availability == "replayable"`.

These five are exactly the Gen-2 admission conditions that `GEN2-BLK-1` defeated.

### 13.2 H — Enumerating ALL consumed support (no laundering)

The design requires, as a hard interface property:

1. **Explicit enumeration.** The technical-QC consumer must consume a **closed, enumerable** support
   set. Every ref in `supporting_evidence_refs` must have exactly one resolved record. A ref with no
   record is `BLOCKED`.
2. **Per-item admission, not set intersection.** Each enumerated item is admitted individually under
   its domain-specific protocol (§9 for `MEASURED`, §10 for `MATCHED`). The Gen-2
   set-intersection defect is already replaced; the design requires the replacement to become
   *per-item protocol admission* rather than *per-item predicate call*.
3. **No carried coverage.** One verified item may never satisfy the requirement for another item.
   Coverage is per-subject and per-evidence; a shared subject key is not shared coverage. This is the
   exact laundering vector: Gen-2 `ADJ-1` shows three records can share one `refinement_id`.
4. **Load-bearing vs non-load-bearing.** Every item reachable from `supporting_evidence_refs` is
   load-bearing. There is no "informational support item" that may skip admission. (A non-load-bearing
   item must not be listed as supporting evidence.)
5. **Derivation, not declaration.** `QCReport.status` remains a **derived projection** computed at
   read time from the enumerated set; no status boolean is persisted. `support_records` and
   `source_content_digest` remain **status-derivation inputs** and are **not** persisted into the
   emitted record (preserving Gen-2's `R-09.a` behaviour).

**Outcome:** one unverified load-bearing support item blocks technical `PASS`. Fully admissible
support still passes.

### 13.3 QC scope

Technical and editorial QC remain distinct. Editorial `qc_scope` remains `BLOCKED` by construction.
Synthetic M3 self-certification covers technical QC only.

---

## 14. T8 Both-Domain Enforcement (owner-ratified)

### 14.1 I — The exact rule

**T8 reorder/DTS authority is a property of the measured selected stream, not of a coordinate domain.**

When measured source evidence establishes **either**:

* `has_b_frames > 0`; **or**
* any observed `PTS != DTS`

then the required DTS/reorder evidence **must be present and admissibly bound for BOTH binding
coordinate domains**: `source_pts` **and** `source_frame`.

When neither holds, the retained presentation-order enumeration is sufficient, DTS evidence absence
is **recorded as a fact, not as uncertainty**, and no DTS evidence is required in either domain.

### 14.2 The distinction the ruling preserves

This ruling **distinguishes**:

* **Frame-enumeration requirements** — `source_frame` additionally requires a retained
  presentation-order PTS enumeration plus explicit ordinal basis and dedupe policy; `source_pts`
  **does not universally require complete frame enumeration** (design §9).
* **Reorder/DTS evidence requirements** — required in **both** domains whenever the measured stream
  is reordered.

The ruling therefore does **not** import `source_frame`'s enumeration requirement into `source_pts`.

### 14.3 Required behaviour

| Condition | `source_pts` | `source_frame` |
| --- | --- | --- |
| Stream measured reordered (`has_b_frames > 0` or `PTS != DTS`) | DTS evidence **required**, exact integers, must match measured `dts_ticks` where compared | DTS evidence **required** (already enforced) |
| Stream measured not reordered | No DTS evidence required; absence recorded as a fact | No DTS evidence required |
| Record declares `dts_evidence_required: False` while bytes establish a requirement | **Refused** (mask) | **Refused** (mask) |
| Record declares reorder facts contradicting measurement | **Refused** | **Refused** |
| Required DTS evidence absent/ill-typed | **Refused** | **Refused** |

### 14.4 Ambiguity resolution recorded

The approved design's T8 **heading** names `source_frame`; its **normative sentence** is
stream-conditioned ("when the stream exhibits reordering"). The execution contract §2 lists T8
unconditionally. **Owner ruling: the normative stream-conditioned text governs; the heading is a
scoping label.** This is recorded as an **owner interpretation/ruling**, not as a modification. **The
frozen `T1`–`T11` text is not modified.**

---

## 15. Separate Evidence Identity: `evidence_digest`

### 15.1 Naming and rationale

The name `evidence_digest` is used. It follows the repository's existing `*_digest` convention
(`named_input_digest`, `configuration_digest`, `recipe_digest`, `digest`) and states exactly what it
commits to.

**`refinement_id` semantics are not reinterpreted.** The frozen `refinement_id` remains
`sha256(attempt_id:source_revision_id:stream_index:start:end:time_domain:resolved_source_digest)`
truncated to 16 hex characters — a **stable structural identity** over the *request and byte source*.
It is **not** redefined, and no existing `refinement_id` changes value.

**For authority-bearing refinement consumption, a stable structural ID alone is insufficient.** The
authority consumer requires `refinement_id` **and** `evidence_digest` as an unambiguous pair.

### 15.2 C — Exact canonical content of `evidence_digest`

`evidence_digest = sha256(canonical_json(projection(record)))` in lowercase hex, full 64 characters
(no truncation — the identity is authority-bearing).

The **projection** is the record's *evidence-bearing* content, and differs by artifact type:

| Artifact | Included | Excluded |
| --- | --- | --- |
| C2 refinement | `evidence_class`, `time_domain`, `precision`, `source_content_digest`, `stream_index`, `start_ticks`, `end_ticks`, `endpoint_semantics`, `end_is_stream_tail`, `time_base`, `method.derivation`, `method.retained_enumeration`, `frame_ordinal_basis`, and the **full C2 binding entry** (`derivation`, `source_bytes_sha256`, `measured_stream_index`, `media_timescale`, `nb_frames`, `pts_ticks`, `ordinal_space`, `has_b_frames`, `pts_equals_dts`, `dts_evidence_required`, `composition_offsets`, `dts_ticks`, and the byte-authority reference) | the `evidence_digest` field itself; `refinement_id`; diagnostics-only members of `validation_results` (T7/VFR classification, T8 summary) — see 15.4 |
| Mapping artifact | `mapping_id`, `from_domain`, `to_domain`, `hop`, `method`, `mapping_form`, `params`, `validated_sample`, `residual`, `reconstruction` | the `digest` field itself; `exactness` (a derived status — recomputed, never trusted); `availability`/`retention` (admission metadata, not evidence) |
| MATCHED support | the `match_relation` reference, the two subject identities, the asserted relation and interval(s), and the **`evidence_digest` of the mapping artifact** used | the support record's own `evidence_digest`; `method_kind` and `replay_availability` (self-declared, not evidence) |
| Verifier attestation | `subject_assertion_refs`, `named_inputs`, `named_input_digest`, `method`, `configuration_digest`, `observed_result`, `agreement`, `independent_of_producer`, `tool_and_runtime_identity`, and the ordered `observations[]` (including each `observed_evidence_ref`) | the attestation's own `evidence_digest`; `attestation_id` (already content-derived) |
| Module execution collection | per §17.3 | the collection's own digest field |

**Rule:** include every field an authority consumer re-derives or compares; exclude every field the
consumer computes, every self-declared status token, and the digest field itself.

### 15.3 Deterministic serialization

* **Canonical JSON** — UTF-8, keys sorted lexicographically, no insignificant whitespace, no NaN or
  Infinity, integers as integers (never floats for counts/ticks/indices), `null` preserved.
* **Ordered sequences are ordered.** `pts_ticks`, `dts_ticks`, `composition_offsets`,
  `validated_sample` and `observations` are serialized **in their existing order**. This is
  deliberate: presentation-order enumeration **is** evidence, and reordering it must change the
  digest. (Gen-2's `MINOR-1` records that reordered `pts_ticks` are decode-order; the digest must
  therefore be sensitive to order so the defect cannot hide behind a stable digest.)
* **Sets are sorted** before serialization (e.g. `subject_assertion_refs`, `named_inputs`, `parents`)
  so that set-equal content yields one digest.
* **Type-aware.** `true`/`1`/`1.0`/`"1"` are four distinct serializations. This preserves Gen-2's
  MAJOR-B type-identity discipline inside the digest.

### 15.4 What is excluded from its own preimage, and D — self-reference prevention

1. **The digest field is removed from the projection before hashing.** `evidence_digest` (or
   `digest` for the mapping artifact) is never an input to itself. This is the primary self-reference
   guard.
2. **Derived/asserted status tokens are excluded** so that a caller cannot "sign" a favourable status:
   mapping `exactness`, record `vfr`/`declared_rate_deviation`, and any `*_state` summary whose value
   a consumer recomputes.
3. **Diagnostics-only members of `validation_results` are excluded** — specifically the T7 VFR
   classification and the T8 summary entry, whose content is *derived from* the C2 binding entry and
   from the measured bytes. Including them would make the digest a function of presentation, not
   evidence. (The C2 binding entry, which is the evidence, is included.)
4. **Producer-metadata that cannot be re-derived is excluded** (for example tool display names). Its
   presence must not be able to change an authority identity.
5. **Asymmetry rule:** if a consumer needs a field, that field is *included*; if a consumer
   *recomputes* a field, that field is *excluded*. This gives one decision rule instead of a list to
   argue about.
6. **No chain into the digest.** Because an origin may reference a prior artifact, the projection
   includes that artifact's **`evidence_digest`** (a fixed hex string) — never the prior record's full
   content, and never a value derived from the current digest. Combined with the depth bound of 2
   (§7.3), a cycle is impossible to construct, and is additionally refused by the visited set.
7. **Admission metadata is carried but not digested.** Fields that govern whether an artifact *may* be
   replayed (`availability`, `retention`, `producer_attempt_id`, `parents`, `artifact_type`) are
   **required for admission** (§11.1) but are **excluded** from the evidence digest. Rationale: they
   describe the artifact's *custody*, not its *evidence*. Two artifacts with identical transform
   evidence therefore share one `evidence_digest` even if produced by different attempts or retained
   differently — which is correct, because their evidence is identical. **Custody is checked as a
   separate obligation, never smuggled into identity.** For a mapping artifact, `parents` is
   represented in the digest only indirectly, through the parent's `evidence_digest` where a parent is
   itself evidence-bearing.

### 15.5 Who computes it, and how a consumer recomputes it

* **The producer computes it** and persists it as part of the emitted record. A producer that cannot
  compute it must emit **no** `evidence_digest`, and the record is then non-authoritative for the new
  binding surfaces (§24) — it is **never** given a placeholder.
* **The verifier recomputes it independently** over the producer's persisted record. A produced
  `evidence_digest` that the verifier cannot reproduce is a `DISAGREE` condition, and the attestation
  must record it.
* **An authority consumer recomputes it** from the record it is about to consume, using the same
  canonical projection. The declared digest must equal the recomputed digest.
* **The producer is therefore never trusted for this value** — it is a *check*, not an assertion.
  This is the property that makes O-5 meaningful rather than decorative.

### 15.6 Mismatch behaviour

| Condition | Result |
| --- | --- |
| `evidence_digest` absent where required | `AUTHORITY_EVIDENCE_DIGEST_ABSENT` — refuse |
| declared ≠ recomputed | `AUTHORITY_EVIDENCE_DIGEST_MISMATCH` — refuse |
| wrong type/length/not lowercase hex | `AUTHORITY_EVIDENCE_DIGEST_ABSENT` — refuse |
| record consumed through a path that does not require it (schema/diagnostic) | shape-only; no authority claimed |

---

## 16. Refinement / Plan Pinning Semantics

### 16.1 The substitution problem

Gen-2's plan chain pins refinements in `pinned_refinements` keyed by `refinement_id` and validates
each with `is_binding_eligible`. `ADJ-1` shows that three records with **the same `refinement_id`** and
**different evidence** are all binding-eligible. Therefore an authority consumer that pins by
`refinement_id` alone cannot detect same-ID/different-evidence substitution.

### 16.2 Required pinning semantics

An authority-bearing pin is the **pair**:

```
(refinement_id, evidence_digest)
```

* The pair must be **unambiguous**: for a given `refinement_id`, at most one `evidence_digest` may be
  admitted within a run. A second, different `evidence_digest` for the same `refinement_id` is
  `AUTHORITY_SUBJECT_MISMATCH:refinement_id` — this is exactly the `ADJ-1` substitution, refused.
* The emitted plan/revision record carries both. `refinement_id` remains the stable structural link;
  `evidence_digest` is the authority link.
* On consumption, the consumer **recomputes** `evidence_digest` from the pinned record and compares.
  A mismatch refuses, even when `refinement_id` matches.
* **Historical records** that carry only `refinement_id` remain readable and schema-valid, but are
  **not** authority-admissible for the new binding surfaces (§24).
* **`refinement_id` semantics are not silently reinterpreted.** It continues to mean what it meant:
  a structural identity over the request and the resolved byte source. Nothing about its value or
  preimage changes.

### 16.3 Digest-projection coverage gap (Gen-2 `B53`) — in scope

Gen-2's `B53` recorded that the plan revision digest projects only `refinement_id` and not the pinned
record's content, so two materially different revisions can share a revision digest. Under this
design, the plan revision digest projection must **include the `evidence_digest` of every pinned
refinement** and, **for any pinned decision that is itself evidence-bearing**, that decision's
evidence identity. This is a bounded consequence of O-5 and is required, not optional. It is recorded
as an obligation because it is a *different* digest (plan revision, not evidence), and leaving it
would preserve a same-ID/different-content weakness one level up.

**Consistency with §20.** At the present maturity an `EditorialDecision` is **not** an evidence-bearing
artifact (there is no principal authority surface — §20). The pinned-decision clause therefore has
**no effect today** and is recorded so that it activates automatically if and when a
principal-attestation capability is separately authorized. It must **not** be implemented by
inventing a decision digest that only restates caller fields.

---

## 17. Run Manifest / Per-Module Execution Evidence

Owner ruling R-12 replaces the "characterized residual" with a bounded, runner-persisted per-module
execution evidence surface. **This is not a new telemetry subsystem and not a new evidence class.**

### 17.1 M — The design decision: one collection artifact

**Recommendation after inspecting the current runner: one persisted collection artifact containing all
module records, plus the existing manifest binding.**

Rationale, from the current runner architecture (`scripts/run-gate3-suite.sh`):

* the runner already computes, in-process, every fact needed: `mods` (the module inventory), the
  `run()` return codes, the `fails` list and `executed` list;
* it already has an **atomic, digest-returning** persistence primitive:
  `persist_run_manifest` (mkstemp + fsync + `os.replace`, returning the sha256 of the persisted
  bytes), used today for the manifest and for `docs/gate3/evidence/staging-set.json`;
* it already has an inventory mechanism that **recompute-verifies** caller-declared digests
  (`reconcile_output_artifact_digests`) and a staging helper (`durable_artifact_paths`).

Therefore the smallest deterministic design is:

* **one** new persisted artifact: `docs/gate3/evidence/module-execution-records.json`
  (a collection), bound to the run attempt, persisted with `persist_run_manifest`;
* its own sha256 added to the manifest's `output_artifact_digests` inventory by the existing
  machinery, so it is **load-bearing and recompute-verified** with no new inventory concept.

Separately persisted per-module files plus an index was rejected: it multiplies atomic writes, adds a
partial-write failure mode, needs 73 more inventory entries per run, and buys no additional authority
over a single attempt-bound collection whose entries are individually digested.

### 17.2 Required semantics

1. **Run-attributable.** The collection carries `run_id`, `attempt_id`, `idempotency_key`, and the
   `candidate_revision` — the **same** persisted run identity the manifest carries (§19).
2. **Derived from actual execution.** Each record is produced from the runner's own
   `subprocess.run(...)` result for that module. It records enough to derive *executed* and
   *succeeded*:
   `module`, `phase`, `executed`, `returncode`, `outcome ∈ {PASS, FAILED, TIMEOUT, SKIPPED,
   WALL_CLOCK_EXCEEDED}`, `stdout_sha256`, `stderr_sha256`, `stderr_summary` (bounded).
3. **Per-module binding.** Each record carries `attempt_id` and its own `record_digest` over
   `(attempt_id, module, phase, executed, returncode, outcome, stdout_sha256, stderr_sha256)`.
   A record whose `attempt_id` differs from the collection's or from the consuming run's is refused.
4. **Aggregates become projections.** `modules_executed`, `tests_passed`, `failures` and similar
   totals in the manifest become **derived projections / cross-checks**, computed from the records,
   **not** the authority source. The manifest schema is **not** required to change: the same
   `tool_runtime_observations` keys are populated, but their values are now *derived* by the runner
   from the collection rather than self-reported. Receipt-side, the manifest values are **cross-checked
   against** the derived values; a disagreement refuses.
5. **Receipt derives completeness/success from the records.** `suite_completeness_errors` must derive
   `modules_executed` and per-module success from the persisted collection, and use the manifest
   aggregates only as a cross-check.
6. **Inventory binding.** The collection's digest is in the manifest inventory, so mutating any module
   record changes the inventory and fails the existing FR-08 recompute verification.
7. **Fail-closed cases.** Missing collection; absent/empty records; a module in the inventory with no
   record; a record for a module not in the inventory; **duplicate** records for one module; a record
   bound to a different `attempt_id`; a `record_digest` mismatch; a stale collection (attempt mismatch
   against the consuming run) — **all refuse**.

### 17.3 Canonical projection for the collection's `evidence_digest`

Included: `run_id`, `attempt_id`, `idempotency_key`, `candidate_revision`, and the **ordered**
`records[]` with every field of 17.2(2) plus each `record_digest`.
Excluded: the collection's own `evidence_digest`/digest field, and the writer's wall-clock timestamps
(a run's identity is its attempt, not its clock).

### 17.4 Honest limitation (stated, not claimed closed)

Within a single trust domain, **no** locally persisted artifact can *prove* that the operating system
actually executed Python. The bounded improvement this design delivers is real and is stated
precisely: **claimability stops resting on a caller-authored aggregate scalar.** To fabricate
claimability an attacker must now fabricate an internally consistent, attempt-bound, per-module
collection whose digest matches the manifest inventory — a strictly larger and more detectable forgery
surface than `tests_passed=47`, and one that the existing FR-08 inventory recompute verification and
the receipt's independent re-derivation both attack. This design **does not** claim to close the
same-trust-domain problem, and it does **not** introduce a trust root to close it.

### 17.5 Forged aggregates

A forged aggregate count can no longer manufacture claimability: the receipt derives from the records
and cross-checks the aggregates. Forged aggregates therefore produce a
`SUITE_COMPLETENESS_NOT_DERIVED:PASS_COUNT_NOT_ATTRIBUTABLE`-class refusal (existing vocabulary,
reused), and forged **records** must additionally defeat the inventory recompute and the receipt's
re-derivation.

---

## 18. Receipt Derivation

### 18.1 Receipt claimability is a derivation

`build_receipt` must derive claimability from persisted, attributable artifacts only. The receipt is
**not** entitled to accept any of: a caller pass count, a caller aggregate, a caller attempt string, a
declared-but-unrecomputed digest, or a manifest field that has an attributable persisted counterpart.

### 18.2 Derivation chain

```
receipt claimability
  ├── candidate identity        ← manifest.input_revision_refs  (revision identity ONLY)
  ├── run attempt identity      ← manifest.attempt_id, and the SAME identity on:
  │                                 module-execution-records.attempt_id
  │                                 verifier attestation.verifier_attempt_id
  │                                 discriminating report expected run attempt
  ├── load-bearing inventory    ← manifest.output_artifact_digests, EVERY entry recomputed (FR-08)
  ├── module execution evidence ← module-execution-records.json
  │                                 per-module executed/succeeded → derived completeness & success
  │                                 manifest aggregates = CROSS-CHECK only
  ├── verifier report           ← attestation valid, subject covered, named_input_digest == resolved
  │                                 digest, agreement == AGREE, independent_of_producer is True,
  │                                 observations cover the CONSUMED EVIDENCE (O-3)
  ├── measurement evidence      ← container measurement path resolves and re-hashes
  ├── discriminating report     ← control/fixture paths resolve; expected run attempt matches
  └── resource evidence         ← recomputed ceilings-vs-observed basis (FR-09)
```

### 18.3 Failure behaviour

Every branch is fail-closed with an existing reason token where one exists (§5.3). A refusal never
raises. A receipt that cannot derive a branch is **not claimable**; it is never "claimable with
warnings".

---

## 19. Typed Run / Attempt / Idempotency / Verifier Identities

### 19.1 Identity types

| Identity | Meaning | Stability | Where persisted |
| --- | --- | --- | --- |
| **Candidate revision** | The exact source revision a run consumed. | Immutable per revision. | `manifest.input_revision_refs[]` |
| **Run id** | The logical run family (`gate3-synthetic-implementation`). | Stable across attempts. | `manifest.run_id`, collection `run_id` |
| **Attempt id** | One execution of a run. Unique per execution. | New every execution. | `manifest.attempt_id`; collection `attempt_id`; attestation `verifier_attempt_id`; discriminating report expected attempt |
| **Idempotency key** | A stable logical-run label for retry recognition. | Stable across attempts of the same logical run. | `manifest.idempotency_key`; collection `idempotency_key` |
| **Verifier attempt** | The attempt identity under which verification was performed. | Equals the run attempt it verifies. | attestation `verifier_attempt_id` |
| **Receipt subject** | The artifact/refinement the receipt is about. | Per receipt. | receipt `subject_ref` |

**These are distinct concepts and remain distinct. They are never collapsed into one string.**

### 19.2 The rule for "the same run attempt"

**Where two components must refer to the SAME run attempt, they use the same persisted run identity.**

* The verifier attestation's `verifier_attempt_id` **equals** `manifest.attempt_id`.
* The module execution collection's `attempt_id` **equals** `manifest.attempt_id`.
* The discriminating report's expected run attempt **equals** `manifest.attempt_id`.
* The receipt does **not** invent an attempt. It **reads** `manifest.attempt_id` and uses it as the
  expected identity for the attestation, the collection and the discriminating report.

### 19.3 N — How the shipped CLI obtains the runner's actual persisted attempt identity

`scripts/make-gate3-receipt.py` currently hardcodes `expected_verifier_attempt_id='receipt-attempt'`,
which `manifest_identity_errors` then compares against `manifest.attempt_id` — comparing two
**different typed identities**. Required behaviour:

1. The CLI loads the persisted run manifest **first**.
2. `expected_verifier_attempt_id` is **assigned from `manifest.attempt_id`** — never a literal, never
   a CLI flag default, never generated.
3. If `manifest.attempt_id` is absent or ill-typed, the receipt refuses with the existing
   `RUN_MANIFEST_ATTEMPT_IDENTITY_ABSENT`.
4. The verifier report consumed by the CLI must have been produced **under that same attempt
   identity** (the CLI's own verification step must be invoked with `attempt_id=<manifest.attempt_id>`
   rather than a constant).
5. `candidate_sha` continues to be validated against `manifest.input_revision_refs`, and
   `idempotency_key` continues to be validated as its own typed identity — neither is adopted as the
   candidate revision.

**Bounded companion defect.** `B60` (the CLI verifier self-check is cwd-relative) is **not** in scope
here; it was previously judged fail-closed. It is recorded as an observation and deferred (§32).

---

## 20. B55 — Structural Export-Plan Validity vs Real / Production Authority

### 20.1 The conflict, stated exactly

* `src/gate3/editorial.py` derives `real_authority_eligible` from `principal_kind == "human"`,
  `fixture_scope is None`, and a **string-prefix** test on `principal_ref`. **No evidence that a human
  exists is consulted anywhere**, and no principal registry, attestation or named input exists in the
  substrate (`schemas/gate3/editorial_decision.json` requires only `principal_ref: {"type":"string"}`).
* `src/gate3/plan.py` returns `export_eligible` by consuming that property.
* `tests/gate3/test_editorial.py` and
  `tests/gate3/test_fr11_plan_chain.py::test_control_plan_with_production_authorization_may_be_export_eligible`
  currently require a bare struct literal to be production-authorized.
* The execution contract §2 requires that "synthetic human structural testing does not create real
  editorial authority" and that "no production eligibility [arises] from synthetic or merely
  REAL-scoped structural records".

### 20.2 Owner ruling (R-14), recorded

1. A bare principal string / prefix is **not** evidence-backed real-human authority.
2. The governing execution contract **outranks** frozen tests, and requires that structural scope not
   imply production authorization.
3. At the present maturity, **real human editorial authority remains `NOT_OBSERVED`**. Therefore
   `principal_kind == "human"`, a string `principal_ref`, and `fixture_scope is None` are **not
   sufficient** to establish real editorial authority or production export authorization.
4. **`export_eligible` / production-authority semantics must fail closed or remain unavailable**
   without an evidence-backed real-principal authority surface.
5. Frozen positive tests that currently require a bare struct literal to become production-authorized
   are **RE-SHAPED under owner authority — not deleted and not weakened**.
6. **Do not build** a real-human principal registry or attestation subsystem in this amendment.

### 20.3 Final naming ruling — two separately named properties

**Owner ruling (final).** The two concepts must remain separate, and their identifiers are now fixed.
This closes the naming question previously left open.

| Identifier | Concept | Semantics |
| --- | --- | --- |
| **`export_eligible`** | **Actual production / export authority** | `export_eligible == true` means the plan is **actually authorized** for the real production/export authority surface. |
| **`export_plan_structurally_valid`** | **Structural export-plan validity** | Answers **only** whether the plan has a structurally valid shape for an export-plan workflow under the synthetic/current Gate-3 contract. |

**`export_plan_structurally_valid` ≠ `export_eligible`.** They are different properties, separately
named and separately observable, and the design requires explicitly that
**`export_plan_structurally_valid == true` may hold while `export_eligible == false` holds.**

`export_plan_structurally_valid` does **NOT** imply:

* real-human editorial authority;
* production authorization;
* actual export permission;
* maturity promotion.

`export_eligible` retains the **authority-bearing** meaning and must **not** be reused for structural
validity. No sentence in this specification permits `export_eligible` to mean structural validity.

**Behaviour at the current Gate-3 maturity.**

* Real human editorial authority is `NOT_OBSERVED` and no evidence-backed principal-attestation
  capability exists.
* Therefore ordinary synthetic, fixture, structural or merely `REAL`-scoped records **MUST NOT** make
  `export_eligible == true`.
* Actual production/export authority remains **fail-closed / unreachable** absent a separately
  authorized evidence-backed principal authority capability (§20.4).
* At the same time, a structurally valid plan may—and for positive controls, should—produce
  `export_plan_structurally_valid == true` while `export_eligible` remains `false`.

**Synthetic structural tests may therefore assert both, together:**

```
plan.export_plan_structurally_valid is True
plan.export_eligible is False
```

**Re-shaped controls.** The two frozen positive tests named in §20.1 are re-shaped to assert
`export_plan_structurally_valid == true` **together with** `export_eligible == false`, and gain
**negative** regressions asserting that a bare struct-literal principal yields
`export_eligible == false`. The superseded behaviour — a frozen fixture equating structural validity
with actual production authority — is **not** preserved; it becomes a negative control. Tests below
governing authority are re-shaped, **not deleted and not weakened**.

### 20.4 M4 / production prerequisite (recorded, not built)

> An explicit, **separately authorized** principal-attestation capability — an evidence-backed real
> principal identity with independent verification, bound to the specific decision and export — would
> be required before real-human or production export authority can become reachable. It is outside
> the current maturity and outside this amendment.

---

## 21. Tail Extent Ruling

**Approved: `last_frame_extent` remains explicitly NON-BINDING informational state. No redesign.**

* `extent_state` and `tail_measurement_ref` remain the load-bearing tail authority surfaces where
  required. `_tail_evidence_ok`-equivalent admission continues to require them.
* `last_frame_extent` is **not** an authority surface. Verified basis: approved design T1's own
  clarification calls it "a separate, non-binding informational field"; T5 states it is `UNCERTAIN` at
  a stream tail; and no production path reads it (it is only ever assigned).
* The observed inertness (dropping it, or setting a contradictory value, does not change binding
  eligibility) is therefore **correct behaviour by design**, not a defect.
* **FR-03 is not reopened** merely to make `last_frame_extent` authoritative. Its schema shape is
  frozen by Gen-2's `R-07.b` / `BLOCKER-8` and is unchanged.

---

## 22. Schemas Affected

**Additive, properties-only, no `required` change, no `additionalProperties` change.**

| Schema | Change | Discipline |
| --- | --- | --- |
| `schemas/gate3/refinement.json` | Add **optional** `evidence_digest` (string). | properties-only; no `enum`/`const`; `required` unchanged; `additionalProperties: false` unchanged |
| `schemas/gate3/mapping_artifact.json` | **No structural change.** Its provenance header already exists and becomes *read*. Decision required in planning: whether `evidence_digest` is added as a **separate** optional field or the existing `digest` **is** the mapping's evidence digest. **Design position:** the mapping artifact's existing `digest` **is** its `evidence_digest` — one digest, not two — with its projection defined by §15.2/§15.3, so **no schema change** is required for mapping artifacts. | reuse existing required field |
| `schemas/gate3/verifier_attestation.json` | Add **optional** `observed_evidence_ref` on observation entries, and optional `evidence_digest`. | properties-only |
| `schemas/gate3/edit_plan_revision.json` | Optional `evidence_digest` alongside pinned refinement refs, if the pinning representation requires it. | properties-only |
| `schemas/gate3/run_manifest.json` | **No change required.** The per-module collection is bound through the existing `output_artifact_digests` inventory; `tool_runtime_observations` keeps its existing keys, now derived. | unchanged |
| New: the module-execution collection | A Gate-3-local evidence record with its own shape. | A **new record shape**, not a new evidence class and not a new artifact *type* in the canonical sense — it is run evidence under the existing FR-07/FR-08 authority. |
| All other schemas | **Unchanged.** | — |

**No canonical contract, T-rule or evidence-class schema is touched.**

---

## 23. APIs / Modules Affected

| Module | Change | Collision risk |
| --- | --- | --- |
| **new** — the authority protocol module (Gate-3-local) | `resolve_origin`, `bind_subject`, `bind_attribution`, `replay`, `evidence_digest`, `admit` | New file; no existing behaviour touched. **Single writer.** |
| `src/gate3/evidence.py` | `may_consume_for_pass` → protocol admission; `MEASURED` and `MATCHED` diverge by **origin kind**, not by exemption | **High** (frozen positive control re-shaped) |
| `src/gate3/refinement.py` | Compose O-1…O-5; unify T8 evidence presence across domains; compute `evidence_digest` | **High** |
| `src/gate3/relations.py` | `_mapping_proof` → resolve an artifact origin; keep `validate_hop` recomputation; emit mapping evidence identity | Medium |
| `src/gate3/mapping.py` | Expose/recompute the artifact's evidence digest over its transform evidence | Medium |
| `src/gate3/verify.py` | Observations carry `observed_evidence_ref`; recompute `evidence_digest` | Medium |
| `src/gate3/qc.py` | Enumerate and per-item admit; keep `status` a derived projection | Low structural / Medium behavioural |
| `src/gate3/receipt.py` | Derive module completeness/success from records; cross-check aggregates; one run identity | Medium |
| `src/gate3/runmanifest.py` | Persist and inventory the module-execution collection; derive aggregates | Medium |
| `src/gate3/plan.py` | Evidence-accurate pinning; plan revision digest covers `evidence_digest`; `export_plan_structurally_valid` introduced as the structural property while `export_eligible` retains authority-bearing meaning | Medium |
| `src/gate3/editorial.py` | Structural vs real authority separation; a bare principal string never confers `export_eligible` | Medium |
| `scripts/run-gate3-suite.sh` | Persist the per-module collection; derive aggregates from it | **Root-reserved integration path** |
| `scripts/make-gate3-receipt.py` | Read `manifest.attempt_id`; stop hardcoding | Low |
| `src/gate3/container.py` | **Unchanged** (origin replay is consumed, not modified) | — |
| `src/gate3/ingress.py`, `lease.py`, `placement.py`, `ordinal.py`, `temporal.py`, `pts.py`, `prerevision.py`, `render_adapter.py`, `schema_subset.py`, `attestation.py` | **Unchanged** | — |

---

## 24. Historical Artifact Compatibility

1. **All historical Gen-1 / Gen-2 artifacts remain readable and schema-valid.** No schema change makes
   an existing record invalid.
2. **Historical records lacking `evidence_digest` become non-authoritative for the new binding
   surfaces.** They keep their shape meaning and remain usable for diagnostics, schema conformance and
   historical audit.
3. **This is a deliberate constraint on machinery, not a downgrade of assertions.** It must be
   recorded as such and must never be described as a silent evidence upgrade or downgrade of a claim.
4. **Persisted Gen-1/Gen-2 run evidence, receipts and manifests remain historical only.** A historic
   receipt is not re-validated against the new protocol, and no historical artifact is rewritten.
5. **Gen-2 frozen fixtures** used by permanent regressions are preserved as the *historical* form where
   they serve as **negative** controls, and re-authored through the authoritative producer where they
   must serve as **positive** controls (§26).
6. **No `refinement_id` value changes.** Historical identities remain valid as structural identities.

---

## 25. Migration Rules

| Rule | Statement |
| --- | --- |
| M-1 | Migration is **additive at the record level**. New fields are optional; consumers tighten. |
| M-2 | A record produced by the authoritative producer after this change always carries what the protocol requires. |
| M-3 | A record that cannot compute an evidence digest emits **no** digest field. **Placeholders are forbidden.** |
| M-4 | `refinement_id` preimage and values are **unchanged**. No id migration. |
| M-5 | Historical records are not rewritten, and no bulk re-generation of Gen-1/Gen-2 evidence is performed. |
| M-6 | **Stale-base handling:** every implementation lane starts from the exact approved base (§2.2). Any deviation is a `STALE_BASE` blocker, not an improvisation. |
| M-7 | **Old fixtures** that bypass the producer now fail at origin resolution. Each is either re-authored through the authoritative producer preserving every assertion, or re-classified as a negative control. Silent deletion is forbidden. |
| M-8 | **No schema `required` list grows** except where a governing requirement demands it, and any such growth is called out explicitly in the implementation plan with its authority citation. |
| M-9 | **No canonical contract, T-rule or evidence-class change** is permitted as a migration step. If one appears necessary — **STOP** (R-16). |
| M-10 | The implementation branch is created **from the exact base** and **after** design + plan approval. It is not created by this artifact. |

---

## 26. Fixture Re-Shaping Rules

Authority: the execution contract's test discipline ("tests must not be weakened merely to make
Candidate A pass") and the Gen-2 precedent in which the root re-authored frozen fixtures to the
authoritative producer shape **preserving every assertion**.

| Fixture class | Rule |
| --- | --- |
| **Positive control that must remain green** | Re-shape **only** by constructing the record through the authoritative producer path (or by supplying the origin artifact it now requires). **Every original assertion is preserved.** Adding assertions is permitted and encouraged. |
| **`MATCHED` positive control** | Re-shape per R-9: two subjects with resolvable origins **plus** a `match_relation` artifact. The old relabel-only construction is **retained as a negative control**. |
| **Provenance-free negative controls** | Adopt the historical record form as the negative control. Fail-closed expectation must be explicit. |
| **`expectedFailure`-marked tests (Gen-2 MINOR-1 / MINOR-3)** | **Out of scope.** They stay as-is; their removal conditions are unchanged (an XPASS forces removal). |
| **Export-authority positive controls** | Re-shape to assert `export_plan_structurally_valid is True` **together with** `export_eligible is False`; add negative regressions that a bare struct-literal principal yields `export_eligible is False` and that real/production/export authority is unreachable at this maturity (§20.3). |
| **Forbidden** | Deleting a frozen control; inverting an assertion to match defective behaviour; weakening a control to make it pass; adding `skip` where a refusal is required; adding `expectedFailure` to a genuine defect. |

---

## 27. Exact Positive Controls

These must stay green under the new architecture.

**Structural / temporal**

1. Honest `MEASURED` C2 refinement over named bytes, `source_pts`, non-tail → binds.
2. Honest `MEASURED` C2 refinement, `source_frame`, non-tail → binds, with explicit ordinal basis.
3. Honest tail record (both domains) → binds with `extent_state` + `tail_measurement_ref`, and
   `last_frame_extent` non-binding.
4. Stream that is **not** reordered (`has_b_frames == 0` and `PTS == DTS`) → binds in both domains
   with **no** DTS evidence.
5. Duplicate-PTS retained enumeration → binds; dedupe-collapsed enumeration → refused.
6. Persisted measurement-artifact route (§9) → resolves and binds.
7. Type-exact stream/nb_frames/tick identity → binds; bool/float variants → refused.

**Evidence / QC**

8. Fully admissible `MEASURED` technical QC support → `PASS`.
9. **Re-shaped** honest `MATCHED` support (subject origins + `match_relation` + mapping evidence) →
   admissible; drives technical `PASS`.
10. Intra-only media technical QC support → `PASS` without DTS evidence.
11. Editorial `qc_scope` → `BLOCKED`.

**Mapping / relations**

12. Honest `MappingArtifact` with full provenance and a recomputed `exact`/`quantized` status →
    licenses an FR-12 cross-space `DUPLICATE`/`OVERLAP`.
13. Same-space comparison with a re-derived shared coordinate-space key → relation without a mapping.
14. FR-15/Task-36 full chain (fixture → refine → decision → plan → placement → render → mapping →
    reverse → verifier → QC → receipt) completes, synthetic, no production leakage.

**Identity / run / receipt**

15. Honest evidence chain where `refinement_id` + `evidence_digest` are consistent → plan pins.
16. Authentic run → per-module collection → derived aggregates → manifest inventory → **claimable
    receipt through the shipped CLI** (`make-gate3-receipt.py`), reading `manifest.attempt_id`.
17. Genuine `EditorialDecision` **structure** with a synthetic principal → `export_plan_structurally_valid
    is True` **and** `export_eligible is False` in the same assertion block.

---

## 28. Exact Permanent Negative Regressions

Each becomes a permanent regression. Each must fail closed with the reason given.

**Origin / provenance**

| # | Attack | Expected |
| --- | --- | --- |
| N1 | Fabricated nine-scalar `MATCHED` support (no origin) | `AUTHORITY_ORIGIN_NOT_PRESENT` / `AUTHORITY_ORIGIN_KIND_NOT_ADMITTED`; QC `BLOCKED` |
| N2 | Byte-bound `MEASURED` record relabelled `evidence_class="MATCHED"` (the historic relabel-only control) | refused for MATCHED authority — no `match_relation` origin |
| N3 | `MATCHED` support whose `match_relation` names a mapping that does not resolve | `AUTHORITY_ORIGIN_RESOLUTION_FAILED:*` |
| N4 | `MATCHED` support whose subjects have unresolvable origins | `AUTHORITY_ORIGIN_RESOLUTION_FAILED:*` |
| N5 | Bare six-scalar mapping dict for FR-12 | `AUTHORITY_ORIGIN_KIND_NOT_ADMITTED`; `NO_DETERMINATION` |
| N6 | Mapping artifact with provenance but a forged `digest` | `AUTHORITY_EVIDENCE_DIGEST_MISMATCH` |
| N7 | Mapping artifact with valid provenance but recomputed status `unverified` | not `exact`/`quantized` → refusal (`validate_hop` retained) |
| N8 | Mapping artifact with recomputed `exact` status but a resolvable-provenance failure | `AUTHORITY_ORIGIN_RESOLUTION_FAILED:*` |
| N9 | Origin chain deeper than the bound | `AUTHORITY_ORIGIN_DEPTH_EXCEEDED` |
| N10 | Origin cycle (A references B references A) | `AUTHORITY_ORIGIN_CYCLE` |
| N11 | Absent / empty / ill-typed origin reference | `AUTHORITY_ORIGIN_NOT_PRESENT` |
| N12 | Named bytes present but contradicting the declared facts | `AUTHORITY_ORIGIN_RESOLUTION_FAILED:*` / `AUTHORITY_SUBJECT_MISMATCH:*` |

**Same-ID / different-evidence (`ADJ-1`)**

| # | Attack | Expected |
| --- | --- | --- |
| N13 | Same `refinement_id`, `dts_ticks` deleted | `AUTHORITY_EVIDENCE_DIGEST_MISMATCH` |
| N14 | Same `refinement_id`, `dts_ticks = [999999]` (forged but well-typed) | `AUTHORITY_EVIDENCE_DIGEST_MISMATCH` |
| N15 | Same `refinement_id`, different C2 entry | `AUTHORITY_EVIDENCE_DIGEST_MISMATCH` / `AUTHORITY_SUBJECT_MISMATCH:refinement_id` |
| N16 | Two pins with the same `refinement_id` and different `evidence_digest` in one run | `AUTHORITY_SUBJECT_MISMATCH:refinement_id` |
| N17 | Plan revision whose revision-digest projection changes while pinned evidence changes | revision digest must change (B53 closure) |
| N18 | Declared `evidence_digest` absent where required | `AUTHORITY_EVIDENCE_DIGEST_ABSENT` |
| N19 | Declared `evidence_digest` wrong type/length/not lowercase hex | `AUTHORITY_EVIDENCE_DIGEST_ABSENT` |

**T8 / temporal**

| # | Attack | Expected |
| --- | --- | --- |
| N20 | Reorder bytes; `source_pts` entry with `dts_ticks` deleted | refused (`GEN2-BLK-2`) |
| N21 | Reorder bytes; `source_frame` entry with `dts_ticks` deleted | refused |
| N22 | Reorder bytes; entry declares `dts_evidence_required: False` | refused (mask) |
| N23 | Reorder bytes; entry declares reorder facts contradicting measurement | refused |
| N24 | Intra-only stream forced to carry a DTS requirement it does not need | must not block the honest path (guard against over-rejection) |
| N25 | `source_pts` endpoint not an enumerated member; `source_frame` endpoint out of retained bounds | refused |
| N26 | `source_frame` tail end expressed as a tick duration instead of a retained-ordinal count | refused |

**QC laundering**

| # | Attack | Expected |
| --- | --- | --- |
| N27 | One admissible + one inadmissible support; inadmissible shares the verified subject key | `BLOCKED` |
| N28 | One admissible item referenced twice with different `evidence_digest` | `BLOCKED` |
| N29 | Support ref listed with no resolved record | `BLOCKED` |
| N30 | Attestation observes the subject but not the consumed evidence | `AUTHORITY_EVIDENCE_NOT_OBSERVED`; `BLOCKED` |
| N31 | Attestation with `agreement != AGREE` or `independent_of_producer is not True` | `BLOCKED` |
| N32 | Explicit `source_content_digest` contradicting `named_input_digest` | `QC_SOURCE_DIGEST_CONTRADICTS_ATTESTATION`; `BLOCKED` |
| N33 | Coercible stream identity (`0.0`, `False`, `"0"`) against a measured `0` | refused |

**Run / receipt / identity**

| # | Attack | Expected |
| --- | --- | --- |
| N34 | Manifest with `tests_passed=100000`, no module records | `SUITE_COMPLETENESS_NOT_DERIVED:*` |
| N35 | Fabricated but internally consistent aggregate manifest (the historic `MAJOR-A2` attack) | refused — no attempt-bound per-module records / inventory mismatch |
| N36 | Module records for a module absent from the inventory | `AUTHORITY_SUBJECT_MISMATCH:module` |
| N37 | Duplicate module records for one module | `AUTHORITY_SUBJECT_MISMATCH:module` |
| N38 | Module record bound to a different `attempt_id` than the manifest/consuming run | `AUTHORITY_SUBJECT_MISMATCH:run_attempt` |
| N39 | Stale collection from a previous run | refused |
| N40 | `record_digest` mismatch on one module record | `AUTHORITY_EVIDENCE_DIGEST_MISMATCH` |
| N41 | Manifest inventory entry for the collection mutated | FR-08 recompute verification fails |
| N42 | Aggregate count disagreeing with derived per-module counts | `SUITE_COMPLETENESS_NOT_DERIVED:PASS_COUNT_NOT_ATTRIBUTABLE` |
| N43 | Shipped CLI attempt identity ≠ manifest `attempt_id` (historic `MAJOR-A1`) | refused; and the corrected CLI path is the positive control (P16) |
| N44 | Empty / absent / dangling `idempotency_key` treated as a candidate revision | refused (`CANDIDATE_REVISION_IDENTITY_UNBOUND` / `CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA`) |

**Real / production authority (B55)**

| # | Attack | Expected |
| --- | --- | --- |
| N45 | Bare struct-literal `EditorialDecision(principal_kind="human", principal_ref="real-editor-01", fixture_scope=None)` | `export_eligible is False` (regardless of `export_plan_structurally_valid`) |
| N46 | `principal_ref` with a non-fixture string prefix but no evidence | `export_eligible is False` |
| N47 | `REAL`-scoped structural plan with no evidence-backed principal | `export_plan_structurally_valid is True` **and** `export_eligible is False` |
| N48 | Attempt to make a synthetic principal satisfy production authority | `export_eligible is False`; refused |
| N48b | Any code path that equates `export_eligible` with `export_plan_structurally_valid` | static/structural check fails (the two identifiers must not be aliases) |

**Process**

| # | Attack | Expected |
| --- | --- | --- |
| N49 | A structural predicate reached from an authority path | static check fails (§5.4) |
| N50 | An authority obligation raising instead of refusing | test failure; reasons must be total |

---

## 29. Sealed A/B/C Certification Strategy

Preserving the Gen-2 method, which **worked**: three fresh, independent, sealed lanes from the same
frozen SHA, whose union is adjudicated **by evidence, not vote**.

| Lane | Role | Required output |
| --- | --- | --- |
| **A** | Authority / specification | Independent derivation from primary authority; FR-01…FR-15 board; T-invariant board; its own probes (not replayed from this spec); explicit counterexamples attempted |
| **B** | Adversarial false-GREEN / evidence-chain | **Pre-registered** attack corpus, opened **before** the freeze artifact is read; attack records (`EXPLOIT`/`REJECTED`), with the two classes distinguished: refused cleanly vs refused by an unhandled exception (the latter are **defects**, not rejections) |
| **C** | Integration / completeness | Producer→schema→consumer chain; inventory reconciliation (module count = source = executed; `def test_` = enumerated = executed); scope/staleness; cross-lane interaction |

**Mandatory mechanics**

1. All three start from exactly the same frozen SHA; none reads another lane or any prior memo before
   handoff.
2. Each lane's tip is proven **documentation-only** over the certified SHA
   (`git diff --name-only <sha> <tip> -- src tests schemas scripts` empty).
3. Each lane reports the **suite-green control and its surviving exploits side by side**. Green
   suites are recorded as a control, **never** as evidence of architectural correctness.
4. The root independently reproduces every load-bearing blocker before accepting it.
5. A substantiated load-bearing blocker is not cured by other lanes' agreement.
6. **Property-level attacks become permanent regressions (§28); fresh certifier attacks are
   re-derived each epoch**, not replayed.
7. Bounded convergence: at most one additional remediation generation after the first certification
   wave unless the owner explicitly authorizes more. If material blockers remain, stop with the
   task's verdict rather than entering an unbounded loop.

**Certification surfaces required for this design specifically** (beyond the existing FR/T boards):

* every obligation O-1…O-5 has at least one negative control that fails for **that** obligation;
* every domain adapter (§7.1) has a positive control and a provenance-negative control;
* the historical record forms are exercised as negative controls for the new binding surfaces;
* the honest positive chain (P14) and the corrected CLI receipt path (P16) remain green.

---

## 30. Concurrency / Write-Collision Considerations

| Concern | Rule |
| --- | --- |
| Authority protocol module | **Single writer.** One lane owns it end to end; no concurrent edit. |
| Frozen positive controls | Root-reserved or single-owner. `evidence.py`, `qc.py`, `refinement.py`, `plan.py`, `editorial.py` carry controls; ownership must be exclusive per file. |
| `scripts/run-gate3-suite.sh` | **Root-reserved integration path** (Gen-2 ledger D5). Only the root/controller edits it; lanes propose. |
| Shared schemas | `schemas/gate3/refinement.json`, `edit_plan_revision.json`, `verifier_attestation.json` are additive single-writer files; one owner each. |
| Parallel-safe | Test modules that own exclusive new files; the module-execution collection shape (after the interface is frozen); the mapping artifact evidence-digest projection. |
| Serialized | Anything touching `evidence.py` → `qc.py` (QC consumes evidence admission); `refinement.py` → `relations.py` (mapping evidence) → `plan.py` (pinning); `runmanifest.py` → `receipt.py` → the CLI. |
| Base discipline | Every lane records its exact base SHA. Deviation is a `STALE_BASE` blocker (M-6). |
| Evidence discipline | No child self-report is accepted as proof; the root reproduces. Lane memos are durable and committed before handoff. |

---

## 31. Rollout / Freeze Strategy

1. **This artifact** — design specification, docs-only, on `planning/gate3-authority-protocol-v1`,
   from exact `96b1ba4`. **No implementation.**
2. **Owner review of this spec.** Only after approval:
3. **Implementation plan** (`writing-plans`) — task decomposition, ownership, ordering, and the exact
   permanent-regression set from §28.
4. **Implementation branch** `experiment/gate3-authority-protocol-v1` created **from the exact
   approved base** `96b1ba4`.
5. **Bounded implementation generation** — RED-first per the execution contract §8, protocol first
   (single writer), then domain adapters, then run/receipt evidence, then control re-shaping.
6. **Freeze** the candidate SHA; record it in a freeze artifact that does not rewrite history.
7. **Fresh sealed A/B/C static certification** at the frozen SHA (§29).
8. **Static-certification gate** (execution contract §10) — only then is the conditional runtime
   authorization considered.
9. **Runtime certification** `RT-01`–`RT-04` under a **separate** authorization. **Not this epoch.**
10. **Maturity change** remains a separate evidence-based owner/controller ruling. Runtime PASS does
    not by itself authorize `M4`, production export, provider use, or Gate promotion.

---

## 32. Rejected Alternatives

Preserved, not erased. Each with why rejected now and what would make us reconsider.

1. **Approach A — local seam-by-seam hardening.** Rejected as the primary strategy: it is the strategy
   that produced Gen-2's blockers; it leaves the admission property unexpressed; it grows duplicated
   verification logic; and `ADJ-1` shows a fifth seam is already open. *Retained:* the bounded
   `source_pts` T8 presence fix is carried as a domain-completeness obligation in this design, not as
   a standalone patch.
2. **Approach C — capability / HMAC tokenized authority.** Rejected now: it does not remove the
   protocol's obligations (it is those obligations plus unforgeability); it costs either a new
   key-based trust root (unauthorized) or content-addressing by another name; and it changes every
   authority constructor and all 73 test modules. *Reconsider if* the protocol proves forgeable — see
   §33.
3. **A universal provenance super-record.** Rejected: the four artifact types answer the obligations
   from genuinely different origins; collapsing them forces the weakest origin to become the type —
   the same failure as the `MATCHED` exemption, one level up. Directly against design §22.1.
4. **A repository-global producer→evidence-class admissibility matrix.** Rejected by the owner
   (design §10, §22.1) and by canonical-contract ownership. This design is explicitly Gate-3-local.
5. **A sixth evidence class.** Forbidden. The protocol adds no class; `NOT_OBSERVED` remains a state
   marker.
6. **Changing the `refinement_id` preimage.** Rejected: a breaking identity change across 73 modules
   for no authority gain over a separate `evidence_digest`.
7. **A stored `authoritative` flag.** Rejected by bound B: it recreates the defect in a new field
   (self-asserted authority) and cannot be recomputed.
8. **Hard-coding `export_eligible = False`.** Rejected: R-15.b.6 forbids it; the honest path must
   remain demonstrable and falsifiable. The design instead introduces the separately named structural
   property `export_plan_structurally_valid`, so `export_eligible` can remain honestly `true` the day
   an evidence-backed principal capability exists (§20.3).
9. **Per-module records as 73 separately persisted files plus an index.** Rejected: more atomic
   writes, a partial-write failure mode, 73 more inventory entries per run, no additional authority
   over one attempt-bound collection whose entries are individually digested.
10. **A principal-attestation subsystem built now.** Rejected: a later capability, outside the current
    maturity; recorded as the `M4`/production prerequisite (§20.4).
11. **Abandoning Candidate-A.** Rejected: the repository already contains working precedents for every
    required pattern; the problem is inconsistent application, not substrate incapacity.
12. **Carrying `MAJOR-A2` as a characterized residual.** Rejected by owner ruling R-12; replaced by
    the bounded per-module execution evidence surface.
13. **Reopening FR-03 to make `last_frame_extent` authoritative.** Rejected by owner ruling R-15.
14. **Deleting or weakening the frozen `MATCHED` / export positive controls.** Rejected: tests are
    below governing authority, and the controls are **re-shaped**, preserving every assertion.
15. **`B60` (cwd-relative CLI verifier self-check) in this amendment.** Deferred: previously judged
    fail-closed and non-load-bearing. *Reconsider if* a fresh certifier demonstrates an authority
    consequence.

---

## 33. Reconsideration Triggers

| Trigger | Action |
| --- | --- |
| A **fifth independent authority class** escapes the protocol after implementation | Reconsider whether the obligation set is structurally incomplete; escalate to Approach C or a wider redesign |
| The protocol cannot be expressed **without** changing a canonical contract, a T-rule, an evidence class, or introducing a new trust root | **STOP.** Reopen Candidate-A / subsystem architecture (R-16). Do not force the amendment |
| `resolve_origin` proves satisfiable by **constructing** an object that satisfies the protocol without genuine re-derivation | **Approach C** becomes the answer |
| The honest synthetic chain (esp. the re-shaped `MATCHED` control and the FR-15 chain) cannot be preserved without inventing authority | Reconsider whether the **control**, not the property, is wrong — and escalate to the owner rather than weakening the property |
| Migration cost proves unacceptable (`evidence_digest` breaks more than a bounded fixture set) | Reconsider a versioned-identity migration, or the identity obligation's scope |
| The per-module evidence surface grows beyond a single bounded collection | Re-examine against owner ruling R-12's explicit "keep this minimal" and the non-goals (§4.7) |
| Gen-2 `B60` is shown to have an authority consequence | Bring it into scope |
| The owner declines any §3 ruling's operational consequence | Re-adjudicate the affected FR's status before implementation |
| A measured need arises for real/production export authority | Requires a **separately authorized** principal-attestation capability (§20.4) |

---

## 34. Explicit Non-Claims

1. This artifact is a **design specification**. It implements nothing, authorizes nothing, and
   promotes nothing.
2. It does **not** claim Gate-3 static certification, runtime certification, or Gate promotion.
3. It does **not** claim `M4_OUTCOME_GATED_READY` or any maturity change.
4. It does **not** authorize protected/archive media, real-media editing or export, production
   promotion, provider/cloud inference, model download or change, or external network egress.
5. It does **not** claim that `independent_of_producer` / entry-point identity is a cryptographic
   guarantee; that limitation is disclosed (§12.2), not closed.
6. It does **not** claim to close the same-trust-domain run-evidence problem; the honest limitation is
   stated (§17.4).
7. It does **not** claim real-human / production export authority is reachable; `export_eligible`
   remains `false` at this maturity, real human editorial authority is `NOT_OBSERVED`, and
   `export_plan_structurally_valid` is **not** a substitute for `export_eligible` (§20.3).
8. It does **not** claim that `last_frame_extent` carries authority; it is non-binding (§21).
9. It does **not** reinterpret `refinement_id` semantics, and no existing `refinement_id` value
   changes.
10. It does **not** modify `T1`–`T11`, the canonical contracts, or the canonical evidence classes.
11. It does **not** claim that a green test surface, on its own, demonstrates architectural
    correctness — the Gen-2 evidence demonstrates the opposite.
12. `RT-01`–`RT-04` were **not** executed. No runtime evidence exists.

---

## Appendix A — Design Questions Resolved (owner checklist §15)

| Q | Question | Resolved in |
| --- | --- | --- |
| A | What is an "origin" per domain artifact? | §7.1 |
| B | Can an origin reference another origin? Bounded traversal and cycle refusal? | §7.3 (depth bound 2; terminal kinds `named_bytes`, `runner_execution_record`; cycle refusal via visited set) |
| C | Exact canonical content of `evidence_digest`? | §15.2 |
| D | What prevents digest self-reference? | §15.4 (exclude the digest field; exclude recomputed/derived status; origin chaining carries only the prior digest; depth bound) |
| E | What exact artifact proves MATCHED semantics? | §10.2 (`match_relation` origin with mapping artifact or re-derived same-space key, subjects, relation, T10 evidence, provenance header) |
| F | How does a consumer prove the mapping it uses is the one verified? | §11.3 (resolve once into a typed origin; re-derive the used parameters and domain pair; emit and compare the evidence identity) |
| G | What does a verifier attestation observe? | §12.1 (**both** the subject and the consumed evidence; minimal representation change via an optional `observed_evidence_ref`) |
| H | How does FR-14 enumerate ALL support, preventing laundering? | §13.2 (closed enumerable set; per-item protocol admission; per-subject **and** per-evidence coverage; no informational items; derived status) |
| I | Exact T8 rule in both domains? | §14 |
| J | Historical artifacts without the new fields? | §24, §25 (readable, schema-valid, non-authoritative for the new binding surfaces; not rewritten) |
| K | Fail-closed reason vocabulary without proliferation? | §5.3 (reuse existing tokens; 12 new tokens each mapped to an obligation) |
| L | How are authority APIs prevented from falling back to structural checks? | §5.4 (AST static check; explicit consumer context; typed origins; refusal default) |
| M | How do per-module records bind to one run attempt and derive aggregates? | §17.2, §17.3 |
| N | How does the shipped CLI obtain the runner's persisted attempt identity? | §19.3 (read `manifest.attempt_id`; never a literal or a generated value) |
| O | How is structural export-plan testing preserved while real authority is unreachable? | §20.3 (`export_plan_structurally_valid` is the structural property; `export_eligible` is the authority property; the former may be `true` while the latter is `false`; controls re-shaped with negative regressions) |

## Appendix B — Obligation-to-Failure Traceability

| Obligation | Failure it closes | Governing requirement |
| --- | --- | --- |
| O-1 Origin resolution | `GEN2-BLK-1`, `GEN2-BLK-3` | FR-01, FR-12 |
| O-2 Subject binding | `GEN2-BLK-2` (with §14), MAJOR-B regressions | FR-01, FR-02, T2, T5 |
| O-3 Attribution / delegation | `GEN2-BLK-1` (subject-only attestation) | FR-06, FR-14, design §11 |
| O-4 Replay / recomputation | `GEN2-BLK-3`, FR-08 inventory attacks | FR-01, FR-04, T10, FR-08 |
| O-5 Evidence identity | `ADJ-1`, `B53` | FR-11 |
| §14 T8 both-domains | `GEN2-BLK-2` | T8 (owner-ratified scope), FR-02 |
| §17 per-module evidence | `MAJOR-A2`, `B35`, `B36` | FR-07, FR-08 |
| §19 typed identities | `MAJOR-A1`, `B31` | FR-07 |
| §20 structural vs real authority | `B55` | Contract §2, FR-11, design §13/§14 |
| §21 tail extent | `F-C1` (clarification, not a change) | FR-03, T1, T5 |

**End of specification.**
