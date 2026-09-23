# V3 RED/GREEN evidence

## RED (base)

- `prepare_real_source()` had no call to `refine_retrieval_candidate`.
- `build_real_edit_plan()` consumed `bundle.payload["refinement"]` directly and
  `_construct_real_plan()` temporarily rewired `gate3.plan.is_binding_eligible`.
- `--pilot-authorization` was preserved only as a string policy reference.
- `real_preview_verifier.py` accepted an unmeasured terminal interval when
  `end > start`.

## GREEN (candidate)

- Service call site and persisted artifact: `src/vip_fvs/real_source_service.py`.
- Full-authority resolution and digest/identity checks:
  `src/vip_fvs/real_plan.py`.
- Exact scoped authorization construction/checks:
  `src/vip_fvs/cli.py` and `src/vip_fvs/real_source_service.py`.
- Unsupported tail refusal: `src/vip_fvs/real_preview_verifier.py`.
- `git diff --check` passes and Python bytecode compilation passes with
  `python3 -m compileall -q src/vip_fvs`.

The focused pytest command could not execute in this host because no `pytest`
executable is installed and dependency installation is out of scope; this is
recorded as an environment verification limitation, not as a test pass.
