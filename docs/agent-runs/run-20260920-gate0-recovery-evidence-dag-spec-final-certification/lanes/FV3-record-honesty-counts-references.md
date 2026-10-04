# FV3 — Record honesty / counts / references / prose

**RUN_ID:** `run-20260920-gate0-recovery-evidence-dag-spec-final-certification`
**LANE_ID:** `FV3-record-honesty-counts-references`
**WRITE_MODE:** `REVIEW_ONLY` — one write only: this memo.
**ALLOWED_WRITE_PATHS:** `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-final-certification/lanes/FV3-record-honesty-counts-references.md`

## 0. Model / reasoning

| Item | Value | Evidence |
|---|---|---|
| Declared model / reasoning | `deepseek-flash` / `high` | spawn contract |
| Effective model / reasoning | `NOT_OBSERVED` | `env \| grep -i '^DSH'` returns only `DSH_WEB_URL`, `DSH_SHELL`, `DSH_SESSION_ID`, `DSH_HOME` — no model/reasoning metadata is exposed inside the lane; per AGENTS.md §21 the parent must verify effective values from runtime/config before acceptance |

## 1. Preflight (mandatory, executed first)

Observed tuple:

```
repository_root          = /Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gate0-recovery-evidence-dag-spec-final-certification/lanes/FV3-record-honesty-counts-references   (git rev-parse --show-toplevel)
worktree_path            = /Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gate0-recovery-evidence-dag-spec-final-certification/lanes/FV3-record-honesty-counts-references   (pwd)
branch                   = agent/run-20260920-gate0-recovery-evidence-dag-spec-final-certification/FV3-record-honesty-counts-references
base_sha                 = b3056550666bb683fb9715d691e2f05c75dc8d49
head_sha (at preflight)  = b3056550666bb683fb9715d691e2f05c75dc8d49
write_mode               = REVIEW_ONLY
allowed_write_paths      = docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-final-certification/lanes/FV3-record-honesty-counts-references.md
```

Commands and raw output:

```
$ git rev-parse HEAD
b3056550666bb683fb9715d691e2f05c75dc8d49
$ git rev-parse --abbrev-ref HEAD
agent/run-20260920-gate0-recovery-evidence-dag-spec-final-certification/FV3-record-honesty-counts-references

$ git rev-parse b3056550666bb683fb9715d691e2f05c75dc8d49:docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
dc5c2a33dec4766c20cdade384066cb6f838a4ba
$ git hash-object docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
dc5c2a33dec4766c20cdade384066cb6f838a4ba
$ shasum -a 256 docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
d8460062c6e582057c41d4e4e52a28bdd5e33c677884fa6474f573a9f90a8c55  docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
$ wc -l < docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
    1328
```

All four identity values equal the contract (`SPEC_BLOB=dc5c2a33…`, `SPEC_SHA256=d8460062…`, `SPEC_LINES=1328`), HEAD == BASE_SHA, branch matches. **PREFLIGHT: PASS.** Working tree clean at entry (`git status --porcelain` → empty).

## 2. Read scope

Whole `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` (1328 lines), read in full from this worktree only. Read-only supporting surfaces: `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-normalization/ledger.md`, `docs/audits/2026-09-20-…-spec-{final-review,revision,normalization}-closeout.md`, `scripts/stage-b-render-entitlements.py`, `scripts/stage-b-build-app.sh`, `scripts/stage-b-signed-controller.py`, `scripts/verify-stage-b-sandbox.py`, `scripts/verify-workspace.sh`, `scripts/verify-gate0.py`, `src/gate0/feasibility/macos_stage_b_target_safety.py`, and git object history. No remediation, no writing-plans, no probe/provider/network action, no protected media touched, no nested subagent.

## 3. Count recomputation (item 1)

Every declared count in §3.3 (lines 221–232), recomputed from the table it derives from:

| Quantity (spec line) | Declared echo | Authority cited | Recomputation command (row-count of the named table) | Observed | Match |
|---|---|---|---|---|---|
| Nodes (L221) | 12 | `TABLE-NODES` §3.1 | `sed -n '170,181p' $SP \| grep -c '^\| \`S'` | 12 | YES |
| Conditional nodes (L222) | 0 | §3.2 prose | §3.2 declares none; §3.2 text confirms | 0 | YES |
| Stages (L223) | 9 (`N0`…`N8`) | `TABLE-STAGES` §4.1 | `sed -n '242,250p' \| grep -c '^\| \*\*N'` | 9 | YES |
| Sub-stages (L224) | 5 | §4.2 sub-stage table | `sed -n '261,265p' \| grep -c '^\| \`N'` | 5 | YES |
| Rank groups (L225) | 10 | distinct ranks §4.3 | §4.3 L282–283 lists `0..9` | 10 | YES |
| Dependency edges (L226) | 28 | `TABLE-EDGES` §4.4 | `awk 'NR>=300&&NR<=329' \| grep -cE '^\| [0-9]+ \|'` | 28 | YES |
| Declared non-edges (L227) | 3 | `TABLE-NONEDGES` §4.5 | `awk 'NR>=341&&NR<=346' \| grep -cE '^\| [0-9]+ \|'` | 3 | YES |
| Predicates (L228) | 29 | `TABLE-PREDICATES` §5.2 | `awk 'NR>=380&&NR<=410' \| grep -cE '^\| \*\*P'` | 29 | YES |
| Distinct failure codes (L229) | 29 | `TABLE-CODES` §13.1 | `awk 'NR>=1014&&NR<=1044' \| grep -cE '^\| \`'` | 29 | YES |
| Verification checks (L230) | 21 | `TABLE-VERIFICATION-CHECKS` §15 | `awk 'NR>=1197&&NR<=1217' \| grep -cE '^\| V-'` | 21 | YES |
| Tier-1 gate rows (L231) | 21 | `TABLE-TIER1-GATE` §14.2 | `awk 'NR>=1107&&NR<=1127' \| grep -cE '^\| [0-9]+ \|'` | 21 | YES |
| Load-bearing machine-readable tables (L232) | 8 | §17 table directory | `awk 'NR>=1296&&NR<=1306' \| grep -cE '^\| \`TABLE-'` | 8 | YES |

