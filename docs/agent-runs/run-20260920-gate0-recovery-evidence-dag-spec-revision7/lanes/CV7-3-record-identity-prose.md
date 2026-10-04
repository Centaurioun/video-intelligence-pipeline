# CV7-3 — Record Identity / Strong-Prose Certification Memo (REVIEW_ONLY)

**Lane:** `CV7-3-record-identity-prose` · **Run:** `run-20260920-gate0-recovery-evidence-dag-spec-revision7`
**Role:** independent FINAL CERTIFICATION lane (record-honesty). No nested delegation. No build, no signing,
no probe, no network, no dependency install, no model download. Read-only git object access only.
**Branch:** `agent/run-20260920-gate0-recovery-evidence-dag-spec-revision7/CV7-3-record-identity-prose`
**Worktree:** `<lane-root>/run-20260920-gate0-recovery-evidence-dag-spec-revision7/lanes/CV7-3-record-identity-prose`
**Subject:** `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` at freeze commit
`9c9d1f7e63b7015cf628aadfd493210a430c02f7`.
**Posture:** adversarial. No parent memo, prior lane memo, or prior verdict was read or trusted. Every
statement below is backed by a command actually run in this worktree.

---

## 0. Lane identity and freeze identity (item 1)

```
$ pwd
<repo-root>
$ git -C <LANE_WORKTREE> rev-parse HEAD
9c9d1f7e63b7015cf628aadfd493210a430c02f7
$ git -C <LANE_WORKTREE> log -1 --format='%H%n%an%n%ad%n%s'
9c9d1f7e63b7015cf628aadfd493210a430c02f7
Centaurioun
Sun Sep 20 19:43:58 2026 +0300
gate0(spec-r7): close the single revision-6 blocker - delete the section 3.3 citation-form universal; revision-7 identity - spec freeze
$ git -C <LANE_WORKTREE> status --short --branch
## agent/run-20260920-gate0-recovery-evidence-dag-spec-revision7/CV7-3-record-identity-prose
(clean)
```

Freeze-identity measurement, taken three independent ways:

```
$ git ls-tree HEAD -- docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
100644 blob c2011ad8874a24d8d3459e20cf6d89d53472ccc1	docs/.../2026-09-20-gate0-recovery-evidence-dag-design.md
$ shasum -a 256 docs/.../2026-09-20-gate0-recovery-evidence-dag-design.md
c74615e36ab334f4e17e014336211a98e2c8eb09e45dd4215688324f04aafc1b
$ git cat-file -p HEAD:docs/.../2026-09-20-gate0-recovery-evidence-dag-design.md | shasum -a 256
c74615e36ab334f4e17e014336211a98e2c8eb09e45dd4215688324f04aafc1b
$ wc -l docs/.../2026-09-20-gate0-recovery-evidence-dag-design.md
1494
$ wc -c docs/.../2026-09-20-gate0-recovery-evidence-dag-design.md
143261
$ git hash-object docs/.../2026-09-20-gate0-recovery-evidence-dag-design.md
c2011ad8874a24d8d3459e20cf6d89d53472ccc1
$ git cat-file -s HEAD:docs/.../2026-09-20-gate0-recovery-evidence-dag-design.md
143261
$ file docs/.../2026-09-20-gate0-recovery-evidence-dag-design.md
Unicode text, UTF-8 text, with very long lines (1193)
```

**Item 1 adjudication: VERIFIED.** Commit `9c9d1f7e63b7015cf628aadfd493210a430c02f7`, spec blob
`c2011ad8874a24d8d3459e20cf6d89d53472ccc1`, sha256
`c74615e36ab334f4e17e014336211a98e2c8eb09e45dd4215688324f04aafc1b`, 1494 lines / 143261 bytes (single
trailing `\n`, no CRLF; `git hash-object` of the worktree bytes reproduces the committed blob, so the
worktree is byte-identical to the frozen object).

**Freeze-commit scope (adversarial cross-check):**

```
$ git diff --stat a7cbe6abda0e7d2960fe9c3d93bd6f7703e44734 9c9d1f7e63b7015cf628aadfd493210a430c02f7
 ...026-09-20-gate0-recovery-evidence-dag-design.md | 69 ++++++++++------------
 1 file changed, 31 insertions(+), 38 deletions(-)
```

The freeze commit's parent is `a7cbe6ab…` (the revision-6 closeout commit), and the freeze commit itself
touches **only** the subject spec. The 11 other paths visible in `git diff 70ed8b67..9c9d1f7e` are the
revision-6 turn's closeout artifacts added by `a7cbe6ab`, not by revision 7. No unrelated path rides along
with the revision-7 freeze.

---

## 1. SELF-IDENTITY (item 2)

### 1.1 Whole-document case-insensitive grep, both directions

```
$ grep -n -i -E 'revision[ _-]?7' "$F"      # 11 hits
$ grep -n -i -E 'revision[ _-]?6' "$F"      # 10 hits
```

**Every `revision[ _-]?7` hit — all current-self-identity (11/11):**

| Line | Text (abridged) | Classification |
|---|---|---|
| 1 | `# … Design Specification — **REVISION 7**` | current-self-identity |
| 3 | `**Run:** run-…-spec-revision7` | current-self-identity (run id) |
| 6 | `**Revision identity:** **REVISION 7** — the single-blocker spec remediation of revision 6.` | current-self-identity (+ lawful predecessor naming) |
| 15 | `**Spec-writing base SHA:** revision 7 was written against base` | current-self-identity (base declaration) |
| 18 | `**Revision-7 self-identity is deliberately absent from this file.**` | current-self-identity (explicit non-self-reference rule) |
| 20 | `their one lawful home is the revision-7 run ledger` | current-self-identity (forward record home) |
| 21 | `` `docs/agent-runs/run-…-spec-revision7/ledger.md` `` | current-self-identity (path) |
| 22 | `revision-7 certification closeout. An artifact cannot carry the identity of the commit that contains it.` | current-self-identity |
| 54 | `**A. Current revision.** **REVISION 7.**` | current-self-identity |
| 65 | `Revision 7 does not reinterpret, supersede or launder revision 6's verdict.` | current-self-identity |
| 1483 | `names no revision-7 edit, and §1.1's history policy governs.` | current-self-identity |

