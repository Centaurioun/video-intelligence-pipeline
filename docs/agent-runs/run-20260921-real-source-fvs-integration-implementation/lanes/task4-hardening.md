# Task4 hardening lane

- **Lane:** `task4-hardening`
- **Base:** `f5976c9e`
- **Scope:** harden `HumanDecisionArtifact` persistence and supersession resolution.
- **Status:** `PASS`

## Changes

- New-path supersession now resolves the referenced digest against an existing sealed human-decision JSON artifact in the target directory.
- Resolved prior decisions must share the complete source/refinement/bundle lineage; missing or cross-lineage digests fail closed.
- Decision publication uses exclusive hard-link creation instead of check-then-`os.replace`, so concurrent writers cannot clobber a sealed target. The incumbent is read back after an atomic publication race.
- Added regression tests for missing/cross-lineage supersession and concurrent same-path publishers.

## Verification

```text
PYTHONPATH=src:experiments:. python -m pytest tests/vip_fvs/unit/test_human_decision.py -q
27 passed

PYTHONPATH=src:experiments:. python -m pytest tests/vip_fvs/unit/test_human_decision.py tests/vip_fvs/integration/test_editorial_resume.py tests/vip_fvs/adversarial/test_editorial_authority.py -q
34 passed

git diff --check
PASS
```

## Handoff

- Commit contains implementation, tests, and this memo.
- No real media, provider, model, or network execution was used.
