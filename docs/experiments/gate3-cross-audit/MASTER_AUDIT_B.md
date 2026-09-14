# Gate 3 Cross-Audit — Master Baseline Audit: Candidate B Only

**Audit role:** Context-Rich Master Auditor  
**Audit scope:** Candidate B only  
**Owned audit branch:** `audit/gate3-master-auditor-v1`  
**Authority base:** `50fa58344c77188cb240b77e49a7c974c6a5b2cc`  
**Audited Candidate B implementation:** `5a983d1487a879751b594fb59d53a317614d8092`  
**Candidate B freeze record:** `6d954fd311031939acd3047fb7a456a26bc0cd88`  
**Authoritative Gate-3 maturity:** `M1_CONTRACTED`  
**Disposition:** `ACCEPT_FOR_COMPARISON`

## 1. Scope, authority, and sealed evidence discipline

This is the sealed **B-only** baseline audit. Candidate B is evaluated against the common Gate-3 authority and its own authorized role as a **Fresh Targeted Challenger**. It is explicitly **not** evaluated as a second complete Tasks-1–38 Gate-3 implementation.

The audit used:

- the exact Candidate B implementation SHA above;
- its documentation-only freeze descendant;
- the Challenger-B role assignment and declared scope;
- the approved Gate-3 design and frozen temporal decisions T1–T11;
- the canonical contracts;
- the Gate-3 implementation plan;
- the certified B2/M-8/material-residual repair packet that predates Candidate B.

No Cold Code Auditor report was read or used. No A-vs-B comparison was performed. Candidate A was not used as the standard for any finding in this report.

Audit evidence labels used here:

- `STATIC_VERIFIED` — directly inspected in the exact Candidate B Git tree;
- `AUTHORITY_MATCHED` — compared directly with frozen Gate-3 authority or the certified repair packet;
- `CANDIDATE_REPORTED_EXECUTION` — Challenger B records an exact sandbox command/result, but this Master audit did not independently execute it;
- `NOT_OBSERVED` — evidence absent for the target environment or integration layer;
- `RUNTIME_REVALIDATION_REQUIRED` — must be replayed on the authorized target runtime before integration/certification.

The contribution-status annotations below are audit annotations only, not canonical evidence classes:

- `STANDALONE_VALIDATED_CONTRIBUTION`
- `REUSABLE_WITH_INTEGRATION`
- `RUNTIME_DECISION_REQUIRED`
- `NOT_SUPPORTED`
- `CONTRADICTS_AUTHORITY`

## 2. Freeze and role verification

The freeze relation is valid:

- implementation SHA: `5a983d1487a879751b594fb59d53a317614d8092`;
- freeze-record SHA: `6d954fd311031939acd3047fb7a456a26bc0cd88`;
- freeze is exactly one descendant commit;
- the sole freeze delta is `docs/experiments/gate3-cross-audit/CHALLENGER_B_FREEZE.md`;
- no implementation/test/finding file changed during freeze.

The implementation candidate is a narrow package under:

- `src/gate3_challenger_b/`
- `tests/gate3_challenger_b/`

with targeted source modules for measurement, B2 discrimination, M-8 constraints, receipt binding, and run-manifest persistence. This is consistent with the Challenger-B role and does not pretend to materialize canonical `src/gate3`.

## 3. Executive finding

Candidate B succeeds at its central strategic purpose: it demonstrates, independently of a full Gate-3 implementation, that the highest-risk residuals can be attacked with **remeasurement and fail-closed authority boundaries rather than renamed caller-authored fields**.

Its strongest contribution is the B2 path:

1. open the named control/fixture bytes;
2. derive timing and VFR classification from those bytes;
3. reject absent paths;
4. reject wrong bytes under expected classifications;
5. reject tampered reported classifications and digests;
6. require a real discriminating fixture where enumerated-PTS lookup defeats naive `seconds × nominal FPS` inference;
7. fail closed on `ctts`, edit-list origin mapping, and ambiguous multiple timing-bearing tracks rather than silently calling decode timing presentation PTS.

The M-8 validator also directly covers the six reproduced constrained-field failures without adding an early schema dependency, and the receipt helper adds useful source-digest/subject/stream checks.

Candidate B is nevertheless **not copy-paste-ready canonical code**. Three material gaps must be repaired or resolved during integration:

