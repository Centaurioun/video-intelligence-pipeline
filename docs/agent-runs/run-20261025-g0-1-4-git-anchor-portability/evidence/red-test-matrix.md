# RED test matrix — S7 anchor Git-identity portability (Gate-0 design task)

- Run: `run-20261025-g0-1-4-git-anchor-portability` (design-only, docs-only deliverable)
- Worktree: `/Users/yusuf/Repos/video-intelligence-pipeline/.git-anchor-worktrees/design`
- Branch / base SHA: `docs/g0-stageb-git-anchor-portability-design-20261025` @ `078fd6f4b25cc1f684b16e249700e241b79cbe1c`
- Interpreter: `/Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python` (CPython 3.11.9, pytest 8.3.3), run from worktree with `PYTHONPATH=.:src`
- Status: **design proposal only**. No `src/` or `tests/` edits, no commits, no branch changes. All probes ran in throwaway `/tmp` directories.
- Evidence-class legend: **MEASURED** = command executed in this run against base `078fd6f4b` (or against a throwaway simulated-fix copy); **PREDICTED** = not executed, stated as forecast.

Candidate fix under assessment (not implemented here): inside the private `_git_input` leaf
(`src/gate0/feasibility/macos_stage_b_evidence_anchor.py:39-140`), add fixed non-personal
`GIT_AUTHOR_NAME/EMAIL` + `GIT_COMMITTER_NAME/EMAIL` to the scrubbed env (env dict at
`:46-55`) and prepend `-c i18n.commitEncoding=UTF-8` to the `commit-tree` argv
(`:172`). Public signatures and the plan-owned interface manifest stay untouched.

Proposed identity constants (private leaf; not exported, no manifest row):
`_ANCHOR_AUTHOR_NAME = "Gate 0 S7 anchor"`, `_ANCHOR_AUTHOR_EMAIL = "anchor@gate0.invalid"`,
same values for committer, encoding literal `"UTF-8"`. Literals are proposed, not yet
approved; they are non-personal and use the reserved `.invalid` domain.

---

## 1. Placement recommendation

**Recommendation: new file `tests/gate0/unit/test_evidence_anchor.py`.**

Facts (MEASURED unless labelled):

- V7 Task 7's required test path is `tests/gate0/unit/test_evidence_anchor.py`
  (`docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v7.md:25125`).
  It is in Task 7's exclusive write-path set (`:24225`), in the changed-path sets
  (`:24267`, `:24319`), and is the `T07_RED`/`T07_GREEN`/`T07_GIT_ADD` argv
  (`:950`, `:967`, `:984`).
- The file is **absent** at base `078fd6f4b` (`ls` → no such file). Historical Task-7
  content exists only on non-ancestor refs (e.g. `git ls-tree -r 3683eaf25 -- tests/gate0/unit/test_evidence_anchor.py`
  shows it; `git merge-base --is-ancestor 3683eaf25 HEAD` is false). At base, S7 anchor
  behavior is exercised indirectly by `test_evidence_s8.py` and
  `test_evidence_boundary.py` fixtures.
- Tradeoff — new file: restores the V7-mandated path and keeps Task-7 anchor-identity
  concerns out of the Task-10-owned N5 file; cost is that its node IDs are not in V7's
  closed expected-node inventory (`"schema": "G0_REV18_V7_EXPECTED_NEW_TEST_NODE_IDS_V1"`,
  plan `:7425`, node lists `:7491-7493`, `:7568-7570`, prefix block `:7925`). **A successor
  plan must either declare the new node IDs explicitly or record an approved delta**
  (see §6, blocker flag 1).
- Tradeoff — extend `test_evidence_s8.py`: that file is the Task-10 exclusive path
  (plan `:24225` row 10) with docstring `"""WP-10 verifier-owned N5 S8 extraction regressions."""`
  and a dense lineage harness (`test_evidence_s8.py:145-223`). Adding anchor-identity
  regressions there mixes Task 7/10 ownership and would still require an inventory delta.
  Extending `test_evidence_boundary.py` (Task 8 path, docstring
  `"""N4a exact-instance boundary and expectation-free oracle regressions."""`) is worse:
  it drags N4a fixtures into the S7 writer contract.

