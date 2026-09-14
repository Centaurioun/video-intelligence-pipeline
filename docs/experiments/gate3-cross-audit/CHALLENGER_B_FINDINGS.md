# Gate 3 Cross-Audit — Challenger B Findings

**Authority base:** `50fa58344c77188cb240b77e49a7c974c6a5b2cc`  
**Candidate role:** targeted independent challenge only  
**Maturity:** `M1_CONTRACTED` — unchanged

## Executive finding

The residuals share one root pattern: **caller-authored values are being mistaken for independently established authority**. Renaming a parameter or moving a verdict into a report does not cure that defect. The independent challenger therefore makes the verifier/receipt reopen the named bytes and re-bind identity at the points where a technical claim is consumed.

The Challenger B alternative is deliberately partial. It increases adversarial evidence on the load-bearing seams without recreating the full Gate-3 implementation.

## F1 — B2: discriminating-VFR verification must remeasure named bytes

**Problem / root cause.** A verifier that compares caller-authored `vfr` strings to expected constants can accept the expected answer over the wrong bytes. A digest field inside the same caller-authored report is not enough unless the verifier opens the path and derives that digest/classification itself.

**Governing requirement.** `G3-DESIGN-v1` T7 makes measured presentation-timestamp deltas primary and forbids metadata-rate authority; §11 requires independent re-derivation from named inputs through a distinct verifier path. The frozen B2 repair packet requires verifier-side remeasurement, absent-path fail-closed behavior, measured contrast, reported==measured, and a mandatory discriminating-fixture proof.

**Proposed implementation.** `measurement.py` opens the named bytes, parses the narrow synthetic ISO-BMFF `mdhd`/`stts` profile, computes the source-byte SHA-256, enumerates timestamps, and applies the exact measured-span-primary one-tick T7 rule. `discriminating.py` reopens **both** paths during verification and compares the report against the newly measured result. The report's values never decide the measured classification.

The parser intentionally fails closed for unsupported temporal authority: `ctts` composition offsets, edit-list origin mapping, and multiple timing-bearing tracks without an explicit selector. This avoids relabelling decode-time/container-clock facts as presentation PTS.

**Adversarial tests that defeat a bad implementation.** The test suite requires all of the following:

- tamper only the control/fixture VFR strings while leaving the real digests untouched → reject;
- assert the expected VFR values while verifying against the wrong bytes → reject;
- invent both report digests → reject;
- omit either measurement path → reject;
- tamper any mandatory report check → reject;
- honest control + discriminating fixture → verify;
- the mandatory `fixture_is_discriminating` check is present and PASS;
- a `ctts` stream, an edit-list stream, or an ambiguous multi-track stream → fail closed rather than overclaim presentation PTS.

**Evidence that would falsify this solution.** Any report over wrong/tampered bytes becoming verified; any absent path becoming verified; any fixture that passes `fixture_is_discriminating` without a measured point where enumerated-PTS lookup and `seconds × nominal FPS` disagree; or a valid supported synthetic container whose measured timing differs from an independent local parser/ffprobe measurement.

**Mac/FFmpeg runtime required?** The pure-byte logic and synthetic unit probes were observed in Linux/Python 3.13.5. Equivalence against the selected canonical synthetic fixtures and ffprobe/FFmpeg on the target Mac remains **`RUNTIME_REVALIDATION_REQUIRED`**.

## F2 — M-8: constrained ingress fields must fail deterministically

**Problem / root cause.** Filtering unknown top-level fields is insufficient when admitted fields themselves carry types or closed vocabularies. The six certified mutations demonstrate that adjacent A.1 constraints can leak through, and malformed `config_digest` can become an exception rather than a controlled disposition.

**Governing requirement.** The approved ingress design is reject-before-downgrade and preserves malformed-input failures explicitly. The certified residual packet requires dependency-safe Task-15-time enforcement for `invocation_provenance`, integer endpoints, string evidence refs, non-null/closed provider status, and string config digest, with later schema conformance at the schema-owning layer.

