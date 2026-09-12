# CERT-A — spec/interface/ordered-stage/semantic-closure certification

## Preflight tuple

- RUN: `run-20260912-issue13-residual`
- LANE: `cert-a`
- BASE_SHA / CERTIFICATION_BASE_SHA: `808794d549c28cb08e8cd1b127dd45bf97ce1f9c`
- GOAL_COMMIT: `93abfa3aa3fa035e556fd1654f032168bb9205d0`
- GOAL_BLOB: `4099164efb2ce5d56955079cccd714875fef16d2`
- PLAN_COMMIT: `43b88062056a9f4df3d7b12103e7c37b34ac219c`
- BASE_PLAN_BLOB: `7db42f3cad4cf48c8ae957641e3769f556d95021`
- AMENDMENT_BLOB: `0e8db8d78aaaa05f1843753ee893a42032c7a921`
- EFFECTIVE_MODEL: `gpt-5.6-luna`, reasoning `medium`

## Verification evidence

The exact approved goal and plan blobs resolve to the supplied SHA-1 object
IDs. The candidate contains exactly the 13 approved result filenames and the
run manifest contains 13 unique artifact envelopes covering every owner. The
positive semantic-closure integration tests pass, including dependency digest,
membership digest, tombstone, target-slot, representation, and four-protocol
sentinel mutation coverage:

```text
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/integration/test_verifier_semantic_closure.py -q
5 passed
```

The complete focused test selection passed (`87 passed`), the complete Gate-0
suite passed (`165 passed`), and the approved verifier command passed with
`artifact_count=13`, `foreign_keys=PASS`, and `manifest_closure=PASS`.

Stage-order inspection confirms one shared `STAGE_ORDER`/`STAGE_PREDECESSOR`
authority, legal predecessor success is required, terminal re-entry is blocked,
and `repeat` is handled only through a reported run rather than as a stage.

## Blocking findings

1. **Sentinel/preflight join is under-validated.**
   `src/gate0/contracts/validator.py` checks that the sentinel `attempt_id`
   exists in `run_manifest.attempts`, but does not require the joined attempt
   to have `stage == "preflight"` (or otherwise enforce the required preflight
   stage evidence). A mutation changing the fixture attempt stage from
   `preflight` to `inventory` still returns `foreign_keys=PASS`.

2. **Complete sandbox attestation is not semantically enforced.**
   The validator checks only `sandbox.child_network_sentinel == true`. It does
   not require/validate the complete attestation fields required by the closed
   run-manifest interface (including the two policy digests and process-boundary
   fields). A mutation deleting `sandbox.argv_digest` still returns
   `foreign_keys=PASS`. JSON Schema declares the field required, but the
   semantic candidate path itself does not validate the candidate against the
   schema, so the semantic closure can falsely pass these malformed candidates.

These are direct R3 semantic-closure requirements, not host-availability
issues. Actual `/usr/bin/bwrap` and `/usr/bin/python3.11` execution remains
`NOT_OBSERVED` and is not treated as a blocker.

## Disposition

`NEEDS_WORK`

The candidate is not certifiable until both fail-closed checks are added with
RED mutation tests, minimal GREEN implementation, and focused/full regression.
