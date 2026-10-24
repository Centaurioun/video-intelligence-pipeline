# ROOT-H SOURCE-MUTATION-AUTH — Independent Probe Report

**Target:** PR #131, branch `pr131` = `9715d57fc898ef5ad35c17d2f14e99904c5b8be4`
("feat(root-h): publish fail-closed v2 canonical snapshots")
**Clone:** `/tmp/rooth-verify` (isolated scratch clone; host repo untouched)
**Python/pytest:** `/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/rooth-env/bin/python` (pytest 9.1.1)
**Date of measurement:** 2026-10-24

## STEP 0 — measured baseline

```
cd /tmp/rooth-verify
/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/rooth-env/bin/python \
  -m pytest tests/scripts/test_verify_workspace_source_authorization.py -q
```
Result: **`141 passed in 159.53s (0:02:39)`, exit code 0**.

Note: PR #131 is the *only* candidate whose own real-corpus verification tests exist
at all; the suite passes, but the suite encodes several of the fail-open behaviors
measured below as intended (e.g. `test_mutation_v2_pinned_canonical_observation_ignores_later_source_ref_move`).

## METHOD

Probes are standalone scripts reusing the PR #131 test module's fixture helpers
(`make_repo`, `track`, `build_authority`, `mutation_fixture`, `_mutation_v2_fixture`,
`run_script`, `classes`, `mutation_path_lines`) via `importlib`, so the authority
corpus is constructed exactly the way the PR's own tests construct it:

- `/tmp/rooth-verify/probe_pr131.py` → `/tmp/rooth-verify/probe_pr131.out`
- `/tmp/rooth-verify/probe_skip_candidates.py` → cross-candidate A1/A2
- `/tmp/rooth-cross/cross_check.py` → `/tmp/rooth-cross/cross.out` (real corpus, pr130/131/132)

**Measurement caveat (important):** synthetic fixtures always end with `rc=1` because
unrelated frozen-file checks fail (`FAIL  missing: README.md`, `FAIL  local branch is
not main`, `FAIL  authoritative v1.0 report hash mismatch`, …). The decisive signal is
the **SOURCE-MUTATION-AUTH block** and its per-path lines, not the process exit code.
For the real-corpus runs (CANDIDATE CROSS-CHECKS) a grant exists, so rc can also be
compared across candidates.

Skip-worktree / assume-unchanged index flags were confirmed with
`git ls-files -v` (`S` = skip-worktree, `h` = assume-unchanged).

## PROBE RESULTS (pr131)

