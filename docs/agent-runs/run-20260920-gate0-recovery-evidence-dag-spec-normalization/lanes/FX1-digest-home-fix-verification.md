# FX1 — Digest-home fix verification (final verification lane)

| Item | Value |
|---|---|
| Lane | FX1 |
| Run | `run-20260920-gate0-recovery-evidence-dag-spec-normalization` |
| Worktree | `/tmp/g0norm/FX1` |
| Branch | `agent/run-20260920-gate0-recovery-evidence-dag-spec-normalization/FX1` |
| FROZEN_BASE_SHA | `1b76bf7f70a9f8e99698794ad5c307ab6acc2b99` (worktree `HEAD` at lane start; `git rev-parse HEAD` = base, clean tree) |
| Effective model / reasoning | `deepseek-official` / `deepseek-flash`, reasoning effort **`high`** — observed from my own session descriptor `~/.dsh/sessions/--Users-yusuf-Repos-video-intelligence-pipeline-gate0--/adb1938d-40b0-4b16-8721-201e4d51cb79/session.v3.jsonl.zstd`: `{"type":"subagent/descriptor",…,"agentProvider":"deepseek-official","agentModel":"deepseek-flash","agentReasoningEffort":"high"}`. Matches the assigned `deepseek-flash / reasoning high`. |
| Mode | **REVIEW_ONLY** — I edited nothing except this memo. One `git add` + one `git commit` of this single file on my own branch. Nothing pushed. No children spawned. |
| Verdict | **`FX1_BLOCKED`** (see §3–§5) |

## 0. Subject identity — verified first, from the frozen bytes

```
$ git hash-object docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
ee8ebebb7ab4ef2dd6fae739a846b5623efb0eff          == FROZEN_SPEC_BLOB
$ shasum -a 256 <same path>
d294891b7edd97cd03b24610aaad6af372a5f483cfffaffd2abc8753d1a68c46  == FROZEN_SPEC_SHA256
$ wc -l < <same path>
1325                                              == FROZEN_SPEC_LINES
$ git status --porcelain <same path>
(empty)
```

The whole 1325-line document was read. All checks below were written by me from scratch
(`/tmp/fx1/battery2.py`, outside the repo); the parent's `battery.py` was neither read nor run.
Battery total: **85 PASS / 0 FAIL / 13 INFO or NOT_OBSERVED**.

---

## 1. Part 1 — the digest-home defect: disposition **`CLOSED`**

### 1.1 What changed (from repository bytes)

`git diff 5eef39e8526d7b3b08cae969d5a843ae1a1fc785 ee8ebebb7ab4ef2dd6fae739a846b5623efb0eff` shows the
superseded clause

> …none of them **is a recorded digest of `S2` in its own right**, and none of them has to resolve to a retained home of its own.

replaced by (frozen §3.1, lines 183–192)

> Three further declared relations **name** `S2`'s digest without being a second recording home: the `S12 ⟸ S2`
> `RECORDS_DIGEST` edge, **whose value is the one already recorded in `S11`** (`TABLE-EDGES` rows 12 and 19 pair
> `S2` with `S11` and with `S12`), and the `S9 ⟸ S2` and `S8 ⟸ S2` `RECORDS_IDENTITY` edges, which bind the
> sealed payload by parsed equality (`P8`) rather than by a digest of `S2`. **None of the three records a *new*
> `S2` digest**, and none has to resolve to a retained home of its own beyond the `S11` record.

The refuted assertion is gone (`"is a recorded digest of \`S2\` in its own right" in base` → `False`).

### 1.2 Is the rewritten rule true against the cited surfaces? Yes — every clause re-derived

