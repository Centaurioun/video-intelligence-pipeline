# Lane `RA-change-history-mbc1` — independent reproduction of `MB-C1` and minimum §1.1 row-16 remediation

Run: `run-20260920-gate0-recovery-evidence-dag-spec-revision5`
Lane: `RA-change-history-mbc1`
Mode: `REVIEW_ONLY` (one written file: this memo)
Date of work: 2026-09-20

---

## 0. PREFLIGHT (verbatim tuple)

```
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gate0-recovery-evidence-dag-spec-revision5/lanes/RA-change-history-mbc1
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gate0-recovery-evidence-dag-spec-revision5/lanes/RA-change-history-mbc1
branch=agent/run-20260920-gate0-recovery-evidence-dag-spec-revision5/RA-change-history-mbc1
base_sha=aa33df9d04f89ee1739d51e268dd9e85a05c38ab
head_sha=aa33df9d04f89ee1739d51e268dd9e85a05c38ab
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision5/lanes/RA-change-history-mbc1.md
```

`head_sha == base_sha` → **not blocked**; no `BLOCKED` marker is written.

Raw preflight observations:

```
$ pwd
/Users/yusuf/Repos/video-intelligence-pipeline-gate0
$ git -C <worktree> rev-parse --show-toplevel
/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gate0-recovery-evidence-dag-spec-revision5/lanes/RA-change-history-mbc1
$ git -C <worktree> rev-parse --abbrev-ref HEAD
agent/run-20260920-gate0-recovery-evidence-dag-spec-revision5/RA-change-history-mbc1
$ git -C <worktree> rev-parse HEAD
aa33df9d04f89ee1739d51e268dd9e85a05c38ab
$ git -C <worktree> status --porcelain=v1
(empty)
```

Note (recorded, not a blocker): the session's `pwd` is the primary checkout
`/Users/yusuf/Repos/video-intelligence-pipeline-gate0`, which is a different worktree at the same
`base_sha` and on branch `controller/gate0/portfolio-v1`. Every measurement below was taken from the
lane worktree named in `worktree_path`, addressed with `git -C` / a `cd` into it.

### 0.1 Model / reasoning policy

Declared for this lane: `deepseek-flash` / reasoning `high`.
Observed from runtime metadata: **`NOT_OBSERVED`**. The environment exposes only
`DSH_WEB_URL`, `DSH_SHELL`, `DSH_SESSION_ID`, `DSH_HOME`; no variable or tool output available in this
session names the effective model or reasoning level. No value is asserted.

---

## 1. Frozen-identity verification (raw output)

Subject: `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`

```
$ git rev-parse b3056550666bb683fb9715d691e2f05c75dc8d49:docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
dc5c2a33dec4766c20cdade384066cb6f838a4ba
$ git hash-object docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
dc5c2a33dec4766c20cdade384066cb6f838a4ba
$ shasum -a 256 docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
d8460062c6e582057c41d4e4e52a28bdd5e33c677884fa6474f573a9f90a8c55  docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
$ wc -l < docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
    1328
$ git rev-parse HEAD
aa33df9d04f89ee1739d51e268dd9e85a05c38ab
```

| Frozen identity | Required | Observed | Verdict |
|---|---|---|---|
| `SPEC_BLOB` | `dc5c2a33dec4766c20cdade384066cb6f838a4ba` | `dc5c2a33dec4766c20cdade384066cb6f838a4ba` | **VERIFIED** |
| `SPEC_SHA256` | `d8460062c6e582057c41d4e4e52a28bdd5e33c677884fa6474f573a9f90a8c55` | `d8460062c6e582057c41d4e4e52a28bdd5e33c677884fa6474f573a9f90a8c55` | **VERIFIED** |
| `SPEC_LINES` | `1328` | `1328` | **VERIFIED** |
| `head_sha == base_sha` | required | `aa33df9d…` == `aa33df9d…` | **VERIFIED** |

Both `git rev-parse <commit>:<spec>` and `git hash-object <spec>` agree, so the worktree bytes ARE the
bytes identified by `b305655…`; `shasum -a 256` confirms the frozen digest independently.