Required module docstring / comments for the new file:

```python
"""S7 anchor Git-identity portability regressions (successor to V7 Task 7).

Scope: the private Git leaf only (macos_stage_b_evidence_anchor._git_input).
Public signatures and the plan-owned interface manifest are intentionally
unchanged. The anchor identity asserted here is a proposed fixed, non-personal
constant; commit timestamps remain host wall-clock and are not evidence.
"""
```

Inside the file, comment (a) that repo-local identity is set in fixtures for
hermetic setup only and must not be needed by the product after the fix — mirroring
the existing comment at `test_evidence_s8.py:160-163`; (b) that the same-second
alignment helper is test infrastructure, not a product uniqueness contract, and
that cross-second SHA variance is contractually allowed because timestamps are host
wall-clock and not evidence; (c) that the fixed identity literals are normative and
must be updated together with the successor-plan text, never silently.

---

## 2. Proposed test matrix

Proposed file: `tests/gate0/unit/test_evidence_anchor.py` (new). All tests use the
private root-discovery monkeypatch only. RED values below are MEASURED in this run
(throwaway `/tmp/proposed-tests/test_evidence_anchor.py`; identical test bodies were
executed; aggregate result in §5).

| ID / test name | Fixture / precondition | Action | RED assertion on `078fd6f4b` (MEASURED failure) | GREEN assertion after minimal fix | Contract trace |
|---|---|---|---|---|---|
| **T1** `test_anchor_identity_is_fixed_and_non_personal` | `_repo(tmp_path,"repo")`: `git init`, repo-local `user.name/email` = `identity-a`, controlled base commit; monkeypatch `git_mod._discover_repository_root_from_module_location` | `anchor_mod.create_s7_anchor(base, _artifacts())`; read `git cat-file -p <commit>` | `author`/`committer` lines are `identity-a <identity-a@example.invalid> …`; assertion `lines[0].startswith("author Gate 0 S7 anchor <anchor@gate0.invalid> ")` fails; no `encoding` header | same assertion passes for both lines; no host/user marker; no `encoding` header | Rev18 §9 TABLE-STAGES N3 (`…spec…:325`); P18a (`:480`); V7 Task 7 (`…plan-v7.md:25125`) |
| **T2** `test_anchor_sha_is_repository_identity_independent` | Two temp repos `left` (identity-a) / `right` (identity-b) with **identical controlled base commit** (fixed `GIT_AUTHOR_DATE`/`GIT_COMMITTER_DATE` in the setup helper, same tree/message); assert `base_left == base_right` | Same-second pair: create anchor in `left`, then in `right`, same parent/tree/artifacts | `assert first == second` fails: measured `fa30b786e01ff779b5e76c62df9d4fb5bc05fa0b` vs `f2c6582a24825f47629a02feba925d5278267d40` (same parent `7cf1311885824fa626f19afc3a3aee4b04e5c9f3`, identical tree, same second) | SHAs equal | Rev18 N3 (:325); portability finding PR #194; V7 Task 7 (:25125) |
| **T3** `test_anchor_sha_is_repository_encoding_independent` | One repo, controlled base; create anchor plain, then `git config i18n.commitEncoding ISO-8859-1`, create again on same parent; same-second alignment loop | Compare both commit objects | SHAs differ (`eb6316477cedcfea4c57d63a100f9e3c77c700db` vs `e1d8db71e6f759dec8662d6076d6aae001179b3f`) and the encoded commit contains `encoding ISO-8859-1`; header assertion fails | SHAs equal; no `encoding` header | N3 (:325); V7 Task 7; scrubbed-env leaf (:46-55) |
| **T4** `test_missing_repository_identity_still_creates_verified_anchor` | Repo with **no** `user.name/email`, `user.useConfigOnly=true`; base commit created with fixture env identity | `create_s7_anchor` then `verify_s7_anchor` | Raises `EvidenceDagError: EvidenceFailureCode.EVIDENCE_REFERENCE_UNRESOLVED:Git anchor operation failed`; raw scrubbed `git commit-tree` exits 128 with `Author identity unknown … fatal: no email was given and auto-detection is disabled` | Create succeeds; `verify_s7_anchor(...).passed is True`; identity is the fixed anchor identity; no host/user leak | N3 (:325); PR #194 finding (`docs/agent-runs/run-20261025-g0-1-4-broad-ci/broad-ci-baseline-repair-disposition-20261025.md:50-53`, `:59-60`) |
| **T5** `test_product_identity_ignores_caller_process_environment` | Repo with repo-local identity `repo-local`; test process env sets `GIT_AUTHOR_NAME=hostile`/`GIT_AUTHOR_EMAIL=hostile@example.invalid` etc. | `create_s7_anchor`; read commit ident | Author is `repo-local <repo-local@example.invalid> …`; fixed-identity assertion fails (product ignores `os.environ` but trusts repo config) | Author is fixed anchor identity | scrubbed-env leaf (:48-55); N3 (:325) |
| **T6** `test_anchor_creation_preserves_repository_state` | One repo, controlled base | Snapshot `.git/config` bytes, `for-each-ref`, `status --porcelain`, `rev-parse HEAD`, `rev-list --all`; create anchor; compare | Passes today (lock): all byte-identical; product does not write `.git/config` | Same | scenario (v); P18a (:480); V7 Task 7 |
| **T7** `test_anchor_creation_is_byte_exact_and_p18a_holds` | One repo, controlled base; `_artifacts()` with exact 4-role tuple | Create; verify; read `git cat-file blob <sha>:<path>` for each path | Passes today (lock): `anchored` path tuple `("S1.json","S2.plist","S3.json","S4.json")`; `verify.passed is True` (`failure_code is None`); per-path raw bytes and SHA-256 equal frozen artifact bytes; no artifact files appear in worktree | Same | `git_mod.read_blob_at` semantics; P18a (:480); N3 (:325) |
| **T8** `test_anchor_creation_is_idempotent_within_one_second` | One repo, controlled base; second repo with different base `message` for parent-distinctness | Same-second pair of identical `create_s7_anchor` calls; then distinct artifacts; then distinct parent; re-verify | Passes today (lock): identical inputs → identical SHA in the same second; repeated creation accepted (no uniqueness refusal); both verify; distinct artifacts → distinct SHA; distinct parent → distinct SHA | Same | scenario (iii); P18a (:480); s8 lineage distinctness relies on unique base messages (`test_evidence_s8.py:167-171`), not anchor uniqueness |
| **T9** `test_anchor_failure_code_matches_stage_table_n3` | One repo; parent argument is a valid 40-hex **blob** object id (non-identity failure trigger) | `pytest.raises(EvidenceDagError)`; inspect `code` | `code is EvidenceFailureCode.EVIDENCE_REFERENCE_UNRESOLVED` (reason `"S7 parent is not a commit"`); assertion for `PREBUILD_ANCHOR_NOT_FROZEN` fails | `code is EvidenceFailureCode.PREBUILD_ANCHOR_NOT_FROZEN` | Rev18 N3 (:325); failure table (`…spec…:2189`); `EVIDENCE_REFERENCE_UNRESOLVED` is documented for N7 dangling references (`:2208`), not for S7 writer failures |