| Clause of the frozen ¶ | Authority re-read | Observed |
|---|---|---|
| `S1`…`S4` are pinned by the `S7` commit | `TABLE-EDGES` rows 3–6 (`S7⟸S1/S2/S3/S4 CONTAINS_BYTES`) | present |
| their digest home is `S11` | rows 11–14 (`S11⟸S1/S2/S3/S4 RECORDS_DIGEST`); `P18c` (`N6a`) | present |
| no `S10 ⟸ S2`/`S3`/`S4` edge | rows 22–27 consume only `S0,S7,S8,S9,S11,S12` | confirmed; no `S1`…`S4` edge into `S10` |
| `N6c` permitted-record set does not admit them | §4.2 `N6c`: “may record `S0`, `S7`, `S8`, `S9` … `S11`, `S12`” | confirmed |
| “three further declared relations” | rows **19** `S12⟸S2 RECORDS_DIGEST`, **8** `S9⟸S2 RECORDS_IDENTITY`, **10** `S8⟸S2 RECORDS_IDENTITY` | exactly three; no fourth relation of `S2` outside its `S11` home except row 4 `S7⟸S2 CONTAINS_BYTES` (pinning, not a digest record) |
| “rows 12 and 19 pair `S2` with `S11` and with `S12`” | row 12 `S11⟸S2 RECORDS_DIGEST`, row 19 `S12⟸S2 RECORDS_DIGEST` | confirmed |
| row 19’s value “is the one already recorded in `S11`” (i.e. records **no new** `S2` digest) | `P14` (`N6b`: re-render from `S1` is byte-identical to `S2`) + `P16` (`S11 ≺ S12`) | derived: identical bytes ⇒ identical digest; a divergent re-render fails closed (`RENDER_NOT_BYTE_REPRODUCIBLE`). The claim is true on every passing generation. |
| `S9`/`S8` edges bind “by parsed equality (`P8`) rather than by a digest of `S2`” | rows 8/10 are `RECORDS_IDENTITY` (not `RECORDS_DIGEST`); `P8` `parsed(S8)==parsed(EMBEDDED_ENTITLEMENT_PAYLOAD)` | confirmed |
| “`S8`, `S9` and `S11`/`S12` are recorded in `S10`” | rows 24 (`S9 NAMES_COMMIT`), 25/26/27 (`S8`,`S11`,`S12 RECORDS_DIGEST`) | confirmed |

`§9.5` (retention domain `(S8, S9, S11, S12, S10)`) and `§9.6` (package membership) are consistent: the row-19
digest resolves under arm (a)/(b) to `S2`’s bytes retained in `S13`/`S7`, so no new home is created.

### 1.3 Mirrored statements about `S1`…`S4` digest homes elsewhere — no remaining contradiction

| Location | Statement | Consistent? |
|---|---|---|
| `TABLE-NODES` (§3.1) | `S1`: “bytes pinned in `S7`; digest recorded in `S11`”; `S2` adds “sealed-payload binding in `S9`”; `S3`, `S4` identical form | yes — 4/4 rows match the ¶ |
| §4.2 `N6a`/`N6b`/`N6c` | `N6a` may record `S1`…`S4`; `N6b` may record `S1`,`S2`,`S8`,`S11`; `N6c` excludes `S1`…`S4` | yes |
| §9.5 / §9.6 / `P20` | every digest in the generation’s own artifacts resolves by arm (a)/(b)/(c) | yes |
| §8.6 / §3.1 last ¶ | `S7`/`B` self-identity recorded forward only, in `S10`/ledger | yes |

Only one sentence in the whole document states a unique `S1`…`S4` digest home (the ¶ itself); no mirror states
anything else. No remaining contradiction found.

### 1.4 Attempt to construct a reading under which the paragraph is still false — honest report

I tried four readings; none falsifies the operative rule, and I report the two genuine imprecisions.

1. **Git-tree reading.** `S7`’s tree stores a git blob id per anchored path, i.e. a content hash of `S1`…`S4`,
   so `S7` could be called a second “recording home”. **Partially succeeds as a vocabulary attack, fails as a
   falsification.** The ¶’s own first clause separates *pinning* (the `S7` commit) from the *recording home*
   (`S11`); `TABLE-EDGES` types those relations `CONTAINS_BYTES`, never `RECORDS_DIGEST`, and §4.4 makes the
   table the sole graph of record. Under the document’s own defined scope the claim holds.
2. **`N6b` permission reading.** `N6b` permits `S12` to record `S1`/`S2`; if `S12` recorded `S1`’s digest, the
   “one recording home of **each** `S1`…`S4` digest” claim would be strained. Fails: row 18 types `S12⟸S1`
   as `RENDERS_FROM`, not `RECORDS_DIGEST`, and the ¶ addresses only the declared relations of `S2`.
3. **Umbrella-verb imprecision (genuine, non-blocking).** The sentence says all three relations “**name**
   `S2`’s digest” and then says two of them bind “by parsed equality … **rather than by a digest of `S2`**”.
   Strictly, an umbrella that includes “names a digest” and a qualifier that excludes a digest for those two
   are in tension. The operative assertions (“not a second recording home”, “records no *new* `S2` digest”)
   remain true, and the qualifier immediately disambiguates. Recorded as a precision comment, not a defect.
