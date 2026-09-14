# Gate 3 Cross-Audit — Cold Baseline Audit: Candidate B

**Audit role:** Fresh Independent Cold Code Auditor  
**Audit branch:** `audit/gate3-cold-code-auditor-v1`  
**Auditor branch head before this report:** `e4f99515e81b145e94ef56ca41f59714279737ed`  
**Authority base:** `50fa58344c77188cb240b77e49a7c974c6a5b2cc`  
**Candidate B implementation SHA:** `5a983d1487a879751b594fb59d53a317614d8092`  
**Candidate B freeze-record SHA:** `6d954fd311031939acd3047fb7a456a26bc0cd88`  
**Candidate B role:** `Fresh Targeted Challenger` — explicitly not a second full Gate-3 implementation  
**Gate-3 maturity:** `M1_CONTRACTED`  
**Audit status:** `SEALED_B_ONLY_BASELINE`

## 1. Independence and audit boundary

This report judges Candidate B only against its authorized Challenger-B role, governing Gate-3 authority, the approved design/implementation plan, and the pre-existing certified residual/repair packet available from the common authority base.

I did **not** inspect or use:

- Candidate A implementation;
- `experiment/gate3-builder-a-reuse-v1`;
- Builder A reports;
- the prior `COLD_AUDIT_A.md` as comparison evidence;
- `audit/gate3-master-auditor-v1`;
- any Master Auditor report or conclusion.

Candidate B is not penalized for not implementing Tasks 1–38. Absence of unrelated full-system machinery is treated as non-scope unless a Challenger-B patch itself depends on that machinery or claims to close the corresponding seam.

## 2. Freeze, ancestry, and scope verification

### 2.1 Verified ancestry

`STATIC_VERIFIED`:

1. Challenger B role-assignment commit `8bd703977fe3f0d96b7fd16f0d579eeadca7c2b0` has authority base `50fa58344c77188cb240b77e49a7c974c6a5b2cc` as its sole parent.
2. Candidate B implementation SHA `5a983d1487a879751b594fb59d53a317614d8092` is the direct child of the role-assignment commit.
3. Freeze-record SHA `6d954fd311031939acd3047fb7a456a26bc0cd88` is exactly one commit ahead of the implementation SHA.
4. The implementation-to-freeze diff adds exactly one file: `docs/experiments/gate3-cross-audit/CHALLENGER_B_FREEZE.md`.
5. The Challenger-B branch head is the freeze-record SHA, so no later challenger write is present on that branch.

The freeze relationship is therefore **verified**: the implementation bytes are frozen at `5a983d1487a879751b594fb59d53a317614d8092`, and the freeze record is a documentation-only child.

### 2.2 Verified targeted surface

Relative to the role-assignment setup, Candidate B adds a narrow challenger namespace and tests/docs only:

- `src/gate3_challenger_b/measurement.py`
- `src/gate3_challenger_b/discriminating.py`
- `src/gate3_challenger_b/ingress.py`
- `src/gate3_challenger_b/receipt.py`
- `src/gate3_challenger_b/runmanifest.py`
- targeted tests under `tests/gate3_challenger_b/`
- challenger scope/findings documents.

No canonical contract, other Gate, protected-media, provider/model, or production-render surface is introduced.

## 3. Evidence-state vocabulary used in this report

- **`STATIC_VERIFIED`** — established from exact Candidate B source/test/freeze bytes at the frozen SHA.
- **`AUTHORITY_MATCHED`** — directly consistent with the approved design / common certified repair packet.
- **`AUDITOR_EXECUTED_PROBE`** — a minimal logic probe was independently executed by this auditor from the exact fetched function body. This is not a target-Mac certification run.
- **`CANDIDATE_REPORTED_EXECUTION`** — execution claimed in Challenger-B durable docs but not independently reproduced by this auditor.
- **`NOT_OBSERVED`** — no acceptable observation is available.
- **`RUNTIME_REVALIDATION_REQUIRED`** — must be replayed on the authorized target environment / integrated exact candidate before operational reliance.