Notes:

- T1 is the primary RED assertion and is **timestamp-free** (identity content only), so
  its RED does not depend on the same-second harness. T2/T3/T8 need the same-second
  pair; the helper uses wall-clock alignment plus bounded retry (measured attempt 1 in
  every probe run).
- T9 is a separate, decision-gated finding: current `_FAILURE = EvidenceFailureCode.EVIDENCE_REFERENCE_UNRESOLVED`
  (`macos_stage_b_evidence_anchor.py:18`) is the code for *every* anchor failure.
  Rev18 N3 assigns `PREBUILD_ANCHOR_NOT_FROZEN` to the S7 freeze stage, while
  `EVIDENCE_REFERENCE_UNRESOLVED` is the N7 dangling-reference code. The portability
  fix does **not** require the mapping change; it is a spec-traceability fix that
  should be decided and recorded separately. Under Option A (identity injection) T4
  and T9 are both reachable and non-conflicting. Only under Option B ("keep failing,
  but use code N3") would T4 be replaced by "missing identity fails-closed with N3 and
  no host leak"; the successor plan must pick exactly one.

### Measured empirical behaviour behind the RED rows (throwaway probes)

Consolidated probe (`/tmp/anchor-matrix-probe/probe3.py`, `probe4.py`; results copied
below; also independently reproduced in the sibling probe log
`docs/agent-runs/run-20261025-g0-1-4-git-anchor-portability/evidence/probe-raw/probe-run.log`):

- Divergent repo identity, **same** parent/tree/artifacts/same second:
  `fa30b786…` vs `f2c6582a…`; trees equal; ident lines differ (current code).
- Same repo, flip repo-local identity between two creations on one parent, same
  second: `sha_equal False`, ident lines flip (current code).
- Controlled encoding flip on one parent (same ident/epoch): plain
  `eb6316477cedcfea4c57d63a100f9e3c77c700db` vs encoded
  `e1d8db71e6f759dec8662d6076d6aae001179b3f`; encoded commit has `encoding ISO-8859-1`;
  trees/parent equal.
- Missing identity: product raises `EVIDENCE_REFERENCE_UNRESOLVED` /
  `"Git anchor operation failed"`; exception text contains no home/user/host markers;
  raw scrubbed `commit-tree` rc 128 with the exact stderr quoted in T4.
- Hostile caller process env: current product commit identity is the repo-local
  identity, not `os.environ` (`G_ident = repo-local`), i.e. process-env isolation
  already holds but fixed identity does not.
- Candidate-fix simulation (copy of the module with fixed env identity + `-c
  i18n.commitEncoding=UTF-8`): differing repo identities + differing
  `i18n.commitEncoding`, same controlled parent, same second → **identical SHA**
  `feb463f2e83d835a7afa007b4249b162e0bb33f6`; ident lines
  `Gate 0 S7 anchor <anchor@gate0.invalid>`; no `encoding` header; encoded-config repo
  under the fix → `f8254260b1887c78003c5729ae9c568f95ab3b00`, no header.
- Preservation (current code): `.git/config` bytes, `for-each-ref`, `status
  --porcelain`, `HEAD`, `rev-list --all` all unchanged after anchor creation; verify
  passes; no `S1.json`/`S2.plist`/`S3.json`/`S4.json` worktree files created.
- Same-second idempotency (current code): identical SHA on repeat, verify true;
  distinct artifacts/parent distinct; duplicate anchor creation is not refused.

---

## 3. Required scenario mapping

| Required scenario | Test(s) | Coverage detail |
|---|---|---|
| (i) Missing Git identity yields a CLOSED documented failure, no host/user leak | **T4** (+ T9 decision note) | Current code already fails closed (`EVIDENCE_REFERENCE_UNRESOLVED`, generic reason, stderr not surfaced; no home/user/home markers) but **fails the stage** because the product cannot create the anchor at all. Rev18 N3's documented code is `PREBUILD_ANCHOR_NOT_FROZEN`; current code emits `EVIDENCE_REFERENCE_UNRESOLVED` — **separate finding/decision** (T9). No host value appears in the raised exception (MEASURED). |
| (ii) Divergent host/repo identity → identical S7 SHA after fix | **T2** (two repos, identical controlled parent) and T1 (identity content) | Current SHAs differ; simulated fix equal (MEASURED). |
| (iii) Same-second commit creation → identical SHA for identical inputs; distinct for different inputs; no contract depends on anchor uniqueness | **T8** | Same-second identical creation returns same SHA and both verify; different artifacts/parent differ; duplicate creation is accepted; s8's lineage distinctness comes from unique base commit messages, not anchor uniqueness (code read + MEASURED). |
| (iv) Scrubbed environment cannot change commit ident; no `.git/config` writes | **T1**, **T3**, **T5**, **T6** | Repo-local `i18n.commitEncoding` (T3), repo-local user values (T1/T5) and global/system config (already `GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=/dev/null`) cannot change ident; product never writes `.git/config` (T6). Host-global config source is not reachable through the leaf by construction. |
| (v) Source/evidence preservation | **T6**, **T7**, plus T8's verify assertions | Exact 4-path set and anchored bytes unchanged (P18a); `verify_s7_anchor` still passes; no historical artifact/ref/HEAD rewritten; `git status` unchanged; repo object/ref writes limited to new Git objects (no ref updates). Object-db scan in sibling probe found 0 real S7 anchor commits and 0 persisted anchor commit SHAs in tests/docs, so no historical artifact contains an anchor SHA that could be rewritten (MEASURED, cross-checked). |

---

## 4. Fixture design detail

Reuse the s8 lineage builder pattern (`tests/gate0/unit/test_evidence_s8.py:145-195`):

- `_repo(tmp_path, name, user=(name,email), message="base controlled")`: `git init`,
  set repo-local `user.name/email` (mirrors `test_evidence_s8.py:160-163`), branch
  `main`, write `controller.json`, commit with a fixture-controlled env that carries
  identity **and** fixed `GIT_AUTHOR_DATE`/`GIT_COMMITTER_DATE` (`1700000000 +0000`).
  Fixed dates are fixture setup only and exist so two repos can produce the **same
  parent commit** for T2; they are never injected into the product.
- `_artifacts(marker=b"{}")`: four `FrozenArtifact`s with exact roles/paths
  `S1/S1.json`, `S2/S2.plist`, `S3/S3.json`, `S4/S4.json` and correct SHA/octets
  (`_validate_artifacts` at `macos_stage_b_evidence_anchor.py:29-36` rejects anything else).
- `_patch_root(monkeypatch, root)`: monkeypatch **only**
  `git_mod._discover_repository_root_from_module_location` with a zero-arg lambda,
  matching `test_evidence_s8.py:202-203` and `test_evidence_boundary.py:92`. Never patch
  `_git_input` itself (that would hide the behavior under test).
- New helpers to add:
  - `_run(root, *args, env=_SETUP_ENV)` — bounded setup-only git helper.
  - `_commit_text(root, sha)` — `git cat-file -p <commit>` text.
  - `_ident_lines(text)` — returns the `author …`/`committer …` lines.
  - `_epoch(text)` — parses the epoch from the author line (used only by the harness).
  - `_same_second_pair(create)` — waits until wall-clock fraction `<= 0.10`, calls
    `create()` (which returns two `(root, sha)` pairs) and retries up to 20 times until
    both anchors share one commit epoch; otherwise `pytest.fail` with an explicit
    message. This is test infrastructure for timestamp-insensitive product behaviour;
    cross-second SHA variance is allowed by the contract (timestamps are host
    wall-clock and not evidence).
  - `_blob_bytes(root, sha, path)` — raw `git cat-file blob <sha>:<path>` bytes for P18a.
  - `_HOST_MARKERS = (str(Path.home()), getpass.getuser(), os.uname().nodename, "Yusuf", "yusuf@")`
    — sanitization constant; the last two entries come from the host identity observed
    in the PR #194 evidence (`…MacBook-Pro.local` / `Yusuf`). Assert no marker appears
    in the commit object or error text.
- Fixed identity: tests assert the literals above directly and do **not** import a
  private product constant (avoids a tautological test: the test then fails if the fix
  renames or changes the identity, forcing an explicit plan update). A private
  constant in `_git_input` is still recommended for single-source clarity.
- No `GIT_AUTHOR_DATE`/`GIT_COMMITTER_DATE` may be added to the product env: timestamps
  stay host wall-clock by design, and the product's scrubbed env deliberately omits
  them.
- Test file naming keeps the V7 anchor ID prefixes untouched (`test_s7_*`,
  `test_anchored_*`, `test_anchor_mutations_fail`); new IDs use a distinct
  `test_anchor_*_portability`-style prefix where practical to keep the inventory
  delta obvious.

---

## 5. RED/GREEN command lines and measured results

From the worktree root
`/Users/yusuf/Repos/video-intelligence-pipeline/.git-anchor-worktrees/design`:

```bash
PYTHONPATH=.:src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python \
  -m pytest -q tests/gate0/unit/test_evidence_anchor.py
```

(The V7 form is `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_anchor.py -q`,
plan `:25158`/`:25168`.)

MEASURED on base `078fd6f4b` (test bodies executed from a throwaway copy; the file does
not exist in the worktree yet, as intended):

- Result: **6 failed, 3 passed in 7.41s**.
- Failed (RED): T1 (`lines[0].startswith("author Gate 0 S7 anchor <anchor@gate0.invalid> ")`
  is false for `author identity-a <identity-a@example.invalid> …`), T2 (SHA inequality),
  T3 (SHA inequality + `encoding ISO-8859-1` header), T4 (`EvidenceDagError:
  EVIDENCE_REFERENCE_UNRESOLVED:Git anchor operation failed`), T5 (repo-local identity),
  T9 (`EVIDENCE_REFERENCE_UNRESOLVED` vs `PREBUILD_ANCHOR_NOT_FROZEN`).
- Passed (locks): T6 repository-state preservation, T7 byte-exact/P18a, T8
  same-second idempotency/distinctness.

Simulated GREEN, minimal fix applied to a throwaway copy of `src/gate0` (same test
bodies, `PYTHONPATH=/tmp/fixed-src`):

- Portability-only fix (fixed env identity + `-c i18n.commitEncoding=UTF-8`):
  **8 passed, 1 failed in 6.38s** — the only failure is T9 (separate N3 mapping
  decision, not part of the portability fix).
- Portability fix + `_FAILURE = EvidenceFailureCode.PREBUILD_ANCHOR_NOT_FROZEN`:
  **9 passed in 6.63s**.

Broad-suite expectation:

- Baseline on base bytes (MEASURED this run): `pytest -q tests/gate0/unit/test_evidence_s8.py
  tests/gate0/unit/test_evidence_boundary.py` → **151 passed in 102.73s**.
- With the simulated fixed module (portability fix + N3 mapping, `/tmp/fixed-src`,
  cwd the worktree), the same suites plus `tests/gate0/unit/test_evidence_seal.py`:
  **158 passed in 93.01s** (measured; seal file contributes 7 of the 158). This is
  consistent with those tests comparing recorded anchors and re-verifying blobs
  rather than pinning commit SHAs; the s8 lineage build (repo-local identity +
  unique base messages) remains valid after the fix.
- Full `tests/gate0` suite: PREDICTED unchanged; not executed here (runtime and
  scope). The fix is confined to one private env dict and one argv prefix.

---

## 6. Risks, flags and open decisions

1. **New test path vs the closed V7 node inventory (contract flag).** The *path*
   `tests/gate0/unit/test_evidence_anchor.py` is approved (V7 Task 7 / §11), but V7 also
   publishes a closed expected-new-test-node inventory
   (`G0_REV18_V7_EXPECTED_NEW_TEST_NODE_IDS_V1`, plan `:7425-7930`). New T1–T9 node IDs
   are not in it. The successor plan must either (a) name the new node IDs and update
   the inventory/schema, or (b) explicitly record a bounded delta. No current test
   mechanically enforces the V7 inventory (PREDICTED; plan-owned JSON is not imported
   by tests), so this is contract/documentation debt rather than a runtime failure.
   If the successor plan forbids new node IDs outright, this is a **blocker** for file
   placement: the only in-plan fallback is an explicit plan amendment, not a silent
   extension of the Task-10 N5 file.
2. **Fixed identity literal could become silently contractual.** Mitigation: successor
   plan names the identity values as normative; tests assert literals; a change then
   fails visibly and must update plan + tests together. `.invalid` keeps the email
   non-deliverable and non-personal.
3. **Same-second collision flake.** T2/T3/T8 only need *equality within one second*;
   the helper aligns to the start of a second and retries up to 20 times, with an
   explicit failure message. Measured attempt 1 in all probe runs, but on a loaded CI
   host a rare retry is expected. T1 is timestamp-free and must be the primary RED
   signal exactly so the suite is not fully dependent on wall-clock timing.
4. **`-c` placement.** `-c i18n.commitEncoding=UTF-8` must precede the `commit-tree`
   subcommand; `_git_input`'s argv validation (`:40-43`) accepts option strings
   (rejects only non-`str`, empty, or NUL-containing argv), MEASURED in the simulated
   fix. If a future validator forbids leading `-`, the fix must instead set
   `GIT_CONFIG_*` or `-c` via a different leaf; tests assert only observable behaviour.
5. **Failure-code mapping side effects (separate decision).** Changing `_FAILURE` to
   `PREBUILD_ANCHOR_NOT_FROZEN` changes the code for every anchor-writer failure
   (including malformed parent/artifacts), not just identity failures. No current test
   pins `EVIDENCE_REFERENCE_UNRESOLVED` for anchor creation (grep: only the enum entry
   in `evidence_dag_interface_manifest.py:36`; no assertion usage), so the broad suite
   is expected to stay green; the semantic change must still be recorded against
   Rev18 N3/N7. Keep this out of the minimal portability fix.
6. **Seal/N4B interaction.** `macos_stage_b_evidence_seal.py:32` delegates to
   `anchor_mod._git_input`, and the N4B seal commit (`:107`) will therefore also get
   the fixed identity and encoding. That is the desired portability property, but the
   successor plan should state it explicitly; existing tests compare recorded anchors
   and are not expected to pin SHAs (PREDICTED, covered by the broad simulated run).
7. **Interaction with existing evidence tests.** s8/boundary fixtures set repo-local
   identity; after the fix that config becomes unnecessary but harmless. The PR #194
   suite green state came from repo-local identity in fixtures; the product bug was
   never exercised there. T4 closes that gap and is the Linux-CI-relevant RED
   (Linux empty gecos makes missing identity fail without `useConfigOnly`; on macOS
   `user.useConfigOnly=true` reproduces the same closed failure, MEASURED).
8. **Identity leakage scope.** The test asserts no host/user/home marker in commit
   text and error text; product error reasons are generic (`"Git anchor operation
   failed"`) and stderr is not surfaced, so current failure already does not leak
   (MEASURED). Keep this assertion in T4 under either option.
9. **Runtime / side effects.** Proposed suite ran in ~7s; temp repos only; no network;
   no writes outside `tmp_path`; product writes only Git objects in the temp repo.

---

## 7. PREDICTED vs MEASURED ledger

MEASURED (this run, base `078fd6f4b` unless stated):

- RED aggregate: 6 failed / 3 passed in 7.41s for the nine proposed tests (throwaway
  copies at `/tmp/proposed-tests/test_evidence_anchor.py`).
- GREEN simulated aggregate: 8 passed / 1 failed (portability-only fix) in 6.38s;
  9 passed (portability + N3 mapping) in 6.63s.
- All probe values quoted in §2 (identity-dependent SHA pairs, encoding-dependent SHA
  pair, missing-identity error/stderr, preservation booleans, same-second idempotency,
  hostile process-env result, simulated-fix equal SHA).
- Baseline suite: 151 passed in 102.73s (`test_evidence_s8.py` + `test_evidence_boundary.py`).
- V7/Rev18 line anchors and file absence at base; s8/boundary fixture structure and
  line numbers; manifest absence of `_git_input` (manifest rows at
  `evidence_dag_interface_manifest.py:3478,3495,3512,3529`).
- Independent cross-check: sibling probe log
  `docs/agent-runs/run-20261025-g0-1-4-git-anchor-portability/evidence/probe-raw/probe-run.log`
  (controlled fixed timestamps show identity-dependent SHA; encoding length 240→260;
  no-repo-identity auto-detection succeeds on macOS; 2-second wall-clock delta changes
  SHA; object-db scan finds no real S7 anchors and no persisted anchor SHAs).
- Simulated broad fixed run (s8 + boundary + seal under `/tmp/fixed-src`, portability
  fix + N3 mapping): **158 passed in 93.01s** (MEASURED).

PREDICTED (not executed here):

- Full `tests/gate0` and repository-wide suites remain green after the minimal fix.
- No current test mechanically enforces the V7 expected-node inventory.
- Changes to `_FAILURE`/seal identity map cleanly onto existing tests (no pinned
  failure codes or commit SHAs); broad fixed run above is the supporting evidence.
- The successor plan's exact acceptance text and node-inventory amendment format.
