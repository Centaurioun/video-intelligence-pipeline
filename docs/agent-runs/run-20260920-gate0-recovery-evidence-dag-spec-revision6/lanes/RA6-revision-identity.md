# Lane `RA6-revision-identity` — revision self-identity, §3.3 authority cells, and §1.1 load-bearing audit

**Mode:** `REVIEW_ONLY`. **No nested delegation.** No spec, authority, runtime or other file was modified.
**Subject (frozen, read-only):** `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`
at base `c25be902fbe5e541b90b56636679bc429693c03f` — blob `c35416c9d6b67418a18cfd504d3307f998dabd74`,
sha256 `ac0867cbe4e7d02cff0fb9121b7e1c579a596c5c6e3ff79101178f84f38b6d92`, 1395 lines (all four
independently re-measured in this lane, see §2).

```
RUN_ID                     run-20260920-gate0-recovery-evidence-dag-spec-revision6
LANE_ID                    RA6-revision-identity
BASE_SHA                   c25be902fbe5e541b90b56636679bc429693c03f   (branch controller/gate0/portfolio-v1)
LANE_BRANCH                agent/run-20260920-gate0-recovery-evidence-dag-spec-revision6/RA6-revision-identity
WORKTREE                   /Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gate0-recovery-evidence-dag-spec-revision6/lanes/RA6-revision-identity
DECLARED_MODEL             deepseek-flash / reasoning high
WRITE_MODE                 REVIEW_ONLY (this one memo; no other path touched)
```

---

## 1. Verdict summary

| # | Claim under test | Verdict |
|---|---|---|
| **F1** | Frozen bytes self-identify as `REVISION 4` while being the revision-5 artifact | **VERIFIED** |
| **F2** | Immediate predecessor is `4addd9c2…`, spec blob `c35416c9…`; predecessor disposition `GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_NOT_CERTIFIED`; no revision-6 self-identity may lawfully appear inside the revision-6 spec | **VERIFIED** (with one precision correction to the word "immediate predecessor") |
| **F3** | §1.1 row 16's universal "the §3.3 echo table's authority cells now cite the stable identifier" | **REFUTED** — false for **4 of 12** cells |
| **F4** | §1.1 is a historical echo whose operative rules already live in normative sections, with the single exception of the "no changed-section list" history policy | **CONFIRMED with two amendments** — row 16 carries a *second* rule with no other home (section-number status), and row 12 is borderline |
| **F5** | No other section of the document cites §1.1 as authority | **VERIFIED** |

`RA6_VERDICT = REPRODUCED`. Every parent-supplied number reproduced exactly: the 8/4 authority-cell split,
the predecessor commit and blob, the closeout disposition token, and the 1395-line/`ac0867cb…`/`c35416c9…`
triple. One parent phrasing is corrected (F2) and one parent expectation is amended (F4); neither changes
a verdict.

---

## 2. Commands run (exact) and observed output

All commands are read-only over history and repository bytes. `$WT` is the lane worktree; `$SPEC` is the
subject path. No network, no build, no signing, no probe, no install.

### 2.1 Base, blob, sha256, line count

```
$ git -C "$WT" rev-parse c25be902fbe5e541b90b56636679bc429693c03f
c25be902fbe5e541b90b56636679bc429693c03f
$ git -C "$WT" rev-parse "c25be902…:$SPEC"
c35416c9d6b67418a18cfd504d3307f998dabd74
$ git -C "$WT" cat-file -p "c25be902…:$SPEC" | shasum -a 256
ac0867cbe4e7d02cff0fb9121b7e1c579a596c5c6e3ff79101178f84f38b6d92  -
$ git -C "$WT" cat-file -p "c25be902…:$SPEC" | wc -l
    1395
$ shasum -a 256 "$WT/$SPEC"
ac0867cbe4e7d02cff0fb9121b7e1c579a596c5c6e3ff79101178f84f38b6d92  /…/RA6-revision-identity/docs/…-design.md
$ git -C "$WT" rev-parse "HEAD:$SPEC"
c35416c9d6b67418a18cfd504d3307f998dabd74
```

**Observed:** the lane worktree HEAD carries the frozen spec blob byte-identically; blob, sha256 and line
count match the contract exactly. **No spec drift in this lane.**

### 2.2 Predecessor identity and the spec-blob boundary

```
$ git -C "$WT" cat-file -p c25be902… | head -2
tree b345cdb0aa156312c5efb1ac1c59515118172ebc
parent 4addd9c26fa98a7fbb544a44d541967c084a3b42
$ git -C "$WT" log -1 --format='%H %s' 4addd9c2…
4addd9c26fa98a7fbb544a44d541967c084a3b42 gate0(spec-r5): surgical remediation of MB-C1 and FV2-B1 - spec freeze
$ git -C "$WT" diff --stat 4addd9c2… c25be902… -- "$SPEC"
(empty — the spec is byte-identical between the two commits)
$ git -C "$WT" log --oneline 4addd9c2…..c25be902…
c25be902 gate0(spec-r5): final certification wave CV1-CV4 - NOT_CERTIFIED
$ git -C "$WT" log --oneline -3 -- "$SPEC"
4addd9c2 gate0(spec-r5): surgical remediation of MB-C1 and FV2-B1 - spec freeze
b3056550 gate0(spec): revision 4 final freeze and normalization closeout - AG1_CERTIFIED
3dd8e16e gate0(spec): revision 4 wave-4 remediation - FX1 non-blocking items applied; fifth freeze
```