Candidate B reports a Linux x86_64 / Python 3.13.5 run with 23 tests passing and compile success. The frozen implementation SHA has no GitHub status contexts and no workflow runs visible through the repository connection. I therefore preserve the 23/23 statement as **`CANDIDATE_REPORTED_EXECUTION`**, not independently certified exact-SHA runtime evidence.

This auditor independently executed two minimal logic probes on Linux x86_64 / Python 3.13.5 using the exact fetched function bodies: the M-8 unhashable-enum exception and the receipt identity-channel false GREEN described below. Those probes are `AUDITOR_EXECUTED_PROBE`, not Mac/Python-3.14.7/FFmpeg evidence.

## 4. Executive disposition

**Disposition: `NEEDS_TARGETED_REPAIR`**

Candidate B has substantial strategic value as an independent targeted challenger. Its byte-remeasure-first B2 implementation, measured-span-primary T7 logic, mandatory naive-FPS-vs-enumerated-PTS discriminator, absent-path failure, and fail-closed `ctts` / edit-list / ambiguous-multitrack behavior are technically meaningful and authority-aligned. Its receipt stream/digest/subject cross-checks and atomic manifest-persistence primitive are also useful contributions when integrated under stronger canonical validation.

However, Candidate B is not safe to adopt unchanged. One load-bearing verifier-independence false-GREEN channel remains in the receipt helper, the M-8 validator still raises `TypeError` for a class of malformed constrained fields despite claiming deterministic rejection, and the asserted "exact" B2 wrong-bytes adversarial test does not isolate the historically certified failure mode.

These are concentrated targeted defects, not reasons to discard the challenger architecture or its useful attacks.

| Severity | Count |
| --- | ---: |
| BLOCKER | 1 |
| MAJOR | 2 |
| MINOR | 4 |

## 5. Blocker

### B-01 — Verifier independence is checked through an unbound report-level authority channel

**Evidence:** `STATIC_VERIFIED` + `AUTHORITY_MATCHED` + `AUDITOR_EXECUTED_PROBE`.

The approved design freezes `verifier_entry_point_id` inside the **verifier attestation** and requires that verifier path to differ from the producing assertion path. The attestation is the object that supplies independent evidence.

Candidate B's `bind_receipt_evidence()` instead checks:

- `verifier_report["verifier_entry_point_id"]`; and
- `verifier_report["producing_entry_point_ids"]`

at the report top level, while the nested `attestation` is only checked for `agreement`, `independent_of_producer`, subject coverage, named inputs, and observations. The function does **not** require the attestation to carry its frozen provenance identity fields, does not require report-level identity to equal attestation-level identity, and even accepts an empty producer-entry list as structurally distinct.

A minimal auditor probe using the exact function body demonstrated the false GREEN: the report top level claimed a distinct verifier path, while the nested attestation explicitly named the **same** verifier and producer entry point; `bind_receipt_evidence()` still returned `(True, [])`. A nested attestation omitting the frozen identity fields entirely can also satisfy the current happy-path test shape.

This recreates the class of authority-channel defect the challenger was intended to eliminate: `independent_of_producer=true` is no longer sufficient by itself, but caller-authored report-level identity strings can substitute for attestation-bound provenance.

**Why this is load-bearing:** Candidate B explicitly claims receipt/verifier entry-point binding as a targeted closure. Used as a claimability predicate without prior canonical attestation validation, the helper can accept evidence whose attestation does not establish the required distinct verifier path.

**Safe-forward condition:** treat Candidate B's digest/subject/stream comparisons as supplementary checks only until the canonical integration validates the frozen verifier-attestation representation and binds the verifier/producer identity used for independence to that attestation itself.

## 6. Major findings

### M-01 — M-8 constrained-field validation still has deterministic-error gaps

**Evidence:** `STATIC_VERIFIED` + `AUTHORITY_MATCHED` + `AUDITOR_EXECUTED_PROBE`.

