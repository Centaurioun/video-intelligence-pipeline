# Lane M — FVS adversarial temporal checks

## Identity and preflight

```text
run_id=run-20260921-functional-vertical-slice-milestone
lane_id=M
task=FVS adversarial temporal authority checks
executor=Codex
model=gpt-5.6-luna
reasoning=medium
effective_model_reasoning=VERIFIED EFFECTIVE (spawn contract)
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline
worktree_path=/Users/yusuf/Repos/fvs-lane-m-temporal
branch=agent/run-20260921-functional-vertical-slice-milestone/lane-m-temporal
base_sha=e722a7828a0dd850f6528ecdad032731b6d5f157
head_sha=e722a7828a0dd850f6528ecdad032731b6d5f157
write_mode=CANDIDATE_WRITE
allowed_write_paths=tests/vip_fvs/adversarial/test_temporal_authority.py,docs/agent-runs/run-20260921-functional-vertical-slice-milestone/lanes/M.md
```

## Scope and evidence

Read the FVS refinement adapter, the Gate-3 refinement stream/timebase checks,
and the checked-in nonuniform-PTS fixture. The candidate test file is the only
production-test path owned by this lane. No source or shared ledger files were
edited.

The added adversarial cases cover:

* nominal-FPS arithmetic cannot rewrite a nonuniform integer PTS sequence;
* measured media timebase wins over a retrieval locator's declared timebase;
* selected stream identity is forwarded and a cross-stream result fails closed;
* semantic locator metadata remains non-binding even when its numbers happen to
  equal source PTS endpoints;
* non-integer requested endpoints are rejected before refinement is invoked.

The stream case intentionally records the adapter/authority seam: the adapter
forwards `stream_index` and `selected_stream_index` independently, while the
Gate-3 authority result must reject a mismatch. The test therefore protects the
fail-closed outcome and the selected-stream/timebase forwarding contract.

## Checks

* `python3 -m compileall -q tests/vip_fvs/adversarial/test_temporal_authority.py` — PASS.
* `git diff --check` — PASS.
* `pytest -q ...` — NOT RUN: `pytest` is not installed in the available Python
  runtime (`python3 -m pytest` reports `No module named pytest`). The pinned
  test dependency is documented in `requirements/gate0.lock`.

## Candidate files

* `tests/vip_fvs/adversarial/test_temporal_authority.py`

## Verdict

COMPLETE — adversarial temporal tests are added and syntactically validated;
runtime pytest execution remains NOT_OBSERVED until the repository test runtime
is available.

