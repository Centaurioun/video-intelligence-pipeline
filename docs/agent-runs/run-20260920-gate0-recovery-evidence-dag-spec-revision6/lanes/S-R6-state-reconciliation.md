# S-R6-state-reconciliation — forward-only Gate-0 coordinator-state reconciliation (evidence-DAG line, revision 6)

**Run:** `run-20260920-gate0-recovery-evidence-dag-spec-revision6`
**Lane:** `S-R6-state-reconciliation`
**Branch:** `agent/run-20260920-gate0-recovery-evidence-dag-spec-revision6/S-R6-state-reconciliation`
**Mode:** `CANDIDATE_WRITE` — exclusive writable set of **exactly two paths** (this memo + `docs/gates/gate0/COORDINATOR_STATE.md`).
**Model/reasoning contract:** `deepseek-flash` / `high`. No self-escalation. **No nested delegation** (no child agent spawned).
**Task:** append one forward-only, history-preserving entry recording the independently re-verified current state of the
Gate-0 Recovery Evidence-DAG design line after the revision-6 spec-representation remediation turn.

---

## 0. Preflight tuple (protocol §4.1)

```text
repository_root=<repo-root>
worktree_path=<lane-root>/run-20260920-gate0-recovery-evidence-dag-spec-revision6/lanes/S-R6-state-reconciliation
branch=agent/run-20260920-gate0-recovery-evidence-dag-spec-revision6/S-R6-state-reconciliation
base_sha=d1f4bc26cf922fdd3861d4d1c757aa96d768bb93
head_sha=d1f4bc26cf922fdd3861d4d1c757aa96d768bb93      (observed at start)
write_mode=CANDIDATE_WRITE
allowed_write_paths=docs/gates/gate0/COORDINATOR_STATE.md, docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision6/lanes/S-R6-state-reconciliation.md
```

Observed:

```
$ git -C <worktree> rev-parse HEAD
d1f4bc26cf922fdd3861d4d1c757aa96d768bb93
$ git -C <worktree> branch --show-current
agent/run-20260920-gate0-recovery-evidence-dag-spec-revision6/S-R6-state-reconciliation
$ git -C <worktree> status --porcelain
                       <-- empty at start
$ git -C <worktree> log --oneline -3
d1f4bc26 gate0(spec-r6): CV6-1..CV6-4 certification memos and wave results; wave found one material blocker
6aaa843b gate0(spec-r6): complete local-user-path hygiene record
d52d11b7 gate0(spec-r6): declare the local-user-path scan instrument without inlining its pattern literals
```

`head_sha == base_sha` (gate satisfied); `branch != main`; the worktree is the assigned lane worktree, not the canonical
main worktree. No isolation mismatch; no escalation; no push.

## 1. Read scope and evidence used

Read from repository bytes at the base: the frozen revision-6 spec
`docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`; the run ledger
`docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision6/ledger.md` (all 447 lines); the four
certification memos `lanes/CV6-1…CV6-4`; the three pre-edit memos `lanes/RA6/RB6/RC6`; the revision-5 certification
closeout `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision5/certification-closeout.md`; the
governing design-ruling record `docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md`;
`docs/gates/gate0/COORDINATOR_STATE.md`; `docs/project/STATE_MAINTENANCE_PROTOCOL.md`;
`docs/architecture/SUBAGENT_LANE_PROTOCOL.md`.

**Read-only notice.** The task brief names a closeout at
`docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision6/certification-closeout.md`. That file **does
not exist at this base**: the run directory holds `ledger.md` + seven lane memos only, `git cat-file -e` fails, and no
ref carries it. The revision-6 **run ledger** §7/§9/§10 is therefore the owning record cited here, and the entry
attributes no value to the absent closeout.

## 2. Independent re-derivation of the revision-6 spec freeze identity (all four values)

