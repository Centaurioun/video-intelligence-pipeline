# Run ledger — Gate-0 Recovery Evidence-DAG **implementation plan** (writing-plans turn)

**Run:** `run-20260920-gate0-recovery-evidence-dag-implementation-plan`
**Turn type:** SUPERPOWERS `writing-plans` for the owner-approved, certified revision-7 Evidence-DAG spec.
**PLANNING ONLY.** No implementation, no runtime code edit, no test edit, no build, no sign, no probe, no
Generation-B execution, no provider/network activity beyond repository origin sync, no dependency install,
no Gate promotion.
**Owner:** main agent (DeepSeek Harness, `deepseek-flash` / reasoning `high`), sole canonical integrator and
sole plan author.

---

## 1. Classification

The owner reviewed and approved the actual certified Revision-7 artifact. This turn converts that approved
design into ONE implementation plan, freezes it exactly once, and runs one clean three-lane plan review.

| Item | Value |
|---|---|
| Certified spec subject | `9c9d1f7e63b7015cf628aadfd493210a430c02f7` |
| Certified spec blob | `c2011ad8874a24d8d3459e20cf6d89d53472ccc1` |
| Owner spec review | APPROVED |
| Plan output | `docs/superpowers/plans/2026-09-20-gate0-recovery-evidence-dag-implementation-plan.md` |
| Scope decision | ONE plan; `SUBPROJECT_DECOMPOSITION_REQUIRED = NO` |

The plan is a **candidate implementation authority only after owner review**. It authorizes nothing by
itself.

---

## 2. Start-of-turn synchronization and subject identity

`git fetch --prune origin` was run first. Working tree carried only the pre-existing untracked state
(`.agents/`, `.stage-b-build/`, `docs/gate0/runs/`, `macos/stage_b/.build/`) — preserved, never staged,
deleted or widened.

| Item | Expected | Observed | Result |
|---|---|---|---|
| `origin/controller/gate0/portfolio-v1` | `8a5e4fd91d85b19218687c425a6a579cacb72a9d` | `8a5e4fd91d85b19218687c425a6a579cacb72a9d` | **MATCH** |
| `origin/main` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | **MATCH** |
| local `HEAD` / local `main` | controller / main | controller `8a5e4fd9…`, main `e551bec3…` | **MATCH** |

The controller did **not** move, so `GATE0_EVIDENCE_DAG_PLAN_BLOCKED_BASE_MOVED` does not apply.

**Certified spec identity, re-derived independently at the subject commit:**

```
commit   9c9d1f7e63b7015cf628aadfd493210a430c02f7   (type: commit)
blob     c2011ad8874a24d8d3459e20cf6d89d53472ccc1
sha256   c74615e36ab334f4e17e014336211a98e2c8eb09e45dd4215688324f04aafc1b
lines    1494
at HEAD  c2011ad8874a24d8d3459e20cf6d89d53472ccc1   (identical)
```

**Revision-7 certification re-verified:** its closeout records
`PRIMARY_DISPOSITION = GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_CERTIFIED` with all four certifier lanes
`CV7_1_CERTIFIED` / `CV7_2_CERTIFIED` / `CV7_3_CERTIFIED` / `CV7_4_CERTIFIED` and
`PARENT_INDEPENDENT_CHECK = PASS` against the same freeze commit.

**Authorities byte-unchanged at the base:** design ruling
`8259d48aac1bac40878a5288fc70e95f353431ac`; `CANONICAL_CONTRACTS.md`
`c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`; C² rev-6
`f0d070f6e34ca107c03c8cfd35b79b246110f4a0`; revision-9 plan
`f6b89017f61ffc5dce4e6b1f2fe9929b268b353f`; historical recovery design
`1454b4649872905ef49d12191ddfaf6e96d0481d`.

---

## 3. Reading and code inspection performed by the parent

Read in full or by exhaustive section inspection: the certified revision-7 spec, the revision-7 ledger and
certification closeout plus all four `CV7` memos, the durable design ruling, `COORDINATOR_STATE.md`,
`CANONICAL_CONTRACTS.md`, the C² rev-6 sections the certified spec cites, and the frozen revision-9 plan's
task list, coverage matrix and self-review.

Current implementation bytes inspected by the parent (not inferred from the old plan):