Controller-branch check (the claim "not an ancestor of `main`"):

```
$ git merge-base --is-ancestor b3056550666bb683fb9715d691e2f05c75dc8d49 main ; echo $?
NOT_ANCESTOR
```

Candidate base commits resolved:

```
a90ab35d -> a90ab35d2ade78c4e9b2df57837d40f364dee3ef
01d47944 -> 01d479440fa303bfd9e663d732f36b369c65f00c
6b4ee26483ccadb399483f039d3901d00740f42a -> 6b4ee26483ccadb399483f039d3901d00740f42a
95547c7c -> 95547c7c1432e38bc9105d0f0d2ec3d1d154167f
2d216857 -> 2d21685795822c23157a234614d7d5bf0245ff2e
1b76bf7f -> 1b76bf7f70a9f8e99698794ad5c307ab6acc2b99
d71097eb -> d71097eb622a4d2c95b23ef75c81fd4a211792f2
3dd8e16e -> 3dd8e16ef860be3241f373f01696bae08188876c
b3056550666bb683fb9715d691e2f05c75dc8d49 (rev 4 frozen)
$ git rev-list --reverse 6b4ee264..b3056550   # the revision-4 commit chain
7a1f75d92df8e460745134fb5a178f6f07452078
95547c7c1432e38bc9105d0f0d2ec3d1d154167f
47fe6566df4b34487df80acd21cd4f3171aae2ac
2d21685795822c23157a234614d7d5bf0245ff2e
1b76bf7f70a9f8e99698794ad5c307ab6acc2b99
d71097eb622a4d2c95b23ef75c81fd4a211792f2
3dd8e16ef860be3241f373f01696bae08188876c
b3056550666bb683fb9715d691e2f05c75dc8d49
```

---

## 2. Deliverable 1 — independent reproduction of `MB-C1`

### 2.1 Method (self-written; no prior memo consulted)

I wrote an in-memory Python derivation (no script file written; executed from a heredoc) that:

1. reads the spec at a revision with `git show <rev>:<path>`;
2. matches headings with the regex `^(#{2,4}) (\d+(?:\.\d+)*)\.? ` — i.e. exactly the forms `## N.`,
   `### N.M.`, `#### N.M.K.`;
3. defines a section body as **the heading line through the line immediately before the next matched
   heading line** (any of those levels), newline-joined;
4. hashes each body with `sha256` (over the UTF-8 bytes of that string);
5. declares a section *changed* iff its body hash differs between the two revisions, or the section
   exists at only one of them.

Coverage check on this parser: revision 4 has `17` `## N.` headings + `53` `### N.M.` headings + `0`
`####` headings = `70` sections, and every `^#{2,6} ` line in the file matched the strict numeric
pattern (zero non-numeric headings). Section key sets are identical between revision 3 and revision 4
(`70` each), so no section was added or removed.

**Independent cross-check (method B).** I re-derived the same set a second way: `git diff -U0
6b4ee264 b3056550 -- <spec>` → `67` hunks; each hunk's old-file and new-file line ranges were mapped
onto the section ranges of the respective revision, and the union of the touched section names was
taken. Result: method B = method A, exactly (`A - B = ∅`, `B - A = ∅`, `METHODS AGREE: True`). The
finding is therefore not an artifact of one parsing strategy.

### 2.2 Derived revision-4 changed-section set

`git rev-parse` blob digests of the spec artefact per revision:

| revision | commit | sections | spec sha256 (file) | lines |
|---|---|---|---|---|
| rev 1 | `a90ab35d` | 54 | `ffdfd8539d4685b4…` | 775 |
| rev 2 | `01d47944` | 62 | `37ad082bd3eeca08…` | 1100 |
| rev 3 | `6b4ee264` | 70 | `763931056aea14d3…` | 1252 |
| rev 4 | `b3056550` | 70 | `d8460062c6e58205…` | 1328 |

**Derived `CHANGED(rev3 → rev4)`, 29 sections:**