| ID | Expectation under fail-closed design | Measured result (pr131) | Decisive output / exit | Verdict |
|---|---|---|---|---|
| **A1** skip-worktree | Edited tracked `src/*.py` must still be inventoried → DENY | Edit hidden from all 5 inventory git commands | `SOURCE-MUTATION-AUTH changed-path-count=0` + `unauthorized-change-count=0` + `status=PASS`; `ls-files -v` = `S src/gate0/example.py`; rc=1 (unrelated) | **DEFECT_PRESENT** |
| **A1 control** | DENY without the bit | Detected | `SOURCE-MUTATION-AUTH path="src/gate0/example.py" status=AUTHORIZED_CURRENT` … `status=PASS` when authorized; with unauthorized origin: `status=UNAUTHORIZED` … `status=FAIL` | CORRECT (baseline) |
| **A2** assume-unchanged | Same as A1 → DENY | Edit hidden identically | `changed-path-count=0` + `status=PASS`; `ls-files -v` = `h src/gate0/example.py` | **DEFECT_PRESENT** |
| **A5/A24** v2 `source_ref: refs/remotes/origin/main` repointed (same tree) | Either re-resolve + detect drift, or bind immutably | Trusts pinned observation; never re-resolves | `SOURCE-MUTATION-AUTH status=PASS`, `mutation-base-sha=<pinned base>` after `refs/remotes/origin/main` moved to `commit-tree <tree> -p <base>` | CORRECT-by-design (pin is digest-bound) |
| **A5/A24** v2 repointed to DIFFERENT tree | Detect drift | Identical PASS, pin never consulted | `status=PASS`; declared `source_ref` not cross-checked against actual ref | **DEFECT_PRESENT** (weak) |
| **A5** v1 packet `source_ref` ref moved / ref deleted | Re-resolve or fail-closed | v1 ignores ref state entirely, uses `selection.commit_sha`+`tree_sha` | `status=PASS` with ref moved to HEAD and with `refs/remotes/origin/main` deleted | CORRECT for base binding; declared-ref assertion is decorative (residual) |
| **A5/A24** canonical-main (no root) committed src mutation, then `refs/remotes/origin/main` → mutated HEAD | Detect; mutable local ref must not erase history | Mutation disappears | `SOURCE-MUTATION-AUTH status=PASS`, `changed-path-count=0`, `unauthorized-change-count=0`, `write-authority=NONE_NO_MUTATIONS_OBSERVED`, `read-only-comparison-base-sha=<mutated HEAD>` | **DEFECT_PRESENT** |
| **A5/A24** canonical-main worktree (uncommitted) mutation, ref untouched | DENY | Detected | `SOURCE-MUTATION-AUTH path="src/gate0/a.py" status=UNAUTHORIZED` … `status=FAIL`; stderr `FAIL  source mutation authorization: source mutations exist without an exact current root` | CORRECT |
| **A5/A24** canonical-main comparison ref deleted | Fail closed | Denied | `SOURCE-MUTATION-AUTH reason="canonical-main comparison base is unavailable"`, `status=FAIL`, rc=1 | CORRECT |
| **A13** merge-conflict markers in authorized `src` file | DENY (unresolved conflict is not a shippable state) | Authorized blindly; no content validation anywhere | `SOURCE-MUTATION-AUTH path="src/gate0/example.py" status=AUTHORIZED_CURRENT` … `unauthorized-change-count=0` + `status=PASS`; `SOURCE-AUTH … class=AUTHORIZED_HISTORICAL` | **DEFECT_PRESENT** |
| **A15** authorized `src` path replaced by symlink → `/etc/hosts` (worktree) | DENY (target outside repo ≠ authorized blob) | Passes; inventory has no type/content check | `status=AUTHORIZED_CURRENT`, `changed-path-count=1`, `unauthorized-change-count=0`, `status=PASS`; `readlink` = `/etc/hosts` | **DEFECT_PRESENT** |
| **A15b** same symlink committed | DENY | Same PASS; commit diff is not inspected for type change | `status=AUTHORIZED_CURRENT` … `status=PASS` | **DEFECT_PRESENT** |
| **A11** ignored `.pyc` inside `src/` with recursive grant | DENY | Mutation gate admits it; separate source-presence check denies overall | mutation `path="src/gate0/ignored.pyc" status=AUTHORIZED_CURRENT`, `status=PASS`; `SOURCE-AUTH path='src/gate0/ignored.pyc' class=UNAUTHORIZED`; rc=1; matches test at `tests/scripts/test_verify_workspace_source_authorization.py:2901-2913` | CORRECT overall (designed); mutation gate itself is over-permissive |
| **A11b** ignored `.pyc` with exact-domain grant | DENY | Denied | mutation `status=UNAUTHORIZED`, `unauthorized-change-count=1`, `status=FAIL` | CORRECT |
| **A12** ignored `.DS_Store` / `docs/x.pyc` outside `src/` | Out of scope → PASS count 0 | PASS count 0 | `changed-path-count=0`, `status=PASS` | CORRECT (by scope) |
| **A7** v1 recursive grant `src/gate0/**`, untracked `src/gate0/new.py` | Recursive grant admitted (explicit authority) | Admitted | mutation `path="src/gate0/new.py" status=AUTHORIZED_CURRENT`, `status=PASS`; source-presence denies overall | CORRECT-by-design (v1 recursion is documented) |
| **A7b** same grant, `src/other/x.py` | Adjacent prefix must not be covered | Denied | `path="src/other/x.py" status=UNAUTHORIZED`, `unauthorized=1`, `status=FAIL` | CORRECT |
| **A7c/A7d** v2 packet wildcard `src/gate0/**` / `src/**` | DENY | Denied | `SOURCE-MUTATION-AUTH status=FAIL`, `unauthorized-change-count=UNKNOWN`, `reason="v2 task write paths contains a non-canonical or wildcard path"` | CORRECT |
| **A8** `git mv src/<unauthorized>.py docs/moved.py` | Rename is a source mutation → DENY | Detected | `source path` line `path="src/gate0/victim.py" status=UNAUTHORIZED`, `unauthorized-change-count=1`, `status=FAIL` (both with/without `-M`; diff `D src/gate0/victim.py`) | CORRECT |
| **A8b** `git mv src/gate0/example.py docs/moved.py` (authorized origin) | DENY or flag escaped destination | PASS; destination appears in **no** verifier line | mutation `status=AUTHORIZED_CURRENT` … `status=PASS`; full `git -M` evidence `R100 src/gate0/example.py docs/moved.py` is never surfaced | **DEFECT_PRESENT** (scope gap: destination outside `src/` invisible) |

