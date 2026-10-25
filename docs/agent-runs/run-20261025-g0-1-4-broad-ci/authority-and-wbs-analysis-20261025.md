# Authority and WBS G0.1.4 eligibility analysis — broad Gate-0 CI baseline repair (2026-10-25)

**Run:** `run-20261025-g0-1-4-broad-ci` (milestone G0.1.4 broad Gate-0 CI baseline repair)
**Base:** `eaa90f3b984bae84f97f0cb229521378b24b7717` (`main` merge PR #191) on branch `repair/g0-1-4-broad-ci-baseline-20261025`, worktree `.worktrees/g0-1-4-broad-ci-20261025`
**Analyst:** worker `contract-scoper` (read-only authority analysis; machine summary in `authority-and-wbs-analysis-20261025.json`)
**Analysis date:** 2026-10-25 (Europe/Istanbul)

## 0. Method and explicit non-actions

This memo is an authority/contract analysis plus independently reproduced root-cause probes. Nothing under `src/`, `tests/`, `.github/`, or the WBS was modified by this worker; the only writes are these two files in `docs/agent-runs/run-20261025-g0-1-4-broad-ci/`. No commit, no push, no network access was used. Two other workers had in-flight edits in the tree while this analysis ran (`tests/gate0/media/test_bounded_process.py`, then also `tests/gate0/unit/test_evidence_boundary.py` and `tests/gate0/unit/test_evidence_s8.py`, plus the untracked new workflow); their content was read but not authored here.

Where this memo cannot establish a fact locally it says `NOT_OBSERVED` rather than inferring it — in particular the Linux Actions outcome itself.

## 1. Bottom line

| # | Question | Answer |
|---|---|---|
| Q1 | Are the three test files frozen / byte-identity-pinned? | **No.** No freeze manifest, contract registry, interface manifest, or atlas fingerprint pins any of them; the evidence-DAG V7 plan lists two of them as *writer* paths, and the Remaining-Work Atlas lists one as a *write domain*. Fixture-only hermetic edits are inside this milestone's test-infrastructure scope. |
| Q2 | Is a new broad Gate-0 CI workflow authorized? | **Yes, as ordinary development CI, with conditions** — dev-only/model-free scope and the exact already-documented dependency set/pinned pins; no new dependency, no ruleset/required-check change, no Gate or acceptance claim. The repo's CI policy scopes CI by *kind of check*, not by a closed workflow list, and a second Gate-0 workflow is already precedented. |
| Q3 | Is the `_git_input` product-code repair authorized? | **No.** Product code is outside this milestone's write scope, and `src/gate0/feasibility/macos_stage_b_evidence_anchor.py` is a phase-exactly-owned path in the approved V7 plan (`T07_GIT_ADD`). The defect is fully mitigated by fixture-local git identity, so no product change is needed for hermeticity. Record as a latent portability finding requiring separate disposition. |
| Q4 | Which G0.1.4 items are eligible for a checkmark? | Only the **record-status** bullet (`WBS:69`) is directly eligible, and only after the run evidence exists and the tracker is updated **on canonical `main`**. Bullet `WBS:67` is not advanced by this milestone at all; bullet `WBS:68` is eligible only with a scope qualifier. Editing the WBS is **not permitted** for this milestone. |
| Q5 | Pre-existing claims needing reconciliation? | Five recorded positions need reconciliation or explicit `NOT_REPRODUCED` treatment; the most important is the `FrozenInstanceError` causal story in the D-1 CI disposition, which is **not reproducible** on this host and must not be restated as established fact. |

## 2. Q1 — freeze status of the three test files

### 2.1 Nothing freezes them

- No freeze manifest names any of the three files. A filename scan for `*freeze*` returns only unrelated artifacts (`.orchestration/goals/C04_…/candidate-freeze-receipt.json`, `.orchestration/area-control/E/receipts/E02-MAT1-freeze-20261006.json`, `tests/gate0/unit/test_config_freeze_d1.py`, `src/gate0/config_freeze.py`), and a repo-wide grep of `test_evidence_boundary.py` in JSON/YAML/Markdown hits only Remaining-Work-Atlas/orchestration records plus the V7 plan.
- `test_bounded_process` appears in only two records: `docs/agent-runs/run-20261025-gate0-d1-lane-a/reviews/integrated-ci-disposition-20261025.md` and `docs/agent-runs/2026-10-25-four-gate-wave2/gate0-measured-media-execution.md`. Neither freezes it.
- The V7 plan's freeze wording covers other surfaces, not these tests: `docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v7.md:23995` — "`tests/gate0/conftest.py`, C² contracts, historical plans and every protected path outside §11 remain unchanged." (`tests/gate0/conftest.py` does not exist at this base, so that clause is moot.) Its remaining material: `:22019` "byte-identical final inventory/order", `:23446` recorder snapshots, `:23957` controlled FV plan block, `:25507` "every pre-existing S7/S9 path byte-identical in S13" — none is a test-file digest pin.

### 2.2 They are explicitly *writable* surfaces in the delivery plan

- `docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v7.md:24215` ("Exclusive writer ownership and phase-exact changed-path sets") lists `tests/gate0/unit/test_evidence_boundary.py` under Task 8 and `tests/gate0/unit/test_evidence_s8.py` under Task 10 as **writer** paths, inside a 44-PRE / 45-POST phase-exact changed-path envelope.
- `.orchestration/remaining-work/atlas/atlas.json` `nodes[27]` (`H3-A04`, state `PLANNED`) has `write_domain` containing `tests/gate0/unit/test_evidence_boundary.py`. No atlas node owns `tests/gate0/unit/test_evidence_s8.py` or `tests/gate0/media/test_bounded_process.py` (no atlas `write_domain` contains any `tests/gate0/media` path); that atlas predates this milestone, so it is corroborating, not governing.
- The evidence manifests constrain themselves, not the tests: `tests/gate0/unit/evidence_dag_interface_manifest.py:1-3` — "Plan-owned V7 interface truth copied from approved plan blob aad90adf. **Do not edit this manifest to match implementation output.**" Neither `evidence_dag_interface_manifest.py` nor `evidence_dag_oracle_manifest.py` contains test-file digests.

### 2.3 Consequence for this milestone

Fixture-only hermetic edits that set **repo-local** git identity (proved sufficient in §4.3) and replace a host-PATH probe with a constructed PATH are inside the milestone write scope the Lead stated ("CI workflow and dedicated test-infrastructure files needed for this goal only"). Hard limits:

1. **No assertion weakening.** `docs/agent-runs/2026-10-25-g0-evidence-integrity-wave3/acceptance/ACCEPTANCE.md:138-139` shows the accepted precedent of an added assertion described as a "test-strengthening commit"; the inverse (relaxing or deleting an assertion, adding skips, `xfail`) would be a scope breach, not a repair.
2. **Do not touch `evidence_dag_interface_manifest.py`** (self-declared plan-owned truth), the V7 plan, or the frozen doc blobs (`docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v7.md:24004-24012` lists the immutable protected doc blobs: Rev18 spec `21e651503bff6dc2b369ad45923d16a3af8adf1c`, ruling, owner approval, v1–v5 plans).
3. Test **names/ids** should stay stable: they are the selector surface for the existing targeted workflows and for the recorded failure counts.
4. Base-state dependency: `tests/gate0/media/test_bounded_process.py:41-43` (HEAD) is the host-dependent test — `def test_resolve_executable_returns_absolute_path_for_bare_name():` / `resolved = resolve_executable("ffprobe")` / `assert os.path.isabs(resolved) and os.path.isfile(resolved)` — the single unguarded `ffprobe` dependency in the suite (all real-media modules carry module-level skips: `tests/gate0/media/test_real_probe.py:29-31`, `tests/gate0/media/test_real_decode.py:32-33`, `tests/gate0/media/test_source_integrity.py:49-51`, `tests/gate0/integration/test_media_end_to_end.py:65-67`).

## 3. Q2 — authority for a new broad Gate-0 workflow

### 3.1 Authorizing text

- Milestone grant (task packet for this run): the write scope is "CI workflow and dedicated test-infrastructure files needed for this goal only", and the planned repair (a) is "new workflow `.github/workflows/` (broad tests/gate0 suite, 3.11/3.14, fetch-depth 0, existing locked deps only)".
- The repo CI policy authorizes this **kind** of check and pins its inputs: `docs/project/PYTHON_TEST_MATRIX_AND_CI.md:3` — "Scope: development-only, model-free / protected-media-free regression checks. This document does not authorize real archive execution, model downloads, provider calls, production editing, or Gate promotion."; `:7` — "**CI interpreter matrix:** CPython **3.11** and **3.14** (Ubuntu GitHub-hosted runner)."; `:8` — "**Dependency inputs:** `requirements/gate0.lock` pins `pytest==8.3.3`; smoke workflow additionally installs `jsonschema==4.26.0` and `numpy>=2.3,<3` / `pillow>=11.1,<13`… Neither downloads models or archive media."; `:10` — "**Git checkout:** full history to avoid false failures when deterministic provenance references Git objects."; `:13-14` — "Do not declare the matrix green until both GitHub Actions jobs have completed successfully on the exact candidate commit. A blocked or unavailable Actions runner is `NOT_OBSERVED`, not PASS. The Owner decides whether to make these checks required for merging later; **no GitHub ruleset changes are part of this work.**"
- The document names only `python-synthetic-smoke.yml` at `:5`, and that naming is descriptive of the *smoke* workflow's scope, not a closed allow-list: no authority document forbids additional workflows (grep of `docs/architecture`, `docs/decisions`, `docs/project`, `AGENTS.md`, `docs/INDEX.md` for `.github/workflows` returns only that line; no "do not add workflow" text exists anywhere).
- Precedent: `.github/workflows/gate0-d1-integrated-regressions.yml` already exists as a second, targeted D-1 workflow added with **no** amendment to `PYTHON_TEST_MATRIX_AND_CI.md`.

### 3.2 The in-flight workflow's load-bearing claims are independently verified

The untracked file `.github/workflows/gate0-broad-synthetic-regressions.yml` (73 lines; authored by another worker, read-only here) makes three factual claims. All three check out on this host:

1. *"the frozen Gate-0 evidence tests read exact historical Git objects… reachable only through the preserved archive history ref"* — verified: `d3d7a4611e375317e651049bceb345fe0d879744` is a `blob` and `bf7e68e856cc64ddc5ca86be8172331320f77e74` is a `commit`; both are reachable from `refs/remotes/origin/archive/history/branch-preservation-v3-20261008` but **not** from `main` (`git rev-list main --objects` → 0 hits each; the archive ref is not an ancestor of `main`).
2. *"A shallow checkout makes those tests fail"* — verified by a local clone simulation: `--depth=1 --single-branch --branch main` leaves both objects absent (`cat-file -e` exit 1), while an all-branch+tags fetch makes both resolve.
3. *"No new external dependency"* — verified: the install step is `requirements/gate0.lock` plus the same three pins already documented at `PYTHON_TEST_MATRIX_AND_CI.md:8`; nothing else is installed and no model/media download occurs.

The workflow also adds a `git cat-file -e` pre-flight for exactly those two SHAs before pytest, which converts the fragile dependency on the archive ref into a loud, localized failure. Residual risk: if `origin` deletes the `archive/history/branch-preservation-v3-20261008` branch, the broad workflow cannot run — the guard surfaces that honestly, but the dependency is not documented in `PYTHON_TEST_MATRIX_AND_CI.md` (only the generic `:10` sentence exists).

Consumers that will fail without those objects: `tests/gate0/unit/test_evidence_seal.py:19,98,111,121` and `tests/gate0/unit/test_evidence_projection.py:982`.

### 3.3 Conditions on the authorization

1. **Dependency freeze:** no `apt-get`/`brew`/system mutation and no new package (`AGENTS.md:189` — "Routine prerequisite authority does not authorize `sudo`, Homebrew/apt/yum or equivalent system-wide mutation…"), install only the lock plus the three documented pins. Note that installing `ffprobe` on the runner is therefore **not** an available fix; the ffprobe failure must be solved in the test, which is what repair (c) does.
2. **No merge-policy change:** no required-check/ruleset edits (`PYTHON_TEST_MATRIX_AND_CI.md:13-14`).
3. **Evidence requires an actual run on the exact candidate commit** (`:13`); a local pass, a draft workflow, or a runner outage is `NOT_OBSERVED`, not PASS. Because the new workflow's only events are `pull_request`/`push:main`/`workflow_dispatch`, evidence requires either a PR against `main` or a manual dispatch on the repair branch — a local green is never sufficient.
4. **No Gate/acceptance claim:** `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md:115` — "Passing tests alone do not grant main-merge authority."; `GATE_0_EXPERIMENT_CONTRACT.md` is untouched by any CI change; `MAIN_AGENT_SYNC_PROTOCOL.md:100` — "Canonical main mutation requires explicit owner authorization…".
5. **Framing constraint:** a Linux red/green on macOS Stage-B evidence tests is a *portability* observation, not a product-defect verdict and not host certification. This is the same boundary the D-1 lane drew for itself: `integrated-ci-disposition-20261025.md:17` — the targeted matrix runs "without trying to certify unrelated macOS Stage-B resource-dependent tests on Linux"; `:19` — "A future main-line representative/local environment may independently rerun full Gate0; do not silently call Linux broad green." The new workflow deliberately reintroduces that broad Linux execution; that is in scope, but its result must be reported with that same qualification.
6. **CI-policy doc bookkeeping:** at the analysis base `PYTHON_TEST_MATRIX_AND_CI.md:5` named a single workflow (see §6.6). While this memo was being written, a concurrent in-flight edit by another worker (`ci-repair-worker`) was observed in `git status`/`git diff` that rewrites that line into a three-workflow list and adds a sentence about the `git cat-file -e` pre-flight. That edit is **uncommitted and not mine**; this memo does not rely on it, and it does not change any verdict here. Whichever state merges, the requirement is the same: the workflow file and the policy doc must not disagree at the PR head, and the doc amendment is not authorizing text for the milestone (it is descriptive).

### 3.4 What is NOT authorized

Running real corpus/media, model or provider calls, changing required checks, deleting/renaming the archive history refs, `pip install` of anything outside the lock + three pins, and any claim that broad Linux CI constitutes Gate-0 acceptance, macOS Stage-B attestation, or a merge authorization.

## 4. Q3 — the `_git_input` product observation is real but NOT an authorized repair

### 4.1 Mechanism (independently reproduced)

`src/gate0/feasibility/macos_stage_b_evidence_anchor.py:39` `def _git_input(argv: tuple[str, ...], cwd, input_bytes: bytes | None = None) -> bytes:` builds `subprocess.Popen` with a scrubbed environment (L46-55) containing exactly `PATH`, `HOME=str(Path.home())`, `GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=os.devnull`, `GIT_TERMINAL_PROMPT=0`, `LC_ALL=C` — no `GIT_AUTHOR_*`, `GIT_COMMITTER_*`, or `EMAIL`. `create_s7_anchor` then requires `mktree`/`commit-tree` (L167-173).

Consequence: committer/author identity must be auto-detected from the host. On this macOS host the scrubbed-env `git commit-tree` succeeds and `git var GIT_AUTHOR_IDENT` yields `Yusuf <yusuf@Yusuf-MacBook-Pro.local> …` — it works only because the hostname contains a dot and git falls back to `user@hostname`. A GitHub `ubuntu-latest` hostname is dotless, so git's "unable to auto-detect email address" path makes `commit-tree` exit non-zero, and `:110-112` maps **any** non-zero exit to `raise _fail("Git anchor operation failed")`; because `:18` `_FAILURE = EvidenceFailureCode.EVIDENCE_REFERENCE_UNRESOLVED`, the platform failure surfaces as the same code the evidence tests use for genuine unresolved refs. The stderr is discarded, so the CI log cannot show git's identity message.

The same scrubbed env **is** compatible with repo-local identity: with `GIT_CONFIG_NOSYSTEM=1` and `GIT_CONFIG_GLOBAL=/dev/null`, git still reads `.git/config`, so `git config user.name/user.email` inside the synthetic repo makes `commit-tree` succeed (verified). That is the hermetic fix, and it lives entirely in the test fixtures.

### 4.2 Why the product edit is not authorized here

1. Milestone scope (task packet): "Product code, frozen contracts, WBS checkmarks, handoffs, Gate-1/2 files, and any new external dependency are out of scope."
2. The module is phase-exactly owned by the approved plan: `…implementation-plan-v7.md:983` (`T07_GIT_ADD` argv `git add src/gate0/feasibility/macos_stage_b_evidence_anchor.py tests/gate0/unit/test_evidence_anchor.py`) with `T07_GREEN` pinned to `tests/gate0/unit/test_evidence_anchor.py` (`:960-975`) and §11 requiring exact changed-path set equality. An out-of-plan edit to the anchor module would be a plan deviation — a different authority class from a test-fixture repair.
3. It is not needed for the milestone's success criterion: fixture-local identity makes the tests host-independent without weakening anything (§4.3).
4. `GATE_0_EXPERIMENT_CONTRACT.md` does not pin a host (no macOS/host match at all), so the limitation is a real portability finding — but "real finding" is not "authorized edit".

### 4.3 Recommendation

**Repair now? No. Record as unresolved with disposition requirement.** Recommended wording for the run memo/PR: the anchor path is host-identity-dependent by construction; CI-hermeticity is achieved at the fixture level by repo-local git identity; if the product should be host-independent, that is a separate bounded packet with product write scope and a V7-plan/T-07 disposition (or a successor decision), not a side-effect of a CI repair. The fixture-level fix is independently proven sufficient.

### 4.4 Honesty note on the recorded `FrozenInstanceError`

`integrated-ci-disposition-20261025.md:12` records the anchor failure "surfacing as `FrozenInstanceError: cannot assign to field '__traceback__'` when a frozen dataclass exception is propagated through contextlib". That mechanism is **NOT_REPRODUCED**:
- `src/gate0/feasibility/macos_stage_b_evidence_constants.py:37-49` is `@dataclass(frozen=True) class EvidenceDagError(Exception)`.
- On the repo venv CPython 3.14.9 and on CPython 3.9.6, the real class propagates cleanly through bare `raise`, `contextlib.suppress`, in-`except` chaining, `raise … from exc`, explicit re-raise, bare re-raise, and raising one instance twice; likewise the real failing code paths (`git rev-parse` non-zero → `EvidenceDagError(EVIDENCE_REFERENCE_UNRESOLVED, "Git anchor operation failed")`; `OSError` path → `"…: FileNotFoundError"`).
- Only a *direct* `setattr(exc, "__traceback__", None)` produces that message; CPython sets traceback/cause/context at C level, bypassing the frozen `__setattr__`.
- No repo code assigns `__traceback__`; no assignment exists in `_pytest` or `pluggy`.

Therefore the causal story in that record is unverified (the literal log string is the only evidence, and it may come from a library path not present locally). The run memo should quote the log and mark the mechanism `NOT_REPRODUCED`/`UNEXPLAINED`, and must not bake "frozen dataclass + contextlib" into a PR rationale.

## 5. Q4 — WBS G0.1.4 eligibility

### 5.1 Editing the WBS is not permitted for this milestone

- The tracker's own rule: `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md:7` — "**track ongoing work in this file on canonical `main`**, verifying source/commit/test evidence before setting a checkmark."
- Checkmark semantics: `:36` — "`[x]` = implementation or scoped existing artifact verified on main at the checkpoint. **Not** a claim of live, production, real-archive or Gate-acceptance proof."
- Self-attestation boundary: `docs/project/STATE_MAINTENANCE_PROTOCOL.md:27` ("Owns task-local execution evidence only unless its Goal explicitly says otherwise") and `:36` ("An execution controller SHOULD NOT normally update the global `01_CURRENT_STATE_AND_HANDOFF.md` as part of its own success claim. This avoids self-attestation…").
- Canonical-main mutation requires owner authority: `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md:100`; and the ordinary flow is child candidate → milestone execution branch, "Not: `child -> automatic canonical main`" (`:119-126`).
- The only text that even describes marking checkboxes, `docs/agent-runs/2026-10-25-four-gate-first-wave/ROOT_EXECUTION_LAUNCH_PROMPT.md:72`, is explicitly "a prompt, not evidence that a local agent was launched… nor new execution authority" (`:3`).
- Task-packet boundary: "do NOT edit the WBS".

**Verdict:** `wbs_edit_permitted = false`. The Lead may only *queue* candidate checkmarks; the integrator applies them to `main` after the evidence is merged and the exact candidate SHA is recorded (`STATE_MAINTENANCE_PROTOCOL.md:98` — keep `CERTIFIED_CANDIDATE_SHA`, `CLOSEOUT_HEAD_SHA`, `REMOTE_DURABILITY` distinct).

### 5.2 Bullet-by-bullet eligibility

| WBS line | Bullet (verbatim) | Status after this milestone |
|---|---|---|
| `WBS:66` | `- [ ] **G0.1.4 — Current experiment readiness reconciliation [P]**` | **Not eligible.** Parent stays unchecked while any child bullet is unchecked. |
| `WBS:67` | `- [ ] Match executable code/configuration to current Gate-0 contract without altering its thresholds or evaluation protocol.` | **Not advanced by this milestone.** No executable code or configuration changes here (CI + test fixtures only), so there is no new evidence for a code/config↔contract match. Needs a separate reconciliation artifact (symbol/config mapping against `GATE_0_EXPERIMENT_CONTRACT.md`, including explicit "thresholds unaltered"). |
| `WBS:68` | `- [ ] Inventory only actual missing behavior, incomplete macOS Stage-B prerequisites and source-use blockers.` | **Eligible with qualifier.** The milestone produces an evidence-backed inventory of *Linux-CI/Stage-B host prerequisites* (git committer identity auto-detection, archive-history Git object availability, host `ffprobe`), each with a reproduced mechanism. Qualifier: the bullet names "macOS Stage-B prerequisites", and this milestone neither adds nor retires any **macOS** Stage-B prerequisite; the checkmark text would have to say the inventory is extended with platform-prerequisite evidence while the macOS prerequisite list itself is unchanged. |
| `WBS:69` | `- [ ] Record exact symbol/test/host-evidence status and \`NOT_OBSERVED\` separately.` | **Directly eligible.** This is exactly the shape of the deliverables: exact symbol (`_git_input`, `create_s7_anchor`, `EVIDENCE_REFERENCE_UNRESOLVED`), exact test (named files, failure/error counts, collection total), exact host evidence (macOS local green vs Linux run outcome), with `NOT_OBSERVED` recorded separately (Linux baseline equivalence, whether the three repairs exhaust the 181 non-pass outcomes, the `FrozenInstanceError` mechanism). |
| `WBS:70-72` | already-checked PR #173 / #178 / D-1 P-08 subitems | **Do not touch.** `:72` already records "broad Linux CI failure remains recorded"; it must not be rewritten by this milestone, only referenced. |
| `WBS:73` | `- [ ] **G0.1.5 — Authorized evaluation corpus [A]**` … | Out of scope; requires fresh authorization. |

### 5.3 What remains NOT_OBSERVED after a successful run

- Whether the three repairs exhaust the 13 failed / 168 errors (181 non-pass outcomes) — only the new run answers this; the recorded per-test breakdown is not in this repo.
- A matched pristine-main Linux baseline (`WBS:7` — "matched pristine-main Linux baseline remains `NOT_OBSERVED`"), which is precisely why the disposition forbids dismissing a product defect without a baseline (`integrated-ci-disposition-20261025.md:13`).
- Any macOS Stage-B attestation, real corpus/model execution, Gate-0 acceptance or promotion.
- The `FrozenInstanceError` mechanism (§4.4).
- GitHub-runner preinstalled tool state (`ffmpeg`/`ffprobe` availability), which is not observable from this host.

### 5.4 Counts reconciliation (local, verified)

`pytest --collect-only tests/gate0` on this base collects **1087** tests, and the recorded Linux outcomes sum exactly to it: 13 failed + 842 passed + 64 skipped + 168 errors = 1087 (`integrated-ci-disposition-20261025.md:9`). So the broad run had **no collection errors** and the 181 non-pass outcomes are real test failures/errors, not a load-time artifact. Local per-module counts at this base: `tests/gate0/unit/test_evidence_boundary.py` 140, `tests/gate0/unit/test_evidence_s8.py` 10 (together 150 — matching this worker's local run: `150 passed in 85.33s` on CPython 3.14.9), `tests/gate0/unit/test_evidence_seal.py` 7, `tests/gate0/unit/test_evidence_projection.py` 151.

That macOS `150 passed` is *not* Linux evidence: it is the platform contrast that motivated the hermetic repairs (run before the other workers' in-flight edits landed).

## 6. Q5 — pre-existing claims that the run memo/PR must reconcile

1. **`docs/agent-runs/run-20261025-gate0-d1-lane-a/reviews/integrated-ci-disposition-20261025.md:12`** — three named causes, one of them the `FrozenInstanceError` mechanism. That mechanism is `NOT_REPRODUCED` (§4.4). The same line's "frozen Git blob `d3d7a46…` missing in a shallow checkout" is reproduced and is a *workflow configuration* cause, not a product cause.
2. **`integrated-ci-disposition-20261025.md:9`** vs **`docs/project/PYTHON_TEST_MATRIX_AND_CI.md:10`** — the policy already required "full history to avoid false failures when deterministic provenance references Git objects", and the two existing workflows already set `fetch-depth: 0`; the failed broad run therefore violated a documented checkout requirement. The failure predates the new workflow; the new workflow exists to make that requirement explicit and guarded.
3. **`docs/project/01_CURRENT_STATE_AND_HANDOFF.md:3`** — records the same failure plus the local executor's "**A `tests/gate0`: 966 passed**" claim and "DO NOT CLAIM full Gate-0 suite green on merged main". The 966 figure is *reconcilable*, not contradictory: the D-1 PR #187/#188/#189 added six new test files before the 1087-test base, so 966 and 1087 are different bases — but the memo should say which base any "N passed" number refers to, because the handoff's three numbers (966/895/838) are otherwise easy to misread as current.
4. **`WBS:7`** — "probable runner/platform dependencies include absent `ffprobe`, missing historical Git fixture object and macOS Stage-B evidence anchor problems; matched pristine-main Linux baseline remains `NOT_OBSERVED`". This memo corroborates the object-dependency and git-identity mechanisms but **upgrades "probable" only for the mechanisms it reproduced**; the Linux outcome itself remains `NOT_OBSERVED` until the new run. WBS wording is not contradicted.
5. **`WBS:72`** ("broad Linux CI failure remains recorded") vs the new always-on broad workflow — the workflow must not be used to quietly retire that recorded red. The D-1 lane's own constraint applies: `integrated-ci-disposition-20261025.md:17,19` — the targeted matrix "does not replace or mask the broad-suite failed evidence… do not silently call Linux broad green."
6. **Doc drift (not a contradiction, in-flight resolution observed):** `docs/project/PYTHON_TEST_MATRIX_AND_CI.md:5` names only `python-synthetic-smoke.yml` while the repo has (and will have) more Gate-0 workflows; the precedent `gate0-d1-integrated-regressions.yml` is not referenced by any doc. During this analysis an uncommitted edit by another worker (`ci-repair-worker`) was observed rewriting that line into a three-workflow list plus a `git cat-file -e` pre-flight sentence. It is not mine and this memo does not depend on it; whichever state merges, workflow file and policy doc must agree at the PR head.

## 7. Handoff notes for the Lead

1. **PR/memo wording:** cite the CI policy paragraphs (`:3`, `:8`, `:10`, `:13-14`) as the authority for the workflow; cite `…plan-v7.md:24215` (writer paths) as the authority for fixture edits; state explicitly that no product code changed.
2. **Do not claim** Gate-0 acceptance, macOS Stage-B attestation, broad-suite green before the actual run, or a "frozen dataclass" root cause.
3. **Do record** in the run evidence: exact candidate SHA, both job URLs, both outcome lines, the two guarded SHAs, and the `NOT_OBSERVED` list from §5.3.
4. **Needs a separate Lead decision (outside this milestone):** whether `docs/project/PYTHON_TEST_MATRIX_AND_CI.md` is amended to name the new workflow and the archive-history-ref dependency; and whether a bounded follow-up packet should make the S7/S9 anchor path host-identity-independent.
5. **Do not touch:** WBS checkmarks, `01_CURRENT_STATE_AND_HANDOFF.md`, the owner-frozen backup branch (`WBS:15`), the V7 plan/interface manifest, or the archive history refs.

## Appendix — citation index

- Authority/CI: `docs/project/PYTHON_TEST_MATRIX_AND_CI.md:3,5,7,8,10,13,14`; `AGENTS.md:69,94,152,189,191`; `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md:100,115,119-126`; `docs/project/STATE_MAINTENANCE_PROTOCOL.md:27,36,98`.
- WBS: `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md:7,11,36-38,66-73` (G0.1.4 bullets `:67,:68,:69`, checked subitems `:70-72`).
- Freeze/ownership: `docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v7.md:983,960-975,23995,24004-24012,24215,24226`; `.orchestration/remaining-work/atlas/atlas.json` `nodes[27]` (`H3-A04`, `write_domain`, `consumed_contracts.gate0_projection_successor_spec = d3d7a46…`); `tests/gate0/unit/evidence_dag_interface_manifest.py:1-3`.
- Failure record: `docs/agent-runs/run-20261025-gate0-d1-lane-a/reviews/integrated-ci-disposition-20261025.md:3,9,11,12,13,17,19`; `docs/project/01_CURRENT_STATE_AND_HANDOFF.md:3`; `docs/agent-runs/2026-10-25-g0-evidence-integrity-wave3/acceptance/ACCEPTANCE.md:140,146`.
- Product/test surfaces: `src/gate0/feasibility/macos_stage_b_evidence_anchor.py:18,25,39,46-55,110-114,167-173`; `src/gate0/feasibility/macos_stage_b_evidence_constants.py:37-49`; `tests/gate0/unit/test_evidence_boundary.py:57,63,66,89` (HEAD); `tests/gate0/unit/test_evidence_s8.py:145,147,177` (HEAD); `tests/gate0/unit/test_evidence_seal.py:19,98,111,121`; `tests/gate0/unit/test_evidence_projection.py:982`; `tests/gate0/media/test_bounded_process.py:41-43` (HEAD).
- Workflow: `.github/workflows/gate0-broad-synthetic-regressions.yml:1-73` (in-flight/untracked at analysis time); `.github/workflows/python-synthetic-smoke.yml`; `.github/workflows/gate0-d1-integrated-regressions.yml`.
