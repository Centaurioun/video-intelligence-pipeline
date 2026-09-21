# Candidate Improvements and False-GREEN Audit

No product/test code was changed. Exact repository execution was unavailable, so a behavior-changing patch could not satisfy RED → GREEN TDD.

## Competing portable-verification strategies

### A — keep Homebrew-hardcoded generated-media tests
Strong direct Mac identity, but leaves otherwise portable generated-media logic Codex-only.

### B — inject explicit executable paths in test fixtures while preserving tool identity
Select absolute FFmpeg/ffprobe paths through a test fixture/environment contract; Mac still pins `/opt/homebrew/bin/*` and hashes the binaries. This expands portable comparison without allowing ambient PATH discovery.

**Recommended candidate:** B. It is a test-only portability improvement, not new production architecture. Not implemented here because exact-snapshot TDD execution was unavailable.

### C — generalized multi-platform tool abstraction
Maximum reuse but creates a new abstraction/interface surface without measured need. Rejected for this lane.

## False-GREEN / mock-seam findings

### FGS-1 — real-source probe subprocess is mocked in adversarial tests
`test_real_source_probe_boundaries.py` replaces `vip_fvs.real_source_probe.subprocess.run`. It proves argv/policy/refusal logic, not actual executable startup, real ffprobe JSON, OS timeout/errors, or tool/filesystem interaction.

Production is stronger: `probe_real_source()` requires an explicit executable path, uses `shell=False`, hashes source bytes before/after, and rechecks after artifact publication.

Candidate: add a generated-media integration test for `probe_real_source()` with an explicit hashed ffprobe executable; keep injected-runner tests.

### FGS-2 — verifier tests inject probe results
`test_real_preview_verifier_qc.py` can inject `source_probe_runner`. Appropriate for adversarial logic, but not real ffprobe proof. Retain it and pair it with a real-tool generated-media verifier path.

### FGS-3 — LocalPreview unit seams bypass real FFmpeg/temp-file semantics
Unit tests use injected runners. Current main also contains `test_local_preview_real_tools_generated.py`, which closes part of this gap with actual generated media and Homebrew tools. Residual: hardcoded Homebrew paths prevent Linux execution.

Candidate: Strategy B with mandatory absolute paths and binary digests.

### FGS-4 — receipt artifact digest is not blindly trusted
No false-GREEN found in the inspected receipt path. `test_manifest_artifact_digest_mismatch_fails_closed` writes artifact bytes, supplies a wrong digest and expects rejection; production surfaces also recompute bytes.

### FGS-5 — exact-interval media assertion is version-sensitive
Measured Linux comparison: FFmpeg 7.1.5 -> `duration_ts=1`; uploaded n9.0.2 -> `duration_ts=10`. Tool version/hash/build config must accompany every result. Do not weaken the expected duration merely to make the older binary green.

## False-RED / stale-verifier seam

`scripts/verify-workspace.sh` permits only `src/README.md` and `src/gate0/**`, while current main contains authorized `src/gate3/**` and `src/vip_fvs/**`. This would fail current main independent of product validity.

Candidate: reconcile the generic verifier against current authority in a separately testable change. Do not simply remove the guard.

## Candidate implementation status

- Code changes: none
- TDD cycle: not started; exact snapshot execution unavailable
- New architecture: none
- Mac closure: none