**Observed:** `4addd9c2` is both `c25be902`'s parent **and** the last commit that modified the spec bytes;
`c25be902` adds run evidence only (the certification closeout and four lane memos, `5 files changed,
2529 insertions(+)`). Both commits resolve `$SPEC` to `c35416c9…`.

### 2.3 Predecessor disposition

```
$ grep -n 'PRIMARY_DISPOSITION' docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision5/certification-closeout.md
7:PRIMARY_DISPOSITION = GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_NOT_CERTIFIED
$ sed -n '17,22p' …/certification-closeout.md
SPEC_FREEZE_COMMIT   4addd9c26fa98a7fbb544a44d541967c084a3b42
SPEC_BLOB            c35416c9d6b67418a18cfd504d3307f998dabd74
SPEC_SHA256          ac0867cbe4e7d02cff0fb9121b7e1c579a596c5c6e3ff79101178f84f38b6d92
SPEC_LINES           1395
PRE_REMEDIATION       blob dc5c2a33dec4766c20cdade384066cb6f838a4ba · 1328 lines · subject b3056550…
TOUCHED SECTIONS      §1.1 §3.1 §4.2 §5.2 §8.7 §9.4 §9.5 §10.4 §12.5 §13.1 §14.2   (exactly 11)
```

### 2.4 Revision self-reference inventory

```
$ grep -nE 'revision[ -]?5|REVISION 5' "$SPEC"
(none)
$ grep -ciE 'revision' "$SPEC"
74
$ grep -nE '^#{1,4} ' "$SPEC" | head -3
1:# Gate-0 Recovery **Evidence DAG** — Design Specification — **REVISION 4**
34:## 1. Authority, revision identity, and scope
45:### 1.1 What revisions 3 and 4 change
$ sed -n '6p;15,18p' "$SPEC"
**Revision identity:** **REVISION 4** — the spec-representation normalization of revision 3. Supersedes
**Spec-writing base SHA:** revision 4 was written against base
`7a1f75d92df8e460745134fb5a178f6f07452078`; revision 3 was written against
`d6a3b10852dfcaf0ac9cfe6a460152fe809b1cf1`. The two bases are distinct, and a revision-3 measurement is
**not** silently attributed to the revision-4 base.
```

### 2.5 No self-identity hash inside the frozen artifact

```
$ for t in c35416c9 ac0867cb 4addd9c2 c25be902 1395; do printf '%-10s : ' "$t"; grep -c "$t" "$SPEC"; done
c35416c9   : 0
ac0867cb   : 0
4addd9c2   : 0
c25be902   : 0
1395       : 0
$ grep -oE '[0-9a-f]{40}' "$SPEC" | sort -u
1454b464… (historical recovery design blob)   1c0bc3e9… (revision-2 spec blob)
7778b5cf… (revision-3 spec blob)              7a1f75d9… (revision-4 spec-writing base)
c0b665d7… (CANONICAL_CONTRACTS blob)          d6a3b108… (revision-3 spec-writing base)
e551bec3… (canonical main)                    f0d070f6… (C² rev-6 blob)
f6b89017… (rev-9 plan blob)                   37ad082b… / 76393105… (rev-2 / rev-3 sha256 prefixes)
7620baf7… / c6e5d058… (measured fixture digests)
```

**Observed:** every 40-hex literal is a **predecessor** or an **external authority** identity. The
artifact records revision-2's and revision-3's frozen identities but records **no** identity of itself
(revision-4's `dc5c2a33`/`b3056550` and revision-5's `c35416c9`/`4addd9c2` are all absent).

### 2.6 §3.3 authority-cell enumeration (mechanical)