4. **“beyond the `S11` record” reading.** §9.5 does require the row-19 digest to resolve to a retained home;
   that home is `S2`’s bytes in `S13`/`S7`, not the `S11` record itself. The sentence means no *new* home is
   created, which is true. Precision comment only.

**Part 1 disposition: `CLOSED`.** The wave-2 material defect is genuinely fixed, and the replacement rule is
true against all 28 edge rows, `N6a`/`N6b`/`N6c`, `P14`, `P15`, `P18c`, §9.5 and §9.6.

---

## 2. Part 2 — complete independent battery

| # | Check | Observed | Expected | Verdict |
|---|---|---|---|---|
| 1 | subject blob | `ee8ebebb7ab4ef2dd6fae739a846b5623efb0eff` | same | PASS |
| 2 | subject sha256 | `d294891b…a68c46` | same | PASS |
| 3 | subject lines | `1325` | `1325` | PASS |
| 4 | subject worktree clean | empty porcelain | empty | PASS |
| 5 | `TABLE-NODES` rows | `12` | `12` | PASS |
| 6 | `TABLE-STAGES` rows | `9` | `9` | PASS |
| 7 | sub-stage rows (`N4a`,`N4b`,`N6a`,`N6b`,`N6c`) | `5` | `5` | PASS |
| 8 | rank groups (distinct `0`…`9`) | `10`, exactly `0..9` | `10` | PASS |
| 9 | `TABLE-EDGES` rows | `28` | `28` | PASS |
| 10 | edge rank violations (`CONSUMER_RANK > CONSUMED_RANK`) | `[]` | `[]` | PASS |
| 11 | edge self-edges | `[]` | `[]` | PASS |
| 12 | edge future edges | `[]` | `[]` | PASS |
| 13 | duplicate ordered pairs | `[]` | `[]` | PASS |
| 14 | rank cells agree with §4.3 map | `[]` mismatches | `[]` | PASS |
| 15 | `CHECK` column all `PASS` | `{PASS}` | `{PASS}` | PASS |
| 16 | `TABLE-NONEDGES` rows | `3` | `3` | PASS |
| 17 | equal-rank pair closure vs `TABLE-NONEDGES` | `have == need == {S1-S3, S1-S4, S3-S4}` | set equality | PASS |
| 18 | `TABLE-PREDICATES` rows | `29` | `29` | PASS |
| 19 | `TABLE-CODES` rows | `29` | `29` | PASS |
| 20 | code tokens unique | `29` unique / 29 | unique | PASS |
| 21 | each predicate names exactly 1 code | 29×`1` | `[1]*29` | PASS |
| 22 | predicate-code set == code-table set (strict two-way bijection) | `P−C=[] C−P=[]` | both empty | PASS |
| 23 | class-label validity (predicates) | `[]` invalid | `[]` | PASS |
| 24 | predicate class set | `{MACHINE_REQUIRES_TIER1}` | no other label | PASS |
| 25 | no `MACHINE_AVAILABLE_NOW` predicate row | `[]` | `[]` | PASS |
| 26 | “predicate `Pn` is enforced” claims | `[]` | `[]` | PASS |
| 26b | non-passive “`Pn` enforces …” sentences (disclosed, pre-existing) | lines 692 (`P16`), 881 (`P25`), 914 (`P13`) | active-voice design descriptions; see §3.4 | INFO |
| 27 | `TABLE-VERIFICATION-CHECKS` rows | `21` | `21` | PASS |
| 28 | `V` rows with a valid §5.1 class label | `21` | `21` | PASS |
| 29 | `V-21` class | `MACHINE_AVAILABLE_NOW` | `MACHINE_AVAILABLE_NOW` | PASS |
| 30 | `TABLE-TIER1-GATE` rows | `21` | `21` | PASS |
| 31 | gate-coverage set difference: `MACHINE_REQUIRES_TIER1` \ `{P23}` \ named-by-some-row | `[]` | `[]` | PASS |
| 32 | capability rows 1–18 each name ≥1 predicate | `[]` offenders | `[]` | PASS |
| 33 | row 19 names `P22`; row 20 names `P23`; row 21 names no predicate | `True / True / []` | same | PASS |
| 34 | no `TABLE-TIER1-GATE` row mentions the optional transform | `False` | `False` | PASS |
| 35 | §3.3 echoes re-derived, all 12 rows (node 12, cond 0, stages 9, sub-stages 5, ranks 10, edges 28, non-edges 3, predicates 29, codes 29, checks 21, gate 21, tables 8) | all equal | all equal | PASS (12/12) |
| 36 | every `Checked by` cell names a check whose method actually re-derives that table | `V-1,V-2,V-3,V-4,V-6,V-8,V-11,V-13,V-14,V-15` all match | no mismatch | PASS |
| 37 | `TABLE-*` ids used but not declared in §17 | `[]` | `[]` | PASS |
| 38 | §17 ids never used | `[]` | `[]` | PASS |
| 38b | §3.3 rows whose `Authority` cites a stable table id | `8/12` (Conditional nodes §3.2, Sub-stages §4.2, Rank groups §4.3, table directory §17 cite section/dir) | §1.1 row 16 claims the identifier form | INFO — see §3.2 |
| 39 | transform classified `NON_LOAD_BEARING`; not required by `N8`; no predicate/code/check/gate row names it | `True / True / []` | same | PASS |
| 40 | B1 constant occurrences | `2` (§8.4, §10.2) | `2` | PASS |
| 41 | §8.3 member sum `259392+514+2200+52+892+811+481` | `264342` | `264342` | PASS |
| 42 | §8.3 total incl. 759-byte manifest | `265101` | `265101` | PASS |
| 43 | §8.2 padding `20464−7248` | `13216` | `13216` | PASS |
| 44 | §8.4 `767+1` | `768` | `768` | PASS |
| 45 | fixture re-measurement (`.stage-b-build/StageBSandboxRunner.app`) | absent from this worktree and from the main checkout | re-measurable | NOT_OBSERVED (untracked local fixture; arithmetic cross-checked in rows 41–44) |
| 46 | concrete local-user-home paths (`/Users/`, `/home/`, `C:\Users`) | `0 / 0 / 0`; the 2 `~` hits are the token’s own mention in §12.2 | `0` | PASS |
| 47 | email-shaped tokens | `[]` | `[]` | PASS |
| 48 | affirmative team-identifier-absence claim (negation-aware) | `[]` (only the forbidden-quotation at 819–821 and the prohibition at 909–910) | `[]` | PASS |
| 49 | team-id-shaped 10-char token containing a digit | `[]` | `[]` | PASS |
| 50 | normative privacy-rule statements (`THE NORMATIVE PRIVACY RULE`) | `1` (§12.4) | `1` | PASS |
| 51 | forbidden arrow `→` | `1` hit, line 271, the rule that forbids it | 1 mention | PASS |
| 52 | this-document `§N.M` refs resolving | `[]` unresolved; `11.5`, `15.3`, `28`, `6.3` resolve externally (C² rev-6 and the design record) | `[]` | PASS |
| 53 | unfilled-work marker tokens (`TODO/TBD/FIXME/XXX/<<</>>>/{{/}}/LOREM`) | `[]` | `[]` | PASS |
| 54 | headings with no body text (level-aware) | `[]` | `[]` | PASS |
| 54b | headings immediately followed by any heading (naive V-20 reading) | `11` top-level `##` delegating to `###` | — | INFO — see §3.3 |
| 55 | declared angle-bracket placeholders | `<repo-root>`, `<user-home>` (+ `<commit>`,`<n>`,`<path>`,`<sha>` in git-syntax prose) | declared set | PASS |
| 56 | revision-2 `TABLE-CODES` rows | `33` | `33` | PASS |
| 57 | rev-2 → frozen removed codes | `11` (all `OWNER_RULING_*` + `SUPERSESSION_DELTA_INVALID`) | `11` | PASS |
| 58 | rev-2 → frozen added codes | `7` (`AUTHORITY_ECHO_MISMATCH`, `AUTHORITY_CONSUMPTION_NOT_RECORDED`, `ENVELOPE_REFERENCE_NOT_ACCEPTED`, `GATE_COVERAGE_INCOMPLETE`, `RAW_DISCOVERY_RETAINED`, `S8_NOT_RETAINED_EXACTLY`, `SEAL_IDENTITY_HOME_INCOMPLETE`) | `7` | PASS |
| 59 | `33 − 11 + 7` | `29` | `29` | PASS |
| 60 | §13.1 removed-list / added-list text == computed sets | `True / True` | equal | PASS |
| 60b | `7`/`11`/`33` delta counts derived by a named check row | none; `V-11` explicitly “makes no claim about this list” | §3.3 general rule | INFO — see §3.2 |
| 61 | Part 1: superseded sentence absent; revised clause present | `False / True` | `False / True` | PASS |
| 62 | Part 1: rows 12/19/8/10 typed as quoted | `RECORDS_DIGEST / RECORDS_DIGEST / RECORDS_IDENTITY / RECORDS_IDENTITY` | same | PASS |
| 63 | `V-21` subjects: 4 immutable authority blobs match §1; §7.2 authority path resolves at `HEAD` | `c0b665d7…`, `f0d070f6…`, `f6b89017…`, `1454b464…`; ruling blob `8259d48a…` | match | PASS |

