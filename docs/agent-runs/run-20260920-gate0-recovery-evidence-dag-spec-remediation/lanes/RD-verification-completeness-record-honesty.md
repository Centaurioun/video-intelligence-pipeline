# RD — Verification Instruments, Completeness, and Record Honesty (root-cause analysis)

**Run:** `run-20260920-gate0-recovery-evidence-dag-spec-remediation`
**Lane:** `RD-verification-completeness-record-honesty`
**Write mode:** `REVIEW_ONLY` — this memo is the only file written. No canonical repo file, plan, code, test, schema, script, `COORDINATOR_STATE.md`, `AGENTS.md`, or contract was edited. No implementation, build, signing, `codesign` mutation, live probe, provider/network call, model download, dependency install, protected/archive/scored-media touch, Gate promotion, destructive Git operation, or push. No nested delegation.
**Assigned scope:** `MB-2`, `MB-11`, and the whole non-blocking cleanup list — plus the `§14` record-honesty audit, the placeholder/self-hit scan, and the closure obligations for the remediation turn.
**Repo root referred to below as `<repo-root>`; user home referred to below as `<user-home>`. No local username, home-directory prefix, personal signing value, certificate common name, email address, personal name, or team-identifier string is transcribed anywhere in this memo.**

---

## 0. Isolation preflight (verbatim)

```
repository_root=<repo-root>
worktree_path=<repo-root>-lanes/RD
branch=agent/run-20260920-gate0-recovery-evidence-dag-spec-remediation/RD
base_sha=d6a3b10852dfcaf0ac9cfe6a460152fe809b1cf1
head_sha=d6a3b10852dfcaf0ac9cfe6a460152fe809b1cf1
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-remediation/lanes/RD-verification-completeness-record-honesty.md
```

*Sanitization note.* Every non-path field above is recorded **verbatim** from the lane contract. The two
path values are recorded in the sanitized `<repo-root>` / `<user-home>` convention, because the contract's
hard prohibition forbids transcribing a concrete local username or home-directory prefix into any file this
lane writes; the placeholder form preserves the preflight's full auditability (the repository root and the
lane worktree are both `<repo-root>` and `<repo-root>-lanes/RD` respectively) without carrying the personal
path prefix. No value in this memo's preflight block is a personal signing value, credential, or
certificate field.

`head_sha == base_sha` → the preflight passed; **no `RD_BLOCKED` condition arose from isolation**. Every
command in this memo was run inside the lane worktree `<repo-root>-lanes/RD` (invoked as
`workdir: <repo-root>-lanes/RD`). The canonical checkout `<repo-root>` was not read and not written.

| Preflight item | Command | Observed |
|---|---|---|
| cwd | `pwd` | `<repo-root>-lanes/RD` (the assigned lane worktree) |
| branch | `git rev-parse --show-toplevel` (the worktree root) / `git branch --show-current` | `<repo-root>-lanes/RD`; `agent/run-20260920-gate0-recovery-evidence-dag-spec-remediation/RD` |
| head SHA | `git rev-parse HEAD` | `d6a3b10852dfcaf0ac9cfe6a460152fe809b1cf1` |
| base SHA | task contract | `d6a3b10852dfcaf0ac9cfe6a460152fe809b1cf1` → **equal** |
| working tree | `git status --porcelain` | empty before this lane wrote; only this memo added by this lane |
| head subject | `git log -1 --format='%H %s'` | `d6a3b108… gate0(spec): revision 2 certification closeout - NOT_READY (13 material blockers)` |

## 1. Effective model / reasoning — VERIFIED from my own DSH session descriptor

Read from my own session record (`$DSH_SESSION_ID` → `<user-home>/.dsh/sessions/--…-gate0--/<session-id>/session.v3.jsonl.zstd`, decompressed with `zstd -d -c`). Only the model fields are quoted; no path value is transcribed.

```
"id":"201a08e7-…"
"parentSession":"session-b24e80aa-b6e0-45b3-a8ac-f5272bfd5c06"   (== the contract's parent agent id)
"origin":"subagent"
"agentProvider":"deepseek-official"
"agentModel":"deepseek-flash"
"agentReasoningEffort":"high"
```

`<user-home>/.dsh/settings.yaml` → `agent-default-model: {provider: deepseek-official, model: deepseek-flash, reasoningEffort: high}`.

**Effective = intended = required: `deepseek-official` / `deepseek-flash` / reasoning `high`.** `MODEL_VERIFICATION_BLOCKED` does not apply. This lane performed the assigned systematic evidence-reconciliation and synthesis work at `high`; no self-escalation was performed and none was needed.

## 2. Frozen subject — all three identities independently re-derived

| Value | Command | Observed | Declared | Result |
|---|---|---|---|---|
| path | — | `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` | same | MATCH |
| blob | `git rev-parse HEAD:<path>` | `1c0bc3e95ceee06935f35fae407ea01389ca9550` | `1c0bc3e9…` | MATCH |
| sha256 | `git show HEAD:<path> \| shasum -a 256` | `37ad082bd3eeca08803e0d726db87264151a3dfc6063daa64d363cf5ac0aef43` | `37ad082b…` | MATCH |
| lines | `git show HEAD:<path> \| wc -l` | `1099` | `1099` | MATCH |
| worktree bytes | `shasum -a 256 <path>` | identical sha256 | — | worktree == frozen blob |

All line citations below are frozen-blob line numbers. No `SUBJECT_MOVED` condition exists.

## 3. Command log (decisive output only)

```text
# counts (MB-2)
$ awk '/^### 3\.1 Nodes/,/^\*\*Digest homes/' $F | grep -cE '^\| `S[0-9]+` \|'                 -> 14
$ awk '/^### 4\.1 /,/^### 4\.2 /'            $F | grep -cE '^\| \*\*N[0-9]+\*\* \|'           -> 9
$ awk '/^### 4\.2 /,/^### 4\.3 /'            $F | grep -cE '^\| `N[46][abc]` \|'              -> 5
$ sed -n '/^### 4\.3 /,/^### 4\.4 /p'        $F | grep -oE '`[0-9]`:' | sort -u | wc -l        -> 10
$ awk '/^### 4\.4 /,/^### 4\.5 /'            $F | grep -cE '^\| [0-9]+ \| `S'                 -> 38
$ awk '/^### 4\.5 /,/^### 4\.6 /'            $F | grep -cE '^\| [0-9]+ \| `S'                 -> 7
$ awk '/^### 6\.2 /,/^## 7\./'               $F | grep -cE '^\| \*\*P[0-9]+\*\* \|'           -> 26
$ awk '/^### 12\.1 /,/^### 12\.2 /'          $F | grep -cE '^\| `[A-Z0-9_]+` \|'              -> 33
$ awk '/^## 5\. /,/^## 6\. /'                $F | grep -oE '\*\*I-[0-9]+\*\*' | sort -u | wc -l -> 12
$ awk '/^## 14\. /,/^## 15\. /'              $F | grep -cE '^\| V-[0-9]+ \|'                  -> 28
$ awk '/^### 13\.2 /,/^### 13\.3 /'          $F | grep -cE '^\| [0-9]+ \| '                  -> 23
$ grep -c '^$' $F                                                                             -> 186
$ grep -c -v '^$' $F                                                                          -> 913

# §4.2 regex caution (recorded because it produced a false 4 on first attempt)
$ grep -cE '^\| `N[0-9][ab]` \|'  -> 4    # WRONG: excludes `N6c`
$ grep -cE '^\| `N[46][abc]` \|'  -> 5    # correct

# V-9 parenthetical test
$ awk '/^### 12\.1 /,/^### 12\.2 /' $F | sed -n 's/^| `\([^`]*\)` |.*/\1/p' > /tmp/rd_codes.txt
$ wc -l < /tmp/rd_codes.txt                                       -> 33
$ grep -oE '[A-Z_]+' /tmp/rd_codes.txt | wc -l                    -> 34   (token-shape count)
$ grep -n '[0-9]' /tmp/rd_codes.txt                               -> 33:GENERATION_B_TIER1_GATE_UNMET

# §14
$ awk '/^## 14\. /,/^## 15\. /' $F | grep -E '^\| V-[0-9]+ \|' | awk -F'|' '{gsub(/ /,"",$6);print $6}' | sort | uniq -c
  23 DOCUMENT_CHECK ; 1 DOCUMENT_CHECK-over-the-ledger ; 1 MACHINE_AVAILABLE_NOW ; 3 MACHINE_REQUIRES_TIER1
$ grep -nE 'TBD|TODO|FIXME|XXX|\?\?\?|<placeholder>|unfilled' $F  -> exactly one hit, L1008, V-25's own Method cell

# §3.1 'Created at' cells that are not a stage
  S0 = "by reference" ; S5 = "before the generation, owner-authored" ; S6 = "before the generation, owner-authored"
$ awk '/^### 3\.1 Nodes/,/^\*\*Digest homes/' $F | grep -nE 'S13' in §4.4 CONSUMED column -> 0

