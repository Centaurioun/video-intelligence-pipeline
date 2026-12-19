# Historical Test Exceptions Classification (All 16 CP07 Residual Failures)

- **Audit:** `VIP-INDEPENDENT-OPERATIONAL-AUDIT-01`
- **Workstream:** D (`prod-audit`)
- **Audited candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Audited candidate tree:** `7ed9a9a3f78b934727be5525735d56d38fac2ebb`
- **Authoritative historical source:** `docs/agent-runs/2026-12-19-codex-personal-product/CP07_AUDIT.md:14` and `CP08_QUALIFICATION.md:34`
- **Reproduction command used (offline, zero model inference, zero real media, zero network):**
  `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:. TMPDIR=/tmp/vip_aud_d <USER_HOME>/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -q --no-header --tb=line --ignore=tests/gate2/unit/test_verify.py tests/gate1/integration/test_generated_cli.py tests/gate2/ tests/scripts/test_bounded_admission_workflow_contract.py`
  - Observed result in this sparse worktree: **17 failed, 781 passed** (16 exact CP07 residual historical failures + 1 `PYTHONPATH` omission `test_e05_verifier_and_refused_receipt_block_recovery_before_tail_or_c04` which **passed** immediately with `PYTHONPATH=src:.:experiments`).
  - **Discrepancy noted honestly:** `tests/gate2/unit/test_verify.py` also fails **at collection time** (module-level `resolve_contract_fingerprints(REPO_ROOT)` at line 27) due to the same absent `F01` commit `345f9526d54f4fbd582c15f4b0f613bc8ab3996e` (`ProvenanceError`), which is why CP07's count of **16** excludes `test_verify.py` collection.

## Summary by Classification