```
$ awk 'NR>=221 && NR<=232' "$SPEC" | awk -F'|' '{q=$2;a=$4;gsub(/^[ \t]+|[ \t]+$/,"",q);gsub(/^[ \t]+|[ \t]+$/,"",a);
  if (a ~ /TABLE-[A-Z0-9-]+/) {n++; printf "STABLE   %-38s -> %s\n",q,a} else {m++; printf "NOT      %-38s -> %s\n",q,a}}
  END {printf "\nCITES STABLE ID = %d ; DOES NOT = %d ; TOTAL = %d\n",n,m,n+m}'
STABLE   Nodes                                  -> row count of `TABLE-NODES` (§3.1)
NOT      Conditional nodes                      -> §3.2
STABLE   Stages                                 -> row count of `TABLE-STAGES` (§4.1)
NOT      Sub-stages                             -> row count of the §4.2 sub-stage table
NOT      Rank groups                            -> distinct ranks in §4.3
STABLE   Dependency edges                       -> row count of `TABLE-EDGES` (§4.4)
STABLE   Declared non-edges                     -> row count of `TABLE-NONEDGES` (§4.5)
STABLE   Predicates                             -> row count of `TABLE-PREDICATES` (§5.2)
STABLE   Distinct failure codes                 -> row count of `TABLE-CODES` (§13.1)
STABLE   Verification checks                    -> row count of `TABLE-VERIFICATION-CHECKS` (§15)
STABLE   Tier-1 gate rows                       -> row count of `TABLE-TIER1-GATE` (§14.2)
NOT      Load-bearing machine-readable tables   -> row count of the table directory in §17 (…)
CITES STABLE ID = 8 ; DOES NOT = 4 ; TOTAL = 12
```

### 2.7 §1.1 shape, inbound citations, and rule-home probes

```
$ awk 'NR>=49 && NR<=64' "$SPEC" | grep -c '^|'
16
$ awk 'NR>=49 && NR<=64' "$SPEC" | grep -oE '^\| \*?\*?[0-9]+' | tr -d '|* ' | tr '\n' ' '
1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16
$ grep -nE '§ ?1\.1|section 1\.1' "$SPEC"
(none — the string "§1.1" occurs nowhere in the spec; the only "1.1" is the heading itself at line 45)
$ sed -n '45,64p' "$SPEC" | shasum -a 256
2aeb102d5707dc04c87902912bec46a58dad5e2de7d77796e703a752f8dd3d1b  -
$ git grep -n '§1\.1' -- . | wc -l
282  (across 14 directories: 13 under docs/agent-runs/**, plus docs/audits — all descriptive
      run evidence or historical closeout prose, none a normative citation; see F5)
$ git grep -ln '§1\.1' -- . | grep -v '^docs/agent-runs/' | sort
docs/audits/2026-09-13-stage-b-c2-b1-b2-b3-architecture-review-revision-2.md   (different document's §1.1)
docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-normalization-closeout.md
docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-remediation-closeout.md
$ grep -n 'V-24' "$SPEC"
61:| 13 | `V-24`'s completeness domain was doubly and incompatibly defined …    <-- sole occurrence, in §1.1
$ grep -n 'P5b' "$SPEC" | head -2
387:| **P5b** | **Post-seal identity home.** `S10` records `B`'s commit SHA, `B`'s tree SHA …
$ awk 'NR>=1172 && NR<=1194' "$SPEC" | grep -inE 'payload|transform' 
(no payload/transformation row in TABLE-TIER1-GATE)
$ grep -noE '.{0,150}navigational.{0,150}' "$SPEC"
64:…(section numbers remain beside them as navigational prose, which is permitted because they are not authority)…
1363:| Stable table id | Table | Section (navigational) |
```

### 2.8 Effective model (runtime-observable)

```
$ env | grep -iE 'DSH_|MODEL|REASON'
DSH_HOME=/Users/yusuf/.dsh
DSH_SESSION_ID=d7b719ae-798c-431a-bd1b-2d06fa84234c
DSH_SHELL=1
DSH_WEB_URL=http://127.0.0.1:3080
$ head -30 /Users/yusuf/.dsh/settings.yaml
agent-default-model:
  provider: deepseek-official
  model: deepseek-flash
  reasoningEffort: high
$ zstdcat /Users/yusuf/.dsh/sessions/--Users-yusuf-Repos-video-intelligence-pipeline-gate0--/d7b719ae-…/session.v3.jsonl.zstd | head -3
{"type":"session","version":3,"id":"d7b719ae-…","parentSession":"session-7d35666e-50d5-4d4e-9943-9435168c703c",
 "origin":"subagent","delegationDepth":1,"agentPreset":"standard"}
{"type":"subagent/descriptor","seq":0,"data":{"mode":"continuable","provider":"spawn",
 "label":"RA6 revision identity lane","agentProvider":"deepseek-official",
 "agentModel":"deepseek-flash","agentReasoningEffort":"high"}}
$ zstdcat … | grep -oE '"(agentModel|agentReasoningEffort|reasoningEffort|model)":"[^"]*"' | sort | uniq -c
   1 "agentModel":"deepseek-flash"
   1 "agentReasoningEffort":"high"
  22 "model":"deepseek-flash"
   1 "reasoningEffort":"high"
```

**Observed:** the lane's own session metadata names `deepseek-flash` / `high`, the parent session id
matches the contracted parent, `delegationDepth: 1`, and `origin: subagent`. `EFFECTIVE_MODEL` below is
therefore **observable and verified**, not inferred from the spawn contract.

---

## 3. Findings

### F1 — Stale revision self-identity — **VERIFIED**

The frozen revision-5 bytes present themselves as **`REVISION 4`** in three places, and the section that
carries the revision narrative is scoped to *"revisions 3 and 4"*:

| Line | Text | Class |
|---|---|---|
| **1** | `# … Design Specification — **REVISION 4**` | **CURRENT-REVISION SELF-IDENTITY — STALE** |
| **6–10** | `**Revision identity:** **REVISION 4** — the spec-representation normalization of revision 3. Supersedes revision 3, whose frozen 1251-line identity was blob 7778b5cf…` | **CURRENT-REVISION SELF-IDENTITY — STALE** (the revision-3/2 fragment is historical) |
| **15–18** | `**Spec-writing base SHA:** revision 4 was written against base 7a1f75d9…` … `a revision-3 measurement is **not** silently attributed to the revision-4 base` | **CURRENT-REVISION SELF-IDENTITY — STALE** (labels *and* base) |
| **26** | `**Status:** GATE0_RECOVERY_EVIDENCE_DAG_SPEC_REVISION_DRAFT` | CURRENT-SELF, **unnumbered** — not falsified by the stale label |
| **45** | `### 1.1 What revisions 3 and 4 change` | **CURRENT-REVISION SELF-IDENTITY — STALE heading scope** |
| **34** | `## 1. Authority, revision identity, and scope` | NAVIGATIONAL |
| **42** | `…byte-unchanged by revision 4…` | HISTORICAL |
| **47** | `| # | Revision-2 defect (… are **revision-2** self-references …) | Revision-3 disposition (… **revision-3**) |` | HISTORICAL / NAVIGATIONAL |
| **50–63** | §1.1 rows 1–15 — every row names `revision 2`/`revision 3`/`revision 1` as its subject | HISTORICAL |
| **64** | §1.1 row 16 — `**Revision 4 only.**` | HISTORICAL |
| **69, 101, 103, 105, 117, 141, 164, 201, 389, 418, 436, 547, 556, 666, 1004, 1014, 1018, 1068, 1112, 1281, 1308, 1318, 1322, 1349, 1378, 1381** | `this revision` / `this revision's` — unnumbered self-reference | CURRENT-SELF, **unnumbered** |
| **128, 130, 133** | `…a new specification revision` / `revision-2 history` | POLICY / HISTORICAL |
| **137, 138, 1284** | `the revision-9 plan` | **EXTERNAL** — the rev-9 *implementation plan*, not a spec revision |
| **150, 269, 288, 297, 602, 1023, 1067, 1119, 1120, 1125, 1132, 1207, 1218, 1290, 1336, 1382, 1383** | revision-1/2/3/4 bases, certifiers, instruments, deltas | HISTORICAL |

```
REVISION-5 SELF-IDENTITY STRINGS IN THE FROZEN BYTES      0
NUMBERED CURRENT-REVISION SELF-IDENTITY SITES             4   (lines 1, 6, 15, 45)
```

**Conclusion:** the artifact is the revision-5 freeze (its bytes were last written by
`4addd9c2 … gate0(spec-r5): surgical remediation of MB-C1 and FV2-B1 - spec freeze`) yet carries no
revision-5 label anywhere. This independently reproduces the revision-5 closeout's own §4.3
`CV4-BLK-1` record (`SPEC_SELF_IDENTITY_STALE`) and the parent's adjudication of it as a confirmed
record-identity finding.

### F2 — Revision-5 predecessor identity — **VERIFIED, with one precision correction**

```
PREDECESSOR COMMIT   4addd9c26fa98a7fbb544a44d541967c084a3b42   ("gate0(spec-r5): … spec freeze")
PREDECESSOR BLOB     c35416c9d6b67418a18cfd504d3307f998dabd74
DISPOSITION          GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_NOT_CERTIFIED   (closeout line 7)
CLOSEOUT PATH        docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision5/certification-closeout.md
```

Two facts the parent's phrasing compresses, both stated for exactness:

1. **"Immediate predecessor" is exact for the *spec blob*, and also for git ancestry** —
   `c25be902`'s parent *is* `4addd9c2`. But `4addd9c2` and the frozen base `c25be902` carry the
   **same** spec blob. The `<commit>` that identifies the revision-5 *specification bytes* is
   `4addd9c2`; `c25be902` is the revision-5 *turn-close* commit and adds run evidence only
   (`git diff --stat 4addd9c2 c25be902 -- $SPEC` is empty). A replacement text that names
   `4addd9c2` as the revision-5 subject commit is correct; a reader must not conclude the two
   commits' spec content differs.
2. **The predecessor disposition is `NOT_CERTIFIED`, and the spec's own `Status` token does not
   record it.** Both are consistent: the disposition lives in the run closeout, not in the frozen
   artifact — which is the correct arrangement, and must be preserved by the replacement (the
   successor must cite the closeout *by path*, not absorb its disposition as a spec constant).

**No revision-6 identity may lawfully appear inside the revision-6 spec — VERIFIED as a property of this
document's own rules and of the frozen bytes:**

