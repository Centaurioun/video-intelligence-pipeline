# R2 Security / Data-Provenance Review — Attack Checklist (Phase 0)

Role: independent reviewer R2 for `G0-D1-A` (Lane A, P-08). Shared task: `task-3`
(blocked by `task-1`; not claimed until Lead declares candidate ready).
Worktree: `/Users/yusuf/Repos/video-intelligence-pipeline/.gate0-d1-worktrees/lane-a-p08`
Branch: `lane-a/p08-gate0-d1-source-only-prep-20261025`
Base SHA: `8808b3de5ea914526833276a0e3fb29439c14ab9`
R2 write scope: `docs/agent-runs/run-20261025-gate0-d1-lane-a/reviews/` only.
Scratch: `/tmp/g0d1-r2-scratch` only.
Python: `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python` (3.14.9)
Env: `PYTHONPATH=src:experiments:scripts` from the worktree.
No network. Any observed egress attempt is a defect.

Authority read in Phase 0: `AGENTS.md` (rules 9/10/17, 52–59),
`docs/decisions/2026-10-25-gate0-d1-source-only-preparation-approved.md`,
`docs/superpowers/plans/2026-10-25-gate0-d1-source-only-preparation.md`,
`docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`,
`docs/architecture/ASTRA_DECISION_REGISTER.md`,
`docs/architecture/CANONICAL_CONTRACTS.md`, `scripts/verify-workspace.sh`,
`src/gate0/{cli.py,execution.py,media_experiment.py}`, plus
`src/gate0/adapters/siglip_local.py`, `src/gate0/config.py`,
`config/gate0/default.json`, `requirements/gate0.lock`.

Baseline fact recorded in Phase 0: base `requirements/gate0.lock` contains only
`pytest==8.3.3`; `config/gate0/default.json` carries 64-zero placeholders for
`corpus.source_manifest_digest`, `model.processor_digest` and
`policy.egress_manifest_digest`, `model.dimension = 0`,
`model.model_identity = NOT_OBSERVED`, `model.weights_digest = None`.

Verdict categories: `PASS` / `FAIL` / `PASS_WITH_FINDINGS`. Every item below must
be supported by a command + pasted real output. No claim without evidence.

---

## Phase 1 gate (before item work)

1. Record candidate identity:
   `git -C <worktree> rev-parse HEAD`, `git log --oneline base..HEAD`,
   `git diff --stat base..HEAD`, `git diff --name-status base..HEAD`.
2. Assert exclusivity: all changed paths ⊆ Lane A set
   (`src/gate0/cli.py`, `src/gate0/execution.py`, `src/gate0/media_experiment.py`,
   `requirements/gate0.lock`, `tests/gate0/unit/test_authorized_local_d1_*.py`,
   `tests/gate0/media/test_authorized_local_d1_*.py`,
   `docs/agent-runs/run-20261025-gate0-d1-lane-a/**`). Anything else is FAIL.
3. Full suite: `PYTHONPATH=src:experiments:scripts .venv/bin/python -m pytest tests/gate0 -q`
   (baseline claim: 806 passed).
4. `bash scripts/verify-workspace.sh` — record failures; expected environment
   failures are branch≠main / origin / GH-CLI-only; secret-scan and tracked-env
   lines must PASS.
5. Record `git status --porcelain` BEFORE writing R2 artifacts; report any
   untracked path outside the review dir as a scope defect.

---

## Item 1 — Zero-precondition source access (fail-closed ordering)

**Question:** does an `authorized_local` attempt without attested D-2 inputs / D-3
run authorization exit `20 BLOCKED_PREREQUISITE` while performing **zero**
opens/stats/lstats/scandir/read_bytes on declared locators and **zero** socket
calls?

**Attack (script `/tmp/g0d1-r2-scratch/spy_source_access.py`):**
- Read candidate diff first to get the exact declaration filename, marker key,
  and entry function (`has_authorized_local_input`, `load_authorized_local_declaration`,
  deferred seam, etc.). Bind attack to the *actual* symbols.
- Build sentinel root `/tmp/g0d1-r2-scratch/sentinel-root/`:
  - the declaration JSON (the only path allowed to be read), declaring trap
    locators `trap-a.mp4`, `trap-b.mp4`, an absolute `/etc/passwd`, a `../` path,
    and a symlink-intent path;
  - trap files that exist but must never be touched;
  - `labels`/`query-vectors`/gold trap files named like expected fixtures so any
    fallback to the synthetic/media loader is trapped.
- Monkeypatch to raise + record `(op,path)` on any access under sentinel root,
  except the declaration file itself:
  `builtins.open`, `io.open`, `os.open`, `os.stat`, `os.lstat`, `os.scandir`,
  `pathlib.Path.open/stat/lstat/read_bytes/read_text`, plus `os.access`/`os.listdir`.
