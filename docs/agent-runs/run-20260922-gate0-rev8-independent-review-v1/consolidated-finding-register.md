# Gate-0 Revision-8 Independent Review — Moderator Consolidated Finding Register

Date: 2026-09-22

## 1. Role and subject

This register is produced by the fresh ChatGPT moderator/orchestrator after independent review lanes R8-R1..R8-R4 returned.

The moderator is not the Revision-8 author and is not an independent certifier. This document adjudicates reviewer findings against repository evidence and prepares convergence.

Frozen review subject:

- commit: `e70b46aa3607d8719f06eecb0828f53b066ace0d`
- spec path: `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`
- spec blob: `db7436be7e538fb2d1dc401db900109567c45cd7`

The later candidate-freeze commit `b45c9d9d388d417574faa81f5a0c48060d27d6ff` is metadata only and is not substituted for the review subject.

Independent Revision-8 certification has not occurred. This register authorizes no implementation, build/sign, Generation B, live Stage B, provider/model call, runtime-policy decision, Gate promotion, protected/archive-media execution, or canonical-main integration.

## 2. Reviewer integrity verification

The moderator independently verified every lane branch against GitHub.

| Lane | Branch head | Memo blob | Base relation | Changed paths |
|---|---|---|---|---|
| R8-R1 | `4c940805ccab774828602fb86e0fdff5be89b034` | `edc4465ef8f67a504167da2f8657f557fa7c3e81` | exactly 1 commit ahead of frozen subject | only `R8-R1-authority-safety-provenance.md` |
| R8-R2 | `c874fec0a2d98cc3fac7ea1c84a5133382a73903` | `1dab5c36f9951e59e59ff232d77940984889d368` | exactly 1 commit ahead of frozen subject | only `R8-R2-evidence-dag-predicates-tier1.md` |
| R8-R3 | `449c8cb8b35c004ac34220d9b64ef72f3b65ac1e` | `f7091916d4e9ecec58971972f7de1c3a0f648766` | exactly 1 commit ahead of frozen subject | only `R8-R3-mechanical-closure-schema-counts.md` |
| R8-R4 | `df9c4765d7308c617091c4730e0a1b7639290d9f` | `9e13d3c265c812d6176416cab17ccccd2c4759bb` | exactly 1 commit ahead of frozen subject | only `R8-R4-privacy-retention-adversarial.md` |

Every reported branch head equals the current remote branch head. Every memo blob equals the reviewer handoff. No lane modified the specification, implementation plan, or canonical main.

## 3. Consolidated findings

### CR-01 — N4a measurement → N4b retained-primitive provenance is not mechanically gated

Source: `R8-R2-F01`

Moderator disposition: `MATERIAL_BLOCKER`

The specification correctly states the normative law: N4a measures the exact immutable S1/S2 handoff objects and N4b serializes those already-measured values without remeasurement. But Tier-1 rows 2/4/5/19 do not mechanically require the implementation to prove that the four scalar values serialized by N4b are the exact values emitted by the same generation's N4a measurement boundary.

A candidate implementation could have a correct N4a boundary, discard its values, then recompute or inject matching values before N4b. Later S9+S7 equality checks would still pass.

This is a direct B+D1 closure defect. It does not require a new node, reference class, retention mode, or changed P3a/P3b/P4 truth condition.

Remediation authority: `WITHIN_G0_N4A_OPTION_B_D1`.

### CR-02 — stale internal section references

Source: `R8R3-MC-01`

Moderator disposition: `MATERIAL_BLOCKER`

Confirmed mechanical mismatches include:

- P1/N1 refer to the verifier-derived authority tuple as §7.3, while the tuple is §7.2 and §7.3 is the S3 echo set.
- DR-6 points to §4.2 for the `GENERATION_SCOPED_ONLY` / no-`STANDING` structural proof, while that proof is in §12.4.

These are stale inherited navigational bindings. They can be corrected without changing architecture or predicate truth.

Remediation authority: `MECHANICAL_CORRECTION_WITHIN_REV8_CONVERGENCE`.

### CR-03 — S3 schema / consumer closure mismatch

