# Lane memo — `S-PLAN-state-reconciliation`

**Run:** `run-20260920-gate0-recovery-evidence-dag-implementation-plan`
**Lane:** `S-PLAN-state-reconciliation`
**Task:** append ONE forward-only, history-preserving entry to `docs/gates/gate0/COORDINATOR_STATE.md`
recording the independently re-verified state of the Gate-0 Recovery Evidence-DAG design line after the
**implementation-plan (`writing-plans`) turn**, which ended `PLAN_NEEDS_WORK`.
**Write mode:** `CANDIDATE_WRITE`, exclusive writable set of **exactly two paths**:
`docs/gates/gate0/COORDINATOR_STATE.md` and this memo. No other path touched. No push. No build, signing,
probe, network, model download or dependency install. No nested delegation.

**Model/reasoning contract:** `deepseek-flash` / `high` (declared). Effective value: see §8.

---

## 1. Preflight tuple (mandatory gate)

```text
repository_root=<lane-root>
worktree_path=<lane-root>
branch=agent/run-20260920-gate0-recovery-evidence-dag-implementation-plan/S-PLAN-state-reconciliation
base_sha=779101f6025d81e0e6807488dd46a1177683b400
head_sha=779101f6025d81e0e6807488dd46a1177683b400
write_mode=CANDIDATE_WRITE
allowed_write_paths=docs/gates/gate0/COORDINATOR_STATE.md,docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-implementation-plan/lanes/S-PLAN-state-reconciliation.md
```

Observed: `git rev-parse HEAD` = `779101f6025d81e0e6807488dd46a1177683b400` = the declared base;
`git rev-parse --abbrev-ref HEAD` = the declared lane branch (not `main`); `git status --porcelain` empty at
start. The worktree path matches the assigned lane. **Preflight PASS.**

`<lane-root>` and the other path placeholders are used instead of concrete local-user-path values; the scan
patterns are declared by class in §6 and were built from the environment, never inlined.

---

## 2. Scope, read set, and evidence used

Read (repository bytes at the base, or at the named commits):

- `docs/project/STATE_MAINTENANCE_PROTOCOL.md`, `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`, `AGENTS.md`
- `docs/gates/gate0/COORDINATOR_STATE.md` (542 lines at base; read in full)
- certified spec `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`
- plan `docs/superpowers/plans/2026-09-20-gate0-recovery-evidence-dag-implementation-plan.md`
- `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-implementation-plan/ledger.md`
- the three plan-review memos `PR1-spec-coverage-traceability.md`,
  `PR2-executability-tdd-interfaces.md`, `PR3-authority-safety-boundary.md`
- `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision7/ledger.md` and
  `certification-closeout.md`
- design ruling `docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md`
- the planning closeout, read **at commit `e0e8a195…`** (see §3.6)

Method: read-only local `git` reads plus one throwaway-repo `git mktree` execution (§3.4). Nothing in the
lane worktree was executed, built, signed or modified except the two owned paths.

---

## 3. Findings — every value re-derived, not trusted

### 3.1 Certified spec identity

```
CERTIFIED_SPEC_SUBJECT_COMMIT  9c9d1f7e63b7015cf628aadfd493210a430c02f7
CERTIFIED_SPEC_BLOB            c2011ad8874a24d8d3459e20cf6d89d53472ccc1
CERTIFIED_SPEC_SHA256          c74615e36ab334f4e17e014336211a98e2c8eb09e45dd4215688324f04aafc1b
CERTIFIED_SPEC_LINES           1494
```

Observed:

```
$ git cat-file -t 9c9d1f7e63b7015cf628aadfd493210a430c02f7
commit
$ git merge-base --is-ancestor 9c9d1f7e… HEAD && echo true
true
$ git rev-parse 9c9d1f7e…:docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
c2011ad8874a24d8d3459e20cf6d89d53472ccc1
$ git rev-parse HEAD:<spec>            → c2011ad8874a24d8d3459e20cf6d89d53472ccc1
$ git hash-object <spec>               → c2011ad8874a24d8d3459e20cf6d89d53472ccc1
$ git show 9c9d1f7e…:<spec> | shasum -a 256
c74615e36ab334f4e17e014336211a98e2c8eb09e45dd4215688324f04aafc1b  -
$ git show 9c9d1f7e…:<spec> | wc -l
    1494
$ git diff --stat 9c9d1f7e… HEAD -- <spec>
(empty)
```