### Key exact evidence lines (pr131)

A1 (skip-worktree):
```
SOURCE-MUTATION-AUTH changed-path-count=0
SOURCE-MUTATION-AUTH unauthorized-change-count=0
SOURCE-MUTATION-AUTH status=PASS
```
A13:
```
SOURCE-MUTATION-AUTH path="src/gate0/example.py" status=AUTHORIZED_CURRENT
SOURCE-MUTATION-AUTH status=PASS
```
A15:
```
SOURCE-MUTATION-AUTH path="src/gate0/example.py" status=AUTHORIZED_CURRENT
SOURCE-MUTATION-AUTH status=PASS
```
A8b:
```
SOURCE-MUTATION-AUTH path="src/gate0/example.py" status=AUTHORIZED_CURRENT
SOURCE-MUTATION-AUTH status=PASS
```
Canonical-main ref-repoint bypass (real corpus, see CANDIDATE CROSS-CHECKS R-B2):
```
SOURCE-MUTATION-AUTH status=PASS
SOURCE-MUTATION-AUTH changed-path-count=0
SOURCE-MUTATION-AUTH unauthorized-change-count=0
SOURCE-MUTATION-AUTH write-authority=NONE_NO_MUTATIONS_OBSERVED
```

## CANDIDATE CROSS-CHECKS (pr130 / pr131 / pr132 against the real frozen corpus)

Setup: real authority corpus at canonical bootstrap
`621385b48d55e3dde9e5d823d7fdb07afffdd8c1` (+ real `.orchestration` tree); shared clone
`refs/remotes/origin/main` = real `17edacbe64983ae284f09a8386377200bf538ec3`
(= root-h mutation base). Candidate tips all based on 17edacb, none carries
`.orchestration` in its tree. A local branch alias
`refs/heads/execution/execution-portfolio-20260924-v1/bootstrap` @ 621385b was created
inside `/tmp/rooth-cross` because all three scripts resolve `CANONICAL_REF` with plain
`git rev-parse`, which does not find the remote-tracking ref. Fake `gh` shim supplies
`isPrivate:true`. Harness: `/tmp/rooth-cross/cross_check.py` → `/tmp/rooth-cross/cross.out`.
Slot: `root-h-mutation-admission-20261023` / `execution/root-h-mutation-admission-20261023-v1`.

| Scenario | pr130 `a7f72367` | pr131 `9715d57fc` | pr132 `0edb12ad` |
|---|---|---|---|
| R-A clean, no root | rc=1, **0 per-path lines**; `SOURCE-MUTATION-AUTH reason="source authorization context unavailable: current-write transfer predecessor domain is malformed"` | PASS, count=0 | PASS, count=0 |
| R-B committed unauthorized `src/gate0/_probe_unauthorized.py`, no root | rc=1, same load abort, 0 per-path lines | `path="…" status=UNAUTHORIZED`, unauthorized=1, `status=FAIL` | same FAIL |
| R-B2 R-B + `update-ref refs/remotes/origin/main HEAD` | rc=1, same load abort | **PASS, count=0** — mutable-ref bypass | **PASS, count=0** — same bypass |
| R-C granted real slot branch, clean | rc=1, same load abort | PASS, `mutation-base-sha=17edacb` | PASS, `mutation-base-sha=17edacb` |
| R-D granted real slot, committed unauthorized src file | rc=1, same load abort | unauthorized=1, `status=FAIL` | unauthorized=1, `status=FAIL`, then `reason="source paths exceed exact task ownership"` |