Source: `R8R3-MC-02`

Moderator disposition: `MATERIAL_BLOCKER`

Confirmed:

- P24/Tier-1 row 17 require `S3.target_safety_validation_ref`, but §7.3's claimed exact S3 field set and the §3.1 S3 node description omit it.
- §7.4 says `argv` and the declared root are checked by P3a/P3b, but the current P3a/P3b definitions do not define an `argv` check.

This makes V-12's whole-schema consumer closure false as written. The existing declared semantics can be reconciled without inventing a new architecture.

Remediation authority: `MECHANICAL_SEMANTIC_ALIGNMENT_WITHIN_REV8_CONVERGENCE`.

### CR-04 — V-20 deterministic placeholder scanner has no declared token set

Source: `R8R3-MC-03`

Moderator disposition: `MATERIAL_BLOCKER`

V-20 requires a deterministic scan over "the unfilled-work marker tokens", but the specification never enumerates those tokens. Reviewer-chosen guesses such as TODO/TBD/FIXME/XXX cannot make the instrument deterministic.

This is an inherited verification-instrument defect and can be closed by declaring the exact token set without architectural change.

Remediation authority: `MECHANICAL_CORRECTION_WITHIN_REV8_CONVERGENCE`.

### CR-05 — N5/P6/S8 subject model has no clearly lawful operational codesign source

Source: `R8-R4-A1`

Moderator disposition: `NEEDS_ARCHITECTURE_DECISION`

The current specification simultaneously says:

- P6: the N5 measurement subject is commit B alone, read from the object database;
- N5 is read-only over B's tree;
- S8 is exact bytes captured by an operational `codesign -d --entitlements :-` extraction;
- exact S8 is not a member of B;
- B intentionally does not retain the complete signed application;
- payload→S8 reconstruction is explicitly optional/non-load-bearing.

The specification does not define a normative subject/derivation path that lets operational `codesign` produce exact S8 from B alone while preserving the full-app-retention prohibition. Using the transient signed destination would conflict with P6's stated B-alone subject; silently making reconstruction load-bearing would alter the approved evidence model.

This defect predates Revision 8 but remains normative in the Revision-8 candidate. Closing it requires choosing which evidence/measurement boundary changes.

Remediation authority: `NOT_WITHIN_CURRENT_B_D1_SCOPE`.

### CR-06 — exact absolute-path S1 retention conflicts with the tracked-evidence privacy guarantee on normal user-home execution

Source: `R8-R4-A2`

Moderator disposition: `NEEDS_ARCHITECTURE_DECISION`

S1 requires renderer-effective path values to be retained byte-exact as already-resolved absolute paths. S1 is retained in S7 and inherited into S13. The privacy surface prohibits personal fields in tracked generation artifacts and applies a forward no-concrete-user/home-path rule to newly authored tracked documents.

A normal local checkout can therefore make exact renderer-effective S1 bytes contain a concrete user-home prefix. Replacing it with a placeholder would cease to be the exact renderer-consumed S1; retaining it creates a privacy conflict.

A fail-closed rule alone may make the currently intended local execution topology unusable unless a non-personal canonical execution root/staging model is defined. Choosing that representation/execution boundary is outside the narrow N4a B+D1 amendment.

Remediation authority: `NOT_WITHIN_CURRENT_B_D1_SCOPE`.

### CR-07 — P20's design-record digest exemption conflicts with the declared exactly-one-mode partition

Source: `R8-R4-M1`

Moderator disposition: `NEEDS_ARCHITECTURE_DECISION`

The moderator does not carry forward the prior Revision-7 certifier interpretation that this is merely non-material.

P20 says every recorded digest / commit / tree / blob identity in S8/S9/S11/S12/S10 is assigned exactly one of two modes. P17 requires the successor design-record digest in S10 and S11.

Mode A, however, is defined through §9.4 arms (a), (b), or (c); Mode B is limited to exactly the two `MEASUREMENT_ONLY_DIGEST_KEYS`. The later §9.5 "Exemption" places the design-record reference and P17 design-record digest outside the pre-image-resolution requirement without assigning a retention mode. Tier-1 row 16 simultaneously says every value outside the two Mode-B keys resolves as a retained object.

