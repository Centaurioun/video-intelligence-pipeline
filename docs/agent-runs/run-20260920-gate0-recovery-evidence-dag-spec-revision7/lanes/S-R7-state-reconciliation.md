# Lane memo — `S-R7-state-reconciliation` (Gate-0 Recovery Evidence-DAG, revision-7 state reconciliation)

**Lane:** independent, exclusive-ownership `CANDIDATE_WRITE` reconciliation lane.
**Model/reasoning contract:** `deepseek-flash` / reasoning `high` (declared by the spawn contract). No nested
delegation was performed. `EFFECTIVE_MODEL` is reported below exactly as observable, without self-escalation.

---

## 1. Lane preflight (SUBAGENT_LANE_PROTOCOL.md §4.1)

```text
repository_root=<repo-root>
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gate0-recovery-evidence-dag-spec-revision7/lanes/S-R7-state-reconciliation
branch=agent/run-20260920-gate0-recovery-evidence-dag-spec-revision7/S-R7-state-reconciliation
base_sha=6831c8d3d9967a2d31e2a37642ada99948f5bc47
head_sha=6831c8d3d9967a2d31e2a37642ada99948f5bc47
write_mode=CANDIDATE_WRITE
allowed_write_paths=docs/gates/gate0/COORDINATOR_STATE.md, docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision7/lanes/S-R7-state-reconciliation.md
```

Preflight result: `PASS`. The branch is **not** `main`; the worktree is the assigned lane worktree, not the
canonical main worktree (`<repo-root>` = `video-intelligence-pipeline-gate0`); `git rev-parse HEAD` equals the
prompt's base SHA; `git status --porcelain` was empty (clean tree) at start. The canonical main checkout was
read only, never written.

Observed start-of-turn evidence:

```text
$ git rev-parse --abbrev-ref HEAD
agent/run-20260920-gate0-recovery-evidence-dag-spec-revision7/S-R7-state-reconciliation
$ git rev-parse HEAD
6831c8d3d9967a2d31e2a37642ada99948f5bc47
$ git status --porcelain
(empty)
$ git log --oneline -3
6831c8d3 gate0(spec-r7): CV7-1..CV7-4 certification memos, wave result and certification closeout - FINAL_CERTIFIED
75d1e435 gate0(spec-r7): run ledger and RA7/RB7 pre-edit review memos
9c9d1f7e gate0(spec-r7): close the single revision-6 blocker - delete the section 3.3 citation-form universal; revision-7 identity - spec freeze
```

Read authorities used: `docs/project/STATE_MAINTENANCE_PROTOCOL.md` (§2 independent reconciliation ownership;
§5 certified vs bookkeeping state), `docs/architecture/SUBAGENT_LANE_PROTOCOL.md` (§4/§4.1 write authority and
preflight; §6 compact handoff), `docs/gates/gate0/COORDINATOR_STATE.md` (target surface), the run ledger and
certification closeout of `run-20260920-gate0-recovery-evidence-dag-spec-revision7`, and the frozen spec
bytes. Per the task, no ledger/closeout value was trusted; every value below was re-derived from repository
bytes at the base.

---

## 2. Method and scope

One forward-only entry was appended to `docs/gates/gate0/COORDINATOR_STATE.md`. Nothing was deleted or
rewritten anywhere in that file. The spec, the design ruling, the ledger, the closeout and every other path
were read-only for this lane. No build, no signing, no probe, no provider/network egress, no model download,
no dependency install, no `git push`, and no write of any kind to the main checkout.

The file was last touched by the revision-6 reconciliation commit; it is **byte-identical** at the revision-7
freeze and at this lane's base:

```text
$ git rev-parse 9c9d1f7e:docs/gates/gate0/COORDINATOR_STATE.md
8a8b73d95f6174d67c0d3d839472f5c80896bd71
$ git rev-parse HEAD:docs/gates/gate0/COORDINATOR_STATE.md
8a8b73d95f6174d67c0d3d839472f5c80896bd71
$ git hash-object docs/gates/gate0/COORDINATOR_STATE.md
8a8b73d95f6174d67c0d3d839472f5c80896bd71
$ git diff --name-only 9c9d1f7e HEAD -- docs/gates/gate0/COORDINATOR_STATE.md
(empty)
```