```
scripts/stage-b-build-app.sh              (23 lines, read in full)
scripts/stage-b-render-entitlements.py    (27 lines, read in full)
scripts/stage-b-signed-controller.py      (688 lines; CLI surface, module outline, path/digest seams)
scripts/verify-stage-b-sandbox.py         (557 lines; CLI surface, module outline, v3 stub at :447-454)
scripts/target-safety-validate.py         (outline; C07 inventory default at :122-126)
src/gate0/feasibility/macos_stage_b_v3_schema.py      (closed vocabularies, required-field closures)
src/gate0/feasibility/macos_stage_b_v3_predicates.py  (Result convention, predicate signatures)
src/gate0/feasibility/macos_stage_b_verdict.py        (v3 dispatcher/terminal-sweep outline)
src/gate0/feasibility/macos_stage_b_contract.py       (schema-version + allowlist constants)
src/gate0/feasibility/macos_stage_b_target_safety.py  (derive_target_safety_state signature)
src/gate0/canonical_json.py, src/gate0/identity.py    (canonical_bytes / digest_bytes helpers)
tests/gate0/conftest.py                   (1008 lines; fixture inventory, signed-app deselection hook)
tests/gate0/unit/test_stage_b_entitlements.py, test_macos_stage_b_v3_predicate_worker.py
                                          (test conventions + the script-import pattern)
macos/stage_b/Sources/StageBSandboxRunner/RunnerConfig.swift (closed 16-key struct)
```

Measured facts that shaped the plan: no `O_EXCL` anywhere in the tree; no `git cat-file`/tree/blob
resolution; no Mach-O/`CodeDirectory`/superblob parser; `--app` is a required caller argument on the
controller while the verifier has no bundle argument; the v3 predicate engine is implemented and
unit-tested but **unwired** (`verify-stage-b-sandbox.py:447-454` returns
`V3_CERTIFICATION_WALK_NOT_YET_WIRED`); `stage-b-build-app.sh:11` re-runs discovery inline and `:23` echoes
the producer path; `scripts/` and `docs/gates/gate0/rulings/` are byte-identical across `7a1f75d9…`,
`c25be902…` and `a7cbe6ab…`.

**Baseline regression measured at the base commit** (fast, deterministic, no build/sign/probe):

```
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q
→ 1028 passed, 2 deselected in ~5.3s
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 --collect-only -q
→ 1028/1030 tests collected (2 deselected)
```

`$GATE0_PY` resolves to the repository's pinned CPython 3.11.9 + pytest 8.3.3 environment
(`requirements/gate0.lock`); the worktree-local environment is gitignored, so the plan defines the variable
and requires a version precondition rather than inlining a concrete local path.

---

## 4. Pre-plan analysis lanes (four, same base, one wave)

All four lanes spawned in one wave from the same base `8a5e4fd9…`, each in its own out-of-tree git
worktree, `REVIEW_ONLY`, declared `deepseek-flash` / reasoning `high`, no nested delegation, one memo each.

| Lane | Scope | Memo commit | Memo blob (lane branch) | Verdict | Disposition |
|---|---|---|---|---|---|
| `PA-current-implementation-map` | current code path, ownership, subject channels, seams, git/parser surface | `65ebb245d47518bf3bc8ad5a35f9df41a795d696` | `22963baa68b94d6082eceaeb6b26853ad19ebc86` | `MAPPED` | **ACCEPTED** |
| `PB-spec-traceability` | spec requirement inventory, counts, expected owners | `83b287287ce0ab246888af71a4404a7b5878df6a` | `3bed7b9b0634811bcf8f49722bb4d0f149b7bc95` | `TRACED` | **ACCEPTED** |
| `PC-test-adversarial-map` | framework facts, fixture inventory, seams, attack classes | `aad1f8a4fe0ed85044ce18bd038ed33f260c3d98` | `a2c2ef7e63161668fe202a1c2a9a5b240ff6270c` | `MAPPED` | **ACCEPTED** |
| `PD-legacy-plan-delta` | rev-9 vs revision-7 reconciliation | `08fc848f8dfcc764e37a504bd89fa32a64d191b6` | `713156a9596a29064ad56244321f8195cb6fb8a3` | `NOT_RECONCILED` (rev-9 is not an implementation of rev-7) | **ACCEPTED** |

Memos preserved under `docs/agent-runs/<run>/lanes/`; the `PA` copy required local-user-path substitutions
and one pattern-literal de-inlining before commit (see §8). Lane-branch originals and pre-sanitization
copies remain in Git.

**Parent adjudication, by repository evidence (not by vote).**

* `PA`'s headline facts were independently re-derived by the parent (`--app` at
  `stage-b-signed-controller.py:544`; the v3 stub; the missing `O_EXCL`; no `cat-file`). Its claim that no
  interpreter/pytest was available **inside a lane** was superseded by the parent's own measurement of the
  pinned environment and the 1028-passed baseline.