All four values reproduce exactly. The spec's own subject blob is unchanged at the freeze, at this base and
on disk, so **no character of the specification changed after its freeze**.

`SPEC_CERTIFIED = YES` is carried by the revision-7 run's owning record
`docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision7/certification-closeout.md`:
`PRIMARY_DISPOSITION = GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_CERTIFIED`, `SPEC_CERTIFIED = YES`,
`CV7_1 = CV7_2 = CV7_3 = CV7_4 = CERTIFIED`, `PARENT_INDEPENDENT_CHECK = PASS`. This lane re-derived the
freeze identity from bytes itself; it did **not** re-run the certifier lanes and does not restate their
findings as its own measurement.

**Owner spec review = `APPROVED`.** Carried by the implementation-plan run ledger §1 ("Owner spec review |
APPROVED"; "the owner reviewed and approved the actual certified Revision-7 artifact"). This **supersedes
forward** the preceding state entry's clause that owner review had not yet occurred. Honest limit: this lane
cannot observe an owner decision directly; it records the turn's stated disposition and asserts nothing
beyond that record.

### 3.2 Plan identity and post-freeze immutability

```
PLAN_PATH             docs/superpowers/plans/2026-09-20-gate0-recovery-evidence-dag-implementation-plan.md
PLAN_FREEZE_COMMIT    7e849a4f76060b05961c2b6041a267db6fb0f6bf
PLAN_BLOB             827ad4e19f56812562dc93376a36f33204800a8d
PLAN_SHA256           2cedb5833f6f957ac842a216b028d828227d5c5c0ac4ba97f59eb2dc5779a51d
PLAN_LINES            4763
```

Observed:

```
$ git cat-file -t 7e849a4f…            → commit        (ancestor of HEAD: true)
$ git rev-parse 7e849a4f…:<plan>       → 827ad4e19f56812562dc93376a36f33204800a8d
$ git rev-parse HEAD:<plan>            → 827ad4e19f56812562dc93376a36f33204800a8d
$ git hash-object <plan>               → 827ad4e19f56812562dc93376a36f33204800a8d
$ git show 7e849a4f…:<plan> | shasum -a 256
2cedb5833f6f957ac842a216b028d828227d5c5c0ac4ba97f59eb2dc5779a51d  -
$ git show 7e849a4f…:<plan> | wc -l    → 4763
$ git log -1 --format='%s' 7e849a4f…
gate0(plan-r7): implementation plan for the certified revision-7 evidence-DAG - plan freeze
$ git show --stat --format='' 7e849a4f…
 ...e0-recovery-evidence-dag-implementation-plan.md | 4763 ++++++++++++++++++++
 1 file changed, 4763 insertions(+)
$ git rev-parse 7e849a4f…^            → 8a5e4fd91d85b19218687c425a6a579cacb72a9d
```

**The plan was NOT edited after its freeze commit.** `git diff 7e849a4f… HEAD -- <plan>` is **empty**
(`--stat` prints nothing, exit 0). The freeze commit introduces exactly one path. The run's own constraint
table agrees: `PLAN_MODIFIED_AFTER_FREEZE = NO`.

### 3.3 Plan verdict — `PLAN_NEEDS_WORK` (all three review lanes BLOCKED)

Three fresh, independent, `REVIEW_ONLY` lanes spawned from exactly the freeze commit `7e849a4f…`:

| Lane | Verdict |
|---|---|
| `PR1-spec-coverage-traceability` | **`PR1_BLOCKED`** |
| `PR2-executability-tdd-interfaces` | **`PR2_BLOCKED`** |
| `PR3-authority-safety-boundary` | **`PR3_BLOCKED`** |

Each memo's own envelope carries its verdict (`PR1_VERDICT = PR1_BLOCKED` at
`lanes/PR1-spec-coverage-traceability.md:492`; `PR2_VERDICT = PR2_BLOCKED` at
`lanes/PR2-executability-tdd-interfaces.md:273`; `PR3_VERDICT = PR3_BLOCKED` at
`lanes/PR3-authority-safety-boundary.md:392`).

