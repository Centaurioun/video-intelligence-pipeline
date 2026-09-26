# Codex — Root-O R1 Temporal Successor Remediation

YOU ARE THE FRESH CODEX MAIN EXECUTOR FOR THE ROOT-O R1 TEMPORAL SUCCESSOR REMEDIATION.

USE A NEW / FRESH CODEX INSTANCE.

Repository:
`https://github.com/Centaurioun/video-intelligence-pipeline`

## Mandatory terminal response identity

Every terminal response MUST begin with:

```text
RESPONSE_TO_PROMPT = ROOT_O_R1_TEMPORAL_SUCCESSOR_REMEDIATION_CODEX_LAUNCHER.md
LAUNCHER_REF = <exact immutable planning commit used>
ROOT_ID = root-o-r1-temporal-successor-remediation
GOAL_ID = goal-20260926-root-o-r1-temporal-successor-remediation
EXECUTION_BRANCH = execution/software-architecture-completion-20260925-v1/root-o-r1-temporal-successor-remediation
EXECUTOR = CODEX
TERMINAL_STATE = <exact terminal state>
```

Do not omit this block on BLOCKED results.

## Frozen identities

Canonical main:
`72c71b7474968fa2dc88ecf9145489226a4cc986`

Blocked merged convergence candidate / exact remediation base:
`d9cd3b5275715821e39465d1ec5bc7d1dd84723b`

Blocked convergence evidence head:
`b0f8fdcbad486a39278a91c13f39c01d8f9f7d65`

Current admin authority:
`809c2efe794d5a5cd7ecccd0e0098dcaa61c7dea`

Planning ref:
`planning/software-architecture-torrent-completion-v1@205aa82e4609f2053843b75133e580f66628483f`

Temporal-review adjudication:
`docs/handoffs/software-architecture-completion-20260925-v1/ROOT_O_CONVERGENCE_R1_TEMPORAL_REVIEW_ADJUDICATION.md`
blob:
`fa95ca7c5248a1c20d086306b555977c4a7f8cf3`

Implementation plan:
`docs/superpowers/plans/2026-09-26-root-o-r1-temporal-successor-remediation-plan.md`
blob:
`d38aa62b2262bdd31009d9f2790cb62bfddc96f1`

Codex parallel profile:
`docs/handoffs/software-architecture-completion-20260925-v1/prompts/CODEX_PARALLEL_SUBAGENT_EXECUTION_PROFILE.md`
blob:
`95c697ac345fe581b932c66106f2548ae8853c27`

Authority:
`.orchestration/portfolios/execution-portfolio-20260924-v1/authority/root-o-r1-temporal-successor-remediation-authorization-20260926-v1.json`
blob:
`d34ff2371c5a4d5eba4618c88d45df931329e9f8`

Task packet:
`.orchestration/portfolios/execution-portfolio-20260924-v1/goals/goal-20260926-root-o-r1-temporal-successor-remediation/task-packet.json`
blob:
`2ee61b45cccc4f4aa203dd4c53501801ac13ffb2`

Admin manifest blob:
`d1e102169cc3060857a093dfb11f418c64dca9a4`

## Root identity

root_id:
`root-o-r1-temporal-successor-remediation`

goal_id:
`goal-20260926-root-o-r1-temporal-successor-remediation`

branch:
`execution/software-architecture-completion-20260925-v1/root-o-r1-temporal-successor-remediation`

preferred worktree:
`/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/software-architecture-completion-20260925-v1/root-o-r1-temporal-successor-remediation`

A Codex-managed alternate worktree path is acceptable if exact branch/base/scope are preserved and the actual path is recorded.

## Exact write authority

Product:
`src/vip_fvs/real_source_service.py`

Test:
`tests/vip_fvs/unit/test_real_source_temporal_authority.py`

plus exact evidence paths named in the task packet.