```
$ SPEC=docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
$ git cat-file -t 70ed8b67437a562d4fbe57193b1e3929822c6db6
commit
$ git log -1 --format='%H%n%s%n%ci' 70ed8b67437a562d4fbe57193b1e3929822c6db6
70ed8b67437a562d4fbe57193b1e3929822c6db6
gate0(spec-r6): revision-6 spec-representation remediation - spec freeze
2026-09-20 19:15:19 +0300
$ git merge-base --is-ancestor 70ed8b67437a562d4fbe57193b1e3929822c6db6 HEAD && echo ANCESTOR_YES
ANCESTOR_YES
$ git rev-parse 70ed8b67437a562d4fbe57193b1e3929822c6db6:$SPEC
93f334a07625a6ef74082c7c14b2ea156d36e969
$ git rev-parse HEAD:$SPEC
93f334a07625a6ef74082c7c14b2ea156d36e969
$ git show 70ed8b67437a562d4fbe57193b1e3929822c6db6:$SPEC | shasum -a 256
d3b6832797bf9232237c4f87a44e9a3cee5caf1fe0bf4531e61c6d093323029f  -
$ git show 70ed8b67437a562d4fbe57193b1e3929822c6db6:$SPEC | wc -l
    1501
$ shasum -a 256 "$SPEC" ; wc -l < "$SPEC" ; git hash-object "$SPEC"
d3b6832797bf9232237c4f87a44e9a3cee5caf1fe0bf4531e61c6d093323029f  docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
    1501
93f334a07625a6ef74082c7c14b2ea156d36e969
$ git diff 70ed8b67437a562d4fbe57193b1e3929822c6db6 HEAD -- "$SPEC"
                       <-- empty: no character changed after the freeze
```

| item | claimed | re-derived | result |
|---|---|---|---|
| freeze commit | `70ed8b67437a562d4fbe57193b1e3929822c6db6` | same | **MATCH** |
| spec blob | `93f334a07625a6ef74082c7c14b2ea156d36e969` | same | **MATCH** |
| spec sha256 | `d3b6832797bf9232237c4f87a44e9a3cee5caf1fe0bf4531e61c6d093323029f` | same | **MATCH** |
| spec lines | `1501` | `1501` | **MATCH** |

**Predecessor (revision 5) identity and revision-6 self-identity:**

```
$ git log -1 --format='%H %s' 4addd9c2
4addd9c26fa98a7fbb544a44d541967c084a3b42 gate0(spec-r5): surgical remediation of MB-C1 and FV2-B1 - spec freeze
$ git rev-parse 4addd9c2:$SPEC
c35416c9d6b67418a18cfd504d3307f998dabd74
$ for h in 70ed8b67… 93f334a0… d3b68327…(full); do grep -qi "$h" "$SPEC" && echo COLLISION || echo ABSENT; done
ABSENT  (own commit)   ABSENT  (own blob)   ABSENT  (own sha256)
```

## 3. The material blocker — independent mechanical re-derivation (`CV6-3-F1`)

The blocker is raised independently by `CV6-3` (`CV6_3_BLOCKED`) and `CV6-4` (`CV6_4_BLOCKED`) and independently
confirmed by the parent (ledger §9 `PARENT_INDEPENDENT_CHECK = FAIL`). Re-derived here from the frozen bytes:

```
$ git show 70ed8b67437a562d4fbe57193b1e3929822c6db6:$SPEC > /tmp/r6spec.md
$ grep -c 'Authority citation form' /tmp/r6spec.md          # revision 6
1
$ git show 4addd9c2:$SPEC | grep -c 'Authority citation form'   # revision 5
0

$ awk 'NR>=259 && NR<=270 {printf "%d: %s\n", NR, $0}' /tmp/r6spec.md
259: | Nodes | **12** | row count of `TABLE-NODES` (§3.1) | `V-1` |
260: | Conditional nodes | **0** | §3.2 | `V-2` |
261: | Stages | **9** (`N0`…`N8`) | row count of `TABLE-STAGES` (§4.1) | `V-2` |
262: | Sub-stages | **5** (`N4a`, `N4b`, `N6a`, `N6b`, `N6c`) | row count of the §4.2 sub-stage table | `V-2` |
263: | Rank groups | **10** (ranks `0`…`9`) | distinct ranks in §4.3 | `V-3` |
264: | Dependency edges | **28** | row count of `TABLE-EDGES` (§4.4) | `V-4` |
265: | Declared non-edges | **3** | row count of `TABLE-NONEDGES` (§4.5) | `V-6` |
266: | Predicates | **29** (`P1`…`P25`, with sub-identifiers `P3a`/`P3b`, `P5a`/`P5b` and `P18a`/`P18b`/`P18c`) | row count of `TABLE-PREDICATES` (§5.2) | `V-8` |
267: | Distinct failure codes | **29** | row count of `TABLE-CODES` (§13.1) | `V-11` |
268: | Verification checks | **21** (`V-1`…`V-21`) | row count of `TABLE-VERIFICATION-CHECKS` (§15) | `V-13` |
269: | Tier-1 gate rows | **21** | row count of `TABLE-TIER1-GATE` (§14.2) | `V-14` |
270: | Load-bearing machine-readable tables | **8** | row count of the table directory in §17 (each row names one stable table id) | `V-15` |

$ awk -F'|' 'NR>=259 && NR<=270 {n++; a=$4; if (a ~ /TABLE-/) s++;
    else if (a ~ /§3\.2/ || a ~ /§4\.3/) p++; else t++}
    END {printf "total=%d stable_id=%d prose_set_exc=%d table_authority_no_stable_id=%d\n", n,s,p,t}' /tmp/r6spec.md
total=12 stable_id=8 prose_set_exc=2 table_authority_no_stable_id=2
```