Therefore "the state the freeze certified" and "the state this lane reconciled" are the same file bytes; no
lane in this run other than this one owns that path (verified: the six other run branches carry only their own
lane memos).

---

## 3. Revision-7 certified freeze identity — all four values independently re-derived

The values were read from the prompt/ledger only as *hypotheses*, then re-measured. All four reproduce.

```text
$ SPEC=docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
$ git cat-file -t 9c9d1f7e63b7015cf628aadfd493210a430c02f7
commit
$ git merge-base --is-ancestor 9c9d1f7e63b7015cf628aadfd493210a430c02f7 HEAD && echo TRUE
TRUE
$ git rev-parse 9c9d1f7e63b7015cf628aadfd493210a430c02f7:$SPEC
c2011ad8874a24d8d3459e20cf6d89d53472ccc1
$ git rev-parse HEAD:$SPEC
c2011ad8874a24d8d3459e20cf6d89d53472ccc1
$ git hash-object $SPEC
c2011ad8874a24d8d3459e20cf6d89d53472ccc1
$ git show 9c9d1f7e63b7015cf628aadfd493210a430c02f7:$SPEC | shasum -a 256
c74615e36ab334f4e17e014336211a98e2c8eb09e45dd4215688324f04aafc1b  -
$ shasum -a 256 $SPEC
c74615e36ab334f4e17e014336211a98e2c8eb09e45dd4215688324f04aafc1b  docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
$ git show 9c9d1f7e63b7015cf628aadfd493210a430c02f7:$SPEC | wc -l
1494
$ git diff --stat 9c9d1f7e HEAD -- $SPEC
(empty)
```

| Value | Independently measured | Ledger §7 / closeout claim | Agreement |
|---|---|---|---|
| freeze commit | `9c9d1f7e63b7015cf628aadfd493210a430c02f7` (`commit`, ancestor of base) | same | **MATCHED** |
| spec blob | `c2011ad8874a24d8d3459e20cf6d89d53472ccc1` (freeze, base, disk identical) | same | **MATCHED** |
| spec sha256 | `c74615e36ab334f4e17e014336211a98e2c8eb09e45dd4215688324f04aafc1b` | same | **MATCHED** |
| spec lines | `1494` | 1494 | **MATCHED** |

Supporting identity checks: the freeze commit's parent is `a7cbe6abda0e7d2960fe9c3d93bd6f7703e44734`, which
is exactly the spec-writing base §1.1 of the frozen spec names; `git show --stat 9c9d1f7e` reports **one path
changed, 31 insertions / 38 deletions**, matching the ledger §7 row. The frozen spec's own self-identity is
absent from its bytes by design (§1.1, "Revision-7 self-identity is deliberately absent from this file"),
which is why the identity has exactly one home (the run ledger §7 and the closeout).

The predecessor (revision 6) was re-derived too, because the blocker's basis is a *diff* against it:

```text
$ git rev-parse 70ed8b67437a562d4fbe57193b1e3929822c6db6:$SPEC
93f334a07625a6ef74082c7c14b2ea156d36e969
$ git show 70ed8b67437a562d4fbe57193b1e3929822c6db6:$SPEC | wc -l
1501
```

This matches §1.1.B of the frozen spec (`70ed8b67…` / `93f334a0…`) and the revision-6 reconciliation entry.

### 3.1 Freeze scope — what revision 7 actually changed

Section-level comparison of the frozen revision-6 bytes against the frozen revision-7 bytes (python
section-split on `##`/`###` headings) produced exactly four changed sections and no others:

```text
§1.1  CHANGED  (46 -> 46 lines)     revision identity / predecessor re-point
§3.3  CHANGED  (38 -> 30 lines)     the blocker's paragraph deleted
§14.3 CHANGED  (14 -> 14 lines)     spec-writing base re-point c25be902 -> a7cbe6ab
§17   CHANGED  (52 -> 53 lines)     navigational-section-number sentence + revision-7 token
```

and these key sections are **byte-identical** between revisions 6 and 7: `§2` (78 lines), `§2.1`, `§2.2`,
`§3.2`, `§4.3`, `§8.3` (78), `§8.4` (49), `§8.5` (13), `§9.5` (72), `§10.2` (14), `§14.4` (34), `§15` (45).
This is the mechanical proof that the revision conserved every invariant it was required to conserve; it is
also the `MB-C1` basis (see §5, item 6).