**Proposed implementation.** `ingress.validate_m8_constraints` is an explicit, schema-independent constrained-field validator. It rejects booleans as integers, enforces list-of-string references, validates provider status, validates top-level config digest type, and validates the invocation-provenance object including closed `method_kind` plus non-empty `tool`/`derivation`/`config_digest`.

**Adversarial tests that defeat a bad implementation.** Honest baseline must pass; all six reproduced mutations must return deterministic errors and must never raise:

- `method_kind='bogus'`;
- `provider_status=None`;
- `invocation_provenance={}`;
- `evidence_assertion_refs=[1,2]`;
- string `start`/`end`;
- `config_digest=123`.

A boolean endpoint is also rejected even though Python's `bool` is an `int` subclass.

**Evidence that would falsify this solution.** Any one of those malformed fields yields no error; an honest baseline is rejected; or the validator raises instead of returning deterministic errors.

**Mac/FFmpeg runtime required?** No FFmpeg dependency. Python 3.14.7 target-runtime replay remains **`RUNTIME_REVALIDATION_REQUIRED`**; schema-level A.1 conformance belongs to the later schema-owning integration layer and is not claimed here.

## F3 — Receipt/verifier binding must cross-check entry point, subject, bytes, and stream

**Problem / root cause.** A receipt can become claimable while consuming evidence whose source digest or `stream_index` is not the one independently measured. Likewise, `independent_of_producer=true` is still a self-assertion unless the consuming path checks verifier/producer entry-point identity.

**Governing requirement.** `G3-DESIGN-v1` §11 requires a distinct verifier entry point, named inputs, `agreement=AGREE`, and independent re-derivation. The canonical interval contract includes `stream_index`. The certified M-6 residual specifically requires receipt-side measurement-stream cross-checking.

**Proposed implementation.** `receipt.bind_receipt_evidence` requires:

- the verifier's mandatory checks to be PASS;
- well-formed and distinct verifier/producer entry-point identities;
- attestation `agreement=AGREE` and `independent_of_producer=true`;
- the requested subject to be attested and have an observation;
- measurement digest == expected source digest;
- the source digest to occur in the attestation's named inputs;
- observation measured digest == persisted measurement digest; and
- observation `measured_stream_index` == persisted measurement `stream_index`.

**Adversarial tests that defeat a bad implementation.** Stream 7 measurement paired with an attestation observation for stream 0 → reject; verifier entry point renamed to exactly the producer entry point while leaving the independence flag true → reject; wrong subject/digest → reject; `DISAGREE` or independence false → reject; honest binding → pass.

**Evidence that would falsify this solution.** Any receipt passes when those identities disagree, or an honest fully bound receipt is rejected under the declared shape.

**Mac/FFmpeg runtime required?** The structural checks do not require FFmpeg. The persisted measurement and attestation they consume must later be produced and replayed on the target Mac; that chain is **`RUNTIME_REVALIDATION_REQUIRED`**.

## F4 — Run manifest must be durable evidence, not merely written transiently

**Problem / root cause.** A runner can write `docs/gate3/run-manifest.json` but omit it from the commit/staging set, leaving the evidence unavailable at the candidate SHA.

**Governing requirement.** Canonical contracts §6 define the run manifest as durable provenance. The Gate-3 design §18 keeps manifests/receipts as durable repository evidence. The certified M-B residual identifies missing run-manifest staging.

**Proposed implementation.** `persist_run_manifest` writes deterministic sorted JSON atomically, fsyncs it, replaces the target, and returns the SHA-256 of the persisted bytes. `durable_artifact_paths` constructs an explicit deduplicated durability/staging set with the run manifest load-bearing and first.

**Adversarial test that defeats a bad implementation.** The persisted file must exist and parse to the input object; its returned digest must be 64 hex characters; the durability set must contain `docs/gate3/run-manifest.json` even when the caller supplies only other evidence paths.

**Evidence that would falsify this solution.** A successful run whose durable-artifact set omits the manifest, or a digest that does not match the persisted bytes.