The exact added paragraph (frozen spec lines 249–255):

> **Authority citation form.** Where a derived fact's authority is a table, that authority is cited by the table's
> **stable identity** (`TABLE-NODES`…`TABLE-VERIFICATION-CHECKS`, §17), and that identity **is** authority. … Where a
> row's authority is a set declared in prose rather than a table, that row names the section declaring the set and is
> counted as citing a prose-set authority (§3.2, §4.3).

Mechanical basis of the blocker, re-derived: **12** authority cells; **8** cite a stable `TABLE-*` identity; **2** are
the paragraph's own declared prose-set exceptions (`Conditional nodes` §3.2; `Rank groups` §4.3); **2** are
**table-authority cells with no stable identity** — `Sub-stages` (line 262) and `Load-bearing machine-readable tables`
(line 270). The universal is therefore **false for 2 of the 12 cells** (2 of the 10 table-authority cells), and:

```
$ awk 'NR>=86 && NR<=88 {printf "%d: %s\n", NR, $0}' /tmp/r6spec.md   # §1.1.F non-claim
86: **F. Explicit non-claims.** This section does **not** claim, and no other section of this specification may
87: claim, that: all sections changed; every change is listed; every authority cell of any table uses one
88: particular form; all previous defects are listed here; or any other derived or exhaustive property of Git
$ awk '/^## 15\./,/^## 16\./' /tmp/r6spec.md | grep -oE '^\| V-[0-9]+' | tr -d '| ' | tr '\n' ' '
V-1 V-2 V-3 V-4 V-5 V-6 V-7 V-8 V-9 V-10 V-11 V-12 V-13 V-14 V-15 V-16 V-17 V-18 V-19 V-20 V-21
$ awk '/^## 15\./,/^## 16\./' /tmp/r6spec.md | grep -cE '^\| V-[0-9]+ \|'
21
$ grep -nE '^\| V-[0-9]+ \|' /tmp/r6spec.md | grep -iE 'authority citation|citation form'
                       <-- no match (exit 1): NO §15 instrument re-derives the universal
```

