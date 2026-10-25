# Lane A (P-08) — Gate-0 D-1 authorized-local source-only preparation

- Task: `task-1` (claimed revision 2) — sole writer, Lane A
- Worktree: `/Users/yusuf/Repos/video-intelligence-pipeline/.gate0-d1-worktrees/lane-a-p08`
- Branch: `lane-a/p08-gate0-d1-source-only-prep-20261025`
- Base SHA: `8808b3de5ea914526833276a0e3fb29439c14ab9`
- Authority: `docs/decisions/2026-10-25-gate0-d1-source-only-preparation-approved.md`,
  `docs/superpowers/plans/2026-10-25-gate0-d1-source-only-preparation.md`
- Red→green log: `docs/agent-runs/run-20261025-gate0-d1-lane-a/lane-a-red-green.log`
- Status: **D-1 preparation only. No real corpus execution, no model load, no evidence or
  Gate verdict produced.**

## What this lane implements (additive seams only)

The existing synthetic/generated-fixture 10-stage path is untouched. A distinct,
fail-closed `authorized_local` declaration mode is added:

1. **Admission refusal gate (A1, S1)** — `media_experiment.AUTHORIZED_CORPUS_FILE` /
   `..._SCHEMA_VERSION` / `..._KIND` / `AUTHORIZED_EVIDENCE_CLASS` /
   `AUTHORIZED_PROVENANCE_STATUS` / `AUTHORIZED_EXECUTION_BLOCKERS`,
   `AuthorizedLocalError(MediaInputError)`, declaration loader, filename-only
   `execution.has_authorized_local_input`, never-raising
   `execution.authorized_local_refusal`, `execute_stage` first-line defence-in-depth
   refusal, and CLI refusal **before** any `run_manifest.json`/config read or
   synthetic/media dispatch (exit 20, `status: BLOCKED_PREREQUISITE`,
   `reason: AUTHORIZED_LOCAL_EXECUTION_NOT_AUTHORIZED`, `evidence_state: NOT_OBSERVED`,
   `source_access_attempted: false`). Malformed declarations still refuse and never fall
   back to synthetic/media.
2. **Declaration identity and guarded assembly (A2, S2)** — lexical-only validation of
   declared revision/occurrence/content identity, relative locators, split groups,
   relations, window/stream counts, declared byte counts and lowercase sha256s;
   forged generated-fixture provenance rejected; duplicate revision/locator/content,
   absolute/`..` locators, non-int `window_count <= 0`, invalid stream index and
   EVALUATION/DEVELOPMENT-crossing relations fail closed; provenance placeholders fail
   closed. `AuthorizedLocalCorpus.preparation_record()` is non-executable and
   source-free, `validate_authorized_local_declaration` reports the five pending
   evidence identities plus D-2/D-3, `build_source_manifest_from_declaration` keeps
   every record `NOT_OBSERVED` unless a *synthetic* observed seam matches the declared
   identity (mismatch fails closed; nothing is derived that was not supplied), and
   `validate_measured_window_extent` requires `measured >= window_count * 4 s` from the
   exact integer rational `duration_ts * time_base_num / time_base_den` (never
   `seconds * nominal_fps`).
3. **Label seams (A3, S3)** — fail-closed `gate0.editor-queries.v1` and
   `gate0.human-gold.v1` loaders, and `prepare_authorized_label_inputs`, which delegates
   the frozen 40-query / 32 EVALUATION + 8 DEVELOPMENT / 24 EVALUATION positives
   (6 per family) / two-distinct-reviewer / typed half-open interval rules to
   `labels.build_queries` / `labels.build_gold_events` (their `ValueError` surfaces
   unchanged). Gold may reference only declared EVALUATION revisions; the ranker
   projection carries query text only (`gold_excluded_from_ranker: true`).
4. **Model/decode seams (A4, S4)** — deterministic, config-only
   `model_preconditions` (placeholders → `MODEL_*` blockers, `ready` reflects config
   declarations only), `authorized_local_execution_gate_open` (closed for every
   configuration under D-1), `decoder_capability` (always `BLOCKED_PREREQUISITE` while
   the D-3 gate is closed; `decode_pixels=True` additionally records
   `DECODE_PIXELS_NOT_AUTHORIZED`), and `build_deferred_siglip_seam` → frozen
   `DeferredSiglipSeam` whose `load()` raises
   `RuntimeError("AUTHORIZED_LOCAL_MODEL_LOAD_NOT_AUTHORIZED")`, `is_loaded` is always
   `False`, and which never imports torch/transformers, never touches `model_root` on
   disk and never calls `LocalSiglipEmbeddingAdapter.load_cpu`.