---

## 3. Part 3 — new-defect sweep (specifically: what the latest remediation broke)

The latest remediation is `5eef39e8… → ee8ebebb…`. `git diff` shows **exactly four hunks**: §1.1 row 16,
the §3.1 digest-home ¶, §14.3, and the §17 line-budget ¶.

### 3.1 FINDING (material, introduced by the latest remediation) — §14.3 provenance claim is false, and §1 contradicts §14.3

Frozen §14.3 (lines 1137/1148), the hunk the remediation edited:

> `MEASURED` at the **revision-3 spec-writing base** `d6a3b10…`, re-verified unchanged at the **revision-4
> spec-writing base** `7a1f75d9…` and again at the **frozen candidate** … The design-ruling authority path of
> §7.2 **did not exist** at **either** spec-writing base and now **exists at the frozen candidate**,
> **introduced by revision 3's turn**…

Repository bytes refute “did not exist at either spec-writing base”:

```
$ git log --diff-filter=A --format='%H %ci %s' -- docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md
6b4ee26483ccadb399483f039d3901d00740f42a 2026-09-20 16:19:56 +0300 gate0(spec): revision 3 remediation - OD1(a)-only narrowing, durable design ruling, MB-1..13 closure

$ git cat-file -e d6a3b10852dfcaf0ac9cfe6a460152fe809b1cf1:docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md
(absent)                                  # rev-3 spec-writing base  -> claim TRUE here
$ git cat-file -e 7a1f75d92df8e460745134fb5a178f6f07452078:docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md
(present)                                 # rev-4 spec-writing base  -> claim FALSE here
$ git log -1 --format='%ci %s' 7a1f75d92df8e460745134fb5a178f6f07452078
2026-09-20 16:28:44 +0300 gate0(spec): revision 3 remediation closeout - NOT_READY
$ git rev-parse 7a1f75d92df8e460745134fb5a178f6f07452078:docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
7778b5cf57653e9eee1ec102031096c5d9446400   # the revision-3 frozen spec: 7a1f75d9 is the rev-4 base
```