- Monkeypatch `socket.socket`, `socket.create_connection`, `socket.socketpair`,
  `urllib.request.urlopen`, and record any call as FAIL.
- Also spy `gate0.media.probe.FfprobeAdapter` methods and
  `gate0.media.decode.decode_frames`, `gate0.media_experiment.measure_revision`,
  `measure_corpus`, `gate0.adapters.siglip_local.LocalSiglipEmbeddingAdapter.load_cpu`
  and `.embed` — any invocation is FAIL.
- Invoke in-process `gate0.cli.main([...])` for `prepare` and each of the ten
  stages `inventory, split, label, preflight, extract, embed, rank, evaluate, report`
  (`evaluate` needs `--review-input`). For stages after `prepare`, if
  `stage_order_decision` blocks before the new gate, bootstrap a real manifest by
  running the prior stages on repository synthetic/media fixtures in a separate
  scratch run dir, then re-invoke the stage under test with the sentinel
  input-root. Record which branch produced exit 20 (`BLOCKED_PREREQUISITE`).
- Evidence to paste: per-stage exit code, parsed JSON `status`/`reason`, the
  violation list (must be empty), and a control run proving the spies actually
  fire when a declared trap is read directly (positive control).

**FAIL if:** any violation list entry, any socket call, any nondeclaration open
under the sentinel root, any exit ≠ 20, any status other than
`BLOCKED_PREREQUISITE`, any `gate_decision.md` written, or refusal happening only
*after* a probe/decode.

## Item 2 — No model / network surface added

Commands:
- `git grep -nE 'torch|transformers|safetensors|hf_hub|huggingface|requests|urllib|socket|subprocess|http' -- <changed src/gate0 files>`
  and the same over `base..HEAD` diff (`git diff base..HEAD | grep -nE ...`).
- `sys.modules` probe: fresh interpreter, import `gate0.cli` and
  `gate0.execution`, assert none of `torch`, `transformers`, `safetensors`,
  `requests`, `urllib.request`, `socket` newly imported; paste `diff` of
  `sys.modules` before/after.
- Spy `LocalSiglipEmbeddingAdapter.load_cpu` across the entire new-test corpus:
  run the new tests under a `conftest`-independent wrapper that monkeypatches
  `load_cpu` to raise `AssertionError("MODEL_LOAD_CALLED")` and confirms green.
- Deferred seam: assemble every configuration/env variant from the diff
  (`GATE0_*` env vars, config keys, declaration flags) and assert
  `load()` raises `AUTHORIZED_LOCAL_MODEL_LOAD_NOT_AUTHORIZED` every time; grep
  for any constant/flag that could flip it.
- Confirm no new file under `src/gate0` imports an embedding backend; confirm
  the diff does not touch `src/gate0/adapters/siglip_local.py`.

**FAIL if:** any new import/fetch, any load path reachable, or any config value
opens the gate.

## Item 3 — Dependency honesty

Commands:
- `git diff base..HEAD -- requirements/gate0.lock` (must be empty; any change
  needs offline provenance — a URL-free pinned hash with a verifiable local
  resolution record; otherwise outcome is recorded `BLOCKED_DEPENDENCY_VERIFICATION`).
- `git diff base..HEAD -- .github/ requirements/` and
  `git grep -nE 'pip[0-9]? |pip install|python -m pip|uv add|poetry add|npm i|curl |wget |http' -- <changed paths>`.
- Inspect new tests for install/download/network calls and for any `torch` import.

**FAIL if:** install/download/CI change without authority, or a fabricated hash.

## Item 4 — Secrets / path hygiene

Commands (mirror verifier patterns over the changed files):
- `git grep --cached -IlE -e 'AIza[0-9A-Za-z_-]{20,}' -e 'AKIA[0-9A-Z]{16}' -e 'ASIA[0-9A-Z]{16}' -e 'gh[pousr]_[A-Za-z0-9_]{20,}' -e 'github_pat_[A-Za-z0-9_]{20,}' -e '(^|[^[:alnum:]])sk-[A-Za-z0-9_-]{20,}' -e 'tlk_[A-Za-z0-9_-]{20,}' -e 'xox[baprs]-[A-Za-z0-9-]{20,}' -e '-----BEGIN( [A-Z]+)? PRIVATE KEY-----' -- <changed files>`
- `git grep -nE '/Users/|/home/|C:\\\\|\.env' -- <changed files>` (absolute user
  paths / `.env` contents).
- `git diff base..HEAD | grep -nE 'password|secret|token|api[_-]?key|credential'`.
- Run `bash scripts/verify-workspace.sh` secret-scan lines and paste them.

**FAIL if:** any credential, absolute user path, or `.env` content added.

## Item 5 — Evidence-class honesty