# MB-11
$ grep -rn 'F_source' docs/ --include=*.md
  spec L1007 (V-24 definition #1) ; LANE-E L271 (definition #2) ; CR4 §4 (execution) ; ledger L134/L178-183 (description only)
$ grep -n 'F_source' <revision ledger>            -> 5 hits, ALL descriptive; the ledger contains NO source list
$ grep -oE 'P-MB-[0-9]+' <final-review closeout> | sort -u | wc -l   -> 18
$ grep -oE '(^|[^-])MB-[0-9]+' <revision-2 closeout> | grep -oE 'MB-[0-9]+' | sort -u | wc -l -> 13
$ sed -n '/^## 5\. /,/^## 6\. /p' <ledger> | grep -cE '^\| `P-MB-[0-9]+`'                    -> 18

# 227-row matrix provenance
$ grep -n '227' docs/audits/2026-09-20-gate0-build-output-identity-architecture-review.md        -> NO HITS
$ grep -c '227' docs/agent-runs/run-20260920-gate0-build-output-identity-architecture-review/lanes/LANE-F-local-defect-interaction.md -> 0
$ grep -nE 'TOTAL \(rows in this matrix\)' docs/agent-runs/run-20260920-gate0-recovery-evidence-architecture-reset/lanes/LANE-F-findings-matrix.md
  -> 632:| **TOTAL (rows in this matrix)** | **227 rows** | …
$ grep -n '227 rows' docs/audits/2026-09-20-gate0-recovery-evidence-architecture-reset-review.md -> 454, 468, 669

# §13.2 'matches no file' claims
$ git grep -l 'GENERATION_IDENTITY_COLLISION' HEAD -- . | wc -l            -> 27
$ git grep -l 'GENERATION_IDENTITY_COLLISION' HEAD -- scripts src | wc -l  -> 0
$ git grep -l 'O_EXCL' HEAD -- . | wc -l                                  -> 26
$ git grep -l 'O_EXCL' HEAD -- scripts src | wc -l                        -> 0

# stale figures at MY head (records the drift, deliberately not substituted as a norm)
$ git grep -l -F "$HOME" HEAD -- . | wc -l        -> 208
$ git ls-tree -r -l HEAD | awk '{s+=$4} END{print s}'  -> 8429876
$ git ls-tree -r HEAD | wc -l                     -> 685

# §3.1 renderer claim vs §11.2 (independent, from bytes)
$ sed -n '13,20p' scripts/stage-b-render-entitlements.py
  -> render(discovery, output_root) reads roots{worktree,worktree_src,python,python_runtime,model,synthetic,ffmpeg,ffprobe},
     tool_dependency_roots, python_dependency_roots, output_root. Nothing else.
$ grep -niE 'sign|identity|policy' scripts/stage-b-render-entitlements.py  -> 0 hits

# §14 non-existent-reference and placeholder checks
$ grep -c '§2\.3' $F            -> 0
$ grep -n '§2\.3' <revision ledger>  -> 2 hits (L64, L132)
$ grep -nE '^### 2\.' $F        -> 0 hits (spec §2 has no subsections)

# B1 / OD-1(b) preconditions
$ grep -nE 'baseline_value|c6e5d058' $F  -> baseline_value only at L43 (delta table) and L595 (removal note)
$ grep -nE 'not a waiver|inadmissible' $F -> L645, L650-651
```

## 4. `MB-2` — mechanical re-count of every declaration (re-derived; the closeout's 26/33 was NOT trusted)

### 4.1 Measured count table

| Quantity | Where declared | Declared | **Measured** | Verdict |
|---|---|---|---|---|
| Node rows | §3.1 body; §3.2 L144; §14 `V-1` | 14 | **14** (`S0`…`S13`, 14 distinct) | MATCH |
| Always-present nodes | §3.2 L145; §14 `V-4` | 12 | **12** (14 − `{S5,S6}`) | MATCH |
| Stage rows | §4.1 body; §4.1 prose L174 ("nine rows"); §3.2 L146; §14 `V-2` | 9 | **9** (`N0`…`N8`) | MATCH |
| Sub-stage rows | §4.2 body; §3.2 L147; §14 `V-2` | 5 | **5** (`N4a`,`N4b`,`N6a`,`N6b`,`N6c`) | MATCH |
| Rank groups | §4.3 prose L205 ("Ten rank groups"); §3.2 L148; §14 `V-3` | 10 | **10** (distinct ranks `0`…`9`) | MATCH |
| Dependency edge rows | §4.4 body; §3.2 L149; §14 `V-5` | 38 | **38** (serial 1…38, no duplicate ordered pair) | MATCH |
| Declared non-edge rows | §4.5 body; §3.2 L150; §14 `V-7` | 7 | **7** (rank 0: 1 pair; rank 1: C(4,2)=6) | MATCH |
| Indexed invariants | §5 body; §3.2 L153 | 12 | **12** (`I-1`…`I-12`) | MATCH |
| `N8` gate rows | §13.2 body; §1.1 L47 ("twenty-three rows"); §16 L1081 | 23 | **23** | MATCH |
| Verification checks | §14 body; §3.2 L154 | 28 | **28** (`V-1`…`V-28`) | MATCH |
| **Predicate rows** | §6.2 body; §3.2 L151; §16 L1081 | **26** | **26** (`P1`…`P26`, no gap) | MATCH |
| **Predicate rows** | **§14 `V-8` Expected (L991)** | **27** | **26** | **STALE — self-falsifying** |
| **Failure-code rows** | §12.1 body; §12.1 heading L812 ("33 codes"); §3.2 L152; §16 L1081 | **33** | **33** (no duplicate code) | MATCH |
| **Failure-code rows** | **§14 `V-9` Expected (L992)** | **34** | **33** | **STALE — self-falsifying** |

Every declaration is correct **except exactly two**: `V-8`'s Expected `27` and `V-9`'s Expected `34`. This
independently confirms the closeout's direction (27→26, 34→33) — and confirms that **no other** count
declaration drifted. In particular the four declarations the task asked about are all consistent:
**§3.2 = 26, §16 = 26, heading §12.1 = 33, §3.2 = 33**, and `V-8`/`V-9` are the only outliers in either
family. `MB-2` is therefore a two-cell defect, not a family defect.

### 4.2 Exact correction for every stale declaration

`FIX_NOW`. Two cells, no other text:

```diff
- | V-8 | Predicate count | count §6.2 rows | 27 | `DOCUMENT_CHECK` |
+ | V-8 | Predicate count | count §6.2 rows | 26 | `DOCUMENT_CHECK` |
- | V-9 | Failure-code count | count §12.1 rows **by row, not by token shape** (one code contains digits) | 34 | `DOCUMENT_CHECK` |
+ | V-9 | Failure-code count | count §12.1 rows **by row**; a `[A-Z_]+` token-shape scan over the code column returns 34 because `GENERATION_B_TIER1_GATE_UNMET` contains a digit | 33 | `DOCUMENT_CHECK` |
```

The `V-9` rewrite is deliberate: it preserves the Method's intent, and it replaces the bare parenthetical
with the measured mechanism (see §5.3 item `NB-9`). **Neither correction alters A′.**

### 4.3 The governing requirement — which counts become derived, which stay literal

The governing requirement is **correct and should be adopted as a spec-level rule**:

> For every quantity that is mechanically derivable from this document's own tables, the normative
> statement is the **derivation rule**; any printed numeral is a **non-normative annotation** that must
> equal the derived value. A printed numeral is normative only when the quantity is **not** derivable from
> the document — i.e. it is a measured fact, or an authority-supplied membership.

**Must become derived/non-normative (12 quantities).** Each is a row-count or distinct-value count over a
table in the same document, and each is already (mostly) mapped by §3.2's own `Checkable as` column:

| # | Quantity | Derivation rule that becomes normative |
|---|---|---|
| 1 | Nodes = 14 | count of §3.1 rows |
| 2 | Always-present = 12 | nodes − cardinality of the declared conditional set `{S5,S6}` |
| 3 | Stages = 9 | count of §4.1 rows |
| 4 | Sub-stages = 5 | count of §4.2 rows |
| 5 | Rank groups = 10 | count of distinct ranks in §4.3 |
| 6 | Dependency edges = 38 | count of §4.4 rows |
| 7 | Declared non-edges = 7 | count of §4.5 rows |
| 8 | **Predicates = 26** | count of §6.2 rows ← *the quantity `V-8` mis-copied* |
| 9 | **Failure codes = 33** | count of §12.1 rows ← *the quantity `V-9` mis-copied* |
| 10 | Indexed invariants = 12 | count of distinct `I-n` names in §5 |
| 11 | Verification checks = 28 | count of §14 rows |
| 12 | `N8` gate rows = 23 | count of §13.2 rows |

**Must stay literal (and why).**

| Quantity | Why literal |
|---|---|
| `{S5,S6}` (the conditional node set) | the **membership** is the normative object; the count (2) is derived from it |
| Closed vocabularies (§9.2) and the `resolution_state` table (§9.4) | authority-supplied memberships |
| §9.6 `PERMITTED_ENTITLEMENT_KEYS` (3) / `PROHIBITED_ENTITLEMENT_KEYS` (4) | memberships fixed by C² rev-6 and the unchanged renderer; the counts are derived from the enumeration |
| the B1 constant `c6e5d058…a0e4` and `len(S8) = 768` | measured fixture facts, not document-derivable |
| §1 blob IDs; the anchor set `{S1,S2,S3,S4}` | authority/verifier constants |
| §7.3/§7.6 byte figures (259,392 / 514 / 2,200 / 52 / 892 / 811 / 481 / 264,342 / 265,101 / 70,154 / 0.876 %) | measured fixture facts; base-anchored by construction |
| `PRIOR_MATERIAL_SET` (18) and `CURRENT_REMEDIATION_SET` (13) | enumerated authority sets; the cardinality is derived from the enumeration, the membership is normative |
| per-node rank values (§4.3/§4.4) | assignments, not counts |

**Concrete obligation this creates:** `V-5`'s Method currently reads "require the row count to equal
§3.2's declared **38**". Once §3.2 becomes derived, `V-5` must compare against the **derivation** (§4.4 row
count), not against the printed 38 — otherwise the check re-imports the copy it is meant to police. The
same applies to `V-7` (declared 7) and `V-2` (9 and 5). I give the replacement command in §8.

## 5. `MB-11` — `V-24` `F_source` ambiguity, and the replacement instrument

### 5.1 The two incompatible definitions, re-derived from bytes

**Definition 1 — frozen spec §14 `V-24` (L1007), verbatim:**

> **Historical-finding closure by two-way set difference** | enumerate **the source comment lists of every
> accepted lane and of the `P-MB-1`…`P-MB-18` adjudication** into `F_source`, and **the closure rows of the
> revision ledger** into `D`; require `F_source \ D = ∅` **and** `D \ F_source = ∅` | both differences empty.
> A non-empty difference **blocks the ledger's disposition**; there is no "or reported" escape |
> `DOCUMENT_CHECK` over the ledger.

**Definition 2 — the instrument's own design memo, `lanes/LANE-E-completeness-pmb-closure-privacy-record-honesty.md`
§8 (L255–L285).** `F_source := the union of the records above`, where "the records above" is a **thirteen-row
enumerated source table** (final-review closeout material groups *and* non-blocking comments; `FR1` 5/10;
`FR2` 9/8; `FR3` 5/9; `FR4` 5/19/6; architecture review §6.3 13 / §8.1 3 / §8.2 1 / §9 3; `LANE-F` 18 /
11,5,6,6,6 / 9; **this revision run's lane comment lists = `NOT_OBSERVED`**), keyed not by identifier but by
`(memo path, section, anchor title text, ordinal within list)` — the memo states explicitly: "key each item
by `(memo path, section, anchor title text, ordinal within list)`, **not** by identifier".

**Two corrections to the received wording — with evidence.**

1. **The revision ledger contains no `F_source` source list at all.** `grep -n 'F_source' <revision ledger>`
   returns five hits (L134, L178, L179, L180, L181, L183, L275), every one of which *describes* the
   ambiguity; none *defines* a set. The ledger's §5 is the 18-row `P-MB` closure table with a
   `ROOT CAUSE | REVISION CHANGE | STATUS | INDEPENDENT REVIEW RESULT` shape — it has no source-comment
   column. Therefore:
   - the revision closeout's and the ledger's phrasing "spec §14 vs **this ledger §5's source list**"
     (`ledger.md` L179, L275) cites a table that **does not exist** in that file; and
   - `MB-11`'s own locus, `docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-revision-closeout.md`
     L94–96, inherits the same dangling locator.
   The genuine second definition lives in **`LANE-E` §8**, not in the ledger. The remediation must correct
   the locator, not merely the set.
2. **`CR4`'s citation `ledger L138–140`** (`CR4-…md` L94, L127) points at three rows of the ledger's
   lane-finding dispositions table (`§11.4 "exactly one governed check"`, `§15.2 pointed at a non-existent
   ledger`, `Historical ledger false records…`) and contains no `F_source` definition either. `CR4`'s
   *execution* is sound; its *citation* is stale (the ledger was amended at closeout).

### 5.2 What each reading yields

| Reading | Domain | Normalization key | `F_source \ D` | `D \ F_source` | Instrument verdict |
|---|---|---|---|---|---|
| **R1 — spec `V-24` literal, alias-keyed** | every accepted lane's comment list + the `P-MB-1…18` adjudication | identifier, with lane-local ids collapsed to their `P-MB` alias | `∅` | `∅` | PASS (vacuous-but-clean) |
| **R2 — spec `V-24` literal, identifier-keyed** | same domain, but lane-local ids kept raw | identifier, no aliasing | **32** (non-empty) | `∅` | **BLOCK** — `V-24`'s own rule fires |
| **R3 — `LANE-E` §8, ordinal-keyed** | 13 enumerated source lists (incl. non-blocking comments, `U`-rows, `AC`-rows, arch-review bullets) | `(memo path, section, anchor title text, ordinal within list)` | non-empty by construction (the revision run's own lane lists were `NOT_OBSERVED`) | n/a — not runnable | **NOT DETERMINISTIC** |
| **R4 — parent's `P-MB`-only run** (`ledger.md` L181–183) | `{P-MB-1…P-MB-18}` only | identifier | `∅` | `∅` | PASS over a **strictly narrower** domain than either stated definition |

R1 and R2 differ **only** in an undeclared normalization convention; R1/R2 vs R3 differ in domain **and**
key; R4 is narrower than every stated definition. Four defensible executions, three outcomes. The
instrument is therefore not a check — it is a convention-dependent argument. **This is exactly `MB-11`.**

### 5.3 Closure domains A and B (verified from the named files)

**A. `PRIOR_MATERIAL_SET` — from the NAMED final-review closeout**
`docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-final-review-closeout.md`.
`grep -oE 'P-MB-[0-9]+' <file> | sort -u | wc -l` → **18**, exactly:

```
P-MB-1  P-MB-2  P-MB-3  P-MB-4  P-MB-5  P-MB-6  P-MB-7  P-MB-8  P-MB-9
P-MB-10 P-MB-11 P-MB-12 P-MB-13 P-MB-14 P-MB-15 P-MB-16 P-MB-17 P-MB-18
```

They appear as the §"Material blockers (exact, classified)" numbered list items 1–18. `|A| = 18` —
**confirmed, no gap, no alias.**

**B. `CURRENT_REMEDIATION_SET` — from the NAMED revision-2 closeout**
`docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-revision-closeout.md`.
`grep -oE '(^|[^-])MB-[0-9]+' <file> | grep -oE 'MB-[0-9]+' | sort -u | wc -l` → **13**, exactly:

```
MB-1 MB-2 MB-3 MB-4 MB-5 MB-6 MB-7 MB-8 MB-9 MB-10 MB-11 MB-12 MB-13
```

They appear as the §"Material blockers (deduplicated, thirteen)" numbered list items 1–13.
*(A naive `\bMB-[0-9]+` grep returns 15, because it also matches the `MB-16`/`MB-18` substrings inside
`P-MB-16`/`P-MB-18` in the same file. That is a trap, not membership: the file's own heading says
"thirteen", and the numbered list has 13 items. `|B| = 13` — **confirmed.**)*

**The run ledger must disposition every member of BOTH sets.** Measured state today: the ledger's §5 table
dispositions **A** completely (18/18 `P-MB` first-column rows, each with a non-empty
`INDEPENDENT REVIEW RESULT`), but **B has no closure table at all** — the 13 `MB-*` identifiers appear only
in the §8.1 material-blocker register (L265–L277, columns `ID | Blocker | Found by | Class`), which is a
*register*, not a disposition table. So `B ⊆ D` is currently **false** for any natural `D`. This is a
second, independent reason the instrument cannot pass as written, and the remediation must add an explicit
`MB-1…MB-13` disposition table to the ledger.

### 5.4 Decision: **replace `V-24` in place — do not remove it**

Rationale. §15's `RC-D` row and §15.1's `MC-4` row both name `V-24`'s two-way set difference as **the**
completeness instrument for the revision, and §15.2 says "No finding is dispositioned by omission; the
instrument is the two-way set difference of `V-24`." Removing the check would leave three normative claims
(`RC-D`, `MC-4`, §15.2) pointing at a nonexistent instrument — the `RC-D` defect itself. The governing
preference ("replace or remove rather than maintain an over-broad, non-deterministic historical-comment
union") is satisfied by **replacing the domain**: the union of every historical comment list is exactly the
over-broad part, and it is what makes the check non-deterministic. Replacing it with two *enumerated,
named, closed* sets keeps a real instrument and eliminates the ambiguity. The `V-24` **identifier must be
retained** (removing it would renumber `V-25`…`V-28` and falsify §3.2's and §16's "28 verification
checks"), so the correction is in place. **This does not alter A′.**

### 5.5 Exact replacement wording

```markdown
| V-24 | **Blocker-set closure, two-way, over two named enumerated sets** | Let `PRIOR_MATERIAL_SET` be the **18** identifiers `P-MB-1`…`P-MB-18` literally enumerated as the numbered material-blocker list of `docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-final-review-closeout.md`, and let `CURRENT_REMEDIATION_SET` be the **13** identifiers `MB-1`…`MB-13` literally enumerated as the numbered material-blocker list of `docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-revision-closeout.md`. Let `D` be the set of identifiers in the first column of the revision ledger's two disposition tables. **Normalization key = the identifier string verbatim**, after stripping backticks and surrounding whitespace; **no aliasing, renaming, grouping, case-folding or ordinal remapping is admissible**, and a lane-local identifier that is not one of the two sets above is **out of domain** (it is neither required nor admissible as a `D` row). Require `PRIOR_MATERIAL_SET ⊆ D`, `CURRENT_REMEDIATION_SET ⊆ D`, and `D ⊆ PRIOR_MATERIAL_SET ∪ CURRENT_REMEDIATION_SET`. | 18/18 prior members dispositioned, 13/13 remediation members dispositioned, zero `D` rows outside the union | `DOCUMENT_CHECK` over the ledger |
```

Two supporting sentences to add in §15 where `V-24` is named:

```markdown
`V-24`'s `D` is keyed by the identifier string verbatim; it is a **set-membership** instrument over the two
named enumerated sets, **not** a union over historical comment lists. The 227-row historical matrix remains
**referenced evidence** — it is read for context and cited by path, and it is **not** a normative
set-algebra input to `V-24`. Lane-local identifiers (`F-n`, `B-n`, `E-n`, `AC-n`, `U-n`, `FR-n`, `RD-n`) are
outside `V-24`'s domain by declaration; they are covered by the ledger's per-lane finding-disposition table,
which remains a separate, non-normative traceability record.
```

And a required **third** correction, in the ledger (owner: main agent):

```diff
- `V-24` requires a two-way set difference. It is **not deterministically runnable**: `F_source` is defined
- twice, incompatibly (spec §14 `V-24` vs this ledger §5's source list), …
+ `V-24` previously required a two-way set difference over an undefined `F_source`. The second definition
+ cited here did not exist in this ledger; it lived in `lanes/LANE-E-…md` §8, keyed by
+ `(memo path, section, anchor title text, ordinal within list)`. `V-24` is replaced by the two named
+ enumerated sets of the frozen remediation, and this ledger now carries a disposition row for **every**
+ member of both sets.
```

`FIX_NOW`. **Does not alter A′.** Narrows an instrument; touches no node, stage, rank, predicate or code.

### 5.6 A third, unreported `V-24`/§15 defect: the 227-row matrix is cited to the wrong file

§15 L1025–1026 states:

> The full 227-row matrix is **referenced, not copied**:
> `docs/agent-runs/run-20260920-gate0-build-output-identity-architecture-review/lanes/LANE-F-local-defect-interaction.md`

**Measured: that file contains no 227-row matrix and no `227` token.** It is 458 lines with 113 table lines
(102 non-separator rows), 11 separator rows, 49 numbered items, 6 bullets, 20 headings — a maximum of
**168** rows under any inclusive convention, and 157 under a strict one. The actual 227-row matrix is:

- `docs/agent-runs/run-20260920-**gate0-recovery-evidence-architecture-reset**/lanes/LANE-F-findings-matrix.md`
  — L632: `| **TOTAL (rows in this matrix)** | **227 rows** | **22** | **52** | **142** | **11** |`, with the
  self-reconciliation `…+22+52+142+11 = 227` on L634/L637; and
- `docs/audits/2026-09-20-gate0-recovery-evidence-architecture-reset-review.md` — L454, L468 (`| **Total** | **227** |`), L669.

Both are in the **architecture-reset** run, not the **build-output-identity** run. The two runs each have a
`LANE-F`, and the spec cites the wrong one. §16 L1086 repeats the same mistaken reference ("not embedding
the 227-row finding matrix"). **Minimum correction** (in §15 L1025–1026 and §16 L1086): retarget the path to
`docs/agent-runs/run-20260920-gate0-recovery-evidence-architecture-reset/lanes/LANE-F-findings-matrix.md`
(the matrix's actual home) and cite `…-architecture-reset-review.md` for the 227-row total. `FIX_NOW`;
reference-only, no semantic change. **Does not alter A′.** — Note: this defect was **not** in the
closeout's blocker list, in `CR1`–`CR4`, or in the architecture review; this lane found it. It is
`EVIDENCE_REFERENCE_UNRESOLVED`-adjacent under `P22` arm (b) (the path resolves, but not to the claimed
content), and it matters because `V-24`/§15.2 are the completeness instruments that rest on this citation.

## 6. Non-blocking cleanup triage — `FIX_NOW` / `LEAVE`, with exact minimal text

`NB-1` … `NB-13`, in the order the task listed them. **No correction below alters A′**; each is a comment,
wording, or derived-value correction. No new node, stage, rank, predicate or failure code is introduced
anywhere.

| ID | Item | Decision | Exact minimal correction |
|---|---|---|---|
| `NB-1` | `S13` named consumer / §3.1 has no consumer column | `FIX_NOW` | See `NB-8` — same root cause; corrected once, there. |
| `NB-2` | §16 "five tables" where six are enumerated | `FIX_NOW` | L1079: `the load-bearing content is **five** machine-readable tables` → `the load-bearing content is **six** machine-readable tables`. The enumerated list (38-row §4.4, 7-row §4.5, 26 predicates §6.2, 33 codes §12.1, 23-row `N8` §13.2, 28 checks §14) already has six members; the ledger §6.1 L195 already says "six". One word. |
| `NB-3` | `V-25`'s own `TBD`/`TODO` method text is the document's only self-hit | `FIX_NOW` | Replace `V-25`'s Method cell with: `scan every line of this document **except this row's Method cell** for the literal markers TBD, TODO, FIXME, XXX, a three-question-mark placeholder, an angle-bracket placeholder token, and any section heading whose body is empty (a heading immediately followed by another heading or by end-of-file)`, and Expected with `zero outside this row's Method cell`. This is a **declaration form that can actually return zero** — see §7 for the runnable command. |
| `NB-4` | §3.1's renderer/signing-identity wording vs §11.2 | `FIX_NOW` | §3.1 `S4` row (L114): `the signing-identity policy the renderer and signer consume` → `the signing-identity policy the **signer** consumes (the renderer consumes none of it — §11.2)`. **Independently re-measured:** `scripts/stage-b-render-entitlements.py::render` reads exactly the 8 `roots.*` keys, the 2 dependency lists and `output_root`, and `grep -niE 'sign\|identity\|policy'` over that script returns **0** hits. §11.2 ("three groups and nothing else", "matching the script's consumed keys exactly") is correct; §3.1 was wrong. |
| `NB-5` | stale measurement-home wording ("recorded in the run ledger") | `FIX_NOW` | §7.3 L406–409, replace the whole sentence with: `` `MEASURED` at the revision-2 spec-writing base `edfbd67dac384d417c460a1dc53fd714dc9c9b5f`: the tracked-bytes denominator is 8,011,923 and the local-user-path occurrence count is 206. These are **base-anchored historical measurements, not current figures**: they are not re-derived here, and they are **not** recorded in any run ledger — the only home for them is the measurement lane's own memo. No predicate depends on either figure (§11.1 admits neither). `` **Do NOT substitute a fresh number.** Measured at my head (`d6a3b108`): 685 tracked files, 8,429,876 tracked bytes, **208** files containing the local-user-path substring — i.e. this quantity moved again (206 at `edfbd67`, 209 at `01d4794`, 208 at `d6a3b108`). Substituting any literal re-creates the staleness. Removing the currency claim and the false home is the only correction that cannot go stale; this is compatible with, and does not pre-empt, `MB-10` (owned by another lane). |
| `NB-6` | blank-line statistic (if it survives anywhere after `MB-10`) | **`LEAVE`** (spec) / one-line `FIX_NOW` (ledger) | **Spec: no action.** The frozen §16 makes **no** blank-line claim (`grep -n 'blank' $F` → 0 hits); the spec is already correct by omission, and *adding* a statistic would create a new self-staling figure — the exact `MB-10` class. The surviving literals are in lane memos (`CR1` L110, `CR3` L116/L229, `CR4` L72/L178) and in the revision closeout L163, which are **preserved evidence and must not be rewritten**. The one live ledger-side correction: `The frozen revision-2 candidate is 1099 lines: 913 non-blank, **186** blank separator lines, and 16 \`---\` rules.` (measured: `grep -c '^$'` = 186; whitespace-only = 0; `^---$` = 16). |
| `NB-7` | non-existent "spec §2.3" references | `FIX_NOW` (ledger only) | **Measured:** the spec contains **0** occurrences of `§2.3`; spec §2 (L61) has **no** subsections (`grep -nE '^### 2\.'` → 0). The ledger cites it **twice** — L64 `The specification discloses this in §2.3` and L132 `spec §2.3`. Corrections: L64 → `The specification discloses this in §2's closing provenance paragraph`; L132 → `spec §2's closing provenance paragraph`. The spec's own L96 text ("must update **this section** by reference") is already correct and must be preserved. The revision closeout L163's wording "both the spec's §2.3 and the ledger cite a non-existent 'spec §2.3'" is **imprecise** — only the ledger cites it; the spec has no such citation. |
| `NB-8` | `V-13`'s non-producible "zero gaps" result (with `NB-1`) | `FIX_NOW` | **Root cause, measured:** (i) §3.1's header is `ID · Semantic name · Purpose · Created at · Owner · Identity/digest home · Rank` — **no consumer column**; (ii) `S13` never appears in any §4.4 `CONSUMED` cell, so 13 of 14 nodes have an in-graph consumer and `S13` has none; (iii) three rows have **no creating stage** — `S0` = `by reference`, `S5` = `S6` = `before the generation, owner-authored` — so "exactly one creating stage" is also false for 3 rows. **Minimal correction:** add a **derived** `Named consumer (from §4.4)` column to §3.1 whose values are computed from §4.4's `CONSUMED` column (not hand-copied — §4.4 remains "the sole graph of record"), populate `S13`'s cell with the declared terminal consumers, and rewrite `V-13` as: `| V-13 | Creator/owner/consumer closure | for every §3.1 row require: exactly one §4.1/§4.2 creating stage **or** an enumerated non-stage creator (`S0` by reference, `S5`/`S6` owner-authored before the generation); exactly one owner; and at least one §4.4 row naming the node as `CONSUMED`, **except** the declared terminal node `S13` | 11/11 staged rows + 3/3 enumerated non-stage creators, 14/14 owners, 13/13 in-graph consumers + the one declared `S13` exception; zero unenumerated gaps | DOCUMENT_CHECK |`. Adding a **column** does not change `V-1`'s row count (14) and does not change any §3.2 count. |
| `NB-9` | `V-9`'s parenthetical "(one code contains digits)" | `FIX_NOW` | **The parenthetical is TRUE; the `Expected` was false.** Measured: of the 33 §12.1 code tokens, exactly **one** contains a digit — `GENERATION_B_TIER1_GATE_UNMET` (`grep -n '[0-9]' <code-column>` → 1 hit). A `[A-Z_]+` token-shape scan over the code column returns **34** tokens, i.e. exactly `V-9`'s stale Expected. So the parenthetical is not "unsupported" — it is the *explanation* of the stale 34, attached to the wrong half of the row. **I disagree with `CR2` (G1: "no §12.1 code token contains a digit") and `CR3` (TH-4, same claim); `CR1` (C8) states the correct fact.** Correction = the `V-9` rewrite in §4.2 above. |
| `NB-10` | `TH-2`/`TH-3`/`TH-4`-class tier-enforcement wording | `FIX_NOW` | **`TH-2`.** §6.1 L306 `At this base the class has **no members** (§6.2)` and §6.2 L342–347 `At this base **the class has no members**` are falsified by §14 `V-26`, which is itself labelled `MACHINE_AVAILABLE_NOW` with its own admission clause ("its four subject files exist today — the only such check in this table"); `V-22`'s `no row is MACHINE_AVAILABLE_NOW (MEMBERS = ∅ at this base)` has an ambiguous antecedent. Correction: §6.1 L306 → `At this base **no §6.2 predicate** is a member (§6.2); in §14 exactly one check, `V-26`, is a member, because its four subject files exist today`; §6.2 L342 → `At this base **no predicate of this table** is a member`; `V-22` → `no **§6.2 predicate row** is MACHINE_AVAILABLE_NOW (this table's class has no members at this base; §14's `V-26` is the one MACHINE_AVAILABLE_NOW check)`. **`TH-3`.** §6.2 L347 `none is described as enforced anywhere in this document` is falsified by §11.4 L785 `what \`P16\` enforces` on a `MACHINE_REQUIRES_TIER1` predicate. Correction: §11.4 → `the narrower rule \`P16\` **checks**`; and scope §6.2 → `**no predicate of this table** is described as enforced anywhere in this document` (L510's `enforced structurally` governs `S10`'s field list, not a predicate, and is unaffected). **`TH-4`** = `NB-9`. |
| `NB-11` | `P3`'s "mutually coherent" relation has no admissible-combination table | `FIX_NOW` | Add to §9.2 (after the closed vocabularies) an explicit combination table; `P3`'s Method then cites it: `the triple (\`od_1_reading\`, \`baseline_policy\`, \`supersession_permitted\`) is a row of §9.2's admissible-combination table`. Proposed table (derived from §9.2's three 2-valued vocabularies × §9.4's branch semantics; 2 of 8 combinations are admissible): `` `a` + `RETAIN_AND_APPLY` + `NO` ⇒ `b1_mandatory = true`, admissible; `b` + `SUPERSEDED` + `YES` ⇒ admissible only while all five §9.4 `OD-1(b)` conditions hold, with `b1_mandatory = false` when they do; every other combination of the 8 ⇒ inadmissible, `OWNER_RULING_BRANCH_CONFLICT`, and the retention default (`b1_mandatory = true`) applies. `` A **table is not a node, stage, rank, predicate or failure code**, so this does not engage §16 L1090's "name what it replaces" rule and does not change any count. |
| `NB-12` | `P17`'s "required record element" set never enumerated | `FIX_NOW` | `P17` (L331) and `OWNER_RULING_SUPERSESSION_INCOMPLETE` (L825) both test "a required record element" without a closed set; the four names appear only once, at §9.2 L589. Correction: `P17` → `…\`S6.supersedes\` names the resolved \`policy_decision_id\`, and each of the four §9.2 \`OD-1(b)\` record elements — \`superseded_value\`, \`replacement_value\`, \`owner_visible_delta\`, \`historical_value_retained\` — is present and non-empty`; and `OWNER_RULING_SUPERSESSION_INCOMPLETE` (L825) → `…or a required \`OD-1(b)\` record element (\`superseded_value\`, \`replacement_value\`, \`owner_visible_delta\`, \`historical_value_retained\`) is missing`. `S6.supersedes` naming stays a separate, explicitly stated requirement, not folded into the four. |
| `NB-13` | `GENERATION_IDENTITY_COLLISION` / `O_EXCL` "matches no file" claims | `FIX_NOW` | **Measured:** `GENERATION_IDENTITY_COLLISION` matches **27** tracked files, `O_EXCL` matches **26** — all documentation; **0** under `scripts/` or `src/`. So the literal clause "matches no file" is false while the intended claim (no implementation) is true. Correction: §13.2 row 7 → `(no file under \`scripts/\` or \`src/\` implements \`GENERATION_IDENTITY_COLLISION\`; only documentation mentions it)`; row 9 → `(no file under \`scripts/\` or \`src/\` uses \`O_EXCL\`; only documentation mentions it)`. Leave §13.3's `ENTITLEMENT_ALLOWLIST_VIOLATION` claim alone — it is already stated as "matches no Python file" and measures **0**. |

**Items from the closeout's own non-blocking list that the task did not name**, recorded for completeness
and dispositioned `LEAVE` unless noted: `CR4-F15` (lane-finding by-identifier traceability is absent — the
ledger's per-lane rows are unlabelled prose; `LEAVE` as a separate traceability-format concern, distinct
from the now-deterministic `V-24`); `CR4-F17` (ledger `P-MB-5` row cites a nonexistent "consumer cell" —
`FIX_NOW`, one clause: `S7`'s consumer cell names `S10`` → `§4.4 row 28 names \`S10\` as a \`NAMES_COMMIT\` consumer`); `CR4-F18` (`V-4` "replaced" vs "repurposed" — `FIX_NOW`, ledger L147: `V-4 replaced by V-5/V-6` → `V-4 repurposed to the always-present count; V-5/V-6 added`); `CR2-F4` (`DIGEST_MISMATCH`/`BRANCH_CONFLICT` boundary ambiguity — `FIX_NOW` if the remediation touches §12.1, else `LEAVE` with a recorded residual); `CR2-G8` (`decision_time` parenthetical overstated — `FIX_NOW`, one clause: `P1` (the instant against which validity is evaluated)` → `P1` (ordering key for `supersedes`/`superseded_by`)`); `CR2-C3`/`CR4-F12` (`RULING_REJECTED`'s echo token is "the failing code", outside the closed `resolution_state` set — `FIX_NOW`: §9.3 item 8 → `a tagged value over the closed \`resolution_state\` vocabulary **plus** the failing §12.1 code on the \`RULING_REJECTED\` arm`).

## 7. Placeholder / self-hit scan — exact command, output, and a declaration form that can return zero

**Command (as specified today):**

```bash
$ grep -nE 'TBD|TODO|FIXME|XXX|\?\?\?|<placeholder>|unfilled' \
    docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
1008:| V-25 | Placeholder scan | scan this document for `TBD`, `TODO` or an unfilled section | zero | `DOCUMENT_CHECK` |
```

**Per-token counts on the frozen blob:** `TBD` 1 · `TODO` 1 · `FIXME` 0 · `XXX` 0 · `???` 0 ·
`<placeholder>` 0 · `unfilled` 1. **All three hits are the same line — `V-25`'s own Method cell.** The
ledger §6 records this honestly ("1 hit, `V-25`'s own method text"). So `V-25`'s `Expected = zero` is
**literally unreachable as written**, and `V-23`'s "no §14 row's Expected names a result its Method cannot
produce" is falsified by `V-25` itself.

**Declaration form that can actually return zero** (exact, runnable, and stable across line renumbering
because it keys on the row identity, not a line number):

```bash
# must print 0
$ awk '/^\| V-25 \|/{next}
       /TBD|TODO|FIXME|XXX|\?\?\?|<placeholder>/{c++}
       END{print c+0}' \
    docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
0
```

with the row text from `NB-3` and an explicit "unfilled section" definition (a heading immediately followed
by another heading or by EOF), which is what makes the third clause of `V-25` decidable at all. This is the
correct pattern for every self-referential scan in the document: **declare the domain exclusion in the
check, and make the exclusion the only permitted occurrence.**

## 8. Record-honesty audit of `§14` — every row `V-1`…`V-28`

Criterion (the document's own, `V-23`): **(a)** can the stated `Method` produce the stated `Expected`?
**(b)** is the class label honest? Class distribution measured: `DOCUMENT_CHECK` ×24, `MACHINE_REQUIRES_TIER1`
×3 (`V-15`, `V-27`, `V-28`), `MACHINE_AVAILABLE_NOW` ×1 (`V-26`). All 28 labels are drawn from the four
`§6.1` labels — **no fifth label** (that part is honest).

| Row | Method → Expected producible? | Class honest? | Verdict |
|---|---|---|---|
| `V-1` node count | yes → 14 | yes | **CLEAN** |
| `V-2` stage/sub-stage counts | yes → 9 and 5 | yes | **CLEAN** (must re-point at the derivation after §4.3) |
| `V-3` rank-group count | yes → 10 | yes | **CLEAN** |
| `V-4` always-present count | yes → 12 | yes | **CLEAN** |
| `V-5` edge rank validation | yes → 38 rows, 0 violations | yes | **CLEAN** — but it compares against §3.2's *declared 38*; must compare against the §4.4 row count once §3.2 becomes derived |
| `V-6` no self/future edge | yes → zero | yes | **CLEAN** |
| `V-7` non-edge completeness | yes → 7 rows, complete (rank 0: 1 pair; rank 1: C(4,2)=6; ranks 2–9: 0) | yes | **CLEAN** |
| **`V-8` predicate count** | **no — §6.2 has 26, Expected says 27** | yes | **SELF-FALSIFYING** |
| **`V-9` failure-code count** | **no — §12.1 has 33, Expected says 34** | yes | **SELF-FALSIFYING** |
| `V-10` predicate→result closure | yes → 0 gaps (re-derived; `P2` satisfies via its explicit deterministic result) | yes | **CLEAN** |
| `V-11` code→predicate closure | yes → 0 orphans (re-derived) | yes | **CLEAN** |
| `V-12` reachability audit | yes → 0 empty cells (all 33 non-empty) | yes | **CLEAN** |
| **`V-13` creator/owner/consumer closure** | **no — §3.1 has no consumer column, `S13` has no in-graph consumer, and 3 rows have no creating stage; "zero gaps" is unreachable** | yes | **SELF-FALSIFYING** (`NB-1`, `NB-8`) |
| `V-14` normative-field consumer closure | **marginally — yes only under a name-existence reading of "consumed"**; the substantive claim fails (`MB-3`: `generation_applicability` is unconsumed) | yes | **UNDER-SPECIFIED** — Expected "zero unconsumed" is producible only because "consumed" is silently redefined as "names a predicate that exists". Correction: Expected → `zero fields whose named consumer does not exist`, and bind the field substantively (the `MB-3` remediation) rather than relaxing the check. |
| `V-15` `S7`/`S9`/`S13` topology | the git-diff clauses are Tier-1 (no commit `B`/`E` exists) → `NOT_OBSERVED`; the `parent(S9)=S7` / `parent(S13)=S9` clauses **are** document-checkable now | yes (`MACHINE_REQUIRES_TIER1`) | **CLEAN**, with one honesty note: the row mixes a present document clause with a future runtime clause. Split the Expected: `parents as stated (DOCUMENT_CHECK, now); all three per-hop diffs empty (Tier-1, NOT_OBSERVED until a generation exists)`. |
| `V-16` commit-object reference model | yes → present | yes | **CLEAN** |
| `V-17` `S8`/`S9` binding | yes → present (§4.4 rows 11–12 are `S8 ⟸ S9` and `S8 ⟸ S2`) | yes | **CLEAN** |
| `V-18` retention closure | yes → present | yes | **CLEAN** |
| `V-19` no raw-discovery evidence | **no — "raw-discovery bytes, digests or fingerprints" has no declared detectable pattern, and "every tracked artifact of this revision" is not an enumerated domain.** §11.3 additionally guarantees a diagnostic raw-discovery hash stays untracked, so the scan has no positive target by construction | yes | **NOT DETERMINISTIC** — thin instrument. Correction: enumerate the scan domain (the revision's own artifacts, by path) and declare the detectable class explicitly, or state `NOT_OBSERVED` for the classes with no pattern and say so in the Expected. |
| `V-20` no forbidden personal-data field class in NEW evidence | **no — "the tracked evidence artifacts authored by this revision" is not enumerated, and "designated-requirement expression" has no detectable pattern** (the row itself concedes the implemented scanner cannot see this class). The class that actually leaked in this run — local user-path values (`MB-13`) — is **outside the stated domain** | yes | **NOT DETERMINISTIC** — thin instrument. Correction: enumerate the domain by path and declare the field-class pattern set (or `NOT_OBSERVED` per class), and widen the domain to include the local-user-path class, which `MB-13` shows is the live one. |
| `V-21` candidate uniqueness / no-ruling default | yes → both present | yes | **CLEAN** |
| **`V-22` tier-classification honesty** | **no — its own clause "no row is described as enforced" is falsified by §11.4 L785 ("what `P16` enforces"), and "`MEMBERS = ∅` at this base" is falsified by its sibling `V-26`** | yes | **SELF-FALSIFYING** (`NB-10`) |
| **`V-23` record honesty** | **no — its Expected "zero violations" is falsified by `V-8`, `V-9`, `V-13`, `V-22`, `V-24`, `V-25` and `V-28` under its own clause 1**; and clause 4 ("each `MACHINE_REQUIRES_TIER1` row names the missing capability") is not satisfied by any of `V-15`/`V-27`/`V-28`'s own cells — the capability is named only in the surrounding "Honest limits" prose (L1013) | yes | **SELF-FALSIFYING** — see obligations below |
| **`V-24` historical-finding closure** | **no — four defensible executions, three outcomes; not deterministically runnable** | yes (`DOCUMENT_CHECK over the ledger`) | **SELF-FALSIFYING / NON-DETERMINISTIC** (`MB-11`) |
| **`V-25` placeholder scan** | **no — the Method cell is the document's only `TBD`/`TODO` hit, so the literal scan returns 1, not 0** | yes | **SELF-FALSIFYING** (`NB-3`) |
| `V-26` authority immutability | yes → blobs match (4/4 re-verified) | **yes, and it is the honest exception** — the four subject files exist at this base | **CLEAN**; method precision `FIX_NOW`: `git hash-object the four immutable authorities` → `git rev-parse <frozen-ref>:<path> for the four authorities declared with a blob in §1, compared to §1` (hash-object on a worktree file is only equal when the worktree is clean). Also note §1 row 5 declares **no** blob, so "the four" is exactly right. |
| `V-27` runtime default-check fixture | Tier-1, disclosed not-executed | yes (`MACHINE_REQUIRES_TIER1`) | **CLEAN** |
| **`V-28` seal re-measurement fixture** | **no — its Expected requires re-deriving `S8` from the retained payload, which depends on the transform §7.5 classifies `NON_LOAD_BEARING` and leaves unfrozen** (`MB-6`) | yes (`MACHINE_REQUIRES_TIER1`) | **SELF-FALSIFYING** by inheritance from `MB-6`; additionally it violates `V-23` clause 1 |

**Totals.** SELF-FALSIFYING / non-deterministic: **8** — `V-8`, `V-9`, `V-13`, `V-22`, `V-23`, `V-24`,
`V-25`, `V-28`. UNDER-SPECIFIED instruments: **3** — `V-14`, `V-19`, `V-20`. CLEAN: **17** — `V-1`–`V-7`,
`V-10`–`V-12`, `V-15`–`V-18`, `V-21`, `V-26`, `V-27`. **11 of 28 rows require correction.** No row claims
an executed runtime result, and no `DOCUMENT_CHECK` row requires a resolver or generation instance — those
two `V-23` clauses hold.

### 8.1 Obligations for `V-23`'s "zero violations" claim

`V-23` is the document's own record-honesty instrument, and **it cannot be asserted true on the frozen
bytes**. The remediation must:

1. Repair the six `V-23` clause-1 violations (`V-8`, `V-9`, `V-13`, `V-22`, `V-24`, `V-25`) and resolve
   `V-28`'s dependence on `MB-6` — by correction or by an explicit classification change.
2. Repair the two `V-23` clause-4 failures: `V-15`, `V-27` and `V-28` must each **name the missing
   capability in their own row**, not only in the L1013 prose.
3. Make clause 1 **decidable** by declaring what "cannot produce" means operationally: *a row violates
   clause 1 iff the Method, applied to the frozen text, yields a value different from the Expected, or if
   the Method has no declared detectable pattern or no enumerated domain.* Then `V-19`, `V-20` and `V-14`
   become decidable instead of judgement calls.
4. Re-run `V-23` **after** those repairs, record the result, and state the output. `V-23` must **not** be
   recorded `PASS` while any row above remains uncorrected; and the ledger's own `V-8`/`V-9` internal-
   consistency row (`ledger.md` §6, last-but-three row) must be updated to the post-remediation state
   rather than left as the current `FAIL — MB-2`.

## 9. Closure obligations — deterministic pre-review checks the parent must run before freezing the remediated candidate

All checks below are read-only and run from the worktree root. Let `F` be the spec path. Each check states
its **decision procedure**; a non-empty violation list blocks the freeze.

**C-1 — every declared count equals its derived value.**
```bash
F=docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
m_nodes=$(awk '/^### 3\.1 Nodes/,/^\*\*Digest homes/' "$F" | grep -cE '^\| `S[0-9]+` \|')
m_stages=$(awk '/^### 4\.1 /,/^### 4\.2 /' "$F" | grep -cE '^\| \*\*N[0-9]+\*\* \|')
m_sub=$(awk '/^### 4\.2 /,/^### 4\.3 /' "$F" | grep -cE '^\| `N[46][abc]` \|')
m_rank=$(sed -n '/^### 4\.3 /,/^### 4\.4 /p' "$F" | grep -oE '`[0-9]`:' | sort -u | wc -l | tr -d ' ')
m_edge=$(awk '/^### 4\.4 /,/^### 4\.5 /' "$F" | grep -cE '^\| [0-9]+ \| `S')
m_nedge=$(awk '/^### 4\.5 /,/^### 4\.6 /' "$F" | grep -cE '^\| [0-9]+ \| `S')
m_pred=$(awk '/^### 6\.2 /,/^## 7\./' "$F" | grep -cE '^\| \*\*P[0-9]+\*\* \|')
m_code=$(awk '/^### 12\.1 /,/^### 12\.2 /' "$F" | grep -cE '^\| `[A-Z0-9_]+` \|')
m_inv=$(awk '/^## 5\. /,/^## 6\. /' "$F" | grep -oE '\*\*I-[0-9]+\*\*' | sort -u | wc -l | tr -d ' ')
m_chk=$(awk '/^## 14\. /,/^## 15\. /' "$F" | grep -cE '^\| V-[0-9]+ \|')
m_gate=$(awk '/^### 13\.2 /,/^### 13\.3 /' "$F" | grep -cE '^\| [0-9]+ \| ')
m_ap=$(( m_nodes - 2 ))
# decision: require 14 9 5 10 38 7 26 33 12 28 23 12
echo "$m_nodes $m_stages $m_sub $m_rank $m_edge $m_nedge $m_pred $m_code $m_inv $m_chk $m_gate $m_ap"
```
**Additionally require, per `§4.3`, that `V-8`'s Expected token equals `$m_pred` and `V-9`'s equals
`$m_code`, and that `V-5`/`V-7`/`V-2` compare against the derivations rather than printed numerals:**
```bash
sed -n '984,1011p' "$F" | grep -nE '^\| V-(2|5|7|8|9) \|'
# decision: V-8 shows 26; V-9 shows 33; V-2 does not cite a literal as its authority;
#           V-5 and V-7 cite §4.4/§4.5 row counts, not §3.2's printed numerals
```

**C-2 — rank closure and no self/future dependency (edge table is the sole graph of record).**
```bash
edge=$(awk '/^### 4\.4 /,/^### 4\.5 /' "$F" | grep -E '^\| [0-9]+ \| `S')
awk -F'|' '{c=$3; p=$4; cr=$6+0; pr=$7+0;
            gsub(/[ `]/,"",c); gsub(/[ `]/,"",p);
            if (c==p) self++;
            if (!(cr>pr)) viol++ }
     END{print "self="self+0, "rank_violations="viol+0}' <<<"$edge"
# decision: self=0 rank_violations=0 ; also require 38 rows and 38 distinct (consumer,consumed) pairs
```
Plus: every `CONSUMER_RANK`/`CONSUMED_RANK` cell must equal §4.3's rank map (`S0:0 S1:1 S2:2 S3:1 S4:1
S5:0 S6:1 S7:3 S8:5 S9:4 S10:8 S11:6 S12:7 S13:9`) — a cross-compare script, 0 disagreements.

**C-3 — reference-class closure.**
```bash
# every declared reference resolves to exactly one §8.4 arm; commit SHAs are never resolved as file paths
grep -nE 'PATH_REFERENCE|FILE_BLOB_REFERENCE|COMMIT_OBJECT_REFERENCE|EXTERNAL_OWNER_RULING_REFERENCE' "$F"  # 4 classes, arms (a)-(d)
grep -nE 'git ls-files|ls-files' "$F"     # decision: no rule resolves a commit SHA via ls-files
# every commit identity used is resolvable as a commit object; every path reference exists in S13's tree
for s in <each declared commit-sha literal>; do git cat-file -e "$s^{commit}" || echo "UNRESOLVED $s"; done
# decision: zero unresolved; zero references resolved to scratch or to a non-ALLOW ruling
```

**C-4 — `S7` → `S9` → `S13` topology.**
```bash
grep -cE 'parent\(S9\) ?= ?`?S7|parent\(S9\)=S7'   "$F"   # >=1 in §4.1/P9/§8.6/V-15
grep -cE 'parent\(S13\) ?= ?`?S9|parent\(S13\)=S9' "$F"   # >=1
grep -cE 'S7\.\.S9' "$F"; grep -cE 'S9\.\.S13' "$F"; grep -cE 'S7\.\.S13' "$F"   # all three hops named
# decision: all present, and V-15 labels the per-hop emptiness MACHINE_REQUIRES_TIER1 / NOT_OBSERVED
# (no commit B or E exists at this base; the runtime emptiness is NOT_OBSERVED, not PASS)
```

**C-5 — B1 unconditional (no artifact field parameterizes the expected value).**
```bash
grep -nE 'baseline_value|expected_sha|b1_value|expected_digest' "$F"
# decision: every hit is a removal or negation statement; P11/§9.7 compares a literal constant only;
#           zero fields whose value supplies, overrides or parameterizes the expected digest
grep -n 'c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4' "$F"  # one normative home (§9.7)
```

**C-6 — no live `OD-1(b)` branch.**
```bash
grep -nE 'not a waiver|inadmissible' "$F"                # §9.4 items 1-5 present
grep -nE 'OD-1\(b\)' "$F" | grep -viE 'conditional|only|absent|inadmissib|prohibit|forbid|never'
# decision: no text admits OD-1(b) without all five §9.4 conditions; item 5 is a prerequisite, never a
#           waiver; S6 is absent unless OD-1(b); no predicate admits the branch without S6 + P13
```

**C-7 — every normative field has a (substantive) consumer.**
```bash
# for each Required=yes field of §9.2, its named predicate must actually read it in §6.2
for f in policy_decision_id authority decision_time expires_at generation_applicability decision \
         od_1_reading baseline_policy supersession_permitted applicable_spec applicable_plan \
         supersedes superseded_by revocation_ref superseded_value replacement_value \
         owner_visible_delta historical_value_retained; do
  printf '%-28s consumer-in-6.2=%s hits-in-9.2=%s\n' "$f" \
    "$(awk '/^### 6\.2 /,/^## 7\./' "$F" | grep -c "$f")" "$(awk '/^### 9\.2 /,/^### 9\.3 /' "$F" | grep -c "$f")"
done
# decision: every field with hits-in-9.2 > 0 has consumer-in-6.2 >= 1, AND the cited predicate's own text
# reads the field (name-existence alone is NOT sufficient — cf. MB-3): generation_applicability must appear
# inside P1, and applicable_spec/applicable_plan must be bound to a verifier-derived value, not to S3's
# producer-authored declaration (MB-4)
```

**C-8 — exact `S8` retained; payload→`S8` transform absent from load-bearing gates (`MB-6`).**
```bash
grep -nE 'NON_LOAD_BEARING|re-deriv|retained payload|EMBEDDED_ENTITLEMENT_PAYLOAD' "$F"
# decision (one of two, declared in the spec):
#   (i) the transform is FROZEN: the algorithm is stated normatively AND demonstrated on a second
#       independent fixture, and the NON_LOAD_BEARING label is replaced; OR
#   (ii) the transform is ABSENT from every load-bearing gate: §7.4 Class I no longer lists
#       "the re-derivation of S8 from the retained payload", N8 row 22 no longer requires it, and
#       V-28's Expected no longer requires it.
# A state where the label is NON_LOAD_BEARING while (a)-(c) still require the transform BLOCKS.
```

**C-9 — `S8` exact and single-homed.**
```bash
grep -n 'c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4' "$F"
grep -nE 'S8.{0,40}(S13|retained in)' "$F"
# decision: exactly one normative constant; S8 is written at N5 and retained in S13's tree, and is
#           explicitly NOT a member of commit B
```

**C-10 — both blocker-set closures, every member dispositioned (`V-24` as replaced).**
```bash
FCL=docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-final-review-closeout.md
RCL=docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-revision-closeout.md
LED=docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision/ledger.md   # or the remediation ledger
grep -oE 'P-MB-[0-9]+' "$FCL" | sort -u -V > /tmp/RD_A          # |A| must be 18
grep -oE '(^|[^-])MB-[0-9]+' "$RCL" | grep -oE 'MB-[0-9]+' | sort -u -V > /tmp/RD_B   # |B| must be 13
sed -n '/^## 5\. /,/^## 6\. /p' "$LED" | grep -oE '^\| `(P-)?MB-[0-9]+`' | tr -d '|` ' | sort -u -V > /tmp/RD_D
echo "A=$(wc -l </tmp/RD_A | tr -d ' ') B=$(wc -l </tmp/RD_B | tr -d ' ') D=$(wc -l </tmp/RD_D | tr -d ' ')"
echo "missing-from-D (A):"; comm -23 /tmp/RD_A /tmp/RD_D     # must be empty
echo "missing-from-D (B):"; comm -23 /tmp/RD_B /tmp/RD_D     # must be empty
echo "D-outside-union  :"; comm -13 <(cat /tmp/RD_A /tmp/RD_B | sort -u) /tmp/RD_D   # must be empty
# decision: A=18, B=13, all three lists empty. A/B are the ONLY admissible D members; lane-local ids are
# out of domain by declaration.
```

**C-11 — placeholder scan returns zero (`NB-3`).**
```bash
awk '/^\| V-25 \|/{next} /TBD|TODO|FIXME|XXX|\?\?\?|<placeholder>/{c++} END{print c+0}' "$F"
# decision: 0, and V-25's Method cell declares the exclusion of its own row
```

**C-12 — no stale "recorded in the run ledger" / "at this base" measurement home.**
```bash
grep -nE 'recorded in the (run )?ledger|at this base' "$F"
# decision: every surviving occurrence is either (i) a genuine ledger home that the ledger actually
#           contains, or (ii) a base-anchored historical measurement whose anchoring commit is stated and
#           which no predicate depends on. Zero unqualified currency claims over a moving quantity.
```

**C-13 — every §14 row satisfies `V-23` (`§8.1` obligations).**
```bash
sed -n '/^## 14\. /,/^## 15\. /p' "$F" | grep -cE '^\| V-[0-9]+ \|'     # 28, V-24 retained in place
# decision: per §8.1 — V-8/V-9 = derived values; V-13 producible with declared exceptions;
#           V-22 clause text no longer falsified by §6.1/§11.4; V-24 replaced in place;
#           V-25 zero-returning; V-28 no longer depends on the unfrozen transform;
#           V-15/V-27/V-28 each name their missing capability in-row;
#           V-14/V-19/V-20 have declared domains and patterns. Then re-run V-23 and record the result.
```

## 10. `NOT_OBSERVED` register

| Item | Why not observed |
|---|---|
| Any runtime execution of a generation, `P1`–`P26`, `N8`, or `V-27`/`V-28` | No generation exists; the §13.2 Tier-1 capabilities are absent (§13.3, `MEASURED`) |
| `V-15`'s three per-hop `git diff --diff-filter=MDRT` emptiness results | Commits `B` and `E` do not exist; only the document clauses are checkable |
| The preserved local Stage-B fixture's byte-exact internals (`CodeDirectory` bytes, code/special slots, CDHash, `teamOffset` value, the 768-byte `S8` slice) | Outside this lane's scope and deliberately not touched; the CR3/CR4 `MEASURED` figures were accepted as declarations, not re-measured by this lane |
| `identity.json`'s 759-byte / 17-field / 70,154-byte figures | The manifest does not exist in the fixture (`CR3` `NOT_OBSERVED`) |
| The 227-row matrix's **row content** | Only its location and its self-reported total were verified; the 227 rows were not enumerated (`CR4` shares this limit) |
| Whether any lane-local comment identifier without a `P-MB` alias belongs in a closure set | **Resolved differently from `CR4`:** the replacement `V-24` declares them out of domain by construction, so the question no longer blocks the instrument |
| `COORDINATOR_STATE.md` beyond its `OD-1`…`OD-9` sentence | Not read in full; only the undecided-rulings sentence, via `CR1`–`CR4` |
| The direct owner instruction underlying the applied rulings | No independent tracked artifact records it; `NOT_OBSERVED` from the repository (agrees with the ledger's own limitation) |
| Whether any *untracked* file carries a raw-discovery digest, a personal value, or protected media | Tracked-scan scope only |
| Whether the frozen spec's fixture measurements reproduce | No build/sign/probe permitted to this lane |
| The parent session's effective model/reasoning | Only this lane's own descriptor was read, as required |

## 11. Disagreements with the certifier memos, with evidence

1. **`CR2` `G1` and `CR3` `TH-4`: "no §12.1 code token contains a digit" — WRONG.** `GENERATION_B_TIER1_GATE_UNMET`
   contains a digit. A `[A-Z_]+` token-shape scan over the §12.1 code column returns **34** tokens while the
   row count is **33**. `CR1` `C8` states the correct fact ("the digit-bearing code is
   `GENERATION_B_TIER1_GATE_UNMET`"), so `CR1` and `CR2`/`CR3` contradict each other inside one wave. The
   consequence is material to the *fix*: the parenthetical is true and should be kept (reworded), and only
   the `Expected` should change. Treating the parenthetical as the defect would leave `V-9`'s `Expected` at
   34 or replace it with an unexplained 33.
2. **`CR4`'s `F_source` locator ("ledger L138–140's definition") and the closeout/ledger phrase "this
   ledger §5's source list" are both stale.** `grep -n 'F_source'` over the revision ledger returns five
   hits, all *descriptive*; the ledger defines no source list anywhere, and L138–140 are lane-finding
   disposition rows. The second definition is in `LANE-E-…md` §8 (`F_source := the union of the records
   above`), ordinal-keyed. The `MB-11` root cause is therefore **not** "two definitions in two documents"
   but "one definition in the spec, one in a lane memo, and a narration in the ledger that misnames its own
   contents". The fix must retarget the locator as well as the set.
3. **`CR4` `F11` understates `V-13`.** `CR4` reports that §3.1 has no consumer column and that `S13` appears
   in no `CONSUMED` cell. Measured additionally: **three** rows (`S0`, `S5`, `S6`) also have no creating
   stage, so `V-13`'s "exactly one creating stage" clause is independently non-producible. `V-13` is not
   merely missing a source column; it is a three-clause universal with an exception on every clause.
4. **`CR1` `C16` ("0 stale `§x.y` in the frozen spec") is correct, and the revision closeout's non-blocking
   sentence "both the spec's §2.3 and the ledger cite a non-existent 'spec §2.3'" is imprecise.** Measured:
   the spec contains **0** `§2.3` tokens; only the ledger cites it, at **L64 and L132**. `CR1-40`, `CR2-G4`
   and `CR3` all cite ledger L55/L56/L122 for the same defect — those lines no longer carry the references
   (the ledger was amended at closeout). The live line numbers are L64/L132; corrections should key on the
   text, not the line numbers.
5. **`CR1-41` vs `CR2-G5` on the `GENERATION_SCOPED_ONLY` grep claim.** Both are compatible and both are
   right: true at the declared spec-writing base `edfbd67` (0 hits), false at the freeze commit (4 files /
   14 hits). This lane did not re-run it (outside scope) but records that the "at this base" phrase in §2
   L93 is the actual defect — it is ambiguous between the two bases.
6. **The 227-row-matrix citation defect is unreported by all four certifiers, the closeout, and the
   architecture review.** See §5.6. It is mechanically verifiable and it sits inside the very section
   (`§15`) whose completeness claim `V-24` was written to support.
7. **`CR2` `N-7` ("ledger §5 leaves all 18 `INDEPENDENT REVIEW RESULT` cells `PENDING`") and `CR4`'s
   `T-2` (five `/tmp/frozen_spec.md` reads) are both stale relative to the closeout ledger**, which now
   carries filled `CONFIRMED`/`OVERCLAIMED` cells. This is expected (the ledger was amended after those
   lanes ran) but it means line numbers and cell states in `CR1`–`CR4` must not be trusted blindly; every
   correction above was re-derived from the current frozen bytes.

## 12. Minimum corrections — one line each, with A′ impact

| # | Finding | Minimum correction | Alters A′? |
|---|---|---|---|
| 1 | `V-8` Expected 27 (26 exist) | Set `V-8` Expected to **26** | No |
| 2 | `V-9` Expected 34 (33 exist) | Set `V-9` Expected to **33**; reword the parenthetical to name `GENERATION_B_TIER1_GATE_UNMET` | No |
| 3 | Twelve copied counts can drift | Declare the **derivation rule** normative for all 12; keep printed numerals as non-normative annotations; make `V-2`/`V-5`/`V-7` compare against derivations | No |
| 4 | `V-24` non-deterministic (`MB-11`) | Replace in place with the two named closed sets (`PRIOR_MATERIAL_SET` 18 / `CURRENT_REMEDIATION_SET` 13), verbatim-identifier key, lane-local ids out of domain | No |
| 5 | Ledger has no `MB-1…MB-13` disposition table | Add an explicit 13-row `MB-*` disposition table; retarget the `F_source` locator from "this ledger §5" to `LANE-E §8` | No |
| 6 | 227-row matrix cited to the wrong `LANE-F` | Retarget §15 L1025–1026 and §16 L1086 to `…-architecture-reset/lanes/LANE-F-findings-matrix.md` | No |
| 7 | `S13` consumer / `V-13` non-producible | Add a **derived** consumer column to §3.1 + declared `S13` exception; rewrite `V-13` with the three-clause expected and the `S13`/non-stage-creator exceptions | No |
| 8 | §16 "five tables" | "five" → "**six**" | No |
| 9 | `V-25` self-hit | Declare the row's own Method cell the only permitted occurrence; scan every other line; define "unfilled section" | No |
| 10 | §3.1 renderer/signing-identity wording | "the renderer and signer consume" → "the **signer** consumes (the renderer consumes none of it — §11.2)" | No |
| 11 | False measurement home + currency | Delete "at this base … recorded in the run ledger"; state the anchoring commit; **substitute no new number** | No |
| 12 | Blank-line statistic | Spec: no action. Ledger: state 186 blank / 913 non-blank / 16 rules | No |
| 13 | "spec §2.3" | Ledger L64/L132 → "§2's closing provenance paragraph"; spec unchanged | No |
| 14 | `V-9` parenthetical | Keep, reworded (see #2) — it is **true** | No |
| 15 | Tier-enforcement wording | Scope "no members" to §6.2; scope "no row is `MACHINE_AVAILABLE_NOW`" to §6.2 predicates; §11.4 "what `P16` enforces" → "checks" | No |
| 16 | `P3` coherence | Add the 8-combination admissibility table with exactly 2 admissible rows; `P3` cites it | No (table, not a graph element) |
| 17 | `P17` record set | Name the four §9.2 `OD-1(b)` elements in `P17` and in `OWNER_RULING_SUPERSESSION_INCOMPLETE` | No |
| 18 | "matches no file" | Restate as "no file under `scripts/` or `src/`"; leave the `ENTITLEMENT_ALLOWLIST_VIOLATION` "no Python file" claim as-is (0) | No |
| 19 | `V-14`/`V-19`/`V-20` thin instruments | Declare domains and detectable patterns, or state `NOT_OBSERVED` per class; widen `V-20` to the local-user-path class | No |
| 20 | `V-28` depends on the unfrozen transform | Resolve `MB-6` (freeze the algorithm + second fixture, or drop the transform from Class I / `N8` row 22 / `V-28`) | No |
| 21 | `V-23` "zero violations" | Repair the six clause-1 rows and the clause-4 rows; make "cannot produce" decidable; re-run and record | No |
| 22 | `V-26` method precision | `git hash-object` → `git rev-parse <frozen-ref>:<path>` against §1 | No |
| 23 | `V-15` mixed scope | Split its Expected into the present document clause and the Tier-1 `NOT_OBSERVED` clause | No |

**No correction in this memo alters the selected architecture A′.** None adds, removes or moves a node, a
stage, a sub-stage, a rank, a predicate, a failure code, an edge, or an identity home. The two structurally
largest corrections — `NB-8`'s derived §3.1 consumer column and `NB-11`'s admissible-combination table —
add a **derived column** and a **lookup table** respectively; both are inspection surfaces over semantics
that already exist in `§4.4`, `§9.2` and `§9.4`, and both leave every count in `§3.2` unchanged.

## 13. Verdict

**`RD_COMPLETE`** — the lane's analysis is complete and this memo is its only output. The root-cause
analysis independently confirms `MB-2` and `MB-11`, adds one unreported reference-resolution defect
(the 227-row-matrix mis-citation, §5.6), converts the entire non-blocking list into 13 decided
`FIX_NOW`/`LEAVE` items with exact minimal text, and finds that **11 of 28 `§14` rows require correction**
(8 self-falsifying/non-deterministic + 3 thin instruments), with `V-23`'s "zero violations" claim
unassertible on the frozen bytes.

**Blockers this lane reports (for the remediation turn, not for this lane to fix):**

- `MB-2` — confirmed; two cells (`V-8` 27→26, `V-9` 34→33).
- `MB-11` — confirmed and **re-scoped**: the ledger has no `F_source` list; the second definition is in
  `LANE-E §8`; there are four defensible readings with three outcomes; and `D` currently fails to cover
  `MB-1…MB-13` at all.
- **NEW (unreported by the closeout and all four certifiers)** — the 227-row matrix is cited to a file that
  contains neither 227 rows nor the token `227`.
- `MB-6`, `MB-10`, `MB-3`/`MB-4` re-surface here as the dependencies of `V-28`, `NB-5`, and `V-14`
  respectively; this lane does not restate their full root causes.

**No `PASS` is claimed for Gate 0, Stage B, the specification, any generation, or any check in this memo.
No remediation was performed.** Read-only inspection only; one file written; no git write beyond the
`add`/`commit` of this memo required by the contract.