Candidate B correctly rejects the six specifically reproduced M-8 mutations in its test matrix and also correctly rejects boolean endpoints. The implementation nevertheless performs set-membership tests before establishing that enum-like values are hashable/scalar:

- `provider_status not in PROVIDER_STATUSES`
- `method_kind not in METHOD_KINDS`

A list or dictionary value for either field raises Python `TypeError: unhashable type` instead of returning deterministic validation errors. The auditor independently reproduced all four cases (list/dict `provider_status`; list/dict `method_kind`) on Python 3.13.5.

This contradicts the module's own contract (`malformed fields never raise TypeError`) and the Challenger-B claim that malformed constrained fields fail deterministically. The certified M-8 lesson was to close the **class** of constrained-field failures rather than only the previously enumerated examples.

**Reuse impact:** the validator/test battery remains useful, but it is not safe to adopt wholesale as the complete M-8 constrained-field closure until malformed enum values are type-guarded and adversarially covered.

### M-02 — The claimed exact B2 wrong-bytes test does not isolate the certified old failure mode

**Evidence:** `STATIC_VERIFIED` + `AUTHORITY_MATCHED`.

The B2 repair packet requires an exact defeating attack: the verifier must reject a report that asserts the **expected** classifications over **wrong bytes while using the real digests of those wrong bytes**. That probe matters because the old defective verifier could reject stale or invented digests yet still trust caller-authored expected `vfr` strings when the digests themselves were genuine.

Candidate B's `test_expected_values_over_wrong_bytes_fail()` builds a report over the honest control+VFR fixture, then verifies it with `control, control`. The report's fixture digest is therefore still the original VFR-fixture digest, not the real digest of the wrong CFR bytes. A verifier that merely checked byte digests but still trusted the caller's VFR classification would reject this test for the **digest mismatch** and could remain vulnerable to the historical authority bug.

The implementation itself is stronger than this test: `verify_discriminating_report()` independently remeasures the fixture and unconditionally rejects when the measured fixture is not VFR. Therefore the static code appears to close the old attack. The defect is adversarial proof quality: the committed test suite does not actually falsify the prior bad implementation in the exact required way despite claiming that it does.

**Reuse impact:** retain the verifier-side remeasurement implementation, but do not treat the current wrong-bytes test as sufficient certified proof of B2 closure.

## 7. Minor findings

### m-01 — Verified discriminating reports can remain internally inconsistent on non-VFR metadata

**Evidence:** `STATIC_VERIFIED`.

`verify_discriminating_report()` compares reported vs remeasured VFR classifications and source digests, but it does not compare the report's `stream_index`, `reference_period_ticks`, or `classification_basis` against the remeasurement. It returns the remeasured values separately, which is the safer surface, but a consumer that later treats the original verified report as authoritative for those fields can consume internally inconsistent evidence.

This does not defeat the core B2 classification check, but canonical integration should use/bind the remeasured identity fields rather than treating successful report verification as blanket validation of every reported field.

### m-02 — Run-manifest persistence test does not actually verify the returned digest

**Evidence:** `STATIC_VERIFIED`.

`persist_run_manifest()` statically computes SHA-256 from the persisted target bytes, which is directionally correct. However, `test_manifest_is_persisted_and_digest_matches_bytes()` only asserts that the returned digest length is 64; it never independently recomputes SHA-256 and compares values. The test name therefore overstates what the test proves.

The test also persists a deliberately minimal object (`{"run_id": "r1", "status": "PASS"}`), not a canonical run-manifest shape. That is acceptable for testing persistence mechanics, but it is not evidence of canonical run-manifest validity.

### m-03 — Narrow measurement support is not selected-video-stream authority

**Evidence:** `STATIC_VERIFIED`; operational significance `RUNTIME_REVALIDATION_REQUIRED`.

The narrow parser intentionally rejects `ctts`, edit-list origin mapping, and multiple timing-bearing tracks, which is a strong fail-closed property. But it does not inspect handler type or otherwise establish that the single timing-bearing `trak` is the intended video stream. With exactly one timing-bearing non-video track, it can still produce `pts_ticks`, `stream_index`, and a frame-style discriminator.

