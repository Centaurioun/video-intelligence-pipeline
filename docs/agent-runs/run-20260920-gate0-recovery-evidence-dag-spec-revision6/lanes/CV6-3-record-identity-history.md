# CV6-3 — Record-identity and history certification memo (REVIEW_ONLY)

**Run:** `run-20260920-gate0-recovery-evidence-dag-spec-revision6`
**Lane:** `CV6-3-record-identity-history`
**Branch:** `agent/run-20260920-gate0-recovery-evidence-dag-spec-revision6/CV6-3-record-identity-history`
**Worktree:** `<lane-root>/run-20260920-gate0-recovery-evidence-dag-spec-revision6/lanes/CV6-3-record-identity-history`
**Mode:** `REVIEW_ONLY` — exactly one file written (this memo). No spec edit, no build, no probe, no network, no dependency install, no nested delegation, no push.
**Model/reasoning contract:** `deepseek-flash` / `high` (see §11 — verified against runtime metadata, not assumed).
**Subject:** `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` at freeze commit `70ed8b67437a562d4fbe57193b1e3929822c6db6`.

---

## 0. Lane identity and freeze identity

```
$ git -C <worktree> rev-parse HEAD
70ed8b67437a562d4fbe57193b1e3929822c6db6            <-- HEAD == freeze commit
$ git -C <worktree> branch --show-current
agent/run-20260920-gate0-recovery-evidence-dag-spec-revision6/CV6-3-record-identity-history
$ git -C <worktree> status --porcelain
                                       <-- clean at start
$ git -C <worktree> log -1 --format='%H%n%an%n%ad%n%s' 70ed8b67437a562d4fbe57193b1e3929822c6db6
70ed8b67437a562d4fbe57193b1e3929822c6db6
Centaurioun
Sun Sep 20 19:15:19 2026 +0300
gate0(spec-r6): revision-6 spec-representation remediation - spec freeze
$ git -C <worktree> log -1 --format='%H %P' 70ed8b67437a562d4fbe57193b1e3929822c6db6
70ed8b67437a562d4fbe57193b1e3929822c6db6 c25be902fbe5e541b90b56636679bc429693c03f
$ git -C <worktree> show --stat --format='' 70ed8b67437a562d4fbe57193b1e3929822c6db6
 .../2026-09-20-gate0-recovery-evidence-dag-design.md | 272 ++++++++++++-------
 1 file changed, 189 insertions(+), 83 deletions(-)
```

Freeze artifact identity (blob read from the freeze commit, and the worktree file confirmed byte-identical to it):

```
$ git -C <worktree> rev-parse 70ed8b67437a562d4fbe57193b1e3929822c6db6:<spec>
93f334a07625a6ef74082c7c14b2ea156d36e969
$ git -C <worktree> rev-parse HEAD:<spec>
93f334a07625a6ef74082c7c14b2ea156d36e969
$ git -C <worktree> ls-tree 70ed8b67437a562d4fbe57193b1e3929822c6db6 <spec>
100644 blob 93f334a07625a6ef74082c7c14b2ea156d36e969	docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
$ wc -l <worktree>/<spec>
1501
$ shasum -a 256 <worktree>/<spec>
d3b6832797bf9232237c4f87a44e9a3cee5caf1fe0bf4531e61c6d093323029f
$ git -C <worktree> status --porcelain -- <spec>     ; git -C <worktree> diff --stat HEAD -- <spec>
                                       <-- both empty: no post-freeze modification
$ git -C <worktree> rev-parse 70ed8b67437a562d4fbe57193b1e3929822c6db6^{tree}
bca782cda93c4f6008d0f0354548d424146db337
```

**FREEZE_COMMIT** `70ed8b67437a562d4fbe57193b1e3929822c6db6` · **SPEC_BLOB** `93f334a07625a6ef74082c7c14b2ea156d36e969` · **SPEC_SHA256** `d3b6832797bf9232237c4f87a44e9a3cee5caf1fe0bf4531e61c6d093323029f` · **SPEC_LINES** `1501`

---

## 1. Assertion adjudications

Verdict summary: **9 of 10 task assertions PASS; assertion 5 (false stable-authority-cell universal) FAILS**, and because that defect is a false/unsatisfiable universal about the very authority cells the revision exists to repair, the lane is `CV6_3_BLOCKED`.

### A1 — Freeze identity — **TRUE**
Commit, blob, sha256 and line count computed independently above; the file is unmodified relative to the freeze commit; the freeze commit touches exactly one path (the spec) and its parent is `c25be902…`, exactly the base named at spec line 15–17 as the revision-6 spec-writing base.

### A2 — Artifact self-identity = REVISION 6, predecessor identity, predecessor disposition — **TRUE**
- H1 (line 1): `# Gate-0 Recovery **Evidence DAG** — Design Specification — **REVISION 6**`.
- Revision-identity prose (line 6): `**Revision identity:** **REVISION 6** — the spec-representation remediation of revision 5.`
- §1.1 A (line 54): `**A. Current revision.** **REVISION 6.**`
- Predecessor (lines 7–9, 56–58): commit `4addd9c26fa98a7fbb544a44d541967c084a3b42`, blob `c35416c9d6b67418a18cfd504d3307f998dabd74`.

Git verification against the revision-5 closeout:

```
$ git -C <worktree> log -1 --format='%H%n%s' 4addd9c26fa98a7fbb544a44d541967c084a3b42
4addd9c26fa98a7fbb544a44d541967c084a3b42
gate0(spec-r5): surgical remediation of MB-C1 and FV2-B1 - spec freeze
$ git -C <worktree> rev-parse 4addd9c26fa98a7fbb544a44d541967c084a3b42:<spec>
c35416c9d6b67418a18cfd504d3307f998dabd74
$ git -C <worktree> cat-file -p c35416c9… | shasum -a 256
ac0867cbe4e7d02cff0fb9121b7e1c579a596c5c6e3ff79101178f84f38b6d92
$ git -C <worktree> cat-file -p c35416c9… | wc -l
1395
$ git -C <worktree> merge-base --is-ancestor 4addd9c2… 70ed8b67… && echo YES
YES
$ git -C <worktree> show 70ed8b67…:docs/agent-runs/…-revision5/certification-closeout.md | grep -n 'SPEC_FREEZE_COMMIT\|SPEC_BLOB\|SPEC_SHA256\|SPEC_LINES\|PRIMARY_DISPOSITION'
7:PRIMARY_DISPOSITION = GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_NOT_CERTIFIED
17:SPEC_FREEZE_COMMIT   4addd9c26fa98a7fbb544a44d541967c084a3b42
18:SPEC_BLOB            c35416c9d6b67418a18cfd504d3307f998dabd74
19:SPEC_SHA256          ac0867cbe4e7d02cff0fb9121b7e1c579a596c5c6e3ff79101178f84f38b6d92
20:SPEC_LINES           1395
```

Predecessor commit, blob, sha256, line count and disposition all match the r5 closeout exactly, and the predecessor commit is an ancestor of the freeze commit. §1.1 C (lines 61–66) records disposition `GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_NOT_CERTIFIED` and names the r5 certification closeout as the durable historical source — both true.

*Evidence note (not a defect).* The predecessor **blob** `c35416c9…` internally self-identifies as `REVISION 4` (`# … — **REVISION 4**`) and contains no occurrence of "revision 5"; its §1.1 is titled "What revisions 3 and 4 change". So "revision 5" is a **turn/label identity**, and r6 binds that label explicitly to commit+blob. That binding is exactly the remedy the r5 closeout itself prescribed:

```
$ git -C <worktree> show 70ed8b67…:<r5 closeout> | sed -n '131,137p'
### 4.3 `CV4-BLK-1` — revision self-identity — **CONFIRMED as a record-identity finding; not independently material**
… the artifact presents itself under a revision label that no longer matches its content, so the
range's own change history has no revision-5 entry and the label is stale. Recorded as a **confirmed
record-identity finding** requiring either a self-identity update or explicit binding of the label to
the blob; it does not by itself change the verdict.
```

r6 performs "explicit binding of the label to the blob". The claim quoted in A2 is therefore true as written, and r6 does not assert what the predecessor's internal H1 said. Recorded as OBS-B (non-blocking) because r6 does not itself surface the REVISION-4 internal label.

### A3 — No self-reference to revision 6's own identity — **TRUE**
Mechanical inventory of every 40-hex and 64-hex string in the frozen document:

```
$ grep -noE '\b[0-9a-f]{40}\b' <spec>        # 14 occurrences, 8 distinct
8:4addd9c26fa98a7fbb544a44d541967c084a3b42
9:c35416c9d6b67418a18cfd504d3307f998dabd74
16:c25be902fbe5e541b90b56636679bc429693c03f
23:e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b
42:c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
43:f0d070f6e34ca107c03c8cfd35b79b246110f4a0
44:f6b89017f61ffc5dce4e6b1f2fe9929b268b353f
45:1454b4649872905ef49d12191ddfaf6e96d0481d
57:4addd9c26fa98a7fbb544a44d541967c084a3b42
58:c35416c9d6b67418a18cfd504d3307f998dabd74
167:f0d070f6e34ca107c03c8cfd35b79b246110f4a0
168:f6b89017f61ffc5dce4e6b1f2fe9929b268b353f
1310:c25be902fbe5e541b90b56636679bc429693c03f
1347:f0d070f6e34ca107c03c8cfd35b79b246110f4a0

$ grep -noE '\b[0-9a-f]{64}\b' <spec>        # 3 occurrences, 2 distinct
665:c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4
704:7620baf7f1883f4778da1f1b4d99d7b54b5e11ccaf15c3c90102d29ef358b8bc
936:c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4
```

Classification of all ten distinct values:

| value | class | where | verification |
|---|---|---|---|
| `4addd9c2…` | **predecessor** (r5 subject commit) | 8, 57 | ancestor of freeze; r5 closeout `SPEC_FREEZE_COMMIT` |
| `c35416c9…` | **predecessor** (r5 spec blob) | 9, 58 | r5 closeout `SPEC_BLOB`; sha256 `ac0867cb…` reproduced |
| `c25be902…` | **base** (r6 spec-writing base = freeze parent) | 16, 1310 | `git rev-parse 70ed8b67…^` = `c25be902…` |
| `e551bec3…` | **authority/state** (canonical `main`) | 23 | `git cat-file -t` = commit |
| `c0b665d7…` | **authority** (`CANONICAL_CONTRACTS.md`) | 42 | `rev-parse HEAD:<path>` MATCH |
| `f0d070f6…` | **authority** (C² rev-6 spec) | 43, 167, 1347 | MATCH |
| `f6b89017…` | **authority** (rev-9 plan) | 44, 168 | MATCH |
| `1454b464…` | **authority** (historical recovery design) | 45 | MATCH |
| `c6e5d058…` | **measured constant** (`sha256(S8_VERIFIER_EXTRACTION_BYTES)`, B1) | 665, 936 | declared normative constant, §10.2 |
| `7620baf7…` | **measured constant** (fixture `SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY`) | 704 | fixture measurement (§8.5) |

