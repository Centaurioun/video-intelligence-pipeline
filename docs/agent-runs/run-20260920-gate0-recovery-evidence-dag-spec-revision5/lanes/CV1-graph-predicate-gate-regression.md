# CV1 — Graph / Predicate / Gate Regression Certification (REVIEW-ONLY)

Lane `CV1-graph-predicate-gate-regression` · Run `run-20260920-gate0-recovery-evidence-dag-spec-revision5`
Subject: `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` at SPEC_FREEZE_COMMIT
`4addd9c26fa98a7fbb544a44d541967c084a3b42`.

## 0. PREFLIGHT (verbatim)

```
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gate0-recovery-evidence-dag-spec-revision5/lanes/CV1-graph-predicate-gate-regression
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gate0-recovery-evidence-dag-spec-revision5/lanes/CV1-graph-predicate-gate-regression
branch=agent/run-20260920-gate0-recovery-evidence-dag-spec-revision5/CV1-graph-predicate-gate-regression
base_sha=4addd9c26fa98a7fbb544a44d541967c084a3b42
head_sha=4addd9c26fa98a7fbb544a44d541967c084a3b42
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision5/lanes/CV1-graph-predicate-gate-regression.md
```

`git rev-parse --show-toplevel` inside the lane worktree returned the worktree itself, i.e. the lane worktree
is a distinct repository root, not the primary checkout (`/Users/yusuf/Repos/video-intelligence-pipeline-gate0`).
`head_sha == base_sha` → no `BLOCKED`. `git merge-base --is-ancestor <base_sha> HEAD` → success.
All work below was performed with read-only git plumbing (`git show`, `git rev-parse`, `git hash-object`,
`diff`, `grep`, `python3` over stdin/stdout). No scratch file was written; the only file created is this memo.

## 0.1 MODEL POLICY

| Item | Value |
|---|---|
| Declared (spawn contract) | `deepseek-flash` / reasoning `high` |
| Observed configuration | `~/.dsh/settings.yaml` lines 11–14: `agent-default-model:` → `model: deepseek-flash`, `reasoningEffort: high` |
| Effective session model/reasoning from runtime metadata | **`NOT_OBSERVED`** — the DSH environment exposes only `DSH_WEB_URL`, `DSH_SHELL`, `DSH_SESSION_ID`, `DSH_HOME`; it carries no per-session model or reasoning-effort field. The config default is *configured*, not proof of the *effective* assignment. Recorded honestly rather than guessed. |

## 1. SUBJECT IDENTITY — all four values verified from this worktree

Commands and raw output:

```
$ git rev-parse HEAD
4addd9c26fa98a7fbb544a44d541967c084a3b42

$ git hash-object docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
c35416c9d6b67418a18cfd504d3307f998dabd74

$ shasum -a 256 docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
ac0867cbe4e7d02cff0fb9121b7e1c579a596c5c6e3ff79101178f84f38b6d92  docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md

$ wc -l < docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
    1395

$ git rev-parse HEAD:docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
c35416c9d6b67418a18cfd504d3307f998dabd74
```

| Expected | Observed | Verdict |
|---|---|---|
| SPEC_FREEZE_COMMIT `4addd9c2…` | `4addd9c26fa98a7fbb544a44d541967c084a3b42` | MATCH |
| SPEC_BLOB `c35416c9…` | `c35416c9d6b67418a18cfd504d3307f998dabd74` | MATCH |
| SPEC_SHA256 `ac0867cb…` | `ac0867cbe4e7d02cff0fb9121b7e1c579a596c5c6e3ff79101178f84f38b6d92` | MATCH |
| SPEC_LINES `1395` | `1395` | MATCH |

Revision-4 baseline in the same worktree, used for the byte-comparison claims:
`git rev-parse b3056550^{commit}` → `b3056550666bb683fb9715d691e2f05c75dc8d49`;
`git rev-parse b3056550:<spec>` → `dc5c2a33dec4766c20cdade384066cb6f838a4ba`; `git show b3056550:<spec> | wc -l` → `1328`.
Both correspond to the task's stated revision-4 identity.

**No `CV1_BLOCKED_IDENTITY`.** Proceeding.

## 2. REVISION-5 CHANGE SURFACE (mechanical, own hashes)

`diff <(git show b3056550:<spec>) <(git show HEAD:<spec>)` → **169 diff lines, 17 hunks**, rev5-side hunk
lines: `64, 178, 263, 265, 399, 404, 664, 708, 713–717, 722–775, 854, 856–869, 871–880, 1030–1035, 1083, 1105, 1189`.

Hunk-to-remedy mapping (independently read from the text, not from the parent summary):

