# Task 5 RED tests lane

run_id=run-20260921-real-source-fvs-integration-implementation
lane_id=task5-tests
task=RED tests for SourceTimelineMapping and real-plan authority bridge
model=gpt-5.6-luna
reasoning=medium
repository_root=/Users/yusuf/.codex/worktrees/real-fvs-task5-tests/video-intelligence-pipeline
worktree_path=/Users/yusuf/.codex/worktrees/real-fvs-task5-tests/video-intelligence-pipeline
branch=agent/run-20260921-real-source-fvs-implementation/task5-tests
base_sha=51fb24aaa73aae46fe94ba8dc3f05d6f9787b785
write_mode=CANDIDATE_WRITE
allowed_write_paths=tests/vip_fvs/unit/test_real_plan.py,tests/vip_fvs/adversarial/test_real_plan_authority.py,docs/agent-runs/run-20260921-real-source-fvs-integration-implementation/lanes/task5-tests.md

## Preflight

The isolated worktree and assigned branch were clean at the exact requested base
`51fb24aaa73aae46fe94ba8dc3f05d6f9787b785`. Repository docs/index, the Gate-3
mapping/placement/plan constructors, ReviewBundle, HumanDecisionArtifact, and the
Task 5 interface map were read before editing. No media, model, provider, network,
or dependency activity occurred.

## RED contract added

`tests/vip_fvs/unit/test_real_plan.py` specifies:

- exact same-timebase `SourceTimelineMapping`, `timeline_tick = source_pts - start`,
  half-open bounds, and rejection of changed timebase or non-identity scale;
- a synthetic sealed ReviewBundle plus validated ACCEPT decision producing one
  REAL plan, one V1/order-0 placement, exact measured source-PTS-derived duration,
  evidence/decision/source pins, and export-ineligible status;
- plan, placement, and mapping digest retention plus canonical persistence/readback;
- semantic interval rejection and missing evidence/fabricated policy authority
  fail-closed expectations.

`tests/vip_fvs/adversarial/test_real_plan_authority.py` specifies:

- REJECT/MODIFY are planless;
- bundle/decision cross-substitution is refused;
- a bare/fabricated human principal remains export-ineligible;
- refinement/source/evidence decision pin substitutions are refused.

The fixture uses no archive path. Gate-3 byte-bound eligibility is patched only at
the plan-construction seam so these tests isolate Task 5 identity/authority rules;
the existing Gate-3 refinement suite owns byte measurement authority.

## Checks

- `python3 -m py_compile tests/vip_fvs/unit/test_real_plan.py tests/vip_fvs/adversarial/test_real_plan_authority.py` — PASS.
- `git diff --check` — PASS.
- Pytest execution was not available in this lane environment; no dependency was installed.

## Handoff

No product implementation was added. Commit this memo and the two test files as a
single candidate commit; the tests intentionally remain RED until
`vip_fvs.real_plan` is implemented.

verdict=HANDOFF_READY