* `PB`'s counts (12 nodes / 28 edges / 3 non-edges / 29 predicates over 31 ids / 29 codes / 21 checks / 21
  gate rows / 8 tables) were re-derived mechanically by the parent from the certified subject and match.
  Its `W1…W9` spec-silent list and its `T1/T4/T6` internal tensions were **classified, not repaired**: the
  spec is immutable, so the plan fixes the silent points as bounded implementation decisions D1–D9 and
  records the tensions as carry-forward observations.
* `PC`'s ten missing seams define the plan's fixture work; its zero-r7-exact-coverage finding justifies the
  adversarial suite (Task 17). Its `NOT_OBSERVED` limits are disclosed rather than resolved.
* `PD`'s classification (`KEEP 5 / ADAPT 7 / SUPERSEDE 2 / OUT_OF_SCOPE 6`) and its eight unsafe rev-9
  assumptions were adopted as the plan's reconciliation appendix, with the parent requiring the plan to be
  written against current bytes rather than rev-9 task bodies.

**Model policy.** All four lanes declared `deepseek-flash` / `high`. Three reported effective values
observed from their session metadata; `PA` reported `NOT_OBSERVED`. No lane self-escalated or spawned a
child, and no lane's finding was accepted on model grounds — each was checked against repository bytes.

---

## 5. Scope check and file-structure design

**Scope check: one plan.** Revision 7 is a single dependency chain (`authority → S1…S4 → S7 → N4a → S9 →
S8 → S11/S12/S10 → S13 → N8`) with one predicate/code bijection and one gate table; no unit produces
certifiable software alone. Multiple languages are not a decomposition signal.
`SUBPROJECT_DECOMPOSITION_REQUIRED = NO`.

**File map locked before task definition.** Fifteen new `src/gate0/feasibility/macos_stage_b_evidence_*.py`
modules (constants, git, macho, authority, snapshot, anchor, projection, seal, s8, references, retention,
results, package, gate, orchestrator), one new CLI (`scripts/stage-b-evidence-dag.py`), eighteen new test
files, and exactly three modified paths (`tests/gate0/conftest.py` additive fixtures, `scripts/stage-b-
build-app.sh` sealed-destination handoff, `.gitignore` scratch-root ignore). The 688-line
`stage-b-signed-controller.py` is deliberately **not** extended: the plan's orchestrator module keeps Git
object resolution, seal construction, predicate evaluation and package construction separate, as §11 of the
governing instruction requires.

---

## 6. One plan freeze

Created **once**, before the review wave.

```
PLAN_FREEZE_COMMIT   7e849a4f76060b05961c2b6041a267db6fb0f6bf
PLAN_BLOB            827ad4e19f56812562dc93376a36f33204800a8d
PLAN_SHA256          2cedb5833f6f957ac842a216b028d828227d5c5c0ac4ba97f59eb2dc5779a51d
PLAN_LINES           4763
FILES CHANGED        exactly 1 (the plan path)
TASKS                17
TRACEABILITY ROWS    65
```

**No character of the plan was changed after this commit.** Any material review finding means
`PLAN_NEEDS_WORK`; the plan is not silently patched.

---

## 7. Plan review wave and parent final plan check

Three fresh lanes spawn from exactly `7e849a4f…`, each in its own worktree, `REVIEW_ONLY`, declared
`deepseek-flash` / `high`, one memo, no nested delegation. Verdicts and memo commits are recorded in the
planning closeout (`docs/agent-runs/<run>/planning-closeout.md`), which is the owning record for the wave.
The parent independently verifies the frozen plan (identity, spec identity, task graph, traceability, exact
paths, interfaces, Review Focus, placeholders, safety boundary) before accepting any lane verdict.

## 8. Local-user-path hygiene record (spec §12.6 forward rule)

1. **Scan instrument.** A `grep -cE` over every new or modified tracked file of this turn, with the pattern
   list passed as **data**: the concrete macOS user-home prefix form, the generic root-level Linux home
   directory prefix form, the local-username token, and the Windows drive-letter form. The pattern literals
   are deliberately **not** inlined here — this record's own cells declare the scan domain.