| Remedy | Hunks | Substance |
|---|---|---|
| `MB-C1` | `64` | §1.1 row 16's universal changed-section list **deleted**; replaced by "this revision maintains **no** changed-section list at all: the exact file/section change history is Git history … deliberately **not** restated normatively here". Read in the frozen text and confirmed absent. |
| `FV2-B1` | `399, 404` | `P17` rewritten (design-record record, explicit non-selector clause); `P20` split into Mode A `RETAINED_OBJECT` / Mode B `RETAINED_SEAL_TIME_MEASUREMENT_ONLY`. |
| `FV2-B1` | `713–717` | §9.4 `COMMIT_OBJECT_REFERENCE` row + arm (c) extended to a commit's **tree-object** identity (`git cat-file -e <sha>^{tree}`). |
| `FV2-B1` | `722–775` | §9.5 rewritten: two mutually exclusive modes, closed exhaustive `MEASUREMENT_ONLY_DIGEST_KEYS` (two members), Git-object-identity paragraph, arm (d) exemption. |
| `FV2-B1` | `664` | §8.7 measurement-only class row: exactly the two recorded elided-member digests = entire membership of the set; `signingTime`/cert chain explicitly outside `P20`'s domain. |
| `FV2-B1` | `1030–1035` | §12.5 mirrored: only two of the unretained list have a retained digest form; raw discovery bytes / cert chain / human-readable identity retained neither as bytes nor in digest form. |
| `FV2-B1` | `1083, 1105` | §13.1 `AUTHORITY_CONSUMPTION_NOT_RECORDED` and `EVIDENCE_NOT_RETAINED` row conditions rewritten. |
| `FV2-B1` | `1189` | §14.2 gate row 16 method + expected rewritten; bare phrase deleted. |
| `FV2-B1` | `854, 856–880` | §10.4 retitled and rewritten; cross-generation `S10` digest chain removed, with an explicit "why the removed cross-generation digest is not a gap" argument naming the four §9.4 arms. |
| `FV2-B1` | `178, 263, 265` | §3.1 `S11` purpose cell, §4.2 `N6a`/`N6c` permitted-record sets mirrored to the `P17` values. |

### 2.1 Independently derived touched-section set (own section-body SHA-256)

Method: split both blobs on `^## ` / `^### ` headings, hash each heading's body (heading line + text up to
the next heading) with SHA-256, compare pairwise by document order (70 headings in both revisions).

**Derived changed-section count: 11.**

| rev5 section | rev4 hash → rev5 hash |
|---|---|
| §1.1 What revisions 3 and 4 change | `97726f260859` → `2aeb102d5707` |
| §3.1 Nodes | `51fd97910243` → `b49d33d9c4a7` |
| §4.2 Sub-stages | `c8247acff749` → `784a89375a53` |
| §5.2 Predicate table | `5008c87209b4` → `efd9cf50b2c7` |
| §8.7 Elided members, and the two-class re-verifiability statement | `3875f0279ebc` → `4300ea138702` |
| §9.4 Reference classes and resolution arms (`P19`) | `2773ffce659c` → `985045a876a8` |
| §9.5 Retention rule (`P20`) | `d2eb54cb8a05` → `7799505babb8` |
| §10.4 Recording of the design record | `65bef15b89f1` → `9deb43d4f41d` |
| §12.5 Honest statement of what is not retained | `ecea2793407c` → `244a7e2b987b` |
| §13.1 Failure vocabulary (`TABLE-CODES`) — one semantic condition per row | `826a636a8664` → `eb7cbe7e74a7` |
| §14.2 `N8` — required Tier-1 implementation phase | `b7dad4eb9732` → `be74e2b0e64b` |

Compared with the parent's claimed set `§1.1 §3.1 §4.2 §5.2 §8.7 §9.4 §9.5 §10.4 §12.5 §13.1 §14.2`:
**derived == claimed (set equality), changed-but-unclaimed = NONE, claimed-but-not-changed = NONE.**
One heading was renamed: rev4 `### 10.4 Consumption record for the design record` → rev5
`### 10.4 Recording of the design record` (added/removed heading sets differ by exactly this one pair).

Sections that a graph/predicate/gate lane cares about and that are **byte-identical** rev4→rev5
(SHA-256 body): §3.3 `62f4e18681a9`, §4.3 `a9994f5bfd0b`, §4.4 `2264ccad0d77`, §4.5 `c7d68174d3c0`,
§6 `3a9925f01aa3`, §15 `e6769088b7a4`. Also: all 21 rows of `TABLE-VERIFICATION-CHECKS` are byte-identical
rev4→rev5, and gate rows 15 and 21 are byte-identical. Within §14.2, the **only** row differing rev4→rev5 is
row 16.

## 3. ITEM 1 — GRAPH UNCHANGED AND VALID

Mechanically parsed `TABLE-EDGES` (§4.4) row by row (7 columns each).

