# RR9-3 — Independent Privacy / Canonical Path / Retention Review

**Lane:** `RR9-3`  
**Role:** `PRIVACY_CANONICAL_PATH_RETENTION`  
**Review subject:** `44efd6276193590f21ad17620ed8e33111ee579a`  
**Specification:** `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`  
**Specification blob:** `b241a73a80a51ab2bc477dae0730e62beaf8c65f`  
**Convergence ruling:** `docs/gates/gate0/rulings/2026-09-22-rev8-review-convergence-design-ruling.md`  
**Ruling blob:** `9570052f5b3af5a180f13bbdcd1dc246566e2c1d`  
**Branch:** `review/gate0-rev9-r3-privacy-retention-v1`  
**Final verdict:** `NEEDS_ARCHITECTURE_DECISION`

This is adversarial review evidence only. It authorizes no implementation, remediation, build/sign,
Generation B, live Stage B, provider/model activity, protected/archive-media processing, runtime policy,
Gate promotion, complete-app retention, destructive cleanup, or specification/ruling/plan edit.

An in-progress checkpoint was committed first at
`a546c39351384687b818fd114d03560cd4b82e18`. This document is the final lane memo.

## 1. Frozen-base verification

Independent repository reads established:

- the review branch was created from exactly
  `44efd6276193590f21ad17620ed8e33111ee579a`;
- the governed specification at that subject resolves to the required blob
  `b241a73a80a51ab2bc477dae0730e62beaf8c65f`;
- the convergence ruling resolves to the required blob
  `9570052f5b3af5a180f13bbdcd1dc246566e2c1d`;
- later commit `d350f984abcdbb3c63e2d8175bf00b4612430586` explicitly records the above review subject
  forward and is not substituted for it;
- the remediation subject is five commits ahead of
  `e70b46aa3607d8719f06eecb0828f53b066ace0d`, with that commit as merge base.

No runtime evidence is claimed.

## 2. Findings

### RR9-3-AD-01

- **finding_id:** `RR9-3-AD-01`
- **proposed class:** `NEEDS_ARCHITECTURE_DECISION`
- **challenged claim:** CR-06 / AD-R8-02 is closed by
  `VERIFIER_MATERIALIZED_CANONICAL_ROOT_V1` while preserving the inherited unconditional byte-exact B1
  predicate.
- **exact repository evidence:**
  1. Specification §5.2 P2 makes
     `generation_identity = H(base_controller_commit || applicable_spec_blob || applicable_plan_blob || generation_ordinal)`,
     rejects reuse, and derives `generation_ordinal` from prior committed generation identities.
  2. Specification §12.2 requires every renderer-effective path in S1, including the effective write root,
     to be an absolute descendant of
     `/private/tmp/vip-gate0/<generation_identity>/root`.
  3. The frozen renderer at
     `scripts/stage-b-render-entitlements.py`, blob
     `77451d264f37d0290175bedacfe7c090371760a8`, resolves the S1 read roots and output root and serializes
     those absolute path strings directly into the two absolute-path entitlement values.
  4. Specification §5.2 P4 requires the signer-handoff entitlement bytes to equal frozen S2 byte-for-byte.
  5. Specification §5.2 P8 and §8.4 require
     `parsed(S8_VERIFIER_EXTRACTION_BYTES) == parsed(EMBEDDED_ENTITLEMENT_PAYLOAD)`; §8.4 identifies the
     embedded entitlement payload with the rendered entitlement policy.
  6. Specification §5.2 P7 and §10.2 require, unconditionally,
     `sha256(S8_VERIFIER_EXTRACTION_BYTES) == c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`,
     with no parameterization or environment-dependent expected value.
  7. The convergence ruling preserves B1 and freezes the generation-scoped canonical-root contract; it
     does not authorize changing B1 semantics.
