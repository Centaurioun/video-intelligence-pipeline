# Root M — shared lane context (read first)

PROGRAM_ID=software-architecture-completion-20260925-v1
ROOT_ID=root-m-editorial-render-qc-software-closure
BASE_SHA=72c71b7474968fa2dc88ecf9145489226a4cc986
EXECUTION_BRANCH=execution/software-architecture-completion-20260925-v1/root-m-editorial-render-qc-closure
ROOT_M_WORKTREE=/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/software-architecture-completion-20260925-v1/root-m
HISTORICAL_D_SHA=332bce40bae94a636d32e02f82b8467d8ae41645
D_MERGE_BASE=b54f6e2d19cb8b080477669705c115865553034c

## Mission

Complete the M-owned editorial/render/QC SOFTWARE path under synthetic/generated/
non-production evidence only, reconciling historical D with current-main Root-G
measured temporal/evidence contracts.

Chain: explicit human decision -> revision/versioned edit plan -> attributable render
plan -> safe non-production render/QC -> receipt/provenance verification.

## Environment (verified)

- Repo-level venv: /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python (Python 3.14.7, pytest 8.3.3)
- Canonical test invocation from the ROOT_M_WORKTREE:
  `PYTHONPATH=src:experiments:. /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest <paths> -q -p no:cacheprovider`
- Baseline at BASE_SHA: `tests/gate3 tests/vip_fvs` = **366 passed**.

## Hard constraints (non-negotiable)

- Evidence classes are exactly: MEASURED, MATCHED, VISUALLY_OBSERVED, AUDIO_OBSERVED,
  EDITORIAL_INFERENCE. NOT_OBSERVED is a status, never an evidence class. No silent upgrade.
- Exact edit boundaries are source-native PTS/timebase. Never seconds x nominal FPS.
- Semantic/model timestamps are candidate evidence only.
- Generated-media tests prove technical behavior only; they are NOT visual/audio editorial observation.
- Forbidden: protected/archive media, production render/export, Gate promotion, provider/model API
  calls, model/checkpoint downloads, sudo/Homebrew/system-wide mutation, destructive git, force push.
- READ-ONLY to Root M (do not edit, do not weaken): src/vip_fvs/real_source_service.py,
  src/vip_fvs/real_plan.py, src/vip_fvs/review_bundle.py, src/vip_fvs/cli.py,
  src/vip_fvs/local_semantic.py, src/vip_fvs/retrieval_adapter.py, src/vip_fvs/source_adapter.py,
  src/vip_fvs/coordinator.py, Root-H verifier, Gate-0/1/2 product families, master design/plan.
- If a genuine change to a protected surface is found: record PRODUCED_CONTRACT_DELTA, do not edit.

## M writable surface (exact)

src/gate3/**, schemas/vip_fvs/human_decision.json, schemas/vip_fvs/real_preview_receipt.v1.json,
src/vip_fvs/{editorial_plan,human_decision,refinement_adapter,local_preview,real_preview_qc,
real_preview_receipt,real_preview_verifier}.py,
tests/gate3/**, editorial|human-decision|local-preview|real-preview|render|QC|receipt-specific
tests/vip_fvs/** files,
.orchestration/software-architecture-completion-20260925-v1/goals/root-m/**.

## Known Cycle-1 fact (parent-verified)

Historical D's ENTIRE source/schema delta is ABSENT from current main (never merged / reverted):
1. `schemas/vip_fvs/human_decision.json` — `allOf`/`if-then` coupling decision_class ->
   disposition/plan_action/requested_modification.
2. `src/gate3/render_adapter.py` — `_refuse_source_output_alias` guard used by `render_synthetic`
   and `SyntheticRenderAdapter.render`.
3. `src/gate3/functional_prototype.py` — same alias guard in `render_media_ffmpeg` + injectable
   `runner=` seam.
4. `src/vip_fvs/editorial_plan.py` — `prior_revision=` param, positive-int plan_revision,
   decision.decided_on_revision == plan_revision, revision-chain validation, `new_revision` route.
5. `src/vip_fvs/human_decision.py` — refuse a bundle whose review_status != AWAITING_EDITORIAL_DECISION
   or whose decision is already non-null.
D test files also absent: tests/gate3/test_render_path_safety.py,
tests/vip_fvs/unit/test_editorial_plan_revision.py, tests/vip_fvs/unit/test_human_decision_schema.py.

Extract D evidence with:
`git -C /Users/yusuf/Repos/video-intelligence-pipeline diff b54f6e2d 332bce40 -- <path>`

## Reporting rules

- Every lane writes ONE compact JSON report to
  `.orchestration/software-architecture-completion-20260925-v1/goals/root-m/survey/<LANE_ID>.json`
  inside ROOT_M_WORKTREE, plus (optionally) a file-backed MD memo next to it.
- No long narrative in the chat reply. Reply with: lane id, base sha, head sha, changed paths,
  report path, key findings as short bullet ids, blockers.
- Never claim a test result you did not run. Record exact command + observed output summary.