That is a real normative contradiction. The previous certification records explicitly noticed the exemption, but their conclusion that P20 had no mode-less value does not satisfy the present text's own exactly-one-mode requirement.

Although the defect can probably be repaired without introducing a third mode or fifth P19 class, any repair changes an inherited P20 authority decision that the 2026-09-22 successor ruling explicitly says is otherwise preserved and not reopened. The moderator therefore will not silently choose whether the design-record digest becomes Mode A through existing arm (d), is removed from P20's domain, or is treated another way.

Remediation authority: `OWNER_ARCHITECTURE_SCOPE_DECISION_REQUIRED`.

### CR-08 — canonical project handoff carries an older Gate-0 controller snapshot

Source: `R8-R1-NB1`

Moderator disposition: `NONBLOCKING`

Canonical project handoff files still contain a dated Gate-0 controller snapshot `0ed4ae84...`, while the independently re-resolved live controller is `246bc4abadbc74a7ff0690cd45b7b606c5354bbc`.

Repository authority ordering already requires live verified Git state to supersede the dated snapshot, and Revision 8 binds the current controller correctly. This does not invalidate the candidate.

No Revision-8 remediation is required for certification of this candidate. Normal state-maintenance reconciliation may refresh the global handoff after the material review epoch concludes.

## 4. Deduplication and root-cause map

No reviewer finding is discarded as a duplicate.

- CR-01 is the N4a→N4b provenance/gate-coverage problem.
- CR-05 is the separate N5/S8 measurement-subject problem.
- CR-06 is the S1 privacy/exact-path representation problem.
- CR-07 is the P20 authority-design-record retention partition problem.
- CR-02/03/04 are independent mechanical consistency/instrument defects.
- CR-08 is nonblocking handoff staleness.

R8-R3's row-16 observations and R8-R4-M1 touch the same P20 surface, but only R8-R4-M1 identifies the actual mode-partition contradiction, so they are not counted as two blockers.

## 5. Current convergence disposition

```
REV8_FROZEN_CANDIDATE              = PRESERVED_FAILED_REVIEW_SUBJECT
REV8_INDEPENDENT_REVIEW            = NOT_PASSING
MATERIAL_BLOCKERS                  = 7
NONBLOCKING_FINDINGS               = 1
FALSE_POSITIVES                    = 0
NEEDS_ARCHITECTURE_DECISION        = CR-05,CR-06,CR-07
REMEDIABLE_WITHOUT_ARCH_DECISION   = CR-01,CR-02,CR-03,CR-04
IMPLEMENTATION_AUTHORIZED          = NO
IMPLEMENTATION_PLAN_MODIFICATION   = NO
BUILD_SIGN_AUTHORIZED              = NO
GENERATION_B_AUTHORIZED            = NO
LIVE_STAGE_B_AUTHORIZED            = NO
RUNTIME_POLICY_DECIDED             = NO
GATE_PROMOTION_AUTHORIZED          = NO
CANONICAL_MAIN_INTEGRATION         = NO
```

The next convergence step must not start a remediation writer yet. One writer generation should be preserved for a coherent successor candidate after the owner resolves CR-05, CR-06 and CR-07. Fixing CR-01..CR-04 first would consume a remediation generation while knowingly leaving architecture-blocking semantics unresolved.

## 6. Owner decision surface

Three decisions are required before one exclusive remediation writer is dispatched:

1. N5/S8: select a lawful normative source/derivation model for exact S8 while preserving privacy and the full-signed-app retention prohibition.
2. S1 privacy: select how exact renderer-effective paths remain byte-faithful without retaining concrete personal local paths in generation evidence.
3. P20 design-record digest: select the lawful exactly-one-mode treatment of the P17 design-record digest/reference under the existing four P19 classes and two P20 modes, or explicitly authorize a different model.

After those decisions, one exclusive Revision-8 remediation writer should repair CR-01..CR-07 in a new successor commit/blob, preserve the failed frozen candidate, and then undergo targeted independent re-review.