Raw command/output for the eleven row counts (single block, as run):

```
=== TABLE-NODES rows ===           12
=== TABLE-STAGES rows ===          9
=== TABLE sub-stages rows ===      5
=== TABLE-EDGES rows ===           28
=== TABLE-NONEDGES rows ===        3
=== TABLE-PREDICATES rows ===      29
=== TABLE-CODES rows ===           29
=== TABLE-VERIFICATION-CHECKS rows ===  21
=== TABLE-TIER1-GATE rows ===      21
=== §17 directory rows ===         8
```

**No declared count in the frozen spec is wrong.** Every one of the twelve §3.3 echoes recomputes exactly; no COUNT_MISMATCH exists in this scope.

Additional independent count verifications (all match):

| Claim (line) | Observed |
|---|---|
| §13.1 "thirty-three rows minus eleven removed plus seven added equals the twenty-nine rows" (L1064–1066) | rev-2 `TABLE-CODES` rows = **33**; set diff rev-2→rev-4 = **11 removed**, **7 added**; 33−11+7=29 ✓. Removed set is exactly the eleven `OWNER_RULING_*`/`SUPERSESSION_DELTA_INVALID` names of L1045–1049; added set is exactly the seven names of L1058–1064 |
| §17 "ten dependency edges and four declared non-edges" removed from rev 2 (L1312–1313) | rev-2 `TABLE-EDGES` rows = **38** (38−28=10 ✓); rev-2 `TABLE-NONEDGES` rows = **7** (7−3=4 ✓) |
| §17 / §3.1 "minus the two `OD-1(b)`-only nodes `S5`/`S6`" (L163) | rev-2 §3.1 node rows = **14** (14−2=12 ✓) |
| §16.2 `PRIOR_MATERIAL_SET` "exactly 18" (L1268) | `grep -oE 'P-MB-[0-9]+' final-review-closeout \| sort -u \| wc -l` = **18** ✓ |
| §16.2 `CURRENT_REMEDIATION_SET` "exactly 13" (L1269) | strict `(^\|[^A-Z-])MB-[0-9]+` over the revision-2 closeout = exactly `MB-1 … MB-13` = **13** ✓ (the `MB-16`/`MB-18` tokens in that file are `P-MB-16`/`P-MB-18`, excluded by the strict pattern) |
| §8.3 totals (L539–540) | 259,392+514+2,200+52+892+811+481 = **264,342** ✓; 264,342+759 = **265,101** ✓ |
| §8.2 superblob arithmetic (L543–546) | 20,464−7,248 = **13,216** ✓; blob lengths from the five entry offsets 52/944/1,164/1,975/2,456: 892+220+811+481+4,792+52 = **7,248** ✓ (equals the declared superblob length) |
| §8.4 sizes (L582, L596) | 767+1 = **768** ✓; 8+803 = **811** ✓ |
| §9.7 permit/prohibit sets (L747–757) | `PERMITTED_ENTITLEMENT_KEYS` = 3 entries, `PROHIBITED_ENTITLEMENT_KEYS` = 4 entries ✓ matches "exactly the three permitted keys" (L760) and "The four prohibited keys" (L761) |
| §3.1 "Three further declared relations" (L186–190) | `S12⟸S2`, `S9⟲S2`, `S8⟸S2` = 3 ✓, and the cited `TABLE-EDGES` rows are correct: row 12 = `S11⟸S2 RECORDS_DIGEST`, row 19 = `S12⟸S2 RECORDS_DIGEST`, row 8 = `S9⟸S2 RECORDS_IDENTITY`, row 10 = `S8⟸S2 RECORDS_IDENTITY` |

## 4. Findings

### BLOCKER 1 — `FALSE_CLAIM`: §1.1 row 16's changed-section list is false in both directions

**Spec location:** line 64, §1.1 row 16, the cell's final clause:

> "…and every section this revision changed is §1.1, §3.1, §3.3, §4.2, §4.3, §4.4, §4.5, §5.1, §5.2, §6, §8.3, §8.4, §8.6, §8.7, §9.3, §11, §12.2, §12.3, §12.4, §12.5, §12.6, §13.1, §14.2, §14.3, §15, §16, §17"

**Commands run (this turn):**

```
$ git diff -U0 7778b5cf57653e9eee1ec102031096c5d9446400 -- $SP   # rev-3 frozen blob -> rev-4 frozen blob
total hunks: 67
hunks whose new-file position falls in §1     (lines  34- 44): [42]
hunks whose new-file position falls in §2.2   (lines  99-142): [141]
hunks whose new-file position falls in §3.2   (lines 199-204): [201, 203]
hunks whose new-file position falls in §4.1   (lines 238-256): [252]
hunks whose new-file position falls in §4.2   (lines 257-271): []
hunks whose new-file position falls in §8.7   (lines 650-669): []
```

Observed section-level change set for revision 3 → revision 4 (union of rev-3 sections of deleted lines and rev-4 sections of added lines):

