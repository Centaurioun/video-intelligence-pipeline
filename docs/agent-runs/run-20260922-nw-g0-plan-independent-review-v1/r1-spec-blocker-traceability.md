# G0-R1 — Independent Spec / Blocker / Traceability Review

## 1. Frozen subject and authority integrity

This review was performed against the sealed subject, not against the author's self-review.

Verified live refs at review launch:

- Gate-0 controller: `controller/gate0/portfolio-v1@246bc4abadbc74a7ff0690cd45b7b606c5354bbc`
- Author branch: `chatgpt/gate0-plan-revision-v1@1cf72c581286f3555a45b0ec2deda597d030ee42`
- Review-launch ref: `planning/chatgpt-first-remaining-work-v1@517506f5d76e345d4e0ce690f38afa5e120351f5`
- Canonical `main` at launch: `12e3b199591511f46c9e885008ad69237f462fb7`
- Plan freeze: `372557d1b6632453f5d6590c84e68fac92aa111b`
- Frozen plan blob: `95b0b9361807e5921c9b45a6b1bfd82cbd687ea7`
- Governing revision-7 design freeze: `9c9d1f7e63b7015cf628aadfd493210a430c02f7`
- Governing design blob: `c2011ad8874a24d8d3459e20cf6d89d53472ccc1`

The plan file at the plan-freeze commit and at the frozen author head resolves to the same blob `95b0b936...`. The author head is one commit ahead of the plan freeze only because author-run review evidence was added; the plan itself is unchanged. The candidate lineage is descendant-only from the exact Gate-0 authority base. No material authority movement was observed at launch, so review was permitted to continue.

## 2. Governing review rule

Revision-7 is the authority. A plan mechanism is not accepted merely because it is present, counted, registered, or labelled CLOSED. It must implement the normative semantics without adding a new authority rule, weakening a predicate, changing evidence meaning, or creating a forbidden timing/selection branch.

The original PR1/PR2/PR3 findings were used as regression targets only.

## 3. Blocking findings

### R1-B01 — D2 / P2 generation ordinal is temporally impossible as specified

D2 defines `generation_ordinal` by scanning committed S10 identities reachable from the evaluation point's **S7 commit**. Task 4 implements this through `derive_authority(... ancestry_commit=...)`, and Task 15 forwards an externally supplied `ancestry_commit`.

Revision-7 §7.2 requires the full verifier-derived authority tuple, including `generation_ordinal`, to be derived **before N1**. S7 does not exist until N3. A value that must be frozen before N1 cannot normatively depend on a commit created two stages later.

This is not an implementation detail left open by revision-7. D2 selects a temporally incompatible semantic.

**Smallest plan correction:** define the ordinal over the verifier-controlled repository evaluation point that exists before N1, freeze it with the authority tuple, and eliminate S7/caller-selected ancestry as the derivation anchor.

### R1-B02 — P5a/P5b do not enforce the full seal contract

Task 8's `evaluate_p5a(store, seal_commit, sealed_bytes)` compares only the caller-supplied member mapping. It does not itself prove:

- `parent(B) = S7`;
- the exact “S7 plus projection paths and nothing else” tree shape;
- that the supplied mapping is the complete governed projection.

A subset can therefore evade the evaluator.

More importantly, revision-7 P5b requires the **forward identity home in S10** to contain B's commit SHA, B's tree SHA, and every member blob id. Task 8's `evaluate_p5b(store, record)` never receives or inspects S10. Task 12 creates corresponding S10 fields, but no P5b evaluator binds them.

The Task-8 interface declaration also describes a different P5b shape from the implementation, which reinforces the ownership/traceability defect.

**Smallest plan correction:** make P5a verify parent/exact tree membership from Git objects and make P5b consume the finalized S10 plus B, checking the complete forward identity set.

### R1-B03 — P11 ignores signing-policy / identity-class drift

Revision-7 P11 compares both the pre-build declared bundle identifier **and signing policy/identity class** in S4 with verifier-re-read post-seal derived values.

Task 7's `evaluate_p11` checks only `bundle_identifier`. The S4 `signing_policy` field is never consumed by P11 and no falsifier changes signing policy while holding bundle id constant.

This is a direct semantic traceability gap and also violates the design's no-unbound-normative-field discipline.

**Smallest plan correction:** derive the post-build signing identity class from the sealed evidence available under revision-7, compare it with S4's declared signing policy, and add a drift falsifier independent of bundle-id drift.

