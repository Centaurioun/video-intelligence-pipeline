# R167 A — Route-to-P6 synthetic composition receipt

## Disposition

The first published candidate `b0cb5eea32df636c748c4fc6f78e11881b48f738`
was rejected by R174 and remains historical evidence. This receipt records the
single bounded remediation authorized by R174. The exact successor
`ea6f0a257804636ddd245a1a180b7958a3146473` (tree
`a21a962215c6029f28a1463beeb107d6b3ad5730`) received an independent READY
review for this synthetic composition scope. Review did not rerun tests; the
test evidence below is from the recorded parent runs. The candidate is published
on its execution branch and awaits Architect adjudication.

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
- Working tree before this task: clean. R174 authorized edits only to
  `src/vip_fvs/eval_runner.py`,
  `tests/vip_fvs/integration/test_eval_p6_route_composition.py`, and this
  receipt.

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

## R174 bounded remediation

- **F174-A1:** Removed both `SYNTHETIC_PTS` defaults. Text→POINT and
  VIDEO_WINDOW candidates with no explicit domain now obtain it only from one
  uniquely applicable `CoordinateOriginAuthority`, matched on source digest,
  revision, occurrence, stream, timebase, and source ID when present. The
  authority commitment must match the caller-held commitment and the verified
  V3 manifest. Missing, ambiguous, or inconsistent authority refuses mapping.
  Tests cover authority-derived `SOURCE_PTS` for Text→POINT and a window whose
  route identity omits the domain, plus abstention without matching authority.
- **F174-A2:** Added arm/result contract checks for all four existing arms.
  Image and video-reference routes require their existing modality and
  representation fields; text-video requires the existing `query-video`
  operation and `VIDEO_WINDOW` representation; Text→POINT requires the actual
  `build_search_tool` callable bound to the same trusted discovery context and
  resolves each returned candidate reference before scoring. No public result
  fields were added. Each actual route fixture also verifies that its returned
  result is rejected under a different arm.
- **F174-A3:** Reused the four existing route-builder integration fixtures
  through `compose_route_execution`. Before each route invocation, the fixture
  freezes a synthetic query/gallery partition, V3 origin authorities, and
  evidence-qualified P6 judgment input. Each actual route then flows through
  candidate identity projection, V3 mapping, `vip.eval.metric_input.v3`, and
  the existing P6 `compute_query_metrics` function. Precommitted partition,
  annotation, and judgment authorities remain distinct from the commitment
  computed over the resulting route-specific metric input; the latter is not
  used as provenance evidence. Prefix exhaustion remains unverified.
- **TDD evidence:** The coordinate-domain regression first failed because the
  fabricated default produced `INVALID_OR_INCOMPATIBLE`; the arm-mismatch
  regression first failed because the mismatched result was scored successfully.
  Both passed after the bounded source repair.
- No frozen shared contract, public response schema, or product route was
  changed.

## Verification

Environment: cached Python `3.13.18`, pytest `8.3.3`, Pydantic `2.14.4` at
`/Users/yusuf/.codex/worktrees/vip07-p5-101a-compatibility-closure/video-intelligence-pipeline/.venv/bin/python`.
No packages were installed and no network access was used. Tests ran with
`PYTHONPATH=src:experiments` and 90-second / 180-second process timeouts.

| Command | Result |
|---|---|
| `pytest -q tests/vip_fvs/integration/test_eval_p6_route_composition.py` | 10 passed in 0.32s |
| `pytest -q tests/vip_fvs/integration/test_eval_p6_route_composition.py tests/vip_fvs/integration/test_eval_p6_contract_integration.py tests/vip_fvs/unit/test_eval_metrics.py` | 108 passed in 0.59s |
| `python -m py_compile src/vip_fvs/eval_runner.py tests/vip_fvs/integration/test_eval_p6_route_composition.py` | passed |
| `git diff --check HEAD^ HEAD` | passed |
| `gitleaks dir` on each changed path | no leaks found |
| `gitleaks git --log-opts='b0cb5ee..HEAD'` | one commit scanned; no leaks found |
| `scripts/verify-workspace.sh` | exit 1 only for isolated branch not being `main` and absent external reference source/map files; all other checks passed |

The two pytest commands were executed through the specified cached interpreter
as `python -m pytest`, with bounded timeouts. No broad test campaign was run.
The workspace verifier reported `DEVELOPMENT_SOURCE_AUTH_ENFORCEMENT=DISABLED_BY_OWNER`;
that control is not being treated as a failure or synthesized into a grant.

## Scope and limits

- Synthetic fixtures wrote only their bounded temporary test data. No real
  archive/media, provider, model, download, P6-T4, P7, Gate action, or main
  integration was used.
- Development source-authorization enforcement is
  `DISABLED_BY_OWNER`, as specified by the repository decision.
- The signed successor and its documentation update are published on the
  execution branch; canonical main was not changed. P6-T4, P7, Gate promotion,
  real-media evaluation, provider execution, and production operation remain
  held.