Read-only and DO NOT MODIFY:
- `src/vip_fvs/real_source_probe.py`
- `src/vip_fvs/source_adapter.py`
- `src/vip_fvs/real_preview_verifier.py`
- Gate-2 product/tests
- SOURCE-AUTH verifier/tests
- schemas/**
- config/**
- canonical main

No canonical-main merge.
No Gate promotion.
No provider/model activity.
No downloads/install.
No protected/archive media.
No production export.
No destructive Git.
No force push.

## Execution model / parallelism

Read and follow the Codex parallel profile.

The main Codex is the ONLY writer/integrator.

Before editing, dispatch useful independent fresh read-only sub-agents concurrently, including at least:

1. ROOT-G CONTRACT LANE
   - verify frozen design §3.2 and implementation-plan language;
   - distinguish projection encounter order from interval least-greater semantics.

2. PARSER ADVERSARIAL LANE
   - enumerate exact-format tick parser edge cases;
   - confirm whitespace, double sign, plus sign, bool/int subclass, negative decimal behavior.

3. ENDPOINT-ORDER LANE
   - reproduce current `following[0]` behavior on out-of-order measured frame ticks;
   - confirm frozen expected end is numeric least-greater without sorting/deduplicating projection.

4. SCOPE/AUTHORITY LANE
   - verify exact admin/task-packet/blob identity and expected diff surface.

After implementation dispatch fresh reviewers for:
- parser fail-closed behavior;
- temporal endpoint semantics;
- false-green/test efficacy;
- exact-scope audit.

Do not create duplicate implementations merely to use more agents.

## Pre-flight

Fetch and require exact:
- main;
- admin;
- blocked convergence branch/evidence;
- planning ref.

Verify every blob above.

Verify remediation branch does not already exist remotely unless this is an authorized continuation of the exact same root.

Materialize from EXACT base:

`d9cd3b5275715821e39465d1ec5bc7d1dd84723b`

If immutable input differs:
`BLOCKED_STALE_INPUT`

## Mandatory TDD RED

Before product edit, add regression tests to:

`tests/vip_fvs/unit/test_real_source_temporal_authority.py`

The tests must independently prove the current candidate fails the frozen contract.

### RED A — whitespace is not exact-format

A frame with:
- `best_effort_timestamp=" 40 "`;
- later valid `pts`

must NOT accept the whitespace-padded first alias.
It must fall through to the valid later alias.

### RED B — malformed double sign falls through without raw exception

A frame with:
- `best_effort_timestamp="--40"`;
- `pts="40"`

must use `40`.

Current raw `ValueError` is a defect.

### RED C — plus sign is invalid

`"+40"` is not optional-minus-plus-digits format.
It must fall through to a later valid alias.

### RED D — exact int rule

An `int` subclass is not an exact `int` under the frozen contract.
It must not be accepted as authoritative when a later valid alias exists.

Do not weaken the explicit bool exclusion.

### RED E — valid signed decimal preserved

A single-minus decimal string such as `"-40"` remains valid.

This is a positive guard, not a RED if it already passes.

### RED F — projection order versus interval endpoint

Construct selected-stream authoritative frame ticks in encounter order:

`(40, 120, 80)`

Require:

`_frame_presentation_pts(...) == (40, 120, 80)`

AND for start `40`:

interval end == `80`

The projection must NOT be sorted or deduplicated.

The interval coordinate is the least authoritative tick strictly greater than start.

Observe and record intended RED before product edit.

If these failures do not reproduce as expected:
STOP at `BLOCKED_EXPECTED_RED_MISMATCH` and debug.

## Minimal product repair

In `src/vip_fvs/real_source_service.py` only:

### Presentation tick parser

At the authoritative frame endpoint boundary:
- exact int acceptance: exact non-boolean integer semantics;
- signed string acceptance: full exact format, optional ONE leading `-` followed by digits only;
- no `.strip()`;
- no `.lstrip()`;
- no float conversion;
- no rounding/truncation/coercion;
- malformed string returns invalid / falls through; it must not raise raw conversion error;
- alias order remains:
  `best_effort_timestamp -> pts -> pkt_pts`;
- first valid wins.

Use the already imported `re` module if helpful.
Do not change diagnostic `_observed_pts`.

### Interval endpoint

Keep `_frame_presentation_pts` tuple encounter order and duplicate multiplicity exactly.

In `_source_pts_interval`:
- start membership remains exact;
- end must be `min(tick for tick in observed if tick > start)`;
- no sorting/deduplication of the authoritative projection itself;
- same refusal when no greater authoritative tick exists.

Do not change packet/top-level/semantic/rate authority.

## Focused GREEN

Run:
- the new exact nodes;
- complete `tests/vip_fvs/unit/test_real_source_temporal_authority.py`.

Require 0 failures/errors.

Re-run direct reproductions:
- whitespace fallback;
- `--40` fallback without ValueError;
- plus-sign fallback;
- int-subclass fallback;
- valid negative signed decimal;
- out-of-order projection `(40,120,80)` with interval end 80.

## R1 / temporal regression

Run complete VIP-FVS.

Run the ORIGINAL protected Root-G exact 132-node list exactly as frozen and require all 132 pass.

Run successor-specific new temporal nodes separately.
Do not silently rename the historical protected surface to a new count.

Use generated temporary local media with installed ffmpeg/ffprobe and run the product exact probe/preparation path.

Require:
- combined `packets_and_frames` compatibility remains green;
- selected frame ticks observed;
- packet rows cannot become exact endpoints;
- former real-source blocker remains closed.

No protected/archive media.

## Adjacent and full certification

Because this root produces the successor candidate for re-certification, freshly rerun the convergence certification battery.

### Gate-0

Sanctioned Python 3.11, `PYTHONPATH` unset.

Run:
- Gate-0 suite;
- config/digest checks in an invocation that actually executes them;
- static verifier axes;
- structural closure axes.

Require green.

### Non-Gate-0 whole tree

Run the established Python 3.14/importlib command:

```bash
PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:.   /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest   --import-mode=importlib   tests/ experiments/persistent_local_index/tests   --ignore=tests/gate0   --ignore=experiments/persistent_local_index/tests/test_embedding.py   -q -p no:cacheprovider
```

Require 0 failed/errors and reconcile skips/xfails.

Also run:
- Gate-1;
- Gate-2;
- Gate-3;
- VIP-FVS;
- persistent local index;
- Root-G original exact 132;
- successor temporal nodes;
- CFR exact 3;
- DEF-8;
- A-prime;
- SOURCE-AUTH contract suite;
- SOURCE-AUTH runtime;
- compile/import;
- secret/prohibited scans.

SOURCE-AUTH:
- current root identity must resolve to this successor root;
- unauthorized-count=0;
- no DENY;
- historical-vs-current display class follows canonical resolver precedence and is not itself a blocker when positive current write authority is independently proven.

K digest MUST remain:

`ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18`

and:
`MISSING_SYMBOLS=none`.

## Fresh review

After implementation, use fresh non-author sub-agent reviewers.

At minimum:
- Root-G exact contract reviewer;
- adversarial parser reviewer;
- endpoint-order reviewer;
- scope/authority reviewer;
- false-green reviewer.

Main agent adjudicates findings against frozen repository authority.

Do not blindly accept or reject reviewer findings.

Any required edit outside exact write authority:
`BLOCKED_AUTHORITY_SCOPE`

## Candidate freeze / durability

If all mandatory verification passes, freeze:

`ROOT_O_R1_TEMPORAL_SUCCESSOR_CANDIDATE_SHA=<exact tested product/test commit>`

Any later evidence-only commit must be separately labeled.

Diff from blocked convergence candidate may contain only:
- `src/vip_fvs/real_source_service.py`;
- `tests/vip_fvs/unit/test_real_source_temporal_authority.py`;
- authorized successor evidence paths.

Push non-force.
Fetch back.
Require local == remote.

Canonical main must remain:
`72c71b7474968fa2dc88ecf9145489226a4cc986`

Do NOT begin Root-O re-certification in this same instance.

## Terminal state

Only if every mandatory proof passes:

`ROOT_O_R1_TEMPORAL_SUCCESSOR_CANDIDATE_READY_FOR_RECERT`

Final response MUST include the mandatory prompt identity block first, then:
- exact successor candidate SHA;
- final evidence head if different;
- RED->GREEN evidence for all confirmed cases;
- exact two-path product/test diff;
- projection-order / least-greater proof;
- generated-media combined-shape proof;
- environment-partitioned certification;
- SOURCE-AUTH result;
- K digest;
- reviewer dispositions;
- canonical main/admin;
- local==remote.

Otherwise preserve evidence and return the exact allowed blocker state.