```
1, 1.1, 2.2, 3.1, 3.2, 3.3, 4.1, 4.3, 4.4, 4.5, 5.1, 5.2, 6,
8.3, 8.4, 8.6, 9.3, 11, 12.2, 12.3, 12.4, 12.5, 12.6,
13.1, 14.2, 14.3, 15, 16, 17
```

**Derived `UNCHANGED(rev3 → rev4)`, 41 sections:**

```
1.2, 2, 2.1, 2.3, 3, 4, 4.2, 4.6, 5, 7, 7.1, 7.2, 7.3, 7.4,
8, 8.1, 8.2, 8.5, 8.7, 9, 9.1, 9.2, 9.4, 9.5, 9.6, 9.7,
10, 10.1, 10.2, 10.3, 10.4, 10.5, 12, 12.1, 13, 13.2,
14, 14.1, 14.4, 16.1, 16.2
```

Robustness check on the definition of "changed": the union of the per-commit changed sets over the
whole revision-4 chain (`6b4ee264..7a1f75d9..95547c7c..47fe6566..2d216857..1b76bf7f..d71097eb..3dd8e16e..b3056550`)
equals the net `rev3 → rev4` set exactly (`chain-union − net = ∅`, `net − chain-union = ∅`), so nothing
changed and reverted; the 29-section set is stable under both definitions.

### 2.3 Declared list in §1.1 row 16 (parsed from the spec itself, not transcribed)

Parsed mechanically from the tail of line 64 after the literal `every section this revision changed is`,
matching `§(\d+(?:\.\d+)*)`. 27 entries, no duplicates:

```
1.1, 3.1, 3.3, 4.2, 4.3, 4.4, 4.5, 5.1, 5.2, 6, 8.3, 8.4, 8.6, 8.7,
9.3, 11, 12.2, 12.3, 12.4, 12.5, 12.6, 13.1, 14.2, 14.3, 15, 16, 17
```

### 2.4 Set difference against the declared list — BOTH directions

| direction | members | count |
|---|---|---|
| `CHANGED_BUT_OMITTED` = derived − declared | `§1`, `§2.2`, `§3.2`, `§4.1` | 4 |
| `DECLARED_BUT_UNCHANGED` = declared − derived | `§4.2`, `§8.7` | 2 |

Intersection `declared ∩ derived` = 25. `|derived| = 25 + 4 = 29`; `|declared| = 25 + 2 = 27`.

This reproduces the prior certification's `MB-C1` claim **exactly and bidirectionally**.

### 2.5 Byte-level proof that §4.2 and §8.7 are unchanged

`sha256` over the newline-joined section body (heading line included, next heading excluded), computed
independently at each revision:

| section | rev3 line span | rev3 body size | rev4 line span | rev4 body size | `sha256(body)@rev3` | `sha256(body)@rev4` | equal |
|---|---|---|---|---|---|---|---|
| §4.2 Sub-stages | 237–251 | 15 lines / 1206 B | 257–271 | 15 lines / 1206 B | `c8247acff7490acb0ffd3e4f2643d7b9973b350781e62332e9833bfed5865a57` | `c8247acff7490acb0ffd3e4f2643d7b9973b350781e62332e9833bfed5865a57` | **YES** |
| §8.7 Elided members… | 625–646 | 22 lines / 2569 B | 650–671 | 22 lines / 2569 B | `3875f0279ebc11102b78fea2461f373d6484c0bf8ebee8fcf78785c73746ef79` | `3875f0279ebc11102b78fea2461f373d6484c0bf8ebee8fcf78785c73746ef79` | **YES** |

Both sections' bodies are byte-identical across the revision-3 → revision-4 delta; their line numbers
shifted (earlier sections grew), which is a positional change only and is not a body change under the
declared section-body definition. §4.2 is a non-empty 5-row sub-stage table and §8.7 is a non-empty
three-table re-verifiability statement, so "unchanged" is not an artifact of an empty or truncated body.

For contrast, the four omitted-but-changed sections all have differing body hashes:

| section | rev3 span / size | rev4 span / size | `sha256(body)@rev3` | `sha256(body)@rev4` |
|---|---|---|---|---|
| §1 | 26–36 / 1881 B | 34–44 / 1923 B | `c978790acff3145c27c426cc1fa7193cffcb1369f41e8bcb2fa9f8e232e9e064` | `d80c390b369a03ddb8b4ea0e3ace0809fa705e9dfa932125e682308584423cc7` |
| §2.2 | 90–133 / 4104 B | 99–142 / 4104 B | `e234eae8a826765766fcd5a35d9b55f667379bd9bf66ff170f6a0134ab881da5` | `92a5799cc078255e9aff22df04a9fa9b34f46d745ac128594f5203cf5fdcc539` |
| §3.2 | 180–188 / 663 B | 199–204 / 370 B | `55c99ac336c575f77c8383bd2d84e0f77a02dfb8096c332a85f59540e28900f6` | `da51b4e24d17042441aed19bc9d66fea1413beca672d26214ccc84db8ef009b8` |
| §4.1 | 218–236 / 2240 B | 238–256 / 2244 B | `26d5ee77aa0992d9a19b56735ca220a77e009df224e800a3a996c47a13b9370d` | `3a63649fdf976dc218013fd606747ecca4ebc78910740534c0a4255525f6f5c3` |

§2.2 is the sharpest case: equal body size (4104 B) but different bytes — a size-based or eyeball check
would miss it; only a content hash detects it. `CHANGED_BUT_OMITTED` is therefore a real omission, not a
whitespace/no-op artefact.

### 2.6 Alternative-base test — the declared list matches NO plausible base

For each candidate base B the same body-hash derivation was run over `B → b3056550` (sections present at
only one side count as changed) and compared with the declaration:

| base B | \|changed(B→rev4)\| | changed − declared | declared − changed | exact match |
|---|---|---|---|---|
| rev 1 `a90ab35d` | 74 | 47 | 0 | **NO** |
| rev 2 `01d47944` | 82 | 55 | 0 | **NO** |
| rev 3 `6b4ee264` | 29 | **4** | **2** | **NO** |
| `7a1f75d9` (the spec's own declared revision-4 spec-writing base) | 29 | **4** | **2** | **NO** |
| `95547c7c` | 14 | 1 | 14 | **NO** |
| `2d216857` | 8 | 1 | 20 | **NO** |
| `1b76bf7f` | 6 | 1 | 22 | **NO** |
| `d71097eb` | 3 | 0 | 24 | **NO** |
| `3dd8e16e` (pre-final candidate) | 2 | 0 | 25 | **NO** |
| rev2 → rev3 (`01d47944..6b4ee264`) | 82 | 55 | 0 | **NO** |
| rev1 → rev2 (`a90ab35d..01d47944`) | 74 | 54 | 7 | **NO** |

Two corroborating facts:

* The spec's front matter declares `7a1f75d92df8e460745134fb5a178f6f07452078` as the **revision-4
  spec-writing base**. `git rev-parse 7a1f75d9:<spec>` = `7778b5cf57653e9eee1ec102031096c5d9446400`,
  which is byte-identical to `git rev-parse 6b4ee264:<spec>`. The two candidate "revision 3" reference
  points carry the same spec blob, so the `4 / 2` discrepancy is invariant to which of them is used.
  (It is also the blob the front matter names as revision 3's frozen identity.)
* For rev-1 and rev-2 bases the declared list has **zero false members** (`declared − changed = ∅`) but
  omits 47 and 55 changed sections respectively — i.e. the sentence is a *subset* claim there and a
  *false universal* claim against its own nominal base. Against the intermediate revision-4 commits it is
  massively over-inclusive (up to 25 false members). There is no base on which the 27-item list is the
  true changed-section set, so the sentence is not "right for a different revision"; it is simply not a
  derivable property of any revision delta.

### 2.7 Verdict

```
MB_C1_VERDICT = MB_C1_REPRODUCED
```

The §1.1 row-16 sentence "…and every section this revision changed is §1.1, §3.1, …, §17" is **FALSE in
both directions** with respect to its own nominal base (revision 3 = `6b4ee264`, equivalently the
declared revision-4 spec-writing base `7a1f75d9`):

* `CHANGED_BUT_OMITTED = {§1, §2.2, §3.2, §4.1}` (4 sections actually changed, not listed);
* `DECLARED_BUT_UNCHANGED = {§4.2, §8.7}` (2 sections listed, byte-identical).

Scope caveat (recorded for completeness, does not change the verdict): the derivation covers numbered
sections only. The unnumbered front matter (revision-3 lines 1–25, sha256
`9f806d6790d1502d7a7045dd875e581f124888e8a2ed163c3cba6e0299ae0de7`; revision-4 lines 1–33, sha256
`394a8712c610462f8e66d6f2377afc57effd38b75377dc3dbf029160d72695c4`) also changed (`@@ -1,10 +1,18 @@`),
and it is not part of any numbered section.

---

## 3. Deliverable 2 — minimum surgical remediation of §1.1 row 16

### 3.1 Verbatim quote of the row as it stands (line 64, 995 chars / 1029 bytes, 4 `|` separators)

```
| **16** | **Revision 4 only.** Derived counts, cross-references and coverage claims were duplicated manually in prose, so a correction could close a table while a stale echo of it survived | **Normalization.** Every derived fact now has exactly one authoritative home; load-bearing tables carry stable semantic identifiers (`TABLE-NODES`…`TABLE-VERIFICATION-CHECKS`, §17), and the §3.3 echo table's authority cells now cite the stable identifier, as do the references this revision corrected or introduced (section numbers remain beside them as navigational prose, which is permitted because they are not authority); a value derivable from a table is not restated in prose without a named re-deriving check (§3.3); the `MB-A`…`MB-H` residuals of the revision-3 certification are closed, and every section this revision changed is §1.1, §3.1, §3.3, §4.2, §4.3, §4.4, §4.5, §5.1, §5.2, §6, §8.3, §8.4, §8.6, §8.7, §9.3, §11, §12.2, §12.3, §12.4, §12.5, §12.6, §13.1, §14.2, §14.3, §15, §16, §17 |
```

The offending clause begins at character offset 786 of the line (verified: `row[786:796] == ', and ever'`).

### 3.2 Smallest surgical edit — pure deletion, zero characters inserted

Delete exactly the 207-character clause

```
, and every section this revision changed is §1.1, §3.1, §3.3, §4.2, §4.3, §4.4, §4.5, §5.1, §5.2, §6, §8.3, §8.4, §8.6, §8.7, §9.3, §11, §12.2, §12.3, §12.4, §12.5, §12.6, §13.1, §14.2, §14.3, §15, §16, §17
```

leaving the row's remaining content intact. No new assertion — exhaustive or otherwise — is introduced.
The purpose statement of revision 4 (`**Normalization.** …`, and the `MB-A`…`MB-H` residual-closure
statement) is preserved in full.

### 3.3 PROPOSED REPLACEMENT TEXT (final wording, ready to paste — one line)

```
| **16** | **Revision 4 only.** Derived counts, cross-references and coverage claims were duplicated manually in prose, so a correction could close a table while a stale echo of it survived | **Normalization.** Every derived fact now has exactly one authoritative home; load-bearing tables carry stable semantic identifiers (`TABLE-NODES`…`TABLE-VERIFICATION-CHECKS`, §17), and the §3.3 echo table's authority cells now cite the stable identifier, as do the references this revision corrected or introduced (section numbers remain beside them as navigational prose, which is permitted because they are not authority); a value derivable from a table is not restated in prose without a named re-deriving check (§3.3); the `MB-A`…`MB-H` residuals of the revision-3 certification are closed |
```

Paste-safety verified in memory against the frozen bytes:

* the deleted substring occurs **exactly once** in the whole file (`raw.count(marker) == 1`);
* the edited row keeps `4` `|` separators, so the three-column table structure is unchanged;
* file line count is unchanged (still 1328 lines; the edit is in-line, `−207` characters);
* the replacement row is 788 characters / 581 bytes (995 → 788 chars);
* the enumeration's full tail `§14.2, §14.3, §15, §16, §17`, and the fragment `§8.6, §8.7, §9.3`, each
  occur nowhere else in the file, so nothing else becomes stale or orphaned by the deletion.

Table-style note (no action implied): rows in this table end without a terminal period, so no period is
added; if the controller prefers a closed sentence, appending `.` before the trailing ` |` is the only
alternative and changes nothing semantically. I do **not** propose adding any clause such as "the exact
revision delta is not restated here": it is not required for correctness, and the task's governing
principle is minimum deletion. The pure deletion is the recommendation.

### 3.4 Consistency with the surrounding doctrine

**§1.1 header doctrine (`### 1.1 What revisions 3 and 4 change`, lines 45–48).** The section is an
explicitly *dispositional narrative* table, not an authority surface: its own header row disclaims that
its section numbers are self-references of a specific revision
("section numbers are **revision-2** self-references and are not revision-3 numbers"), and the third
column is labelled "Revision-3 disposition". Nothing in §1.1 is cited as authority anywhere else in the
document (a full-file search for `§1.1` returns exactly one hit — the enumeration itself, on line 64).
The deleted clause was therefore never a normative instrument; it was an unauthoritative prose claim that
happened to be false. **The proposed wording stays consistent with this doctrine**: after deletion the row
remains a purpose/disposition statement and asserts no set-theoretic fact about the document's own
structure.

**§3.3 echo rule (`### 3.3 Declared counts — derived echoes, not normative authority`, lines 205–235).**
§3.3 states the general rule: *"a value that can be derived from a normative table must not be restated
in prose unless a named mechanical check re-derives it from that table"*, and adds *"If a later revision
adds or removes a row, the table changes and the echo is corrected by re-derivation — never the
reverse."* The changed-section set is precisely such a derived value, with three aggravating features:
it has **no authoritative home in the document**, **no stable table identity**, and **no named
re-deriving check**. It cannot be repaired by adding a check, because there is no in-document authority
to re-derive it from — the authority is Git history. Deletion is therefore the only remedy consistent
with §3.3, and the replacement adds no new prose restatement, so it is consistent with §3.3 by
construction. (It also aligns with §17's parallel doctrine, which deliberately does not assert literal
line counts because "a later edit could falsify a literal".)

**Observation only — explicitly NOT proposed.** The third column header says "Revision-3 disposition"
while row 16 is a revision-4-only row. That mismatch exists independently of the enumeration and is not a
strict consequence of deleting it; per the task's scope limit I propose no change for it and record it
here only so it is not mistaken for a hidden dependency.

### 3.5 OTHER REQUIRED MIRRORS

```
OTHER_REQUIRED_MIRRORS = NONE
```

I checked every candidate strict consequence of the deletion and found none:

* No other location restates, summarises, counts, or cites the changed-section set (§4 below).
* No `V-*` check and no `P*` predicate re-derives or references it (§4.2 below), so no check or predicate
  becomes vacuous, unsatisfiable, or mistyped.
* No declared-count echo in §3.3 counts §1.1 rows, so no count-bearing check (`V-1`, `V-2`, `V-3`,
  `V-4`, `V-6`, `V-8`, `V-11`, `V-13`, `V-14`, `V-15`) is affected.
* §17's table directory does not enumerate §1.1 or any change history, and `V-15` counts that directory's
  rows — unaffected.
* §16.1/§16.2 closure domains concern `P-MB-*`, `MB-*` and `MC-*` finding identifiers, not section
  numbers — unaffected.
* The sentence `the MB-A…MB-H residuals of the revision-3 certification are closed` is a residual-closure
  claim, not a section-membership claim, and remains true and unmodified.

No other statement in the specification is logically required to change.

---

## 4. ALSO CHECK

### 4.1 Duplicated / echoed occurrences of an exhaustive changed-section enumeration

```
OTHER_OCCURRENCES_OF_EXHAUSTIVE_LIST = NONE
```

Mechanical scan of the frozen 1328-line file:

* literal phrase `every section this revision changed` → **1 hit**, line 64 only.
* literal phrase `every section` → **1 hit**, line 64 only.
* literal phrases `changed by this revision`, `sections this revision`, `revised section` → **0 hits**.
* `Revision 4 only` / `this revision changed` → **1 hit each**, line 64 only.
* lines carrying ≥ 8 `§N` references → **exactly one line**: line 64 (30 references). The next densest
  lines carry 4–7 references and are ordinary cross-reference prose or check methods, not enumerations:
  line 51 (row 3 of the same table — cites §12.4/§12.5/§12.6 as dispositions of one blocker),
  line 949 (§12.4 schema/domain inspection — a *field* list: §7.2, §7.3, §7.4, §9.7, §12),
  lines 1198/1199/1202/1203/1206/1208/1214 (§15 check-method cells naming the sections they count),
  line 1246 (§16.2 closure-domain description).

So the false universal enumeration is a **single occurrence**: no duplicate echo, no second copy to keep
in sync, and no downstream mirror that would survive the deletion.

### 4.2 Do any checks (`V-*`) or predicates (`P*`) re-derive the changed-section set?

```
V-* that re-derive a changed-section set : NONE
P* that re-derive a changed-section set : NONE
```

`TABLE-VERIFICATION-CHECKS` (§15, lines 1195–1217) defines `V-1`…`V-21`. Their subjects are: node
count, stage/sub-stage/conditional-node counts, rank-group count, edge rank validation, self/future-edge
scan, non-edge completeness, predicate↔code closure, predicate count, code vocabulary uniqueness, Tier-1
gate coverage, code count, reachability/consumer closure, check count, gate-row count, table count,
`S7`/`S9`/`S13` topology, commit-object reference resolution, B1 unconditionality, authority-echo and
runtime-policy separation, placeholder scan (`V-20`), authority immutability (`V-21`). **None** takes the
set of sections changed between two revisions as its subject or as an input. In particular `V-20`
(placeholder scan) targets unfilled-work marker tokens plus a body-less heading, and does not detect a
false prose enumeration — which is why this class of defect escaped the document's own checks.

`TABLE-PREDICATES` (§5.2, lines 377–425) defines `P1`…`P25` (`P3a`/`P3b`, `P5a`/`P5b`,
`P18a`/`P18b`/`P18c`). Their subjects are runtime/structural conditions (`P7` "B1 byte-exact …
unconditional in this revision", `P25` legacy raw-discovery prohibition, etc.). **None** re-derives or
references a changed-section set. Two predicates mention the word "revision" only as a scope qualifier
("Unconditional in this revision"), not as a change-history instrument.

Consequence for review: the row-16 sentence had no authoritative home, no stable identifier, no
re-deriving check, and no predicate — consistent with §3.3's diagnosis and with the fact that a false
claim of this class cannot self-correct.

---

## 5. Limits of this lane

* Section-body hashing is defined on heading-delimited text, so a change confined to the unnumbered
  front matter is not attributed to a section (recorded in §2.7). This does not affect the `4 / 2`
  discrepancy, which was independently reproduced by diff-hunk mapping.
* Section numbering was assumed stable between revision 3 and revision 4; this was checked, not assumed
  (identical 70-key sets).
* Everything above was derived in this worktree from the frozen bytes at `b3056550`. No prior lane memo,
  certification text, or external claim was used as an input to the derivation.
* No build, test, probe, network, provider, model download, or history-rewriting action was performed.
  The specification was **not** modified. The only file written by this lane is this memo.

```
SPEC_MODIFIED = NO
```

---

## 6. Handoff envelope

```
LANE_ID / STATUS / BRANCH / BASE_SHA / HEAD_SHA / MEMO_PATH / MEMO_COMMIT
SPEC_BLOB_VERIFIED / SPEC_SHA256_VERIFIED / SPEC_LINES_VERIFIED
MB_C1_VERDICT = MB_C1_REPRODUCED
CHANGED_BUT_OMITTED = {§1, §2.2, §3.2, §4.1}
DECLARED_BUT_UNCHANGED = {§4.2, §8.7}
PROPOSED_REPLACEMENT_TEXT = (see §3.3)
OTHER_REQUIRED_MIRRORS = NONE
OTHER_OCCURRENCES_OF_EXHAUSTIVE_LIST = NONE
SPEC_MODIFIED = NO
BLOCKERS = NONE
```