Self-identity collision test — all four revision-6 identities are **absent** from the document:

```
$ for h in 70ed8b67437a562d4fbe57193b1e3929822c6db6 \
           93f334a07625a6ef74082c7c14b2ea156d36e969 \
           d3b6832797bf9232237c4f87a44e9a3cee5caf1fe0bf4531e61c6d093323029f \
           bca782cda93c4f6008d0f0354548d424146db337 ; do
    grep -qi "$h" <spec> && echo "COLLISION $h" || echo "ABSENT (good) $h" ; done
ABSENT (good) 70ed8b67437a562d4fbe57193b1e3929822c6db6     # own commit
ABSENT (good) 93f334a07625a6ef74082c7c14b2ea156d36e969     # own blob
ABSENT (good) d3b6832797bf9232237c4f87a44e9a3cee5caf1fe0bf4531e61c6d093323029f  # own sha256
ABSENT (good) bca782cda93c4f6008d0f0354548d424146db337     # own tree
```

No commit SHA, tree SHA, blob id or digest of revision 6 appears. `c25be902…` is the freeze commit's **parent** named as the spec-writing base, which is not the revision's own identity. **TRUE.**

### A4 — Exhaustive changed-section list absent; no enumeration of this revision's changes — **TRUE**
- No manually maintained changed-section list exists, and the document does not claim one does: §1.1 preamble (lines 51–52) states the section "is **not** a change log, and it is **not** an exhaustive defect/change table"; the old r5 §1.1 heading `### 1.1 What revisions 3 and 4 change` and its 16-row table are gone (see A5).
- §1.1 D states the history policy **once**, normatively (lines 68–78), and does not turn it into a counted section list. Elsewhere it is only **referenced**: §17 line 1490 ("§1.1's history policy governs"), §13.1 lines 1235–1236 ("they are **not** a changed-section list"), §17 line 1489 ("**Nothing in this paragraph is a changed-section list**; it names no revision-6 edit").
- Adversarial enumeration sweep: every line in the document containing **≥3** `§N.N` references was extracted (17 lines: 442, 795, 1114, 1368, 1369, 1370, 1372, 1373, 1376, 1378, 1384, 1385, 1387, 1416, 1423, plus none else). Every one is an instrument **domain** enumeration (predicate clause, schema row, `MB-7` proof domain, `V-2`/`V-3`/`V-4`/`V-6`/`V-7`/`V-10`/`V-12`/`V-18`/`V-19`/`V-21` method text, `RC-D` rule, `MC-1` disposition) — **none** purports to list this revision's changed sections. No hit.
- Residual `"in this revision"` sweep. Mechanical grep returns 27 lines. Adjudication of every act-vs-state-sensitive hit:

| line | phrase | adjudication |
|---|---|---|
| 46 | "normative for this revision" | **TRUE** — current artifact |
| 131–133 | "The decisions applied by this revision … That record is this revision's design authority" | **TRUE** — §2.2/§2.3; the DR decisions are applied in this revision's design and the record is its authority. Does not attribute an edit to revision 6 |
| 135 | table header "Application in this revision" | **TRUE** — state framing |
| 147, 171, 194, 231, 427, 456, 474, 595, 604, 752, 1105, 1115, 1119, 1169, 1411 | "this revision" as state | **TRUE** — all are claims about the current artifact's design (no branch, no conditional node, B1 unconditional, no `STANDING` token, phrase not used, etc.) |
| 1421 / 1425 | "Disposition in this revision" / "Structurally eliminated in this revision" (`MC-1`/`MC-3`) | **TRUE as a state claim, FALSE only under an act reading.** The table header frames *disposition in this revision*; the cells state that the machinery does not exist in the current artifact, which is verifiable and true. They do not say "revision 6 eliminated it". Recorded as OBS-E (wording residue, non-blocking) |
| 1310 / 1321 | "this revision's spec-writing base `c25be902…`" | **TRUE** — verified, `c25be902…` = freeze parent |
| 1452 / 1455 | "The target for this revision is 600–900 lines"; "This revision's frozen artifact is longer than that target" | **TRUE** — 1501 > 900 |
| 1490 | "it names no revision-6 edit" | **TRUE** — the §17 paragraph it closes speaks only of revision-2-relative facts and the run ledger |

No residual phrase attributes another revision's change to revision 6. **TRUE.**

### A5 — Old §1.1 table absent; false stable-authority-cell universal — **FAIL (MATERIAL)**

**A5a. The old table is absent, not retitled — TRUE.**

```
$ awk 'NR>=49 && NR<=95' <spec> | grep -n '|'
NO PIPE/TABLE CONTENT IN §1.1  (table absent, not retitled)
$ grep -n 'Revision-2 defect\|Revision-3 disposition\|What revisions' <spec>
NONE (old table and its heading gone)
```