The three additional sections that the base-to-HEAD history touched — `docs/gates/gate0/COORDINATOR_STATE.md`
and the revision-6 run artifacts — are **not** spec changes; the spec path is identical at freeze and base.

---

## 4. The blocker closed at its root — `CV6-3-F1` (family `R6-B2`)

Re-derived on the frozen bytes, independently of the certification lane memos:

**The universal is absent from revision 7 — from the literal token to the citation-form concept.**

```text
$ git show 70ed8b67:$SPEC | grep -c 'Authority citation form'
1
$ git show 9c9d1f7e:$SPEC | grep -c 'Authority citation form'
0
$ grep -c 'Authority citation form' $SPEC
0
$ grep -n 'Authority citation' $SPEC
(no match — no variant of the token survives anywhere in revision 7)
$ grep -n 'one particular form' $SPEC
(no match)
```

**The replacement §3.3 is a non-assertion, and the surrounding context the blocker concerned is unchanged.**
The revised heading is `### 3.3 Declared counts — derived echoes, not normative authority`, and its
first paragraph states that each count is a *non-normative echo* whose authority is a table "for every row
except the two whose authority is a set declared in prose". A byte-split of §3.3 into preamble and echo table
shows both preserved exactly:

```text
3.3 first-paragraph byte-identical (rev6 -> rev7): True
3.3 echo table byte-identical (rev6 -> rev7):      True
authority rows classified: 12
```

**`§1.1.F` is no longer contradicted.** The frozen spec's §1.1.F non-claim reads: "*This section does not
claim, and no other section of this specification may claim, that: … every authority cell of any table uses
one particular form …*". The only occurrence of the phrase "authority cell" in revision 7 is **inside that
non-claim itself** (`grep -n 'authority cell'` → line 87); no section asserts the universal it disclaims, and
`grep -n 'one particular form'` → no match outside it. The `§3.3` assertion that contradicted it in revision 6
is gone.

**The new `§17` sentence does not re-assert the deleted universal.** Revision 7 adds: "*Section numbers are
navigational prose, not authority.*" This is a different claim (it says what is *not* authority, not that all
authority cells use one form). Independently falsification-tested by this lane:

- No section is asserted as authority by section number: `grep -nE '§[0-9.]+ is (the )?authority'` → no match.
- The document's actual authority-attribution sentences name **tables** or a **directory**, e.g. line 1253
  "This table is the authority for the …", line 1450 "that directory is the authority for the count", line
  1454 "Table directory — the authority for §3.3's load-bearing-table echo".
- The 12 authority cells of §3.3 use a stable `TABLE-*` identity (8), a prose-set section (`Conditional
  nodes` → §3.2; `Rank groups` → "distinct ranks in §4.3") (2), and a descriptor naming a §-local table or
  the §17 directory (2). None attributes authority to a bare section number.
- §15's 21 `V-`rows contain **no** row whose subject is authority-cell or section-number citation form
  (`grep -in 'citation\|authority.cell' §15` → no match). `V-15` re-counts §17's directory rows
  (`| V-15 | Table count self-consistency | mechanically count the load-bearing machine-readable tables
  named in §17 |`), which is consistent with §17 saying the directory — not the section number — is that
  count's authority.

Conclusion: `CV6-3-F1` is **CLOSED at its root** (the universal was deleted, not narrowed), and
`RELOCATED_FALSE_UNIVERSAL = NONE` is consistent with the frozen bytes. This lane's verdict rests on its own
re-derivation, not on the certification lanes' memos.

---

## 5. The prior families and the moved/unmoved invariant set — re-verified independently