This is acceptable for the deliberately narrow synthetic challenge profile, but the helper must not be promoted directly into generic video-stream authority. Canonical integration still needs selected-stream/video identity binding or an explicit unsupported-case boundary.

### m-04 — Malformed report/measurement object types rely on an upstream shape guard

**Evidence:** `STATIC_VERIFIED`.

The receipt and discriminating helpers assume mapping-shaped inputs and can raise attribute/type errors when persisted evidence is not a dictionary-shaped record. In a canonical integration this can be safely handled by a loader/schema-validation boundary, but Candidate B itself is not a complete fail-closed persisted-evidence consumer.

This is an integration contract issue rather than a reason to reject the targeted contribution.

## 8. Targeted-repair coverage and strength

| Challenger target | Cold-audit result | Evidence state | Strength / remaining issue |
| --- | --- | --- | --- |
| B2 verifier-side remeasurement from named bytes | **CLOSES core authority channel statically** | `STATIC_VERIFIED`, `AUTHORITY_MATCHED` | Matches repair requirement: both paths are reopened and reclassified; caller VFR strings are non-decisive. |
| Measured-span-primary T7 | **Correct for supported narrow profile** | `STATIC_VERIFIED`, `AUTHORITY_MATCHED` | Uses exact `Fraction`, measured span primary, one-tick conformity; does not promote metadata rate. |
| Mandatory naive `seconds × nominal FPS` vs enumerated-PTS discriminator | **Implemented and mandatory** | `STATIC_VERIFIED`, `AUTHORITY_MATCHED` | Useful reusable attack; hard-coded 25-fps comparator is appropriate only for the declared challenge fixture/profile. |
| Absent measurement paths | **Fail closed** | `STATIC_VERIFIED`, `AUTHORITY_MATCHED` | Exact requirement satisfied. |
| Wrong classifications / invented report digests | **Remeasurement defeats them** | `STATIC_VERIFIED` | Code is strong; exact wrong-bytes-with-real-wrong-digests committed test is missing. |
| Unsupported composition-offset / edit-list / ambiguous multitrack timing | **Fail closed** | `STATIC_VERIFIED`, `AUTHORITY_MATCHED` | Strong targeted contribution; does not claim unsupported presentation-PTS authority. |
| M-8 constrained ingress handling | **Partial** | `STATIC_VERIFIED`, `AUDITOR_EXECUTED_PROBE` | Six known mutations covered, but unhashable enum-shaped malformed values still raise. |
| Receipt source-digest/subject binding | **Useful additive checks** | `STATIC_VERIFIED` | Measurement digest, named input, subject and observation digest are cross-checked. Not a full attestation validator. |
| Measured `stream_index` binding | **Useful additive closure** | `STATIC_VERIFIED`, `AUTHORITY_MATCHED` | Observation `measured_stream_index` must match persisted measurement `stream_index`. |
| Verifier entry-point independence | **Not safely closed** | `STATIC_VERIFIED`, `AUTHORITY_MATCHED`, `AUDITOR_EXECUTED_PROBE` | BLOCKER: identity can be supplied by unbound report-level fields while attestation provenance contradicts/omits it. |
| Run-manifest persistence | **Reusable primitive** | `STATIC_VERIFIED` | Atomic file replacement + persisted-byte digest are useful. |
| Run-manifest staging residual M-B | **Not closed by Candidate B itself** | `STATIC_VERIFIED` | `durable_artifact_paths()` constructs a staging set, but canonical runner/git staging does not consume it here; explicitly an integration dependency. |
| Synthetic-only / maturity discipline | **Clean** | `STATIC_VERIFIED`, `AUTHORITY_MATCHED` | No protected media/provider/model/production claims; maturity remains `M1_CONTRACTED`. |

## 9. Adversarial-test adequacy

### Strong coverage

The committed tests meaningfully exercise:

- named-byte digest measurement;
- honest CFR control and VFR fixture classification;
- caller-tampered VFR strings;
- wrong input paths/bytes;
- invented report digests;
- absent path rejection;
- mandatory discriminator presence and tampering;
- `ctts` fail-closed behavior;
- edit-list fail-closed behavior;
- ambiguous multi-timing-track fail-closed behavior;
- six certified M-8 mutations plus bool endpoints;
- receipt stream mismatch;
- wrong subject/digest;
- report-level verifier/producer equality;
- `DISAGREE` / `independent_of_producer=false`;
- run-manifest file persistence and staging-set inclusion.

### False-GREEN / proof gaps

The suite does **not** adequately cover:

- the exact old B2 attack with **wrong bytes + their real digests + expected VFR strings**;
- attestation-level verifier/producer identity contradicting a clean report-level identity;
- empty producer-entry identity list;
- unhashable `provider_status` / `method_kind` values;
- report-vs-remeasurement `stream_index` / reference-period / basis mismatch;
- actual digest equality for `persist_run_manifest()`;
- canonical run-manifest schema/candidate/run binding;
- target Mac / Python 3.14.7 / FFmpeg 9.0.1 behavior.

## 10. Six-Cycle assessment

### Cycle 1 — Authority / state / traceability

**Result: PASS for challenger scope (`STATIC_VERIFIED`).**

The branch descends from the exact common authority base through a dedicated role-assignment commit. Candidate implementation and documentation-only freeze relationship are exact. The candidate stays in its own namespace, does not rewrite canonical authority, and preserves `M1_CONTRACTED`.

### Cycle 2 — Targeted implementation quality and correctness

**Result: MIXED / targeted repair required.**

The B2 byte-measurement/discriminator design is narrow and technically disciplined. Unsupported temporal cases fail closed. The M-8 and receipt helpers, however, each retain a load-bearing correctness gap inside the exact seams they claim to harden.

### Cycle 3 — Tests, verification, adversarial evidence, false-GREEN risk

**Result: MIXED.**

The test set is unusually adversarial for a small challenger and contains several valuable regression attacks. The exact B2 historical attack is not actually isolated by the committed wrong-bytes test. More importantly, verifier-attestation provenance spoofing and unhashable M-8 inputs are absent and reveal real defects.

The candidate-reported 23/23 Linux run is not independently upgraded. No GitHub status contexts or workflow runs are available for the frozen implementation SHA.

### Cycle 4 — Architecture and integration consistency

**Result: PASS on non-widening; FAIL on verifier-independence closure.**

T1–T11 are not reopened. T7 measured-span authority is respected. The parser refuses unsupported composition/origin ambiguity rather than fabricating presentation timing. The receipt helper's parallel report-level identity channel is inconsistent with the frozen attestation-centered verifier-independence contract and must not become the canonical independence gate unchanged.

### Cycle 5 — Repository and execution readiness

**Result: TARGETED CONTRIBUTION READY; CANONICAL INTEGRATION NOT READY.**

The code/tests/docs are compact and isolated. No binary media or unauthorized dependency is added. Manifest persistence mechanics are usable. Canonical runner/receipt/schema wiring, actual staging, exact candidate/run binding, selected video-stream handling, and target runtime replay remain dependencies.

### Cycle 6 — Strategic reuse value and remaining frontier

**Result: HIGH reuse value after bounded targeted repair.**

The challenger is worth carrying into comparison because it contributes independent attack logic that is not contingent on being a full Gate-3 implementation. The most valuable reusable pieces are the byte-remeasure-first B2 verifier semantics, discriminator, unsupported-timing fail-closed probes, stream/digest/subject cross-check ideas, and run-manifest persistence primitive. The verifier-independence helper and M-8 validator require repair before direct adoption.

## 11. Standalone capability vs reusable contribution

### Standalone capability

Candidate B is **not** and does not claim to be:

- a standalone Gate-3 implementation;
- an M2/M3 certification package;
- a canonical verifier/receipt/runner;
- a rendering/QC implementation;
- a protected/real-media workflow.

