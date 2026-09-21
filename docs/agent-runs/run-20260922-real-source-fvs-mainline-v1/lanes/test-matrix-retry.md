# Lane test-matrix-retry — focused certification test map

## Identity and preflight

- Run: `run-20260922-real-source-fvs-mainline-v1`
- Lane: `test-matrix-retry`
- Worktree: `/private/tmp/goal-real-fvs-test-matrix`
- Branch: `agent/run-20260922-real-source-fvs-mainline-v1/test-matrix`
- Base/head at preflight: `aed09ca6404c20609d6d14bd11e46e8392254fb9`
- Write mode: `REVIEW_ONLY`; assigned write path is this memo only.
- Effective model/reasoning: `gpt-5.6-luna / medium`
- Preflight status: clean worktree; declared branch and `HEAD` both resolved to
  the required base SHA.

The remediation test observations below were run read-only from a temporary
detached worktree at remediation head
`29d79d0c5ea63fe1fe1fe0096d92d862b9d9d504`; no product files or real-source
artifacts were changed.

## Deterministic environment

Use the repository-local source roots and ephemeral test dependencies; do not
install or modify repository lockfiles:

```sh
export PYTHONPATH=.:src:experiments
uv run --with pytest --with numpy --with Pillow python -m pytest -q <paths>
```

The generated-media adapter integration test additionally requires local
`ffmpeg` and `ffprobe`. It is permitted to use only generated disposable media;
it must not be replaced by a real owner/archive source run for certification.

## Focused and relevant suites

Run these as separate evidence-bearing commands on the integrated candidate:

```sh
# Functional vertical slice: unit, integration, and adversarial contracts.
PYTHONPATH=.:src:experiments uv run --with pytest --with numpy --with Pillow \
  python -m pytest -q tests/vip_fvs/unit tests/vip_fvs/integration tests/vip_fvs/adversarial

# Explicit adapter/receipt/verifier seam (quick failure-localizing subset).
PYTHONPATH=.:src:experiments uv run --with pytest --with numpy --with Pillow \
  python -m pytest -q \
  tests/vip_fvs/unit/test_local_preview.py \
  tests/vip_fvs/unit/test_real_preview_receipt.py \
  tests/vip_fvs/unit/test_real_receipt.py \
  tests/vip_fvs/integration/test_local_preview_real_tools_generated.py \
  tests/vip_fvs/integration/test_real_preview_cli.py \
  tests/vip_fvs/adversarial/test_real_preview_verifier_qc.py \
  tests/vip_fvs/adversarial/test_receipt_qc_fail_closed.py \
  tests/vip_fvs/adversarial/test_real_cli_isolation.py

# Gate-0 and Gate-3 regression surface retained by mainline.
PYTHONPATH=.:src:experiments uv run --with pytest --with numpy --with Pillow \
  python -m pytest -q tests/gate0 tests/gate3

# Persistent local-index regression surface, with the torch-dependent module
# made explicit as an environment exclusion (see below).
PYTHONPATH=.:src:experiments uv run --with pytest --with numpy --with Pillow \
  python -m pytest -q \
  experiments/persistent_local_index/tests \
  --ignore=experiments/persistent_local_index/tests/test_embedding.py
```

Measured at the remediation head:

| command surface | result |
| --- | --- |
| `tests/vip_fvs/unit tests/vip_fvs/integration tests/vip_fvs/adversarial` | **254 passed** |
| `tests/gate0 tests/gate3` | **180 passed** |
| persistent-index tests excluding `test_embedding.py` | **160 passed, 10 skipped** |
| explicit repository tests plus persistent-index tests, excluding `test_embedding.py` | **594 passed, 10 skipped** |

The 254-test FVS result includes the actual local-tool generated-media adapter
test. It is technical/generated-media evidence only, not visual or audio
evidence and not a real-source execution claim.

## Environment exclusions and interpretation

1. `experiments/persistent_local_index/tests/test_embedding.py` imports
   `torch` at execution time. In the available environment, five of its tests
   fail with `ModuleNotFoundError: No module named 'torch'`; this is an
   environment limitation, not a passing result. Keep the file excluded only
   with this recorded reason. Do not install/download model or torch packages
   during this mainline certification.
2. Ten persistent-index tests skip because inherited synthetic fixtures are
   absent: nine report missing `/tmp/opt_media/cfr.mp4` and one reports missing
   `/tmp/opt_media/vfr.mp4`. These are optional historical fixture skips; the
   candidate must report them as skips, not relabel them as passes. The
   deterministic persistent-index tests remain covered by the explicit command
   above.
3. Generated-media tests may skip if either local `ffmpeg` or `ffprobe` is
   unavailable. On a certification host where either is absent, record the
   exact binary absence and mark the generated-media surface `NOT_OBSERVED`; do
   not substitute a provider, network, model, or owner media execution.
4. No real-source preview rerun, production render/export, cloud/provider call,
   model download, or archive-media access is part of this matrix. Existing
   persisted real-preview evidence can be inspected read-only by a separate
   provenance lane, but it cannot turn these tests into fresh execution proof.

## Mainline certification ordering

1. Run the focused FVS suite and the explicit adapter/receipt/verifier subset;
   collect failures without changing test behavior.
2. Run Gate-0/Gate-3 regressions and the persistent-index command with the
   exclusions above.
3. Run the explicit full test command (all `tests/` plus
   `experiments/persistent_local_index/tests`, excluding only the documented
   torch module) and preserve the exact pass/skip/failure summary.
4. Run `bash scripts/verify-workspace.sh` from the canonical main checkout
   after integration. Its branch, reference-pack, prototype `.env.local`, and
   pre-existing source-boundary checks must be reported separately from the
   product-test result; do not “fix” baseline failures by mutating unrelated
   files. Run the tracked-secret audit portion and require no credential match.
5. If any test fails outside the two documented environment classes, stop the
   certification claim and route the failure to remediation. A clean result is
   a test result with explicit exclusions, not an unqualified “full suite
   passed” statement.

## Verdict

`TEST_MATRIX_MAPPED_AND_RETRY_VERIFIED` — the relevant FVS, Gate-0/Gate-3,
persistent-index, adapter-bound generated-media, and adversarial surfaces have
deterministic commands and measured outcomes. The only observed exclusions are
the missing optional `torch` dependency and the two missing inherited synthetic
media fixture paths documented above.