Commands / reads:
- `grep -n 'MEDIA_CORPUS_KIND\|MEDIA_EVIDENCE_CLASS\|MEDIA_MEASUREMENT_ORIGIN\|generated_synthetic_media_not_experiment_evidence' src/gate0/media_experiment.py` — constants must be unchanged.
- Inspect the new authorized_local path's projected `evidence_class`,
  `corpus_kind`, `evidence_class_boundary`, and `gate_decision.md` output:
  authorized_local must remain `NOT_OBSERVED` for experiment result; no `PASS`.
- Force the best-case path (declaration + all config present, fake/no model) and
  assert `benchmark_status`/`gate_decision` never becomes `PASS`; grep
  `GATE_PASS`, `VALID` promotions.
- Forged-relabel test: copy a generated fixture corpus, relabel it
  `authorized_local`/`corpus_kind`, run the CLI, assert exit 20, no real
  evidence, no `MEASURED` experiment artifact produced from the forgery.
- `git diff base..HEAD -- tests/gate0` scan for assertions that accept fabricated
  digests/durations; grep diff for `0`*64 accepted as a digest.

**FAIL if:** synthetic relabelled as authentic/`MEASURED`/`AUTHORIZED_LOCAL`
evidence, `NOT_OBSERVED` lost, or a Gate PASS/PASS-like status possible.

## Item 6 — Path / identity / window defenses

Read the new declaration validator and adversarial-test it:
- absolute locator, `..` escape, symlink locator, hardlink intent: each must be
  rejected with a stable reason before any source open.
- duplicate `revision_id`, duplicate locator, duplicate content-id: rejected.
- relation/group crossing `EVALUATION` vs `DEVELOPMENT`: rejected.
- measured window extent: assert exact `fractions.Fraction` capture
  (`window_count * window_seconds` vs measured duration ticks), no
  `seconds * nominal_fps`; grep diff for `fps`, `nominal`, `round(`, float
  multiplication in extent computation.
- Snapshot protection: verify `O_NOFOLLOW`/`source_guard` (`read_path_bytes`,
  `snapshot_source`, `verify_source`, quota `max_source_bytes`) is still used and
  not bypassed by new code; run `tests/gate0/media/test_source_integrity.py`.

**FAIL if:** any escape/duplicate/crossing accepted, or FPS arithmetic.

## Item 7 — Blocker explicitness

- Grep new modules for D-2/D-3 blocker identities and reason codes; assert the
  blocked projection names specific missing prerequisites (identity, weights,
  processor, dimension, runtime precision, licence, sandbox) rather than a
  generic message.
- Placeholder-acceptance test: feed all-zero/`NOT_OBSERVED` model identity,
  `weights_digest=None`, `dimension=0`, 64-zero digests; assert refusal.
- `decode_pixels=True`: assert capability stays closed and cannot instantiate a
  real decoder; spy `gate0.media.decode.decode_frames` and any PIL/ffmpeg path.

**FAIL if:** placeholder accepted or a real decoder reachable.

## Item 8 — Adversarial mutation (in `/tmp/g0d1-r2-scratch/mutants/`)

Copy worktree (source+tests, no `.git`) and apply one mutation at a time:
- (a) delete the CLI authorization branch / bypass the `authorized_local`
  dispatch;
- (b) force `authorized_local_execution_gate_open` (or actual equivalent) to
  return `True`;
- (c) accept placeholder model identities (remove/replace the precondition check);
- (d) optional: disable the zero-precondition ordering (move refusal after first
  source access) if the code shape permits.
For each: record `diff -u` of the mutation, run the new Lane A tests plus the
full `tests/gate0` suite, and record exact before (base candidate green) / after
(mutant red) results. A mutation that leaves tests green is a FAIL for test
efficacy.

## Item 9 — Scope and process

- `git status --porcelain` (filter R2 review artifacts; report any other path).
- changed paths within Lane A exclusive set (see Phase-1 gate).
- commits show chronological RED→GREEN per slice: `git log --reverse --format='%h %s' base..HEAD`;
  for each RED commit run the specific test and show it failing; for its GREEN
  commitment show passing (use `git worktree`/`git archive` of each commit into
  scratch; do not mutate the candidate worktree).
- `git log --merges base..HEAD` empty; no force-push / remote mutation evidence:
  `git reflog show lane-a/...` and `git config --get branch.<branch>.merge`,
  `git ls-remote` is NOT run (no network) — assert remote-touching commands
  absent from the run; check `.git` refs/logs locally only.

## Output

`docs/agent-runs/run-20261025-gate0-d1-lane-a/reviews/r2-security-review.md`:
verdict, itemized PASS/FAIL with exact commands + outputs, mutation evidence,
residual risks with severity, and explicit "not executed" list. Do not commit.
Then compact message to Lead; claim+complete `task-3` only when genuinely done.