**Every `revision[ _-]?6` hit — all lawful predecessor metadata (10/10):**

| Line | Text (abridged) | Classification |
|---|---|---|
| 6 | `…remediation of revision 6.` | lawful predecessor metadata |
| 7 | `**Immediate predecessor:** **revision 6**, whose frozen subject commit was` | lawful predecessor metadata |
| 9 | `` 93f334a0…. Revision 6's recorded disposition was `` | lawful predecessor metadata |
| 12 | `` …/run-…-spec-revision6/certification-closeout.md `` | lawful predecessor metadata (durable path) |
| 17 | `A revision-6 or earlier measurement is **not** silently attributed to this base.` | lawful predecessor metadata |
| 56 | `**B. Immediate predecessor.** **Revision 6** — frozen subject commit` | lawful predecessor metadata |
| 61 | `**C. Predecessor disposition.** Revision 6 was **not certified**;` | lawful predecessor metadata |
| 62 | `…historical source for revision 6` | lawful predecessor metadata |
| 64 | `` …/run-…-spec-revision6/certification-closeout.md`, with `` | lawful predecessor metadata |
| 66 | `revision 6's verdict.` | lawful predecessor metadata |

**No hit in either set is historical-navigational.** The historical-navigational population lives in the
`revision[ _-]?[1-5]` / `revision-9` family (lines 46, 47, 99, 158, 167, 180, 299, 318, 327, 675, 1116,
1160, 1205, 1212, 1213, 1218, 1225, 1228, 1302, 1313, 1379, 1385, 1431, 1476, 1480, 1481). One trap worth
recording: line 1379's `C² rev-6` and line 43's `rev-6` denote the **governing C² specification**
(`2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md`, rev-6), not the design specification's
own predecessor; line 44's `rev-9` is the frozen v3 implementation plan. These are a different document's
revision numbers and must never be read as this artifact's self/predessor identity.

### 1.2 Stale-current-revision sweep (including hex-qualified phrases)

```
$ for pat in c25be902 4addd9c2 c35416c9 9c9d1f7e c2011ad8 c74615e3 93f334a0 70ed8b67; do grep -c -i "$pat" "$F"; done
c25be902 : 0   # revision-6 spec-writing base — correctly absent
4addd9c2 : 0   # revision-5 subject commit — correctly absent
c35416c9 : 0   # revision-5 spec blob — correctly absent
9c9d1f7e : 0   # THIS revision's freeze commit — correctly absent
c2011ad8 : 0   # THIS revision's freeze blob — correctly absent
c74615e3 : 0   # THIS revision's freeze sha256 — correctly absent
93f334a0 : 2   # lines 9, 58 — predecessor blob
70ed8b67 : 2   # lines 8, 57 — predecessor commit
$ grep -n -o -E '.{0,60}this revision.{0,60}' "$F"
```

Every `this revision` occurrence resolves to revision 7. The two hex-qualified phrases the task singled out
are correct:

- line 1302: `…re-verified again, read-only, at this revision's **spec-writing base** a7cbe6abda0e7d2960fe9c3d93bd6f7703e44734:`
- line 1313: `…it **exists unchanged at this revision's spec-writing base** a7cbe6ab…`

`a7cbe6abda0e7d2960fe9c3d93bd6f7703e44734` is the controller-branch commit `a7cbe6ab…`
("gate0(spec-r6): record child-lane closure and worktree cleanup"), and it **is an ancestor** of the freeze
commit (`git merge-base --is-ancestor … → YES`). No surviving stale current-revision reference exists.

### 1.3 Predecessor metadata independently re-verified

```
$ git log -1 --format='%H %s' 70ed8b67437a562d4fbe57193b1e3929822c6db6
70ed8b67437a562d4fbe57193b1e3929822c6db6 gate0(spec-r6): revision-6 spec-representation remediation - spec freeze
$ git ls-tree 70ed8b67… -- docs/.../2026-09-20-gate0-recovery-evidence-dag-design.md
100644 blob 93f334a07625a6ef74082c7c14b2ea156d36e969
$ git cat-file -p 70ed8b67…:docs/...design.md | shasum -a 256 ; git cat-file -p …| wc -l
d3b6832797bf9232237c4f87a44e9a3cee5caf1fe0bf4531e61c6d093323029f   (1501 lines)
$ git ls-tree 9c9d1f7e… -- docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision6/
100644 blob 715caab4a47f0830b2a015cb6d31054dd0de9c68  …/certification-closeout.md
100644 blob 981483f01b41563c9e5a921fcf0b26633d1f1716  …/ledger.md
$ git show 9c9d1f7e…:docs/agent-runs/…-spec-revision6/certification-closeout.md | grep -n 'GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_NOT_CERTIFIED'
8:PRIMARY_DISPOSITION         = GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_NOT_CERTIFIED
29:PREDECESSOR DISPOSITION       GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_NOT_CERTIFIED
```

- Predecessor = **Revision 6**, subject commit `70ed8b67437a562d4fbe57193b1e3929822c6db6` — exists, is the
  revision-6 spec freeze. **MATCHES** the document.
- Predecessor blob `93f334a07625a6ef74082c7c14b2ea156d36e969` — **MATCHES** the file content at that commit.
- Disposition `GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_NOT_CERTIFIED` — **MATCHES** the cited revision-6
  closeout's recorded `PRIMARY_DISPOSITION`.
- Closeout cited (line 12/64) exists at the freeze: `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision6/certification-closeout.md`. **CITED CLOSEOUT PRESENT.**

**Item 2 adjudication: PASS.** `SPEC_SELF_IDENTITY = REVISION_7`. Predecessor identity, blob and
disposition are truthful at the freeze; every `revision 6`/`revision 7` hit is current-self-identity or
lawful predecessor metadata; zero stale current-revision references.

---

## 2. SELF-REFERENCE — hex inventory (item 3)

### 2.1 Full 40-hex inventory (`grep -n -o -E '\b[0-9a-f]{40}\b'`)