| # | Family / invariant | This lane's independent basis | Verdict |
|---|---|---|---|
| 1 | `CV6-3-F1` / `R6-B2` | §3.3 universal absent (0 hits in rev 7, 1 in rev 6); §1.1.F non-claim not contradicted; no relocated universal | **CLOSED** |
| 2 | `R6-B1` — seven special slots | §8.3 disposition list: `−1`, `−3`, `−5`, `−7` `BOUND_RETAINED_OBJECT` Mode A; `−2` Mode B (`requirements_blob_sha256`); `−4`, `−6` `UNBOUND_SPECIAL_SLOT` all-zero, outside Mode A/B and outside `P20`'s domain; non-zero `−4`/`−6` fails closed under `P12` (`SEAL_PROJECTION_ELISION_INVALID`) | **CLOSED / unchanged** |
| 3 | `R6-B3` — spec self-identity | H1 + revision-identity prose + §1.1.A all read **REVISION 7**; §1.1.B names **revision 6** with `70ed8b67…` / `93f334a0…`; the artifact carries **no** self-identity hex (its own commit/blob/digest appear nowhere in it) | **CLOSED** |
| 4 | `R6-B4` — no-selector rule | §9.5: "No artifact of this design carries a retention-mode, class or exemption field, because `P20`'s mode assignment is derived by the verifier and is never producer-selected"; the `I-12`/`V-12` instruments explicitly say they are **not** relied on for it, and `V-18` is the named instrument. The old false attribution is absent | **CLOSED / unchanged** |
| 5 | `P20` two-mode partition (rev-5 `FV2-B1`) | §9.5: exactly **Mode A** `RETAINED_OBJECT` and **Mode B** `RETAINED_SEAL_TIME_MEASUREMENT_ONLY`; the closed exhaustive set `MEASUREMENT_ONLY_DIGEST_KEYS` has **exactly two members** (`requirements_blob_sha256`, `cms_signature_blob_sha256`); all-zero unbound slots are declared **outside** the domain rather than given a third mode; the modes are mutually exclusive by construction | **CLOSED / unchanged** |
| 6 | rev-5 `MB-C1` — no exhaustive changed-section list | §1.1.D still carries the normative prohibition ("THE CURRENT SPECIFICATION SHALL NOT CONTAIN A MANUALLY MAINTAINED EXHAUSTIVE CHANGED-SECTION LIST"), and §17's closing sentence states "Nothing in this paragraph is a changed-section list; it names no revision-7 edit" | **CLOSED / policy preserved** |
| 7 | A′ selection | Frozen spec line 27: "**Selected architecture:** **A′** — privacy-reduced, content-addressed, CodeDirectory-anchored build-output evidence projection"; §2 byte-identical rev6→rev7 | **unchanged** |
| 8 | `OD-1(a)`-only | §2 heading "the `OD-1(a)`-only scope"; `DR-1 / OD-1 = (a)` retains B1; `DR-9` supports `OD-1(a)` only, no live `OD-1(b)` branch; §2 byte-identical | **unchanged** |
| 9 | `B1` | `DR-1` retains and applies B1; §8.4/§8.5/§10.2 byte-identical rev6→rev7 (49/13/14 lines) | **unchanged** |
| 10 | Stage B = `NEEDS_WORK` | no Stage-B run occurred in this turn; recorded disposition unchanged | **unchanged** |
| 11 | `C12 = NOT_OBSERVED` | unchanged; not re-measured live (no runtime execution occurred) | **unchanged** |
| 12 | live v3 probe `NOT_EXECUTED` | no probe entrypoint was invoked | **unchanged** |
| 13 | no Stage-B `CERTIFIED_CANDIDATE_SHA` | none exists; the revision-7 freeze is a *design* subject, not a runtime candidate | **unchanged** |
| 14 | maturity `M3_SYNTHETIC_READY` | value unchanged; the "correct value, stale provenance" qualification already annotated on the surface still applies | **unchanged** |
| 15 | `NOT_PROMOTED` | no Gate promotion, no Stage-B `PASS` | **unchanged** |
| 16 | canonical `main` | `git rev-parse main` = `git rev-parse origin/main` = `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`; `git log -1` = "docs: align executor-aware subagent policy" | **unchanged (local refs)** |

### 5.1 Canonical main — what this lane could and could not verify, stated honestly

Verified from local refs: `refs/heads/main`, `refs/remotes/origin/main` and `refs/remotes/origin/HEAD` all
resolve to `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`, and `e551bec3…` is **not** an ancestor of this lane's
base (`git merge-base --is-ancestor` → false), consistent with a lane branch that has never been merged.

**`NOT_OBSERVED`:** this lane could not contact the remote. A lane cannot reach the network (no fetch, no
`ls-remote`), so the *remote* ref value above is read from the last-fetched local remote-tracking ref, not
from a live remote query. The canonical-main claim is therefore "unchanged as of the last fetch recorded in
this worktree", not "observed live on the remote this turn".