The wave-2 edit changed `at the spec-writing base \`d6a3b10…\`` → `at either spec-writing base`, so it
**introduced** the false clause while correctly fixing the attribution to revision 3’s turn.

The same edit also leaves the document self-contradictory about its own normative design authority:

- §1 authority table, line 42 (unchanged since revision 3): “… **introduced by this revision’s turn**;
  blob and introducing commit recorded forward only by that turn’s run ledger and closeout.” In REVISION 4,
  “this revision’s turn” is revision 4’s turn — false; commit `6b4ee264` is revision 3’s turn.
- §14.3, line 1148 (frozen): “… **introduced by revision 3’s turn** …” — true, and directly contradicting §1.

Why this is material: §1 is the normative authority/scope table and its `State` cell asserts the
introduction turn of the design authority that §2.2/§7.2 make normative for this revision; repository bytes
falsify it. §14.3 is explicitly labelled `MEASURED` and is itself wrong at the revision-4 spec-writing base.
This is the same defect class as this run’s `MB-7` (a base-scoped provenance claim self-falsified by
repository bytes), and it falsifies the document’s own §1 provenance record while leaving the required
“truthful, repository-resolvable provenance” property contradictory. Two independent clauses (`§1` “this
revision’s turn” and `§14.3` “either spec-writing base”) must be corrected before this frozen blob can be
certified. Minimal fix: restore §14.3 to “…did not exist at the **revision-3** spec-writing base
`d6a3b10…` and now exists at the frozen candidate, introduced by revision 3’s turn…”, and correct §1’s
`State` cell from “this revision’s turn” to “introduced by revision 3’s turn”.

