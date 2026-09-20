# RB7 — revision-identity / scope-guard review of the planned revision-7 edit

**Run:** `run-20260920-gate0-recovery-evidence-dag-spec-revision7`
**Lane:** `RB7-revision-identity-scope-guard`
**Lane branch:** `agent/run-20260920-gate0-recovery-evidence-dag-spec-revision7/RB7-revision-identity-scope-guard`
**Frozen common base SHA:** `a7cbe6abda0e7d2960fe9c3d93bd6f7703e44734`
**Write mode:** `REVIEW_ONLY` — exactly one file written (this memo); spec, authorities, runtime code
untouched; no push.
**Declared contract:** DeepSeek Harness, `deepseek-flash` / reasoning `high`, no nested delegation.

All paths below use `<worktree>` = this lane's worktree
(`<repo-root>/.worktrees`-external lane tree; concrete local prefixes are not transcribed, per the frozen
spec's §12.6 forward rule) and `<spec>` =
`docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`.

---

## 1. Frozen revision-6 identity — independently re-derived

```
$ git -C <worktree> rev-parse HEAD
a7cbe6abda0e7d2960fe9c3d93bd6f7703e44734
$ git -C <worktree> branch --show-current
agent/run-20260920-gate0-recovery-evidence-dag-spec-revision7/RB7-revision-identity-scope-guard

$ git -C <worktree> rev-parse HEAD:<spec>
93f334a07625a6ef74082c7c14b2ea156d36e969
$ git -C <worktree> hash-object <worktree>/<spec>
93f334a07625a6ef74082c7c14b2ea156d36e969
$ shasum -a 256 <worktree>/<spec>
d3b6832797bf9232237c4f87a44e9a3cee5caf1fe0bf4531e61c6d093323029f
$ wc -l <  <worktree>/<spec>   ->  1501
$ wc -c <  <worktree>/<spec>   ->  143785

$ git -C <worktree> cat-file -t 70ed8b67437a562d4fbe57193b1e3929822c6db6      ->  commit
$ git -C <worktree> rev-parse 70ed8b67…:<spec>                                ->  93f334a07625a6ef74082c7c14b2ea156d36e969
$ git -C <worktree> log -1 --format='%H %P' 70ed8b67…
  70ed8b67437a562d4fbe57193b1e3929822c6db6 c25be902fbe5e541b90b56636679bc429693c03f

$ git -C <worktree> merge-base --is-ancestor 70ed8b67… a7cbe6ab…   ->  YES
$ git -C <worktree> diff --stat 70ed8b67… a7cbe6ab… -- <spec>       ->  (empty)
$ git -C <worktree> log --oneline 70ed8b67…..a7cbe6ab… -- <spec>    ->  (empty)
```

| Contracted value | Re-derived value | Match |
|---|---|---|
| freeze commit `70ed8b67437a562d4fbe57193b1e3929822c6db6` | same | **YES** |
| spec blob `93f334a07625a6ef74082c7c14b2ea156d36e969` | same (both at `HEAD:<spec>` and at the freeze commit) | **YES** |
| sha256 `d3b6832797bf9232237c4f87a44e9a3cee5caf1fe0bf4531e61c6d093323029f` | same | **YES** |
| lines `1501` | same (bytes `143785`, matching the closeout's `BYTES 143,785`) | **YES** |

`BASE (spec-writing) c25be902fbe5e541b90b56636679bc429693c03f` is the freeze commit's parent (confirmed
above), and the lane base `a7cbe6ab…` is a descendant of the freeze carrying **byte-identical** spec
content. So the frozen revision-6 bytes are what this lane reviewed, from this lane's own worktree.

### Additional base facts re-derived for item 3 (spec-writing-base selection)

```
$ git -C <worktree> rev-parse controller/gate0/portfolio-v1
a7cbe6abda0e7d2960fe9c3d93bd6f7703e44734          # lane base == controller-branch tip at turn start
$ git -C <worktree> rev-parse main ; git -C <worktree> rev-parse origin/main
e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b          # both, unchanged
$ git -C <worktree> merge-base --is-ancestor e551bec3… a7cbe6ab…  ->  NO (branches diverged)
$ git -C <worktree> diff --name-only c25be902… a7cbe6ab…
  docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision6/{ledger.md,certification-closeout.md}
  docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision6/lanes/{CV6-1…CV6-4,RA6,RB6,RC6,S-R6}*.md
  docs/gates/gate0/COORDINATOR_STATE.md
  <spec>                                          # (byte-identical; no blob change)
$ git -C <worktree> diff --stat c25be902… a7cbe6ab… -- scripts/                    -> (empty)
$ git -C <worktree> diff --stat c25be902… a7cbe6ab… -- docs/gates/gate0/rulings/   -> (empty)
```

Consequence used in §5: `scripts/` and `docs/gates/gate0/rulings/` are **byte-identical** between the
revision-6 spec-writing base `c25be902…` and the revision-7 controller base `a7cbe6ab…`, so §14.3/§14.4's
base-qualified measurements are truth-preserving at `a7cbe6ab…` (see F-3 in §6.3). Canonical `main` is
still `e551bec3…` (line 23's claim remains true; no change needed).

### Revision-6 disposition and the four CV6 memos (item 1)

`docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision6/certification-closeout.md`:

```
line   8: PRIMARY_DISPOSITION         = GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_NOT_CERTIFIED
line   9: SPEC_CERTIFIED              = NO
line  10: SPEC_READY_FOR_OWNER_REVIEW = NO_PENDING_REMEDIATION
line  11: SPEC_READY_FOR_WRITING_PLANS = NO_PENDING_OWNER_REVIEW
line  22: REVISION6_SPEC_FREEZE_COMMIT   70ed8b67437a562d4fbe57193b1e3929822c6db6
line  23: REVISION6_SPEC_BLOB            93f334a07625a6ef74082c7c14b2ea156d36e969
line  24: REVISION6_SPEC_SHA256          d3b6832797bf9232237c4f87a44e9a3cee5caf1fe0bf4531e61c6d093323029f
line  25: REVISION6_SPEC_LINES           1501
line  29: PREDECESSOR DISPOSITION        GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_NOT_CERTIFIED
```

Disposition `GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_NOT_CERTIFIED` — **confirmed**, and it is the same
literal string revision 6 records for *its own* predecessor revision 5 (line 29). The material blocker is
`CV6-3-F1`: the §3.3 "Authority citation form" paragraph (revision-6 lines 249–255; the false universal is
lines 249–251 per `CV6-4`) is a false universal about §3.3's authority cells. `R6-B2 = NOT_CLOSED`;
`R6-B1`, `R6-B3`, `R6-B4`, `MB-C1`, `FV2-B1` are `CONFIRMED_CLOSED`.

Four CV6 memos read under
`docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision6/lanes/`:

| Memo | Verdict | Identity-relevant content reproduced |
|---|---|---|
| `CV6-1-graph-predicate-gate.md` | `CV6_1_VERDICT = CV6_1_CERTIFIED` (line 484) | r6 H1 is `REVISION 6`; no false self-identity (line 96) |
| `CV6-2-s9-slots-retention-privacy.md` | `CV6_2_VERDICT = CV6_2_CERTIFIED` (line 280) | freeze blob `93f334a0…` / `sha256 d3b68327…` re-derived (lines 13–37) |
| `CV6-3-record-identity-history.md` | `CV6_3_VERDICT = CV6_3_BLOCKED` (line 398) | enumerates r6 self-identity surfaces at lines 1, 6, 54, 7–9, 56–58, 61–66 and line 1490 (lines 64–68, 166, 179); reports `OBS-B` (predecessor blob `c35416c9…` internally titles `REVISION 4`) at lines 92–105; `A9` row 16 records the *section-number-status rule* as relocated to §3.3 249–255 **plus** §17 1464–1466 (line 331) |
| `CV6-4-complete-adversarial.md` | `CV6_4_VERDICT = CV6_4_BLOCKED` (line 411) | freeze identity re-derived (lines 22–31); `R6-B3 = CONFIRMED_CLOSED`; blocker lines 249–251 |

`RA6-revision-identity.md` (the revision-6 remediation lane, read additionally because it owns the
identity-surface analysis) is decisive for item 6: its matrix row **16(c)** records that *"section numbers
remain beside them as navigational prose, which is permitted because they are not authority"* had **NO**
home in revision 5 except the deleted §1.1 row 16, and that revision 6 relocated it into §3.3 lines
249–255 (rows 331–356). See F-2 in §6.3.

---

## 2. Classification of every revision-6 self-identity hit

### 2.1 The instructed grep surface is incomplete (falsification F-1)

The task instructed `grep` for the four literals `REVISION 6`, `revision 6`, `revision-6`, `Revision 6`.
Re-run verbatim on the frozen bytes, that set returns **8** lines. A case-insensitive
`revision[ _-]?6` sweep returns **11** lines and the difference is not cosmetic — all three misses are
lines that **must** change:

```
$ grep -c -E "REVISION 6|revision 6|revision-6|Revision 6" <spec>
8
$ grep -c -i -E "revision[ _-]?6" <spec>
11
$ grep -n -i -E "revision[ _-]?6" <spec> | cut -d: -f1 | tr '\n' ' '
1 3 6 15 18 20 21 22 54 65 1490
```

| Missed by the instructed set | Why it is missed | Why it is in scope |
|---|---|---|
| **line 3** `**Run:** run-20260920-…-spec-revision6` | run id uses `revision6` with **no separator** | it is the artifact's current-run self-identity; the task itself names the `**Run:**` line as a surface |
| **line 18** `**Revision-6 self-identity is deliberately absent from this file.**` | literal `Revision-6` (capital R + hyphen) is absent from the four-literal set | current-revision self-identity statement |
| **line 21** `(docs/agent-runs/run-…-spec-revision6/ledger.md)` | same separator-less run-id form as line 3 | names the current turn's forward-only identity home |

Had the parent executed the instructed grep literally, the revision-7 change set would have been
**incomplete by three required lines**. This is the principal instruction-level defect this lane reports.

### 2.2 Full classification table

Class **(a)** = current-revision self-identity that must become revision 7. Class **(a2)** =
current-turn forward-record pointer (run/ledger/closeout of the turn being written) that must be
re-pointed to the revision-7 turn. Class **(c)** = current-revision *predecessor metadata* that must be
re-pointed to revision 6 (lawful predecessor identity, not self-identity). Class **(b)** = frozen
historical / navigational / measured evidence that must **NOT** change.

| Line | Frozen text (abridged) | Class | Required revision-7 state |
|---|---|---|---|
| 1 | `# … Design Specification — **REVISION 6**` | **(a)** | `**REVISION 7**` |
| 3 | `**Run:** run-…-spec-revision6` | **(a)/(a2)** | `run-…-spec-revision7` |
| 6 | `**Revision identity:** **REVISION 6** — the spec-representation remediation of revision 5.` | **(a)** | `**REVISION 7**` + a non-enumerating characterization (§4.2) |
| 7 | `**Immediate predecessor:** **revision 5**, whose frozen subject commit was` | **(c)** | `**revision 6**` |
| 8 | `4addd9c26fa98a7fbb544a44d541967c084a3b42` | **(c)** | `70ed8b67437a562d4fbe57193b1e3929822c6db6` |
| 9 | `c35416c9d6b67418a18cfd504d3307f998dabd74. Revision 5's recorded disposition was` | **(c)** | `93f334a07625a6ef74082c7c14b2ea156d36e969. Revision 6's …` |
| 10 | `GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_NOT_CERTIFIED, and its named durable historical source is its` | **(b-equivalent)** | disposition literal is the **same** value → may stay byte-identical |
| 11 | `certification closeout,` | **(b-equivalent)** | may stay byte-identical |
| 12 | `docs/agent-runs/run-…-spec-revision5/certification-closeout.md.` | **(c)** | path `…-spec-revision6/…` |
| 13 | `Revisions 1–4, their frozen blobs, … are **not** restated` | **(c)** | `Revisions 1–5` |
| 14 | `here: they are preserved in Git history … (§1.1).` | **(b)** | unchanged |
| 15 | `**Spec-writing base SHA:** revision 6 was written against base` | **(a)** | `revision 7` |
| 16 | `c25be902fbe5e541b90b56636679bc429693c03f, the controller-branch commit named at this turn's start.` | **(a)** | `a7cbe6abda0e7d2960fe9c3d93bd6f7703e44734` |
| 17 | `revision-5 or earlier measurement is **not** silently attributed to this base.` | **(a)** | `revision-6 or earlier` |
| 18 | `**Revision-6 self-identity is deliberately absent from this file.**` | **(a)** | `**Revision-7 self-identity …**` |
| 19 | `SHA, tree SHA, blob id or digest of its own revision: those identities do not exist until the freeze, and` | **(b)** | unchanged |
| 20 | `their one lawful home is the revision-6 run ledger` | **(a2)** | `revision-7` |
| 21 | `(docs/agent-runs/run-…-spec-revision6/ledger.md) together with the` | **(a2)** | `…-spec-revision7/ledger.md` |
| 22 | `revision-6 certification closeout. An artifact cannot carry the identity of the commit that contains it.` | **(a2)** | `revision-7` |
| 23 | `**Canonical main:** e551bec3…` | **(b)** | unchanged — `main == origin/main == e551bec3…` re-verified |
| 54 | `**A. Current revision.** **REVISION 6.**` | **(a)** | `**REVISION 7.**` |
| 56 | `**B. Immediate predecessor.** **Revision 5** — frozen subject commit` | **(c)** | `**Revision 6**` |
| 57 | `4addd9c26fa98a7fbb544a44d541967c084a3b42, frozen spec blob` | **(c)** | `70ed8b67…` |
| 58 | `c35416c9…. Revisions 1–4 are earlier predecessors and are **not**` | **(c)** | `93f334a0…`; `Revisions 1–5` |
| 61 | `**C. Predecessor disposition.** Revision 5 was **not certified**; its recorded disposition is` | **(c)** | `Revision 6` |
| 62 | `GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_NOT_CERTIFIED. The named durable historical source for revision 5` | **(c/b)** | disposition literal same; trailing `revision 5` → `revision 6` |
| 63 | `is its certification closeout,` | **(b-equivalent)** | may stay byte-identical |
| 64 | `docs/agent-runs/run-…-spec-revision5/certification-closeout.md, with` | **(c)** | `…-spec-revision6/…` |
| 65 | `that turn's run ledger under the same directory. Revision 6 changes the **representation** of derived` | **(a)** | `Revision 7 …` re-characterized (§4.2) |
| 66 | `history; it does not reinterpret, supersede or launder revision 5's verdict.` | **(a)/(c)** | `revision 6's verdict` |
| 1310 | `… re-verified again, read-only, at this revision's **spec-writing base** c25be902fbe5e5…` | **(a)** | see F-3 — current spec-writing base literal |
| 1321 | `… **exists unchanged at this revision's spec-writing base** c25be902…` | **(a)** | see F-3 — current spec-writing base literal |
| 1490 | `names no revision-6 edit, and §1.1's history policy governs.` | **(a)** | `revision-7` |

**Result: 11/11 comprehensive `revision-6` hits are class (a)/(a2) — every one must change. Zero
revision-6 occurrences in the frozen file are frozen historical evidence.** Historical class-(b)
occurrences are exclusively of *earlier* revisions (1, 2, 3, 4, 5) and of external authority (C² rev-6,
revision-9 plan), for example lines 46, 99, 158, 167, 180, 307, 326, 335, 683, 1124, 1168,
1213/1220/1221/1226/1233/1236, 1347, 1387, 1439, 1483, 1487–1488 — **none of which may change.**

### 2.3 The parent's minimum-inspection list is also incomplete (falsification F-3)

The task's minimum list named H1; the `**Run:**` line; the `**Revision identity:**` prose; the
immediate-predecessor prose; the spec-writing-base prose; the "Revision-6 self-identity is deliberately
absent" paragraph; §1.1.A/B/C; "any status wording naming Revision 6 as the current artifact". Re-derived
from the frozen bytes, two required surfaces are **not** covered by that list:

* **lines 1310 and 1321 (§14.3/§14.4)** each contain the literal `this revision's spec-writing base` +
  `c25be902…`. Once the artifact is revision 7, those sentences assert a base that is no longer *this*
  revision's base — a **current spec-writing-base literal**, i.e. self-identity. They are missed by every
  "revision 6" grep because they carry a *hex*, not a revision word. `grep -oE '\b[0-9a-f]{7,64}\b'`
  finds `c25be902…` only at lines 16 and 1310; line 1321 writes the truncated form `c25be902…` (with an
  ellipsis) and is invisible to a full-40-hex sweep as well.
* **line 1490** (`names no revision-6 edit`) is a current-revision self-reference (CV6-3 quoted it at
  line 179 but classified it only as a history-policy *reference*, not as a surface a later revision must
  edit).

Both are inside the bounded identity edit; see §5.

**No status wording other than line 54 names a revision number.** Line 30's status token is
`GATE0_RECOVERY_EVIDENCE_DAG_SPEC_REVISION_DRAFT` — revision-number-free, so it needs no change. Line 1
contains no `REVISION 7` anywhere in the file today (`grep -i -E 'revision[ _-]?7'` → 0 hits), so there is
no stale forward-reference to repair.

---

## 3. Exact predecessor metadata revision 7 must carry (item 3)

| Field | Revision-6 frozen value (must be re-pointed) | **Required revision-7 value** |
|---|---|---|
| Immediate predecessor label | revision 5 | **revision 6** |
| Predecessor subject commit | `4addd9c26fa98a7fbb544a44d541967c084a3b42` | **`70ed8b67437a562d4fbe57193b1e3929822c6db6`** |
| Predecessor spec blob | `c35416c9d6b67418a18cfd504d3307f998dabd74` | **`93f334a07625a6ef74082c7c14b2ea156d36e969`** |
| Predecessor disposition | `GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_NOT_CERTIFIED` | **unchanged literal** (same value) |
| Predecessor durable source | `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision5/certification-closeout.md` | **`docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision6/certification-closeout.md`** |
| Earlier predecessors | `Revisions 1–4` | **`Revisions 1–5`** |
| Own spec-writing base | `c25be902fbe5e541b90b56636679bc429693c03f` | **`a7cbe6abda0e7d2960fe9c3d93bd6f7703e44734`** (controller-branch tip at turn start; byte-identical spec content, descendant of the freeze) |

All four predecessor values above were re-derived from repository bytes in §1 and match the revision-6
closeout lines 22–25 verbatim. **The predecessor metadata set must not be widened**: revision 6's
predecessor block carries only *commit, blob, disposition, closeout path* (+ the `Revisions 1–n`
phrase). It carries **no** sha256 and **no** line count. Revision 7 must therefore **not** add
`d3b6832797bf9232237c4f87a44e9a3cee5caf1fe0bf4531e61c6d093323029f` or `1501`.

### 3.1 No revision-7 commit / blob / hash may appear (confirmed)

```
$ grep -c 70ed8b67437a562d4fbe57193b1e3929822c6db6 <spec>   -> 0
$ grep -c 93f334a07625a6ef74082c7c14b2ea156d36e969 <spec>   -> 0
$ grep -c d3b6832797bf9232237c4f87a44e9a3cee5caf1fe0bf4531e61c6d093323029f <spec> -> 0
$ grep -c a7cbe6abda0e7d2960fe9c3d93bd6f7703e44734 <spec>   -> 0
```

The frozen file contains exactly **14 distinct 40-hex strings** and **2 distinct 64-hex strings**, all
predecessor / authority / base / canonical-main / measured-constant — the classification revision 6's own
closeout asserted (line 76–79) and CV6-3/CV6-4 re-derived — **reproduced here independently**:

* 40-hex: L8/L57 predecessor commit (rev 5); L9/L58 predecessor blob (rev 5); L16 spec-writing base;
  L23 canonical main; L42 `CANONICAL_CONTRACTS.md` blob; L43 C² rev-6 blob; L44 revision-9 plan blob;
  L45 historical recovery design blob; L167/L1347 C² rev-6 blob (repeat); L168 revision-9 plan blob
  (repeat); L1310 spec-writing base (repeat). Five strings occur twice (L8=L57, L9=L58, L43=L167,
  L44=L168, L16=L1310) → 14 distinct.
* 64-hex: L665/L936 the `B1` normative constant `c6e5d058…`; L704 the `SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY`
  fixture value `7620baf7…`. Both are `MEASURED` constants and **must not change**.

Structural basis, from the file itself (line 22): *"An artifact cannot carry the identity of the commit
that contains it."* Revision-7 self-identity must therefore exist only in the revision-7 run ledger and
closeout.

**Revision 6's own identity must now appear only as predecessor metadata — lawful and required.**
After the revision-7 identity edit, the strings `revision 6` / `revision-6` / `70ed8b67…` / `93f334a0…`
will legitimately survive at exactly: lines 7–12 (header predecessor block) and lines 56–66 (§1.1.B/C),
with the revision-6 closeout path appearing twice (lines 12 and 64), exactly mirroring how revision 6
today carries revision 5 at lines 7–12 and 56–66. Lines 18, 20, 21, 22, 54, 1490 must **not** retain
`revision 6`, because those are self-identity, not predecessor identity.

---

## 4. §1.1 history policy and changed-section discipline (item 4)

### 4.1 D/E/F must be preserved unchanged — confirmed

| Sub-section | Frozen lines | Content | Must change? |
|---|---|---|---|
| §1.1.D "History policy — normative" | **68–78** | exhaustive changed-section list prohibited; may name own revision number, immediate predecessor, predecessor disposition, durable evidence paths; mutable repository statistics not asserted as current | **NO — byte-unchanged** |
| §1.1.E "Historical defect records" | **80–84** | `MB-*`, `MB-A…H`, `P-MB-*`, `MC-*`/`RC-*` preserved by reference; §16.2 enumerates the two closure domains | **NO — byte-unchanged** |
| §1.1.F "Explicit non-claims" | **86–94** | includes *"no other section of this specification may claim … that … every authority cell of any table uses one particular form"* (86–88) | **NO — byte-unchanged**; this clause is precisely what the §3.3 deletion vindicates |

The planned identity edit terminates at line 66 (§1.1.C); line 67 is blank and §1.1.D begins at 68. No
change-set line falls in 68–94.

### 4.2 No revision-7 changed-section enumeration may be added — confirmed, with one drafting constraint

Nothing in the two planned edits adds a changed-section list. Two lines require drafting discipline:

* **Line 6** currently reads `**REVISION 6** — the spec-representation remediation of revision 5.`
  Revision 7 needs a replacement characterization. **Constraint:** it must not enumerate sections
  (no "§3.3", no "changed only …"). Recommended non-enumerating form:
  `**REVISION 7** — the identity re-point and inherited-false-universal repair of revision 6.`
* **Lines 65–66** currently read `Revision 6 changes the **representation** of derived history; it does
  not reinterpret, supersede or launder revision 5's verdict.` Recommended replacement:
  `Revision 7 repairs an inherited false universal and carries no changed-section list; it does not
  reinterpret, supersede or launder revision 6's verdict.` Naming §3.3 here would be a one-section change
  list inside §1.1.C — lawful only if read as non-exhaustive, and avoidable at no cost.

**The literal string `Revision 7 changed only X, Y, Z` (or any equivalent counted form) must not appear.
Confirmed absent from the planned edits**: the only added text is the revised identity values and the
deletions in §5 below.

---

## 5. Exact bounded change set (item 5)

Two planned edits; line numbers are frozen revision-6 line numbers.

### Edit 1 — identity / predecessor metadata

Regions **L1–22**, **L54–66**, **L1310**, **L1321**, **L1490**.

Lines whose **content must change** (26):

```
1, 3, 6, 7, 8, 9, 12, 13,
15, 16, 17, 18, 20, 21, 22,
54, 56, 57, 58, 61, 64, 65, 66,
1310, 1321,
1490
```

Lines inside edited sentences that **may remain byte-identical** (4): `10`, `11`, `62`, `63`
(the disposition literal and connective text are revision-number-free).

### Edit 2 — the §3.3 paragraph and any pointer made dangling

* **2a — deletion.** The "Authority citation form." paragraph is **L249–255**; the **false universal** is
  **L249–251** (`CV6-4` lines 411–416). Full-paragraph deletion also removes one adjacent blank separator
  (`L256` or `L248`).
* **2b — dangling pointer.** **L1464–1466** is §17's directory-prose sentence *"The `Section
  (navigational)` column is navigational prose only, **in the sense §3.3 states**: it is **not** authority
  and no closure duty attaches to it."* After 2a, §3.3 no longer states it
  (`grep -n navigational` → only L251–252 [deleted], L1464–1465, L1468). The cross-reference must be
  removed in the same edit (minimally L1465 → `navigational prose only: it is **not** authority and no
  closure duty attaches to`).

```
Edit-2 line set:  {248 or 256} ∪ {249,250,251,252,253,254,255} ∪ {1464,1465,1466}
```

### 5.1 Boundedness proof

Total distinct frozen lines the two edits can touch = **26** (edit 1) + **8** (deletion incl. one blank)
+ **3** (§17 pointer; minimally 1) = **≤ 37**, all confined to four regions:
`L1–22`, `L54–66`, `L248–256`, `L1464–1466`, plus the two isolated identity lines `L1310`, `L1321`,
`L1490` — i.e. **(a) identity/predecessor metadata** and **(b) the §3.3 paragraph plus the §17 pointer
sentence its deletion dangles**. Nothing else is required.

### 5.2 Scope guard — none of the named surfaces intersects the change set

| Surface | Frozen line range | Intersects change set? | Evidence |
|---|---|---|---|
| `A′` selected architecture | **27–28** (header) + **§2 = 112–188** (DR-5 L141, DR-9 L145) | **NO** | no change-set line in 27–28 or 112–188 |
| `OD-1(a)`-only scope | **§2 heading 112**; **§2.2 = 129–172** (DR-1 L137, DR-9 L145–146, structural statement 147–171); consequences L103–104, L232, L335, L915, L969, L1214, L1484 | **NO** | all outside the change set |
| `B1` — §8.4 `S8` extraction | **649–696** | **NO** | — |
| `B1` — §8.5 CodeDirectory identity | **697–708** | **NO** | — |
| `B1` — §10.2 model + **the constant** | **933–945**; constant literal **L935–936**; second constant literal **L665**; declared constants **§9.7 = 888–920** | **NO** | no change-set line in 665, 888–945 |
| seven-special-slot disposition — §8.3 | **572–648**; −4 **L628–633**, −6 **L634–636** | **NO** | — |
| `P12` | **L432** | **NO** | — |
| `P20` — predicate row + §9.5 | **L442**; **§9.5 = 806–876** | **NO** | — |
| `V-18` | **L1384** (§15 = **1358–1403**) | **NO** | — |
| predicate table — §5.2 | **415–463** | **NO** | — |
| failure-code table — §13.1 | **1176–1239** | **NO** | — |
| `P22` / `P23` | **L444 / L445** | **NO** | — |
| Tier-1 gate — §14.2 | **1256–1307** | **NO** | — |
| `TABLE-EDGES` — §4.4 | **332–373** | **NO** | — |
| `TABLE-NONEDGES` — §4.5 | **374–389** | **NO** | — |
| §12 privacy | **1008–1173** (residual L1158, forward rule L1161–1165) | **NO** | — |
| §17 table directory **rows** | **1468–1477** | **NO** | edit 2b touches 1464–1466, strictly above the table header at 1468 |
| §16.2 closure domains | **1430–1447** (rows L1437–1439) | **NO** | — |

**CHANGE_SET_BOUNDED = YES.** In addition, none of `P12`, `P20`, `P22`, `P23`, `V-18`, the two
load-bearing hex constants or any table row is adjacent to a change-set line; the §3.3 deletion removes
*prose only* (the §3.3 count table at **L257–270** is untouched, and its 12 authority cells are
byte-unchanged), and the identity edit removes nothing.

---

## 6. Non-blocking observations and out-of-scope risk (item 6)

### 6.1 Closeout §5 non-blocking observations — none is made literally false

| Observation (closeout §5) | Frozen lines | Touched by either edit? | Literally false after the edits? |
|---|---|---|---|
| `OBS-A` / `CV6-1-B` / `CV6-3-OBS-A` — `TABLE-STAGES` retains two denotations (§4.1 nine-row table vs §17 "the stage table and the sub-stage table") | L290 / L1471 / L261 | **NO** | **NO** — both denotation sites survive verbatim |
| `CV6-1-A` — §8.2 "generation's verifier-derived authority tuple" ambiguity | §8.2 = 545–571 | **NO** | **NO** |
| `CV6-1-B` / `CV6-2-O1` / `CV6-3-OBS-D` — disclosed §9.5 design-record Exemption (arm (d) + `P17` digest) | §9.5 = 806–876 | **NO** | **NO** |
| `CV6-2-O2` — `P20` subject list excludes the tracked run ledger | L442 / §9.5 | **NO** | **NO** |
| `CV6-2-O3` — `S13` added-path set closed in prose only | §9.6 = 877–887 | **NO** | **NO** |
| `CV6-3-OBS-B` — predecessor blob `c35416c9…` internally self-identifies `REVISION 4` | predecessor block L7–12, L56–66 | lines change, but only to re-point to revision 6 | **NO** — and the observation does not recur: revision 6's blob `93f334a0…` internally titles `REVISION 6`, so the label↔blob binding revision 7 carries is label-consistent (the revision-5 closeout §4.3 remedy, continued) |
| `CV6-3-OBS-C` / `CV6-4-(2)` — §5.2 "none is described as enforced" vs §13.1/§14.2 | §5.2 415–463, §13.1 1176–1239, §14.2 1256–1307 | **NO** | **NO** |
| `CV6-3-OBS-E` — act/state wording in §16.1/§2.2 | §16.1 1419–1429, §2.2 129–172 | **NO** | **NO** |
| `CV6-4-(1)` — §1.1.D vs §14.3's base-qualified offsets | §1.1.D 68–78, §14.3 1308–1322 | §1.1.D **NO**; §14.3 L1310/L1321 **YES** (base literal only — see F-3) | **NO** — the adjudicated observation itself (offsets vs current-claim policy) is untouched; only the *base literal* moves |
| `NOT_OBSERVED` (untracked fixture absent from lane worktrees) | n/a | n/a | **NO** |

**Conclusion: no closeout §5 item is made literally false, and none may be cleaned up in this turn**
(strict scope; no "while here").

### 6.2 The §17 pointer sentence and the `Section (navigational)` column — one item IS at risk

* **`Section (navigational)` column wording — NOT at risk, must not be touched.** The column header
  `| Stable table id | Table | Section (navigational) |` (**L1468**), its separator (**L1469**), the eight
  directory rows (**L1470–1477**), and the `TABLE-STAGES` row text (L1471, also `OBS-A`) are unaffected by
  either edit and remain literally true.
* **§17 prose pointer — AT RISK.** `"… in the sense §3.3 states: …"` (**L1465**) has exactly one
  antecedent: §3.3 **L251–252**, which edit 2a deletes. **Full-paragraph deletion therefore makes L1464–1465
  literally false** unless the pointer is repaired inside the same edit (which the parent's own scope
  definition already contemplates: "any §17 pointer sentence made dangling by its deletion").
  The parent must know that this is the *minimal* consequence; a larger one follows.

### 6.3 Two falsifications the parent should act on before writing revision 7

**F-3 (under-enumeration, low risk if adopted).** §14.3 **L1310** and §14.4 **L1321** assert
`this revision's spec-writing base c25be902…`. Once the artifact is revision 7 those assertions are false
as written. Two lawful, bounded fixes:

1. **re-point** `c25be902…` → `a7cbe6ab…`; truth-preserving because `scripts/` and
   `docs/gates/gate0/rulings/` are byte-identical between the two bases (§1), so the two base-qualified
   measurements (the v3 certification walk hard stub at `scripts/…:453`; the design-ruling path's
   existence) remain true; **or**
2. **re-label** as `the revision-6 spec-writing base c25be902…` — converts a current-base claim into a
   historical base-qualified measurement, which §1.1.D already sanctions for per-command offsets.

Either way, the rest of §14.3 (the `CV6-4-(1)` wording question) stays **out of scope**.

**F-2 (the deletion removes a relocated load-bearing rule, high relevance).** `RA6` matrix row **16(c)**
and `CV6-3` A9 row 16 both record the normalization rule *"section numbers remain beside them as
navigational prose, which is permitted because they are not authority"* as having **no** revision-5 home
and having been **relocated into §3.3 lines 249–255** by revision 6. `grep -n navigational` on the frozen
bytes proves §3.3 L251–252 is its **only in-spec home**; §17 L1464–1465 covers *the column*, not inline
section numbers, and (before repair) defers to §3.3 for its sense. Therefore:

* **Full-paragraph deletion (2a as stated) deletes a rule that revision 6 deliberately relocated to close
  an RA6 "NO home" finding**, and simultaneously makes §17's pointer false. Bounded, but not
  scope-neutral.
* **Strictly smaller alternative (2a′):** delete only the **false universal**, i.e. the sentence spanning
  **L249–251a** (*"**Authority citation form.** Where a derived fact's authority is a table, that authority
  is cited by the table's **stable identity** (`TABLE-NODES`…`TABLE-VERIFICATION-CHECKS`, §17), and that
  identity **is** authority."*), and let the paragraph begin at L251b *"An inline **section number** …"*.
  This removes exactly the `CV6-3-F1` blocker, **preserves** the navigational-prose rule and the §4.3
  prose-set sentence (L253–255), and leaves **§17 L1464–1466 untouched** — shrinking the change set to
  26 identity lines + 3 lines in §3.3 and eliminating the dangling pointer entirely.

RB7 recommends **2a′** as the smaller, rule-preserving edit; if the parent keeps 2a, edit 2b is
**mandatory**, not optional.

### 6.4 `OUT_OF_SCOPE_ITEMS_AT_RISK`

```
closeout §5 non-blocking items made false:                      NONE
out-of-scope named surfaces at risk:                            exactly one —
  §17 prose pointer "in the sense §3.3 states" (L1464–1465),
  which is false under full-paragraph deletion and must be
  repaired in the same edit; under alternative 2a′ it is not at risk.
  (Its companion rule, §3.3 L251–252, is deleted by 2a but that is
   the edit's own subject, not an out-of-scope surface.)
```

---

## 7. Envelope

```
RB7_VERDICT                     = PARTIALLY_REPRODUCED
FREEZE_IDENTITY                 = commit 70ed8b67437a562d4fbe57193b1e3929822c6db6 /
                                  blob 93f334a07625a6ef74082c7c14b2ea156d36e969 /
                                  sha256 d3b6832797bf9232237c4f87a44e9a3cee5caf1fe0bf4531e61c6d093323029f /
                                  1501 lines (143785 bytes) — all four reproduced exactly at
                                  lane base a7cbe6abda0e7d2960fe9c3d93bd6f7703e44734
DISPOSITION_REPRODUCED          = GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_NOT_CERTIFIED (closeout L8, L29)
IDENTITY_SURFACES_TO_CHANGE     = 26 lines — L1, L3, L6, L7, L8, L9, L12, L13, L15, L16, L17, L18,
                                  L20, L21, L22, L54, L56, L57, L58, L61, L64, L65, L66,
                                  L1310, L1321, L1490
                                  (L10, L11, L62, L63 may stay byte-identical; L23 needs no change)
                                  [instructed 4-literal grep found only 8 of 11 revision-6 hits:
                                   it misses L3, L18, L21 — falsification F-1;
                                   its minimum list also misses L1310, L1321 — falsification F-3]
CHANGE_SET_BOUNDED              = YES — edit 1 = {L1–22, L54–66, L1310, L1321, L1490} identity/predecessor
                                  metadata; edit 2 = {L248|256, L249–255} §3.3 false-universal paragraph
                                  + {L1464–1466} §17 pointer dangled by its deletion. ≤37 lines, four
                                  regions. Zero intersection with A′ (27–28, 112–188),
                                  OD-1(a)-only (112, 129–172), B1 (§8.4 649–696, §8.5 697–708,
                                  §10.2 933–945, constant L665/L935–936, §9.7 888–920), seven-slot
                                  disposition (§8.3 572–648) and P12 (L432), P20 (L442, §9.5 806–876),
                                  V-18 (L1384), predicate/code tables (§5.2 415–463, §13.1 1176–1239),
                                  P22/P23 (L444/L445), Tier-1 gate (§14.2 1256–1307),
                                  TABLE-EDGES (§4.4 332–373)/TABLE-NONEDGES (§4.5 374–389),
                                  §12 (1008–1173), §17 directory rows (1468–1477),
                                  §16.2 closure domains (1430–1447).
OUT_OF_SCOPE_ITEMS_AT_RISK      = §17 prose pointer "in the sense §3.3 states" (L1464–1465) — false
                                  under full-paragraph deletion; must be repaired in the same edit
                                  (or avoided by deleting only L249–251a). Closeout §5 non-blocking
                                  items: NONE made false; §17 directory rows and the
                                  `Section (navigational)` column wording: NOT at risk.
EFFECTIVE_MODEL                 = deepseek-flash / reasoning high / agentProvider deepseek-official —
                                  OBSERVED in this lane's own DSH session descriptor:
                                  agentModel=deepseek-flash, agentReasoningEffort=high,
                                  origin=subagent, delegationDepth=1, mode=continuable,
                                  parentSession=session-7d35666e-50d5-4d4e-9943-9435168c703c;
                                  matches the declared contract, no self-escalation.
NESTED_DELEGATION               = NONE
SPEC_MUTATED                    = NO (REVIEW_ONLY; one file written — this memo)
```

**Honest summary of the verdict.** Every *value* the parent supplied reproduced exactly (freeze
identity, disposition, closeout contents, out-of-scope surface list, and the §17 pointer risk). The
verdict is `PARTIALLY_REPRODUCED` rather than `REPRODUCED` because the instruction's own grep surface and
its minimum-inspection list are **incomplete**: three required self-identity lines (L3, L18, L21) are
invisible to the four instructed literals, two more (L1310, L1321) carry the current spec-writing base as
a *hex* rather than a revision word, and the stated full-paragraph deletion of §3.3 necessarily falsifies
§17's `in the sense §3.3 states` pointer while also removing the only in-spec home of the relocated
"inline section numbers are navigational prose only" rule (`RA6` row 16(c), `CV6-3` A9 row 16).