### 5.2 Design-ruling record remains the design authority, byte-unchanged

```text
$ RUL=docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md
$ git rev-parse HEAD:$RUL
8259d48aac1bac40878a5288fc70e95f353431ac
$ git rev-parse 70ed8b67437a562d4fbe57193b1e3929822c6db6:$RUL
8259d48aac1bac40878a5288fc70e95f353431ac
$ git rev-parse 9c9d1f7e63b7015cf628aadfd493210a430c02f7:$RUL
8259d48aac1bac40878a5288fc70e95f353431ac
$ git hash-object $RUL
8259d48aac1bac40878a5288fc70e95f353431ac
$ git diff --stat 70ed8b67 HEAD -- $RUL
(empty)
$ git log --oneline -1 -- $RUL
6b4ee264 gate0(spec): revision 3 remediation - OD-1(a)-only narrowing, durable design ruling, MB-1..13 closure
```

The record's decision-record id remains `GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20`, as the frozen
spec §1 cites it. Higher authorities are likewise byte-unchanged across the revision-6 freeze, the revision-7
freeze and this base:

```text
CANONICAL_CONTRACTS.md                    c0b665d70b311dd98b7ff9f4f564b2d5750ed17b   IDENTICAL
C² rev-6 spec                             f0d070f6e34ca107c03c8cfd35b79b246110f4a0   IDENTICAL
revision-9 implementation plan            f6b89017f61ffc5dce4e6b1f2fe9929b268b353f   IDENTICAL
historical recovery design               1454b4649872905ef49d12191ddfaf6e96d0481d   IDENTICAL
```

---

## 6. Owner review, plan-gate state, and what the entry asserts

The revision-7 freeze is a certified **design subject**; it is not an owner act. Re-derived from the frozen
bytes and the turn's own artifacts:

- `SPEC_CERTIFIED = YES` — four independent certification lanes returned `CV7_1`…`CV7_4 = CERTIFIED` from
  exactly `9c9d1f7e…`, each in its own worktree, and the parent's independent check passed on the same frozen
  bytes. This lane re-derived the frozen identity, the blocker basis and the invariant conservation itself; it
  did **not** re-run the certifiers, and it treats the wave result as the run's owning record.
- `SPEC_READY_FOR_OWNER_REVIEW = YES` — the artifact is frozen, certified and blocker-free, so it is the
  correct object for the owner to review.
- `SPEC_READY_FOR_WRITING_PLANS = NO_PENDING_OWNER_REVIEW` — the written revision 7 did not exist when the
  owner approved this bounded remediation design; per the Superpowers hard gate the owner must review the
  **actual frozen artifact** first. **No `READY_FOR_WRITING_PLANS` state is asserted anywhere by the appended
  entry**, and none exists on the surface.
- `WRITING_PLANS_INVOKED = NO`; `IMPLEMENTATION_AUTHORIZED = NO`.
- **Owner review has NOT yet occurred.** The entry says so explicitly; a certified spec does not imply an
  owner-approved spec, and this lane does not take, decide, pre-empt or imply any owner decision.

The appended entry also keeps the design/runtime separation already established on the surface: the
evidence-DAG line's decisions are *design text selections only* and authorize no runtime action.

---

## 7. History preservation, digest-freedom and placeholder proofs

### 7.1 Insertion-only proof

```text
BEFORE (at base 6831c8d3):
$ wc -l < docs/gates/gate0/COORDINATOR_STATE.md
382
$ grep -c . docs/gates/gate0/COORDINATOR_STATE.md
376
$ git rev-parse HEAD:docs/gates/gate0/COORDINATOR_STATE.md
8a8b73d95f6174d67c0d3d839472f5c80896bd71

AFTER:
$ grep -c . docs/gates/gate0/COORDINATOR_STATE.md
376 + 159 = 535                              (160 lines inserted; 0 lost)
$ git diff --numstat <base> -- docs/gates/gate0/COORDINATOR_STATE.md
160  0
$ git diff <base> -- docs/gates/gate0/COORDINATOR_STATE.md | grep -c '^-[^-]'
0
```