- its B2 verifier does not bind every reported timing-derivation field to the remeasurement even though the certified repair says reported evidence must agree with measured evidence;
- its receipt helper does not validate/cross-bind the complete frozen verifier-attestation representation;
- the mandatory invented-digest attack is tested at the verifier helper, not through the production-caller-shaped canonical receipt path required by the certified B2 repair packet.

These gaps do not erase the independent value of the targeted challenger, and none requires reopening T1–T11. They mean the correct disposition is **`ACCEPT_FOR_COMPARISON`**, with selective reuse and integration hardening rather than wholesale adoption.

## 4. Finding summary

| ID | Severity | Evidence state | Contribution status | Finding |
| --- | --- | --- | --- | --- |
| B-MAJ-1 | MAJOR | `STATIC_VERIFIED` + `AUTHORITY_MATCHED` | `REUSABLE_WITH_INTEGRATION` | B2 verification remeasures bytes and binds VFR/digest, but does not require all reported timing-derivation fields (`reference_period_ticks`, `classification_basis`, `stream_index`) to equal the remeasurement. |
| B-MAJ-2 | MAJOR | `STATIC_VERIFIED` + `AUTHORITY_MATCHED` | `REUSABLE_WITH_INTEGRATION` | Receipt binding does not validate or cross-bind the complete frozen verifier-attestation identity/provenance shape; entry-point identity is split between top-level report fields and a weaker embedded attestation. |
| B-MAJ-3 | MAJOR | `STATIC_VERIFIED` + `AUTHORITY_MATCHED` | `REUSABLE_WITH_INTEGRATION` | The certified B2 mandatory invented-digest probe is not exercised through a production-caller-shaped canonical receipt path; Challenger B explicitly leaves canonical receipt CLI/integration out of scope. |
| B-MIN-1 | MINOR | `STATIC_VERIFIED` | `REUSABLE_WITH_INTEGRATION` | Run-manifest persistence test says digest matches persisted bytes but asserts only digest length; implementation hashes persisted bytes correctly, but the test does not independently recompute the expected digest. |
| B-MIN-2 | MINOR | `STATIC_VERIFIED` | `RUNTIME_DECISION_REQUIRED` | Narrow measurement defines `stream_index` as timing-bearing `trak` ordinal while `stream_count` is the count of timing-bearing tracks and does not identify media handler type; safe for the admitted synthetic challenge profile, not a general canonical stream-selector implementation. |

**Counts:** 0 BLOCKER, 3 MAJOR, 2 MINOR.

---

# 5. Six-Cycle audit

## Cycle 1 — Authority / state / traceability

**Result: PASS for targeted scope.**

The candidate is based on the correct authority SHA and is isolated in its own namespace. The freeze record is a clean documentation-only descendant. Candidate B retains `M1_CONTRACTED` and explicitly states that it is targeted comparative/adversarial evidence rather than a complete Gate-3 implementation.

No protected media, provider/cloud execution, production export, model download, or maturity promotion is claimed.

The candidate does not reopen T1–T11. Its narrow timing parser instead rejects cases whose presentation-time authority it cannot establish.

## Cycle 2 — Targeted implementation quality

**Result: PASS with integration qualifications.**

The five modules are narrowly separated:

- `measurement.py` — byte-opening narrow ISO-BMFF timing measurement and T7 classification;
- `discriminating.py` — B2 report + independent remeasurement;
- `ingress.py` — M-8 constrained-field validation;
- `receipt.py` — receipt-side identity binding helper;
- `runmanifest.py` — persistence/staging helper.

This decomposition is appropriate for a challenger because each seam can be selectively adopted or rejected later.

The most important implementation-quality decision is fail-closed unsupported timing. `ctts`, edit-list origin mapping, and multiple timing-bearing tracks are not approximated or silently relabelled as presentation PTS.

## Cycle 3 — Verification / adversarial evidence

**Result: STRONG targeted test design; target runtime remains NOT_OBSERVED.**

Candidate B records a Linux/Python 3.13.5 sandbox run with 23 tests passing. This is `CANDIDATE_REPORTED_EXECUTION`, not independently rerun Master evidence and not target-Mac certification. GitHub exposes no CI/status contexts for the implementation SHA.

The committed tests visibly include the important B2 defeat classes:

- honest chain;
- VFR-string-only tamper with real digests;
- expected classification over wrong bytes;
- invented digests;
- absent path;
- mandatory discriminator PASS;
- required-check tamper.

The timing tests also explicitly assert fail-closed behavior for:

- `ctts` composition offsets;
- edit-list origin mapping;
- multiple timing-bearing tracks;
- malformed/missing bytes.

The M-8 tests cover all six certified residual mutations and boolean endpoints.

The receipt tests cover stream mismatch, subject/digest mismatch, same verifier/producer entry point, `DISAGREE`, and independence false.

The principal test omission is the mandatory production-caller-shaped B2 attack; see B-MAJ-3.

## Cycle 4 — Architecture / integration consistency

**Result: PASS as challenger evidence; selective integration required.**

Candidate B respects the core architectural direction:

- semantic/provider timestamps are never promoted to exact edit cuts;
- source timing authority comes from named bytes;
- VFR classification is measured-span-primary and advisory;
- naive nominal-FPS frame inference is explicitly defeated rather than used;
- unsupported presentation-timing cases fail closed;
- no global canonical contract is altered;
- no production renderer or real editing path is introduced.

It does not provide a complete canonical integration surface. That is appropriate to the role but means every adopted helper requires integration tests against the selected `src/gate3` implementation.

## Cycle 5 — Repository / execution readiness

**Result: PASS for comparative evidence, not standalone deployment.**

The code is durable, frozen and read-backable. No binary media or transient runtime output was committed.

The package is not a standalone M2/M3 implementation and has no canonical runner wiring, receipt CLI, schema ownership, full Gate-3 suite or Mac/FFmpeg execution. Those are explicit non-claims, not hidden omissions.

The run-manifest helper is useful but must be integrated with the canonical run-manifest builder/schema and the actual staging/commit operation. Returning a staging-set list is not itself proof that Git staged/committed those paths.

## Cycle 6 — Strategic reuse value / next frontier

**Result: HIGH comparative value.**

Candidate B adds independent evidence precisely where duplication was justified. It should enter A-vs-B comparison as a **source of targeted repairs/tests and fail-closed timing semantics**, not as an alternate whole-system base.

The most reusable assets are:

1. B2 named-byte remeasurement and exact attack tests;
2. measured discriminating-fixture logic;
3. fail-closed unsupported-timing probes;
4. M-8 constrained-field test battery/validator;
5. receipt stream/digest/subject cross-check ideas;
6. explicit run-manifest durability/staging helper.

---

# 6. Load-bearing target analysis

## 6.1 B2 named-byte remeasurement

**Old failure mode.** Caller-authored `vfr` values could be compared with expected constants while the actual bytes were never remeasured; expected classifications over wrong bytes could pass.

**Candidate B change.** `verify_discriminating_report()` requires both paths, opens both, remeasures both, derives VFR from the measured PTS sequence, compares reported VFR and digest to measured VFR and digest, and recomputes the discriminator.

**Authority match.** Directly aligned with the certified B2 repair packet and T7.

**Status:** `STANDALONE_VALIDATED_CONTRIBUTION` for the core VFR/digest decision; `REUSABLE_WITH_INTEGRATION` for the persisted report shape.

### B-MAJ-1 — not all reported measurement fields are bound

The report includes:

- `stream_index`;
- `reference_period_ticks`;
- `classification_basis`;
- `vfr`;
- `source_bytes_sha256`.

Verification binds only the decisive VFR and byte digest (plus recomputed discriminator). A caller can tamper `reference_period_ticks`, `classification_basis`, or `stream_index` while retaining the measured VFR/digest and still obtain `ok=True` if the required check results are PASS.

The certified repair language says the reported evidence must agree with measured evidence, and T7 requires the reference period derivation itself to be explicit/recorded. Therefore the eventual canonical verifier should compare every persisted field it represents as measured derivation, or persist only values taken directly from the remeasurement output.

This does not reopen the original B2 false-VFR channel because the decisive classification is independently remeasured. It is nevertheless a provenance/conformance defect in a supposedly verified persisted report.

## 6.2 Mandatory naive-FPS discriminator

Candidate B's `_naive_vs_lookup_discriminates()` searches measured PTS and inter-frame probes for a point where:

- naive `seconds × 25 fps` ordinal; and
- enumerated-PTS covering ordinal

differ.

The honest test fixture produces such a point. `fixture_is_discriminating` is mandatory and verified as PASS.

**Status:** `STANDALONE_VALIDATED_CONTRIBUTION` for the frozen synthetic challenge profile.

A canonical implementation should tie the nominal rate used by this diagnostic to the exact frozen fixture/profile rather than generalize the hard-coded 25 fps to arbitrary media.

