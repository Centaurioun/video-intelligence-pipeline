# Run ledger — Gate-0 Recovery Evidence-DAG final spec certification

**Run:** `run-20260920-gate0-recovery-evidence-dag-spec-final-certification`
**Turn type:** CERTIFICATION-ONLY. No remediation, no implementation, no build/sign, no live probe,
no provider/network activity, no plan writing.
**Owner:** main agent (deepseek-flash / reasoning `high`).

---

## 1. Subject and frozen identity (independently re-derived this turn)

```
REPOSITORY          https://github.com/Centaurioun/video-intelligence-pipeline
WORKTREE            /Users/yusuf/Repos/video-intelligence-pipeline-gate0
BRANCH              controller/gate0/portfolio-v1
SPEC_PATH           docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md

ACTUAL_FINAL_SPEC_COMMIT   b3056550666bb683fb9715d691e2f05c75dc8d49
SPEC_BLOB                  dc5c2a33dec4766c20cdade384066cb6f838a4ba   MATCH
SPEC_SHA256                d8460062c6e582057c41d4e4e52a28bdd5e33c677884fa6474f573a9f90a8c55  MATCH
SPEC_LINES                 1328                                   MATCH
BLOB_SIZE                  127625 bytes
CANONICAL_MAIN             e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b  (local == origin/main, unchanged)
SPEC_MODIFIED              NO  (working-tree blob == commit blob == git hash-object, byte-identical)
```

Evidence commands (all four agree):

```
git rev-parse b305655...:<spec>      -> dc5c2a33dec4766c20cdade384066cb6f838a4ba
git hash-object <spec>               -> dc5c2a33dec4766c20cdade384066cb6f838a4ba
shasum -a 256 <spec>                 -> d8460062c6e582057c41d4e4e52a28bdd5e33c677884fa6474f573a9f90a8c55
wc -l < <spec>                       -> 1328
```

`b305655` is **not** an ancestor of `main` (controller branch, as expected). `main` is unmodified.

### 1.1 Historical record correction — CONFIRMED

The claim under test was that `3dd8e16ef860be3241f373f01696bae08188876c` is a **PRE-FINAL candidate**,
not the actual final spec subject, and that `b305655…` is the actual final spec subject **because the
final spec blob `dc5c2a33…` first exists there**.

Spec-file blob at every commit that ever touched it (oldest first):

| Commit | Spec blob |
|---|---|
| `a90ab35d` rev 1 | `33278b3b60f2a918cf8143a41503a16d08d0e675` |
| `01d47944` rev 2 | `1c0bc3e95ceee06935f35fae407ea01389ca9550` |
| `6b4ee264` rev 3 | `7778b5cf57653e9eee1ec102031096c5d9446400` |
| `95547c7c` rev 4 c1 | `155c981e849fd09525917e09b3e0c0592408923b` |
| `2d216857` rev 4 c2 | `5eef39e8526d7b3b08cae969d5a843ae1a1fc785` |
| `1b76bf7f` rev 4 c3 | `ee8ebebb7ab4ef2dd6fae739a846b5623efb0eff` |
| `d71097eb` rev 4 c4 | `86786e47715d0fef32336c029a99e22a4d1ea8c6` |
| `3dd8e16e` **pre-final** | `4509325f8b56216c0ce8b986833a87019e8c7399` |
| `b3056550` **final** | `dc5c2a33dec4766c20cdade384066cb6f838a4ba` |

```
git log --all --find-object=dc5c2a33dec4766c20cdade384066cb6f838a4ba --format=%H
  -> b3056550666bb683fb9715d691e2f05c75dc8d49      (exactly one commit, ever)
```

**Result: CONFIRMED.** `3dd8e16e` carries blob `4509325f…`, a different blob. `dc5c2a33…` exists in
exactly one commit in the entire object graph: `b305655…`. The correction is factually correct.

### 1.2 The two spec edits introduced at b305655

`git diff 3dd8e16e b305655 -- <spec>` = **2 insertions, 2 deletions**, in two hunks:

- **Edit 1 — §1.1 row 16 (now line 64).** The revision-4 disposition cell was rewritten. The pre-final
  text listed the sections in which the `MB-A`…`MB-H` residuals are closed. The final text replaces that
  with a **universal change-accounting claim**: "…and every section this revision changed is §1.1, §3.1,
  §3.3, §4.2, §4.3, §4.4, §4.5, §5.1, §5.2, §6, §8.3, §8.4, §8.6, §8.7, §9.3, §11, §12.2, §12.3, §12.4,
  §12.5, §12.6, §13.1, §14.2, §14.3, §15, §16, §17".
- **Edit 2 — §14.3 (now line 1150).** The design-ruling authority path's recording convention was
  rewritten to say the path *did not* exist at the revision-3 base `d6a3b10…`, *does* exist at the
  revision-4 base `7a1f75d9…`, and exists unchanged at the frozen candidate; its blob is recorded in the
  ledger and its introducing commit "recorded forward only in this run's closeout".

---

## 2. Lanes

All four lanes spawned in one wave from the **same** frozen base `b305655…`, each in its own git
worktree at that base, `REVIEW_ONLY`, declared `deepseek-flash` / reasoning `high` (the session default
model policy, read from `~/.dsh/settings.yaml` → `agent-default-model`).

| Lane | Scope | Branch / worktree | Verdict | Memo commit | Disposition |
|---|---|---|---|---|---|
| FV1 | graph / predicates / gate closure | `agent/<run>/FV1-graph-predicates-gate-closure` | `FV1_BLOCKED` | `b8dd6af8` | **ACCEPTED** — `FV1-B1` = `MB-C1`; all nine assigned graph/predicate/gate surfaces PASS |
| FV2 | S8 / S9 seal / privacy / artifact homes | `agent/<run>/FV2-s8-s9-seal-privacy-artifact-homes` | `FV2_BLOCKED` | `f8cc2902` | **ACCEPTED** — `FV2-B1` (`P20`/§9.5 unsatisfiable); 8 of 11 assigned questions PASS |
| FV3 | record honesty / counts / references / prose | `agent/<run>/FV3-record-honesty-counts-references` | `FV3_BLOCKED` | `a565ce3c` | **ACCEPTED** — `FV3-B1` = `MB-C1`; everything else clean |
| FV4 | complete adversarial requirements review | `agent/<run>/FV4-complete-adversarial-requirements` | `FV4_BLOCKED` | `4f95571d` | **ACCEPTED** — `FV4-B1` = `MB-C1` (blocker, accepted); `FV4-B2` adjudicated **NON-BLOCKING** (see §5) |

**Model policy compliance (parent-verified from DSH runtime metadata).** For all four lanes,
`~/.dsh/storages/session_projcache/sessions/<lane-session-id>.json` →
`record.rows.modelSelection.val.lastUsed` = `{'provider': 'deepseek-official', 'model':
'deepseek-flash', 'reasoningEffort': 'high'}`. This matches the declared intent and the
certification/adversarial requirement of `AGENTS.md` §21. No lane self-escalated and none ran `max`.

**Isolation and write-scope compliance (parent-verified).** Every lane's branch head equals its declared
`HEAD_SHA`; `git diff --name-only b305655 <lane-branch>` is exactly one path per lane — that lane's memo;
the spec blob at every lane head is `dc5c2a33…` (unchanged); no lane committed, checked out, reset,
merged, rebased, or pushed anything else. All four memos are preserved byte-identically under
`docs/agent-runs/<run>/lanes/` (blob ids verified equal to the lane-branch blobs).

---

## 3. Parent-independent static verification battery

Script: `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-final-certification/parent-battery.py`
(written from scratch this turn; read-only; run against the frozen working-tree blob).

Verified mechanically (all PASS unless noted):

- identity: blob / sha256 / lines / strict UTF-8 decode.
- §3.3 declared echoes vs re-count: nodes 12, conditional nodes 0, stages 9, sub-stages 5, rank groups 10,
  dependency edges 28, non-edges 3, predicates 29, failure codes 29, verification checks 21, gate rows 21,
  load-bearing tables 8 — **all re-derive exactly**.
- rank model: rank map `0:S0 · 1:S1,S3,S4 · 2:S2 · 3:S7 · 4:S9 · 5:S8 · 6:S11 · 7:S12 · 8:S10 · 9:S13`;
  ten contiguous rank values; every edge strictly decreasing; no self-edge; no duplicate ordered pair;
  every edge rank cell agrees with the rank map; no edge endpoint absent from the rank map.