The wave's owning record is the planning closeout
`docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-implementation-plan/planning-closeout.md`,
`PRIMARY_DISPOSITION = GATE0_RECOVERY_EVIDENCE_DAG_IMPLEMENTATION_PLAN_NEEDS_WORK`, with the pass condition
recorded as **not met** (`PLAN_READY_FOR_OWNER_REVIEW = NO`).

The parent did **not** take a majority vote; it re-derived the findings and confirmed them, including by
executing the plan's own code paths. Both decisive confirmed defects are reproduced in §3.4.

### 3.4 Parent-confirmed material defects — independently re-checked

**`PB-1` — the Git tree builder cannot address nested paths. CONFIRMED BY THIS LANE'S OWN EXECUTION.**

The plan's `GitObjectStore.create_tree` (plan `:848–851`) builds a single `mktree` payload of
`100644 blob <sha>\t<path>` lines and pipes it to `git mktree`. `git mktree` rejects any entry path
containing `/`. Reproduced independently in a throwaway temporary git repo (no lane path created or
modified):

```
$ printf '100644 blob %s\tplain.txt\n' "$B" | git mktree
a924662ee3f39155893aade97972535a37bae523
exit=0

$ printf '100644 blob %s\tnested/dir/deep.txt\n' "$B" | git mktree
exit=128
fatal: path nested/dir/deep.txt contains slash

$ printf '100644 blob %s\tnested/dir/deep.txt\n' "$B" | git mktree --missing
exit=128
fatal: path nested/dir/deep.txt contains slash

$ printf '040000 tree %s\tnested\n' "$(printf '' | git mktree)" | git mktree
8e27d2de32709ed2e0df8b258a72b0e5d89bd7de
exit=0
```

Interpretation: a flat entry is accepted (exit 0) and a **subtree** entry is accepted (exit 0), but a
full relative path containing `/` is rejected (exit 128) under `--missing` too. Since the plan's own file
structure and fixtures name nested member paths — and Tasks 4, 6, 8, 9, 13, 17 and the orchestrator all build
nested trees — `create_tree` is broken for **every** nested path, and Task 2's flat-path tests hide it. Fix
direction: a recursive/bottom-up tree builder, or `git update-index --add --index-info` + `write-tree`.

**`PB-2`-class unreachable RED/GREEN plus digest-identity confusion — verified in the frozen bytes.**

`_preimage_exists` (plan `:3195–3203`) compares a recorded **SHA-256** evidence digest against
`store.blob_at(...)` and `store.tracked_blob_ids(...)`, which return **git SHA-1 blob ids**. The comparison
therefore cannot match, so the Mode-A-`RETAINED_OBJECT` and Mode-B-refusal retention tests are unreachable
as written. The plan's registry defines **29** predicate ids while its own test asserts `len(...) == 31`, and
`PR3` records `BLOCKER-1`…`BLOCKER-4` (Task 16 `codesign`/`BUILD_ROOT` non-closed-form edit; `P13` scan
domain contradicting the certified spec twice; `evaluate_p23` missing the aggregate row so
`tier1_gate_state()` is permanently `FAILED`).

Honest limit: this lane verified the two named defect **sites** in the frozen bytes and executed the `mktree`
probe itself. It did **not** re-execute every task's tests, and beyond those sites it reports the reviewers'
findings as run evidence rather than as its own measurement.

### 3.5 Status gates

From the owning closeout and re-checked against the run ledger:

```
PLAN_STATUS                          PLAN_NEEDS_WORK
PLAN_READY_FOR_OWNER_REVIEW          NO   (one remediation/revision generation required first)
IMPLEMENTATION_AUTHORIZED            NO
EXECUTION_METHOD_STARTED             NO
SUBAGENT_DRIVEN_DEVELOPMENT_INVOKED  NO
EXECUTING_PLANS_INVOKED              NO
WRITING_PLANS_INVOKED                YES  (this turn's authorized act)
```

