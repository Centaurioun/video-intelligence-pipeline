# Issue 13 fresh recertification — lane C

- RUN: `run-20260912-issue13-residual`
- LANE: `recert-c`
- CERTIFICATION_BASE_SHA: `ce42cdc8e9137963e8941b4fed0c0a5accfacbd7`
- EFFECTIVE_MODEL: `gpt-5.6-luna`, reasoning `medium`
- WRITE_MODE: `REVIEW_ONLY` (this memo only)

## Scope and disposition

Fresh review of candidate `ce42cdc8e9137963e8941b4fed0c0a5accfacbd7` for
fail-closed policy/security, no-egress behavior, source preservation,
prohibited artifacts/secrets, and host-availability handling. No implementation
files were changed. **PASS** for this lane.

## Evidence

- Full Gate-0 suite: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest -q` — **168 passed**.
- Semantic closure and preflight/security regression selection: same interpreter with `tests/gate0/integration/test_verifier_semantic_closure.py tests/gate0/integration/test_preflight_egress.py tests/gate0/unit/test_config.py` — **28 passed**.
- Approved candidate fixture verification: `scripts/verify-gate0.py --candidate-root tests/gate0/fixtures/semantic-closure --foreign-keys --manifest-closure --synthetic-only` — `synthetic_only=PASS`, `foreign_keys=PASS`, `manifest_closure=PASS`.
- Full requested Gate-0 verifier flags (config/digests/schemas, artifact count 13, repeatability/closure, synthetic-only, deny-network, secrets/redaction, prohibited-artifacts, no-provider) — all requested checks **PASS**.
- `git diff --check` — **PASS**. The candidate delta from the prior certification base contains no `external/`, input/media, model, vector, index, or runtime-artifact paths. Tracked-file high-confidence secret scan is empty; only `.env.example` is tracked among environment-file patterns.
- Launcher review confirms literal `/usr/bin/bwrap`, `--die-with-parent`, `--unshare-net`, `--clearenv`, read-only repository/input mounts, output-only writable mount, fixed `/usr/bin/python3.11`, and no fallback path. Egress tests assert DNS, proxy, provider, and loopback denial with zero transmitted bytes and no payload.
- Candidate semantic validator now requires the complete sandbox-attestation field set, true `clearenv`/`net_unshared`/child sentinel flags, and joins sentinel events to an attempt whose stage is exactly `preflight`. Positional launcher normalization and its regression mutation are present.
- Source-preservation behavior remains guarded by the failure/lifecycle tests; no source-media or external-resource mutation is present in the candidate delta.

## NOT_OBSERVED / non-blocking host facts

`/usr/bin/bwrap` and `/usr/bin/python3.11` are unavailable on this macOS
review host, so actual Linux sandbox execution is **NOT_OBSERVED**. The
implementation blocks with `SANDBOX_ATTESTATION` rather than falling back, as
required. No provider/cloud call or real archive/media execution was attempted.

The repository-wide `scripts/verify-workspace.sh` was also run. Its only
candidate-environment failures were expected for an isolated review worktree:
it requires the branch name `main`, external reference checkouts for the
reference-pack integrity check, and a local prototype `.env.local`; it does not
indicate a Gate-0 policy/security regression. The Gate-0 verifier and full
tests pass independently.

## Handoff

`PASS` — no blockers for this recertification lane. Candidate remains
`ce42cdc8e9137963e8941b4fed0c0a5accfacbd7`; no child or product-runtime
changes were made.