| Classification | Count | Exceptions |
|---|---:|---|
| Missing historical prerequisite (absent `.venv-gate0` hardcoded path) | 6 | `HTE-01` – `HTE-06` |
| Missing historical prerequisite (absent `F01`/`F02` Git commits) | 6 | `HTE-10` – `HTE-15` |
| Missing historical prerequisite (sparse checkout omits tracked `H3-F03` files) | 3 | `HTE-07` – `HTE-09` |
| Stale expectation (workflow smoke block intentionally updated after PR #258) | 1 | `HTE-16` |
| **Total CP07 residual historical failures** | **16** | |
| Genuine current product defect | 0 | — |
| Actual regression in VIP Discovery product code | 0 | — |

> **Scope note:** All 16 historical exceptions live in archived Gate 1, Gate 2, or PR #258 CI-contract tests. **None** of the 16 failures exercises the current `personal-desktop` / `personal-mcp` product code, and **none** indicates an active regression in `d63a8e726`.

---

## Individual Classification Table (16 / 16)

| ID | Exact Test Node | Observed Failure at `d63a8e726` | Classification | Notes / Evidence |
|---|---|---|---|---|
| `HTE-01` | `tests/gate1/integration/test_generated_cli.py::test_generate_fixtures_emits_requested_generated_catalog` | `FileNotFoundError: '<USER_HOME>/Repos/video-intelligence-pipeline/.venv-gate0/bin/python'` | Missing historical prerequisite | Line 15 hardcodes absent `.venv-gate0` path instead of `sys.executable`. CP07 reports in-memory substitution passed all 6. |
| `HTE-02` | `tests/gate1/integration/test_generated_cli.py::test_run_generated_writes_verifiable_artifact_closure_and_safe_claims[positive_one_axis]` | Same `FileNotFoundError` (`.venv-gate0/bin/python`) | Missing historical prerequisite | Same root cause as `HTE-01`. |
| `HTE-03` | `tests/gate1/integration/test_generated_cli.py::test_run_generated_writes_verifiable_artifact_closure_and_safe_claims[partial_coverage]` | Same `FileNotFoundError` (`.venv-gate0/bin/python`) | Missing historical prerequisite | Same root cause as `HTE-01`. |
| `HTE-04` | `tests/gate1/integration/test_generated_cli.py::test_run_generated_writes_verifiable_artifact_closure_and_safe_claims[tie_no_superiority]` | Same `FileNotFoundError` (`.venv-gate0/bin/python`) | Missing historical prerequisite | Same root cause as `HTE-01`. |
| `HTE-05` | `tests/gate1/integration/test_generated_cli.py::test_verify_generated_accepts_synthetic_run_and_states_readiness_only` | Same `FileNotFoundError` (`.venv-gate0/bin/python`) | Missing historical prerequisite | Same root cause as `HTE-01`. |
| `HTE-06` | `tests/gate1/integration/test_generated_cli.py::test_real_mode_refuses_before_creating_requested_output_path` | Same `FileNotFoundError` (`.venv-gate0/bin/python`) | Missing historical prerequisite | Same root cause as `HTE-01`. |
| `HTE-07` | `tests/gate2/integration/test_scale_restart_decision.py::test_receipt_binds_exact_dependencies_and_synthetic_scope` | `FileNotFoundError: .orchestration/remaining-work/runs/H3-F03/measurement/metrics-001/measurement.json` (in sparse checkout) | Missing historical prerequisite (environment / sparse checkout) | File **is tracked in Git** (added in `14b1419b8`), just omitted from sparse worktrees. Does not call `resolve_accepted_heads`; in CP07's non-sparse tree-13 projection these 3 passed or were grouped with the 9 Gate 2 failures. |
| `HTE-08` | `tests/gate2/integration/test_scale_restart_decision.py::test_only_carried_metrics_are_measured_and_unavailable_metrics_are_explicit` | Same missing tracked `H3-F03/measurement/metrics-001/measurement.json` | Missing historical prerequisite (environment / sparse checkout) | Same as `HTE-07`. |
| `HTE-09` | `tests/gate2/integration/test_scale_restart_decision.py::test_workload_bounds_and_freeze_are_recorded_before_measurements` | Same missing tracked `H3-F03/measurement/metrics-001/measurement.json` | Missing historical prerequisite (environment / sparse checkout) | Same as `HTE-07`. |
| `HTE-10` | `tests/gate2/integration/test_scale_restart_decision.py::test_rebuilt_metrics_003_binds_git_objects_frozen_preregistration_and_exact_carriers` | Missing `H3-F03/measurement/metrics-003/measurement.json` in sparse checkout **AND** calls `resolve_accepted_heads(REPO_ROOT)` (line 87) | Missing historical prerequisite (absent Git commits) | `git cat-file -t` confirmed `F01=345f9526d54f4fbd582c15f4b0f613bc8ab3996e` (tree `daea7e43...`) and `F02=d8c42ba7c276e8df86991904efaf0dc09ed5fd01` (tree `720459d5...`) are absent from the local Git object store. |
| `HTE-11` | `tests/gate2/integration/test_synthetic_run_execution.py::test_bounded_run_measures_every_preregistered_metric` | `gate2.verify.ProvenanceError: accepted F01 commit cannot be resolved` (`src/gate2/verify.py:156`) | Missing historical prerequisite (absent Git commits) | Same absent `F01` commit `345f9526d54f4fbd582c15f4b0f613bc8ab3996e` (verified directly). |
| `HTE-12` | `tests/gate2/integration/test_synthetic_run_execution.py::test_interruption_resumes_from_journal_without_duplicate_writes` | Same `AssertionError` at `test_synthetic_run_execution.py:54` (`accepted F01 commit cannot be resolved`) | Missing historical prerequisite (absent Git commits) | Calls shared `_run()` helper (`runner.execute_and_emit` -> `resolve_accepted_heads`). |
| `HTE-13` | `tests/gate2/integration/test_synthetic_run_execution.py::test_integrity_verification_detects_tampered_artifacts` | Same `AssertionError` at `test_synthetic_run_execution.py:54` | Missing historical prerequisite (absent Git commits) | Same shared `_run()` helper -> `resolve_accepted_heads`. |
| `HTE-14` | `tests/gate2/integration/test_synthetic_run_execution.py::test_repeated_runs_reproduce_identity_but_not_wall_clock` | Same `AssertionError` at `test_synthetic_run_execution.py:54` | Missing historical prerequisite (absent Git commits) | Same shared `_run()` helper -> `resolve_accepted_heads`. |
| `HTE-15` | `tests/gate2/integration/test_synthetic_run_execution.py::test_cli_run_executes_and_reports_disposition` | `AssertionError: gate2: accepted F01 commit cannot be resolved` (`test_synthetic_run_execution.py:187`) | Missing historical prerequisite (absent Git commits) | CLI invocation hits `resolve_accepted_heads`. |
| `HTE-16` | `tests/scripts/test_bounded_admission_workflow_contract.py::test_existing_synthetic_smoke_selection_is_unchanged` | `AssertionError: assert 'cb8e33f49382c82d74050e1f740c6f934548efe50a59357bc80c9c83c15885fc' == '65d561498cfe64554f4cbb7bb55fbb0824d1d3bb28a462b3f300bb337237af7a'` (line 57) | Stale expectation | PR #258 pin expects the historical `.github/workflows/python-synthetic-smoke.yml` block hash; later CI commits (`d4a91a01f`, `26676b9b1`) updated that workflow block to exercise new contract/refusal tests. Observed SHA-256 matches `CP07_AUDIT.md:14` byte-for-byte. |

---

## Additional Reconciliations (Distinct from the 16 CP07 Exceptions)

1. **`tests/gate2/unit/test_verify.py` (collection-time failure, NOT counted inside CP07's 16):** Fails at import/collection time (line 27) via module-level `resolve_contract_fingerprints(REPO_ROOT)` because `F01=345f9526d54f4fbd582c15f4b0f613bc8ab3996e` is absent locally (also throws `ProvenanceError`). Same classification: **Missing historical prerequisite (absent Git commits)**.
2. **`tests/gate2/integration/test_recovery_apparatus.py::test_e05_verifier_and_refused_receipt_block_recovery_before_tail_or_c04`:** Failed with `ModuleNotFoundError: No module named 'persistent_local_index'` when `experiments` was omitted from `PYTHONPATH`; **passed (1 passed in 0.12s)** with `PYTHONPATH=src:.:experiments`. **Environment/invocation prerequisite only** (not a defect or exception).
3. **Earlier RC01 campaign counts (distinct historical ledger):** `docs/agent-runs/2026-12-19-antigravity-teamwork/LEDGER.md:38` cites an earlier `8 documented d8cf5ab9 baseline exceptions` and `7 skipped` Swift tests. Those are a separate historical baseline snapshot from prior campaigns and should not be conflated with the 16 CP07 residual historical failures classified above.
4. **Unrelated `test_explicit-checkpoint rollback` skip (`STATUS.md:16`):** Noted separately in `STATUS.md` as skipped during the RUL-435 selected 223-test run (`NOT_OBSERVED` in this read-only slice).

## Recommended Disposition Policy

- Do **not** rewrite Gate 1/2 historical pins or forge missing `F01`/`F02` commits.
- Keep all 16 exceptions quarantined in historical/CI-contract scope, separate from the active VIP Discovery product verification denominator.
- If a future Owner-authorized CI hygiene pass cleans up tests, the lowest-risk change is replacing the hardcoded `.venv-gate0` path in `tests/gate1/integration/test_generated_cli.py:15` with `Path(sys.executable)` and updating `EXPECTED_ORIGINAL_SMOKE_BLOCK_SHA256` only under explicit PR #258/CI owner authorization.