### 3.2 Non-blocking observations (no falsified normative statement)

- **§1.1 row 16 over-generalizes.** It claims “the §3.3 echo table … cite[s] the identifier rather than a
  mutable section number”. Observed: 8/12 echo rows cite a `TABLE-*` id; `Conditional nodes` cites §3.2,
  `Sub-stages` cites “the §4.2 sub-stage table”, `Rank groups` cites §4.3, and the table-directory row cites
  §17. §4.2 is in fact part of `TABLE-STAGES` (§17), so the substance holds, but the sentence is not
  literally true of the table.
- **§13.1 delta counts (`seven` added, `Eleven` removed, `thirty-three` rev-2 rows) have no named
  re-deriving check.** I re-derived all three mechanically (33−11+7=29; listed sets match exactly), so no
  stale echo exists, and the counts are explicitly a revision-2/4 comparison rather than a fact derivable
  from one normative table in this document. Disclosed under §3.3’s general rule.
- **V-20’s structural pattern is ambiguous.** Implemented literally (“a heading followed by any heading”),
  it hits the 11 top-level `##` headings that delegate to `###` subsections; implemented level-aware
  (“empty section”), it hits zero. Pre-existing since revision 3, unchanged by this remediation.

### 3.3 Checked edits that did **not** break anything

- §3.1 ¶ — Part 1: `CLOSED`, no contradiction introduced (all mirrored statements re-checked).
- §17 ¶ — the literal “eight stable table identities” was **removed** and replaced by a pointer to the
  directory; §3.3 echo `8` and the actual directory (8 rows) agree, and no count is restated. Net fix.
- §1.1 row 16’s new section list `(§3.1, §3.3, §5.2, §8.4, §12.3, §12.4, §13.1, §14.2, §15, §17)` —
  all ten sections exist.
- No sentence whose subject no longer exists was found: every `S5`/`S6` mention is “removed / not defined”
  (lines 49, 125, 163–164, 202, 282–286, 1309); no `OD-1(b)` executable structure is referenced.
- No scope/coverage statement is stated twice: the only candidate, §12.6’s “The scope of this guarantee is
  the single statement made above; it is not restated here.”, is a meta-pointer (rev-4 addition), not a
  second content statement; the normative privacy rule remains a single statement (§12.4).

### 3.4 Disclosed enforcement-voice items (not a new defect)

Lines 692/881/914 say `P16` / `P25` / `P13` “enforces …”. `§5.1` says a `MACHINE_REQUIRES_TIER1` predicate
“must never be described as **enforced**”, and `V-10`’s expected result is “zero enforcement claims” over its
stated domain (the §5.2 rows). No §5.2 row contains such a claim, so `V-10` can produce its stated result;
the three active-voice sentences are pre-existing (identical in `5eef39e8` and `7778b5cf`) and describe the
predicates’ designed function. Disclosed for the parent’s disposition.

---

## 4. Verdict

**`FX1_BLOCKED`**

Part 1 is `CLOSED` and the Part 2 battery is 85 PASS / 0 FAIL. The block is the single material Part-3
defect in §3.1 above: the frozen §14.3 contains a `MEASURED` provenance claim that repository bytes refute
(“did not exist at either spec-writing base” — the §7.2 authority path exists at the revision-4 spec-writing
base `7a1f75d9`), and §1’s authority table still says the design authority was “introduced by this
revision’s turn” while §14.3 says “revision 3’s turn”. Both are in the frozen blob; the wave-2 edit
introduced the §14.3 clause.

## 5. `NON_ACTIVITY` statement

I edited, staged and committed exactly one file — this memo — on my own lane branch, and pushed nothing.
No other tracked or untracked path was created, modified, deleted or staged. No child agent was spawned. The
frozen subject `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` was read only and
remains at blob `ee8ebebb7ab4ef2dd6fae739a846b5623efb0eff` / sha256
`d294891b7edd97cd03b24610aaad6af372a5f483cfffaffd2abc8753d1a68c46` / 1325 lines. My battery script lives
outside the repository at `/tmp/fx1/battery2.py`.