**No remediation was performed in the turn**, and none is performed by this lane. The plan is a **candidate
only**: the owner must not be asked to approve this frozen revision, and no execution method
(`subagent-driven-development`, `executing-plans`) may start from it. Per the governing Superpowers
sequence, the owner must review the **actual frozen plan after a remediation/revision generation** and a
clean three-lane review before any execution.

### 3.6 Honest limit — reachability of the planning closeout

The closeout is **not present** in this lane's worktree history:

```
$ git cat-file -e HEAD:<closeout>
fatal: path '…/planning-closeout.md' does not exist in 'HEAD'
$ ls docs/agent-runs/<run>/            → ledger.md + lanes/ (7 memos); no planning-closeout.md
```

It **is** reachable in this repository at commit `e0e8a19548ccbbe99ff317248ea8ce46431e6aa5`, whose parent is
this lane's base, and is carried **only** by the local `controller/gate0/portfolio-v1` branch:

```
$ git merge-base --is-ancestor 779101f6… e0e8a195 && echo YES     → YES
$ git rev-parse refs/heads/controller/gate0/portfolio-v1          → e0e8a19548ccbbe99ff317248ea8ce46431e6aa5
$ git rev-parse refs/remotes/origin/controller/gate0/portfolio-v1 → 8a5e4fd91d85b19218687c425a6a579cacb72a9d
$ git branch -r --contains e0e8a195                               → (empty: local-only)
$ git rev-parse e0e8a195:<closeout>                               → 26373344f3309b69974460d9170b5c583e5e5bb8
```

So the closeout is **local-only, not remote-durable**, and this lane cites it by commit, blob and path,
attributing to it only what was read at that commit. The three lane memos plus the run ledger are the
co-owning evidence.

### 3.7 Unmoved invariants

Verified at this base: **A′** selected (spec §2, `:27`, `:112`); **`OD-1(a)`-only** (`DR-1` retains and
applies **B1**, `DR-9` supports `OD-1(a)` only, no live `OD-1(b)` branch — spec `:137`, `:145`, `:147`); **B1
unchanged**; Stage B = **`NEEDS_WORK`**; **`C12 = NOT_OBSERVED`**; live v3 probe **NOT EXECUTED**; **no**
Stage-B `CERTIFIED_CANDIDATE_SHA`; maturity **`M3_SYNTHETIC_READY`**; **`NOT_PROMOTED`**.

The certified spec is design text and does **not** restate the maturity or Stage-B tokens (`grep -n
'M3_SYNTHETIC_READY'` and `grep -n 'C12'` → no match in the spec). Those values are therefore recorded as
**carried-forward invariants re-checked against the turn's owning records** — the frozen plan's own authority
banner (`A′` / `OD-1(a)` / `B1` mandatory) and the closeout's `FORMAL_GATE0_STATE` block — not as a fresh
measurement of runtime state. No runtime action occurred this turn, so none of them could have moved.

### 3.8 Canonical `main`

```
$ git rev-parse refs/heads/main refs/remotes/origin/main refs/remotes/origin/HEAD
e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b   (×3)
$ git log -1 --format='%s' refs/heads/main
docs: align executor-aware subagent policy
$ git merge-base --is-ancestor e551bec3… HEAD && echo true || echo false   → false
```

**Honest limit: `NOT_OBSERVED` at the remote.** A lane cannot reach the network, so no live `ls-remote` or
fetch was possible; the canonical-main statement rests on the last-fetched remote-tracking refs in this
worktree, not on a live remote observation.

### 3.9 Durable design-ruling record and higher authorities — byte-unchanged

```
docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md
  decision-record id  GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20
  blob                8259d48aac1bac40878a5288fc70e95f353431ac
```

Identical at `70ed8b67…` (revision-6 freeze), `9c9d1f7e…` (revision-7 freeze), this base and `HEAD`; on-disk
`git hash-object` agrees; `git diff --stat 70ed8b67 HEAD -- <path>` is empty.

