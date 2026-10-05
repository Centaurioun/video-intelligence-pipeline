# H3-B05 T3 Exact Candidate Verification

- Task: `H3-B05-SOURCE-TRUST-LICENSE-T3-EXACT-CANDIDATE-VERIFICATION`
- Status: `NEEDS_REPAIR` (the requested `VERIFIED_PASS` is not supported)
- T1 base: `3e50d77f3bfebd4d212a5ab7015fa3e2744d9564` (`3ad7d88fe81e4fe7ade21c972f38c5c21224dd4b`)
- Historical T3: `67a0a405c436395f9d38e767479d8b8bce3044e2`
- Repaired T3 candidate: `1637b382ba7a05fa29fccd6566b46231a0aaef8d` (`1d2fcfe27889253a40364ac590c3ceaa8d8de030`)
- Verification branch: `verification/h3-b05-trust-license-t3-exact-20261005`

## Git identity and delta

The supplied candidate SHA and tree match. T1 and historical T3 are both ancestors. Each range (`T1..candidate` and `old-T3..candidate`) contains exactly:

- `docs/agent-runs/run-20261005-h3-b05-trust-license-implementation/license-disposition.schema.json`
- `docs/agent-runs/run-20261005-h3-b05-trust-license-implementation/license-disposition-record.json`

## Interface findings

The owner-disposition schema has all seven T1 fields and all five statuses. Its approved conditional requires nonempty owner decision, owner ID, authority evidence, a lowercase 64-hex identity hash, the exact local purpose, and a timestamp matching a trailing-`Z` pattern. The record exposes `candidate.candidate_identity_sha256`, `candidate.candidate_identity_status`, and `owner_disposition.candidate_identity_sha256`. Different observed hashes distinguish artifact-distinct candidates at the same model/revision; T4 has fields to compare directly with every gate identity.

The current record remains honest: candidate identity `NOT_OBSERVED` with null hash; owner status `PENDING`; decision ref, owner ID, authority evidence ref, timestamp, and owner candidate hash are null. There is no candidate approval, gate upgrade, `LICENSE_USE` PASS, or final 224 admission in this record.

### Important issue: required-notice fulfillment vocabulary

T1 requires notice fulfillment states `FULFILLED`, `UNFULFILLED`, and `NOT_APPLICABLE` (candidate-admission contract v2). T3 instead defines `required_notices.items[].fulfillment_status` using `$defs.evidenceStatus`, whose vocabulary is `OBSERVED`, `NOT_OBSERVED`, `NOT_APPLICABLE`, and `UNRESOLVED`. It therefore cannot represent the distinct, known state “applicable notice is unfulfilled.” The prose blocking rule says that state blocks, but the schema cannot carry the state for T4 to test/enforce. This is an Important T1/T3 interface incompatibility and blocks a pass. Product-file repair is outside this VERIFY_ONLY task.

## License semantics

Component-scoped entries and explicit per-path coverage are represented for model artifacts, repository/model-card metadata, tokenizer/runtime assets, conditional implementation code, runtime dependencies, and training data. `Apache-2.0` occurs only as an evidence identifier/declaration; `global_license_clearance` is fixed false. Unknown training-data status is visible with `unknown_alone_blocks: false`; known applicable prohibitions, governing-policy missing-evidence requirements, and applicable unfulfilled notices are stated as blockers. Implementation conditionality and runtime dependency scope remain explicit. Authority fields for download, production, deployment, redistribution, and protected media are fixed false. The contract states these are project evidence/disposition rather than legal advice; this record makes no legal conclusion.

## Validation

- `python3 -m json.tool` on both exact JSON files: PASS.
- Draft 2020-12 validator: NOT AVAILABLE in the checkout/runtime (`jsonschema` import failed; no pinned/installed validator located). None was installed, per task constraint.
- Task-local checks: the actual pending record shape, synthetic approved-state representability, missing approved hash refusal, distinct candidate hashes, missing owner authority refusal, non-`Z` timestamp refusal, broader purpose refusal, global-clearance refusal, and actual-not-approved condition passed the available stdlib interface checks. These checks do not substitute for full JSON Schema validation.
- `git diff --check` for both candidate ranges: PASS.
- Exact two-path audit for both ranges: PASS.
- High-confidence secret scan over the candidate's tracked index: no matches.
- No external evidence lookup, provider/model call, model execution, or model download was performed.

## T4 compatibility and disposition

1. Pending actual and synthetic complete approved dispositions are representable: yes, based on field/conditional inspection and task-local checks.
2. T4 can compare license identity directly with candidate and gate identities: yes, all interfaces expose the hash; T4 enforcement/tests have not been run because this is the exact T3 verification task.
3. T1 required state/field absent: no owner-disposition or candidate-identity field is absent; notice fulfillment vocabulary is incompatible as described above.
4. Actual record non-approved: yes.
5. Critical/Important issue: one Important issue, required-notice fulfillment vocabulary mismatch.

No product file was modified. No T4 work was started. Unlocks are withheld pending T3 repair and exact re-verification; after a passing T3 verification, T2/T3 exact interface integration remains contingent on T2 exact verification.
