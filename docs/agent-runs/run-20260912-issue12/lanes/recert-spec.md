# Issue #12 whole-branch specification recertification

- run_id: `run-20260912-issue12`
- lane_id: `recert-spec`
- base_sha: `c5fbb68e257d9ee15312d7bc57d2e104e81da6e1`
- head_sha: `c5fbb68e257d9ee15312d7bc57d2e104e81da6e1`
- model: `gpt-5.6-luna`
- reasoning_effort: `medium`
- write_mode: review-only; memo only

## Checks performed

- Read the v1.1 CLI/stage, exact 13-artifact, ownership, and normative handoff sections; the implementation plan's T02--T11 DAG, task ownership matrix, CLI/verifier requirements, and stop conditions; and the v1.1.1 discovery/process policy erratum as reflected in the canonical plan and implementation.
- `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0 -q` — **143 passed**.
- `schemas/gate0/registry.json` and `src/gate0/contracts/validator.py` enumerate exactly the 13 closed runtime artifacts and reject a non-exact candidate artifact set.
- `src/gate0/cli.py` exposes the eleven named stages and explicit `NOT_OBSERVED` behavior for non-repeat synthetic boundaries; malformed/unknown options are rejected. `repeat` validates full comparison-record shape and rejects partial maps.
- Report/evaluation code now validates typed mapping/origin/time-base/uncertainty evidence and binds metrics digest and gate owner to the run manifest.

## Verdict: NEEDS_WORK

Two specification blockers remain on this frozen whole branch:

1. **Legal CLI order is not enforced.** The v1.1 contract and plan require the ordered stage surface `prepare → inventory → split → label → preflight → extract → embed → rank → evaluate → report`, with `repeat` only afterward. `gate0.cli.main()` validates that the stage name is legal and returns a `NOT_OBSERVED` projection, but it does not inspect a run manifest/stage state or reject an out-of-order invocation. The current test named `test_cli_rejects_unknown_or_out_of_order_stage` covers only the unknown `bogus` command, so it does not establish the ordered-stage requirement.

2. **The verifier does not implement the plan's required owner/closure assertions.** `scripts/verify-gate0.py --foreign-keys` reports `foreign_keys=PASS (structural gate)` after checking only the registry/schema file names; it does not invoke the cross-artifact validator or verify dependency-closure membership, tombstone non-searchability, target-slot aggregation, or the child-process deny-boundary sentinel required by the plan. The exact 13 registry check is present, but these checks cannot be treated as verified contract coverage.

The T04 launcher remains a related implementation-boundary limitation: `scripts/gate0-run.sh` exports the sentinel and invokes bwrap, while `preflight.py` can attest a synthetic/observed boundary, but no launcher-produced attestation is persisted and joined to `run_manifest.json`. The receipt correctly keeps host enforcement `NOT_OBSERVED`; this remains a carry-forward rather than a claim of runtime validation.

No production files were changed in this lane. Because the user authorized at most one whole-branch remediation generation and that generation has already been consumed, these blockers are recorded for the main agent's final disposition rather than patched here.