* the document's fixed-point rule is normative at **§3.1** (`No path inside `S7`'s tree records `S7`'s own
  SHA, and no path inside `B`'s tree records `B`'s own SHA or `B`'s tree SHA: such an artifact would have
  to contain the hash of the commit or tree containing it, which has no fixed point.`) and restated at
  **§8.6** (`This is the `MB-5` rule: **no path inside commit `B` may contain `B`'s own commit SHA, `B`'s
  own tree SHA, or a blob id that only becomes known after `B` exists**`);
* empirically the revision-5 freeze already obeys it — `c35416c9`, `ac0867cb`, `4addd9c2`, `c25be902`
  each occur **0** times in the frozen spec (§2.5). Revision 6's own commit, blob, sha256 and line count
  are likewise unknowable while its bytes are being written, so recording them inside it is both unlawful
  and unrealizable. Recording the **predecessor's** identity is lawful and is already the document's
  convention (revision-2 and revision-3 frozen identities are recorded at lines 8 and 12).

### F3 — §1.1 row 16's "authority cells now cite the stable identifier" — **REFUTED**

Row 16 (line 64) asserts, as a universal over the §3.3 table:

> …the §3.3 echo table's authority cells now cite the stable identifier…

Mechanical enumeration of all twelve `Authority for the echo` cells (§2.6):

```
CITES A STABLE TABLE IDENTIFIER (i)                    8
DOES NOT CITE A STABLE TABLE IDENTIFIER (ii)           4
TOTAL                                                 12
```

| # | Quantity | Authority cell | Class | Note |
|---|---|---|---|---|
| 1 | Nodes | row count of `TABLE-NODES` (§3.1) | (i) | |
| 2 | Conditional nodes | §3.2 | **(ii)** | prose-set authority; **excused** by §3.3's preamble |
| 3 | Stages | row count of `TABLE-STAGES` (§4.1) | (i) | |
| 4 | Sub-stages | `row count of the §4.2 sub-stage table` | **(ii)** | **unexcused** — §17 line 1366 assigns that table `TABLE-STAGES` ("the stage table **and the sub-stage table**"), so the identifier exists and is not cited |
| 5 | Rank groups | `distinct ranks in §4.3` | **(ii)** | prose-set authority; **excused** by §3.3's preamble |
| 6 | Dependency edges | row count of `TABLE-EDGES` (§4.4) | (i) | |
| 7 | Declared non-edges | row count of `TABLE-NONEDGES` (§4.5) | (i) | |
| 8 | Predicates | row count of `TABLE-PREDICATES` (§5.2) | (i) | |
| 9 | Distinct failure codes | row count of `TABLE-CODES` (§13.1) | (i) | |
| 10 | Verification checks | row count of `TABLE-VERIFICATION-CHECKS` (§15) | (i) | |
| 11 | Tier-1 gate rows | row count of `TABLE-TIER1-GATE` (§14.2) | (i) | |
| 12 | Load-bearing machine-readable tables | `row count of the table directory in §17` | **(ii)** | **unexcused** — the §17 directory is a table but carries no stable identifier of its own |

**The four cells that do not are:** `Conditional nodes`, `Sub-stages`, `Rank groups`, and
`Load-bearing machine-readable tables`. Two of those (`Conditional nodes`, `Rank groups`) are excused by
§3.3's own preamble; **two (`Sub-stages`, `Load-bearing machine-readable tables`) are not excused under any
reading**. A universal prose claim falsified by two counter-examples (four, if the preamble's excuse is not
read into row 16) — the same `FALSE_CLAIM` species as `MB-C1`, located in the `MB-C1` row itself.

This reproduces, independently and with the same 8/4 split, the revision-5 closeout §4.2
(`CV4-BLK-2` / `CV3-F1`) and the parent's own count. **Verdict: REFUTED.**

### F4 — Load-bearing audit of §1.1 — **expectation CONFIRMED, with two amendments**

§1.1 is `### 1.1 What revisions 3 and 4 change` (line 45) followed by a 16-row table (lines 47–64); the
region hash is `2aeb102d…` (§2.7). Every row's operative rule was traced to a normative home:

| Row | Operative normative rule | Normative home (section / predicate / table id) | Only in §1.1? |
|---|---|---|---|
| 1 | `OD-1(a)`-only; no live `OD-1(b)` branch, selector, resolver, delta; preserved by reference only | **§2.2** ("`OD-1(a)`-only is a structural property of this revision, not a promise", 4 enumerated points); **§3.2**; `TABLE-NODES` | No |
| 2 | The design authority is the durable ruling record at the §7.2 authority path | **§2.2** ("That record is this revision's design authority"); **§7.2**; **§1 authority table**; **§10.4** | No |
| 3 | Privacy minimization stated once; the "no team identifier" claim is false and forbidden | **§12.4** ("THE NORMATIVE PRIVACY RULE — stated once, here"); **§12.5**; **§12.6**; `P13` | No |
| 4 | Declared counts are derived echoes; each re-derived by its own count-bearing check | **§3.3** (normative preamble); **§15** `V-1`/`V-2`/`V-3`/`V-4`/`V-6`/`V-8`/`V-11`/`V-13`/`V-14`/`V-15` | No |
| 5 | `generation_applicability` (and 5 sibling tokens) may not exist as a field; no applicability concept | **§2.2** item 3; **§7.4**; **`V-18`** | No |
| 6 | All authority values verifier-derived; `S3` may only echo; mismatch fails closed | **§7.1**; **§7.3**; **§7.4**; **`P1`**/`P2`; `AUTHORITY_ECHO_MISMATCH` in `TABLE-CODES` | No |
| 7 | `B`'s commit SHA, `B`'s tree SHA and post-hoc blob ids may not appear inside `B`'s own tree | **§8.6** ("This is the `MB-5` rule: …"); **§8.2**; **`P5b`** (§5.2); **`V-16`** | No |
| 8 | The payload→`S8` transformation is `NON_LOAD_BEARING`; no gate row names it | **§8.4** (classification + 4 bullets); **§14.2** verified to contain no such row; §8.7 | No |
| 9 | `GENERATION_SCOPED_ONLY` is proved structurally, never by a literal `grep` | **§12.4** ("Structural vocabulary proof (`MB-7`)", 3 numbered instruments + deletion of the revision-2 grep) | No |
| 10 | The `LC_CODE_SIGNATURE` **region** ends at EOF; the superblob does not; 13,216 zero-padding bytes carry no evidence | **§8.2** ("Superblob structure, measured and stated exactly"); **§10.5** forbidden sentence | No |
| 11 | The retained index carries `(type, offset)` only; lengths are derived | **§8.2** ("Superblob index format, measured and stated exactly"); **§10.5** | No |
| 12 | Mutable repository-wide file/byte counts belong to run evidence, not normative text | **no dedicated normative home.** Nearest: **§17**'s analogous line-count discipline ("recorded there and in the turn's closeout, and is deliberately **not** asserted here") and **§3.3**'s single-home rule (which covers *table-derivable* facts only) | **BORDERLINE** |
| 13 | `V-24` is replaced by exactly two enumerated deterministic closure domains with a declared normalization key | **§16.2** (`PRIOR_MATERIAL_SET` / `CURRENT_REMEDIATION_SET`, membership check, normalization key) | No |
| 14 | Privacy guarantee's scope stated exactly once; `HISTORICAL_AUDIT_PRIVACY_RESIDUAL`; no history rewrite; forward placeholder rule | **§12.6** (scope sentence; residual; "Forward rule, binding from the remediation turn onward") | No |
| 15 | `S13` has a named consumer; §16's table accounting is correct; no verification row matches itself | **§3.1** + `TABLE-NODES` `S13` row ("the tracked run ledger and later audits (by path)"); **§15** `V-20` (self-cell exclusion clause, present); **§16**/`TABLE-VERIFICATION-CHECKS` | No |
| **16** | **(a)** Every derived fact has one authoritative home; load-bearing tables carry stable ids; derivable values are not restated without a named re-deriving check | **§3.3**; **§17** table directory (`TABLE-NODES`…`TABLE-VERIFICATION-CHECKS`) | No |
| **16** | **(b)** *"this revision maintains **no** changed-section list at all: the exact file/section change history is Git history, read from the commit range itself, and is deliberately **not** restated normatively here"* | **NONE — §1.1 row 16 is the only home** | **YES (row 16b)** |
| **16** | **(c)** *"…section numbers remain beside them as navigational prose, **which is permitted because they are not authority**"* | **NONE — §1.1 row 16 is the only home.** `navigational` occurs only at line 64 (§1.1) and line 1363 (§17's column header `Section (navigational)`, which labels one column and states no rule). `not authority` occurs **only** at line 64 | **YES (row 16c)** |

```
PARENT EXPECTATION ("single exception = the no-changed-section-list history policy")
  VERDICT: CONFIRMED as far as it goes, but the exception is UNDERCOUNTED BY ONE.

LOAD-BEARING RULES WITH §1.1 AS THEIR ONLY HOME
  16b  history policy (no changed-section list; exact history is Git + run evidence)   <- expected
  16c  section-number status (inline section numbers are navigational prose, NOT authority)  <- NOT expected
  12   mutable repository-wide statistics placement convention                          <- BORDERLINE
```

**Amendment 1 (row 16c).** The sentence that inline `§N.N` pointers are *"navigational prose, … not
authority"* is a live interpretation rule, not history: it is what lets a mis-targeted or dangling section
pointer be classified as non-blocking. It is exercised as an authority by the revision-4 certification
evidence (`FV3-record-honesty-counts-references` classifies two mis-targeted pointers as non-blocking
"under §1.1-16/§17's declared rule"). **If §1.1's table is deleted without relocating this sentence, the
rule silently ceases to exist**, and nothing else in the document states it. This is a real, if narrow,
rule loss — not a cosmetic one.

**Amendment 2 (row 12).** Row 12's deontic residue ("repository-wide statistics … belong to the run
ledger/audit") has no normative section as home. It is not a predicate, gate row, code or check, and it is
principally a report of a completed deletion (`MB-10 closed by deletion`), so it is **borderline** rather
than load-bearing in the row-16 sense. It is recorded so the parent can decide whether to fold a one-line
version into the §17 companion edit. **No other row of §1.1 carries an operative rule that exists only in
§1.1.**

### F5 — No inbound authority citation of §1.1 — **VERIFIED**

```
$ grep -nE '§ ?1\.1|section 1\.1' "$SPEC"
(none)      # the literal "§1.1" occurs nowhere in the specification
$ grep -nE '^### 1\.1' "$SPEC"
45:### 1.1 What revisions 3 and 4 change      # the only "1.1" in the document is the heading itself
$ grep -n '§1 (' "$SPEC"
1284:| V-21 | … the four immutable authorities of §1 (…) … the §1 blobs |   # cites §1, not §1.1
```

Repo-wide, `git grep -n '§1\.1'` returns **282** matching lines in 14 directories: 13 under
`docs/agent-runs/**` (prior-turn lane memos and closeouts) plus `docs/audits`. Every one is descriptive
run evidence or history rather than a normative citation of *this* document's §1.1:

* the `docs/agent-runs/**` hits *describe* §1.1 (and two of them — `FV3-record-honesty-counts-references`
  and `FV2-s8-s9-seal-privacy-artifact-homes` — treat its "navigational prose" clause as interpretive
  authority, per F4 Amendment 1);
* `docs/audits/2026-09-13-stage-b-c2-b1-b2-b3-architecture-review-revision-2.md:96` refers to **a different
  document's** §1.1 (`§1.1(4)`, the Stage-B C² specification);
* `docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-normalization-closeout.md` and
  `…-spec-remediation-closeout.md` are historical closeouts that *record edits to* §1.1.

**No normative document cites this specification's §1.1 as authority.** §1.1 is therefore safe to replace
wholesale, subject to the F4 Amendments 1–2 relocations.

### F6 — Minimum safe §1.1 replacement — proposal (see §4)

The replacement must (a) carry the current revision label into the artifact, (b) bind the artifact to its
predecessor's frozen identity, (c) cite the predecessor's non-certification **by path** rather than
absorbing it as a spec constant, (d) preserve the history policy verbatim in effect, (e) preserve prior
defect records by reference, and (f) introduce **no** new falsifiable universal and **no** self-identity
hash. It must also not regress `MB-C1` (no changed-section enumeration may reappear) and not regress
`FV1-B1` (no exhaustive claim about changed sections).

---

## 4. Proposed minimum §1.1 replacement

Replace lines **45–64** of the revision-6 specification (heading + 16-row table) with the block below. The
number `1.1` and its position before `### 1.2 Scope` are retained, so no renumbering and no cross-reference
repair is required.

```markdown
### 1.1 Revision identity and predecessor

**Current revision.** This document is **REVISION 6** of the Gate-0 recovery Evidence-DAG design
specification. It supersedes revision 5.

**Immediate predecessor.** Revision 5, whose subject commit is
`4addd9c26fa98a7fbb544a44d541967c084a3b42` and whose frozen specification blob is
`c35416c9d6b67418a18cfd504d3307f998dabd74`, sha256
`ac0867cbe4e7d02cff0fb9121b7e1c579a596c5c6e3ff79101178f84f38b6d92`, 1395 lines. That commit is the
last commit that changed this specification's path; the commit that closes the revision-5 turn carries
the identical blob and adds run evidence only.

**Predecessor disposition.** Revision 5 was **not certified**. Its certification closeout,
`docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision5/certification-closeout.md`,
records `GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_NOT_CERTIFIED`, with
`SPEC_READY_FOR_WRITING_PLANS = NO` and `IMPLEMENTATION_AUTHORIZED = NO`. This revision claims no
certification inherited from that disposition, and the disposition is cited here by path rather than
restated as a constant of this specification.

**This revision's own identity is recorded forward.** This revision's commit, blob and line count are
assigned after its bytes are frozen and therefore cannot appear inside it (§3.1, §8.6); they are recorded
forward in this turn's run ledger and closeout.

**History policy.** This specification maintains **no changed-section list**. The exact file/section
change history is Git history and the turn's own run evidence (run ledger and closeout), read from the
commit range itself, and is deliberately **not** restated normatively here.

**Historical defect records are preserved by reference.** The defect records and dispositions of prior
revisions — including the revision-2/3/4 findings, the `MB-1`…`MB-13` and `MB-A`…`MB-H` families, the
prior-findings coverage of §16, §16.1 and §16.2, and the durable design ruling of §2.2 — are
**preserved by reference** in the run ledgers and closeouts of those turns and in the finding-coverage
tables of §16. They are **non-normative history**: they are not reproduced here, not rewritten, and must
not be re-admitted as executable structure without a new owner ruling and a new specification revision
(§2.2, §12.6).
```

### 4.1 Required companion edits (not part of §1.1)

The replacement alone leaves two defects standing; both should land in the same edit:

1. **Stale self-identity outside §1.1 (blocking coherence — F1).** Line **1** (`… — **REVISION 4**`)
   and lines **6–18** (`**Revision identity:** **REVISION 4** …`; `**Spec-writing base SHA:** revision 4
   was written against base 7a1f75d9…`) must be updated to `REVISION 6` and to revision 6's own
   spec-writing base. If §1.1 says `REVISION 6` while the H1 and revision-identity prose say
   `REVISION 4`, the artifact is **internally contradictory** and strictly worse than the frozen state.
   *Minimum* form: change the three numbered labels and the base SHA; keep the historical
   revision-3/revision-2 identity sentences as history. Do **not** insert revision 6's own commit or
   blob (F2).
2. **Relocate the section-number-status rule (rule-loss guard — F4 Amendment 1).** §1.1 row 16 is
   currently the only home for *"section numbers remain beside them as navigational prose, which is
   permitted because they are not authority."* Insert one sentence at **§17**, beside the existing
   `Section (navigational)` column header:

   > Inline `§N.N` pointers are **navigational prose, not authority**: the authority for a table is its
   > stable identifier, and a mis-targeted or non-resolving section number is not a normative defect.

3. **Optional (F4 Amendment 2).** If the parent wants zero rule loss on row 12, add to the same §17
   insertion: *"Mutable repository-wide file/byte statistics are run evidence, not normative content of
   this specification."*

### 4.2 Why this replacement is safe

* **No inbound citations break** (F5: zero `§1.1` references anywhere in the spec).
* **`MB-C1` cannot regress**: the block contains no changed-section enumeration and claims none.
* **`FV1-B1` cannot regress**: the history policy is stated as a policy about *this specification's*
  text, which is exactly the reading the revision-5 parent adjudication confirmed as true of the frozen
  bytes — and it is now phrased so that the run ledger/closeout's touched-section record is explicitly
  *permitted* rather than left in ambiguity.
* **No falsifiable universal**: the only universal-style sentence ("no changed-section list") binds the
  specification's own text and is verifiable by inspection; the §3.3 cell claim (F3) is **deleted**, not
  re-worded.
* **No fixed-point violation**: only the predecessor's identity is recorded; revision 6's own identity is
  explicitly deferred forward.
* **Rule loss is prevented** by the §4.1(2) companion edit, without which one live interpretation rule
  would disappear silently.

---

## 5. Envelope

```
RA6_VERDICT                          = REPRODUCED
LOAD_BEARING_RULE_ONLY_IN_1_1        = 16
LOAD_BEARING_RULE_ONLY_IN_1_1_NOTE   = row 16 carries TWO such rules: (16b) the no-changed-section-list
                                       history policy (the parent's expected exception) and (16c) the
                                       "inline section numbers are navigational prose, not authority"
                                       rule, whose only other textual trace is §17's column label
                                       "Section (navigational)". Fixing §1.1 without relocating 16c
                                       silently deletes a live interpretation rule -> see §4.1(2).
LOAD_BEARING_RULE_ONLY_IN_1_1_BORDERLINE = row 12 (documentation-placement convention: mutable
                                       repository-wide statistics belong to run evidence, not normative
                                       text; no predicate/check/gate; nearest analogue §17 line 1349-1357)
FALSE_UNIVERSAL_RECORDED             = YES   (row 16: 8 of 12 §3.3 authority cells cite a stable id; 4 do not)
PREDECESSOR_COMMIT                   = 4addd9c26fa98a7fbb544a44d541967c084a3b42
PREDECESSOR_SPEC_BLOB                = c35416c9d6b67418a18cfd504d3307f998dabd74
PREDECESSOR_SPEC_SHA256              = ac0867cbe4e7d02cff0fb9121b7e1c579a596c5c6e3ff79101178f84f38b6d92
PREDECESSOR_DISPOSITION              = GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_NOT_CERTIFIED
FROZEN_H1_LABEL                      = REVISION 4     (stale; artifact is the revision-5 freeze)
REVISION_5_SELF_IDENTITY_STRINGS     = 0
SPEC_MODIFIED_BY_THIS_LANE           = NO
NESTED_DELEGATION                    = NONE
EFFECTIVE_MODEL                      = deepseek-flash / reasoning_effort=high  (VERIFIED from this lane's
                                       runtime session metadata: agentModel=deepseek-flash,
                                       agentReasoningEffort=high, origin=subagent, delegationDepth=1,
                                       parentSession=session-7d35666e-50d5-4d4e-9943-9435168c703c;
                                       corroborated by ~/.dsh/settings.yaml agent-default-model)
EFFECTIVE_MODEL_OBSERVABILITY        = OBSERVED
```

**Blocker:** none.