So the blocker is a **`FALSE_CLAIM`** of the same species the turn existed to remediate (`R6-B2`), it **contradicts
§1.1.F** added by the same revision, it has **no `§15` instrument** (`V-15` re-counts §17's directory rows), and on the
"requirement" reading it is **unsatisfiable** for line 270. **`CV6-3-F1` CONFIRMED as material.**

## 4. Closed residuals and unmoved invariants — re-derived

```
# R6-B1: all seven special slots explicit; −4/−6 present and all-zero
$ grep -n 'UNBOUND_SPECIAL_SLOT' /tmp/r6spec.md
628: - **−4 — `UNBOUND_SPECIAL_SLOT`.** … MUST be **all-zero** …
634: - **−6 — `UNBOUND_SPECIAL_SLOT`.** … MUST be **all-zero**, …

# R6-B3: self-identity REVISION 6; predecessor bound to commit+blob
$ awk 'NR<=20 {printf "%d: %s\n", NR, $0} NR>=54 && NR<=58 {printf "%d: %s\n", NR, $0}' /tmp/r6spec.md \
    | grep -nE 'REVISION 6|4addd9c2|c35416c9'
1:1: # Gate-0 Recovery **Evidence DAG** — Design Specification — **REVISION 6**
6:6: **Revision identity:** **REVISION 6** — the spec-representation remediation of revision 5.
8:8: `4addd9c26fa98a7fbb544a44d541967c084a3b42` and whose frozen spec blob was
9:9: `c35416c9d6b67418a18cfd504d3307f998dabd74`. Revision 5's recorded disposition was
21:54: **A. Current revision.** **REVISION 6.**
24:57: `4addd9c26fa98a7fbb544a44d541967c084a3b42`, frozen spec blob
25:58: `c35416c9d6b67418a18cfd504d3307f998dabd74`. Revisions 1–4 are earlier predecessors and are **not**

# R6-B4: false attribution absent; V-18 Class B carries the rule
$ grep -c 'would violate `I-12`, `V-12` and `V-18`' /tmp/r6spec.md
0
$ grep -n 'Class B — retention-mode selectors' /tmp/r6spec.md
1384: | V-18 | … **Class B — retention-mode selectors:** require **zero declared artifact fields whose declared
      purpose is to select, propose, declare, override or exempt a `P20` retention mode/class** …

# Unmoved invariants: A′, B1 byte-identical to revision 5
$ for sec in 8.4 8.5 10.2; do diff <(r5 §sec) <(r6 §sec) >/dev/null && echo "§$sec IDENTICAL"; done
§8.4 IDENTICAL (48 lines)   §8.5 IDENTICAL (12 lines)   §10.2 IDENTICAL (13 lines)
$ diff <(git show 4addd9c2:$SPEC | awk '/^## 2\./,/^## 3\./') \
       <(git show 70ed8b67:$SPEC | awk '/^## 2\./,/^## 3\./') && echo "§2 IDENTICAL (78 lines)"
§2 IDENTICAL (78 lines)

$ git rev-parse main ; git rev-parse origin/main
e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b
e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b
$ git rev-parse controller/gate0/portfolio-v1
d1f4bc26cf922fdd3861d4d1c757aa96d768bb93
```

Stage B = `NEEDS_WORK`, `C12 = NOT_OBSERVED`, `LIVE_V3_PROBE = NOT_EXECUTED`, no Stage-B
`CERTIFIED_CANDIDATE_SHA`, maturity `M3_SYNTHETIC_READY`, `NOT_PROMOTED`: re-confirmed against the v3 ledger
(`docs/agent-runs/run-20260915-gate0-stage-b-c2-v3-implementation/ledger.md`, lines 944–946):

```
944: `LIVE_V3_PROBE = NOT_EXECUTED`; `C12 = NOT_OBSERVED`; real App-Sandbox
945: lifecycle/census feasibility = `NOT_OBSERVED`; Stage B = `NEEDS_WORK`;
946: Gate-0 maturity = `M3_SYNTHETIC_READY`; no gate promotion; no provider/cloud,
```

unchanged by revision 6; the revision-6 run ledger §10 constraint block independently records
`LIVE_PROBE_EXECUTED = NO`, `WRITING_PLANS_INVOKED = NO`, `IMPLEMENTATION_AUTHORIZED = NO` and
`CANONICAL_MAIN_CHANGED = NO` (`local == origin/main == e551bec3…`).

## 5. Design authority and higher authorities — byte-unchanged

```
$ RUL=docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md
$ git rev-parse 4addd9c2:$RUL ; git rev-parse 70ed8b67:$RUL ; git rev-parse HEAD:$RUL
8259d48aac1bac40878a5288fc70e95f353431ac   (all three identical)
$ git diff --stat 4addd9c2 d1f4bc26 -- "$RUL"
                       <-- empty
$ for p in docs/architecture/CANONICAL_CONTRACTS.md \
           docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md \
           docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md; do
      git rev-parse 70ed8b67:$p; done
c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
f0d070f6e34ca107c03c8cfd35b79b246110f4a0
f6b89017f61ffc5dce4e6b1f2fe9929b268b353f
```

## 6. The append — insertion-only proof, counts, and clean-surface proof

One entry (plus a fourth state-surface ownership note) was appended to
`docs/gates/gate0/COORDINATOR_STATE.md`. No pre-existing line was deleted or rewritten.

```
$ git diff --numstat d1f4bc26 -- docs/gates/gate0/COORDINATOR_STATE.md
111     0       docs/gates/gate0/COORDINATOR_STATE.md
$ git diff d1f4bc26 -- docs/gates/gate0/COORDINATOR_STATE.md | grep -c '^-[^-]'
0
$ git show d1f4bc26:docs/gates/gate0/COORDINATOR_STATE.md | grep -c .
266                                             <-- BEFORE: pre-existing non-empty lines
$ grep -c . docs/gates/gate0/COORDINATOR_STATE.md
376                                             <-- AFTER: 266 retained + 110 inserted non-empty lines
$ git show d1f4bc26:docs/gates/gate0/COORDINATOR_STATE.md | wc -l ; wc -l < docs/gates/gate0/COORDINATOR_STATE.md
     271                                                (before, total lines)
     382                                                (after, total lines; 271 + 111 inserted)
```

**Insertion-only proof:** `0` deleted lines; the base's `266` non-empty lines are all still present (no `-` line
existed in the diff, so the base content is a strict subsequence of the new content).

**Digest-free proof (the state surface):**

```
$ grep -nEo '[0-9a-f]{64}' docs/gates/gate0/COORDINATOR_STATE.md
                       <-- no match (exit 1)
$ git diff -U0 d1f4bc26 -- docs/gates/gate0/COORDINATOR_STATE.md | grep '^+' | grep -v '^+++' | grep -cEo '[0-9a-f]{64}'
0                                              (inserted region digest-free)
```

