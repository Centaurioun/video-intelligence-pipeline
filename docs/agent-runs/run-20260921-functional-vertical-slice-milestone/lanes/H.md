# Lane H — coordinator/CLI skeleton

STATUS=COMPLETED
LANE=H
BASE=c3c7420dd14004451ef6d827369ad72176065972
MODEL_REASONING=GPT-5.6 Luna / Medium (effective settings requested by lane contract)

## Scope

Implemented only the assigned public package and skeleton paths:

- `src/vip_fvs/__init__.py`
- `src/vip_fvs/coordinator.py`
- `src/vip_fvs/cli.py`

The stable API is `run_vertical_slice(source, query, index_root, *, fake_embedder=True, scenario="cfr_4s_shape", run_dir=None) -> dict[str, Any]`. The CLI exposes `main(argv)` and `python -m vip_fvs.cli run ...`, with explicit argument validation and one compact JSON result.

The coordinator defines the internal `VerticalSliceServices` protocol and `configure_services(...)` seam. Invocation before the later integration service is wired fails closed with `CoordinatorNotConfigured`; it never emits fabricated success or partial-stage success. The service must return a mapping, and CLI success requires `all_checks_passed is True`.

## Verification

- `PYTHONPATH=src python3 -m compileall -q src/vip_fvs` — PASS.
- CLI smoke with a temporary source and no configured service — emitted JSON fail-closed summary and nonzero status as intended.
- `git diff --check` — PASS.

## Handoff

Commit this lane and cherry-pick the commit onto the FVS integration branch. The later coordinator integration lane should implement a `VerticalSliceServices` object and register it through `configure_services`; no adapter or test paths were modified here.
