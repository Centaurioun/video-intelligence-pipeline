# R167 A — Route-to-P6 synthetic composition receipt

## Disposition

`READY_FOR_A_SYNTHETIC_COMPOSITION_ADJUDICATION`

This is synthetic contract and integration evidence only. It does not qualify
real media, establish route-prefix exhaustion, promote P6, or authorize P6-T4 or
P7.

## Source state

- Project/worktree: `/Users/yusuf/.codex/worktrees/81a4/video-intelligence-pipeline`
- Branch: `codex/vip07-r167-a-route-composition-20261208`
- Base / current HEAD: `6a028877790a68e80cac340ea361a1fe2b7599a9`
- HEAD tree at task start: `b7b3a32645371c2b86811ba9f0194a884ffd699d`
- Parent release commit: `9cb4377f237c9ce0d3b75b2740b0793fac3007c1`
- Immutable engineering identity: `6dbdc3c4c76ee40780fd6a221624e6d33708caa3`
- Working tree before this task: clean. Current uncommitted paths are the two
  authorized source/test paths plus this receipt.

## Implementation

- Added a private `vip_fvs.eval_runner` composition seam. It preserves one
  ranked candidate per route rank, resolves Text→POINT identities through the
  existing server-owned candidate reference, maps only with the V3 mapper and
  independently supplied origin commitments, and retains typed mapping and
  execution outcomes.
- The route execution wrapper requires evidence-qualified P6 input with a
  caller-held eligible-universe digest, verifies the route annotation root
  matches the P6 authority binding, refuses invalid candidate mappings, and
  computes metrics through the existing P6 metric function. Non-empty route
  prefixes are marked `SUCCESS_TRUNCATED`; they are never treated as exhaustive.
- Added synthetic integration coverage for each existing dense route builder:
  Text→POINT, Text→VIDEO_WINDOW, Image→POINT, and Video→VIDEO_WINDOW. Tests
  cover V3 mapping, ordered ranks, source digest, occurrence, stream and native
  timing; multiple occurrence bindings remain one ambiguous rank. The video
  reference query provenance remains separate from candidate origin.
- A separate evidence-qualified metric test verifies that an invocation and
  mapped rank can produce the existing `vip.eval.metric_input.v3` and query
  metric result under the accepted synthetic authority fixture. Unavailable
  routes and candidates missing V3 origin authority produce no metric result.

## Verification

Environment: cached Python `3.13.18`, pytest `8.3.3`, Pydantic `2.14.4` at
`/Users/yusuf/.codex/worktrees/vip07-p5-101a-compatibility-closure/video-intelligence-pipeline/.venv/bin/python`.
No packages were installed and no network access was used. Tests ran with
`PYTHONPATH=src:experiments` and 90-second / 180-second process timeouts.

| Command | Result |
|---|---|
| `pytest -q tests/vip_fvs/integration/test_eval_p6_route_composition.py` | 8 passed in 0.23s |
| `pytest -q tests/vip_fvs/integration/test_eval_p6_route_composition.py tests/vip_fvs/integration/test_eval_p6_contract_integration.py tests/vip_fvs/unit/test_eval_metrics.py` | 106 passed in 0.61s |
| `git diff --check` | passed |

The two pytest commands were executed through the specified cached interpreter
as `python -m pytest`, with a bounded subprocess timeout. No broad test campaign
or workspace verifier was run; the task release limited verification to the two
focused commands above.

## Scope and limits

- Synthetic fixtures wrote only their bounded temporary test data. No real
  archive/media, provider, model, download, P6-T4, P7, Gate action, or main
  integration was used.
- The `reference-pack/` check was not run; no external reference material was
  needed for this bounded composition work.
- Development source-authorization enforcement is
  `DISABLED_BY_OWNER`, as specified by the repository decision.
- No commit or push was made. Parent verification of the candidate paths and
  evidence is still required before a signed local commit.