| Check | Result |
|---|---|
| Row count | **28** (`#` contiguous 1…28) — equals §3.3's declared echo **28**, and §3.3 is byte-identical to rev4 |
| `CONSUMER_RANK > CONSUMED_RANK` for every row | **PASS, 28/28** |
| `CONSUMER != CONSUMED` for every row | **PASS, 28/28** (no self-edge) |
| Duplicate ordered pair | **NONE** — 28 rows, 28 distinct ordered pairs |
| Every rank cell ∈ §4.3 rank set | **PASS** — rank values used = exactly `{0,1,2,3,4,5,6,7,8,9}`; each cell also equals the §4.3 rank of the named node |
| `EDGE_TYPE` ∈ declared vocabulary | **PASS** (`RENDERS_FROM, PARENT_OF, CONTAINS_BYTES, RECORDS_IDENTITY, RECORDS_DIGEST, NAMES_COMMIT, DERIVES_FROM`); every `CHECK` cell = `PASS` |
| §4.3 rank map unchanged from rev4 | **YES — §4.3 byte-identical** (`a9994f5bfd0b` = `a9994f5bfd0b`); the frozen text states `0:S0 · 1:S1,S3,S4 · 2:S2 · 3:S7 · 4:S9 · 5:S8 · 6:S11 · 7:S12 · 8:S10 · 9:S13` exactly |
| Ten contiguous rank values | **YES** — `0…9`, cardinality 10; matches §3.3's `Rank groups = 10` echo |
| §4.4/§4.5 unchanged from rev4 | **YES — both byte-identical** |

`TABLE-NONEDGES` (§4.5), mechanically enumerated equal-rank pairs from the §4.3 map:
rank 0 = `{S0}` (0 pairs); rank 1 = `{S1,S3,S4}` → 3 pairs; ranks 2…9 hold one node each → 0 pairs.
Enumerated set = `{(S1,S3),(S1,S4),(S3,S4)}`. Declared set = the same three, each with a non-empty
independence basis and a correct `RANK` cell.

| Check | Result |
|---|---|
| Row count | **3** — equals §3.3's declared non-edge echo **3** |
| Declared == enumerated (both directions) | **YES — set equality holds** |
| Rank cells correct | **PASS** (all three are rank 1) |

Acyclicity is intact: every edge strictly decreases rank and rank is a total order (§4.6 unchanged).

## 4. ITEM 2 — PREDICATE / CODE CLOSURE

Rows parsed by splitting each markdown row into cells (my first pass used a regex that mis-parsed the `P8`
and `P22` rows because their second cell contains backticked `[A-Z_]+` tokens; the cell-splitting pass below
is the authoritative one and was re-run to convergence).

**Mechanically derived final counts:**

| Surface | Mechanically derived row count | §3.3 declared echo | Agreement |
|---|---|---|---|
| `TABLE-EDGES` | **28** | 28 | OK |
| `TABLE-NONEDGES` | **3** | 3 | OK |
| `TABLE-PREDICATES` | **29** | 29 | OK |
| `TABLE-CODES` | **29** | 29 | OK |
| `TABLE-TIER1-GATE` | **21** | 21 | OK |
| `TABLE-VERIFICATION-CHECKS` | **21** | 21 | OK |
| `TABLE-NODES` | **12** | 12 | OK |
| §17 table directory | **8** | 8 | OK |