2. **The plan itself has 0 hits**, verified before the freeze.
3. The four analysis memos carried **9 / 2 / 6 / 0** pre-sanitization hits (concrete home prefixes and one
   session-directory slug in lane tooling output). One residual pattern literal in the `PA` copy (the
   renderer's broad-root denylist) was de-inlined.
4. **Substitution applied once** to the memo copies (never to the plan): concrete home prefix →
   `<user-home>`, lane root → `<lane-root>`, repo root → `<repo-root>`, flattened session slug →
   `<repo-slug>`. Only path/pattern literals changed; no finding, measurement, verdict or quotation was
   altered.
5. **Post-substitution scan: 0 hits** in the plan and in all four memo copies. The three plan-review
   memo copies and the reconciliation memo copy required the same treatment.
6. **One pre-existing occurrence in a file this turn modifies — disclosed, not repaired.**
   `docs/gates/gate0/COORDINATOR_STATE.md` carries **one** pre-existing whole-file occurrence of the class
   in its `Worktree:` bullet at the top of the file, introduced by the original portfolio-v1 init commit and
   **not** by this turn. The reconciliation lane's insertions-only, history-preserving mandate forbids
   rewriting that line, and §12.6 itself directs that historical appearances be recorded as
   **`HISTORICAL_AUDIT_PRIVACY_RESIDUAL`** rather than repaired by history rewriting. It is therefore
   **disclosed here and left untouched**; the **inserted** region contains **0** hits and the surface carries
   no 64-hex digest.
7. **Preservation, not history rewriting.** Lane-branch memo blobs and pre-sanitization controller blobs
   remain in Git unchanged; nothing was amended, rebased, reset or force-pushed.
8. **No personal signing value, certificate common name, email address, personal name, or team-identifier
   string** appears in any file of this turn.

## 9. Child-lane closure record

Eight lane worktrees were used this turn (four analysis lanes, three plan-review lanes, one
state-reconciliation lane), each in its own out-of-tree worktree under
`<lane-root>/run-20260920-gate0-recovery-evidence-dag-implementation-plan/lanes/<lane_id>`.
Each lane is completed-inactive: its memo was verified at its lane-branch commit, copied to the controller
branch, dispositioned and (where needed) sanitized per §8. Worktrees are removed once evidence is durable;
lane branches are retained deliberately as the preserved originals of the memo bytes this run cites. No lane
spawned a child, and no lane wrote the plan, the certified spec, the design ruling or canonical `main`.

## 10. Post-verdict state reconciliation

The plan verdict is `PLAN_NEEDS_WORK`, so the only permitted state action is to record the actual plan
blocker status. The independent exclusive-ownership lane `S-PLAN-state-reconciliation` produced two commits
on its lane branch (`8df6bcf9cba7d1f4f32833267ed8a54c4063a457` for the state file and memo, then
`46d7a91cb1069f06488565e475ac7936142d148f` appending its own post-commit verification section),
cherry-picked onto the controller branch. Its write scope was exactly two paths and the state surface change
was **+198/−0** with the pre-existing prefix bytes hash-identical to the pre-edit blob (535 non-empty lines
before, 535 retained, 0 deleted or rewritten), no 64-hex digest, and the inserted region free of the
local-user-path class. It records: the certified spec identity and disposition; the plan freeze identity; the
plan verdict `PLAN_NEEDS_WORK` with all three lanes BLOCKED; `PLAN_READY_FOR_OWNER_REVIEW = NO`;
implementation/execution gates NO; and the unmoved invariants. The lane reported `EFFECTIVE_MODEL =
NOT_OBSERVED`; the parent **verified the effective values from supported runtime metadata** for that lane's
session (`deepseek-flash` / `reasoningEffort = high`, provider `deepseek-official`) and therefore accepted
the candidate. The parent's verification is a **review, not an independent certification**, so the surface
remains `NOT_CERTIFIED` as an attested state. Neither the plan nor the certified spec was touched.

## 10. Constraint compliance

```
CERTIFIED_SPEC_CHANGED        NO
DESIGN_RULING_CHANGED         NO
CANONICAL_CONTRACTS_CHANGED   NO
C2_SPEC_CHANGED               NO
REV9_PLAN_CHANGED             NO
RUNTIME_CODE_CHANGED          NO   (planning only)
TEST_CODE_CHANGED             NO   (planning only)
MACOS_SOURCE_CHANGED          NO
CANONICAL_MAIN_CHANGED        NO
BUILD_OR_SIGNING_PERFORMED    NO
LIVE_PROBE_EXECUTED           NO
GENERATION_B_EXECUTED         NO
NETWORK_PROVIDER_ACTIVITY     GIT_ORIGIN_SYNC_ONLY
MODEL_DOWNLOAD                NO
DEPENDENCY_INSTALL            NO
PROTECTED_MEDIA_TOUCHED       NO
WRITING_PLANS_INVOKED         YES  (this turn's authorized act)
EXECUTING_PLANS_INVOKED       NO
SUBAGENT_DRIVEN_DEVELOPMENT   NO
IMPLEMENTATION_AUTHORIZED     NO
```
