# Lane J — FVS integration tests

run_id=run-20260921-functional-vertical-slice-milestone
lane_id=J
model_reasoning=GPT-5.6 Luna / Medium (effective settings requested by lane contract)
repository_root=/Users/yusuf/Repos/fvs-lane-j-integration
worktree_path=/Users/yusuf/Repos/fvs-lane-j-integration
branch=agent/run-20260921-functional-vertical-slice-milestone/lane-j-integration
base_sha=e722a7828a0dd850f6528ecdad032731b6d5f157
head_sha=e722a7828a0dd850f6528ecdad032731b6d5f157
write_mode=CANDIDATE_WRITE
allowed_write_paths=tests/vip_fvs/integration/test_vertical_slice.py,docs/agent-runs/run-20260921-functional-vertical-slice-milestone/lanes/J.md

## Scope

TDD integration tests for the stable `run_vertical_slice` contract. The test
surface is intentionally limited to local/synthetic CFR and VFR recipes; no
production, cloud, model-download, or real-media path is exercised.

## Assumptions

The coordinator completion lane will return a JSON-serialisable mapping with
the stage records named in the tests: source, retrieval/candidate, refinement,
editorial decision, edit plan, render, verifier, technical QC, receipt, and
`all_checks_passed`. It will also expose `fresh_process_readback_ok` and keep
the synthetic render/plan explicitly non-export-eligible. These tests are the
contract oracle while the coordinator wiring is incomplete at this base.

## Checks

- `PYTHONPATH=src:. python3 -m py_compile tests/vip_fvs/integration/test_vertical_slice.py` — PASS.
- `git diff --check` — PASS.
- `PYTHONPATH=src:. pytest ...` — NOT_OBSERVED: this lane environment has no
  `pytest` executable/module; runtime integration remains for the coordinator
  integration lane after dependency setup.

candidate_head_sha=f4ed31a9fc0e0c0933a453c6fbd79730dbba8b91
memo_commit_sha=f4ed31a9fc0e0c0933a453c6fbd79730dbba8b91
verdict=COMPLETE_TEST_CONTRACT; runtime execution deferred until coordinator wiring and pytest environment are available
