# R1A-ATTEST lane memo

- run: `run-20260912-issue13-residual`
- lane: `r1-attestation`
- base: `b4c7b724bc88344bc1d326cf82c23022e2e926c4` (`CONTRACT_FREEZE_SHA`)
- model: effective `gpt-5.6-luna`, reasoning `medium`
- status: `PASS` for bounded synthetic/static implementation

## Implemented

Added `gate0.launcher_attestation` as the single launcher-policy authority. It
materializes the approved argv, derives mount policy from that argv, performs
exact template/config-bound digest validation, provides canonical closed
attestation encode/decode, injectable binary probing, and four typed sentinel
ledger projections. The launcher shell is now a thin fail-closed entrypoint
delegating to the helper; no fallback or network probe was added. Preflight can
ingest canonical transport and rejects malformed/open/tampered attestations.
Approved policy digests are pinned in config and golden config.

## Verification

```text
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_config.py tests/gate0/integration/test_preflight_egress.py -q
20 passed
git diff --check: PASS
```

`/usr/bin/bwrap` and `/usr/bin/python3.11` are unavailable on this host:
`HOST_PROCESS_BOUNDARY=NOT_OBSERVED`. No real archive/media/provider execution
was attempted.

## Changed paths

`config/gate0/default.json`, `scripts/gate0-run.sh`,
`src/gate0/launcher_attestation.py`, `src/gate0/stages/preflight.py`,
`tests/gate0/fixtures/golden/config.json`, `tests/gate0/unit/test_config.py`.

## Handoff

Candidate commit is the commit containing this memo. Main agent must verify the
commit and changed-path exclusivity before dispositioning `INTEGRATED`.