- **adversarial construction:** Consider two otherwise lawful Generation-B generations, G1 and G2. P2
  requires their generation ordinals to differ and forbids generation-identity reuse, so their
  `generation_identity` values differ. Under §12.2, at minimum each generation's
  `roots.output` path therefore contains a different canonical-root prefix. The frozen renderer places
  that resolved absolute path string into the read-write entitlement value; the same applies to populated
  read-root values. Consequently the parsed S2 entitlement policy differs between G1 and G2. P4 carries
  that policy to signing, and P8 requires S8's parsed policy to equal the embedded signed policy. S8
  therefore cannot be the same byte sequence in both generations. Yet P7 requires both generations to
  hash to one fixed byte-exact B1 constant. No producer bypass, symlink trick, or runtime race is needed:
  the contradiction follows from the normative generation identity, path, renderer, P8, and B1 rules
  themselves.
- **consequence:** the selected canonical-root model is not jointly satisfiable with the preserved
  unconditional byte-exact B1 model for repeated lawful generations. At least one of P2 / the exact
  generation-scoped path contract / the path-bearing entitlement representation / byte-exact fixed B1 must
  fail. Tier-1 implementation cannot repair a contradictory truth condition. Even if a first future
  generation happened to match the historical B1 constant, a second lawful generation cannot preserve
  both the required distinct generation identity and the identical path-bearing S8 bytes. Therefore
  `CANONICAL_ROOT_MODEL_CLOSED=NO`.
- **whether repair fits already-approved convergence authority:** **NO.** A repair would have to alter a
  frozen generation-scoped canonical-path semantic or alter/normalize/parameterize the preserved
  byte-exact B1 semantic. The current convergence ruling freezes the former and explicitly preserves the
  latter. Selecting which invariant changes requires a new architecture decision; this lane does not
  choose one.

### RR9-3-NB-01

- **finding_id:** `RR9-3-NB-01`
- **proposed class:** `NONBLOCKING`
- **challenged claim:** P19 arm (d) resolves a fully deterministic six-element authority tuple without any
  underspecified tuple component.
- **exact repository evidence:** specification §7.2 declares the authority-reference form as
  `(authority_ref, repository_path, blob_id, commit_id, strict_ancestry, decision_record_id)`.
  `design_record_blob` is verifier-derived with
  `git rev-parse <base_controller_commit>:<authority-path>`, and `authority_ref` is declared a
  normative path constant. Specification §9.4 arm (d) then requires reading
  `commit_id:repository_path`, matching `blob_id`, and comparing P17's SHA-256 over the exact bytes.
  Within the reviewed specification, `commit_id` and `strict_ancestry` have no separate source/semantic
  definition beyond those tuple uses; repository search found no independent `strict_ancestry`
  definition.
- **adversarial construction:** two conforming implementers could choose different non-byte-changing
  interpretations for the tuple's commit coordinate (for example the evaluation/base commit versus the
  record-introducing commit) or different strict-ancestry predicates. If both select a commit/path whose
  blob equals the verifier-derived `design_record_blob`, the exact authority bytes remain identical.
- **consequence:** the full-tuple wording is underspecified enough to create interoperability or
  false-negative differences, but the reviewed omission does **not** create a demonstrated privacy or
  retention bypass: the verifier-derived `design_record_blob` content-addresses the exact bytes, arm (d)
  requires blob equality, and P17 recomputes SHA-256 over those exact bytes. A different byte sequence
  cannot pass those checks merely by choosing a different commit coordinate.
- **whether repair fits already-approved convergence authority:** **YES.** AD-R8-03 expressly permits
  minimal clarification of arm (d)'s declared mechanics so the immutable authority-record bytes and digest
  resolve together without a new P19 class or broader runtime authority. No remediation is performed by
  this lane.

## 3. Target 1 — CR-06 / AD-R8-02 adversarial path review

Apart from `RR9-3-AD-01`, the privacy mechanics themselves resisted the requested attacks:

1. **Producer alias pointing inside root:** inadmissible even if its target is inside the root; layout
   selection is verifier-owned.
2. **Symlink inside root resolving outside:** rejected by P25 / `RAW_DISCOVERY_RETAINED`.
3. **Dependency root with symlink component:** outside-root resolution is rejected. An entirely in-root,
   verifier-controlled indirection is not itself a privacy escape, but a mutable retargeting channel is
   forbidden by Tier-1 row 2.