### R1-B04 — P20 changes its domain, is not total, and does not prove Mode-B lawful elision

Revision-7 P20 applies to **every recorded evidence value** in S8/S9/S11/S12/S10 and explicitly excludes unbound −4/−6 structural slot state.

Task 11 instead:

1. accepts an arbitrary caller-supplied `recorded_values` sequence, allowing `[]` to pass without enumerating the generation's actual recorded values;
2. checks −4/−6 inside P20 and returns `EVIDENCE_NOT_RETAINED` for nonzero state, even though revision-7 places these slots outside P20 and under P12;
3. accepts Mode B from key membership + an `elision_bindings` map + preimage absence, without proving that P12 actually holds for the corresponding member and without resolving the complete retained measurement record required by §9.5;
4. contains a required GREEN falsifier that constructs `RecordedValue(..., digest=...)` even though the dataclass field is `value`, so that test fails before reaching the claimed assertion.

**Smallest plan correction:** derive the complete recorded-value set from the generation artifacts, remove −4/−6 from P20, bind Mode B to a verified P12 result and retained measurement record, and fix the falsifier.

### R1-B05 — P24 equates “nonempty reference” with governing-envelope acceptance

Revision-7 P24 requires S3's `execution_mode` and `target_safety_validation_ref` to be present **and accepted by the governing C² rev-6 / rev-9 envelope checks**.

Task 5 checks only:

- `execution_mode in EXECUTION_MODES`; and
- the reference string is nonempty.

The current authority already contains substantive target-safety artifact validation/derivation logic (structure, digest, closed checks, configuration bindings, validity, etc.). A nonempty `ts.json` is not equivalent to governing-envelope acceptance.

**Smallest plan correction:** resolve the reference and invoke/reuse the governing acceptance semantics without inventing a revision-7 target-safety predicate or requiring a `VALIDATED` state that revision-7 explicitly removed.

### R1-B06 — P25 and the promised tracked-ledger closure are not implemented

Revision-7 P25 covers every tracked artifact of the generation, **including the tracked run ledger**, and S13's own commit SHA is recorded forward-only in that ledger.

Task 13:

- accepts `ledger_path` in `create_evidence_package` but does not use it or record S13's commit into the ledger;
- `evaluate_p25` can only try to read `ledger_path` from `package_commit`, which is not a verifier of an external forward-only tracked ledger;
- the named “package or ledger” test never supplies or mutates an actual ledger.

**Smallest plan correction:** assign one explicit owner for the tracked run-ledger update after S13 exists, then make P25 inspect that actual tracked ledger at its governing commit/ref as well as S13.

### R1-B07 — D4 narrows revision-7 privacy semantics into an unauthorized regex vocabulary

Revision-7 prohibits human-readable certificate CN, email address, personal name, designated-requirement expression, standalone team identifier, raw discovery remnants, etc. The prohibition is semantic; it does not define a five-token regex vocabulary as the normative meaning.

D4 declares a closed implementation pattern set. In Task 1/7, for example, a personal name is recognized through a `personal_name`-style field token and the certificate CN matcher is tied to an Apple-Development-shaped expression. Human-readable prohibited values outside those narrow syntactic forms can pass.

This is not merely an implementation choice; it weakens what counts as a violation.

**Smallest plan correction:** keep the semantic classes authoritative and implement structural/value checks that cover the full declared textual surfaces. If the owner intends the narrower syntactic definition, that requires a specification revision rather than a plan-local D-item.

### R1-B08 — The plan never creates the governed N5 S8 extraction from S9/P6

Task 9 correctly defines exact S8 byte parsing and fail-closed extraction handling, but its public seam accepts arbitrary `capture: bytes`. Task 15's `measure(capture, embedded_payload)` likewise accepts arbitrary bytes and never proves the capture came from the S9 measurement subject or calls P6.

The only planned real `codesign -dvvv --entitlements :-` invocation is in Task 16's N4a build/sign shell, **before N4b creates S9**. Thus the executable plan has no verifier-owned post-N4b/N5 extraction path from the lawful sealed subject.

Revision-7 requires N4b to precede entitlement extraction used as evidence and defines one measurement subject: commit B/S9.

**Smallest plan correction:** remove the pre-seal evidence-extraction role, add an N5 verifier-owned extraction that is derived from S9, and make `measure` consume that derived result rather than arbitrary caller bytes.