The appended block was written to a separate temporary file and concatenated onto the pre-existing bytes, so
the 382 pre-existing lines are retained **byte-for-byte** at their original positions; the `0` deletion count
and the empty `-[^-]` match set are the mechanical proof. Pre-existing non-empty lines are verified unchanged
by count (376 before, 376 + N after; none missing).

### 7.2 Digest-free proof (the surface's deliberate no-64-hex style)

```text
$ grep -nEo '[0-9a-f]{64}' docs/gates/gate0/COORDINATOR_STATE.md
(no match)  exit=1        # whole file, after the edit
```

The full revision-7 sha256 exists in repository evidence but is **not** inlined on this surface. The surface
names the sha256's one lawful home — the run ledger §7 of
`run-20260920-gate0-recovery-evidence-dag-spec-revision7` — and uses an abbreviated form
(`c74615e3…`). Writing the full digest here would create a second, drift-prone anchor home, the documented
`MB-1` defect class. Commit SHAs and blob ids are 40-hex and are not affected by the 64-hex scan; they are
carried in full where they identify an immutable object.

### 7.3 Placeholder proof

The inserted region contains no concrete local-user-path value. Path variables are written as
`<repo-root>` / `<user-home>` / `<lane-root>` placeholders. Scan of the inserted region only (range computed
from the pre-edit line count, patterns passed as data and never inlined):

```text
$ sed -n '<first-inserted>,<last>p' docs/gates/gate0/COORDINATOR_STATE.md | grep -cF "$HOME"
0
$ sed -n '<first-inserted>,<last>p' docs/gates/gate0/COORDINATOR_STATE.md | grep -cF '/Users/'
0
$ sed -n '<first-inserted>,<last>p' docs/gates/gate0/COORDINATOR_STATE.md | grep -cF "$(basename "$HOME")"
0
```

### 7.4 Disclosed pre-existing residual — `HISTORICAL_AUDIT_PRIVACY_RESIDUAL` (spec §12.6)

The surface carries **one** pre-existing whole-file occurrence of the local-user-path class, at the
`Worktree:` bullet near the top of the file, introduced by the original portfolio-v1 init commit and **not**
by this lane or any remediation turn. This lane's **insertions-only** mandate forbids rewriting it, so it is
disclosed in the appended entry as a `HISTORICAL_AUDIT_PRIVACY_RESIDUAL` and left unrepaired; a later,
separately authorized hygiene turn may substitute the `<repo-root>` placeholder.

```text
# pattern literals built from the environment, never inlined in tracked bytes
whole-file hits:  home-prefix 1 | generic /Users/ 1 | username token 1
hit location:     line 36, the pre-existing `Worktree:` bullet
inserted-region hits:  0 (see §7.3)
```

This matches the run ledger §9.6 and the closeout §8, both of which predicted exactly one such pre-existing
occurrence. No repair was attempted. The lane found **no** additional occurrence anywhere else in the file.

---

## 8. State-surface ownership (STATE_MAINTENANCE_PROTOCOL.md §2 and §5)

The appended entry records that this reconciliation was performed by lane `S-R7-state-reconciliation`, an
**exclusive-ownership `CANDIDATE_WRITE`** lane whose writable set was **exactly two paths** — this file and
its own lane memo `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision7/lanes/S-R7-state-reconciliation.md`.
The lane is **not** the author of the frozen revision-7 specification, **not** the author of the design-ruling
record, **not** the author of the run ledger and **not** the author of the certification closeout.

§2 reserves global current-state updates for an **independent** reconciliation agent, which this lane is; §5
separates certified state from bookkeeping state, and the entry therefore names the **certified spec subject
commit** as the certification anchor rather than this bookkeeping head. The parent's independent verification
of this candidate is a **review, not an independent certification**. Honest limit: the surface remains
**`NOT_CERTIFIED`** as an attested state, and owner review has not occurred.

---

## 9. Commands run and observed results (consolidated index)