## 6.3 Unsupported timing authority (`ctts`, edit list, multiple tracks)

Candidate B refuses:

- composition offsets (`ctts`);
- edit-list origin mapping;
- ambiguous multiple timing-bearing tracks.

This is architecturally safer than deriving a presentation claim from insufficient evidence and directly addresses the risk that decode/container-clock facts are mislabeled as PTS.

**Status:** `STANDALONE_VALIDATED_CONTRIBUTION` as a fail-closed policy; `RUNTIME_DECISION_REQUIRED` for future production/media coverage.

The selected canonical implementation may later support these cases, but only with deterministic presentation-PTS derivation and explicit stream selection. Until then, fail-closed is admissible.

## 6.4 M-8 constrained ingress fields

Candidate B enforces the exact certified residual class without requiring the later schema layer:

- integer start/end, excluding bool;
- list-of-string evidence refs;
- closed/non-null provider status;
- top-level config digest type;
- invocation-provenance object;
- closed `method_kind`;
- non-empty tool/derivation/config digest.

Its tests cover all six certified mutations and controlled error return rather than exception leakage.

**Status:** `REUSABLE_WITH_INTEGRATION`.

The helper is not the complete Gate-3 ingress disposition engine. Integration must preserve reject-before-downgrade, original-claim retention, observation-group rules, and later real-schema conformance. Candidate B does not claim otherwise.

## 6.5 Receipt/verifier/source/stream binding

Candidate B correctly adds several checks missing from the certified residual:

- verifier mandatory-check result;
- verifier entry point distinct from producer entry points;
- agreement `AGREE`;
- independence flag true;
- subject coverage;
- persisted measurement digest vs expected source digest;
- named-input digest presence;
- subject-specific observation;
- observation measured digest vs persisted measurement;
- observation measured `stream_index` vs persisted measurement.

These checks are valuable and the stream mismatch probe directly targets M-6-res.

**Status:** `REUSABLE_WITH_INTEGRATION`.

### B-MAJ-2 — complete verifier attestation is not validated/cross-bound

The frozen verifier representation requires, among other things:

- verifier entry-point identity;
- verifier attempt identity;
- producing-path identity;
- exact named inputs;
- method and configuration digest;
- observed result;
- agreement;
- independence;
- tool/runtime identity;
- explicit `NOT_OBSERVED` coverage.

Candidate B stores verifier/producer entry-point identities at the **top-level verifier report**, while its embedded attestation test object omits the canonical identity/provenance fields. `bind_receipt_evidence()` does not require that embedded attestation entry-point identity matches the top-level identity, nor does it require method/configuration/runtime/NOT_OBSERVED coverage.

Therefore the helper should not be adopted as the complete canonical verifier-attestation validator. The valuable digest/stream/subject checks should be merged into a consumer that first validates the exact frozen attestation representation and cross-checks any duplicated report-level identity fields.

This is a structural provenance gap, not an allegation of cryptographic forgery; the approved design itself disclaims cryptographic non-forgeability and relies on distinct structural entry points.

## 6.6 Production-caller B2 probe

### B-MAJ-3 — mandatory certified probe remains integration-pending

The certified B2 repair requires an invented-digest attack **with the production caller shape**, specifically to ensure the real receipt path passes named control and fixture bytes into the verifier.

Candidate B tests invented digests directly against `verify_discriminating_report()` and explicitly does not implement the canonical receipt CLI. This is appropriate to a targeted challenger, but it means the mandatory integration probe is still absent.

Before any combined candidate can claim B2 closure, the canonical receipt path must be tested end-to-end with:

1. real control/fixture paths;
2. a forged report/digest attempt;
3. the production receipt/verifier wiring;
4. expected fail-closed result.

## 6.7 Run-manifest durability

`persist_run_manifest()` atomically writes sorted JSON and returns the SHA-256 of the actual persisted bytes. `durable_artifact_paths()` makes the manifest explicit in the staging set.

**Status:** `REUSABLE_WITH_INTEGRATION`.

### B-MIN-1 — digest test is weaker than its name

The test named `test_manifest_is_persisted_and_digest_matches_bytes` verifies file existence/JSON equality and checks that the returned digest has length 64, but does not independently recompute SHA-256 over the persisted bytes and compare values.

The implementation statically does compute the correct digest, so this is a test-strength issue rather than an implementation blocker. Canonical integration should add an independent digest equality assertion and actual Git staging/commit verification.