- non-edge closure: mechanically enumerated equal-rank pairs = 3 = `TABLE-NONEDGES` row count, with exact
  set equality both ways.
- `TABLE-PREDICATES` ↔ `TABLE-CODES` bijection: 29 ↔ 29; every predicate names exactly one code defined in
  §13.1; every code named by exactly one predicate; zero orphans; zero many-to-one.
- gate model non-recursiveness: all 29 predicates named by ≥1 `TABLE-TIER1-GATE` row; row 19 names `P22`;
  row 20 names `P23`; row 21 names no predicate; `P22`/`P23` absent from the capability rows 1–18; `P23`'s
  domain fully guarded; `P22`'s domain is exactly the rows 1–18 predicate union; rows 1–21 contiguous.
- §15: `V-1`…`V-21` contiguous; the ten declared count-bearing rows exist.
- references: zero dangling own-document `§` references; every `TABLE-*` referenced exists in the §17
  directory (8 rows); every `P<n>` referenced defined; `I-1`…`I-12` all defined in §6; every `S<n>`
  referenced defined in §3.1 (excluding the declared-removed `S5`/`S6`); no orphan failure-code token.
- `→`: occurs on exactly one line — line 274, which is §4.3's own *prohibition* of the token. No normative
  use.
- placeholders: none. Privacy: no absolute local user path, no `~` home path in the blob.
- §16.2 closure-domain membership: the revision-2 closeout enumerates `MB-1`…`MB-13` (13 literal members);
  the final-review closeout enumerates `P-MB-1`…`P-MB-18` (18 literal members). Both domains resolve.

Additional parent probes (all PASS):

- **§13.1 revision-delta arithmetic verified exactly.** Revision-2 `TABLE-CODES` (§12.1, `01d47944`) has
  exactly **33** code rows. Set difference rev-2 → subject: **added = 7** (`AUTHORITY_ECHO_MISMATCH`,
  `AUTHORITY_CONSUMPTION_NOT_RECORDED`, `ENVELOPE_REFERENCE_NOT_ACCEPTED`, `GATE_COVERAGE_INCOMPLETE`,
  `RAW_DISCOVERY_RETAINED`, `S8_NOT_RETAINED_EXACTLY`, `SEAL_IDENTITY_HOME_INCOMPLETE`) and
  **removed = 11** (the ten `OWNER_RULING_*` codes plus `SUPERSESSION_DELTA_INVALID`). 33 − 11 + 7 = 29 =
  subject `TABLE-CODES` rows. The spec's "seven new / eleven removed / thirty-three minus eleven plus
  seven" claim is **true**, and its "Removed in this revision" list matches the computed removed set
  one-for-one.
- **§13.1's "already removed" grouping verified.** `TARGET_SAFETY_NOT_VALIDATED`,
  `OWNER_RULING_NOT_PRIOR` and `OWNER_RULING_SCOPE_MISMATCH` are not rows of revision 2's code table —
  they appear in revision 2 only as removal prose — so the spec's claim that they were already removed
  (and are therefore outside the 33 → 29 arithmetic) is honest.
- **§17's OD-1(b) removal counts verified.** Edges: rev-2 **38** → rev-3 **28** → subject **28**. Non-edges:
  rev-2 **7** → rev-3 **3** → subject **3**. So "ten dependency edges and four declared non-edges" is
  exactly the revision-2 → final delta (38−28 = 10, 7−3 = 4). *(Note: the removals were actually performed
  by revision 3, not revision 4; the sentence is true under the cumulative revision-2 comparison the
  document also uses in §13.1. Recorded as an ambiguity, not a blocker.)*
- **`V-18`'s field-scope instrument is satisfiable.** `od_1_reading`, `baseline_policy`,
  `supersession_permitted`, `generation_applicability` and `STANDING` occur only in: §1.1's historical
  revision-2 defect rows, §2.2's ruling-text prose, §10.2/§12.4's property-proof prose, and `V-18`'s own
  cells. **No declared field of §7.2/§7.3/§7.4/§12 or any schema is named or typed with any of them**, so
  `V-18`'s expected "zero bound occurrences" is producible.
- **§9.4 verified.** All four reference classes are declared and all four arms (a)–(d) are stated, so
  `V-17`'s "present" result is producible.

### 3.0 Edit-2 (§14.3) — CLEAR

Independently re-derived against git:

```
git cat-file -e d6a3b10:<ruling path>      -> ABSENT   (path exists on disk, not in d6a3b10)
git cat-file -e 7a1f75d9:<ruling path>     -> PRESENT
git log --diff-filter=A -- <ruling path>   -> 6b4ee264  (revision 3's turn)
blob at 6b4ee264 / 7a1f75d9 / b305655      -> 8259d48aac1bac40878a5288fc70e95f353431ac (identical)
```

and the §1 authority-table row (T-2's fix) reads "introduced by **revision 3's** turn and byte-unchanged by
revision 4", which matches. **Edit 2 introduces no material defect.**

### 3.1 MATERIAL BLOCKER `MB-C1` — edit 1's §1.1 row-16 changed-section list is false

**Class: FALSE_CLAIM (record-asserts-completeness-it-lacks; RC-D / `MC-4`–`MC-5` class).**

§1.1 row 16 (spec line 64) asserts a **universal** fact about the document: *"every section this revision
changed is §1.1, §3.1, §3.3, §4.2, §4.3, §4.4, §4.5, §5.1, §5.2, §6, §8.3, §8.4, §8.6, §8.7, §9.3, §11,
§12.2, §12.3, §12.4, §12.5, §12.6, §13.1, §14.2, §14.3, §15, §16, §17"*.

Revision 4 = `6b4ee264` (last revision-3 commit) → `b305655`. Comparing each section's own body
(heading → next heading) between those two revisions:

```
ACTUAL rev-4 changed sections : 1, 1.1, 2.2, 3.1, 3.2, 3.3, 4.1, 4.3, 4.4, 4.5, 5.1, 5.2, 6,
                                8.3, 8.4, 8.6, 9.3, 11, 12.2, 12.3, 12.4, 12.5, 12.6, 13.1,
                                14.2, 14.3, 15, 16, 17
changed but NOT declared       : §1, §2.2, §3.2, §4.1
declared but NOT changed       : §4.2, §8.7
```

Byte proof for the four disputed sections (sha256 of the section body):

| Section | rev-3 `6b4ee264` | subject `b305655` | Result |
|---|---|---|---|
| §4.2 | `efd56fef45c9` | `efd56fef45c9` | **identical** (declared as changed; it is not) |
| §8.7 | `3bb7142ec64d` | `3bb7142ec64d` | **identical** (declared as changed; it is not) |
| §1 | `4ffbacd0414d` | `cfa8035844da` | **differs** (changed; not declared) |
| §2.2 | `5f43ed15ff55` | `dd95405da5b4` | **differs** (changed; not declared) |
| §3.2 | `0e96b9a99f9f` | `033531e87ec4` | **differs** (changed; not declared) |
| §4.1 | `9a19120e7042` | `5d85dff94be5` | **differs** (changed; not declared) |

§4.2 and §8.7 are also unchanged in the normalization commit `95547c7c` itself, so they did not change at
any point in revision 4. The four omitted sections did change inside revision 4 — §2.2, §3.2 and §4.1 in
`95547c7c` itself, §1 in a later revision-4 commit.

The list matches **no** plausible base: tested against rev 1, rev 2, rev 3, each revision-4 commit, and the
pre-final `3dd8e16`. Against the natural base (rev 3) it is wrong in both directions; against every other
base it is wrong by a wider margin.

**Why this is material rather than cosmetic.** This is not a stray sentence: it is a *derived completeness
claim about the document's own change history*, stated in the row (§1.1 row 16) that exists precisely to
record the revision-4 normalization, and it is stated with "every". The specification's own §3.3 rule —
"a value that can be derived from a normative table must not be restated in prose unless a named mechanical
check re-derives it from that table" — is violated by this very cell: the changed-section set is derivable
from git, is restated in prose, names no re-deriving check, and is **wrong**. §16 names this exact defect
class `RC-D`, "a record asserts completeness it lacks", with historical members `MC-4`/`MC-5`. By the
repository's own precedent in this very spec line, false change-accounting claims in §1.1 and §14.3
(`T-1`, `T-2`) were each treated as material blockers that forced a `BLOCKED` verdict and a new freeze.
The claim was **introduced by edit 1 at the certification subject commit itself**, which is exactly the
surface FV4 was asked to clear.

**Consistency check performed:** no second statement of this list exists in the blob (single occurrence),
so there is no stale-echo duplicate — the defect is the false universal itself, not a pair of disagreeing
echoes.

### 3.2 This blocker is a regression of the very defect `MB-H` closed

The revision-3 → revision-4 normalization's canonical residual set is `MB-A`…`MB-H` (+`META-1`/`META-2`),
defined in `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-normalization/ledger.md` §5.
The parent independently verified **all eight closed** in the frozen blob:

| Residual | Defect | Verified closed in `dc5c2a33` |
|---|---|---|
| `MB-A` | `V-9` asserted a digit-bearing code-token count | `V-9` now counts rows and tokens and explicitly "makes **no** claim about how many code names happen to contain a digit" |
| `MB-B` | `P22` unnamed by any gate row; `P23` domain self-referential; prose misattributed the clause | row 19 names `P22`, row 20 names `P23` with self-exclusion; prose correctly ascribes the coverage clause to `P23` |
| `MB-C` | frozen ledger recorded false `PASS` rows | ledger-scoped, not a spec property |
| `MB-D` | §12.4 carried a live absolute team-identifier claim | §12.4 now states minimization + structural residual once and forbids the absolute claim |
| `MB-E` | §8.4 defined `S8` as derived from the retained payload | §8.4 now states `S8` **is** the exact bytes captured at `N5`, whose identity is a property of the retained bytes, not of any regeneration |
| `MB-F` | §12.3 named `P24` for the raw-discovery prohibition | §12.3 now names `P25` |
| `MB-G` | §3.1 digest-home cells said "digest in `S10`" | §3.1 now says "digest recorded in `S11`", matching `TABLE-EDGES` and `N6c` |
| `MB-H` composite | eight sub-items (`MB-H.1`…`MB-H.8`) | all eight verified: `V-4` now owns the edge count; the invariant-count echo row is deleted; the added-code list is exact (7); §17 no longer restates the code delta; the forbidden `→` survives only in §4.3's prohibition; §1.1's headers now disclaim revision-2 numbering; `V-18` is satisfiable; `V-20` no longer says "three standard" |

**`MB-H.6` is the load-bearing precedent.** Its defect was: *"§1.1's change-log cross-references point at
section numbers that do not exist in revision 3"* — i.e. a **false change-log claim in §1.1**. The
normalization closed it. **Edit 1 at `b305655` then introduced a new, broader false change-log claim into
the same §1.1 row** — a universal, exhaustive statement about which sections revision 4 changed that is
wrong in both directions. Edit 1 therefore **re-opens the `MB-H` defect class inside the section `MB-H.6`
was about**, at the certification subject commit itself. This is what makes `MB-C1` material rather than
cosmetic.

---

## 4. Requirement-family verification (parent, independent)

| Family | Members | Parent result | Key evidence |
|---|---|---|---|
| `MB-A`…`MB-H` | 8 | **all closed** | see §3.2 table; each re-derived from `dc5c2a33` |
| `MB-1`…`MB-13` | 13 | **all closed** | `MB-1`→§12.4/§12.5/§12.6 honest minimization; `MB-2`→§3.3 echoes + `V-8` literal removed; `MB-3`→`generation_applicability` absent as a field; `MB-4`→`P1` verifier-derived; `MB-5`→`S10` post-seal identity home (`P5b`); `MB-6`→payload-to-`S8` optional; `MB-7`→§12.4 structural proof; `MB-8`→"`LC_CODE_SIGNATURE` region ends at EOF; zero padding follows the superblob" (L543–546); `MB-9`→"`(type, offset)`… No index entry carries a length" (L552); `MB-10`→no repo-wide statistic restated (only the artifact-specific 13,216 B padding figure at L546); `MB-11`→§16.2 two finite literal closure domains; `MB-12`→durable design ruling record exists at the §7.2 path (blob `8259d48a`, introduced `6b4ee264`); `MB-13`→§12.6 truthful scope + `HISTORICAL_AUDIT_PRIVACY_RESIDUAL` |
| `P-MB-1`…`P-MB-18` | 18 | **all satisfied** | ordinal model replaced by ranks + `TABLE-NONEDGES`; `S5`/`S6` and the whole owner-ruling/supersession/resolver machinery removed (all remaining mentions historical); `→` forbidden and unused; `S7` commit home via §9.4 `COMMIT_OBJECT_REFERENCE`/arm (c); `V-4`/`V-5` bound to `TABLE-EDGES`; `P9` binding restored via the A′ seal (`S9` = commit `B` is the one lawful measurement subject, `S10` the post-seal identity home); `P25` covers the tracked run ledger with no exemption; `MB-16` designated-requirement tension resolved explicitly at the code-signing layer (L939–944); the six residual fields (`decision_time`, `baseline_value`, `supersedes`, `superseded_by`, `owner_visible_delta`, `generation_applicability`) all absent as fields; `V-12`/`V-14`–`V-16` re-classed honestly |
| `R-1`…`R-6` | 6 | **all closed** | `R-1` §3.1 now types the three bindings correctly (rows 8/10/19 agree); `R-2` §13.1's 7 added codes verified exactly, `EVIDENCE_REFERENCE_UNRESOLVED` correctly excluded; `R-3` §14.2 four row kinds, row 21 outside `P22`; `R-4` zero absolute local-user paths in the blob; `R-5` header `REVISION 4` + §1.1 row 16; `R-6` §12.6 scope stated exactly once |
| `S-1` | 1 | **closed** | §3.1 distinguishes the single `S11` recording home from the three relations that merely *name* `S2`'s digest |
| `T-1`, `T-2` | 2 | **closed and TRUE against git** | §14.3's base claims verified (`d6a3b10` absent → `7a1f75d9` present); §1's authority row says "revision 3's turn / byte-unchanged by revision 4" |
| `U-1`…`U-19` | 19 | not in this turn's required set | left `NOT_OBSERVED` by design |

**New architectural blocker search: none found** beyond `MB-C1`. No predicate is its own gate; every node
has a home; every failure code is produced by exactly one predicate and reachable; the rank model is
strictly decreasing and consistent with every edge row; no self-referential hash fixed point remains.
Edit 2 is clear; edit 1 is the sole defect.

---

## 5. Disposition

**`GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_NOT_CERTIFIED`.**

| Gate | Result |
|---|---|
| FV1_VERDICT | `FV1_BLOCKED` |
| FV2_VERDICT | `FV2_BLOCKED` |
| FV3_VERDICT | `FV3_BLOCKED` |
| FV4_VERDICT | `FV4_BLOCKED` |
| PARENT_INDEPENDENT_CHECK | **FAIL** (65 PASS / 2 FAIL, both facets of `MB-C1`) |

### 5.1 Accepted material blockers

**`MB-C1` — FALSE_CLAIM: §1.1 row 16's changed-section list is false.**
Independently found by the parent *before* any lane reported, and independently confirmed by **three**
lanes (FV1 as `FV1-B1`, FV3 as its sole blocker, FV4 as `FV4-B1`). Evidence in §3.1. **No majority vote is
being taken**: the finding is a reproducible mechanical fact (4 omitted sections, 2 spuriously included,
matching no plausible base), and it is a regression of the `MB-H.6` defect class in the same section.
Introduced by **edit 1 of the certification subject commit itself**, and unreviewed by any prior lane.

**`FV2-B1` — UNSATISFIABLE_PREDICATE: `P20`/§9.5 cannot be satisfied by an honest generation.**
The parent independently re-verified every textual fact FV2 relies on: §9.5 (L719–727) requires *every*
digest recorded in `S8`/`S9`/`S11`/`S12`/`S10` to resolve to a retained home by §9.4 arms (a)/(b)/(c);
§8.2 (L518–520) and `P12` (L394) **mandate** recording the elided `Requirements` (−2) and `CMS-Signature`
digests in `S9`'s `identity.json`; §8.7 (L654–655, L664) and §12.5 (L964–966) declare those pre-images
permanently unretained; §9.5's exemption enumeration names only `COMMIT_OBJECT_REFERENCE` values and the
design record, **never** `RETAINED_SEAL_TIME_MEASUREMENT_ONLY` values. §9.4's arms are concrete — (a) a
path present in `S13`'s tree, (b) a path that existed at `S7`, (c) a commit object — and the elided
pre-images match none. Second instance, same instrument: §10.4 (L808–812) requires later generations to
record "the digest of the consuming generation's `S10`".

*Adjudication note (parent).* This is a **carried** item, not one introduced by the `b305655` edits: §9.5
is byte-identical to revision 3, and a prior normalization wave found it and rated it **NON-BLOCKING** as a
"reconcilable scoping gap … needs one scoping sentence, not a redesign". The counter-reading is that the
spec's own §12.5 calls these "**retained** seal-time measurements", so `P20` could be read as satisfied by
the durable recording home. The parent nonetheless classifies it **material**, because the literal
instrument (§9.4's arms, none of which the elided digests satisfy, combined with §9.5's explicit and
incomplete exemption list) cannot produce `PASS`, and `EVIDENCE_NOT_RETAINED` firing at `N7` on every
honest generation makes `TABLE-TIER1-GATE` row 16 — and therefore `P22` — permanently unverifiable, which
§15's own rule ("a row whose method cannot produce its expected result is not admissible") forbids. The
repair is one scoping sentence plus re-derived wording; the parent does **not** assert that the
architecture must change.

### 5.2 Rejected / downgraded lane findings

**`FV4-B2` — `DANGLING_REFERENCE`: four mis-targeted citations → NON-BLOCKING.** The parent verified the
phenomenon: §2.2 (`DR-6`, L112) cites "(§4.2)" while the `STANDING`/`GENERATION_SCOPED_ONLY` substance is
in §12.4/§7.4; §1.1 rows 10 and 11 (L58–59) cite "(§8.2)" while the superblob-EOF/padding and
index-format measurements are in §8.3 (L542–552); §2.2 (L134) cites "design record §6.3" while the design
record's §6 has no subsections. However, the specification **explicitly declares inline section numbers to
be non-authoritative navigation**: §1.1 row 16 states section numbers "remain beside them as navigational
prose, which is permitted because they are not authority", and §17's directory labels its section column
"(navigational)". `P19`/`V-17` reference closure is scoped to the four declared reference *classes*, not to
section numbers, so no normative claim depends on these pointers. FV3 independently reached the same
conclusion. Recorded as a required cleanup item, not a certification blocker.

**Other lane non-blocking comments** (FV1 C-1…C-6; FV2 §14.2 row 21 "from `B`'s tree alone" vs §8.4 L586,
`P7` citing §10.3 while the constant is normative in §10.2; FV3's mis-targeted §7.3/§4.2 pointers and the
three prose counts without a count-bearing instrument; FV4's "forward only" over-claim) are recorded in the
respective memos and are **not** blockers.

### 5.3 Final gate values

```
MB_A_TO_H              = CLOSED (8/8, parent- and FV4-verified)
MB1_TO_MB13            = CLOSED (13/13)
P_MB1_TO18             = SATISFIED (18/18, incl. the ARCHITECTURAL_DEFECT P-MB-14)
R1_TO_R6               = CLOSED (6/6)
S1_T1_T2               = CLOSED (3/3, and T-1/T-2 independently TRUE against git)
MATERIAL_BLOCKERS      = 2  (MB-C1 FALSE_CLAIM; FV2-B1 UNSATISFIABLE_PREDICATE)
NEW_ARCHITECTURAL_BLOCKERS = NO  (no new architecture defect; the graph, predicates,
                          codes, ranks and the P22/P23 non-recursive gate model were
                          re-derived sound by FV1 and independently by the parent)
SPEC_READY_FOR_WRITING_PLANS = NO
SPEC_MODIFIED          = NO   (blob dc5c2a33 / sha256 d8460062… / 1328 lines, before and after)
```

Per the governing instruction, one material blocker suffices; two are recorded. Planning is **not**
authorized and `writing-plans` was **not** invoked.

---

## 6. End-of-turn synchronization

See §7.

---

## 7. End sync record

| Item | Observed |
|---|---|
| Lane commits | `b8dd6af8` (FV1) `f8cc2902` (FV2) `a565ce3c` (FV3) `4f95571d` (FV4) |
| Memos preserved | 4, byte-identical to lane-branch blobs, under `docs/agent-runs/<run>/lanes/` |
| Workspace verifier | pre-push run: **3 pre-existing unrelated FAILs** (`local branch is not main`; `reference-pack source/map integrity check failed`; `prototype .env.local is absent or not ignored`) — identical to the prior turn's recorded set; **no new failure**; `high-confidence secret scan has no tracked-file matches` **PASS** |
| Canonical `main` | local == `origin/main` == `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`, **unchanged** |
| Spec subject | `b305655…` / `dc5c2a33…` — untouched by this turn |