Higher authorities likewise byte-unchanged: `docs/architecture/CANONICAL_CONTRACTS.md` `c0b665d7…`; C² rev-6
spec `f0d070f6…`; revision-9 plan `f6b89017…`. Neither the certified spec nor the frozen plan nor any of
these was modified by this lane.

---

## 4. Candidate artifact — what was written

Exactly one commit, two paths, insertions only:

- `docs/gates/gate0/COORDINATOR_STATE.md` — **+198 / −0** (one appended entry plus a sixth ownership note)
- `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-implementation-plan/lanes/S-PLAN-state-reconciliation.md`
  — this memo

The appended entry is forward-only and history-preserving: the 542 pre-existing lines remain byte-for-byte at
their original positions.

---

## 5. Insertion-only proof

```
before (base 779101f6):  wc -l <file>                        → 542   (535 pre-existing non-empty lines)
after:                   wc -l <file>                        → 740   (= 542 + 198)
                         grep -c . <file>                    → 732   (= 535 + 197)

$ git diff --numstat 779101f6… -- docs/gates/gate0/COORDINATOR_STATE.md
198     0       docs/gates/gate0/COORDINATOR_STATE.md

$ git diff 779101f6… -- <file> | grep -c '^-[^-]'
0

$ git diff 779101f6…HEAD -- <file> | grep -c '^-[^-]'     # after commit
0
```

**Byte-level prefix control** — the strongest form of the same proof:

```
pre-edit blob (base)                        = 34f79dedccee390f7094bba94d4a81b88932b6d9
head -542 <file> | git hash-object --stdin  = 34f79dedccee390f7094bba94d4a81b88932b6d9
cmp of base bytes vs first 542 bytes        → PREFIX_IDENTICAL
```

The first 542 lines of the new file are byte-identical to the base file, so nothing pre-existing was deleted
or rewritten anywhere in the file. The `0` deletion count and the empty `-[^-]` match set are the mechanical
insertions-only proof.

`HISTORY_PRESERVED = YES` — 535 pre-existing non-empty lines at the base, 535 retained, 0 missing.

---

## 6. Digest-free and path hygiene proof

```
$ grep -nEo '[0-9a-f]{64}' docs/gates/gate0/COORDINATOR_STATE.md
(no match; exit 1)                        ← whole file, before and after the edit
$ grep -cEo '[0-9a-f]{64}' <inserted region>   → 0
```

No full 64-hex digest appears anywhere on the surface. The spec and plan **sha256** values are cited in
abbreviated form only (`c74615e3…`, `2cedb583…`); their one lawful home remains the revision-7 run ledger §7
and the implementation-plan run ledger §6 respectively, per the `MB-1` rule already established on this
surface.

Local-user-path scan — **patterns declared by class, built from the environment, never inlined**:
class (i) the concrete absolute user-home prefix (`$HOME` escaped into an ERE); class (ii) the generic
`/Users/<name>/` root-level home form; class (iii) the local-username token from `whoami`.

```
whole file       → 1 hit, line 36, the pre-existing `Worktree:` bullet   (disclosed, NOT repaired)
inserted region  → 0 hits   (class i, ii)
                 → 0 hits   (class iii, username token)
```

Line 36 is a pre-existing `HISTORICAL_AUDIT_PRIVACY_RESIDUAL` (spec §12.6) introduced by the original
portfolio-v1 init commit. This lane's insertions-only mandate forbids rewriting it, so it is disclosed in the
entry rather than repaired; a later, separately authorized hygiene turn may substitute the `<repo-root>`
placeholder. The inserted region uses only `<repo-root>`, `<user-home>` and `<lane-root>` placeholders
(1 / 2 / 1 occurrences). This lane introduced no local-user-path value.

---

## 7. Commands run (summary) and observability limits

Every command was a read-only local `git` read, a text scan, or the one throwaway-repo `git mktree` probe.
No build, signing, probe, provider/network egress, model download, dependency install or Gate promotion was
performed. No nested delegation occurred. No file outside the two owned paths was created or modified; the
`git mktree` probe used a `mktemp -d` directory outside the repository and removed it.