## Commits (RED/GREEN pairs, local only — no push, no PR, no merge)

| # | Commit | Subject |
|---|--------|---------|
| 1 | `90e7fee00` | test(gate0): RED - S1 authorized_local admission refusal before source/manifest/config access |
| 2 | `52d860916` | feat(gate0): GREEN - S1 authorized_local admission refusal before source/manifest/config access |
| 3 | `8d373432c` | test(gate0): RED - S2 authorized_local declaration identity, guarded manifest and measured extent |
| 4 | `be06d57ce` | feat(gate0): GREEN - S2 authorized_local declaration identity, guarded manifest and measured extent |
| 5 | `e60130562` | test(gate0): RED - S3 authorized_local editor-query/human-gold seams without ranker leakage |
| 6 | `2e1997d9d` | feat(gate0): GREEN - S3 authorized_local editor-query/human-gold seams without ranker leakage |
| 7 | `55e5e9a00` | test(gate0): RED - S4 authorized_local model preconditions and deferred SigLIP seam |
| 8 | *(this commit)* | feat(gate0): GREEN - S4 authorized_local model preconditions and deferred SigLIP seam |

`HEAD` after this lane is commit 8 above (self-referential SHA is quoted in the Lead
handoff; `git rev-parse HEAD` on the lane branch reproduces it). No push, PR or merge was
performed.

## Changed files (relative to base)

```
 src/gate0/cli.py                                   |  10 +-
 src/gate0/execution.py                             | 499 +++++++++++++++++++-
 src/gate0/media_experiment.py                      | 503 ++++++++++++++++++++-
 .../media/test_authorized_local_d1_declaration.py  | 463 +++++++++++++++++++
 .../unit/test_authorized_local_d1_label_seams.py   | 329 ++++++++++++++
 .../unit/test_authorized_local_d1_model_seam.py    | 249 ++++++++++
 .../gate0/unit/test_authorized_local_d1_refusal.py | 377 +++++++++++++++
 7 files changed, 2425 insertions(+), 5 deletions(-)
 (plus this ledger and lane-a-red-green.log, both documentation-only)

```

All changes are inside the assigned write scope. No new module was added under
`src/gate0/`; `src/gate0/labels.py`, `src/gate0/adapters/siglip_local.py`,
`docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`, other lanes' files, frozen
contracts/schemas/thresholds/query cardinality/window profile and
`requirements/gate0.lock` are unmodified.

## Test evidence

| Run | Command | Result |
|-----|---------|--------|
| A0 baseline | `PYTHONPATH=src:experiments:scripts /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest tests/gate0 -q` | 806 passed in 265.56s (0:04:25) |
| S1 targeted | `... -m pytest tests/gate0/unit/test_authorized_local_d1_refusal.py -q` | 11 passed in 0.06s |
| S1+S2 targeted | `... -m pytest tests/gate0/unit/test_authorized_local_d1_refusal.py tests/gate0/media/test_authorized_local_d1_declaration.py -q` | 51 passed in 0.07s |
| Post-S2 full | `... -m pytest tests/gate0 -q` | 857 passed in 251.33s (0:04:11) |
| S3 targeted | `... -m pytest tests/gate0/unit/test_authorized_local_d1_label_seams.py -q` | 24 passed in 0.07s |
| Post-S3 full | `... -m pytest tests/gate0 -q --ignore=tests/gate0/unit/test_authorized_local_d1_model_seam.py` | 881 passed in 215.53s (0:03:35) |
| S4 targeted | `... -m pytest tests/gate0/unit/test_authorized_local_d1_model_seam.py -q` | 15 passed in 0.04s |
| Final full | `... -m pytest tests/gate0 -q` | 896 passed in 220.13s (0:03:40) [806 baseline + 11 S1 + 40 S2 + 24 S3 + 15 S4; 0 failed] |

RED evidence for every slice is in `lane-a-red-green.log` (chronological, with commands
and failure summaries). Tests that were green by construction were rejected: each new
seam test uses spies/sentinels that raise `AssertionError` on any declared-source
open/stat/lstat, `measure_revision`/`snapshot_source`/`decode_frames`/`FfprobeAdapter.probe`
call, `LocalSiglipEmbeddingAdapter.load_cpu` call, torch/transformers import,
`importlib.util.find_spec` probe, or outbound `socket` creation.

## D-1 boundary attestation

- No real/declared source was opened, stat'ed, hashed, probed, decoded or indexed. The
  declaration loader and the manifest assembler are lexical only; source paths are
  strings and are never resolved.
- No model weights were downloaded or loaded; no torch/transformers import was added
  (`sys.modules` assertions and forbidden-import spies cover the seam calls).