No negative finding is assigned merely for those absences.

### Targeted reusable contribution inventory

1. **B2 named-byte remeasurement pattern** — reusable and authority-matched.
2. **Measured-span-primary T7 classification for the supported synthetic profile** — reusable.
3. **Mandatory enumerated-PTS-vs-naive-FPS discriminator** — reusable challenge/test logic.
4. **Fail-closed `ctts` / edit-list / ambiguous-multitrack probes** — reusable negative tests and safe narrow behavior.
5. **M-8 test battery and scalar/type checks** — reusable after closing unhashable enum exceptions.
6. **Receipt subject/digest/observation/stream-index cross-checks** — reusable as additive checks, not as the sole verifier-attestation validator.
7. **Atomic run-manifest persistence + explicit durability-set helper** — reusable plumbing, with canonical staging still required.

## 12. Integration dependencies

A later combined/canonical candidate still must:

- integrate B2 remeasurement into the canonical verifier/receipt call chain with both named paths required;
- preserve the exact B2 attack with real wrong-byte digests in the canonical adversarial suite;
- close the M-8 unhashable-value exception class and then validate representative producer output at the schema-owning layer;
- validate the full frozen verifier-attestation shape and bind verifier/producer identity **inside that attestation** before Candidate B's receipt cross-checks can contribute to claimability;
- use the independently remeasured `stream_index` / identity, not unchecked report metadata;
- bind selected video-stream identity for any use broader than the narrow single-timing-track synthetic profile;
- integrate run-manifest persistence into the canonical runner, schema, exact candidate/run identity, and actual durable staging/commit path;
- replay canonical synthetic fixtures and the full suite under the authorized local resource lease;
- keep all real/protected-media/provider/model/production behavior outside scope unless separately authorized.

## 13. Runtime-dependent `NOT_OBSERVED` / `RUNTIME_REVALIDATION_REQUIRED`

The following remain `NOT_OBSERVED` or `RUNTIME_REVALIDATION_REQUIRED` for this Cold B-only audit:

- target macOS execution of exact Candidate B;
- Python 3.14.7 full targeted-suite execution;
- FFmpeg/ffprobe 9.0.1 comparison against canonical generated fixtures;
- end-to-end integration into canonical `src/gate3`;
- canonical 38-module suite behavior;
- canonical receipt CLI behavior;
- canonical run-manifest staging/commit behavior;
- actual M3 synthetic-media run;
- protected/archive-media behavior;
- provider/cloud/model behavior;
- production render/export/QC behavior.

The last four remain outside current authorization, not merely pending validation.

## 14. Unsupported claims / contradictions

1. **"Malformed fields never raise TypeError" is contradicted by the implementation** for unhashable `provider_status` / `method_kind` values.
2. **The committed "expected values over wrong bytes" test is not the exact certified B2 attack** because it leaves the report's fixture digest bound to the original fixture rather than to the wrong CFR bytes.
3. **Receipt verifier independence is overstated if `bind_receipt_evidence()` is treated as sufficient on its own.** The frozen identity belongs to the verifier attestation, but the helper accepts identity from unbound report-level fields.
4. Candidate-reported 23/23 sandbox results are **not** contradicted, but they are not independently verified exact-SHA certification evidence; no GitHub status/workflow evidence exists for the implementation SHA.
5. No unsupported maturity, protected-media, provider/model, or production claim was found.

## 15. Final disposition

`NEEDS_TARGETED_REPAIR`

**Counts:** 1 BLOCKER / 2 MAJOR / 4 MINOR.  
**Interpretation:** Candidate B remains valuable targeted comparative evidence and contains multiple reusable contributions; the disposition does **not** mean it failed for not being a full Gate-3 implementation. It means two claimed hardening seams are not safe to adopt unchanged and one exact adversarial-proof requirement remains incomplete.  
**Gate-3 maturity:** `M1_CONTRACTED` — unchanged.  
**Sealed-audit state after this report:** B-only baseline frozen; no A-vs-B comparison performed; no Master Auditor report read.
