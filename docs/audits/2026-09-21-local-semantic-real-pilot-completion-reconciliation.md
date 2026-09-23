# Local Semantic Real-Pilot Completion Reconciliation — 2026-09-21

## Scope

Independent repository reconciliation of the two terminal envelopes returned for
`experiment/local-semantic-real-pilot-v1`.

The first envelope reported a technically successful pilot but terminal
`BLOCKED` because child-lane orchestration had temporarily advanced the local
canonical `main` ref.

The second envelope reported `PASS` after that repository-synchronization
problem was preserved and reconciled.

## Verified refs

- Canonical remote main before this reconciliation:
  `ec2a223cb127852bc3f1f1e1841bc04a9a66e56f`
- Local-semantic implementation authority:
  `integration/local-semantic-pilot-v1@ca3e1785b8a590f0952bf1760260be5f9eeb0866`
- Real-pilot experiment branch:
  `experiment/local-semantic-real-pilot-v1@b1784038e3f5a3e648ce5c8d5470c41fd286e2a9`
- Real-pilot report:
  `docs/experiments/2026-09-21-local-semantic-real-pilot-report.md`
- Normalized evidence:
  `docs/agent-runs/run-20260921-local-semantic-real-pilot/normalized-results.json`
- Run ledger:
  `docs/agent-runs/run-20260921-local-semantic-real-pilot/ledger.md`

The final `b1784038...` commit is documentation-only over
`cc501754...`: it records final synchronization after the local canonical-main
ref was restored. Therefore the later `PASS` envelope supersedes the earlier
`BLOCKED` envelope for terminal pilot disposition.

## Reconciled disposition

`LOCAL_SEMANTIC_REAL_PILOT_PASS`

This is a bounded one-file developer-local retrieval/refinement result. It is
not Gate promotion, production readiness, archive-wide quality evidence, or
protected-media authorization.

## Fresh real-media evidence preserved on the experiment branch

Authorized source:

`/Users/yusuf/Movies/kolaj-1-uzun.mp4`

Source SHA-256 before/after:

`3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139`

Observed source status:

- immutable;
- exact one-source authorization honored;
- no unauthorized-media access observed.

Frozen local representation:

- model: `google/siglip-base-patch16-224`
- revision: `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`
- weights SHA-256:
  `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`
- device: Apple MPS.

Index result:

- 59 rows;
- fixed 4.5 s sampling;
- generation:
  `648dd7391ec2a92e51aacdd20d11c4bd5c1a5c3ce88755066c819e0faa852508`;
- semantic space:
  `3840a0f423fa3ef6c273e61160131dd8c698c83873e9db99ee1917750e5cfe5a`;
- wall time: 52.55 s.

Two same-shape seven-query invocations were recorded byte-identical in rankings,
row IDs, source SHA, integer PTS, timebase, thumbnail identity, and scores.

Frozen anchor-retrieval rubric:

- STRONG: 7
- USEFUL: 0
- WEAK: 0
- MISS: 0
- NOT_OBSERVED: 0

This rubric is a reproduction signal against preserved rough anchors. It is not
an exact-boundary metric or a general semantic benchmark.

All seven Top-1 candidates were then refined against the named original source
using measured source-native integer PTS and the next actual measured PTS
member. Binding eligibility was 7/7. Semantic timestamps remained candidate
evidence only.

## Pilot-discovered implementation fixes

The real source exposed two bounded parser/runtime issues and one local-model
root compatibility issue. The experiment branch contains the fixes at:

`0a1c1a0218643b05d6c3652d1d08ac6d201d7094`

Changed paths:

- `src/gate3/container.py`
- `experiments/persistent_local_index/local_model.py`

The fixes add support needed by the authorized source for large/zero-size BMFF
box handling, correct presentation-PTS ordering while retaining DTS evidence,
and the approved immutable model-root revision representation. The run ledger
records targeted post-fix verification of 26 passing tests and an earlier
local-model/CLI regression set of 41 passing tests.

These fixes are remotely durable on the experiment branch. They are **not**
automatically merged into canonical main or treated as Gate promotion.

## Repository synchronization incident

During the first terminal closeout, a child-lane orchestration leak temporarily
advanced the local canonical `main` ref to
`83c298557ee787c06871e705810cd6ba4724eb4d`.

The run ledger records that this tip was preserved at a recovery ref and local
canonical `main` was restored to
`ec2a223cb127852bc3f1f1e1841bc04a9a66e56f` with an old-tip guard. Remote
canonical main remained at the expected authority during the incident. The
second terminal envelope and final experiment commit record synchronization
complete.

GitHub can independently verify remote main and the final experiment branch; it
cannot independently inspect the user's local ref after the run. Therefore the
local-restoration statement remains grounded in the durable run ledger plus the
terminal executor report.

## Network / provider evidence

- provider/network activity: `NO_OBSERVED`;
- model download: NO;
- structural local-only controls were active;
- OS/process-level egress denial: NOT_OBSERVED.

Do not upgrade structural offline controls into a stronger OS-level no-egress
claim.

## Non-claims

This pilot does not establish:

- archive-wide semantic quality;
- exact scene/edit boundaries;
- frame-accurate edit decisions;
- Gate-1 winner selection;
- Gate-2 reliability promotion;
- protected/archive-media readiness;
- production render/export readiness;
- provider comparison;
- archive-scale end-to-end reliability.

## Immediate integration implication

The next product milestone should not restart from the pre-pilot implementation
tip alone. Any continuation needing real source refinement must either use
`experiment/local-semantic-real-pilot-v1@b1784038...` as its base or
explicitly integrate the tested pilot-discovered fixes from `0a1c1a0...`.

The recommended next design target is a **Real-Source FVS Integration**:
connect the proven real local retrieval + source-native refinement path to the
existing explicit editorial-decision / versioned-plan / non-production
render-QC/receipt chain, while keeping production export and protected/archive
media outside scope until separately authorized.