### R1-B09 — A required PB-6 falsifier is not executable

Task 7's `test_unbound_slot_state_cannot_reference_a_preimage` uses:

```python
assert all(member.slot != slot for member in projection.members)
assert member.bundle_path is None
```

In Python 3 the generator variable `member` does not leak into the outer scope. The second assertion raises `NameError`. The task therefore cannot reach its claimed GREEN state as written.

**Smallest plan correction:** express the bundle-path assertion over the relevant collection/member explicitly and rerun the focused RED/GREEN test.

### R1-B10 — Tier-1 row 21 is represented but not gated

The plan correctly models 21 Tier-1 rows (18 capability + P22 aggregate + P23 closure + row-21 reverification), but `evaluate_tier1_gate()` evaluates only capability rows and P22/P23. `Tier1Result.tier1_gate_state()` checks only aggregate and coverage.

`reverification_row_21()` is a standalone function; its result is never an input to gate state. Task 15's stage test explicitly reaches N8 by supplying rows 1–18 only.

Revision-7 prohibits Generation B until **every Tier-1 row** is true, including row 21.

**Smallest plan correction:** make row-21 reverification an explicit required gate result derived from S9/S10/S13 evidence and require it for the Tier-1 SATISFIED state/N7-N8 entry.

### R1-B11 — Stage sequencing and CLI evidence wiring are declarative, not structural

Task 15 has `enter()` / `enter_substage()` ordering state, but the load-bearing action methods (`authority`, `snapshot`, `anchor`, `seal`, `measure`, `results`, `package`) do not check or advance the required stage/substage. They can be invoked independently of the stage machine.

The verifier-only CLI's `tier1-gate` calls `run.tier1_state()` with no capability/reverification evidence-loading path, so it is a real method call but cannot produce an evidence-grounded SATISFIED result.

**Smallest plan correction:** bind each load-bearing action to its governed stage/substage and give the read-only Tier-1 CLI a deterministic route to the retained evidence it must verify; do not add a live/run command.

### R1-B12 — P19 reference arms do not exactly match revision-7 semantics

Revision-7's PATH_REFERENCE resolution requires path existence **then blob comparison**. Task 10's PATH_REFERENCE merely checks that the path exists in S13 and returns the package commit; its data model carries no expected path blob identity for that comparison.

Conversely, the authority-design reference's normative tuple is `(authority_ref, repository_path, blob_id, commit_id, strict_ancestry, decision_record_id)`. Task 10's `is_authority()` requires an additional generic `value` field instead of modeling `authority_ref` as the normative constant, creating an extra acceptance requirement while omitting the exact named tuple.

**Smallest plan correction:** model each §9.4 reference class exactly, including the PATH_REFERENCE blob comparison and the exact six-field authority tuple, without a substitute extra field.

## 4. Plan-local implementation decisions D1–D9

| Decision | Review | Rationale |
|---|---|---|
| D1 | **PASS** | Hash/encoding choice for P2 is a legitimate deterministic implementation choice; revision-7 leaves H encoding open. |
| D2 | **FAIL / R1-B01** | Anchoring ordinal traversal to S7 conflicts with the authority tuple's required pre-N1 derivation. |
| D3 | **PASS** | Deterministic flat projection member names are an implementation choice allowed by §8.3. |
| D4 | **FAIL / R1-B07** | Turns semantic privacy prohibitions into a narrower closed pattern vocabulary. |
| D5 | **PASS** | Test-side placeholder-token set does not redefine V-20 and is non-normative. |
| D6 | **PASS** | Closed `identity.json` fields mirror the §8.2 enumeration; unknown-key rejection is compatible with the spec. |
| D7 | **PASS** | Canonical UTF-8 serialization is a deterministic expression of the existing canonicalization rule. |
| D8 | **PASS_WITH_CONTEXT** | Enumerating retained/tracked paths and hashing bytes is a legitimate way to test Mode-B preimage absence and preserves hash-domain separation; it does not cure R1-B04's missing totality/P12 binding. |
| D9 | **PASS** | `nSpecialSlots == 7` is explicitly scoped to the supported seal schema, as revision-7 requires. |

Because D2 and D4 are not implementation-level freedoms, `DESIGN_NON_WIDENING=FAIL`.

## 5. Predicate and Tier-1 semantic traceability

