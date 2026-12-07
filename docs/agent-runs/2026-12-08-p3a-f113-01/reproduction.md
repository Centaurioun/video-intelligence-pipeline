# F113-01 Reproduction Evidence

- Lane: `VIP07-P3A-ACCEPTANCE-113A`
- Candidate branch/base: `codex/vip07-p3a-acceptance-113a` at `b5160853ae3d83f3911db61a7b1fe26cc9ca31f8`; base tree `a4423ef458858fe1c51f7e4f27cd0c3f94620a58`.
- Composed snapshot: `/Users/yusuf/.codex/worktrees/p3-core-109a/video-intelligence-pipeline`, HEAD `c75affd0e5028fab24b50309df1766c35f6e725b`, tree `03efc7ab3f0a3a3b80e4d0dcb97de4bb588fb62f`.
- Snapshot status both before and after reproduction: `M src/vip_fvs/video_serving.py`, `M tests/vip_fvs/unit/test_video_serving.py`, `?? docs/agent-runs/2026-12-08-p3-core-109a/`.
- Frozen test file SHA-256 before and after: `67e9f89051eab5ab0cb9753e50878b6b7c37ef990749b4ccd68b89c2bc84969e`.
- Serving source SHA-256 before and after: `993f323dce3264c90ec22a0ff9b7749d7511be8e2c040dd4cae8b4fd72301d37`.
- Persistence source SHA-256 before and after: `cd03c956a5e11b7ab256c690ae6453fbdb8c18e40a1e86753758152a663ece41`.
- Effective test environment: existing Python 3.13 virtualenv at `/Users/yusuf/.codex/worktrees/vip07-p5-101a-compatibility-closure/video-intelligence-pipeline/.venv`, pytest 8.3.3. No install performed.
- Command: `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:experiments /Users/yusuf/.codex/worktrees/vip07-p5-101a-compatibility-closure/video-intelligence-pipeline/.venv/bin/python -m pytest -p no:cacheprovider --basetemp=/tmp/vip07-p3a-f113-01-repro-20261208 tests/vip_fvs/integration/test_video_reference_retrieval.py -q`
- Result: exit 1, `1 failed, 1 passed in 0.13s`; failing assertion at line 326 raised `AttributeError: 'AdmissionTrustExpectation' object has no attribute 'expected_admission_receipt_sha256'. Did you mean: 'admission_receipt_sha256'?`.
- Field confirmation: the composed snapshot and committed c75 source both define `AdmissionTrustExpectation.admission_receipt_sha256` (not the misspelled expected-prefixed property). The acceptance fixture independently computes `expected_admission_digest` from its admission receipt, supplies it to the trust expectation, publishes admission, and compares the reader's captured expectation against that digest.
- Reproduction modified no files in the composed snapshot. The authorized correction changes only the line 326 assertion to read the existing `admission_receipt_sha256` field.

## Corrected acceptance and compatibility run

- Disposable composition: `/tmp/vip07-p3a-f113-01-composed-20261208`, extracted from c75 (`03efc7ab3f0a3a3b80e4d0dcb97de4bb588fb62f`) with only the preserved P3-C files `src/vip_fvs/video_serving.py` (SHA-256 `993f323dce3264c90ec22a0ff9b7749d7511be8e2c040dd4cae8b4fd72301d37`) and `tests/vip_fvs/unit/test_video_serving.py` (SHA-256 `6a613ecfd160a82b081220ef6509845b53dca1f3eb703244523a873a69f645d4`) overlaid, plus the authorized corrected acceptance test.
- Corrected test file SHA-256: `b22ab540ab1f399b4179aea5142e85ce8a5e23ed1210453c1023622f1f2b9084`.
- The exact `AdmissionTrustExpectation.admission_receipt_sha256` assertion passed in the corrected acceptance module. Its independently computed fixture digest was supplied to `publish_video_admission` and was received unchanged by the captured admitted-reader expectation.
- Command: `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:experiments /Users/yusuf/.codex/worktrees/vip07-p5-101a-compatibility-closure/video-intelligence-pipeline/.venv/bin/python -m pytest -p no:cacheprovider --import-mode=importlib --basetemp=/tmp/vip07-p3a-f113-01-suite-20261208c -q tests/vip_fvs/integration/test_video_reference_retrieval.py tests/vip_fvs/integration/test_video_serving.py tests/vip_fvs/integration/test_video_retrieval_persistence.py tests/vip_fvs/integration/test_mcp_shared_parity.py tests/vip_fvs/integration/test_desktop_shared_retrieval.py tests/vip_fvs/unit/test_video_serving.py tests/vip_fvs/unit/test_video_retrieval.py`
- Result: exit 1, 67 passed and 1 failed in 2.65s. The remaining failure is the later, separate line 357 assertion that `fixture["registry_commitment"]` must not occur in `repr(result)`; the rendered result contains that commitment. No source or assertion change was made for this failure, per the bounded authorization.
- Exact command output is retained in `suite.log`. The composed source snapshot remained unchanged; its initial HEAD/tree/status and source-file hashes are recorded above.

## Captured failure

```text
F.                                                                       [100%]
=================================== FAILURES ===================================
_ test_admitted_video_reference_uses_one_consumption_and_one_captured_revision _
>       assert read_calls[0][1].expected_admission_receipt_sha256 == fixture["admission_digest"]
E       AttributeError: 'AdmissionTrustExpectation' object has no attribute 'expected_admission_receipt_sha256'. Did you mean: 'admission_receipt_sha256'?
tests/vip_fvs/integration/test_video_reference_retrieval.py:326: AttributeError
=========================== short test summary info ============================
FAILED tests/vip_fvs/integration/test_video_reference_retrieval.py::test_admitted_video_reference_uses_one_consumption_and_one_captured_revision
1 failed, 1 passed in 0.13s
```