```
['1','1.1','2.2','3.1','3.2','3.3','4.1','4.3','4.4','4.5','5.1','5.2','6','8.3','8.4','8.6',
 '9.3','11','12.2','12.3','12.4','12.5','12.6','13.1','14.2','14.3','15','16','17','(front)']
```

Compared with the declared list:

```
declared but NOT changed : ['4.2', '8.7']
changed but NOT declared : ['1', '2.2', '3.2', '4.1']   (plus unnumbered front matter)
```

**Content proof that the four omissions are real content changes (not line-shift artefacts):**

- §2.2 (line 112 area), hunk at new-line 141:
  `-widening — all of which this revision preserves (§11.3). No written conflict is therefore recorded.`
  `+widening — all of which this revision preserves (§12.4). No written conflict is therefore recorded.`
  — a corrected cross-reference, which is exactly what row 16 says it did: *"the references this revision corrected or introduced"*.
- §3.2 (lines 201/203), hunk:
  `-**This revision declares no conditional node.** All twelve nodes of §3.1 are always present. The`
  `+**This revision declares no conditional node.** Every row of `TABLE-NODES` is always present. The`
  (and deletion of the historical dropped-node enumeration).
- §4.1 (line 252), hunk introduces the stable identifier: the string ``**That table is `TABLE-STAGES`.**`` occurs exactly once as an added line in the diff (`count = 1`) — again the stable-id work row 16 claims.
- §1 (line 42), hunk at 42 rewrites the durable-design-authority row to *"introduced by **revision 3's** turn and byte-unchanged by revision 4; its blob and introducing commit are recorded forward only by that turn's run ledger and closeout"*.

**Content proof that the two inclusions were never touched by revision 4:**

```
$ python: block(r3,'### 4.2 Sub-stages') vs block(r4,'### 4.2 Sub-stages')
'### 4.2 Sub-stages': present in rev3=True; byte-identical block=True
$ python: block(r3,'### 8.7 Elided members') vs block(r4,'### 8.7 Elided members')
'### 8.7 Elided members': present in rev3=True; byte-identical block=True
```

Per-revision-4-commit section maps (rev-3 blob → final blob, consecutive revision-4 commits):

```
6b4ee26483 -> 95547c7c14: ['6','11','15','16','17','1.1','2.2','3.1','3.2','3.3','4.1','4.3','4.4','4.5','5.1','5.2','8.3','8.4','9.3','12.2','12.3','12.4','12.5','12.6','13.1','14.2','14.3','(front)']
95547c7c14 -> 2d21685795: ['16','17','1.1','3.1','4.4','4.5','12.6','13.1','14.2','(front)']
2d21685795 -> 1b76bf7f70: ['17','1.1','3.1','14.3']
1b76bf7f70 -> d71097eb62: ['1','1.1','3.3','8.6','14.3']
d71097eb62 -> 3dd8e16ef8: ['15','1.1']
3dd8e16ef8 -> b305655066: ['1.1','14.3']
```

**Falsification attempts (all failed):**

1. *Could "this revision" mean only the normalization commit?* No: row 16's own first cell says **"Revision 4 only."**, and revision 4 is the whole 6-commit lineage (`6b4ee264` → `b3056550`); the final commit is titled *"revision 4 final freeze"*. Even under the narrower reading (the normalization commit `95547c7c` alone), the list is still wrong, because §2.2, §3.2, §4.1 and the front matter changed **in that same commit** while §4.2/§8.7 did not.
2. *Does another section scope the list as illustrative/non-authoritative?* No. §1.1's column header only scopes **section-number numbering** ("section numbers are revision-2 self-references… / revision-3"), and it explicitly claims the disposition column uses revision-3 numbers even though row 16 is a revision-4 row. No text declares the list non-exhaustive.
3. *Could §4.2/§8.7 have been changed and reverted inside revision 4?* No consecutive-commit diff in the lineage lists §4.2 or §8.7 at all, and the section blocks are byte-identical.

**Why material:** this is the spec's own completeness claim about its own change set — the exact defect class (`MB-H.6`, and row 16's own stated purpose: *"a correction could close a table while a stale echo of it survived"*). The frozen bytes make it internally false, and it is load-bearing for any certifier that uses the change log to bound the review surface. Classification: **FALSE_CLAIM**.

### BLOCKER 2 — none recorded

No second defect survived its falsification attempt. The candidates below were each falsified into non-blocking observations (see §6).

## 5. Reference resolution (item 3)

### 5.1 Section references `§N` / `§N.N`

Every `§` token in the frozen spec was extracted and resolved against the heading set. 50 distinct internal targets; all resolve:

```
§1 §1.1 §2.1 §2.2 §3.1 §3.2 §3.3 §4.1 §4.2 §4.3 §4.4 §4.5 §4.6 §5 §5.1 §5.2 §6 §7 §7.1 §7.2 §7.3 §7.4
§8.1 §8.2 §8.3 §8.4 §8.5 §8.6 §8.7 §9.1 §9.2 §9.3 §9.4 §9.5 §9.6 §9.7 §10.1 §10.2 §10.3 §10.4 §10.5
§11 §12 §12.1 §12.2 §12.3 §12.4 §12.5 §12.6 §13 §13.1 §13.2 §14 §14.1 §14.2 §14.3 §14.4 §15 §16 §16.1 §16.2 §17   -> all OK
```

Unresolved-as-internal tokens, each explicitly scoped to an **external** document by its own sentence: `§11.5` (L421, L1176 "C² rev-6 §11.5"), `§15.3` (L764 "C² §15.3's `N20` row"), `§28` (L765, L939 "C² rev-6 §28"), `§6.3` (L134 "design record §6.3"), `§5` (L77, L777 "`CANONICAL_CONTRACTS.md` §5"). No dangling internal section reference.

