# Whole-branch re-review — functional vertical slice milestone

## Envelope

- Run: `run-20260921-functional-vertical-slice-milestone`
- Lane: `WHOLE_REREVIEW`
- Effective settings: GPT-5.6 Luna / Medium (task-contract setting; no separate runtime metadata was exposed)
- Review worktree: `/Users/yusuf/Repos/fvs-whole-rereview`
- Reviewed head: `3d624cd1315999ae024be44e560b84edecff9bbc`
- Base: `c3c7420dd14004451ef6d827369ad72176065972`
- Write mode: memo only

## Verdict

`NEEDS_WORK`

The two targeted regressions are addressed: the successful synthetic path now calls
the Gate-0 inventory boundary, and omission of `--fake-embedder` fails closed. The
milestone remains blocked by one load-bearing functional-boundary issue.

## Re-checked findings

### RESOLVED — Gate-0 inventory invocation and basic provenance

`SyntheticVerticalSliceServices.run` now calls `inventory_source(...)` with a
`PolicyDecision`, and the run output exposes the resulting source digest, logical
revision id, inventory digest, policy decision reference, and preserved custody
state. The CLI run creates Gate-0 `policy_decisions.jsonl`, `source_manifest.json`,
and `discovery_authorizations.jsonl` under the run directory. The source remains
byte-identical after execution.

### RESOLVED — no-fake CLI fail-closed

`run_vertical_slice` rejects `fake_embedder=False` before service execution. A
fresh subprocess invocation without `--fake-embedder` returned exit code 1 and
`{"all_checks_passed": false, "error": "real embedder/model path is not configured; use --fake-embedder for local synthetic runs"}`.

### BLOCKING_FUNCTIONAL — concrete service still bypasses the implemented slice

`src/vip_fvs/coordinator.py:68-125` still constructs the retrieval hit,
candidate, measured refinement, editorial decision, edit plan, render,
verification, QC, and receipt dictionaries directly. It does not invoke the
implemented `retrieval_adapter`, `refinement_adapter`, `editorial_plan`, or the
Gate-3 render/verify/QC/receipt owners. The successful CLI output therefore
contains a fabricated `generation_id`/`space_id`, a one-field hit, and locally
asserted PASS records; it does not demonstrate persistent-index generation and
search, Gate-3 ingress/refinement, editorial-plan validation, independent
verification, or digest-bound receipt validation. The Gate-0 call is real but is
not sufficient to make the public vertical slice an end-to-end implementation.

Suggested correction: route the concrete local/synthetic service through the
five implemented adapters and Gate-3 owners in dependency order, retaining
synthetic seams only for explicitly permitted embedder/media boundaries. Persist
the returned attempt/generation/provenance and owner-produced artifacts, then
have the receipt verifier re-derive the source/render/manifest bindings before
claiming `all_checks_passed`.

## Verification

- `PYTHONPATH=experiments:src:. uv run --with pytest==8.3.3 --with numpy --with Pillow python -m pytest tests/vip_fvs -q` — **40 passed**.
- `PYTHONPATH=experiments:src:. uv run --with numpy --with Pillow python -m compileall -q src/gate0 src/gate3 src/vip_fvs experiments/persistent_local_index` — **PASS**.
- No-fake CLI subprocess acceptance — **exit 1 / explicit fail-closed error**.
- `git diff --check c3c7420dd14004451ef6d827369ad72176065972..HEAD` — **FAIL** on pre-existing lane-memo/test EOF/trailing-whitespace evidence (B, D, E, M, and `test_refinement_adapter.py`); no production-source whitespace finding.

## Handoff

STATUS=NEEDS_WORK
VERDICT=BLOCKING_FUNCTIONAL
HEAD=3d624cd1315999ae024be44e560b84edecff9bbc
BASE=c3c7420dd14004451ef6d827369ad72176065972
TESTS=FVS 40 passed; compileall PASS; no-fake CLI exit 1
BLOCKERS=concrete service bypasses implemented adapters and Gate-3 owners; green CLI does not prove the approved end-to-end slice
