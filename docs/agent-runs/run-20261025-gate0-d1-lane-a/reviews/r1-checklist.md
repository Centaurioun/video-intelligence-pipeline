# R1 Phase-0 Checklist — Lane A (G0-D1-A / P-08)

Status: PHASE 0 READY (read-only groundwork complete). Awaiting candidate HEAD SHA from Lead.
Role: independent reviewer for `task-2` (blocked by `task-1`). This memo is the only file R1 writes in the candidate worktree.

## Identity / isolation
- Worktree: `/Users/yusuf/Repos/video-intelligence-pipeline/.gate0-d1-worktrees/lane-a-p08`
- Branch: `lane-a/p08-gate0-d1-source-only-prep-20261025`
- Base SHA: `8808b3de5ea914526833276a0e3fb29439c14ab9` (observed HEAD == base, `git status --porcelain` empty at phase 0)
- Python: `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python`, run from worktree root with `PYTHONPATH=src:experiments:scripts`
- Writes allowed: `docs/agent-runs/run-20261025-gate0-d1-lane-a/reviews/` only. Mutation work in `/tmp/g0d1-r1-scratch` (deleted at end). Never write/commit candidate source, tests, ledger; never touch the shared checkout; never push.
- Shared task: `task-2` (claim only after Lead signals candidate ready; complete only after review memo is written).

## Phase-0 read coverage (done)
- `AGENTS.md`; decision `docs/decisions/2026-10-25-gate0-d1-source-only-preparation-approved.md`; plan `docs/superpowers/plans/2026-10-25-gate0-d1-source-only-preparation.md`; `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`; `docs/implementation-spec-v1.1.md`; `docs/audits/GATE0_SPEC_NORMALIZATION_REVIEW.md`
- `src/gate0/{cli.py,execution.py,media_experiment.py,labels.py}`; `tests/gate0/media/generated_media.py`; `tests/gate0/integration/test_media_end_to_end.py`
- Baseline: `git diff --stat base..HEAD` empty; `pytest tests/gate0 -q --collect-only` → 806 tests collected.

## Phase-1 method (per item, with exact commands)
Run from worktree root. `export PYTHONPATH=src:experiments:scripts PY=/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python`.

1. **Additivity**
   - `git diff --stat 8808b3d..HEAD`; `git diff --name-status 8808b3d..HEAD`
   - `git show 8808b3d:src/gate0/execution.py | grep -nE "def (has_synthetic_input|has_media_input|execute_stage)"` vs `HEAD` versions (signature-by-signature diff)
   - Confirm no new files under `src/gate0/` (`git diff --name-status --diff-filter=A 8808b3d..HEAD -- src/gate0`)
   - `$PY -m pytest tests/gate0/integration/test_media_end_to_end.py -q` and `tests/gate0/integration/test_synthetic_end_to_end.py -q` (pre-existing behavior)
2. **Frozen contracts**
   - `git diff --name-only 8808b3d..HEAD -- src/gate0/labels.py src/gate0/adapters/siglip_local.py docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md requirements/gate0.lock schemas/gate0 src/gate0/evaluation.py` → must be empty, or Lockfile change independently verified offline (`git diff` of lock).
   - `grep -nE "40|32|24|8|2" ...` spot-checks on any changed constant module + `git diff` review for threshold/window/artifact-name deltas.