- No network, PyPI, cloud or provider call was made; no package was installed.
- No Gate PASS, no experiment run, no evidence class above `NOT_OBSERVED` was produced
  by this lane.
- `src/gate0` module-level third-party imports remain zero. `git grep -nE
  'torch|transformers|hf_hub|urllib|requests|socket' -- src/gate0` shows only the
  pre-existing frozen lines in `src/gate0/adapters/siglip_local.py` (lazy imports inside
  `load_cpu`, untouched) and `src/gate0/egress.py` (`urllib.parse`, untouched).

## Blockers (nothing executable is claimed)

- `BLOCKED_DEPENDENCY_VERIFICATION: offline artifact/pin verification not possible under
  D-1; no dependency downloads authorized`. `requirements/gate0.lock` is unchanged
  (`pytest==8.3.3`). Local observation only: venv pytest 8.3.3, jsonschema 4.26.0,
  numpy 2.5.3, pillow 12.3.0; torch 2.14.1 present, transformers absent; no
  `*.safetensors` or model directory in the worktree.
- `D2_AUTHORIZED_CORPUS_INPUTS_PENDING` — real corpus, rights attestation, retention
  policy, reviewer assets and content sha256 declarations have not been supplied.
- `D3_EXECUTION_NOT_AUTHORIZED` — real-mode execution gate is closed; every
  authorized_local command refuses with `BLOCKED_PREREQUISITE` / exit 20.
- Model identity/weights/processor/precision/licence and sandbox binding remain
  placeholders in `config/gate0/default.json`, so `model_preconditions.ready` is
  `false` and `decoder_capability` stays `BLOCKED_PREREQUISITE`.

## Workspace verifier

`bash scripts/verify-workspace.sh` → `Verification failed with 4 failure(s)`, all
pre-existing workspace state in paths this lane never touched (`scripts/` bootstrap
compile, `reference-pack/` source-map integrity, `prototypes/` `.env.local`, and
"local branch is not main" which is expected in a lane worktree).
`DEVELOPMENT_SOURCE_AUTH_ENFORCEMENT=DISABLED_BY_OWNER` is reported as `DISABLED`
(expected under D-1, not a failure). Full detail in `lane-a-red-green.log`.

## Decisions for Lead awareness / adjudication

1. `tests/gate0/media/test_authorized_local_d1_declaration.py` required `git add -f`
   because `.gitignore` line 26 (`media/`) ignores new files under that directory; the
   existing tracked Gate-0 media tests are unaffected. This is a repo hygiene issue,
   not a scope change.
2. Extra UPPER_SNAKE reason identities were introduced beyond the examples in the Lead
   ruling (all fail-closed, additive): `AUTHORIZED_CORPUS_DUPLICATE_LOCATOR`,
   `..._DUPLICATE_CONTENT`, `..._INVALID_IDENTITY`, `..._INVALID_WINDOW_COUNT`,
   `..._INVALID_STREAM_INDEX`, `..._RELATION_UNKNOWN`,
   `..._OBSERVED_IDENTITY_MISMATCH`, `..._OBSERVED_UNKNOWN_REVISION`,
   `..._DECLARATION_INVALID`, `AUTHORIZED_EDITOR_QUERIES_SCHEMA_MISMATCH` / `_INVALID`,
   `AUTHORIZED_HUMAN_GOLD_SCHEMA_MISMATCH` / `_INVALID`,
   `AUTHORIZED_GOLD_REVISION_UNKNOWN` / `_NOT_EVALUATION`,
   `AUTHORIZED_LOCAL_MODEL_NOT_DECLARED`.
3. The contract enumerates no dimension-specific blocker, so a non-positive
   `dimension` reports `MODEL_IDENTITY_NOT_OBSERVED` (the identity is not observed).
4. `DeferredSiglipSeam.weights_sha256` is sourced from the existing config key
   `model.weights_digest` (the config has no `weights_sha256` key);
   `preprocessing_digest` has no default-config value and is required at seam build.
5. `authorized_local_execution_gate_open` is an explicit, documented
   `return False` — D-3 is an Owner attestation, not a config value.
6. `model_preconditions.ready` may be `true` for a fully declared synthetic config
   while `decoder_capability` still reports `BLOCKED_PREREQUISITE`; this separation is
   deliberate (config readiness vs. D-3 execution authorization) and covered by tests.
7. S2's RED test file carried three test-side harness fixes that land in the S3 GREEN
   commit (parent-dir creation, sentinel listing assertion, empty-locator reason);
   product behaviour for S2 is entirely in commit 4.
8. Untracked `docs/agent-runs/run-20261025-gate0-d1-lane-a/reviews/` appeared in the
   worktree during this lane and is **not** mine; it is left untracked and uncommitted.
