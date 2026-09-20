# Gate-3 receipt inventory fix

run_id=run-20260921-fvs-closure-v1  
lane_id=inventory_fix_isolated  
model_reasoning=VERIFIED EFFECTIVE Codex gpt-5.6-luna / medium  
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline  
worktree_path=/Users/yusuf/Repos/fvs-closure-inventory-fix  
branch=agent/run-20260921-fvs-closure-v1/inventory-fix  
base_sha=9b1daee7d15e59264c4ce4f527e1244e521896c3  
write_mode=CANDIDATE_WRITE  
allowed_write_paths=src/vip_fvs/coordinator.py,tests/gate3/test_fvs_synthetic.py,tests/vip_fvs/integration/test_vertical_slice.py,docs/agent-runs/run-20260921-fvs-closure-v1/lanes/inventory_fix_isolated.md

## Change

Added the real local module `tests/gate3/test_fvs_synthetic.py` to the Gate-3
load-bearing inventory. The synthetic coordinator now executes each discovered
`tests/gate3/test_*.py` module through a local pytest subprocess and derives its
attempt-bound module record, including return code and stdout/stderr digests.
The former `fvs.synthetic.local` placeholder is removed. This makes the CFR
synthetic path's `expected_module_inventory` and persisted execution records
agree without weakening `gate3.receipt`; no provider, network, model download,
real-media, or export path is introduced.

## Verification

- `PYTHONPATH=src uv run --with pytest==8.3.3 python -m pytest tests/gate3/test_fvs_synthetic.py -q` → **1 passed**.
- `PYTHONPATH=src:experiments uv run --with pytest==8.3.3 --with numpy --with pillow python -m pytest tests/vip_fvs/integration/test_vertical_slice.py -q -k 'cfr or readback'` → **2 passed, 1 deselected**.
- Direct CFR synthetic invocation → `all_checks_passed=True`, `m3_would_be_claimable=True`, `m3_blocked_by=None`, module evidence errors empty.
- `PYTHONPATH=src python3 -m py_compile src/vip_fvs/coordinator.py tests/gate3/test_fvs_synthetic.py` → pass.
- `git diff --check` → pass.
- Full `tests/vip_fvs` with temporary pytest/numpy/Pillow environment: **40 passed, 2 failed**. Both failures are the pre-existing/intentional VFR fail-closed expectation mismatch in `test_cli_acceptance.py` and `test_vertical_slice.py`: the VFR discriminating control is not the selected candidate, so receipt remains `m3_would_be_claimable=False` with `DISCRIMINATING_CONTROL_DIGEST_NOT_SELECTED_CANDIDATE`. CFR tests pass.

## Follow-up: VFR public-slice semantics

The public local synthetic result now distinguishes local temporal execution from
Gate-3 claimability. CFR remains successful only when `m3_would_be_claimable` is
true. VFR reports `receipt_status=PASS` and `all_checks_passed=True` when its
measured temporal/verifier/QC/manifest chain passes, while the embedded receipt
continues to report `gate3_claimability_status=NOT_CLAIMABLE`, the authoritative
`m3_blocked_by`, and `NOT_OBSERVED` for Gate-3 promotion of the VFR candidate.
Export remains ineligible.

Follow-up verification:

- Full FVS suite with temporary pytest/numpy/Pillow environment: **42 passed**.
- Gate-3 synthetic module: **1 passed**.
- `py_compile` and `git diff --check`: pass.

## Runtime probe follow-up

The coordinator now invokes each inventoried module's standalone deterministic
probe through `sys.executable -c` and `runpy`, rather than assuming that the
runtime interpreter has pytest installed. `test_fvs_synthetic.py` exposes
`run_deterministic_probe()` and retains its pytest test for suite coverage; the
persisted module name remains `test_fvs_synthetic` and the subprocess return
code/stdout/stderr remain the execution evidence.

Runtime verification:

- Full FVS suite: **42 passed**.
- Gate-3 synthetic pytest module: **1 passed**.
- CLI CFR/VFR acceptance: **2 passed**.
- `py_compile` and `git diff --check`: pass.

## Verdict

INTEGRATION_READY: CFR M3 claimability is inventory-derived; VFR local temporal
success is exposed without hiding its authoritative Gate-3 non-claimability.
