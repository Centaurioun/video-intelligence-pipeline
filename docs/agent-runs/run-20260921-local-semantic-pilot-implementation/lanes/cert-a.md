# Whole-branch certification memo — cert-a

- Run/lane: `run-20260921-local-semantic-pilot-implementation/cert-a`
- Branch: `agent/run-20260921-local-semantic-pilot-implementation/cert-a`
- Base reviewed: `08fbc67a0b32a1d6841b70809b904f0395948836`
- Scope: review-only certification against approved design `767b0f1`, implementation plan `528b3a3`, FVS base `48d8889`, and the local-only/offline, authorization, temporal, and provenance boundaries.
- Effective executor: `gpt-5.6-luna`, reasoning `medium` (verified by lane assignment).
- Verdict: **NEEDS_WORK**

## Verification performed

- `PYTHONPATH=src:experiments:. /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest tests/vip_fvs/unit/test_local_semantic.py tests/vip_fvs/unit/test_pilot_authorization.py tests/vip_fvs/unit/test_pilot_report.py tests/vip_fvs/integration/test_local_semantic_synthetic.py tests/vip_fvs/adversarial/test_local_semantic_identity.py experiments/persistent_local_index/tests/test_local_model.py experiments/persistent_local_index/tests/test_embedding.py experiments/persistent_local_index/tests/test_cli_e2e.py -q` — **82 passed**.
- `PYTHONPATH=src:experiments:. /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest tests/vip_fvs experiments/persistent_local_index/tests -q` — **262 passed, 10 skipped**.
- No model, media, provider, network, or egress test was run.

## Findings

### BLOCKING_FUNCTIONAL

1. **Real FVS execution is not wired to a runnable service.** `run_vertical_slice()` adds `local_semantic_runtime` to the service call for real mode (`src/vip_fvs/coordinator.py:386-394`), but both repository-provided service implementations have `run(..., fake_embedder, scenario, run_dir)` signatures and do not accept or consume that argument (`src/vip_fvs/coordinator.py:36-39`, `73-76`). The resulting `TypeError` is converted into `CoordinatorNotConfigured`. Thus the plan's Task 3 real retrieval path cannot execute through the FVS coordinator, even with a checked runtime; the passing tests exercise the lower retrieval seam and synthetic stubs, not coordinator real-mode completion.

2. **The approved local-model contract is not the contract used by the real CLI/runtime path.** The plan requires `LocalModelContract`/`ValidatedLocalModel`, `validate_local_model()`, and `open_local_runtime()` to construct the checked embedding runtime. `experiments/persistent_local_index/local_model.py` instead exposes a different `LocalModelSpec`/`LocalModelHandle` API and its `_load_runtime()` is an unconditional `RuntimeError("LOCAL_MODEL_RUNTIME_UNAVAILABLE")` seam (`local_model.py:19-53`, `146-155`). `experiments/persistent_local_index/cli.py` directly calls `load_session()` and locally rebuilds `SemanticSpace` (`cli.py:38-56`, `59-66`, `112-116`, `128-151`), bypassing the validated model boundary. Consequently the promised model-space/asset revalidation boundary is not the path used for indexing/querying.

### BLOCKING_HARD_BOUNDARY

3. **Real CLI silently permits non-frozen/inferred model identity.** The approved plan explicitly says not to infer model identity from directory names and requires the frozen model contract. Both index and query call `_build_space(..., args.model_identity or Path(args.model_root).name, args.model_revision)` (`cli.py:113`, `130`); `_build_space()` falls back from an empty revision to the weights digest (`cli.py:48`). The parser makes both `--model-identity` and `--model-revision` optional (`cli.py:173-174`, `178-180`). This permits a real run with a directory-name identity and no pinned revision, violating the frozen identity/offline provenance boundary and allowing a generation that is not bound to the approved revision.

4. **CLI real mode bypasses processor/revision validation and immediate pre-open revalidation.** `load_session()` verifies only the weights file before invoking the adapter (`experiments/persistent_local_index/embedding.py:74-96`); processor digest and on-disk revision checks are implemented only in the unused `local_model` compatibility path. Since CLI uses `load_session()` directly, a processor mutation or revision mismatch can proceed to model construction/indexing if weights still match. This is a direct violation of the plan's Review Focus #1 / Task 2 runtime-open boundary.

### DEFERRED_HARDENING

5. **Process-level egress denial is not implemented in this branch.** The adapter sets `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1` and passes `local_files_only=True`, but no OS/process sandbox or transmitted-byte attestation is present. Given the milestone's explicit no-network/no-provider/no-real-media execution boundary, this remains hardening for a separately authorized pilot rather than a reason to run one now; it must not be described as verified egress denial.

### NIT

6. **The full-branch tests do not include an assertion that a built-in coordinator real-mode invocation reaches a service.** Adding that regression after the functional wiring fix would prevent the lower-level seam tests from masking this integration gap.

## Boundary disposition

- No evidence of model download, provider request, cloud egress, protected/archive media execution, or temporal promotion was observed in the certification commands.
- Existing temporal handling remains typed in the reviewed synthetic/adversarial tests; no finding promotes semantic seconds to source PTS/frame coordinates.
- Source-preservation and provenance claims are not accepted as certification of real execution because the real coordinator/CLI path is blocked as above.
- Certification disposition: **REJECTED pending remediation of findings 1–4**. Findings 5–6 may remain deferred only with an explicit non-claim.