Cardinality is correct: 29 predicate IDs are represented, P23 includes P22, and row 21 is not incorrectly inserted into the predicate registry. The failure is semantic, not numeric.

| Predicate / surface | Planned owner | Independent traceability result |
|---|---|---|
| P1 | Task 4 authority | **PASS_WITH_FINDINGS** — owner exists, but its common authority derivation inherits R1-B01's bad evaluation anchor. |
| P2 | Task 4 authority | **FAIL** — R1-B01. |
| P3a/P3b/P4 | Task 5 snapshot | **PASS** for the mapped local semantics. |
| P5a/P5b | Task 8 seal | **FAIL** — R1-B02. |
| P6 | Task 8 + Task 15 | **FAIL in end-to-end traceability** — equality helper exists, but N5 measurement is not derived/bound through it; R1-B08. |
| P7/P8/P9 | Task 9 S8 | **PASS locally; FAIL end-to-end provenance** under R1-B08. |
| P10 | Task 3 Mach-O | **PASS** — exact permit/deny closure is represented. |
| P11 | Task 7 projection | **FAIL** — R1-B03. |
| P12 | Task 7 projection | **PASS locally** for the supported seven-slot schema. |
| P13 | Task 7 projection | **FAIL** — scan surface is largely corrected, but D4 weakens prohibited-class detection and one required falsifier is broken; R1-B07/R1-B09. |
| P14 | Task 12 results | **PASS locally** for byte-equality rerender comparison. |
| P15 | Task 12 results | **PASS_WITH_FINDINGS** — predicate consumes verifier-supplied booleans rather than deriving perturbation evidence in the shown function; the plan must ensure those booleans are verifier-derived when wired. |
| P16 | Task 12 results | **PASS** for ordering/self-exclusion checks shown. |
| P17 | Task 12 results | **PASS_WITH_FINDINGS** — design-record consumption fields are represented; retention exemption must remain consistent with corrected P20. |
| P18a/P18b/P18c | Task 6 anchor | **PASS** for exact anchor/add-set, byte immutability, and digest-recording ownership. |
| P19 | Task 10 references | **FAIL** — R1-B12. |
| P20 | Task 11 retention | **FAIL** — R1-B04. |
| P21 | Task 13 package | **PASS** for per-hop MDRT/additivity and exact inherited paths. |
| P22 | Task 14 gate | **PASS** as the conjunction of prerequisite rows 1–18. |
| P23 | Task 14 gate | **PASS** as non-recursive coverage of every machine predicate except itself, including P22. |
| P24 | Task 5 snapshot | **FAIL** — R1-B05. |
| P25 | Task 13 package | **FAIL** — R1-B06. |
| Tier-1 row 21 | Task 14 reverification | **FAIL** — represented but omitted from gate state; R1-B10. |
| V-18 Class A/B | Task 11 | **PASS locally** — both selector classes are represented; this does not repair P20 itself. |

Therefore `TRACEABILITY=FAIL`.

## 6. Six-Cycle reviewer check

1. **Factual/current authority:** PASS at launch. Controller ref, candidate ref, launch ref, plan blob, design blob, and lineage were independently checked.
2. **Plan/spec/review consistency:** FAIL. R1-B01 through R1-B12 contain direct revision-7 or executability conflicts.
3. **Contract integrity:** FAIL. P5/P11/P19/P20/P24/P25 and stage/Tier-1 wiring do not enforce the contracts they claim to own.
4. **Falsifiability:** FAIL. Several useful falsifiers exist, but Task 7 and Task 11 contain unreachable required GREEN tests, and multiple semantic gaps lack a falsifier for the actual governing requirement.
5. **Provenance/evidence honesty:** PASS_WITH_FINDINGS. The plan correctly labels its review as static and does not claim live Stage-B evidence; however its `ALL_CLOSED_IN_PLAN` conclusion is not supported by the mechanisms reviewed here.
6. **Independent-review handoff readiness:** BLOCKED for owner plan approval. The review evidence is durable and ready to hand back to the plan author for correction.

## 7. Review disposition

- PB-1..PB-12: **NOT_ALL_CLOSED**
- Design non-widening: **FAIL**
- Traceability: **FAIL**
- Independent verdict: **NEEDS_WORK**
- Owner plan-review ready from R1: **NO**

No implementation, Stage-B execution, source/test/schema change, plan edit, Gate promotion, provider call, or real-media action was performed by this review.