**Mac/FFmpeg runtime required?** No. Actual canonical runner/staging integration is **not implemented by this challenger** and remains an integration requirement; this helper only makes the required staging set explicit.

## F5 — Integration notes deliberately not duplicated as candidate code

These certified residuals remain mechanically actionable but a second implementation would add little independent evidence:

- **Task-6 block placement/label:** fix the plan/test placement mechanically in the canonical candidate.
- **`.gitignore` prerequisite (M-A):** canonical integration must create/verify the ignore rule before the Task-29 guard; Challenger B does not modify repository-wide ignore policy.
- **Section-2 drift:** the canonical receipt interface must declare and require both control/fixture container paths. Challenger B proves the behavior through its verifier API rather than creating a second canonical receipt CLI.
- **`DISPOSITIONS` drift:** canonical implementation should either implement the declared constant or remove the stale interface declaration; no second constant was created here merely for symmetry.

## Observed RED → GREEN record

TDD was used on every challenger behavior change.

Initial RED discovery run (before production modules existed): five test modules failed import with `ModuleNotFoundError` for the missing challenger production modules.

Additional focused REDs were observed before the corresponding fixes:

- `ctts` composition-offset fixture was initially accepted instead of failing closed;
- ambiguous multiple timing-bearing tracks were initially accepted;
- edit-list timing was initially accepted;
- a verifier report whose verifier entry point equalled the producer entry point was initially accepted;
- a mandatory report check changed to `FAIL` was initially ignored.

After minimal fixes, the final sandbox command was:

```text
PYTHONPATH=src python3 -m unittest discover -s tests/gate3_challenger_b -t . -v
```

Observed result: **23 tests passed, 0 failures/errors** on Linux x86_64 / Python 3.13.5.

This is **sandbox unit evidence only**. It is not Mac/FFmpeg runtime certification and is not Gate maturity evidence.

## Six-cycle self-review

### Cycle 1 — authority / state / traceability

**PASS (static).** Exact authority base and owned branch were verified. No Builder A or auditor artifact was inspected. No Gate promotion or protected-media authority is claimed.

### Cycle 2 — implementation quality

**PASS for targeted scope.** Modules have one narrow responsibility; caller-authored VFR authority was removed rather than renamed; malformed/unsupported timing cases fail closed; receipt identity checks are explicit. The package is deliberately partial and labelled as such.

### Cycle 3 — verification / adversarial evidence

**PASS in sandbox / target runtime NOT_OBSERVED.** Exact defeating B2 attacks, M-8 mutations, stream mismatch, verifier-entry-point spoof, absent paths, and honest chains are covered. Target macOS Python 3.14.7 and FFmpeg/ffprobe validation remain `RUNTIME_REVALIDATION_REQUIRED`.

### Cycle 4 — architecture / integration

**PASS for non-widening.** No T1–T11 decision is reopened. T7 is measured-span-primary. No semantic/provider timestamp is promoted to an edit boundary. Unsupported composition/origin/multi-stream timing is rejected rather than fabricated.

### Cycle 5 — repository / execution readiness

**PASS for candidate evidence.** Only source/tests/docs are proposed; no media, cache, model, provider artifact, or protected bytes are committed. Run-manifest durability is explicit. Canonical `src/gate3` integration, full suite, FFmpeg and receipt CLI remain outside this challenger candidate.

### Cycle 6 — strategic value vs duplication cost

**PASS.** The challenger contributes independent adversarial code exactly where a second implementation changes the evidence picture. It intentionally avoids the other Gate-3 tasks and mechanical repairs that Builder A/canonical integration can handle without a second competing implementation.

## Disposition

Candidate B is suitable as **targeted comparative evidence**, not as a standalone Gate-3 implementation. The strongest reusable elements are:

1. byte-remeasure-first B2 verifier semantics and exact attack matrix;
2. fail-closed handling of unsupported timing authority;
3. M-8 constrained-field validator/test battery;
4. receipt-side verifier/subject/digest/stream/entry-point binding; and
5. explicit run-manifest durability set.

Gate-3 authoritative maturity remains `M1_CONTRACTED`.