## 6.8 Narrow stream-selection semantics

### B-MIN-2 — synthetic stream index is not a general stream-selector contract

`measure_iso_bmff_timing()` records `stream_index` as the `trak` ordinal while `stream_count` is the number of timing-bearing tracks. It also does not parse handler type to establish that the one admitted timing-bearing track is the intended video stream.

Candidate B explicitly limits this parser to the narrow synthetic challenge profile and rejects multiple timing-bearing tracks, so this does not invalidate the challenger. It means the parser itself should not be promoted to a general production/source parser without an explicit selected-stream identity model.

---

# 7. Reusable contribution inventory

| Contribution | Audit classification | Conditions |
| --- | --- | --- |
| Named-byte B2 remeasurement core | `STANDALONE_VALIDATED_CONTRIBUTION` | Preserve exact path-required/fail-closed semantics. |
| Exact wrong-bytes / VFR-string / invented-digest tests | `REUSABLE_WITH_INTEGRATION` | Add production-caller-shaped probe. |
| Mandatory fixture discriminator | `STANDALONE_VALIDATED_CONTRIBUTION` | Keep fixture/profile nominal-rate binding explicit. |
| Fail-closed `ctts` / edit-list / multi-track behavior | `STANDALONE_VALIDATED_CONTRIBUTION` | Retain until canonical code can deterministically support those cases. |
| M-8 constrained-field validator/tests | `REUSABLE_WITH_INTEGRATION` | Integrate with full ingress disposition + schema-conformance layer. |
| Receipt digest/subject/stream checks | `REUSABLE_WITH_INTEGRATION` | First validate/cross-bind complete verifier attestation. |
| Entry-point distinctness idea | `REUSABLE_WITH_INTEGRATION` | Identity must come from/cross-match the frozen verifier-attestation representation. |
| Run-manifest persistence/staging helper | `REUSABLE_WITH_INTEGRATION` | Couple to canonical manifest schema, runner and actual Git durability operation. |
| General production ISO-BMFF parser | `NOT_SUPPORTED` | Candidate B explicitly supplies only a narrow synthetic parser. |
| Mac/FFmpeg behavior | `RUNTIME_DECISION_REQUIRED` | Target runtime replay required. |

# 8. Runtime / integration frontier

The following remain `NOT_OBSERVED` / `RUNTIME_REVALIDATION_REQUIRED`:

- macOS target execution;
- Python 3.14.7 target behavior;
- FFmpeg/ffprobe 9.0.1 comparison;
- exact canonical synthetic fixture compatibility;
- integration into selected canonical `src/gate3`;
- full canonical test suite;
- canonical receipt CLI and production-caller B2 attack;
- canonical run-manifest schema + actual staging/commit chain;
- end-to-end synthetic M3 run;
- protected/real media, provider/model behavior and production editing/QC.

No CI/status context is present for the frozen Candidate B implementation SHA.

# 9. Unsupported claims / contradictions

No load-bearing contradiction with T1–T11 was found.

Candidate B's documentation is appropriately explicit that:

- it is not a full Gate-3 implementation;
- canonical integration is not proven;
- target Mac/FFmpeg is not observed;
- production editing/export is not authorized;
- maturity stays `M1_CONTRACTED`.

The main overstatement is narrow: describing the B2 matrix as fully closed can be misleading until the certified production-caller-shaped invented-digest probe is run and until the persisted reported derivation fields are fully bound to remeasurement.

# 10. Final disposition

## `ACCEPT_FOR_COMPARISON`

Candidate B satisfies its authorized purpose as a fresh targeted challenger. It contributes independently useful code and attack tests at the exact high-risk seams for which a second implementation was justified.

This disposition means:

- **accept Candidate B into the A-vs-B comparison/reconciliation evidence set;**
- **do not treat Candidate B as a standalone Gate-3 implementation;**
- **do not wholesale merge its namespace;**
- selectively evaluate its B2, fail-closed timing, M-8, receipt-binding and run-manifest ideas;
- repair the three major integration gaps before any combined candidate can rely on those seams for M3 evidence.

Gate-3 authoritative maturity remains exactly:

`M1_CONTRACTED`

## 11. Sealed-audit confirmation

During this B-only audit:

- no Cold Auditor report was inspected;
- no Cold Auditor conclusion was used;
- no A-vs-B comparison was performed;
- Candidate B was judged against governing authority and its own targeted role;
- no candidate code was modified;
- no maturity promotion was performed.