| Purpose | Command (abridged) | Observed |
|---|---|---|
| Branch/base | `git rev-parse --abbrev-ref HEAD`, `git rev-parse HEAD`, `git status --porcelain` | lane branch; `6831c8d3…`; empty |
| Freeze identity | `git cat-file -t 9c9d1f7e…`; `git merge-base --is-ancestor 9c9d1f7e… HEAD` | `commit`; true |
| Spec blob | `git rev-parse 9c9d1f7e…:$SPEC`, `git rev-parse HEAD:$SPEC`, `git hash-object $SPEC` | all `c2011ad8…` |
| Spec digest/lines | `git show 9c9d1f7e…:$SPEC \| shasum -a 256`; `… \| wc -l` | `c74615e3…`; `1494` |
| Post-freeze immutability | `git diff --stat 9c9d1f7e HEAD -- $SPEC` | empty |
| Freeze scope | `git show --stat 9c9d1f7e` | 1 path, 31 insertions / 38 deletions |
| Predecessor | `git rev-parse 70ed8b67:$SPEC`; `… \| wc -l` | `93f334a0…`; `1501` |
| Blocker absence | `grep -c 'Authority citation form'` on rev6 / rev7 | `1` / `0` |
| Blocker concept | `grep -n 'Authority citation'`, `'one particular form'` | no match |
| §3.3 preservation | byte-split preamble/table equality rev6 vs rev7 | both `True`; 12 rows |
| §1.1.F | `grep -n 'authority cell'` | only line 87, inside the non-claim |
| §17 assertion | `grep -nE '§[0-9.]+ is (the )?authority'`; §15 citation-form grep | no match; no match |
| Slots | §8.3 `−1`…`−7` disposition read | 4 Mode A, 1 Mode B, 2 unbound all-zero |
| `P20` | §9.5 read; `MEASUREMENT_ONLY_DIGEST_KEYS` membership | two modes; exactly two members |
| Invariants | section-level diff rev6 vs rev7 | 4 changed / 13 identical key sections |
| Canonical main | `git rev-parse main`, `origin/main`, `origin/HEAD`, `git log -1` | all `e551bec3…`; local refs only |
| Ruling record | `git rev-parse <rev>:$RUL` at rev6/rev7/HEAD; `git hash-object`; `git diff --stat` | all `8259d48a…`; empty |
| Higher authorities | `git rev-parse HEAD:<path>` ×4 | unchanged vs rev6 freeze |
| Insertion proof | `wc -l`; `grep -c .`; `git diff --numstat`; `\| grep -c '^-[^-]'` | 382 total / 376 non-empty before; `160  0` after |
| Digest-free | `grep -nEo '[0-9a-f]{64}' <file>` | no match, exit 1 |
| Privacy residual | env-built pattern scans, whole file and inserted region | whole file 1 (line 36); inserted 0 |

---

## 10. Envelope

```text
S_R7_VERDICT                  = RECONCILED
SPEC_CERTIFIED                = YES
SPEC_READY_FOR_OWNER_REVIEW   = YES
SPEC_READY_FOR_WRITING_PLANS  = NO_PENDING_OWNER_REVIEW
HISTORY_PRESERVED             = YES (376 pre-existing non-empty lines at base 6831c8d3; 376 + 159 = 535 after; 0 missing; 0 deletions)
EFFECTIVE_MODEL               = NOT_OBSERVED
```

`EFFECTIVE_MODEL` is `NOT_OBSERVED`: this lane has no supported runtime/config/metadata surface in its own
scope that exposes the executing model identity or reasoning level. It does not self-report a model, does not
self-escalate, and does not infer the value from the spawn contract. Per AGENTS.md rule 21 / lane protocol §2
the parent must verify the effective model+reasoning from its own supported surface before accepting this lane;
if it cannot, this lane must not be accepted on that ground.

---

## 11. Blockers and unresolved items

No blocker prevented this lane from completing its assigned write scope. Recorded limits, none of which
changes the verdict:

1. **Remote canonical-main state is `NOT_OBSERVED`** — a lane cannot reach the network; the claim rests on
   last-fetched remote-tracking refs (§5.1).
2. **Owner review has not occurred**, and no owner decision is taken or implied anywhere by this entry (§6).
3. **The surface remains `NOT_CERTIFIED` as an attested state** — the parent's verification is a review, not
   an independent certification (§8).
4. **One pre-existing local-user-path residual is disclosed, not repaired**, because the mandate is
   insertions-only (§7.4).
5. **The certification-wave verdicts are the run's owning record**, not this lane's measurement: this lane
   re-derived the freeze identity, the blocker basis and the invariant conservation from bytes, but did not
   re-run the four certifier lanes.