**#130 decisive finding.** The failure is global, not slot-specific: the real amendment
chain contains 19 normalization amendments, 11 of which embed `current_write_transfer`;
10 predecessor domain sets are parser-compatible, but amendment `idx=17`
(`current-write-transfer-root-o-test-path-to-v2-20261023-v1`, predecessor
`root-o-source-auth-contract-ordinal-remediation`) carries exact
`.orchestration/software-architecture-completion-20260925-v1/goals/root-o-source-auth-contract-ordinal-remediation/...`
domains. pr130's `_validated_transfer_domains` funnels the whole list through the
source-domain parser, which rejects any `.orchestration/` path, raising
`current write domain is malformed` → wrapped as
`current-write transfer predecessor domain is malformed`.
`validated_current_write_transfers` runs before any path evaluation, so **every** pr130
run against the real corpus aborts with zero `SOURCE-MUTATION-AUTH path=` lines —
R1's "exits 1 before evaluating any path" is confirmed. The "rejects 15/42 real slots"
figure is directionally right about corpus incompatibility but understates it: the gate
cannot evaluate *any* slot until the transfer chain is fixed. Independently, 17/44 real
slot `exclusive_write_paths_or_domains` sets are rejected by the same source parser
(trailing slashes, `config/...`, `experiments/...`, `... if justified`, exact
`.orchestration/...`, empty lists), so even a fixed transfer parser leaves only
~27/44 slots usable by pr131's v1 mutation path.

**#132 decisive findings.** R-C and R-D behave exactly like pr131 on the real corpus;
R-D denies with `source paths exceed exact task ownership` (R1 claim confirmed). The
strict-JSON story is **not on the admission path**: `scripts/verify-workspace.sh` at
pr132 defines `def load_json(text, what): return json.loads(text)` (lines 331-334) and
uses it for every authority artefact (manifest 342, record 354, amendments 413, cited
blob 558, packet 653, process index 745, authorization ref 763, v2 schema 1071, v1
schema 1265, acceptance 1461, observation 1610, issuer 1666); the only `strict` tokens
are "strictly increasing ordinals" (line 406) and `raw.decode("utf-8","strict")`
(line 1230). The strict/dedup JSON helper lives only in pr132's auxiliary
`scripts/root_h_owner_witness.py`, which the verifier never imports.

**Skip-worktree detection per candidate (cross-check #3).** Source grep for
`ls-files -v | skip-worktree | assume-unchanged`:
- pr130: **absent** — only `ls-files --cached/--others/--ignored` usages (lines 573/575, 1233-1234).
- pr131: **absent** — only lines 576/578, 1833-1834.
- pr132: **absent** — only lines 573/575, 1246-1247.
Empirically confirmed on all three candidates with the same fixture (edit tracked
authorized `src` file, set flag, run gate):

| Candidate | A1 skip-worktree | A2 assume-unchanged |
|---|---|---|
| pr130 | `changed-path-count=0` … `status=PASS` (`S`) | `changed-path-count=0` … `status=PASS` (`h`) |
| pr131 | `changed-path-count=0` … `status=PASS` (`S`) | `changed-path-count=0` … `status=PASS` (`h`) |
| pr132 | `changed-path-count=0` … `status=PASS` (`S`) | `changed-path-count=0` … `status=PASS` (`h`) |

So the A1/A2 blind spot is **common to all three candidates**, not just #130.

## SUMMARY

- **pr131**: source-mutation inventory is sound for ordinary committed/staged/worktree/untracked/ignored-src mutations and for exact/recursive domain parsing, but it is **content-blind and index-flag-blind**: skip-worktree, assume-unchanged, symlink retargeting, and merge-conflict content all PASS. The canonical-main (no-root) path's comparison base is a **mutable local ref**, so a committed unauthorized source mutation can be erased by `git update-ref refs/remotes/origin/main HEAD`. Renames out of `src/` escape destination reporting. v2 wildcard rejection and v2 observation pinning work as designed; v1 recursion is documented.
- **pr130**: cannot evaluate the real corpus at all (global load abort on transfer predecessor domain parsing; 0 per-path lines) — correctness on the real corpus is unmeasurable because the gate never reaches source evaluation.
- **pr132**: same real-corpus behavior as pr131 (granted PASS / unauthorized DENY, including `source paths exceed exact task ownership`); its strict-JSON helper is **not** on the verifier admission path; same A1/A2 index-flag blind spot.
