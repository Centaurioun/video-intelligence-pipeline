# Runtime/model/PTS review — Stage-B evidence closure

run_id=run-20260913-macos-stage-b-evidence-closure
lane_id=review-runtime
task=Review Python/runtime/model/SigLIP/FFmpeg/PTS and signed repeat-execution evidence; distinguish MEASURED from NOT_OBSERVED.
model=gpt-5.6-luna
reasoning=medium
repository_root=/private/tmp/vip-stage-b-evidence-closure-reviews/runtime
worktree_path=/private/tmp/vip-stage-b-evidence-closure-reviews/runtime
branch=agent/run-20260913-macos-stage-b-evidence-closure/review-runtime
base_sha=0f55e661d9b14cb213237f69a7792120727ec276
head_sha=0f55e661d9b14cb213237f69a7792120727ec276
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260913-macos-stage-b-evidence-closure/lanes/review-runtime.md

## Scope and evidence inspected

Inspected `src/gate0/runtime_profile.py`, `src/gate0/adapters/siglip_local.py`,
`src/gate0/adapters/ffmpeg_native.py`, `src/gate0/feasibility/macos_stage_b_{worker,receipt,contract}.py`,
`src/gate0/repeat.py`, `scripts/stage-b-signed-controller.py`,
`scripts/verify-stage-b-sandbox.py`, Swift lifecycle/launcher/attestation/config,
Stage-B receipts/audits/terminal report, and focused Stage-B/FFmpeg tests.

The repository contains no tracked fresh signed-run `worker.json`, `runner.json`,
`receipt.json`, `controller-summary.json`, or verifier output. The prior terminal
report and current feasibility receipt explicitly classify signed repeatability,
five network denials, and final receipt verification as `NOT_OBSERVED`/not complete.
The code provides useful measurement seams, but source/tests are not runtime
measurements.

## Findings

### F1 — Signed controller crashes before metadata validation (BLOCKER)

`scripts/stage-b-signed-controller.py:214-223` reads `metadata` in `if metadata:`
before assigning `metadata = {}`. On any otherwise-valid signed invocation this
raises `NameError`, which is not among the caught exceptions at lines 255-257.
Consequently the controller cannot reach either repeat attempt or the verifier.
Initialize and load metadata before the comparison, then add a focused invocation
test that reaches this path (the current tests only import helpers/source-scan).

### F2 — Worker filesystem evidence has the wrong shape for the receipt contract (BLOCKER)

`run_worker()` stores `probe_filesystem()`'s flat operation map at
`worker_receipt["filesystem"]` (`macos_stage_b_worker.py:161-184`). The assembler
copies that map unchanged (`macos_stage_b_receipt.py:53-57,85`), while
`validate_stage_b_receipt()` requires top-level `filesystem.allow` and
`filesystem.deny` mappings (`macos_stage_b_contract.py:64-67`). The actual signed
path therefore fails assembly with `MISSING_FILESYSTEM_RESULT:allow` before a
receipt can be written. Explicitly map the measured allow/deny operation records
to the contract shape; do not synthesize denial from missing/error records.

### F3 — Lifecycle closure assertion is never emitted by the Swift attestation (BLOCKER)

The verifier requires `lifecycle.no_orphaned_children == true` and explicit
`exit_status`, `termination_reason`, and `post_cleanup_alive`
(`scripts/verify-stage-b-sandbox.py:65-70`). `ChildLifecycleRecord` only encodes
PID/status/reason/graceful/forced/cleanup duration/alive, and the assembler only
renames camelCase fields (`macos_stage_b_receipt.py:66-76`); it never emits
`no_orphaned_children`. A clean child exit therefore still fails final
verification. Add a separately measured, explicit no-orphan observation in the
attestation/receipt mapping, or retain `NOT_OBSERVED`; do not infer it from exit 0.

### F4 — Repeat comparison is not stable for two clean process runs (BLOCKER)

`compare_stage_b_receipts()` excludes only the small `_VARIANT_KEYS` set
(`wall_seconds`, `pid`, `process_id`, timestamps, etc.; `macos_stage_b_contract.py:20,73-78`).
The actual assembled receipt includes `lifecycle.child_pid` (different per run),
`cleanup_duration_milliseconds`, and Stage-A `resources.python_ru_maxrss` /
`child_ru_maxrss` plus host memory snapshots. These are not excluded, while the
controller invokes the verifier over the two complete receipts at
`stage-b-signed-controller.py:245`. Even after F1–F3, ordinary clean repeats can
fail with `REPEATABILITY_MISMATCH`; define an explicit identity projection that
keeps security/model/tool/PTS evidence and excludes only documented run-variant
observations, then test with two synthetic receipts differing only in PID/resource
measurements.

## What is actually measured versus not observed

Measured by implementation/tests or prior Stage-A evidence (not proof of a fresh
Stage-B signed run):

- FFmpeg adapter uses explicit absolute executable paths, SHA-256/version probes,
  and source-native `best_effort_timestamp`/PTS plus stream time base; it rejects
  missing or conflicting PTS and does not derive frame identity from nominal FPS.
- SigLIP loading enforces absolute local model root, expected weights digest,
  offline/local-only loading, CPU device, finite/nonzero pooled vectors; Stage-A
  smoke records observed vector lengths and vector digests. The adapter's
  `SiglipAssetIdentity.dimension=768` is a default constant, not independent
  runtime observation; only the recorded smoke vector length is measured.
- Runtime identity probes executable digest, lock digest, interpreter version and
  machine, and rejects drift. FFmpeg architecture is measured with `/usr/bin/file`
  when available; unknown output is correctly `NOT_OBSERVED`.

Still `NOT_OBSERVED` at this SHA:

- a fresh signed Stage-B app execution and its complete worker/runner/receipt
  artifacts;
- final filesystem OS-denial receipt shape, all five OS-boundary network denials,
  explicit lifecycle/no-orphan closure, and verifier PASS;
- two-run signed repeatability comparison;
- any protected/archive media, scored Gate-0 result, provider/cloud behavior, or
  Linux bwrap runtime evidence.

## Checks run

- `python3 -m py_compile` on the reviewed Python runtime/model/FFmpeg/Stage-B
  modules and controller: passed.
- `git diff --check`: passed.
- Focused pytest command for SigLIP, FFmpeg, PTS, Stage-B receipt/sandbox, and
  repeatability tests: unavailable in this lane because `/opt/homebrew/opt/python@3.14/bin/python3.14`
  has no `pytest` module (`No module named pytest`). This is `NOT_OBSERVED`, not a
  test failure.

## Verdict

`NEEDS_WORK`: runtime/model/PTS seams are appropriately fail-closed and preserve
the measured-vs-unobserved boundary, but the signed closure controller cannot yet
produce a verifier-acceptable receipt. Resolve F1–F4, run the signed app twice,
preserve raw receipts/logs and verifier output, and only then make a Stage-B PASS
claim.

candidate_files_changed=docs/agent-runs/run-20260913-macos-stage-b-evidence-closure/lanes/review-runtime.md
memo_commit_sha=aa402c37dba0efaea4b20d7c12974f68332709af (superseded by amended commit below)