---

## 8. Post-commit verification and lane identity

```
LANE_BRANCH   agent/run-20260920-gate0-recovery-evidence-dag-implementation-plan/S-PLAN-state-reconciliation
BASE_SHA      779101f6025d81e0e6807488dd46a1177683b400
STATE_COMMIT  8df6bcf9cba7d1f4f32833267ed8a54c4063a457   (inserts the state entry)
COMMIT_MSG    gate0(plan-r7): forward-only state reconciliation - implementation plan NEEDS_WORK
CHANGED_PATHS docs/gates/gate0/COORDINATOR_STATE.md
              docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-implementation-plan/lanes/S-PLAN-state-reconciliation.md
```

Note on commit shape: `STATE_COMMIT` is the single commit required by the task, carrying **both** owned paths
(`COORDINATOR_STATE.md` **+198/−0** and this memo) under the required message. One further **memo-only**
commit then appended this verification section, so `HEAD` moves past `STATE_COMMIT` while leaving
`COORDINATOR_STATE.md` **byte-identical** at `STATE_COMMIT` and at `HEAD`. The lane did **not** amend the state
commit, because amending would have rewritten the SHA this memo had already recorded. Both commits are
insertions-only and neither touches any path outside the owned set. The authoritative, non-circular head
value is whatever `git rev-parse HEAD` reports on this lane branch at read time; it is deliberately not frozen
here, since this memo cannot contain its own commit's SHA. The run ledger is the owning record for this
lane's final head and commit SHAs.

Re-run at `HEAD` (the required metric and its controls):

```
$ git diff 779101f6..HEAD -- docs/gates/gate0/COORDINATOR_STATE.md | grep -c '^-[^-]'
0
$ git diff --numstat 779101f6..HEAD -- docs/gates/gate0/COORDINATOR_STATE.md
198     0       docs/gates/gate0/COORDINATOR_STATE.md
$ git show 779101f6:<file> | grep -c .      → 535     (base, pre-existing non-empty)
$ git show HEAD:<file>     | grep -c .      → 732     (535 retained + 197 new)
$ git show 779101f6:<file> | wc -l          → 542
$ git show HEAD:<file>     | wc -l          → 740
$ git show HEAD:<file> | grep -nEo '[0-9a-f]{64}'   → no match (exit 1)
$ git diff --name-only 779101f6..HEAD       → exactly the two owned paths, nothing else
$ git status --porcelain                    → empty
```

The frozen plan and the certified spec are still byte-unchanged at `HEAD`
(`git diff --stat 7e849a4f… HEAD -- <plan>` and `git diff --stat 9c9d1f7e… HEAD -- <spec>` are both empty).
Nothing was pushed; this lane branch is local by default per `SUBAGENT_LANE_PROTOCOL.md` §7.

---

## 9. Envelope

```text
S_PLAN_VERDICT = RECONCILED
PLAN_STATUS    = PLAN_NEEDS_WORK
HISTORY_PRESERVED = YES (535 pre-existing non-empty lines at base; 535 retained; 0 missing; 198 insertions, 0 deletions)
EFFECTIVE_MODEL   = NOT_OBSERVED
```

`EFFECTIVE_MODEL = NOT_OBSERVED`: no runtime model/reasoning metadata was exposed to this lane, so per
`AGENTS.md` rule 21 and `SUBAGENT_LANE_PROTOCOL.md` §2 the effective values could not be self-verified. The
**declared** contract is `deepseek-flash` / `high`; the parent must verify the effective values from supported
runtime/config/metadata before accepting this lane.

`S_PLAN_VERDICT = RECONCILED` means the state entry was written and independently re-derived from repository
bytes at the base; it does **not** mean the plan was accepted, remediated or certified. **Blockers:** none for
this lane. Residual for the parent: acceptance is a **review, not an independent certification**, so the
surface remains `NOT_CERTIFIED` as an attested state, and owner review of the actual frozen plan must not be
requested until a remediation generation produces a revised, cleanly reviewed plan.