`TABLE-PREDICATES` ids (29, in order): `P1 P2 P3a P3b P4 P5a P5b P6 P7 P8 P9 P10 P11 P12 P13 P14 P15 P16
P17 P18a P18b P18c P19 P20 P21 P22 P23 P24 P25`. Every row's class cell = `MACHINE_REQUIRES_TIER1`
(consistent with §5.1's "no members" disclosure); no empty class or code cell.

`TABLE-CODES` (29): every row is exactly one code token, all 29 distinct, and every row's `Evaluated at`,
`Reachable because` and `Resulting branch` cells are non-empty (V-9's expectation holds).

**29 ↔ 29 bijection: OK.**
- every predicate names **exactly one** code, and every named code is defined in §13.1 → **zero** predicates
  naming an undefined code;
- every §13.1 code is named by **exactly one** predicate → **zero orphans**;
- **zero** many-to-one mappings; all 29 predicate codes are pairwise distinct.

Notable mappings confirmed: `P8 → S8_NOT_RETAINED_EXACTLY`, `P17 → AUTHORITY_CONSUMPTION_NOT_RECORDED`,
`P20 → EVIDENCE_NOT_RETAINED`, `P22 → GENERATION_B_TIER1_GATE_UNMET`, `P23 → GATE_COVERAGE_INCOMPLETE`.

## 5. ITEM 3 — `P22` / `P23` UNCHANGED AND NON-RECURSIVE

| Check | Result |
|---|---|
| `P22` named by gate row 19 | **YES** — row 19's prerequisite text names `P22` |
| `P23` named by gate row 20 | **YES** — row 20's prerequisite text names `P23` |
| Row 21 names no predicate | **YES** — row 21's prerequisite text contains no `P<n>` token; requirement is §8.7 / `I-9` |
| `P22`/`P23` absent from capability rows 1–18 | **YES** — neither id occurs in rows 1–18 |
| `P23`'s domain excludes only itself | **YES** — every §5.2 row is `MACHINE_REQUIRES_TIER1`, so `P23`'s domain = 28 predicates = all except `P23`; each is named by ≥1 gate row (27 by rows 1–18, `P22` by row 19) |
| `P22`'s domain is exactly the rows 1–18 predicate union | **YES** — `P22`'s stated domain is the capability rows 1–18; their predicate union is **27** ids = every predicate except `P22` and `P23`. The aggregate row (19) and closure row (20) are outside `P22`'s domain, so no predicate is its own gate |
| Rows 1–21 contiguous | **YES** — `[1..21]`, no gap or repeat |
| All 29 predicates named by some gate row | **YES** — 27 + `P22` + `P23` = 29 |
| **`P22`/`P23` row text byte-identical to revision 4** | **YES** — `diff` of rev4 lines 406–407 against rev5 lines 406–407 is empty (the frozen text's row numbers happen to coincide) |

Gate row-19/row-20 conjunction semantics are unchanged; `P22`'s stated result `all prerequisite rows pass`
and `P23`'s single closure row are byte-identical to rev4, so no predicate-coverage regression was
introduced by the revision.

## 6. ITEM 4 — `P17` CORRECTION COHERENT

Frozen `P17` text (§5.2 line 399): design-record **record**; `S10` and `S11` record the
`decision_record_id`, the digest of the record's bytes as resolved at `N1`, and **this generation's own**
provenance acknowledgement that its authority tuple was derived from that record at `N1`; "Every generation
records this independently for itself: no generation's record is keyed to, exhausted by, or resolved through
another generation's evidence"; closing clause "`P17` is a **record-honesty predicate and never a branch
selector**".

| Check | Result |
|---|---|
| Still names exactly one failure code | **YES** — `AUTHORITY_CONSUMPTION_NOT_RECORDED`, one token, defined once |
| Still in a `MACHINE_REQUIRES_TIER1` class | **YES** — class cell = `MACHINE_REQUIRES_TIER1` |
| Still describes a record-honesty condition | **YES** — the condition is "these values are / are not recorded", evaluated at `N1` pre-check and `N6c`; it admits no `ALLOW`/branch outcome |
| Introduces **no** branch selector | **YES** — no conditional arm, no owner/supersession token, no producer-selectable value. §10.4 line 869 restates "record-honesty, never a branch selector, because there is no branch"; §10.4 lines 860–862 state there is "no first-consuming-generation semantics, no keyed one-shot consumption, **no digest of any other generation's `S10`**, and no requirement to resolve another generation's `S10`". Confirmed: the token "digest of any other generation's" occurs only in that negation |
| `AUTHORITY_CONSUMPTION_NOT_RECORDED` defined by exactly one `TABLE-CODES` row | **YES** — one row (line 1083); token appears once as a definition; bijection assigns it to `P17` alone |
| That row's `Reachable because` cell non-empty | **YES** — "a recording step may be omitted"; `Resulting branch` = "fail closed on the record; B1 unaffected" |

The removed cross-generation chain is argued rather than merely deleted: §10.4 lines 873–880 show the
requirement would have keyed `P20` to a prior generation's artifact reachable only by an unstated arm-(b)
ancestry coincidence, "false whenever the prior package is not merged", and that requiring it "would make
`P20` fail closed on an honest later generation". The removal is therefore coherent with the retention model
that §9.5 now declares.

## 7. ITEM 5 — `P20` SATISFIABLE (honest-generation walk)

§9.5 declares **exactly two modes**, assigned by the verifier, with the assignment "a total function of the
recorded value, the sealed superblob structure and the closed set"; `EVIDENCE_NOT_RETAINED` fires when a
value satisfies neither.

Resolution walk for every recorded value class in `S8`/`S9`/`S11`/`S12`/`S10`:

| Recorded value (artifact) | Deterministic resolution path in the frozen text | Mode |
|---|---|---|
| exact `S8` bytes and their `sha256` (`S8`, digest also in `S10` row 25 / `S11` row 16) | `S8` is committed into `S13`'s tree as a new path (§9.6) → arm (a); §8.7 class 1 lists the retained exact `S8` bytes and their `sha256` as independently re-verifiable | A / arm (a) |
| every **retained** superblob member's bytes and digest (seal `S9`) | retained byte-exact in `B`'s tree, inherited by `S13` (§9.5 Mode A; §8.3/§9.6) | A / arm (a) |
| `SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY` = `sha256(CodeDirectory)` + `codeLimit` + page size + code- and special-slot digest sets (§8.5), recorded in the seal's `identity.json` | pre-image (the CodeDirectory) is a retained member of `B`'s tree → arm (a); §8.7 class 1 recomputes it "with no `codesign` re-execution" | A / arm (a) |
| special slots −1, −3, −5, −7 | recomputed against retained members (§8.7 class 1, §14.2 row 21) | A / arm (a) |
| special slot **−2** value, i.e. the `Requirements` blob digest (`requirements_blob_sha256`) | member of the exhaustive two-member `MEASUREMENT_ONLY_DIGEST_KEYS`; §8.7 records "its `sha256` **is** CodeDirectory special slot −2", satisfying Mode B condition 2; the 220-byte Requirements blob is elided → pre-image provably absent | **B** |
| `CMS-Signature` blob digest (`cms_signature_blob_sha256`) | second member of the closed set; §8.7/§8.6 declare the digest recorded in the seal with the CMS blob elided (4,792 bytes) → conditions 1–3 hold | **B** |
| CMS `signingTime`, certificate chain | **not recorded as a digest value** → outside `P20`'s domain (§9.5 condition 1; §8.7 row; §12.5) | out of domain |
| `S1`…`S4` digests recorded in `S11` (rows 11–14) and `S2`/`S1` in `S12` (rows 18–19) | pinned in `S7`'s tree, tracked paths that already existed at `S7` → §9.5 Mode A arm (b); §3.1 "digest homes are single-valued" confirms one recording home each | A / arm (b) |
| `S7` commit name in `S11` (row 15) and `S10` (row 23) | commit identity from the object database, reachable from a durable ref | A / arm (c) |
| `S9`/commit `B` commit SHA in `S11` (row 17) and `S10` (row 24) | commit identity, arm (c) | A / arm (c) |
| `S8` digest in `S12` (row 20); `S11` digest in `S12` (row 21); `S8`/`S11`/`S12` digests in `S10` (rows 25–27) | pre-images are committed into `S13`'s tree as new paths (§9.6) | A / arm (a) |
| `S0` commit SHA in `S10` (row 22) | pre-existing head, arm (c) | A / arm (c) |
| **commit `B`'s tree SHA** in `S10` | **new**: §9.4 `COMMIT_OBJECT_REFERENCE` now denotes "the tree-object identity of such a commit" and resolves `git cat-file -e <sha>^{tree}`; §9.5's Git-object paragraph repeats "the tree identity of such a commit, as a `COMMIT_OBJECT_REFERENCE` under arm (c)" and "A tree identity is never resolved by pretending it is a path, a blob or a commit" | A / arm (c) |
| **member blob ids** in `S10` | §9.5 Git-object paragraph: "a member blob identity through the projection path that carries it, under arm (a) (§9.6)" | A / arm (a) |
| design-record `decision_record_id`, resolved design-record blob digest, and the `N1` provenance acknowledgement (`P17`, recorded in `S10` and `S11`) | §9.5 Exemption: resolves by arm (d) via the full §7.2 tuple, and both the `AUTHORITY_DESIGN_RECORD_REFERENCE` "**and** the digest of the design record's bytes recorded by `P17` in `S10` and `S11` are outside this rule's pre-image-resolution requirement". §10.4 lines 874–876 likewise enumerate arm (d) as one of the four resolution arms | exempt / arm (d) |

| Requirement | Result |
|---|---|
| Every value in `S8`/`S9`/`S11`/`S12`/`S10` has a deterministic resolution path | **YES** (table above; no value falls through) |
| Two modes mutually exclusive | **YES** — Mode A is "attempted first for every value", and Mode B condition 3 requires a *proven-absent* pre-image with "If such a pre-image exists, the value resolves under mode A and mode B is **refused**; the two modes are therefore mutually exclusive by construction" |
| `EVIDENCE_NOT_RETAINED` remains producible | **YES** — its `Reachable because` cell enumerates three constructible failure cases ("a scratch-only home, a missing required digest, and a foreign or mislabelled digest … each satisfies neither mode"), and §9.5 line 727 restates the fail-closed condition |
| Closed set exhaustive and two-member | **YES** — §9.5 condition 1: "the closed, verifier-derived, **exhaustive** set `MEASUREMENT_ONLY_DIGEST_KEYS`, whose entire declared membership is exactly two members"; §8.7 and §12.5 both restate "the entire membership"/"the **only** members"; the token is used consistently at all 5 occurrences |

The revision-4 defect this replaced was real and is closed: rev4 §9.5 required *every* recorded digest to
"resolve to a retained home by arm (a), (b) or (c)", which the two lawfully-elided member digests cannot
satisfy. The frozen revision-5 text admits them through a closed, value-keyed, verifier-assigned exception.

**`P20` satisfiable: YES.**

## 8. ITEM 6 — GATE ROW 16 SATISFIABLE

Frozen row 16 (§14.2, line 1189): `Machine check` = per-hop diffs `S7..S9`, `S9..S13`, `S7..S13`, plus
"§9.5 mode assignment over the staged package: assign every value recorded in `S8`/`S9`/`S11`/`S12`/`S10`,
resolve mode A under arm (a)/(b)/(c), otherwise verify mode B's three conditions (closed membership in
`MEASUREMENT_ONLY_DIGEST_KEYS`, `P12` elision binding, proven-absent pre-image)". `Expected` = "empty diffs,
else `EVIDENCE_PACKAGE_NOT_ADDITIVE`; **every value outside `MEASUREMENT_ONLY_DIGEST_KEYS` resolves as a
retained object** (retained-object resolution) and **exactly the two enumerated elided-member digests resolve
as retained measurement records** (retained measurement-record resolution), the two resolution kinds
reported separately, else `EVIDENCE_NOT_RETAINED`".

| Check | Result |
|---|---|
| Method can produce the stated expected result | **YES** — the mode assignment is a declared total function over the enumerated artifact set; the expected result is exactly its outcome, and the two counts/outcomes are mechanically observable |
| Distinguishes retained-object resolution from retained measurement-record resolution | **YES** — the two are named separately in the `Expected` cell and "the two resolution kinds [are] reported separately"; §9.5 line 761 adds that the mode-B result "is never reported as retained-object resolution, and the two are never conflated" |
| Avoids the bare phrase "every digest resolves" | **YES** — literal `grep -n 'every digest resolves' <spec>` returns **zero hits** across the frozen 1,395 lines (the phrase survives nowhere; the old `Expected` text is gone) |

The only precision gap I found in this pair is recorded as finding **F-CV1-B** below: the method parenthesis
enumerates mode A's arms as (a)/(b)/(c) and the `Expected` quantifies over "every value outside
`MEASUREMENT_ONLY_DIGEST_KEYS`", while the `P17` design-record digest is admitted to neither mode by §9.5's
**Exemption** (it resolves by arm (d)). §9.5 — the authority row 16 delegates to by name — supplies the
resolution, and "resolves as a retained object" is true of the design record (a durably recorded,
repository-resolvable tracked object), so the expected result *is* producible. It is a completeness-of-
restatement issue, not a false instrument.

**Row 16 satisfiable: YES** (with F-CV1-B noted).

## 9. ITEM 7 — NO NEW ORPHAN CODE OR PREDICATE

| Check | Result |
|---|---|
| Orphan code (defined, named by no predicate) | **NONE** — 29/29 codes named |
| Orphan predicate (no failure code / undefined code) | **NONE** — 29/29 predicates name a defined code |
| Unreachable code | **NONE** — every §13.1 row's `Reachable because` cell is non-empty, including the two rewritten rows (`AUTHORITY_CONSUMPTION_NOT_RECORDED`, `EVIDENCE_NOT_RETAINED`) |
| Self-referential predicate | **NONE** — `P23` explicitly excludes itself ("other than the coverage predicate `P23` itself"); `P22`'s domain (rows 1–18) excludes the aggregate and closure rows. The conjunction is non-recursive |
| Self-referential artifact field | **NONE** — `P16`/`S10` self-exclusion and the §8.6/§3.1 "no path inside `B`'s tree records `B`'s own SHA or tree SHA" rule are unchanged |
| `TABLE-CODES` row count still 29 | **YES** — 29 rows, 29 distinct tokens, byte-for-byte 33 − 11 removed + 7 added = 29 as §13.1's prose asserts |
| `TABLE-VERIFICATION-CHECKS` still `V-1`…`V-21` contiguous | **YES** — exactly 21 rows, ids `[1..21]`, no gap or repeat, and all 21 rows are byte-identical to rev4 |

## 10. ITEM 9 — `V-*` ROWS AND THE OLD `P20` DOMAIN

Explicit scan of `V-1`…`V-21` for any literal encoding of the old `P20` domain ("every digest resolves",
"every pre-image resolves", "every recorded digest must resolve"):

| V row | Subject | Encodes old `P20` domain? |
|---|---|---|
| V-1 | Node count self-consistency | NO |
| V-2 | Stage / sub-stage / conditional-node counts | NO |
| V-3 | Rank-group count | NO |
| V-4 | Edge-table rank validation | NO |
| V-5 | No self/future edge, no duplicate pair | NO |
| V-6 | Non-edge completeness and declaration | NO |
| V-7 | Predicate-to-code and code-to-predicate closure | NO |
| V-8 | Predicate count self-consistency | NO |
| V-9 | Code vocabulary uniqueness | NO |
| V-10 | Tier-1 gate coverage and tier honesty | NO (coverage of predicates by gate rows, not retention semantics) |
| V-11 | Failure-code count self-consistency | NO |
| V-12 | Reachability and consumer closure | NO ("non-empty `Reachable because` cell" only) |
| V-13 | Verification-check count | NO |
| V-14 | Tier-1 gate row count | NO |
| V-15 | Table count | NO |
| V-16 | `S7`/`S9`/`S13` topology and self-identity | NO |
| V-17 | Commit-object reference resolution model | NO — "no rule resolves a commit SHA as a file path"; a reference-resolution statement, not a retention statement |
| V-18 | B1 unconditional (field-scoped token list) | NO |
| V-19 | Authority echo / runtime-policy separation | NO |
| V-20 | Placeholder scan | NO |
| V-21 | Authority immutability | NO — "the §7.2 authority path to resolve", one named path |

**`V_ROWS_ENCODING_OLD_P20 = NONE`.** The only `digest`/`resolve`/`retain` keyword hits inside §15 are
V-17 and V-21, neither of which is a retention-domain quantification. All 21 rows are byte-identical to
revision 4, so the `P20` correction was confined to §14.2 row 16 and no `V` row needed a mirror edit for
the old domain to be gone. (See F-CV1-D for the separate, weaker observation that V-17 was not extended to
the new tree-object arm.)

## 11. FINDINGS

No BLOCKER was found in this lane. Findings below are recorded with severity and are all non-blocking for
the graph/predicate/gate regression surface.

**F-CV1-A — NON-BLOCKING (document self-identity).** The frozen revision-5 artifact never declares itself
revision 5. Line 1 still reads `# Gate-0 Recovery **Evidence DAG** — Design Specification — **REVISION 4**`
(byte-identical to rev4), §1.1's heading still reads `What revisions 3 and 4 change`, and
`grep -n 'REVISION 5\|Revision 5\|revision 5\|revision-5' <spec>` returns **zero hits**. §1.1 is a *touched*
section in this revision, so its heading was not mirrored. The artifact's identity is nevertheless pinned by
the four independently verified hashes, and the commit message says `spec-r5`; any downstream citation of
"spec revision 5" should therefore carry the blob/SHA-256 rather than rely on the document's own title.
*Impact:* provenance/readability only; no graph, predicate or gate semantics.

**F-CV1-B — NON-BLOCKING (restatement completeness; pre-existing pattern).** `P20`'s §5.2 sentence
("Every recorded evidence value … is assigned … to exactly one applicable retention mode … **A** … or **B** …
`EVIDENCE_NOT_RETAINED` fires when a value satisfies neither mode") and gate row 16's method/`Expected`
both quantify over all recorded values without restating §9.5's **Exemption**. The `P17` design-record blob
digest is recorded in `S10` and `S11`, is not a member of `MEASUREMENT_ONLY_DIGEST_KEYS`, and its declared
class resolves by arm **(d)**, which Mode A's enumerated arms (a)/(b)/(c) do not include. §9.5's Exemption
paragraph supplies the path ("outside this rule's pre-image-resolution requirement") and §10.4 lines 874–876
list arm (d) among the four resolution arms, so `P20` holds and row 16's expected result is producible.
Residual risk: an instrument built *literally* from row 16's parenthetical could attempt Mode A on the
design-record digest, fail, fall to Mode B, fail closed membership, and report `EVIDENCE_NOT_RETAINED` on an
honest generation. This pattern is **not a revision-5 regression**: rev4's §9.5 carried the same exemption
("The design record of §2.2 resolves by arm (d) and is not covered by this rule"), and the revision-5 text
strengthened rather than weakened it. *Suggested (not performed — REVIEW_ONLY):* name arm (d) explicitly in
row 16's method and add "outside the §9.5 Exemption" to its `Expected`.

**F-CV1-C — NON-BLOCKING (stale terminology for a removed concept).** §10.4 now states there is "no
first-consuming-generation semantics, no keyed one-shot consumption", but the phrase "design-record
**consumption** record" survives in three places: line 414 (§5.2's closing paragraph — an untouched
section), line 1127 (§13.1's "Added in this revision" prose — a touched section whose *other* lines were
updated), and line 1186 (gate row 13 — inside the touched §14.2, but row 13 was not edited). The *semantics*
are correct in all three because the definition they point at (§13.1 row 2) is the rewritten, non-one-shot
condition, and the failure-code token `AUTHORITY_CONSUMPTION_NOT_RECORDED` is necessarily retained by the
29↔29 bijection. *Impact:* wording residue that could suggest a still-existing consumption record.

**F-CV1-D — NON-BLOCKING (mirroring gap in a DOCUMENT_CHECK row).** §9.4's arm (c) and §9.5's Git-object
paragraph were extended to a commit's **tree-object** identity, and §14.2 row 15's prerequisite names
"commit-object identities", but §15's `V-17` is byte-identical to rev4 and still reads "§9.4 declares all
four reference classes and arm (c), and no rule resolves a commit SHA as a file path", without requiring the
tree-object arm. `V-17`'s declared expected result (`present`) remains producible and its claim remains true,
so it is a coverage under-specification rather than a false instrument. This is consistent with the parent's
claimed touched set (§15 not claimed), which I independently reproduced.

**F-CV1-E — NON-BLOCKING (justification over-reach in §9.5).** §9.5 line 745 asserts that a retention-mode /
class / exemption field "would violate `I-12`, `V-12` and `V-18`". `V-18`'s declared token list
(`od_1_reading`, `baseline_policy`, `supersession_permitted`, `generation_applicability`, `scope`,
`STANDING`) contains no retention-mode token, so the `V-18` part of that claim rests on its secondary "no
branch selector" clause rather than on a named token. The operative prohibition — "No artifact field, label,
flag or narrative selects, proposes or exempts a mode" — is stated normatively in `P20` itself, so the
property holds regardless of the citation.

**F-CV1-F — OBSERVATION (pre-existing, out of revision-5 scope).** §14.2 row 21 is byte-identical to rev4
and says "from `B`'s tree alone, recompute member digests, …, and re-measure the retained exact `S8` bytes
and their digest", while §8.4 states the exact `S8` bytes "are **not** a member of commit `B`". The clause is
§8.7-backed (the retained package surface), and row 21 names no predicate, so `P22`/`P23` and the gate
conjunction are unaffected. Noted only so it is not mistaken for a revision-5 defect.

**Non-findings explicitly cleared.** No duplicate ordered edge pair; no self-edge; no future edge; no
undeclared rank; no edge to an undeclared node; non-edge set complete in both directions; no orphan or
many-to-one predicate/code; `P22`/`P23` non-recursive; no `V` row encoding the old `P20` domain; no
unclaimed section change; no change to §3.3, §4.3, §4.4, §4.5, §6 or §15.

## 12. VERDICT

**`CV1_CERTIFIED`.**

The graph is unchanged and valid (28 edges, all rank-disciplined, no duplicates, rank map and non-edge set
byte-identical to rev4 and complete). Predicate/code closure is a clean 29 ↔ 29 bijection with zero orphans
and zero many-to-one mappings. `P22`/`P23` are byte-identical to rev4 and remain non-recursive with correct
domains and contiguous row numbering. `P17` remains a single-code, record-honesty,
`MACHINE_REQUIRES_TIER1` predicate introducing no branch selector. `P20` is now satisfiable for an honest
generation and its two modes are mutually exclusive by construction, with `EVIDENCE_NOT_RETAINED` still
producible. Gate row 16 describes a method that can produce its expected result, distinguishes
retained-object from retained-measurement-record resolution, and the bare phrase "every digest resolves" is
absent from the whole document. The touched-section set is exactly the claimed 11 (`§1.1 §3.1 §4.2 §5.2
§8.7 §9.4 §9.5 §10.4 §12.5 §13.1 §14.2`), with no unclaimed change and no unreproducible claim. Findings
F-CV1-A…F are non-blocking; only F-CV1-B carries forward a residual implementation risk worth a follow-up
wording edit, and it is a pre-existing pattern rather than a revision-5 regression.

**SPEC_MODIFIED = NO.** This lane wrote exactly one file (this memo) and committed exactly that file. No
specification, code, script, test or schema was edited; no build, probe, provider call, network access,
dependency install or destructive git operation was performed; no nested subagent was spawned and no
implementation plan was produced.

## 13. HANDOFF ENVELOPE

```
LANE_ID / STATUS / BRANCH / BASE_SHA / HEAD_SHA / MEMO_PATH / MEMO_COMMIT
CV1-graph-predicate-gate-regression / COMPLETE / agent/run-20260920-gate0-recovery-evidence-dag-spec-revision5/CV1-graph-predicate-gate-regression / 4addd9c26fa98a7fbb544a44d541967c084a3b42 / 4addd9c26fa98a7fbb544a44d541967c084a3b42 / docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision5/lanes/CV1-graph-predicate-gate-regression.md / 7e2576cbd72d3b29606225680d4aca34415e5178 (memo-creating commit; this file is at lane HEAD, which is the later metadata-backfill commit shown in the handoff message)
SPEC_FREEZE_COMMIT_VERIFIED / SPEC_BLOB_VERIFIED / SPEC_SHA256_VERIFIED / SPEC_LINES_VERIFIED
YES / YES / YES / YES
VERDICT = CV1_CERTIFIED
EDGES_ROWS / NONEDGES_ROWS / PREDICATE_ROWS / CODE_ROWS / GATE_ROWS / V_ROWS = 28 / 3 / 29 / 29 / 21 / 21
PREDICATE_CODE_BIJECTION = OK
P22_P23_BYTE_IDENTICAL_TO_REV4 = YES
P17_COHERENT = YES (one code, MACHINE_REQUIRES_TIER1, record-honesty, no branch selector)
P20_SATISFIABLE = YES (every recorded value resolves by arm (a)/(b)/(c), mode B, or the §9.5 arm-(d) exemption; modes mutually exclusive)
ROW16_SATISFIABLE = YES (two resolution kinds reported separately; "every digest resolves" absent document-wide)
NEW_ORPHAN_CODE_OR_PREDICATE = NONE
TOUCHED_SECTIONS_DERIVED = {§1.1, §3.1, §4.2, §5.2, §8.7, §9.4, §9.5, §10.4, §12.5, §13.1, §14.2}
TOUCHED_SECTIONS_UNCLAIMED = NONE
V_ROWS_ENCODING_OLD_P20 = NONE
SPEC_MODIFIED = NO
BLOCKERS = NONE
```

Non-blocking findings for the integrator's attention, in priority order: **F-CV1-B** (row 16 / `P20` §5.2
restatement omits the §9.5 arm-(d) exemption for the `P17` design-record digest — pre-existing, worth a
one-line mirror edit), **F-CV1-A** (document never self-declares revision 5; title and §1.1 heading are stale
inside a touched section), **F-CV1-C** (three surviving "consumption record" phrasings after one-shot
consumption semantics were removed), **F-CV1-D** (`V-17` not extended to the new tree-object arm),
**F-CV1-E** (§9.5's `V-18` citation for a hypothetical retention field is not literally token-supported),
**F-CV1-F** (pre-existing row 21 "`B`'s tree alone" vs the non-member `S8`).
