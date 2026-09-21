# Receipt-fix lane memo

run_id=run-20260921-real-preview-autonomous-remediation-v1
lane_id=receipt-fix
model=gpt-5.6-luna
reasoning=medium
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline
worktree_path=/private/tmp/remediation-receipt-fix
branch=agent/run-20260921-real-preview-autonomous-remediation-v1/receipt-fix
base_sha=abac1e86353c590d69fb592dd8d8a9760bb36b5e
head_sha=69c3b4367f9a01cd2f05a502fdc35c69036f7951
write_mode=CANDIDATE_WRITE
allowed_write_paths=src/vip_fvs/real_preview_receipt.py,src/vip_fvs/cli.py,tests/vip_fvs/unit/test_real_preview_receipt.py,tests/vip_fvs/integration/test_real_preview_cli.py,docs/agent-runs/run-20260921-real-preview-autonomous-remediation-v1/lanes/receipt-fix.md

## Scope and findings

The receipt constructor accepted `SUCCEEDED` records with a failing verifier/QC,
mismatched attempt identities, missing referenced artifacts, or unrelated artifact
digests. The CLI also assigned a verifier attempt suffix, so it could not agree
with the receipt attempt identity.

## Candidate change

- `SUCCEEDED` now requires verifier and technical QC status `PASS`.
- `SUCCEEDED` now requires both attestation attempt IDs to equal receipt
  `attempt_id`.
- `SUCCEEDED` now requires both artifact references to be files and their
  `digest` values to equal SHA-256 of the referenced bytes.
- Receipt building uses referenced artifact byte digests when files exist; failed
  and refused records retain loadability without artifact inspection.
- `preview-real` passes its canonical attempt ID to the verifier.
- Unit tests cover success gates, identity/digest coupling, and loadable failed /
  refused receipts.

## Verification

- `python3 -m py_compile src/vip_fvs/real_preview_receipt.py src/vip_fvs/cli.py tests/vip_fvs/unit/test_real_preview_receipt.py tests/vip_fvs/integration/test_real_preview_cli.py` PASS
- `git diff --check` PASS
- `pytest` unavailable in lane environment (`pytest` command absent; Python has no pytest module), so focused pytest execution is NOT_OBSERVED.

## Verdict

Candidate patch is scoped to receipt validation/building, CLI attempt identity,
and focused tests. No real source or preview was executed.
