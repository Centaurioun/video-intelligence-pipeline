# G0.1.4 broad Gate-0 CI baseline repair — root-cause matrix and disposition

- Goal: `VIP-WBS-G0-1-4-BROAD-CI-BASELINE-REPAIR-20261025`
- WBS item: `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md` G0.1.4 (line 66, parent; subitems lines 67–69, already-checked D-1 line 72)
- Pinned / matched baseline main: `eaa90f3b984bae84f97f0cb229521378b24b7717`
- Repair branch: `repair/g0-1-4-broad-ci-baseline-20261025`
- Candidate head described by this memo: `f658b815cf5c7a177c643a32a01324616f55c2bd` (this memo is appended as a docs-only commit on top)
- PR: https://github.com/Centaurioun/video-intelligence-pipeline/pull/194 — **OPEN, NOT MERGED**
- Run record directory: `docs/agent-runs/run-20261025-g0-1-4-broad-ci/`
- Status: `BROAD_GATE0_LINUX_CI_REPAIRED` (both CPython 3.11 and 3.14 green on the candidate head); product-level `_git_input` portability hardening intentionally left unresolved and separately dispositioned below.

## 1. What failed, against what baseline

| Evidence | SHA | Workflow / selection | Result |
|---|---|---|---|
| Original failed broad CI https://github.com/Centaurioun/video-intelligence-pipeline/actions/runs/40193765335 | `f645609f83b667a7b18f7158320a6a7be9528257` (PR head, pre-merge) | existing `gate0-d1-integrated-regressions.yml`, full `pytest -q tests/gate0`, shallow checkout | **13 failed, 842 passed, 64 skipped, 168 errors** on 3.11 and on 3.14 |
| Matched pristine-main Linux baseline (temporary diagnostic workflow, full-history checkout, identical dependency setup) https://github.com/Centaurioun/video-intelligence-pipeline/actions/runs/40197095252 | `53c86d0cc4ce3cd93d385f0de070604cc2a2e6b7` (workflow-only delta on `eaa90f3b9`) | full `pytest -q tests/gate0` + targeted 5-file rerun | **10 failed, 845 passed, 64 skipped, 168 errors** on 3.11 and on 3.14 |
| Candidate broad workflow, final code head https://github.com/Centaurioun/video-intelligence-pipeline/actions/runs/40199574465 | `f658b815cf5c7a177c643a32a01324616f55c2bd` | `pytest -q tests/gate0`, full-history checkout, locked deps | **1024 passed, 64 skipped, 0 failed** on 3.11 and on 3.14 |

Collection accounting: at the original failed run's revision and at the matched baseline, `pytest --collect-only -q tests/gate0` = **1087** = 13 + 842 + 64 + 168, so the failed broad run had no collection errors; every observed error was fixture setup. The candidate head collects **1088** because R4's regression test is new (`1024 + 64 = 1088` on Linux, where 64 host-tool/real-media tests skip); the 1087 figure is not valid for the candidate head.

Baseline runner facts (from the temporary diagnostic run, both matrices): ubuntu-latest, CPython 3.11.17 / 3.14.x, `git version 2.55.0`, `uid=1001(runner)`, hostname `runnervmtai0g`, passwd entry `runner:x:1001:1001::/home/runner:/bin/bash` (**empty gecos field**), `ffprobe` and `ffmpeg` **not on PATH**.