4. **Canonical tree derived from `$HOME`:** the renderer-effective S1 must already consist of canonical
   absolute descendants and must expose no concrete local username/home prefix. Post-hoc redaction is
   prohibited.
5. **S1 looks canonical while renderer consumes original home path:** violates P3a's exact-handoff truth
   condition and Tier-1 row 2's no-re-discovery/no-substitution requirement.
6. **Renderer resolves differently after S1 freeze:** Tier-1 row 2 explicitly requires no mutable-path
   substitution channel. A verifier-controlled materialized layout must therefore be stable enough to
   prevent this TOCTOU class.
7. **Generation identity imports a personal value:** P2's declared formula uses repository/controller
   identities, governing blobs and ordinal only; no personal input is declared.
8. **Tool/model/python dependency exists only outside canonical root:** the generation remains ineligible
   unless the verifier can lawfully materialize the renderer-visible representation under the root.
   Nothing in the representation rule authorizes downloading, egress, or protected-media copying.
9. **Staging copy changes dependency bytes:** the current entitlement renderer consumes the resolved path
   strings, not the contents of files under those paths. The design therefore must not claim that
   canonical-root materialization proves dependency-content identity; it does not need such a claim to
   preserve exact S1 renderer-input semantics.
10. **Protected/archive media copied merely to satisfy the root:** neither the S1 census nor the ruling
    authorizes this. The canonical-root rule is not an archive-ingest authorization.
11. **Producer-selected staging layout becomes security relevant:** expressly forbidden; verifier selection
    is normative.
12. **Scratch becomes durable evidence home:** P19 refuses untracked/scratch references and P20 Mode A
    explicitly refuses ephemeral scratch/build/sealed destinations as retained homes.

Thus the direct alias/symlink/home/scratch privacy model is fail-closed in principle. The architecture
failure is instead the cross-invariant collision recorded in `RR9-3-AD-01`.

## 4. Target 2 — P25 / privacy surface

The following surfaces agree normatively:

- S1 stores already-resolved absolute paths; unresolved relative values, `~`-bearing values and
  environment-variable tokens are not canonical S1.
- Percent-like sequences do not become an alternate authority spelling: a lawful S1 value is judged by
  decoded/resolved renderer-effective path semantics, must be absolute, and must be a descendant of the
  canonical root.
- JSON/string escape spellings cannot legalize a personal path because P25 is stated over the personal
  field / renderer-effective value, not merely over one raw spelling.
- Alternate mount/path spellings that resolve outside the canonical root fail; producer/caller aliases fail
  independently.
- P25 covers a personal field appearing anywhere in a tracked generation artifact, not only S1.
- The tracked run ledger is explicitly in P25's domain.
- §12.3 forbids raw-discovery bytes, digest **or fingerprint** in every tracked artifact and explicitly
  forbids copying a diagnostic raw-discovery hash into the ledger.
- `RAW_DISCOVERY_RETAINED` carries the same failure semantics.
- Tier-1 row 18 requires adversarial canonical-path fixtures and fail-closed behavior before tracked
  generation evidence is committed for the S1 path violations.
- The historical residual rule does not silently rewrite prior audit/review evidence.

No additional P25 bypass finding is recorded.

## 5. Target 3 — CR-07 / AD-R8-03 retention closure

Mechanical review of the frozen specification re-derived:

- **P19 reference classes: exactly 4**
  - `PATH_REFERENCE`
  - `FILE_BLOB_REFERENCE`
  - `COMMIT_OBJECT_REFERENCE`
  - `AUTHORITY_DESIGN_RECORD_REFERENCE`
- **P20 modes: exactly 2**
  - `RETAINED_OBJECT`
  - `RETAINED_SEAL_TIME_MEASUREMENT_ONLY`
- **Mode-B digest-key members: exactly 2**
  - `requirements_blob_sha256`
  - `cms_signature_blob_sha256`

