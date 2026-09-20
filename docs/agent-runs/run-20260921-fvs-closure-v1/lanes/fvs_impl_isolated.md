# FVS closure implementation lane

- Run/lane: `run-20260921-fvs-closure-v1` / `fvs_impl_isolated`
- Branch: `agent/run-20260921-fvs-closure-v1/implementation`
- Base SHA: `3cbf7d89a6637d8eca8ed2e794bcb25f8c06b35f`
- Effective model/reasoning: `gpt-5.6-luna` / `medium` (Luna Medium)
- Exclusive write paths: `src/vip_fvs/coordinator.py`, `tests/vip_fvs/integration/test_vertical_slice.py`, this lane memo

## Root-cause reproduction

The pre-fix coordinator directly called `gate3.refinement.refine` on a newly
created `root/measured.synthetic.mp4`, then wrote a hand-authored manifest and
receipt. The retrieval hit and Gate-0 inventory therefore did not name the
source-native refinement path, and persisted success was not re-derived from a
persisted Gate-3 verifier report or receipt-owned checks. The scoped integration
test had no assertion against either defect.

The focused runtime reproduction could not reach the FVS service in this host:
the repository Python has neither `pytest` nor `Pillow` (the persistent-index
adapter imports Pillow). This is an environment dependency limitation, not a
test result. Static reproduction and source inspection were completed at the
specified base SHA.

## TDD / implementation

Added integration assertions requiring:

1. no `measured.synthetic.mp4` output;
2. a source-native refinement path; and
3. PASS statuses for persisted verifier-report, QC, and manifest
   re-derivation.

The coordinator now:

- materializes the deterministic synthetic decoder seam as
  `inventory/source-native/source-native.mp4` under the run’s inventory chain;
- invokes `vip_fvs.refinement_adapter.refine_retrieval_candidate`, which
  re-hashes before/after and delegates timing authority to Gate-3;
- derives the refinement evidence digest using Gate-3 authority semantics;
- persists a Gate-3 `run_verification` report and consumes it through
  `gate3.receipt.verify_verifier_report`;
- recomputes technical QC from the authoritative attestation/support record;
- persists the run manifest through `gate3.runmanifest.persist_run_manifest`,
  reads it back, and checks its source-native digest binding; and
- makes receipt and `all_checks_passed` fail closed on any of those checks.

The original descriptor remains immutable and its digest remains the public
Gate-0 source digest. The measured source-native digest is retained separately
as `source_native_content_digest`; no nominal-FPS shortcut is introduced.

## Verification

- `python3 -m py_compile src/vip_fvs/coordinator.py tests/vip_fvs/integration/test_vertical_slice.py`: PASS
- `git diff --check`: PASS
- Direct Gate-3 source-native adapter/refinement/QC smoke (stdlib-only path): PASS (`binding=True`, verifier `AGREE`, QC `PASS`)
- Focused pytest: NOT_OBSERVED; `pytest` is unavailable, and the FVS retrieval import additionally requires unavailable Pillow.

## Verdict

`CANDIDATE_READY_WITH_ENVIRONMENT_TEST_BLOCKER` — implementation and
regression assertions are committed; parent integration must rerun the focused
FVS tests in an environment with the repository’s declared numerical/image
dependencies and inspect the resulting persisted artifacts.