Two mis-**targeted** (not dangling) internal section pointers were found and are recorded as non-blocking under §6 (L112 `(§4.2)`, L243/L381 "authority tuple of §7.3") because §1.1 row 16 and §17 declare inline section numbers to be *navigational prose, not authority* ("section numbers remain beside them as navigational prose, which is permitted because they are not authority"; §17's directory column is headed "Section (navigational)").

### 5.2 `TABLE-*` identifiers

All eight used tokens (`TABLE-NODES`, `TABLE-STAGES`, `TABLE-EDGES`, `TABLE-NONEDGES`, `TABLE-PREDICATES`, `TABLE-CODES`, `TABLE-TIER1-GATE`, `TABLE-VERIFICATION-CHECKS`) are exactly the eight rows defined in §17 (L1298–1305). No `TABLE-*` token is used but undefined, and none is defined but unused. (One identity-scope ambiguity in `TABLE-STAGES` is recorded as a non-blocking comment, §6.2.)

### 5.3 Predicate / check / invariant / node / stage / code identifiers

Mechanical definition-vs-use resolution:

```
DEFINED predicates 29 ['P1','P2','P3a','P3b','P4','P5a','P5b','P6','P7','P8','P9','P10','P11','P12','P13',
                      'P14','P15','P16','P17','P18a','P18b','P18c','P19','P20','P21','P22','P23','P24','P25']
DEFINED checks 21 ['V-1' … 'V-21']
DEFINED invariants ['I-1' … 'I-12']
DEFINED nodes 12 ['S0','S1','S2','S3','S4','S7','S9','S8','S11','S12','S10','S13']
DEFINED stages ['N0'…'N8']  sub ['N4a','N4b','N6a','N6b','N6c']
DEFINED codes 29
P-ids USED but not defined: []
V-ids USED but not defined: ['V-24']
I-ids USED but not defined: []
S-ids USED but not defined: ['S5', 'S6']
N-ids USED but not defined: []
TABLE-CODES rows never referenced elsewhere: []
```

- `S5`/`S6`: used only in §1.1/§3.2/§17 as the **declared-not-defined** historical `OD-1(b)`-only nodes (§3.2 L202: "are **not defined** and are preserved by reference only (§2.2)"). Correct by construction, not dangling.
- `V-24`: used only at L61 in §1.1's **left** column, whose header declares those cells to be revision-2 self-references ("Revision-2 defect (section numbers are **revision-2** self-references…)", and L52/L53/L54 explicitly speak of "The revision-2 verification rows"). Resolves as a revision-2 identifier, not a reference into this document.

### 5.4 Failure-code closure (V-7, executed)

I executed V-7's instrument: `TABLE-PREDICATES` → `TABLE-CODES` is a bijection. All 29 codes are named by exactly one predicate row (`AUTHORITY_ECHO_MISMATCH`←P1, `GENERATION_IDENTITY_COLLISION`←P2, `RENDER_INPUT_NOT_FROZEN`←P3a, `OUTPUT_ROOT_AMBIGUOUS`←P3b, `SIGNING_ENTITLEMENTS_NOT_FROZEN`←P4, `BUILD_OUTPUT_SEAL_NOT_FROZEN`←P5a, `SEAL_IDENTITY_HOME_INCOMPLETE`←P5b, `SIGNED_BYTES_NOT_VERIFIER_DERIVED`←P6, `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE`←P7, `S8_NOT_RETAINED_EXACTLY`←P8, `BASELINE_ANCHOR_NOT_APPLIED`←P9, `ENTITLEMENT_ALLOWLIST_VIOLATION`←P10, `SIGNING_IDENTITY_DRIFT`←P11, `SEAL_PROJECTION_ELISION_INVALID`←P12, `SEAL_PROJECTION_PRIVACY_VIOLATION`←P13, `RENDER_NOT_BYTE_REPRODUCIBLE`←P14, `REPRODUCIBILITY_PROOF_VACUOUS`←P15, `RESULT_MANIFEST_NOT_FINAL`←P16, `AUTHORITY_CONSUMPTION_NOT_RECORDED`←P17, `PREBUILD_ANCHOR_NOT_FROZEN`←P18a, `FROZEN_EVIDENCE_MUTATED_BY_BUILD`←P18b, `ANCHOR_DIGEST_NOT_RECORDED`←P18c, `EVIDENCE_REFERENCE_UNRESOLVED`←P19, `EVIDENCE_NOT_RETAINED`←P20, `EVIDENCE_PACKAGE_NOT_ADDITIVE`←P21, `GENERATION_B_TIER1_GATE_UNMET`←P22, `GATE_COVERAGE_INCOMPLETE`←P23, `ENVELOPE_REFERENCE_NOT_ACCEPTED`←P24, `RAW_DISCOVERY_RETAINED`←P25). Zero gaps, zero orphans.

Predicate→gate-row coverage also holds: the union of predicate ids named by `TABLE-TIER1-GATE` rows 1–20 is all 29 (`P1..P25` incl. sub-ids; row 21 names none, as §14.2 L1097–1100 declares).

## 6. Non-blocking comments (do NOT change the verdict)

**6.1 Prose counts with no count-bearing instrument.** Every prose count I inventoried MATCHES its source table, so none is a count mismatch; the observations are about §3.3's own requirement ("a value that can be derived from a normative table must not be restated in prose unless a named mechanical check re-derives it from that table"). Cases with **no** count-bearing row in `TABLE-VERIFICATION-CHECKS` and no §3.3 echo row:
- L364 §5.1: **"Exactly four tier classes are declared, and no other tier label is admissible."** — true (4 rows). `V-10` tests *membership* ("every §5.2 class is one of the four §5.1 labels") and performs no tier-class count; §3.3 has no tier-class row.
- L274 §4.3: **"Two relations are used, with disjoint symbols."** — true (2 rows). `V-3` counts ranks, not relations.
- L1094 §14.2: **"This table has four declared row kinds, and every row belongs to exactly one of them"** — true (18+1+1+1=21). `V-14` counts rows; no row-kind count exists.
- L1133 §14.2: **"All 29 predicates of `TABLE-PREDICATES` are named by some row of this table."** — true (verified above); the sentence names no check, though `V-10` is named for the same coverage property four lines earlier (L1093–1094), which is why this is not recorded as a violation.
- By contrast §4.1's heading "The nine stages" (L238) IS re-derived by the named `V-2`, and §16.2 (L1262) **declares its own exemption** ("it is deliberately **not** a row of `TABLE-VERIFICATION-CHECKS`"), so both were falsified as findings.

**6.2 `TABLE-STAGES` identity spans two tables with different counts.** §3.3 L223 makes the authority for the "Stages **9**" echo "row count of `TABLE-STAGES` (§4.1)", while §17 L1299 defines `TABLE-STAGES` as "the stage table and the sub-stage table | §4.1, §4.2" (9 + 5 = 14 rows), and §3.3 L224's Sub-stages authority cell cites only "the §4.2 sub-stage table" — no §17 stable id. Judged non-blocking because the cell pins "(§4.1)" and `V-2` counts §4.1 and §4.2 rows **separately** against 9 and 5, so the instrument is deterministic; but the identity binding is ambiguous and row 16's claim that "the §3.3 echo table's authority cells now cite the stable identifier" is over-broad for the Sub-stages row (3.3 changed it from "count of §4.2 rows" to the current wording without citing `TABLE-STAGES`).

**6.3 Two mis-targeted inline section pointers (navigation only).**
- L112 §2.2 DR-6: "…`STANDING` is not a member of any vocabulary, predicate or branch in this specification (**§4.2**)" — §4.2 is "Sub-stages"; the content claimed lives in §12.4's structural-vocabulary proof (L946–960), `I-6` (L436) and §2.2 point 3 (L123–124).
- L243 §4.1 `N1` and L381 §5.2 `P1`: "the verifier-derived authority tuple of **§7.3**" — §7.2 is the section titled "The verifier-derived authority tuple" and says "The tuple is derived **before `N1`**"; §7.3 is "`S3`'s echo set". §14.2 gate row 1 (L1107) and the §12.4 proof (L953) cite `§7.2` for the same tuple, so the two pointers disagree within the document. Non-blocking under §1.1-16/§17's declared rule that inline section numbers are navigational prose rather than authority: the referenced object is named unambiguously ("authority tuple") and its authority home is identifiable.

**6.4 `GENERATION B MUST NOT EXECUTE` "every row" vs `P22`'s domain.** L1088: "**`GENERATION B MUST NOT EXECUTE` until every row of `TABLE-TIER1-GATE` exists and verifies.**" `P22` (L406) covers only "every capability row 1–18"; L1097–1100 declares row 21 "deliberately outside `P22`'s capability domain" and "a requirement of §8.7 and of this table rather than of any predicate", and no predicate/failure code evaluates row 21. The apparent overreach is **falsified as a finding** because §14.2 declares the exception explicitly in the same section (rows 19/20 are `P22`/`P23` themselves), so a reader is not misled; recorded as an observation on enforcement scope only.

**6.5 §3.1 "exactly one creating stage" vs `S0`.** L164: "Every node has exactly one creating stage and exactly one owner." `TABLE-NODES` L170 gives `S0`'s "Created at" as "by reference" (not a stage) and `N0` (L242) "Writes: nothing". The claim is imprecise for the pre-existing historical head; no check evaluates creating-stage cardinality. Judged non-blocking (S0 is explicitly "retained from the architecture authority", L163, and `N0` is where it is recorded).

**6.6 §12.4 "exactly one governed check".** L889: "A signing identity participates in exactly one governed check (`P11`)", while the same section's own table L895 records the `SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY` row as "(consumed by `P5a`, `P11`)". `P5a`'s text (L386) does not itself reference the CodeDirectory identity, so whether `P5a` "consumes" it is `NOT_OBSERVED` here; if "signing identity" means the declared identity values of `P11`, the sentence is consistent. Reported as a textual tension, not a confirmed contradiction.

**6.7 Recording-location "only" claims.** L1151 §14.3: "its blob is recorded in this run's ledger and its introducing commit is recorded forward **only** in this run's closeout". Observed: the blob `8259d48a…` IS in `…spec-normalization/ledger.md` (1 hit, L44) ✓ and in `…spec-normalization-closeout.md` (L55) ✓; the introducing commit `6b4ee264…` is in the closeout (L57) ✓ **and also** in the normalization ledger (2 hits, L576 and L637), so "only in this run's closeout" is stricter than the observed record. L42's parallel row says "recorded forward only by that turn's run ledger and closeout", and revision 3's run ledger/closeout do record both (verified). Non-material: the spec's statement is more restrictive than reality (a certifier following it still finds the value), and it does not affect the design-ruling provenance claim itself, which is independently TRUE (§7 below).

**6.8 §1.1 column header vs row 16 numbering.** §1.1's header (L47) declares the disposition column's section numbers to be **revision-3** numbers, but row 16 (L64, "Revision 4 only") uses revision-4 numbers. This is a scoping imprecision that compounds BLOCKER 1 (a reader applying revision-3 numbering is misdirected); under either numbering the list fails.

## 7. Spec-history table for the `3dd8e16` / `b305655` correction (item 8)

`git log --all --oneline --follow -- $SP`:

```
b3056550 gate0(spec): revision 4 final freeze and normalization closeout - AG1_CERTIFIED
3dd8e16e gate0(spec): revision 4 wave-4 remediation - FX1 non-blocking items applied; fifth freeze
d71097eb gate0(spec): revision 4 wave-3 remediation - FX2-1/FX2-2 timing claims corrected
1b76bf7f gate0(spec): revision 4 wave-2 remediation - F1 digest-home clause corrected, wave-2 non-blocking items applied
2d216857 gate0(spec): revision 4 FV-remediation pass - R-1..R-6 closed, candidate self-identity corrected, MB-13 regression repaired
95547c7c gate0(spec): revision 4 normalization - stable table ids, single-home derived facts, MB-A..MB-H closure, META-2 forward correction
6b4ee264 gate0(spec): revision 3 remediation - OD-1(a)-only narrowing, durable design ruling, MB-1..13 closure
01d47944 gate0(spec): revision 2 of the recovery evidence DAG design (A' build-output seal, generation-scoped rulings, closed failure vocabulary)
a90ab35d docs(gate0): formal evidence-DAG design spec for the Gate-0 recovery evidence model (Option B')
```

Spec blob at each commit in the file's history (`git rev-parse <commit>:$SP`), full observed table:

| commit | short | spec blob | revision |
|---|---|---|---|
| `a90ab35d2a…` | a90ab35d | `33278b3b60f2a918cf8143a41503a16d08d0e675` | rev-1 draft |
| `01d479440f…` | 01d47944 | `1c0bc3e95ceee06935f35fae407ea01389ca9550` | rev-2 (matches §1 line 12) |
| `6b4ee26483…` | 6b4ee264 | `7778b5cf57653e9eee1ec102031096c5d9446400` | rev-3 (matches §1 line 8) |
| `95547c7c14…` | 95547c7c | `155c981e849fd09525917e09b3e0c0592408923b` | rev-4 normalization |
| `2d21685795…` | 2d216857 | `5eef39e8526d7b3b08cae969d5a843ae1a1fc785` | rev-4 FV remediation |
| `1b76bf7f70…` | 1b76bf7f | `ee8ebebb7ab4ef2dd6fae739a846b5623efb0eff` | rev-4 wave-2 |
| `d71097eb62…` | d71097eb | `86786e47715d0fef32336c029a99e22a4d1ea8c6` | rev-4 wave-3 |
| `3dd8e16ef8…` | 3dd8e16e | `4509325f8b56216c0ce8b986833a87019e8c7399` | rev-4 wave-4 — **PRE-FINAL candidate** |
| `b305655066…` | b3056550 | `dc5c2a33dec4766c20cdade384066cb6f838a4ba` | **final frozen subject** |

Correction commands and raw output:

```
$ git rev-parse 3dd8e16ef860be3241f373f01696bae08188876c:$SP
4509325f8b56216c0ce8b986833a87019e8c7399
$ git rev-parse b3056550666bb683fb9715d691e2f05c75dc8d49:$SP
dc5c2a33dec4766c20cdade384066cb6f838a4ba

$ git log --all --find-object=dc5c2a33dec4766c20cdade384066cb6f838a4ba --format='%H %h %ci %s'
b3056550666bb683fb9715d691e2f05c75dc8d49 b3056550 2026-09-20 17:17:34 +0300 gate0(spec): revision 4 final freeze and normalization closeout - AG1_CERTIFIED
```

**Conclusion — the historical correction is CONFIRMED.** `3dd8e16ef860be3241f373f01696bae08188876c` holds a different spec blob (`4509325f…`), so it is a pre-final candidate and NOT the final subject. `b3056550666bb683fb9715d691e2f05c75dc8d49` holds `dc5c2a33…`, and `git log --all --find-object=dc5c2a33…` returns **exactly one commit, `b3056550`** — no commit other than `b305655` ever contained `dc5c2a33`, so the final spec blob first exists there.

## 8. `MB-H`, `META-1`, `META-2` (items 5, 6)

`MB-H` is the **composite** cross-reference / attribution / count-accuracy residual of the revision-3 certification (normalization ledger §5, L163), with eight individually-verified sub-items (ledger §5.1, L176–183). Verified against the frozen spec:

| Sub-item | Frozen-spec verification this turn | Status |
|---|---|---|
| `MB-H.1` (§3.3 edge echo named a check doing no row count) | §3.3 L226 = "row count of `TABLE-EDGES` (§4.4) | `V-4`"; `V-4` (L1200) requires "the row count to equal §3.3's declared edge echo" | CLOSED |
| `MB-H.2` (indexed-invariant echo had no instrument) | `grep -c 'Indexed invariants' $SP` → `0`; §6 (L426–443) states no invariant count; §3.3 has no invariants row | CLOSED |
| `MB-H.3` ("Added in this revision" under-declared) | L1058–1064 enumerate **all seven** added codes; set diff rev-2 vs rev-4 added = exactly those seven | CLOSED |
| `MB-H.4` (§17 removed-code arithmetic wrong) | No "twelve failure codes" literal remains; §17 L1314–1317 now defers the delta to `TABLE-PREDICATES`/`TABLE-CODES`/§13.1; derived removed = **11** | CLOSED |
| `MB-H.5` (forbidden arrow `→` in normative use) | `grep -n '→' $SP` → **exactly one occurrence**, L274, inside the §4.3 ban statement | CLOSED |
| `MB-H.6` (change-log refs pointed at nonexistent sections) | All internal `§N`/`§N.N` in §1.1 resolve to existing headings; only the four explicitly-external refs are unresolved | CLOSED |
| `MB-H.7` (`V-18` Expected not satisfiable) | L1214 Expected = "**zero bound occurrences** — no declared field carries any listed token. The instrument is **field-scoped, not text-scoped**…", matching the Method | CLOSED |
| `MB-H.8` (`V-20` rationale inaccurate) | L1216 now gives the true reason: "The scanner's domain is this document's text **excluding the whole of this row's own cells**, because those cells are required to name the patterns and are therefore a declaration of the domain, not an instance of it." | CLOSED |

The remaining `MB-A`…`MB-G` singles (ledger §5, L156–162), also covered by §1.1-16's "the `MB-A`…`MB-H` residuals … are closed", all verify closed in the frozen spec: `MB-A` V-9's digit-token claim deleted (L1205 "makes **no** claim about how many code names happen to contain a digit"); `MB-B` row 19 names `P22` (L1125) and row 20 names `P23` (L1126) with `P23`'s self-exclusion at L407; `MB-D` the absolute team-identifier claim is replaced by the minimization rule + structural residual (L902–915); `MB-E` `S8` is defined byte-operationally from retained bytes (L576–584) and the forbidden phrase appears only inside the statement that it is not used (L666); `MB-F` §12.3 now names `P25` (L884–885); `MB-G` `grep -c 'digest in \`S10\`'` → `0`, all of `S1`–`S4` now say "digest recorded in `S11`". `MB-C` is a defect of the **frozen revision-3 ledger**, not of the spec, and is corrected only in the normalization ledger §4.3 (the frozen ledger is not edited).

`META-1` and `META-2` are normalization-turn **meta-findings about the frozen revision-3 closeout**, not spec defects (ledger §4.1/§4.2, §5 L164–165):

- **`META-1` = NOT A DEFECT.** The frozen closeout's sentence "seven distinct material defects plus one composite" equals its own eight canonical rows (`MB-A`…`MB-H`). Verified as a self-consistency observation in the ledger, not against spec bytes; the frozen spec contains no `MB-A`…`MB-G` count, so no spec byte is affected. No correction required.
- **`META-2` = CONFIRMED defect (closeout-scoped).** The frozen closeout's `MB-1`…`MB-13` closure summary prose said "six / seven" while its own table reads **10 `CLOSED` / 3 `NOT fully closed`**; corrected forward in the normalization ledger §4.2. Against the **frozen spec bytes** this has no counterpart: the spec nowhere restates an `MB-1`…`MB-13` closure tally (its §1.1 rows 3–15 carry per-defect dispositions only, and `MB-12` — the "authority provenance / split adjudication" register item — is not named by id in the spec at all, its defect being covered by §1.1 row 2). Recorded as ledger-scoped, `NOT_OBSERVED` inside the spec.

## 9. Strong normative prose assertions (item 4) — spot results

Rather than only listing operators, each load-bearing universal was tested against tables/other sections; the ones that survived are in BLOCKER 1 or §6, and these held:

- L96–97 ("the sentence *'the exact signed bundle is retained'* is **false** and must never be written") — consistent with §2.1 (Requirements/CMS blobs elided) and §8.7.
- L109 DR-3 ("Generation B **must not** execute before the required Tier-1 machine enforcement exists and verifies") — consistent with §14.2 L1088 and `P22`/`P23` (modulo §6.4's row-21 scope note).
- L136–141 "No conflict with higher authority" + C²/plan blob ids — the four immutable authorities of §1 hash exactly to their declared blobs, so the identity premise of the claim holds.
- L166 "Every node names at least one consumer in its own `TABLE-NODES` row" — holds for all 12 rows (S13's consumers are "the tracked run ledger and later audits (by path)"); re-derived by the named `V-12`.
- L338–350 "Every equal-rank pair must therefore appear here with a basis" / "S0 is alone at rank 0, and ranks 2 through 9 each hold exactly one node" — holds: rank-1 pairs are exactly the three `TABLE-NONEDGES` rows; the named `V-6` enumerates and compares cardinalities.
- L600–614 "The payload-to-`S8` … transformation is OPTIONAL / EXTRA evidence" — consistent everywhere: no `TABLE-TIER1-GATE` row names it (rows 1–21 inspected), no predicate/failure code depends on it, `P8` says so explicitly (L390), §11 (L839) classifies it as optional.
- L1038–1039 / L1041–1042 / L1043 failure-code conditions vs §13.1 rows — consistent.
- L1190–1193 "drawn **only** from the four §5.1 labels, with the single declared exception that `V-21`'s class is `MACHINE_AVAILABLE_NOW`" — holds: 19 rows are `DOCUMENT_CHECK`, `V-16` is `MACHINE_REQUIRES_TIER1`, `V-21` is `MACHINE_AVAILABLE_NOW`; §5.1 L364 declares exactly four labels and L1101–1103 scopes §14.2's `NO`/`PARTIAL` column out of the label system.
- L1226–1227 "every count-bearing row (`V-1`, `V-2`, `V-3`, `V-4`, `V-6`, `V-8`, `V-11`, `V-13`, `V-14`, `V-15`) re-counts the table it names" — all ten inspected; exactly the set of §3.3 `Checked by` values.

Executed instruments and `MEASURED` spot-checks that held: `V-21` (all four §1 authority blobs match `git hash-object`; the §7.2 authority path resolves); §12.2's renderer claim (`scripts/stage-b-render-entitlements.py` L15–17,24 consumes exactly the eight `roots` keys + `tool_dependency_roots` + `python_dependency_roots` and the effective output root); §9.7 (`render()` L20 returns exactly the three permitted keys); §12.4's secret-scan claim (both scanners match credential shapes only, no email/personal-name pattern); §14.2/§14.3 line citations (`verify-stage-b-sandbox.py:453` = `V3_CERTIFICATION_WALK_NOT_YET_WIRED`; `stage-b-build-app.sh:11` re-runs discovery inline; `stage-b-build-app.sh:23` = `echo "$APP"`; `stage-b-signed-controller.py:544` = `add_argument("--app", required=True)`; `ENTITLEMENT_ALLOWLIST_VIOLATION`, `O_EXCL`, `GENERATION_IDENTITY_COLLISION` match no implementation file); §14.4's `derive_target_safety_state(*, artifact, receipt_intent_label, run_config_digest, receipt_schema_version, now)` takes no inventory parameter.

## 10. Unresolved / `NOT_OBSERVED`

1. **§8.3/§8.4/§8.5 preserved-fixture measurements are `NOT_OBSERVED` in this worktree.** `ls -ld .stage-b-build/StageBSandboxRunner.app` → "No such file or directory"; `git ls-files .stage-b-build` → empty. The numbers 259,392 / 514 / 2,200 / 52 / 892 / 811 / 481 / 264,342 / 265,101, the superblob offsets, `nCodeSlots=16`, `nSpecialSlots=7`, the CodeDirectory digest `7620baf7…`, the B1 constant `c6e5d058…`, and "3 regular files, 4 directories, 0 symlinks" are therefore unverifiable here. Internally they are mutually consistent (all cross-sums recompute exactly, §4/§9 of this memo), but I do not assert them as `MEASURED`.
2. **Effective model/reasoning**: `NOT_OBSERVED` (§0).
3. **§12.4 `P5a` consumption of the CodeDirectory identity** (§6.6): `NOT_OBSERVED` whether `P5a` "consumes" it; `P5a`'s own text does not mention it.
4. **`MB-C`** is a frozen-ledger defect; I verified its correction only in the normalization ledger §4.3, not by re-running that ledger's battery.
5. **`META-1`/`META-2`** are closeout/ledger-scoped; no frozen-spec byte carries them (§8).

## 11. Verdict

**FV3_BLOCKED** — one material blocker: §1.1 row 16's enumeration "every section this revision changed is §1.1, §3.1, … §17" (L64) is false against the frozen revision-3→revision-4 diff: it omits §1, §2.2, §3.2 and §4.1 (all genuinely changed, three of them in the very normalization commit that wrote the row) and includes §4.2 and §8.7, whose section blocks are byte-identical between revision 3 and revision 4.

- Blocker class: **FALSE_CLAIM**.
- Everything else in scope is clean: all twelve §3.3 declared counts recompute exactly; all rev-2→rev-4 deltas (33−11+7=29 codes; 38→28 edges; 7→3 non-edges; 14→12 nodes) recompute exactly; every internal `§` reference resolves; every `TABLE-*`, `P*`, `V-*`, `I-*`, `S*`, `N*` and failure-code token resolves to a definition (with `S5`/`S6`/`V-24` correctly historical); the predicate↔code bijection and predicate→gate coverage hold; the `MB-A`…`MB-H` closures and the `3dd8e16`/`b305655` historical correction are CONFIRMED; no count mismatch exists.

## 12. Declarations

```
SPEC_MODIFIED=NO
REMEDIATION_PERFORMED=NO
```

Spec blob re-verified **unchanged** after the review turn: `git hash-object docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` → `dc5c2a33dec4766c20cdade384066cb6f838a4ba`.

## 13. Commands run (index)

`pwd`; `git rev-parse HEAD`; `git rev-parse --abbrev-ref HEAD`; `git rev-parse --show-toplevel`; `git rev-parse <base>:$SP`; `git hash-object $SP`; `shasum -a 256 $SP`; `wc -l < $SP`; `sed`/`awk`/`grep -c` row counts over §3.1/§4.1/§4.2/§4.4/§4.5/§5.1/§5.2/§13.1/§14.2/§15/§17; `git cat-file -p <rev-2 blob>` + set diffs for `TABLE-CODES`/`TABLE-EDGES`/`TABLE-NONEDGES`/node rows; `git log --all --oneline --follow -- $SP`; per-commit `git rev-parse <c>:$SP`; `git log --all --find-object=dc5c2a33…`; `git diff -U0 7778b5cf… -- $SP` + Python section-attribution of all 67 hunks; per-consecutive-commit section maps; Python block-equality for §4.2/§8.7; `grep -oE '§[0-9]+(\.[0-9]+)?'` + heading resolution; Python identifier definition/use resolution; `grep -n '→'`; `grep -c 'Indexed invariants'`; `grep -c 'digest in \`S10\`'`; `grep 'MB-[0-9]+'`; `grep -oE 'P-MB-[0-9]+'`; `git hash-object` on the four §1 authorities; `git cat-file -e <HEAD>:<§7.2 path>`; `ls -ld .stage-b-build/StageBSandboxRunner.app`; `git ls-files .stage-b-build`; reads of the normalization ledger and three closeouts; reads of the renderer/build/controller/verifier/target-safety scripts; `env | grep -i '^DSH'`; `git status --porcelain`.