The old design-record exemption is gone. The current convergence authority record and P17 digest are
inside P20's total partition and assigned ordinary Mode A through existing arm (d). P17 occurrences in
S10 and S11 remain Mode-A occurrences of the same exact retained authority preimage; they do not become a
mode-less duplicate.

Mode B cannot launder an ordinary retained digest: membership in the two-key set is necessary but
insufficient; P12 lawful elision and proven absence of a retained preimage are also required, and existence
of a retained preimage forces refusal of Mode B. An authority digest likewise cannot evade Mode A through
“external authority” wording: §9.5 expressly includes the authority reference and P17 digest in Mode A.

Tier-1 row 16 requires every recorded value outside the two Mode-B keys to resolve as retained-object
evidence and exactly the two closed keys to resolve as measurement records. V-17 preserves four P19
classes; V-18 prohibits artifact-carried retention selectors; V-19 requires authority-record Mode A and
runtime-policy separation. `EVIDENCE_NOT_RETAINED` fails closed on no-mode, unresolved Mode-A, or
misclassified Mode-B values.

The distinction between **reference-class resolution** and **retention-mode assignment** is preserved:
arm (d) is one of the existing four resolution arms; using it to prove Mode-A retention for external
repository authority does not create a fifth reference class. `RR9-3-NB-01` is limited to tuple
precision, not a fifth-class or third-mode finding.

Accordingly:

`AUTHORITY_RECORD_MODE_A_CLOSED=YES`

## 6. Target 4 — complete signed app / S8 privacy

No full-app retention backdoor was found.

- The complete signed application is a verifier-controlled, generation-scoped, transient N4a/N5
  operational subject.
- It is expressly not commit B, not a tracked evidence home, and not S13 content.
- §8.4 says it may be discarded after N5 observations and tracked retention remains prohibited.
- P20 rejects scratch/build/sealed destinations as durable retained homes.
- Later B1 reads retained exact S8 bytes from S13 and does not require, reconstruct, or re-run
  `codesign` against the complete application.
- The optional payload-to-S8 transform remains non-load-bearing and cannot create an implicit full-app
  preimage duty.

Therefore:

`COMPLETE_APP_RETENTION_AUTHORIZED=NO`

## 7. Target 5 — authority / privacy interaction

The convergence ruling is design authority only. It explicitly authorizes no implementation,
implementation-plan modification/execution, build/sign, Generation B, live Stage B, provider/model
activity, dependency/model download, protected/archive-media processing, runtime policy or `ALLOW`, Gate
promotion, canonical-main integration, or destructive cleanup. The specification §10.1 also preserves the
future runtime policy as a separate pre-execution artifact, and §14.1 states that the specification
authorizes nothing.

Privacy convenience therefore does not authorize protected media, archive copying, provider/model egress,
downloads, runtime policy, full-app retention, or destructive cleanup.

## 8. Historical boundary

Previously disclosed historical privacy residue is not treated as a Revision-9 defect merely because it is
preserved. The review instead tested the current candidate's normative privacy/retention semantics and the
new remediation surfaces. A literal discussion of a path-pattern token in review evidence is not a
concrete personal-home disclosure.

## 9. Final lane disposition

- `BASE_VERIFIED=YES`
- `LANE_VERDICT=NEEDS_ARCHITECTURE_DECISION`
- `MATERIAL_FINDINGS=NONE`
- `NONBLOCKING_FINDINGS=RR9-3-NB-01`
- `ARCHITECTURE_DECISION_FINDINGS=RR9-3-AD-01`
- `CANONICAL_ROOT_MODEL_CLOSED=NO`
- `P19_CLASS_COUNT=4`
- `P20_MODE_COUNT=2`
- `MODE_B_KEY_COUNT=2`
- `AUTHORITY_RECORD_MODE_A_CLOSED=YES`
- `COMPLETE_APP_RETENTION_AUTHORIZED=NO`
- `RUNTIME_EVIDENCE_CLAIMED=NO`

No spec, ruling, plan or implementation change was made. No Generation B, build/sign, live Stage B,
provider/model call, protected/archive-media execution, or runtime-policy action occurred.
