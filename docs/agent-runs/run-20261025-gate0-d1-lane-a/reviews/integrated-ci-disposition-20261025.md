# Gate-0 D-1 integrated CI — failed broad suite and bounded retest disposition (2026-10-25)

**Status:** `BROAD_GATE0_LINUX_CI_FAILED`; `TARGETED_D1_CI_PENDING_AT_RECORD_CREATION`; `SOURCE_PR_NOT_MERGED`.

**Candidate:** PR #189 at preceding CI candidate `f645609f83b667a7b18f7158320a6a7be9528257`. The branch also contains byte-for-byte identical source/test blobs from previously merged #187/#188 (checked against canonical `main@e5246867930d732612d5dc4b5375a4c5118e6db2`); no changes to those modules were made by the integration controller.

## What GitHub actually ran

- [GitHub Actions broad-suite run 40193765335](https://github.com/Centaurioun/video-intelligence-pipeline/actions/runs/40193765335), `python -m pytest -q tests/gate0` on Linux Python 3.11 **failed:** 13 failed, 842 passed, 64 skipped, 168 errors in 36.69 s. Python 3.14 **failed:** 13 failed, 842 passed, 64 skipped, 168 errors in 34.38 s.
- The companion selected smoke run 40193765291 completed successfully. That smoke is not the D-1 suite.
- Logs locate failures mostly in **untouched** `tests/gate0/unit/test_evidence_*.py` / `src/gate0/feasibility/macos_stage_b_*` and `tests/gate0/media/test_bounded_process.py`.
- Independently seen failure causes: `ffprobe is not on PATH` on Ubuntu; frozen Git blob `d3d7a4611e375317e651049bceb345fe0d879744` missing in a shallow checkout; Git anchor `EVIDENCE_REFERENCE_UNRESOLVED` surfacing as `FrozenInstanceError: cannot assign to field '__traceback__'` when a frozen dataclass exception is propagated through contextlib. These failures **appear** runner/baseline-dependent because Lane A/B/C did not change those tests/modules; **a matched identical-main Linux baseline is NOT_OBSERVED**.
- The broad full-Gate0 matrix **does not pass** and **must not** be cited as all-suite verification. No production defect may be dismissed without a matched baseline or independently reproducible root-cause proof.

## Follow-up CI scope (D-1 owner-bounded)

A new PR-head GitHub matrix runs all **six D-1 files** (P-08: four, P-05: one, P-09: one) and four existing frozen Gate-0 contract/identity/attestation/canonical-json tests on Python 3.11 and 3.14. This tests the new behavior and important compatibility without trying to certify unrelated macOS Stage-B resource-dependent tests on Linux.

It is intentionally named **targeted synthetic regression**; it does not replace or mask the broad-suite failed evidence. Logs of each new run, its exact head SHA and all selected test paths must be checked before any integration decision. A future main-line representative/local environment may independently rerun full Gate0; do not silently call Linux broad green.

**Gate authority:** D-1 preparation-only, D-2 inputs pending, D-3 real execution not authorized; no protected media, real archive, actual model weights, external provider, scored experiment or Gate PASS.