Difference between the failed run and the matched baseline is exactly the checkout depth (the failed run's workflow revision had `actions/checkout@v4` without `fetch-depth: 0`; both current main workflows and the new broad workflow set `fetch-depth: 0`). R2 below is therefore attributed to CI configuration, not to the repository content.

## 2. Root-cause matrix

### R1 — host `ffprobe` dependency in a unit test (1 failure, present in both runs)

- Symbol/test: `tests/gate0/media/test_bounded_process.py::test_resolve_executable_returns_absolute_path_for_bare_name` (was at `:41-43`).
- Symptom: `gate0.media.proc.ToolNotFound: ffprobe is not on PATH` from `resolve_executable` (`src/gate0/media/proc.py:91`, `shutil.which`).
- Attribution: **non-hermetic test infrastructure**. The test resolved a bare executable name against the host `PATH`; the ubuntu runner image has no ffprobe/ffmpeg, while macOS worked accidentally because the host has ffprobe 9.0.2. Same test module already guards its real-ffprobe test with `skipif(shutil.which("ffprobe") is None)` (`:164`/`:181`), so the failing test was the outlier.
- Repair (authorized test-infra scope): the test builds a disposable executable `tmp_path/bin/ffprobe` (0o755), isolates `PATH` to it via `monkeypatch.setenv`, and asserts bare-name resolution to an absolute, existing, executable file, plus a fail-closed `ToolNotFound` for an absent name on the isolated path.
- RED (chronological, pre-repair, ffprobe hidden with `env -i PATH=/usr/bin:/bin:/usr/sbin:/sbin`): `1 failed, 14 passed, 1 skipped` → `ToolNotFound: ffprobe is not on PATH`.
- GREEN: 16 passed (normal PATH); 15 passed + 1 legitimate pre-existing skip (hidden PATH) on 3.11 and 3.14.
- No dependency was added: no APT install, no ffmpeg/ffprobe download, no network. A permanently ffprobe-equipped runner would be a new environment requirement; it is **not** fetched and is documented here as optional host tooling, not a repository dependency.

### R2 — frozen historical Git objects need preserved all-branch history (3 failures in the failed run; pass on the matched baseline)

- Symbols/tests: `tests/gate0/unit/test_evidence_projection.py::test_capture_frozen_fixture_and_guarantee_limits` (`git show d3d7a46…`), `tests/gate0/unit/test_evidence_seal.py::test_tasks12_13_14_16_s9_inventory_is_exact` and `::test_task15_has_no_successor_behavior_delta` (`git cat-file blob d3d7a46…`).
- Objects: blob `d3d7a4611e375317e651049bceb345fe0d879744`; commit `bf7e68e856cc64ddc5ca86be8172331320f77e74`; containing commit `e717030a docs(gate0): repair successor Task 9 plan DAG` (older revision of `docs/superpowers/specs/2026-09-27-g0-v7-task9-projection-dataflow-successor-spec.md`).
- Reachability evidence: `git cat-file -t d3d7a46…` → `blob`; `git rev-list --objects HEAD | grep -c d3d7a46…` → `0` (not reachable from `main`); `git log --all --find-object=d3d7a46…` → only `e717030ad`. In CI diagnostics the objects are available only when all branches are fetched: `git cat-file -e` exits 0 with `fetch-depth: 0` (227 branches fetched) and exits 128 in a `--single-branch` clone, shallow or full history. `actions/checkout@v4` with `fetch-depth: 0` therefore makes both objects available; this is why the checkout must stay full-history.
- Why the failed broad run hit it: CI workflow config (shallow checkout), documented in `docs/project/PYTHON_TEST_MATRIX_AND_CI.md:10` ("full history to avoid false failures when deterministic provenance references Git objects"). Not a repository/content defect.
- Repair: the new broad workflow checks out with `fetch-depth: 0` and runs a `git cat-file -e` preflight for both pinned objects, so a history-less checkout fails loudly with a clear message instead of surfacing as opaque pytest errors.
- Candidate result: all three tests pass on the candidate head in both matrices (part of the 1024 passed).

### R3 — synthetic evidence repos depended on host Git identity auto-detection (9 failures + 168 errors in the failed run, and in the matched baseline)

- Symbols/tests: 9 failures in `tests/gate0/unit/test_evidence_s8.py` (`test_n5_stdout_is_retained_without_decode_trim_or_reserialize`, `test_type_strict_boolean_true_is_not_integer_one`, `test_type_strict_arrays_are_not_scalars`, `test_exact_renderer_array_order_is_required`, `test_each_prohibited_network_entitlement_fails[…4 params]`, `test_n5_positive_exact_bytes`) and 168 fixture-setup errors in `tests/gate0/unit/test_evidence_projection.py` (92) and `tests/gate0/unit/test_evidence_boundary.py` (44) via the `n4a_lineage` fixture.
- Observable symptom: `dataclasses.FrozenInstanceError: cannot assign to field '__traceback__'` at `contextlib.py:191`, masking the underlying `gate0.feasibility.macos_stage_b_evidence_constants.EvidenceDagError: EvidenceFailureCode.EVIDENCE_REFERENCE_UNRESOLVED: Git anchor operation failed`, raised from `src/gate0/feasibility/macos_stage_b_evidence_anchor.py:119` (`_git_input`, `git commit-tree <tree> -p <parent> -m "Gate-0 S7 evidence anchor"`).
- Mechanism: the two fixtures carried Git identity only through process env (`GIT_AUTHOR_*`/`GIT_COMMITTER_*`), but `_git_input` (`:39`) passes a scrubbed environment containing only `PATH`, `HOME`, `GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=os.devnull`, `GIT_TERMINAL_PROMPT=0`, `LC_ALL=C` (`:48-55`). Git therefore fell back to host identity auto-detection. The Linux runner account has an empty gecos field, so auto-detection fails: `Author identity unknown` / `fatal: empty ident name (for <runner@runnervmtai0g…>) not allowed`, exit 128 → `EVIDENCE_REFERENCE_UNRESOLVED`.
- Attribution: **non-hermetic test fixture** (host prerequisite), not a product regression and not a macOS Stage-B product failure. Reproduced mechanism evidence on macOS by disabling auto-detection exactly as the Linux environment does: scrubbed `git -c user.useConfigOnly=true commit-tree` → same rc 128/`Author identity unknown`; with repo-local `user.name`/`user.email` the same scrubbed command succeeds. The `FrozenInstanceError` masking itself was **NOT_REPRODUCED** (7 raise/propagation probes clean on CPython 3.14.9 and 3.9.6; only a direct `setattr(exc, "__traceback__", …)` reproduces it) — the CI log string is quoted as observed evidence only, not asserted as a mechanism.
- Repair (authorized test-infra scope): both fixtures set deterministic repo-local `user.name=test` / `user.email=test@example.invalid` immediately after `git init` (`tests/gate0/unit/test_evidence_boundary.py:69-72`, `tests/gate0/unit/test_evidence_s8.py:160-163`), matching the identity the fixtures already supplied through env.
- Gate-0 product anchor code (`src/gate0/feasibility/macos_stage_b_evidence_anchor.py`) deliberately NOT modified: it is the V7 T07 phase-exact product path, hardening it is outside this milestone's authorization, and the fixture-local identity repair is sufficient. See §5 residual finding.

### R4 — synthetic-lineage identity depended on one-second wall-clock resolution (latent; exposed by the repair, repaired here)

- Symbol/test: `tests/gate0/unit/test_evidence_s8.py::test_n5_positive_exact_bytes`, splice-refusal assertion at `:454` (`capture_and_evaluate_s8(generation_a["application"], generation_b["s1"], generation_b["seal"])`). First candidate run after R1–R3 repair: `1 failed, 1022 passed, 64 skipped` on both Pythons with `Failed: DID NOT RAISE EvidenceDagError`.
- Mechanism: each synthetic lineage commits identical content (`controller.json` = `b"{}"`), identical tree, identical message `base`, identical identity. Git commit timestamps have one-second resolution, so when a fast runner builds `generation-a` and `generation-b` inside the same wall-clock second, base commit → anchor commit → evaluation commit are all byte-identical; the splice check compares `seal.parent_s7_commit_sha == context.evaluation_commit` and therefore sees one "generation" and does not refuse.
- Linux evidence: temporary probe job on the matched runner (run https://github.com/Centaurioun/video-intelligence-pipeline/actions/runs/40198555414) printed `same_second_sha_collision=True` in **2 of 4** trials with identical `author/committer test <test@example.invalid> 1792935540 +0000` for both lineages. Local macOS never collides because one lineage takes ~2–3 s there; this is why macOS could not reproduce it.
- Attribution: **latent test-fixture nondeterminism** (platform-speed dependent), not a Gate-0 product defect and not caused by the R3 repair — R3 simply allowed the code path to run on Linux for the first time.
- Repair (authorized test-infra scope): the synthetic base commit message now carries lineage name and ordinal (`f"base {root.name} {ordinal}"`), making independently built lineages deterministically distinct regardless of runner speed.
- Regression test added: `test_independent_synthetic_lineages_are_distinct_without_wall_clock_seconds` — builds three consecutive lineages, asserts three distinct anchor commits, evaluation commits and generation identities, and re-asserts the pre-leaf `S7 parent` splice refusal.
- Chronological RED → GREEN on Linux (temporary diagnostic run https://github.com/Centaurioun/video-intelligence-pipeline/actions/runs/40199585837): pre-repair fixture (fixture line reverted, new regression test retained) → `PRE_REPAIR_EXIT=1`, `2 failed, 9 deselected` with `Failed: DID NOT RAISE EvidenceDagError`; repaired fixture on the same runner → `POST_REPAIR_EXIT=0`, `2 passed, 9 deselected`.

## 3. Fixed vs unresolved

Fixed and evidenced:

- R1 host-ffprobe dependency → hermetic test (RED/GREEN above).
- R2 preserved-history objects → broad workflow `fetch-depth: 0` + explicit `git cat-file -e` preflight.
- R3 host Git identity dependency in the two synthetic-repo fixtures → repo-local deterministic identity (macOS mechanism evidence + Linux full-suite green).
- R4 second-resolution lineage identity → lineage-unique base commit + regression test (Linux RED/GREEN above).
- CI visibility/documentation drift: new owned broad workflow (`tests/gate0` selection on 3.11 + 3.14) and `docs/project/PYTHON_TEST_MATRIX_AND_CI.md:5` now lists all three Gate-0 workflows instead of only the smoke workflow.

Unresolved / honest limitations:

- **No matched pristine-main Linux baseline existed before this goal** (`integrated-ci-disposition-20261025.md:12`: `NOT_OBSERVED`). It now exists at run 40197095252 (pristine main + full-history checkout). The original failed run's 3 extra failures are fully explained by its shallow checkout (workflow revision `f645609f8`, now superseded on main).
- **Product-level Git-identity portability finding is not repaired.** `macos_stage_b_evidence_anchor._git_input` still relies on host Git identity auto-detection succeeding; hosts with an empty gecos field (or no configured identity) would still fail. This is a real portability finding, recorded for a separately scoped packet (T07 phase-exact path in `docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v7.md`), not changed here because product code is outside this milestone's authorization.
- `FrozenInstanceError` is `NOT_REPRODUCED` locally; only the literal CI log string is observed evidence.
- Linux behavior is proven only by CI runs; macOS local runs cannot reproduce Linux-specific conditions (empty gecos, no ffprobe, fast clock) and are labeled as such.
- The broad suite's 64 skips are the same pre-existing host-tool/real-media guards observed in the matched baseline; no new skips/xfails were introduced (diff adds zero skip/xfail markers).
- `tests/gate0/unit/test_evidence_boundary.py`'s `n4a_lineage` fixture received only the identity repair; its lineages are used once per test, so no second-resolution cross-lineage comparison exists there. Residual per-test timing sensitivity of that fixture was not observed and is not claimed as measured.

## 4. Verification summary

| Check | 3.11 | 3.14 |
|---|---|---|
| Local macOS pristine-main baseline `pytest -q tests/gate0` (`eaa90f3b9`, before repairs) | 1087 passed | 1087 passed |
| Local macOS candidate full suite (R1–R3 repaired, before R4 commit) | 1087 passed | 1087 passed |
| Local macOS candidate full suite at candidate head (`f658b815c`, serial) | 1088 passed | 1088 passed |
| Local targeted D-1 selection (10 D-1/frozen-contract files) | 320 passed | 320 passed |
| CI broad Gate-0 workflow, candidate head (run 40199574465) | 1024 passed, 64 skipped | 1024 passed, 64 skipped |
| CI D1 integrated regressions, candidate head (run 40199574431) | success | success |
| CI Python synthetic smoke, candidate head (run 40199574462) | success | success |
| CI matched pristine-main baseline (run 40197095252) | 10 failed, 845 passed, 64 skipped, 168 errors | same |

Counts reconciliation: candidate broad = **1088** collected = 1024 passed + 64 skipped on Linux, versus **1088 passed** on macOS (the 64 Linux skips are host-tool/real-media guards that run on macOS where ffprobe exists; no test was dropped). The original failed run and the matched baseline both collected 1087, before R4's regression test existed.

Local execution honesty note: one pair of full-suite runs launched at the same instant on the single macOS host produced transient fixture-setup errors in pre-existing tests (24 errors/1 failure on 3.11; 27 errors/1 failure on 3.14) that were **not reproduced** in five subsequent serial or staggered full-suite runs at the same head (`1088 passed` each) nor in CI, where each matrix entry runs on an isolated runner. It is recorded here as an uncharacterised local concurrency artifact of the measurement host, not as candidate-diff behavior; the reviewer independently observed the same class of local-concurrency noise (review memo F5).

## 5. Authority, WBS eligibility, and boundaries

Authority analysis: `authority-and-wbs-analysis-20261025.md` / `.json` in this directory. Summary: new dev-only broad workflow authorized by `docs/project/PYTHON_TEST_MATRIX_AND_CI.md:3,7,8,10,13-14` and the existing dev-only CI precedent; the three test files are not frozen (V7 plan §11 writer paths; atlas node `H3-A04` write domain), with hard limits preserved (no assertion weakening, no skip/xfail, manifest/plan/protected blobs untouched, test ids stable); the product anchor fix is **not** authorized in this milestone.

WBS G0.1.4 checkboxes demonstrably eligible for checking (WBS itself is **not** edited by this PR; checkmark application belongs to the canonical-main integrator):

- line 68 `- [ ] Inventory only actual missing behavior, incomplete macOS Stage-B prerequisites and source-use blockers.` — **interpretive eligibility**: the inventory produced here is Linux CI host prerequisites (`ffprobe` absence; host Git identity / empty-gecos) plus fixture nondeterminism (R4), and the macOS Stage-B prerequisite scope is unchanged (none added, none retired). The canonical-main integrator should confirm this mapping before checking the box; it is not claimed as an unambiguous fit.
- line 69 `- [ ] Record exact symbol/test/host-evidence status and `NOT_OBSERVED` separately.` — eligible: this memo records exact symbols (`_git_input`, `create_s7_anchor`, `resolve_executable`), exact tests/counts (13/842/64/168; 10/845/64/168; 1024/64/0), exact host evidence (Python versions, git 2.55.0, empty gecos, no ffprobe) and `NOT_OBSERVED` items separately (no matched Linux baseline existed then; `FrozenInstanceError` mechanism not reproduced; product anchor portability not fixed).

Not advanced: line 67 (no executable code/config change to match the contract), line 66 parent (stays unchecked), line 72 already-checked D-1 record untouched.

Boundaries honored: no real/protected archive access, no model operation/download, no provider/cloud call, no Gate promotion, no production operation, no destructive Git, no WBS checkmark edit, no handoff edit, no frozen contract change, no product code change, no test dependency broadening, no new external dependency, PR open and **not merged**. Only files changed: three dedicated test-infrastructure files, one new CI workflow, `docs/project/PYTHON_TEST_MATRIX_AND_CI.md`, and this run record.

Independent review: `review-independent-g0-1-4-20261025.md` (same directory) — verdict **APPROVE WITH MINOR**, no blockers; its minor findings (candidate-head counts 1088, stale D-1 link, uncommitted run records, stale dependency sentence in `docs/project/PYTHON_TEST_MATRIX_AND_CI.md`, interpretive WBS line 68) are corrected by/referenced in this memo or the final docs commit.

Open items required before merge (owner/integrator): final green CI on the exact final head, and separate disposition for the `_git_input` portability finding.