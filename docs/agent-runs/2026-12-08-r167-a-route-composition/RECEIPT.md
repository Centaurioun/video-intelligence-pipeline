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

## R176-A1 bounded identity and query-provenance closure (2026-12-09)

R176 authorized one closure after independently reproducing both reported gaps.
The discriminating RED runs used only the existing actual Text→POINT integration
fixture and cached project interpreter:

- `pytest -q tests/vip_fvs/integration/test_eval_p6_route_composition.py -k actual_text_point_route` first failed because `record.query_provenance` was `None` although the invoked route's projected candidates carried `query="arabesque"`.
- After putting the identity assertion ahead of the provenance assertion, the same focused case failed because a caller-supplied `ArmIdentity` with `caller-generation` / `caller-profile` was accepted and produced a metric.

The minimal closure is limited to `eval_runner.py` and the existing route-composition
integration test. The runner now derives the evaluated generation/profile identity
from the invoked existing route builder and its trusted bound context, cross-checks
route-result identity where the route already returns it, and requires those labels
to equal both the supplied `ArmIdentity` and the frozen metric template's arm.
`generation_revision` records the bound generation ID; the existing profile identity
slot records `<space_id>:<runtime_identity-or-profile_fingerprint>`. Text→POINT
candidate references are resolved only in the same captured trusted context and
must retain that generation and space.

The private query provenance record now carries the frozen `evaluation_case_id`,
`query_id`, and modality. Text query evidence comes from the actual invocation
arguments and is checked against the actual result query (Text→VIDEO_WINDOW) or
every projected candidate query (Text→POINT). Image/video reference IDs must match
the actual invocation arguments and the route's existing reference provenance.
Missing or mismatched identity/provenance refuses metric construction. No public
response field, shared contract, or product route changed.

The four positive actual-route fixtures now derive labels from their existing
trusted route contexts instead of `gen-v1` / `space-v1`. Additional adversarial
assertions demonstrate refusal of caller-substituted Text→POINT generation/profile
labels and a mismatched candidate query. Unbound synthetic callables cannot stand
in for actual route builders when producing an evidence-qualified metric.

### R176-A1 verification

Cached environment: Python 3.13.18, pytest 8.3.3, with `PYTHONPATH=src:experiments`;
no package installation or network access.

| Command | Result |
|---|---|
| `pytest -q tests/vip_fvs/integration/test_eval_p6_route_composition.py -k actual_text_point_route` before repair | RED: provenance was `None`; second discriminating RED: spoofed generation/profile was accepted and returned a metric |
| `pytest -q tests/vip_fvs/integration/test_eval_p6_route_composition.py` | 10 passed |
| `pytest -q tests/vip_fvs/integration/test_eval_p6_route_composition.py tests/vip_fvs/integration/test_eval_p6_contract_integration.py tests/vip_fvs/unit/test_eval_metrics.py` | 108 passed |
| `python -m py_compile src/vip_fvs/eval_runner.py tests/vip_fvs/integration/test_eval_p6_route_composition.py` | passed |
| `git diff --check` | passed before candidate commit |
| `gitleaks dir` on each changed code/test path | no leaks found |

The owning 108-test run reuses the prescribed focused composition, P6 contract,
and metric suites; the 923-test integrated campaign was not repeated. Workspace
verification is recorded against the exact committed candidate below. No real media,
provider/model, dependency, protected source, P6-T4, P7, Gate, or production action
was used.

### R176 custody reconciliation

- A predecessor `ea6f0a257804636ddd245a1a180b7958a3146473` and B1 predecessor
  `73f912b0a493ea8727b00b1acf5338c25d0ac77a` were independently verified by the
  Architect through RSA signature validation and exact signed Git-object SHA
  reconstruction. Their public key matches GitHub-verified neighboring commits,
  fingerprint `SHA256:krasL3b0r/WLfZR85fBc7b8d3yMEs9qScDYfS5wN0+A`.
- GitHub continues to report `unknown_key`; that hosting metadata is preserved as
  distinct from the independently established cryptographic validity. No commit
  was re-signed and no history or key was changed.
- B1 R175 technical acceptance remains final. Receipt successor
  `22ec826dbed3ef18efde099a69f7c72545419f9e` is documentation-only and code/blob
  equivalent to accepted candidate `9dde9203344d2ac878f7281cb93f4856e6fd12af`.
  B1 custody is reconciled. The Architect did not find the original independent
  reviewer memo in the checked published branches; its separate publication is
  therefore recorded as unavailable. No B1 tests, review, or implementation work
  was repeated.
- The prior A review memo and READY disposition for exact predecessor candidate
  `ea6f0a257804636ddd245a1a180b7958a3146473` remain preserved historical evidence;
  the new bounded candidate requires the separately recorded R176 immutable-delta
  review below.

### Exact R176 candidate evidence

- Candidate commit: `b552ba8c935cab53a93091bf2ad203026aee6b26`
- Candidate tree: `76217e62899d55cf0031a736ce90ad9274b56e78`
- Parent/frozen R176 base: `e5507db2adb6cf514b9afa47ba85a3b4e5ca6b5d`
- Changed paths: this receipt, `src/vip_fvs/eval_runner.py`, and
  `tests/vip_fvs/integration/test_eval_p6_route_composition.py` only.
- `git verify-commit b552ba8c935cab53a93091bf2ad203026aee6b26`: valid RSA
  signature; fingerprint matches the independently verified predecessor key.
- Exact committed candidate rerun: focused composition **10 passed**; owning
  composition + P6 contract + metrics suites **108 passed**; `py_compile` passed.
- `scripts/verify-workspace.sh --feature-worktree --expected-head b552ba8c935cab53a93091bf2ad203026aee6b26` passed with one
  `SKIPPED / NOT_OBSERVED` reference-pack source/map check because external source
  checkouts are absent. Source-authorization enforcement reported
  `DISABLED_BY_OWNER`; it is not a failure.
- `git diff --check` on the base-to-candidate range passed. Gitleaks scanned the
  two changed code/test paths and the two-commit candidate range; no leaks found.
- Independent immutable-candidate delta review: **READY** for the exact SHA/tree
  above. Reviewer independently verified the commit, signature, exact three-path
  delta, trusted route/context identity binding, frozen metric arm comparison,
  Text→POINT candidate resolution, query provenance checks, and absence of public
  or shared-contract changes. Reviewer did not rerun tests; behavioral conclusions
  rely on the exact-candidate runs recorded above. The earlier READY memo on
  `ea6f0a25` remains intact and is not substituted for this delta disposition.
- Return status: `READY_FOR_A_SYNTHETIC_COMPOSITION_ADJUDICATION`. Candidate and
  receipt publication are limited to the A execution branch; no engineering or
  canonical-main advancement or A/B1 integration is included.