| Line(s) | Value | Class | Independent check |
|---|---|---|---|
| 8, 57 | `70ed8b67437a562d4fbe57193b1e3929822c6db6` | **predecessor** (r6 subject commit) | exists; is the r6 spec freeze |
| 9, 58 | `93f334a07625a6ef74082c7c14b2ea156d36e969` | **predecessor** (r6 spec blob) | equals file content at `70ed8b67…` |
| 16, 1302 | `a7cbe6abda0e7d2960fe9c3d93bd6f7703e44734` | **base** (this revision's spec-writing base) | exists; ancestor of the freeze commit |
| 23 | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | **authority** (declared canonical `main`) | `git rev-parse main` = `e551bec3…` (`docs: align executor-aware subagent policy`) |
| 42 | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` | **authority** (CANONICAL_CONTRACTS.md blob) | `git rev-parse a7cbe6ab:docs/architecture/CANONICAL_CONTRACTS.md` → same |
| 43, 167, 1339 | `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` | **authority** (governing C² spec rev-6 blob) | `git rev-parse a7cbe6ab:docs/superpowers/specs/2026-09-13-…-c2-hostname-resolver-evidence-design.md` → same |
| 44, 168 | `f6b89017f61ffc5dce4e6b1f2fe9929b268b353f` | **authority** (frozen v3 plan rev-9 blob) | `git rev-parse a7cbe6ab:docs/superpowers/plans/2026-09-14-…-v3-implementation-plan.md` → same |
| 45 | `1454b4649872905ef49d12191ddfaf6e96d0481d` | **authority** (historical recovery design blob) | `git rev-parse a7cbe6ab:docs/audits/2026-09-19-…-reproducibility-recovery-design.md` → same |

### 2.2 Full 64-hex inventory (`grep -n -o -E '\b[0-9a-f]{64}\b'`)

| Line(s) | Value | Class | Context |
|---|---|---|---|
| 657, 928 | `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` | **measured constant** | `B1`'s expected `sha256(S8_VERIFIER_EXTRACTION_BYTES)` (§10.2 declares it normative authority) |
| 696 | `7620baf7f1883f4778da1f1b4d99d7b54b5e11ccaf15c3c90102d29ef358b8bc` | **measured constant** | fixture's `SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY` (§8.5) |

### 2.3 Abbreviated hex (`\b[0-9a-f]{7,}…`)

| Line | Value | Class |
|---|---|---|
| 646 | `3a2c93d0…` | measured constant (rendered entitlement file `sha256`) |
| 1302, 1313 | `d6a3b10…` | base (revision-3 spec-writing base; `d6a3b10852dfcaf0ac9cfe6a460152fe809b1cf1` exists) |
| 1302, 1313 | `7a1f75d9…` | base (revision-4 spec-writing base; `7a1f75d92df8e460745134fb5a178f6f07452078` exists) |
| 1313 | `a7cbe6ab…` | base (this revision's spec-writing base) |

**Self-reference rule intact.** Lines 18–22 state the rule verbatim:

> **Revision-7 self-identity is deliberately absent from this file.** This document carries **no** commit
> SHA, tree SHA, blob id or digest of its own revision: those identities do not exist until the freeze, and
> their one lawful home is the revision-7 run ledger (…) together with the revision-7 certification closeout.
> An artifact cannot carry the identity of the commit that contains it.

The general form survives at line 882 (`a commit cannot carry its own SHA`) and lines 225–227 (`S10`/`B`
forward-recording). **Item 3 adjudication: PASS** — no 40-hex or 64-hex string is revision 7's own freeze
commit, blob or sha256 (`9c9d1f7e` / `c2011ad8` / `c74615e3` each grep to 0 hits); every string classifies as
predecessor, authority, base, or measured constant; the document's own stated rule is present and intact.

---

## 3. §3.3 REMEDIATION and the new §17 sentence (item 4)

### 3.1 The old universal is ABSENT

Exact r6→r7 removal (`git diff -U0 70ed8b67 9c9d1f7e`, old lines 249–256):

```
@@ -249,8 +248,0 @@
-**Authority citation form.** Where a derived fact's authority is a table, that authority is cited by the
-table's **stable identity** (`TABLE-NODES`…`TABLE-VERIFICATION-CHECKS`, §17), and that identity **is**
-authority. An inline **section number** written beside a stable identity — and the `Section (navigational)`
-column of §17's directory — is **navigational prose only**: it is not itself authority, it may drift as the
-document is reorganised, and no closure duty attaches to it. Where a row's authority is a set declared in
-prose rather than a table, that row names the section declaring the set and is counted as citing a
-prose-set authority (§3.2, §4.3).
-
```

The surrounding text now reads (r7 lines 246–249, unchanged from r6):

```
246: table.** If a later revision adds or removes a row, the table changes and the echo is corrected by
247: re-derivation — never the reverse. The stable table identities are defined in §17.
248:
249: | Quantity | Declared echo | Authority for the echo | Checked by |
```

`grep -n -i -E 'cit(e|ed|ation)'` over the whole document returns exactly three hits: line 458 (invariant
names so a reviewer "can cite one name"), line 1377 (`V-19` "both present and cited"). Line 249's
`grep -o -E 'TABLE-[A-Z0-9-]+'` census shows 100% of remaining `TABLE-*` tokens are concrete table
identifiers, never a citation-form rule.

### 3.2 No equivalent stable-citation universal survives

Falsification attempts and results:

| Probe | Command / target | Result |
|---|---|---|
| Rule-shaped phrasing | `grep -n -i -E "one (particular\|single) form\|uniform(ly)? cit\|always cited\|must be cited\|cited by (its\|the) (stable\|table)\|cite(d)? by (a\|the) stable"` | **0 hits (exit 1)** |
| Any "authorities are cited …" | `grep -n -i -E 'authorit(y\|ies) (is\|are)\|is cited\|are cited'` | lines 184, 238, 882 only — none is a citation-form rule (line 238 is the §3.3 count/authority preamble; 882 is the entitlement-constant authority) |
| Nearest near-miss universal | line 1387: `Every row of TABLE-VERIFICATION-CHECKS whose subject is a table is bound to **that table by identity**` | **NOT equivalent.** It governs *check→table instrument binding* (§15 "Honest limits"), not how a derived fact's authority is cited, and says nothing about §3.3's column. It is **unchanged** by revision 7 (byte-identical §15 region, see 3.4). |
| §3.3 column one-syntax claim | full read of §3.3 lines 235–262 | none; the preamble explicitly declares **two** authority forms |

### 3.3 The §3.3 echo table remains interpretable row-by-row

`awk '/^\| Quantity \|/,/^$/'` extraction from **both** revisions, `diff` → **byte-identical** (14 lines
each: header, separator, 12 data rows). All twelve authority cells, independently classified:

| # | Quantity | Authority cell | Form | Resolvable? |
|---|---|---|---|---|
| 1 | Nodes | ``row count of `TABLE-NODES` (§3.1)`` | stable `TABLE-*` identity | yes (12 `S`-rows counted) |
| 2 | Conditional nodes | `§3.2` | **prose-set authority** (empty set declared in §3.2) | yes — §3.2 declares "This revision declares no conditional node" |
| 3 | Stages | ``row count of `TABLE-STAGES` (§4.1)`` | stable identity | yes (9 `N`-rows counted) |
| 4 | **Sub-stages** | `row count of the §4.2 sub-stage table` | section-located table, **no stable id** — *former counterexample #1* | yes (5 sub-stage rows counted) |
| 5 | Rank groups | `distinct ranks in §4.3` | **prose-set authority** (rank set declared in §4.3) | yes — §4.3 declares ranks `0`…`9`, "the complete rank-group set" |
| 6 | Dependency edges | ``row count of `TABLE-EDGES` (§4.4)`` | stable identity | yes (28 rows) |
| 7 | Declared non-edges | ``row count of `TABLE-NONEDGES` (§4.5)`` | stable identity | yes (3 rows) |
| 8 | Predicates | ``row count of `TABLE-PREDICATES` (§5.2)`` | stable identity | yes (29 rows) |
| 9 | Distinct failure codes | ``row count of `TABLE-CODES` (§13.1)`` | stable identity | yes (29 rows) |
| 10 | Verification checks | ``row count of `TABLE-VERIFICATION-CHECKS` (§15)`` | stable identity | yes (21 rows) |
| 11 | Tier-1 gate rows | ``row count of `TABLE-TIER1-GATE` (§14.2)`` | stable identity | yes (21 rows) |
| 12 | **Load-bearing machine-readable tables** | `row count of the table directory in §17 (each row names one stable table id)` | section-located directory, **no stable id** — *former counterexample #2* | yes (8 directory rows) |

Independent supporting counts (all taken in this worktree):
`§3.1` 12 node rows · `§4.1` 9 stage rows · `§4.2` 5 sub-stage rows · `§4.3` 10 distinct rank values ·
`TABLE-EDGES` 28 rows · `TABLE-NONEDGES` 3 rows · `§5.2` 29 predicates · `§13.1` 29 codes ·
`§15` 21 checks · `§14.2` 21 rows · `§17` directory 8 rows. Each authority cell resolves.

**Both former counterexample cells are UNCHANGED and now need NO exception.** The table is byte-identical
r6→r7, so cells 4 and 12 are verbatim preserved. No exception is required because: (i) the only text that
made them counterexamples was the deleted universal; (ii) no surviving rule mandates `TABLE-*`-identity
citation; (iii) both remain **table** authorities under §3.3's preamble — the §4.2 sub-stage table and the
§17 directory are tables *in this document*, so the preamble's dichotomy ("a table … for every row except
the two whose authority is a set declared in prose", §3.2 and §4.3) still holds exactly. `grep -n -i -E
'counterexample|two rows|exempt'` finds no text calling either row an exception (only the unrelated
retention-mode/entitlement exemptions and the §17 line-budget exception at line 1446).

### 3.4 Basis for the "unchanged" claims

```
$ diff <(git show 70ed8b67…:spec | awk '/^\| Quantity \|/,/^$/' | grep '^|')  <(awk … r7)   → IDENTICAL
$ diff <(git show 70ed8b67…:spec | grep '^| `TABLE-') <(grep '^| `TABLE-' r7)              → IDENTICAL (8 rows)
$ diff <(git show 70ed8b67…:spec | sed -n '68,94p')  <(sed -n '68,94p' r7)                 → IDENTICAL (§1.1.D/E/F)
$ diff <(git show 70ed8b67…:spec | sed -n '1363,1400p') <(sed -n '1355,1392p' r7)          → IDENTICAL (§15)
```

### 3.5 The NEW §17 navigational sentence — adjudication

r7 lines 1454–1459:

> **Table directory — the authority for §3.3's load-bearing-table echo.** Each row names one stable table
> identity. `V-15` counts the rows of this directory and compares the result with §3.3's declared echo; the
> row counts of the individual tables are **not** restated here. **Section numbers are navigational prose,
> not authority.** The `Section (navigational)` column of this directory, and an inline section number
> written beside a table identity elsewhere in this document, are navigational aids only: they are **not**
> themselves authority, they may drift as the document is reorganised, and no closure duty attaches to them.

Falsification attempts against its literal truth:

| Probe | Finding | Falsifier? |
|---|---|---|
| §3.3 cell 2 is literally the number `§3.2`, inside a column headed "Authority for the echo" | §3.3's own preamble (lines 237–240) declares that row's authority to be *the set declared in prose in §3.2*, so the number is a locator, not the authority | No — reconciliable, and the preamble is adjacent |
| §3.3 cell 5 is `distinct ranks in §4.3` | §4.3 declares the rank set in prose ("the complete rank-group set"); `V-3` re-derives its cardinality from that statement. Authority = the set, not the number | No |
| §15 method cells locate tables by section (`§4.3`, `§4.4`, `§4.1`, `§4.2`) | Navigational locators for checks that are separately bound to tables by identity (line 1387) | No |
| `P17`/`V-19` reference `§2.2` | Their requirement is citation by `decision_record_id`; the duty attaches to the record id, not the section number | No |
| §16.2 closure duties | Attach to identifier literals `P-MB-*` / `MB-*` and two named closeouts; **not** to any section number | No — consistent |
| Are section numbers with a table identity actually present, or is the clause vacuous? | `grep -o -E 'TABLE-[A-Z0-9-]+` \(§[0-9.]+\)'` → 8 hits (lines 251, 253, 256–261) | Clause is non-vacuous and TRUE |

**Adjudication: TRUE and NON-BLOCKING.**
- *Literally true:* no text in the artifact makes a section number an authority; every authority relation is
  carried by a table identity, a prose-declared set, a blob, a `decision_record_id`, or an identifier
  literal. The claim survives all six probes.
- *Non-universal about citation form:* it is universal *over section numbers* (a status claim) but prescribes
  **no** citation syntax and asserts nothing about how many forms an authority cell may take. It cannot be
  read as reinstating the deleted "Authority citation form" universal.
- *No completeness obligation:* no counting, presence, or "every … must" requirement. It does not require any
  table identity to carry an inline section number, nor any section number to exist.
- *No style obligation:* no imperative, no `must`, no prescribed formatting.
- *Reason it is not a (d)-class unrelated change:* it is the §3.3 paragraph's navigational-prose clause
  relocated to its natural home; the prior §17 sentence explicitly deferred to §3.3 ("in the sense §3.3
  states"), so after the deletion a §17 rewrite was **directly necessary** to avoid a dangling
  back-reference. Scope is broader than the deleted clause (it generalises from "an inline section number
  beside a stable identity" to "section numbers"), recorded as OBS-1 below; it changes no design
  requirement, count, table, node, edge, predicate, code, check or gate row.

---

## 4. §1.1.F and new completeness assertions (item 5)

§1.1.F (lines 86–94) is **byte-identical** to r6 (see 3.4 diff of lines 68–94). It states the section "does
**not** claim, and no other section of this specification may claim, that: all sections changed; every change
is listed; **every authority cell of any table uses one particular form**; all previous defects are listed
here; or any other derived or exhaustive property of Git history."

**Is it still contradicted by any other section?** No. The single contradicting text was the §3.3
"Authority citation form" universal, now deleted (§3). Probes for a replacement are in 3.2 and all return
negative. §3.3's surviving preamble asserts two authority forms with two named exceptions, i.e. it
affirmatively declares **more than one** form — the opposite of the forbidden claim.

**Was any new strong completeness assertion introduced by this revision?** The complete added-line census
(`git diff -U0`, 31 insertions) is: 24 lines of revision-identity/predecessor/base metadata, 2 §14.3 base
re-points, 4 §17 navigational-sentence lines, 1 §17 `revision-7 edit` line. The only new normative-shaped
prose is the §17 navigational sentence — analysed in 3.5: a *negative status* claim (section numbers are
not authority; no closure duty attaches), not a completeness claim, and it imposes no obligation. The
pre-existing §3.3 preamble and §15 "Honest limits" universal (line 1387) are unchanged, not new.

**Item 5 adjudication: PASS — `SECTION_1_1_F_CONTRADICTION = NO`; no new strong completeness assertion.**

---

## 5. Changed-section list and history policy (item 6)

- `grep -n -i -E 'changed|change log|changelog'` (14 hits) — every hit is either the §1.1.D prohibition, a
  "byte-unchanged" authority-state cell, an unrelated "changed Requirements blob" engineering statement, or
  the §17 paragraph's own disclaimer (line 1482: `**Nothing in this paragraph is a changed-section list**;
  it names no revision-7 edit, and §1.1's history policy governs.`).
- `grep -n -i -E 'revision[ _-]?7 (changed|changes|only|edits)|changed only'` → **0 hits.** No
  "Revision 7 changed only X, Y, Z" enumeration anywhere.
- `grep -n -i 'exhaustive'` (6 hits): line 52 and 69 verbatim preserve the §1.1.D prohibition; line 88 is
  §1.1.F; lines 610/737/826 are §8.3/§8.6 special-slot and digest-key exhaustiveness — unrelated schema
  content, unchanged.
- **History policy preserved:** `**D. History policy — normative.**` (line 68), `**E. Historical defect
  records.**` (line 80), `**F. Explicit non-claims.**` (line 86) — all three present, and lines 68–94 are
  byte-identical to revision 6.

**Item 6 adjudication: PASS.**

---

## 6. Full changed-hunk classification (item 7)

Diff basis: `git diff -U3 70ed8b67437a562d4fbe57193b1e3929822c6db6 9c9d1f7e63b7015cf628aadfd493210a430c02f7
-- docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` → 7 hunks, 31 insertions /
38 deletions. Classification code: **(a)** revision-7 identity/predecessor metadata · **(b)** the §3.3
deletion · **(c)** directly necessary grammar/cross-reference adjustment · **(d)** unrelated normative change.

| # | Hunk (old→new) | Lines changed | Content | Class |
|---|---|---|---|---|
| H1 | `@@ -1 +1 @@` | 1=1 | Title `**REVISION 6**` → `**REVISION 7**` | (a) |
| H2 | `@@ -3 +3 @@` | 1=1 | Run id `…spec-revision6` → `…spec-revision7` | (a) |
| H3 | `@@ -6,4 +6,4 @@` | 4=4 | Revision identity + immediate predecessor (r5 commit/blob/disposition → r6 commit `70ed8b67…`/blob `93f334a0…`/disposition `…FINAL_NOT_CERTIFIED`) | (a) |
| H4 | `@@ -12,2 +12,2 @@` | 2=2 | Predecessor closeout path revision5→revision6; `Revisions 1–4` → `Revisions 1–5` | (a) |
| H5 | `@@ -15,4 +15,4 @@` | 4=4 | Spec-writing base `c25be902…` → `a7cbe6ab…`; `revision-5 or earlier` → `revision-6 or earlier`; `Revision-6 self-identity…` → `Revision-7 self-identity…` | (a) |
| H6 | `@@ -20,3 +20,3 @@` | 3=3 | Lawful record home paths revision6→revision7 (ledger + closeout) | (a) |
| H7 | `@@ -54 +54 @@` | 1=1 | §1.1.A `**REVISION 6.**` → `**REVISION 7.**` | (a) |
| H8 | `@@ -56,3 +56,3 @@` | 3=3 | §1.1.B predecessor r5 commit/blob → r6 commit/blob; `Revisions 1–4`→`1–5` | (a) |
| H9 | `@@ -61,2 +61,2 @@` | 2=2 | §1.1.C `Revision 5 was not certified` → `Revision 6 was not certified` | (a) |
| H10 | `@@ -64,3 +64,3 @@` | 3=3 | §1.1.C closeout path revision5→revision6; replaces the r6 phrase "changes the **representation** of derived history" with `Revision 7 does not reinterpret, supersede or launder revision 6's verdict.` | (a) — predecessor/self identity only; removes a claim about what the predecessor changed, introduces no design requirement |
| H11 | `@@ -249,8 +248,0 @@` | 8=0 | **§3.3 deletion** of the whole `**Authority citation form.**` paragraph (7 lines) + its blank line | (b) |
| H12 | `@@ -1310 +1302 @@` | 1=1 | §14.3 first base re-point: `this revision's **spec-writing base** c25be902…` → `a7cbe6ab…` | (a)+(c) — the turn's own base identity, and directly necessary because the spec-writing base changed this turn |
| H13 | `@@ -1321 +1313 @@` | 1=1 | §14.3 second base re-point: `exists unchanged at this revision's spec-writing base c25be902…` → `a7cbe6ab…` | (a)+(c) — same; claim shape otherwise identical, and **independently re-measured** in §7 below |
| H14 | `@@ -1464,3 +1456,4 @@` | 3=4 | §17: replaces "The `Section (navigational)` column is navigational prose only, in the sense §3.3 states: it is **not** authority and no closure duty attaches to it." with the new 4-line navigational sentence | (c) — the old text's deferral to §3.3 would dangle after H11; directly necessary relocation of the navigational-prose status wording (scope note OBS-1) |
| H15 | `@@ -1490 +1483 @@` | 1=1 | §17 `names no revision-6 edit` → `names no revision-7 edit` | (a) |

Arithmetic closes exactly: identity hunks H1–H10 = 24 removed / 24 added; H11 = 8/0; H12–H13 = 2/2;
H14 = 3/4; H15 = 1/1 → **38 removed / 31 added**, matching diffstat. **No line of the revision-7 spec diff
is unaccounted for.**

**Item 7 adjudication: PASS. `UNRELATED_NORMATIVE_CHANGES = NONE`.** No (d)-class hunk exists. Every changed
line is revision-7 identity/predecessor metadata, the §3.3 deletion, or a directly necessary
grammar/cross-reference/base adjustment.

---

## 7. §14.3 base re-points re-measured at the NEW named base (item 8)

All eight sub-claims re-run against `a7cbe6abda0e7d2960fe9c3d93bd6f7703e44734` (read-only `git show` /
`git grep`), plus the cross-base byte-identity claim.

**8.1 v3 certification walk is a hard stub at `scripts/verify-stage-b-sandbox.py:453`**

```
$ git show a7cbe6ab:scripts/verify-stage-b-sandbox.py | grep -n 'V3_CERTIFICATION_WALK_NOT_YET_WIRED'
453:            "failure_code": "V3_CERTIFICATION_WALK_NOT_YET_WIRED",
```
Line 453, exact token, inside a path that returns `{"status": "NEEDS_WORK", "verdict": "NEEDS_WORK",
"promoting": False, "failure_code": "V3_CERTIFICATION_WALK_NOT_YET_WIRED", "failing_predicate": None}` after
`validate_stage_b_v3_receipt(receipt)` alone. **TRUE.**

**8.2 The verifier CLI has no app/bundle/digest argument; its `add_argument` surface is the seven named names**

```
$ git show a7cbe6ab:scripts/verify-stage-b-sandbox.py | grep -n 'add_argument' ; … | grep -c add_argument
531: "receipt"   532: "--repeat-receipt"   533: "--allow-real"   534: "--os-evidence-capture"
536: "--target-safety-artifact"   538: "--now"   539: "--certification-surface"      → 7
```
Exactly **7** `add_argument` calls, and the set is **exactly** `receipt`, `--repeat-receipt`, `--allow-real`,
`--os-evidence-capture`, `--target-safety-artifact`, `--now`, `--certification-surface`. No app/bundle/digest
argument. **TRUE.**

**8.3 The controller requires a caller-supplied bundle path**

```
$ git show a7cbe6ab:scripts/stage-b-signed-controller.py | grep -n '"--app"'
544:    parser.add_argument("--app", required=True)
```
**TRUE** (spec cites `scripts/stage-b-signed-controller.py:544`).

**8.4 The producer emits its bundle path and nothing captures it**

```
$ git show a7cbe6ab:scripts/stage-b-build-app.sh | grep -n 'echo "\$APP"'
23:echo "$APP"
```
**TRUE** (spec cites `scripts/stage-b-build-app.sh:23`).

**8.5 The entitlement-allowlist code exists nowhere**

```
$ git grep -n 'ENTITLEMENT_ALLOWLIST_VIOLATION' a7cbe6ab -- '*.py'   → (no output, exit 1)
$ git grep -c 'ENTITLEMENT_ALLOWLIST_VIOLATION' a7cbe6ab            → 0 Python files; only .md docs (incl. this spec)
```
No Python file matches. **TRUE** as stated ("matches no Python file").

**8.6 No admissible verifier-derived `C07` precedent; the validator defaults to `NOT_OBSERVED` /
`SIGNED_BUNDLE_NOT_PRESENT` on a caller-supplied inventory**

```
$ git grep -n 'inventory' a7cbe6ab -- 'scripts/target-safety-validate.py'
122:def _entitlement_check(inventory_path: str | None) -> tuple[...]
124:    if inventory_path is None:
125:        return _not_observed("C07_entitlement_inventory", "signed_bundle",
126:                             "SIGNED_BUNDLE_NOT_PRESENT"), None
```
The C07 check takes a caller-supplied inventory path and defaults to
`NOT_OBSERVED`/`SIGNED_BUNDLE_NOT_PRESENT`. **TRUE.**

**8.7 Design-ruling authority path exists, and its absence at the revision-3 base**

```
$ git ls-tree a7cbe6ab -- docs/gates/gate0/rulings/
100644 blob 8259d48aac1bac40878a5288fc70e95f353431ac  docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md
$ git show a7cbe6ab:docs/gates/gate0/rulings/…-design-ruling.md | shasum -a 256
ef4af90a0f375ec8970d35790f9cccc5710c19a600873b048908821e41858c48
$ git ls-tree d6a3b10852dfcaf0ac9cfe6a460152fe809b1cf1 -- docs/gates/gate0/rulings/    → (empty)
$ git ls-tree 7a1f75d92df8e460745134fb5a178f6f07452078 -- docs/gates/gate0/rulings/
100644 blob 8259d48aac1bac40878a5288fc70e95f353431ac  …/2026-09-20-recovery-evidence-dag-design-ruling.md
```
Path **present** at `a7cbe6ab` (blob `8259d48aac1bac40878a5288fc70e95f353431ac`), **absent** at the
revision-3 base `d6a3b10…`, **present with the identical blob** at the revision-4 base `7a1f75d9…`.
**TRUE.**

**8.8 `scripts/` and `docs/gates/gate0/rulings/` byte-identical across the two bases**

```
$ git rev-parse 7a1f75d9:scripts  a7cbe6ab:scripts
c5a00cc4b3d0d8005669a3e69ae0dd2c948e1024   c5a00cc4b3d0d8005669a3e69ae0dd2c948e1024
$ git rev-parse 7a1f75d9:docs/gates/gate0/rulings  a7cbe6ab:docs/gates/gate0/rulings
72f450353f74e77c6fcf7871c07149461aee6a10   72f450353f74e77c6fcf7871c07149461aee6a10
$ git diff --stat 7a1f75d9 a7cbe6ab -- scripts/   → (empty)
$ git diff --stat 7a1f75d9 a7cbe6ab -- docs/gates/gate0/rulings/   → (empty)
```
Identical Git tree object ids and empty diffs for both directories. **TRUE.**

**Item 8 adjudication: PASS.** Both §14.3 base re-points are truthful at the new named base
`a7cbe6abda0e7d2960fe9c3d93bd6f7703e44734`; all eight sub-claims reproduce, including the cross-base
byte-identity claim. The re-points are also *non-vacuous*: the old base `c25be902…` is a real commit and
`a7cbe6ab…` is a later controller-branch commit, so the statement is a genuine re-pointing rather than a
no-op.

---

## 8. Residual observations (all NON-BLOCKING)

| Id | Observation | Why non-blocking |
|---|---|---|
| OBS-1 | The new §17 sentence generalises the deleted §3.3 navigational clause from "an inline section number written beside a stable identity" to "Section numbers are navigational prose, not authority." | Semantically identical in effect (navigational-only, not authority, may drift, no closure duty), verified TRUE against the document, changes no design content, and is the necessary relocation of H11's orphaned clause. Recorded as a scope expansion for the record. |
| OBS-2 | §3.3's cells 2 and 5 hold bare section numbers (`§3.2`, `distinct ranks in §4.3`) in a column headed "Authority for the echo"; §17's "section numbers are not authority" sentence is only reconcilable with them through §3.3's own preamble ("a set declared in prose"). | The preamble is adjacent and explicit, naming exactly those two rows. No ambiguity survives for a careful reader; no check depends on the section number itself. |
| OBS-3 | §15 line 1387's universal ("Every row of `TABLE-VERIFICATION-CHECKS` whose subject is a table is bound to that table by identity") is the nearest surviving stable-identity universal. | Different relation (check→table *binding*, not authority citation form); unchanged by revision 7; not within §1.1.F's enumerated non-claims. Explicitly not classified as an equivalent stable-citation universal. |
| OBS-4 | The revision-7 ledger/closeout the spec names as the lawful home of its own identities (lines 20–22) do not exist at the freeze commit (`git ls-tree 9c9d1f7e -- docs/agent-runs/run-…-revision7/` → empty). | The sentence is forward-recording ("their one lawful home **is**…"), the same convention revision 6 used; identities cannot exist before the freeze. This lane writes the first artifact under that path. |
| OBS-5 | Line 23's "Canonical `main`: `e551bec3…` — unmodified, verified at both boundaries" is consistent with the local `main` ref (`git rev-parse main` → `e551bec3…`), but remote equality is not independently re-verifiable here. | Unchanged from revision 6 (not a revision-7 changed line); this lane is network-prohibited by contract, so the claim is recorded as `NOT_INDEPENDENTLY_VERIFIED` rather than contradicted. No revision-7 blocker arises from an inherited metadata line. |

---

## 9. Verdict envelope

```
CV7_3_VERDICT = CV7_3_CERTIFIED
FREEZE_COMMIT = 9c9d1f7e63b7015cf628aadfd493210a430c02f7
SPEC_BLOB = c2011ad8874a24d8d3459e20cf6d89d53472ccc1
SPEC_SHA256 = c74615e36ab334f4e17e014336211a98e2c8eb09e45dd4215688324f04aafc1b
SPEC_LINES = 1494
SPEC_SELF_IDENTITY = REVISION_7
AUTHORITY_CITATION_FORM_UNIVERSAL_PRESENT = NO
EQUIVALENT_STABLE_CITATION_UNIVERSAL_PRESENT = NO
SECTION_1_1_F_CONTRADICTION = NO
UNRELATED_NORMATIVE_CHANGES = NONE
MATERIAL_BLOCKERS = NONE
EFFECTIVE_MODEL = deepseek-flash (provider deepseek-official), reasoningEffort=high — observed in this
                  session's own harness metadata record:
                  {"provider":"spawn","agentProvider":"deepseek-official",
                   "agentModel":"deepseek-flash","agentReasoningEffort":"high"} (DSH session
                  bd2f6e27-fd5a-48a2-8d09-42ab3a5484c0), consistent with ~/.dsh/settings.yaml
                  agent-default-model {provider: deepseek-official, model: deepseek-flash,
                  reasoningEffort: high}. No self-escalation; no nested delegation.
```

**Verdict rationale.** The revision-7 artifact self-identifies as REVISION 7 in the title, the revision-identity
block, §1.1.A, the run id and the §17 history-policy sentence; its predecessor is Revision 6 with the correct
subject commit, blob, disposition and cited closeout; no stale current-revision reference survives, including
the hex-qualified base phrases. The artifact contains no identity of itself, and states that rule explicitly.
The single revision-6 blocker — §3.3's "Authority citation form" universal — is deleted, no equivalent
survives, and the echo table is byte-identical, row-by-row interpretable, and needs no exception for either
former counterexample. The new §17 navigational sentence is literally true, non-universal about citation
form, and creates no completeness or style obligation. §1.1.F is no longer contradicted and no new strong
completeness assertion was added. All 31 inserted / 38 deleted lines classify as identity metadata, the §3.3
deletion, or a directly necessary cross-reference/base adjustment — zero unrelated normative changes — and
both §14.3 base re-points independently reproduce at `a7cbe6ab…`, down to the eight sub-claims and the
cross-base byte-identity of `scripts/` and `docs/gates/gate0/rulings/`.

---

## Appendix — command log (all read-only; `$F` = `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`)

```
git -C <LANE> status --short --branch ; git -C <LANE> rev-parse HEAD ; git -C <LANE> log -1 --format='%H%n%an%n%ad%n%s'
git -C <LANE> ls-tree HEAD -- $F ; shasum -a 256 $F ; git cat-file -p HEAD:$F | shasum -a 256
wc -l $F ; wc -c $F ; git hash-object $F ; git cat-file -s HEAD:$F ; file $F
git diff --no-color -U3 70ed8b67437a562d4fbe57193b1e3929822c6db6 9c9d1f7e63b7015cf628aadfd493210a430c02f7 -- $F
git diff --no-color --stat 70ed8b67… 9c9d1f7e… ; git diff --stat a7cbe6ab… 9c9d1f7e…
grep -n -i -E 'revision[ _-]?6' $F ; grep -n -i -E 'revision[ _-]?7' $F ; grep -n -i -E 'revision[ _-]?[0-9]+' $F
grep -n -o -E '\b[0-9a-f]{40}\b' $F ; grep -n -o -E '\b[0-9a-f]{64}\b' $F ; grep -n -o -E '\b[0-9a-f]{7,}(…|\.\.\.)' $F
for pat in c25be902 4addd9c2 c35416c9 9c9d1f7e c2011ad8 c74615e3 93f334a0 70ed8b67; do grep -c -i "$pat" $F; done
grep -n -i 'stable' $F ; grep -n -i -E 'cit(e|ed|ation)' $F ; grep -n -i -E 'authorit(y|ies) (is|are)|is cited|are cited' $F
grep -n -i 'navigational' $F ; grep -n -o -E 'TABLE-[A-Z0-9-]+' $F | sort | uniq -c
grep -n -i -E 'one (particular|single) form|uniform(ly)? cit|always cited|must be cited' $F
grep -n -i -E 'changed|change log|changelog' $F ; grep -n -i -E 'revision[ _-]?7 (changed|changes|only|edits)|changed only' $F
grep -n -i 'exhaustive' $F ; grep -n -E '^\*\*[DEF]\. ' $F ; grep -n -i 'exception' $F ; grep -n -i -E 'counterexample|two rows|exempt' $F
git show 70ed8b67…:$F | awk '/^\| Quantity \|/,/^$/' | grep '^|'   # vs r7 → byte-identical
sed -n '68,94p' $F ; sed -n '1355,1392p' $F ; sed -n '1440,1494p' $F ; sed -n '1292,1331p' $F
sed -n '/^### 4.2/,/^### 4.3/p' $F ; sed -n '/^### 4.3/,/^### 4.4/p' $F
git show a7cbe6ab…:scripts/verify-stage-b-sandbox.py | grep -n -E 'add_argument|V3_CERTIFICATION_WALK_NOT_YET_WIRED'
git show a7cbe6ab…:scripts/stage-b-signed-controller.py | grep -n '"--app"'
git show a7cbe6ab…:scripts/stage-b-build-app.sh | grep -n 'echo "\$APP"'
git grep -n 'ENTITLEMENT_ALLOWLIST_VIOLATION' a7cbe6ab… -- '*.py'   # exit 1 (none)
git grep -n 'inventory' a7cbe6ab… -- 'scripts/target-safety-validate.py'
git ls-tree a7cbe6ab… -- docs/gates/gate0/rulings/ ; git ls-tree d6a3b10… -- docs/gates/gate0/rulings/
git rev-parse 7a1f75d9…:scripts a7cbe6ab…:scripts ; git rev-parse 7a1f75d9…:docs/gates/gate0/rulings a7cbe6ab…:docs/gates/gate0/rulings
git diff --stat 7a1f75d9… a7cbe6ab… -- scripts/ ; git diff --stat 7a1f75d9… a7cbe6ab… -- docs/gates/gate0/rulings/
git ls-tree 9c9d1f7e… -- docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision6/
git show 9c9d1f7e…:docs/agent-runs/…-spec-revision6/certification-closeout.md | grep -n 'GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_NOT_CERTIFIED'
env | grep -i -E 'DSH_|MODEL|REASON|DEEPSEEK' ; zstd -dc <session>/session.v3.jsonl.zstd | grep -o '"agentProvider":"[^"]*","agentModel":"[^"]*","agentReasoningEffort":"[^"]*"'
```

No file outside this memo was created or modified. No push. The main checkout
`<repo-root>` was touched only by one read-only freeze-discovery
probe (`git log`/`git cat-file`/`git ls-tree` against `9c9d1f7e…`, no write, no ref change); all subsequent
work ran in the lane worktree via `git -C` / `git show` / `git grep` / `git diff`.