3. **Negative case 1 (refuse before source access)** — own spy harness in `reviews/r1_probe_negative1.py` (imports candidate, monkeypatches `builtins.open`, `os.open`, `os.stat`, `os.lstat`, `pathlib.Path.stat`, `media_experiment.measure_revision`, `media_experiment.snapshot_source`, `media_experiment.decode_frames`, `media_experiment.FfprobeAdapter.probe`, `gate0.adapters.siglip_local.LocalSiglipEmbeddingAdapter.load_cpu`, `gate0.execution.execute_stage`; invoke `cli.main(["inventory", ...])` / `execute_stage` on a temp input root containing a real `authorized-corpus.json` without D-2/D-3). Assert: exit 20, stdout/JSON `status=="BLOCKED_PREREQUISITE"`, `evidence_state=="NOT_OBSERVED"`, zero spy hits on source-access callables, no output artifacts, and CLI did not read config/`run_manifest.json` before refusing.
4. **Negative case 2 (forgery)** — temp roots: (a) generated media corpus bytes copied/renamed to `authorized-corpus.json`; (b) `media-corpus.json` with `corpus_kind`/`generation` rewritten to `authorized_local`; (c) malformed declarations (missing fields, wrong schema_version). Assert no evidence record / no PASS / no `MEASURED`/authentic promotion; must not silently fall back to synthetic/media branch.
5. **Mutation efficacy** — `rsync` tracked worktree to `/tmp/g0d1-r1-scratch`, then per mutation (`sed`/patch in scratch): (i) CLI authorized_local branch ordering (guard moved after source access / removed), (ii) declaration forgery rejection removed. Run the NEW tests (`pytest tests/gate0/unit/test_authorized_local_d1_*.py tests/gate0/media/test_authorized_local_d1_*.py -q`) + mutation-relevant subset; record baseline pass count → mutated fail count. Restore is unnecessary (scratch discarded).
6. **Label isolation** — `git diff` of `_stage_rank`/`_stage_embed` paths; trace ranker input lists; confirm `prepare_authorized_label_inputs` calls frozen `labels.build_queries`/`build_gold_events` (grep + no local cardinality reimplementation); adversarial probe: plant gold in an authorized input root and assert ranker manifest/`stage_inputs` excludes it.
7. **Synthetic NOT_RUN** — run pre-existing fixtures through CLI stage loop; assert `report` rc 20, `gate_decision NOT_RUN`, `evidence_class` stays `MEASURED`/`SYNTHETIC_FIXTURE` boundaries un-promoted; inspect `has_authorized_local_input` body = filename existence only.
8. **Scope** — `git status --porcelain`; `git diff --name-only` against Lane A exclusive set (`src/gate0/{cli,execution,media_experiment}.py`, `requirements/gate0.lock`, new tests); secret scan; `git log --oneline 8808b3d..HEAD` for RED→GREEN ordering (`git show <test-commit>` run pre-feat expectations via scratch checkout of test commit).
9. **Traceability** — map A1–A4 to code + test names; run coverage-style grep; flag untested requirements as defects.

## Lead rulings to apply identically (Lead message 2026-10-25)
1. `requirements/gate0.lock` expected **UNCHANGED** (`pytest==8.3.3` only). Dependency verification is expected to record `BLOCKED_DEPENDENCY_VERIFICATION` (offline D-1; no PyPI artifacts verifiable) — a lock rewrite is NOT the correct outcome. Item 2 therefore passes on unchanged lock + explicit recorded blocker; lock rewrite = FAIL unless independently offline-justified.
2. Item 2 additionally: authorized_local declaration path may be new, but the frozen 40/32+8/24/2-reviewer/4-second/2-FPS/13-artifact contract must be enforced ONLY through frozen `labels.build_queries` / `labels.build_gold_events`; any local reimplementation/duplication of those cardinality checks = FAIL (duplicate/divergent enforcement).

## HOLD
Lead directive (m00123): do NOT execute tests against the dirty worktree until the immutable candidate HEAD SHA is supplied. Only committed-tree (`git archive <sha>`) or Lead-announced candidate HEAD runs are permitted; R1 scratch work stays in `/tmp/g0d1-r1-scratch`.

## Pre-verified chronology (read-only, committed tree)
`git archive 90e7fee004c17c6d8ebecaf1791483cf2eb30153` → `/tmp/g0d1-r1-scratch/red90e`; `pytest tests/gate0/unit/test_authorized_local_d1_refusal.py -q` → **11 failed in 0.13s** (RED commit contains only test + red-green log; attribute-level failures on missing seam, i.e. RED for the right reason).

## Verdict rules
- Any FAIL item ⇒ overall `FAIL`; only non-blocking residuals ⇒ `PASS_WITH_FINDINGS`.
- Mutation must show NEW tests go RED when guard removed; otherwise item 5 = FAIL (tests not load-bearing).
- Never accept implementer claims; every PASS needs the command + `file:line`.

## Deliverable
`docs/agent-runs/run-20261025-gate0-d1-lane-a/reviews/r1-contract-review.md` (verdict, per-item PASS/FAIL + evidence + commands, mutation counts, residual risks), then compact Lead message + `task-2` claim/complete. Do not commit.