The revision-6 spec sha256 is recorded on the surface only in **abbreviated** form (`d3b68327…`) with its one lawful
home named (the run ledger §7), per the `MB-1` discipline already documented on that surface. The full values are
recorded in this memo only.

**Placeholder / local-user-path proof.** The scan instrument uses patterns derived from the environment (`$HOME` and
its basename) and their literals are **not** inlined in any committed document of this lane:

```
$ grep -nF -e "$HOME" docs/gates/gate0/COORDINATOR_STATE.md
36:- Worktree: `<concrete home-prefix>/Repos/video-intelligence-pipeline-gate0`   <-- redacted here; literal NOT inlined
$ grep -cF -e "$HOME" docs/gates/gate0/COORDINATOR_STATE.md
1
$ git diff -U0 d1f4bc26 -- docs/gates/gate0/COORDINATOR_STATE.md | grep '^+' | grep -v '^+++' > /tmp/ins.txt
$ grep -cF -e "$HOME" /tmp/ins.txt ; grep -cF -e "$(basename "$HOME")" /tmp/ins.txt
0
0
```

**Disclosed pre-existing residual (not introduced by this lane).** The whole-file scan returns exactly **one** hit: the
`Worktree:` bullet at **line 36**, introduced by the original portfolio-v1 init commit (`86b31709`, confirmed with
`git log -S`), i.e. a **pre-existing historical** line. The governing insertions-only mandate forbids rewriting it, so
it is recorded under the repository's **`HISTORICAL_AUDIT_PRIVACY_RESIDUAL`** class (spec §12.6: historical documents
are preserved evidence and are not silently rewritten) rather than repaired. **The inserted region is 0-hit clean.**
A later, separately authorized hygiene turn may substitute the `<repo-root>` placeholder — that would be a forward
edit, not a reconciliation rewrite.

## 7. Envelope

```
S_R6_VERDICT                    = RECONCILED
SPEC_CERTIFIED                  = NO
SPEC_READY_FOR_OWNER_REVIEW     = NO_PENDING_REMEDIATION
HISTORY_PRESERVED               = YES (266 pre-existing non-empty lines before; 266 retained; 0 deleted; 0 rewritten;
                                  0 deletions in git diff; after = 376 non-empty / 382 total)
EFFECTIVE_MODEL                 = deepseek-flash / reasoning high (VERIFIED from this session's own descriptor)
```

No `READY_FOR_WRITING_PLANS` state is asserted. The governing superpowers gate requires **owner review of the actual
frozen written revision** before any plan writing; a `NOT_CERTIFIED` frozen revision carrying `CV6-3-F1` does not meet
that gate.

## 8. Effective model/reasoning verification evidence

```
$ env | grep -i '^DSH_'          # DSH_SESSION_ID=d2c4b667-a570-499b-babc-f84429d3fa65 (value shown as read)
$ zstd -d -c <user-home>/.dsh/sessions/--…--/d2c4b667-a570-499b-babc-f84429d3fa65/session.v3.jsonl.zstd | head -3
{"type":"session","version":3,"id":"d2c4b667-…","cwd":"<repo-root>","parentSession":"session-7d35666e-50d5-4d4e-9943-9435168c703c","isSeeded":false,"origin":"subagent","delegationDepth":1,"agentPreset":"standard"}
{"type":"subagent/descriptor","seq":0,…,"data":{"version":3,"mode":"continuable","provider":"spawn","label":"R6 state reconciliation lane","agentProvider":"deepseek-official","agentModel":"deepseek-flash","agentReasoningEffort":"high"}}
{"type":"sandbox/mode","seq":1,…,"data":{"mode":"danger-full-access","source":"delegation"}}
```

Declared contract `deepseek-flash` / `high` == effective `deepseek-flash` / `high`; `delegationDepth` = 1; the parent
session id matches the spawning parent. No self-escalation, no `max`, no nested delegation.

## 9. Write-scope attestation

Exactly the two allowed paths are written by this lane: `docs/gates/gate0/COORDINATOR_STATE.md` and this memo. The
frozen spec, the design-ruling record, the run ledger and every other lane memo are untouched; nothing is pushed; no
build, signing, probe, network, model download or dependency install occurred.

## 10. Blockers

None blocking this reconciliation. One disclosed, non-blocking, pre-existing residual: the state surface's line 36
local-user-path occurrence (historical; insertions-only forbids repair; see §6). One disclosed availability limit: the
revision-6 `certification-closeout.md` does not exist at this base (see §1).