The r5 body read from the predecessor blob confirms what was removed — `### 1.1 What revisions 3 and 4 change` with a 16-row `| # | Revision-2 defect … | Revision-3 disposition … |` table (`git cat-file -p c35416c9… | sed -n '45,71p'`). In r6 §1.1 is prose-only sections A–F; the old heading, the old table header and all 16 rows are deleted, and no successor table of the same shape exists anywhere (`grep -cE '^\| [0-9]+ \| \*\*` in §1.1` = 0).

The misleading universal that lived in old row 16 ("the §3.3 echo table's authority cells now cite the stable identifier") is gone from §1.1, and §1.1 F (lines 86–88) now forbids any section from claiming "every authority cell of any table uses one particular form".

**A5b. A false/unsatisfiable stable-authority-cell universal survives in the new §3.3 "Authority citation form" — MATERIAL BLOCKER.**

The revision **added** this paragraph to §3.3 (diff hunk `@@ -217,4 +247,12 @@`, r6 lines 249–255), quoting it exactly:

> **Authority citation form.** Where a derived fact's authority is a table, that authority is cited by the
> table's **stable identity** (`TABLE-NODES`…`TABLE-VERIFICATION-CHECKS`, §17), and that identity **is**
> authority. An inline **section number** written beside a stable identity — and the `Section (navigational)`
> column of §17's directory — is **navigational prose only**: it is not itself authority, it may drift as the
> document is reorganised, and no closure duty attaches to it. Where a row's authority is a set declared in
> prose rather than a table, that row names the section declaring the set and is counted as citing a
> prose-set authority (§3.2, §4.3).

That sentence is a **conditional universal over the authority cells of the very table it introduces** ("where the authority is a table, it *is* cited by the stable identity"), and it is falsified by the table immediately below it. Mechanical classification of all 12 cells of the §3.3 echo table (r6 lines 259–270, byte-identical to r5's 12 rows):

```
total rows: 12
cite a stable TABLE-* identifier: 8
   OK   (259, 'Nodes', 'TABLE-NODES')
   OK   (261, 'Stages', 'TABLE-STAGES')
   OK   (264, 'Dependency edges', 'TABLE-EDGES')
   OK   (265, 'Declared non-edges', 'TABLE-NONEDGES')
   OK   (266, 'Predicates', 'TABLE-PREDICATES')
   OK   (267, 'Distinct failure codes', 'TABLE-CODES')
   OK   (268, 'Verification checks', 'TABLE-VERIFICATION-CHECKS')
   OK   (269, 'Tier-1 gate rows', 'TABLE-TIER1-GATE')
prose-set authority (declared exception): 2
   EXC  (260, 'Conditional nodes', '§3.2')
   EXC  (263, 'Rank groups', 'distinct ranks in §4.3')
TABLE authority WITHOUT a stable identifier: 2
   FAIL (262, 'Sub-stages', 'row count of the §4.2 sub-stage table')
   FAIL (270, 'Load-bearing machine-readable tables', 'row count of the table directory in §17 (each row names one stable table id)')
```

Both failing rows have a **table** as their authority, so neither falls under the paragraph's only declared exception ("a set declared in prose"). Therefore the new universal is **false for 2 of the 10 table-authority cells**. Under the alternative reading in which the sentence is a normative *requirement* rather than a description, it is **unsatisfiable** for line 270, because the §17 table directory has no stable identity of its own — the identities `TABLE-NODES`…`TABLE-VERIFICATION-CHECKS` are the directory's *rows*, not the directory — and no exception is declared for that row. Either way the paragraph cannot be satisfied by the document it governs.

Why this is material rather than cosmetic:

1. It is the **same defect class** the entire revision-6 turn exists to repair. The r5 parent confirmed precisely this class as a material blocker:
   `CV4-BLK-2 / CV3-F1 — the stable-identifier claim in §1.1 row 16 — CONFIRMED as a material blocker. … The parent counted the twelve authority cells: … 4 cells do NOT` (r5 closeout §4.2). r6 deleted the §1.1 instance but reinstated a conditional form of the same universal in §3.3.
2. It **contradicts §1.1 F**, a new clause introduced by this same revision: "no other section of this specification may claim … that … **every authority cell of any table uses one particular form**". A statement of the form "where the authority is a table, it is cited by the stable identity" is exactly such a claim about table-authority cells.
3. It has **no instrument**. §15 contains no check whose subject is authority-cell citation form; `V-15` counts the §17 directory rows, and `V-12` is explicitly scoped away from this question (V-18's own text: "`V-12` asks whether a declared field is **consumed**, while Class B asks whether it **selects**"). The revision elsewhere treats "a property asserted with instruments that do not re-derive it" as its `MB-H` defect pattern (r5 closeout §4.4). The new rule is asserted with no instrument at all.
4. §3.3 elevates the stable identity to **authority** ("that identity **is** authority"), so a citation form that the document does not satisfy is not a style nit — it is an authority-attribution gap in the closure surface that `V-15` and §17 are supposed to nail down.

Minimal repairs available to the parent (not performed here — REVIEW_ONLY): either (i) add `TABLE-STAGES`-style stable identities for the §4.2 sub-stage table and the §17 table directory and cite them in cells 262/270, or (ii) extend §3.3's declared exception to name the two non-citing cells explicitly, or (iii) restate the paragraph as a forward-looking writing rule explicitly marked as not-yet-universal and out of any check's domain.

**MATERIAL BLOCKER: `CV6-3-F1`.**

### A6 — No new Git-history completeness assertion — **TRUE**
`grep -nEi "complete (git )?history|history is complete|every commit|all commits|entire history|complete record of|completeness of git|exhaustive (git )?history" <spec>` → **no hits.** All 16 occurrences of "complet*" concern the predicate table, the edge/non-edge sets, the rank-group set, the `S1` discovery-key set, the gate table or the two §16.2 closure domains — never Git history. §1.1 D and §1.1 F instead *disclaim* any such property ("or any other derived or exhaustive property of Git history"). **TRUE.**

### A7 — False attribution of the no-producer-selected-retention rule — **TRUE**
- The rule is carried by **`V-18`'s Class B** (line 1384), verbatim: "**Class B — retention-mode selectors:** require **zero declared artifact fields whose declared purpose is to select, propose, declare, override or exempt a `P20` retention mode/class** for any recorded value, whether or not the field's name contains any listed token." Class A carries the security-branch selectors.
- **Schema semantics govern**: "Canonical forbidden selector names/stems are listed **for deterministic scanning only** … and that scan result is **necessary but not sufficient**: **string matching alone does not define semantics**. The governing requirement is the schema semantics that a `P20` mode is **derived by the verifier** and is **never producer-selected** (§9.5)."
- §9.5 (lines 839–845) no longer attributes the property to `I-12`/`V-12`: "The instrument that tests this schema-semantics prohibition is the `DOCUMENT_CHECK` `V-18` (§15) … The `I-12` and `V-12` instruments retain their own field-consumer purposes and are **not** relied on for it: a `retention_mode`-style field consumed by `P20` would satisfy `I-12` and would not contradict `V-12`, so neither of them proves this property, and this specification claims no such proof from them."
- §10.5 (lines 989–990) lists the false sentence among those that "must never be written": "the `I-12` or `V-12` instruments prove the no-producer-selected-retention rule".

This repairs the r5 closeout's §4.4 finding (`CV4-BLK-3`/`CV3` — "the `I-12`/`V-12`/`V-18` citation in §9.5 — **CONFIRMED as a narrow false attribution**"). No section claims `I-12` or `V-12` proves the rule. **TRUE.**

### A8 — Cross-references — **TRUE**
Mechanical resolution of every `§N.N` reference in the document (54 distinct targets):

```
UNRESOLVED REFS: {'6.3': [164], '11.5': [459, 1346], '15.3': [912], '28': [913, 1104]}
```

All four "unresolved" targets are **correctly qualified external** references, not dangling internal ones:
- `§6.3` (line 164) — "design record §6.3"; the design ruling record's §6 is an ordered list whose item 3 is exactly `FUTURE_OD1_B_REQUIRES_NEW_OWNER_RULING_AND_SPEC_REVISION` (`git show HEAD:<ruling> | sed -n '206,246p'`). Resolves.
- `§11.5` (lines 459, 1346) — "C² rev-6 §11.5". External.
- `§15.3` (line 912) — "C² §15.3's `N20` row". External.
- `§28` (lines 913, 1104) — "C² rev-6 §28". External.

Every other reference resolves to an existing heading. The specifically named surfaces:

| surface | check | result |
|---|---|---|
| §3.3 "Authority citation form" | `TABLE-NODES…TABLE-VERIFICATION-CHECKS, §17` and `(§3.2, §4.3)` | all resolve — **but see A5b/MB** |
| §8.2 | `(§8.3)`, `S10 (§8.6)`, `(§8.7, §9.5)`, "No other reading of any unqualified 'slot digests' phrase" | resolve; the two-kind field set is consistent with §8.3's seven-slot disposition (5 bound + 2 unbound) and with §8.7 |
| §8.3 | rows 2/3/6/7, `§8.5`, `§8.7`, `§9.5`, `§5.2`, `§13.1`, `§8.2` | all resolve; `P12`/`SEAL_PROJECTION_ELISION_INVALID` exist at §5.2/§13.1 |
| §8.7 | `§12.4` (two recorded elided digests), `MEASUREMENT_ONLY_DIGEST_KEYS (§9.5)`, `§8.3` | §12.4 line 1061 records both elided digests "each under its own name"; §9.5 declares exactly those two members |
| §9.5 | `§9.4` arms, `§15` `V-18`, `§8.3`, `§10.1` | all resolve; `V-18` exists at §15 line 1384 |
| §10.5 | the false-sentence list | resolve; no dangling reference introduced |
| §13.1 | `§14.4`, `§14.2`, `§5.2`, `TABLE-CODES` self-authority | resolve; the 29-row count is correct (mechanical count = 29) and arithmetic 33 − 11 + 7 = 29 is correct |
| §14.2 rows 11/21 | −4/−6 all-zero added to both; §8.7/`I-9` | rows exist and are consistent with the new §8.3 disposition |
| §14.3 | repointed from "the frozen candidate" to "this revision's spec-writing base `c25be902…`" | **repoint verified truthful** (below) |
| §15 `V-18` | `§7.2, §7.3, §7.4, §12`, `§8.2 identity.json field enumeration`, `§10.1`'s `retention rule` field | all resolve; §8.2 line 586 makes the `identity.json` field set the enumeration; §10.1 line 927 does declare a `retention rule` field |
| §17 | directory of 8 stable ids; navigational-prose disclaimer | 8 rows, matching §3.3's declared echo of 8 |

§14.3 repoint verification at the **new** base `c25be902…` (the strongest falsification target among the repointed references):

```
$ git show c25be902…:scripts/verify-stage-b-sandbox.py | sed -n '448,458p'
…
            "failure_code": "V3_CERTIFICATION_WALK_NOT_YET_WIRED",      # line 453 — exact
$ git show c25be902…:scripts/verify-stage-b-sandbox.py | grep -n add_argument
531:    parser.add_argument("receipt", type=Path)
532:    parser.add_argument("--repeat-receipt", type=Path)
533:    parser.add_argument("--allow-real", action="store_true", …)
534:    parser.add_argument("--os-evidence-capture", type=Path,
536:    parser.add_argument("--target-safety-artifact", type=Path,
538:    parser.add_argument("--now", help=…)
539:    parser.add_argument("--certification-surface", choices=("legacy", "v3"), default="legacy",
                                                    # exactly the 7 named in §14.3 — exact
$ git show c25be902…:scripts/stage-b-signed-controller.py | sed -n '544p'
    parser.add_argument("--app", required=True)                        # line 544 — exact
$ git rev-parse 7a1f75d9…:scripts            ; git rev-parse c25be902…:scripts
c5a00cc4b3d0d8005669a3e69ae0dd2c948e1024    ; c5a00cc4b3d0d8005669a3e69ae0dd2c948e1024   IDENTICAL
$ git rev-parse 7a1f75d9…:docs/gates/gate0/rulings ; git rev-parse c25be902…:docs/gates/gate0/rulings
72f450353f74e77c6fcf7871c07149461aee6a10    ; 72f450353f74e77c6fcf7871c07149461aee6a10   IDENTICAL
$ git cat-file -e c25be902…:<§7.2 authority path>   -> resolves;  HEAD -> blob 8259d48aac1bac40878a5288fc70e95f353431ac
```

Every §14.3 measurement, including the "`scripts/` and `docs/gates/gate0/rulings/` are byte-identical across the two bases" parenthetical, is **TRUE at the repointed base**. **TRUE.**

### A9 — Adversarial load-bearing audit: was any normative rule lost with the old §1.1 table? — **NO RULE LOST (`LOAD_BEARING_RULE_LOST = NO`)**
Old table read from the predecessor blob (`git cat-file -p c35416c9… | sed -n '45,71p'`), row by row, each disposition mapped to current r6 text:

| old row | rule in the old table | r6 home | status |
|---|---|---|---|
| 1 | `OD-1(a)`-only is structural; no branch selector / supersession delta / resolver | §2.2 lines 147–160; §3.2 line 231; `I-6` | preserved |
| 2 | durable design ruling record at the §7.2 authority path is the design authority | §2.2 lines 131–133; §2.3 | preserved |
| 3 | `MB-1`: minimization rule + structural-embedding disclosure **stated once**; "no team identifier" named false and forbidden | §12.4 lines 1069–1080 ("stated once, here, and referenced elsewhere"); §12.5; §12.6 | preserved |
| 4 | `MB-2`: every declared count is a derived echo of an identified table, checked by an explicit count-bearing row | §3.3 lines 237–247 ("not by a single blanket check"); §15 lines 1395–1398 list the count-bearing rows | preserved |
| 5 | `MB-3`: `generation_applicability` field removed | §2.2 lines 153–154 ("no field … carries … `generation_applicability`") | preserved |
| 6 | `MB-4`: authority values verifier-derived; `S3` may only echo; mismatch fails closed | §7.1 lines 488–494; §7.3; `P1` | preserved |
| 7 | `MB-5`: seal manifest carries only pre-`B` values; `B`'s commit/tree/member ids have one lawful home (`S10`) | §8.2 lines 555–561; §8.6 lines 726–729 ("This is the `MB-5` rule"); `P5b` | preserved |
| 8 | `MB-6`: exact `S8` bytes are the retained/bound object; transformation optional, named by no `TABLE-TIER1-GATE` row | §8.4 lines 681–695, incl. "it is **NOT** required by `N8` (the gate has no row for it)" | preserved |
| 9 | `MB-7`: property proved by schema/domain, predicate and branch inspection, not a literal `grep` | §12.4 lines 1111–1125 | preserved |
| 10 | `MB-8`: `LC_CODE_SIGNATURE` region ends at EOF; zero padding follows; padding carries no evidence value | §8.2 lines 590–596 | preserved |
| 11 | `MB-9`: index carries `(type, offset)` pairs; lengths derived | §8.2 lines 598–604 | preserved |
| 12 | `MB-10`: mutable repository-wide statistics are not asserted as current normative text | **relocated** to §1.1 D lines 74–78 | preserved |
| 13 | `MB-11`: two explicitly enumerated, deterministic closure domains with a declared normalization key | §16.2 lines 1430–1446 | preserved (identical) |
| 14 | `MB-13`: privacy scope stated exactly; `HISTORICAL_AUDIT_PRIVACY_RESIDUAL`; no history rewritten; no new occurrence admitted | §12.6 lines 1138–1170 | preserved |
| 15 | `S13` node must name a consumer; count/self-match second-order cleanup | §3.1 line 195 + `V-12`; `V-20`'s self-excluding domain (line 1386); §15 line 1398 | preserved |
| 16 | normalization: one authoritative home per derived fact; stable table identities; **section numbers are navigational prose, not authority**; a table-derivable value is not restated in prose without a re-deriving check; exactly-framed "no changed-section list"; `MB-A…MB-H` residuals | **relocated**: section-number-status rule → §3.3 lines 249–255 ("An inline **section number** … is **navigational prose only**") plus §17 lines 1464–1466; single-home/no-restatement → §3.3 lines 243–246; history policy → §1.1 D; stable ids → §17 | preserved |

The three relocations named in the task brief are confirmed present (history policy → §1.1 D; section-number-status → §3.3 "Authority citation form" + §17's navigational disclaimer; repository-wide-statistics placement → §1.1 D). **A fourth lost rule was searched for and not found**: no normative rule in the deleted 16 rows lacks a current home. The one element of the deleted table that did *not* survive verbatim is its **false universal** (old row 16's "authority cells now cite the stable identifier") — and dropping that is a gain, not a loss. Note, however, that a weakened restatement of the same universal was re-introduced in §3.3 as new text (A5b/`CV6-3-F1`); that is a *new* defect, not a lost rule, so it does not change `LOAD_BEARING_RULE_LOST`.

### A10 — §16.1/§16.2 intact; §1.1's historical-defect-records statement truthful — **TRUE**

```
$ awk '/^## 16\./,/^## 17\./' <r5 blob> > /tmp/r5.s16
$ awk '/^## 16\./,/^## 17\./' <r6 spec>  > /tmp/r6.s16
$ diff /tmp/r5.s16 /tmp/r6.s16
SECTION 16 IDENTICAL            (both 47 lines)
```

§16.1's `MC-1`…`MC-5` / `N-12` accounting table (lines 1421–1428) and §16.2's two closure domains `PRIOR_MATERIAL_SET` (18 `P-MB-*` groups) and `CURRENT_REMEDIATION_SET` (13 `MB-*` blockers) (lines 1436–1439) are byte-unchanged by this revision. §16.2 still declares **exactly two** domains with a declared normalization key, and still disclaims a union over historical review comments.

§1.1 E (lines 80–84) states that the `MB-*` register, the `MB-A…H` residual family, the `P-MB-*` prior-material set and the `MC-*`/`RC-*` families "remain preserved **by reference** in their named frozen closeouts and ledgers and in Git history; §16.2 enumerates the two deterministic closure domains for which this specification does require dispositions. Those findings and their per-item dispositions are **not** restated in this section." Verified truthful: all four families occur in the document only as historical identifiers (the `MB-*`/`MB-A…H`/`P-MB-*` tokens at lines 92, 1416, 1426, 1439, 1486, 1460; the `MC-*`/`RC-*` families at §16 line 1413–1417), and §16.2 does enumerate exactly the two required domains. §16's 227-row matrix is referenced by path only (line 1406–1407), not copied. **TRUE.**

---

## 2. Additional observations (non-blocking, for the parent's union)

**OBS-A — `TABLE-STAGES` retains two conflicting denotations (inherited, not repaired by this revision).** §4.1 line 290 says "**That table is `TABLE-STAGES`.**" (the nine-row stage table alone); §17 line 1471 defines `` `TABLE-STAGES` `` as "the stage table and the sub-stage table" (§4.1, §4.2); §3.3 line 261 cites it only for the 9-row stage count, while the 5-row sub-stage count cites no identity. This is the r5 CV3 lane's `CV3-F1b`, recorded in the r5 closeout §4.5 as non-material residue and not repaired. It acquires more weight in r6 because §3.3's new rule makes a stable identity "**is** authority" — but since the conflicting sentences are unchanged from r5 and the parent already classified `CV3-F1b` non-material, this memo records it as an observation supporting `CV6-3-F1`, not as a separate blocker.

**OBS-B — predecessor label vs predecessor internal H1 (see A2).** r6 binds the label "revision 5" explicitly to commit+blob `4addd9c2…`/`c35416c9…`, whose internal H1 is `REVISION 4`. The binding is the remedy the r5 closeout prescribed, and r6's claim is true as written; r6 simply does not itself surface the mismatch. Non-blocking.

**OBS-C — §5.2's "none is described as enforced anywhere in this document" (line 454) vs enforcement attributions to `MACHINE_REQUIRES_TIER1` predicates at lines 781 (`P16`), 1049 (`P25`), 1082 (`P13`).** This is the r5 CV3 lane's `CV3-F2`, adjudicated by the r5 parent as a non-material MATERIAL flag and left unrepaired; §5.2's text is unchanged by this revision. Out of this lane's core scope; recorded only.

**OBS-D — §9.5 Exemption vs `P20` mode totality for the `P17`-recorded design-record blob digest (lines 873–875 vs 808–814 / 442).** Inherited residue from r5 (`CV1-B`/`CV3-F3`); the r5 parent held "`P20` holds via the Exemption, so not a blocker". Unchanged by this revision. Retention semantics belong to a retention lane, not this one; recorded only.

**OBS-E — act/state wording in §16.1 and §2.2** ("Disposition in this revision", "Structurally eliminated in this revision", "The decisions applied by this revision"). True under the state reading that the surrounding headers and §1.1 F's framing establish; noted so a later reader does not misread them as revision-6 edits (see A4 table).

**NOT_OBSERVED — §8.3's new special-slot `MEASURED` values could not be independently re-verified in this worktree.** The new block asserts `MEASURED` on the preserved local Stage-B fixture: "slot **−4 = `ALL_ZERO`** and slot **−6 = `ALL_ZERO`**, while −1, −2, −3, −5 and −7 are non-zero and each equals the `sha256` of exactly the pre-image named above."

```
$ ls -la <worktree>/.stage-b-build/StageBSandboxRunner.app
No such file or directory
$ git -C <worktree> ls-files | grep -i 'stage-b-build\|StageBSandboxRunner'
macos/stage_b/Sources/StageBSandboxRunner/…  (sources only — the built fixture is untracked)
```

The fixture is untracked and absent, so this lane can neither confirm nor falsify the new `MEASURED` claim. It is **not** counted as a blocker: it is an availability limitation of this read-only worktree, the claim is labelled `MEASURED` per the repository's evidence convention, and the `nSpecialSlots = 7` half of the basis is pre-existing r5 text (`git cat-file -p c35416c9… | sed -n '564,565p'`). Any lane able to read the preserved fixture should re-measure it. The remainder of the −4/−6 rule is internally consistent: 5 bound slots (−1, −2, −3, −5, −7) + 2 unbound (−4, −6) = 7, and §8.2/§8.3/§8.7/§9.5/`P12`/`P20`/§14.2 rows 11 and 21/§13.1 agree.

---

## 3. Deterministic counts re-derived (supporting A8)

```
§3.1 `S`-rows           12   (declared 12)
§4.1 `N`-rows            9   (declared 9)
§4.2 sub-stage rows      5   (declared 5)
§4.3 distinct ranks     10   (declared 10)
§4.4 edge rows          28   (declared 28)
§4.5 non-edge rows       3   (declared 3)
§5.2 predicate rows     29   (declared 29; `P1`…`P25` + sub-ids)
§13.1 code rows         29   (declared 29; 33 − 11 + 7 = 29)
§14.2 gate rows         21   (declared 21)
§15 `V`-rows            21   (declared 21)
§17 directory rows       8   (declared 8)
```

All declared echoes match their authorities.

---

## 4. Envelope

```
CV6_3_VERDICT = CV6_3_BLOCKED
FREEZE_COMMIT = 70ed8b67437a562d4fbe57193b1e3929822c6db6
SPEC_BLOB     = 93f334a07625a6ef74082c7c14b2ea156d36e969
SPEC_SHA256   = d3b6832797bf9232237c4f87a44e9a3cee5caf1fe0bf4531e61c6d093323029f
SPEC_LINES    = 1501
SPEC_SELF_IDENTITY = REVISION_6
OLD_1_1_TABLE_PRESENT = NO
EXHAUSTIVE_CHANGED_SECTION_LIST_PRESENT = NO
LOAD_BEARING_RULE_LOST = NO
MATERIAL_BLOCKERS = CV6-3-F1 — the new §3.3 "Authority citation form" paragraph (r6 lines 249-255, added by this revision) states a conditional universal over authority cells: "Where a derived fact's authority is a table, that authority is cited by the table's stable identity (TABLE-NODES…TABLE-VERIFICATION-CHECKS, §17)". It is FALSIFIED by 2 of the 10 table-authority cells of the table it introduces — line 262 `Sub-stages` ("row count of the §4.2 sub-stage table") and line 270 `Load-bearing machine-readable tables` ("row count of the table directory in §17") — which cite no stable identity and are not among the paragraph's two declared prose-set exceptions; under the alternative "requirement" reading it is UNSATISFIABLE for line 270, because the §17 table directory has no stable identity of its own and no exception is declared for it. It is the same defect class the r5 parent confirmed as a material blocker (CV3-F1, the §1.1 row-16 stable-identifier universal, falsified by 4 of 12 cells), it contradicts §1.1 F ("no other section … may claim … that … every authority cell of any table uses one particular form"), it is asserted with no instrument in §15 (V-15 counts the §17 directory; V-12 is explicitly scoped away), and §3.3 makes the stable identity "IS authority", so the gap is an authority-attribution gap rather than a style nit.
EFFECTIVE_MODEL = deepseek-flash / reasoning high  (VERIFIED from runtime session descriptor: agentProvider=deepseek-official, agentModel=deepseek-flash, agentReasoningEffort=high)
```

## 5. Model/reasoning verification evidence

```
$ zstd -d -c <user-home>/.dsh/sessions/--…--/02c75551-116b-4797-9af6-aa43aa36ea6e/session.v3.jsonl.zstd | head -3
{"type":"session","version":3,"id":"02c75551-…","cwd":"<repo-root>","parentSession":"session-7d35666e-50d5-4d4e-9943-9435168c703c","isSeeded":false,"origin":"subagent","delegationDepth":1,"agentPreset":"standard"}
{"type":"subagent/descriptor","seq":0,…,"data":{"version":3,"mode":"continuable","provider":"spawn","label":"CV6-3 record identity history cert","agentProvider":"deepseek-official","agentModel":"deepseek-flash","agentReasoningEffort":"high"}}
{"type":"sandbox/mode","seq":1,…,"data":{"mode":"danger-full-access","source":"delegation"}}
```

Declared contract `deepseek-flash` / `high` == effective `deepseek-flash` / `high`. No self-escalation; no nested delegation; `delegationDepth` = 1.

## 6. Write-scope attestation

Only `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision6/lanes/CV6-3-record-identity-history.md` is created by this lane. The spec blob is `93f334a0…` at both the freeze commit and this lane's head; no other path is modified; nothing is pushed.
