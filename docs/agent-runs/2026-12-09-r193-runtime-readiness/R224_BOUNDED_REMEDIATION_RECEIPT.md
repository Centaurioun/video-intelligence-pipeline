# R224 Bounded Remediation Receipt

Task: `VIP07-R223-QUALIFICATION-PREDICATE-AND-EVIDENCE-CLOSURE`
Directive: `R223_CANDIDATE_REVIEWED / MATERIAL_FINDINGS_OPEN / ATTEMPT_007_EXECUTION_HELD_PENDING_BOUNDED_REMEDIATION`
Remediation base: `dae1366d628f9711204a3f33848c2210355043ef` (`3016e12ac62499f78ab6586354c2de38a5b6bdbf`)
Execution branch: `codex/vip07-r193-runtime-readiness-20261209`

## Changes and evidence

- The six required v2 negative probes now produce named fail-closed qualification predicates. Missing records, wrong boundaries, unexpected errors, acceptance, and wrong refusal codes fail their respective predicates. Legacy non-versioned receipts do not require the v2-only probe set.
- The historical P1.3 compatibility probe reuses the computed query vector under a narrowly scoped nonqualifying harness allowance; text and video encoder tripwires convert accidental encoding into a failed probe. The ordinary qualification policy remains unchanged.
- Query vectors are written as little-endian float32 files under the attempt work root, with shape, dtype, profile fingerprint, size, and SHA-256 recorded. The model-free regression reloads the saved VIDEO_WINDOW vector and reproduces the same hit identity and score without invoking the encoder.
- The evidence accumulator records completion immediately after each persistence and retrieval stage. An injected failure during VIDEO_WINDOW append confirms that completed POINT generation, temporal binding, hit identity, and query-vector evidence remain in the terminal failure receipt.
- Historical R221 bindings remain parseable for inspection. The common trusted pre-call validator rejects retired campaign identities before active execution; the loader and CLI continue to use that shared validator.
- Regression coverage retains the R222 POINT and VIDEO_WINDOW profile fingerprints and confirms historical v1 qualification receipt construction remains compatible.

## R225 narrow correction

The Architect's exact-successor review accepted the four core R224 source corrections and identified a remaining attribution defect: retrieval receipts used expected fixture temporal fields instead of the fields returned by `SearchHit` and `VideoWindowSearchHit`. The authorized successor correction now records returned rank, row identity, generation/revision/space/profile and source-native temporal fields, compares them with precommitted fixture identities, and preserves expected and observed values separately on mismatch. Focused regressions corrupt POINT `pts` and VIDEO_WINDOW `start_pts`; both are refused and the mismatch evidence remains in the failure receipt. The strict-policy historical-runtime regression now uses a true P1.3 profile, distinct from the preserved direct-modality-v2 R222 fingerprint fixture.

## Verification

- Pinned V2 interpreter and existing test-only site-packages: 79 tests passed across `test_eg2_qualification.py`, `test_eg2_runtime.py`, `test_eg2_candidate_identity.py`, and `test_eg2_runtime_persistence.py`.
- `git diff --check`: passed.
- Workspace verifier: passed at the remediation base with one external reference-pack integrity check `SKIPPED / NOT_OBSERVED`; development source authorization reported `DISABLED_BY_OWNER`.
- No model was loaded and no actual inference was performed during remediation or model-free verification. Attempt-006 remains terminal and unchanged. Attempt-007 has not been executed.

## Disposition

R224 findings F01–F04 are addressed in source and covered by the model-free regression suite. Exact successor review remains required before the R224 review gate can be marked closed. The attempt-007 conditional authorization remains unconsumed pending the remaining R223 release gates. This receipt does not qualify the model or authorize production or Gate promotion.
