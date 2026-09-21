# Lane g-regression-map

## Preflight

```text
repository_root=/Users/yusuf/.codex/worktrees/real-fvs-g-regression-map/video-intelligence-pipeline
worktree_path=/Users/yusuf/.codex/worktrees/real-fvs-g-regression-map/video-intelligence-pipeline
branch=agent/run-20260921-real-source-fvs-implementation/g-regression-map
base_sha=b1784038e3f5a3e648ce5c8d5470c41fd286e2a9
head_sha=b1784038e3f5a3e648ce5c8d5470c41fd286e2a9
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260921-real-source-fvs-implementation/lanes/g-regression-map.md
```

Effective model/reasoning: `gpt-5.6-luna` / `medium`.

## Scope

Map the implementation packet's required regression and verification commands to
the current repository test paths. Do not install dependencies or modify product
files. The packet/run-specific files were not present at this frozen base, so the
authoritative Gate-0 matrix and current FVS/real-pilot evidence are used as the
available verification surface.

## Verification map

| Verification intent | Current command/path | Baseline at `b1784038` | Packet note |
|---|---|---|---|
| FVS + Gate-3 regression | `PYTHONPATH=src:experiments:. uv run --with pytest==8.3.3 --with numpy --with Pillow python -m pytest tests/vip_fvs tests/gate3/test_fvs_synthetic.py -q` | **84 passed** | Primary `src/vip_fvs/*` regression: source, retrieval, temporal/refinement, editorial, receipt/QC, CLI, and adversarial paths. |
| Gate-0 contract regression | `PYTHONPATH=src uv run --with pytest==8.3.3 python -m pytest tests/gate0 -q` | **179 passed** | Required because FVS source binding delegates inventory/policy/identity to Gate-0. |
| Persistent local-index regression | `PYTHONPATH=src:experiments:. uv run --with pytest==8.3.3 --with numpy --with Pillow python -m pytest experiments/persistent_local_index/tests -q` | **174 passed, 5 failed, 10 skipped** | Five failures are `ModuleNotFoundError: torch` in embedding/session tests. No dependency installation or product edit was performed. |
| Gate-0 synthetic verifier | `python3 scripts/verify-gate0.py --synthetic-only --deny-network --schemas --foreign-keys --artifact-count=13 --secrets --redaction --prohibited-artifacts --no-provider` | **Exit 30**: `--candidate-root` required; other printed checks PASS | Packet command must provide its generated candidate root; this invocation is a precondition failure, not an implementation verdict. |
| Workspace verifier | `bash scripts/verify-workspace.sh` | **Exit 1**, four baseline failures | Non-main branch, reference-pack integrity, prototype `.env.local`, and unauthorized `src/vip_fvs/coordinator.py`; do not repair in this lane. |
| Syntax smoke | `PYTHONPATH=src:experiments:. python3 -m compileall -q src/gate0 src/gate3 src/vip_fvs experiments/persistent_local_index` | Recommended fast check | Not a replacement for pytest. |

## Current test ownership map

- Source identity/inventory/custody: `tests/vip_fvs/unit/test_source_adapter.py`, `tests/vip_fvs/integration/test_local_semantic_synthetic.py`, and `tests/gate0/integration/test_inventory_policy.py`.
- Local semantic identity/no-fallback: `tests/vip_fvs/unit/test_local_semantic.py`, `tests/vip_fvs/adversarial/test_local_semantic_identity.py`, persistent `test_model_space.py`, `test_local_model.py`.
- Retrieval/index/query: `tests/vip_fvs/unit/test_retrieval_adapter.py`, `tests/vip_fvs/integration/test_local_semantic_synthetic.py`, persistent `test_indexer.py`, `test_search.py`, `test_search_materialization.py`.
- Source-native temporal/refinement: `tests/vip_fvs/unit/test_refinement_adapter.py`, `tests/vip_fvs/adversarial/test_temporal_authority.py`, `tests/vip_fvs/integration/test_vertical_slice.py`, persistent `test_media_pts.py`, and `tests/gate3/test_fvs_synthetic.py`.
- Provenance/receipt/QC/closure: `tests/vip_fvs/adversarial/test_provenance_authority.py`, `test_receipt_qc_fail_closed.py`, `test_closure_blockers.py`, and `test_vertical_slice.py`.
- CLI contract: `tests/vip_fvs/integration/test_cli_acceptance.py` and persistent `test_cli_e2e.py`.

The authoritative Gate-0 T00-T11 matrix remains in
`docs/plans/2026-09-12-gate0-implementation.md:155-193`; packet-specific command
deltas and new real-source test paths are `NOT_OBSERVED` at this frozen base.

## Known baseline boundaries

1. FVS + Gate-3 synthetic regression is green at 84 tests; Gate-0 is green at
   179 tests.
2. Persistent-index tests are not fully runnable without `torch`; the exact five
   failures are import-time failures in `test_embedding.py`. This is an
   environment baseline, not a packet regression.
3. Real source/model execution, network-denial observation, and model feasibility
   are not re-run here. The real-pilot report is bounded prior evidence only and
   does not authorize archive/general execution.
4. No dependencies were installed and no product files were edited.

## Verdict

`COMPLETE — REGRESSION_MAP_READY`: the 84-test FVS/Gate-3 suite plus 179-test
Gate-0 suite are the minimum green regression surface for this packet. Persistent
embedding remains environment-blocked by absent `torch`, and packet-specific
real-source verification paths remain `NOT_OBSERVED` until the parent supplies
or creates them. No scope widening is recommended.
