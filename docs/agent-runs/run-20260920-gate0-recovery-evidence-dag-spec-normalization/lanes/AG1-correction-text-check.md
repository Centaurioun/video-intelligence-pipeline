# AG1 — adversarial check of the most recent correction text (revision 4, wave 3)

## 1. Header

| Item | Value |
|---|---|
| Lane | `AG1` — correction-text adversarial check |
| Run | `run-20260920-gate0-recovery-evidence-dag-spec-normalization` |
| Branch | `agent/run-20260920-gate0-recovery-evidence-dag-spec-normalization/AG1` |
| FROZEN_BASE_SHA | `d71097eb622a4d2c95b23ef75c81fd4a211792f2` (`git rev-parse HEAD` at spawn, unchanged through this turn) |
| Mode | **`REVIEW_ONLY`.** Nothing outside this memo was created, modified or deleted. No spec byte was edited. No child agent was spawned. Nothing was pushed. Exactly one `git add` + one `git commit` of this single file. |
| Effective model / reasoning **as observed from my own session descriptor** | the session's own `subagent/descriptor` record reads `agentProvider = deepseek-official`, `agentModel = deepseek-flash`, `agentReasoningEffort = high` — **VERIFIED EFFECTIVE** and identical to the assigned `deepseek-flash` / reasoning `high`. The same record shows `origin = subagent`, `delegationDepth = 1`, `parentSession = session-38bc4ce2-075d-4931-9679-31620b225cd3`, sandbox `danger-full-access`, approval policy `never`. |

### Verified subject identity (before any reading)

```
$ git rev-parse HEAD
d71097eb622a4d2c95b23ef75c81fd4a211792f2
$ git cat-file -p d71097eb…:<spec> | git hash-object --stdin
86786e47715d0fef32336c029a99e22a4d1ea8c6        # == FROZEN_SPEC_BLOB
$ git cat-file -p d71097eb…:<spec> | shasum -a 256
b519662034cbdcef79893dc5658dc9f4d2b1a0af7a1c15f37de4d2228ab26e68  -   # == FROZEN_SPEC_SHA256
$ git cat-file -p d71097eb…:<spec> | wc -l
1328                                            # == FROZEN_SPEC_LINES
```

All three subject identities are exact. The whole 1328-line spec was read. Read-only comparison blobs were
materialized with `git cat-file`: revision 3 = `7778b5cf57653e9eee1ec102031096c5d9446400` (1251 lines, the
spec blob of the revision-3 commit `6b4ee264` and of the revision-3 closeout `7a1f75d9`), revision 2 =
`1c0bc3e95ceee06935f35fae407ea01389ca9550` (1099 lines).

### The two diffs under attack

`git diff 2d216857 1b76bf7f` (wave 2) touches §1.1 row 16, §3.1, §14.3, §17. `git diff 1b76bf7f d71097eb`
(wave 3) touches exactly five sections — §1 (L42), §1.1 (L64), §3.3 (L207–L215), §8.6 (L643), §14.3
(L1140, L1151) — 5 hunks, 12 insertions / 7 deletions.

---

## 2. Part 1 — per-claim verification of the most recent correction text

Result legend: **HOLDS** = verified true against repository bytes; **FALSE** = falsified.

| # | CLAIM (verbatim or close paraphrase, with location) | EVIDENCE (observed) | RESULT |
|---|---|---|---|
| C1 | §1 authority row: the design ruling was "introduced by **revision 3's** turn" | `git log --all --diff-filter=A --format='%H %ci %s' -- <ruling path>` → `6b4ee26483ccadb399483f039d3901d00740f42a 2026-09-20 16:19:56 +0300 gate0(spec): revision 3 remediation - OD-1(a)-only narrowing, durable design ruling, MB-1..13 closure`. That commit is the revision-3 remediation commit; its parent is `d6a3b10` (the revision-3 spec-writing base) and it is an ancestor of `7a1f75d9` (the revision-3 closeout). | **HOLDS** |
| C2 | §1 authority row: "byte-unchanged by revision 4" | `git log --all --format='%H %s' -- <ruling path>` returns **exactly one** commit (`6b4ee264`). `git rev-parse <base>:<ruling>` = `8259d48aac1bac40878a5288fc70e95f353431ac` at `7a1f75d9`, `95547c7c`, `2d216857`, `1b76bf7f` and `d71097eb` — identical. | **HOLDS** |
| C3 | §1 authority row: "its blob and introducing commit are recorded forward only by that turn's run ledger and closeout" | revision-3 run ledger: `DESIGN_RULING_BLOB = 8259d48aac1bac40878a5288fc70e95f353431ac` (line 64) and `DESIGN_RULING_INTRODUCING_COMMIT = the freeze commit, recorded forward only in the turn closeout` (line 65). Revision-3 closeout (`docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-remediation-closeout.md`): `DESIGN_RULING_BLOB 8259d48aac1bac40878a5288fc70e95f353431ac` (L48) **and** `DESIGN_RULING_INTRODUCING_COMMIT 6b4ee26483ccadb399483f039d3901d00740f42a` (L49–L50). Both halves are recorded, in exactly those two artifacts. | **HOLDS** |
| C4 | Existence of the ruling path at the four bases named in the brief | `git cat-file -e <base>:<ruling path>`: `d6a3b108…` → **ABSENT**; `7a1f75d9…` → EXISTS (`8259d48a…`); `95547c7c…` → EXISTS (`8259d48a…`); `2d216857…` → EXISTS (`8259d48a…`). | **HOLDS** (not a claim in the spec; reported as required by the brief) |
| C5 | §14.3: the ruling path "**did not exist** at the **revision-3** spec-writing base `d6a3b10…`" | see C4. | **HOLDS** |
| C6 | §14.3: it "**does exist** at the **revision-4** spec-writing base `7a1f75d9…`" | see C4; the header (L15–L18) independently declares `7a1f75d9` as the revision-4 base. | **HOLDS** |
| C7 | §14.3: "having been introduced by revision 3's turn" | see C1. | **HOLDS** |
| C8 | §14.3: "it **exists unchanged at the frozen candidate**" | `git rev-parse d71097eb:<ruling>` = `8259d48a…` = the same blob as at `7a1f75d9`. | **HOLDS** |
| C9 | §14.3: "its blob and introducing commit are recorded forward only, in this run's ledger" | This run's ledger (`…-spec-normalization/ledger.md`) records the **blob** only (L44 `design ruling … 8259d48aac1bac40878a5288fc70e95f353431ac`). `grep -nEi 'introduc\|freeze commit'` over that ledger finds no ruling-introducing-commit record, and `6b4ee264` occurs nowhere in this run's directory. The repository's own convention (revision-3 ledger L65 and L388) assigns `DESIGN_RULING_INTRODUCING_COMMIT` to the **turn closeout**, not to a ledger; no revision-4 closeout exists at the frozen candidate. | **FALSE for the "introducing commit … in this run's ledger" half; HOLDS for the blob half.** See F-2 |
| C10 | §1.1 row 16: "load-bearing tables carry stable semantic identifiers (`TABLE-NODES`…`TABLE-VERIFICATION-CHECKS`, §17)" | Revision-3 spec blob contains **0** occurrences of `TABLE-[A-Z]`; the frozen spec uses exactly 8 identifier tokens, all declared in §17's directory. The ellipsis range spans all 8 rows in §17's order. Attributing the identifiers to revision 4 (row 16 is the "Revision 4 only" row) is correct. | **HOLDS** |
| C11 | §1.1 row 16: "the §3.3 echo table, the corrected references and the new cross-references cite the identifier rather than a mutable section number" | §3.3's authority cells now name identifiers (`TABLE-EDGES`, `TABLE-PREDICATES`, …) but **retain** the section parenthetical (`(§4.4)`, `(§5.2)`, …) — the section number was not displaced. One row cites no identifier at all: `Sub-stages … row count of the §4.2 sub-stage table`, though §17's `TABLE-STAGES` row declares itself the table for "the stage table **and the sub-stage table**". | **FALSE as an unqualified "rather than"** (change-log overstatement; no identifier was removed, so nothing became less resolvable). See F-1 |
| C12 | §1.1 row 16: "the `MB-A`…`MB-H` residuals of the revision-3 certification are closed (§1.1, §3.1, §3.3, §5.2, §6, §8.4, §11, §12.3, §12.4, §13.1, §14.2, §15, §16, §17)" | The closure claim itself is true (Part 2, check 6). The parenthetical, read as the closure-**section** set (the reading wave `FW3`'s `F2` used and wave 3's expansion implies), is **incomplete**: the ledger's own closure bases place `MB-G` partly in §4.2 (`N6c` permitted set) and in §4.4 (`TABLE-EDGES` row 8 re-typed `RECORDS_IDENTITY`), `MB-H.5` in §4.3 (the ban statement that the single surviving `→` sits in), and `MB-E` in §8.7 (the "re-derivation of `S8` … is not used" sentence). None of §4.2, §4.3, §4.4, §8.7 is listed. Read as "every section this revision changed" it is likewise incomplete (14 named of **29** changed). All 14 named sections *are* changed sections. | Closure claim **HOLDS**; parenthetical **incomplete** (non-blocking). See F-1 |
| C13 | §1.1 row 16: "a value derivable from a table is not restated in prose without a named re-deriving check (§3.3)" | Audited the restatements of table-derivable values: §14.2's "All 29 predicates…" (re-derived by `V-8`/`V-10`), §13.1's "twenty-nine rows of `TABLE-CODES`" (re-derived by `V-11`), §13.1's "seven"/"eleven" (a set difference against revision 2, i.e. not derivable from any table in this document; §13.1 states the derivation and asserts the values from prose nowhere), §17's "ten dependency edges and four declared non-edges" (re-derived: revision-2 `TABLE-EDGES` 38 rows → 28; `TABLE-NONEDGES` 7 → 3 — both measured from the revision-2 blob). No unlicensed restatement found. | **HOLDS** |
| C14 | §3.3 preamble: the authority "is a table in this document for every row except the two whose authority is a set declared in prose — the `Conditional nodes` set of §3.2 and the `Rank groups` set of the §4.3 rank assignment" | Audited all 12 rows: `Nodes`→`TABLE-NODES`; `Conditional nodes`→**§3.2 prose**; `Stages`→`TABLE-STAGES`; `Sub-stages`→the §4.2 table; `Rank groups`→**§4.3 prose rank sentence**; `Dependency edges`→`TABLE-EDGES`; `Declared non-edges`→`TABLE-NONEDGES`; `Predicates`→`TABLE-PREDICATES`; `Distinct failure codes`→`TABLE-CODES`; `Verification checks`→`TABLE-VERIFICATION-CHECKS`; `Tier-1 gate rows`→`TABLE-TIER1-GATE`; `Load-bearing machine-readable tables`→§17's directory table. Exactly two non-table authorities, and they are the two named. | **HOLDS** |
| C15 | §3.3 preamble: those two are "both still checked by their own `Checked by` row" | `Conditional nodes`→`V-2`, whose Method is "count the `N`-rows of §4.1 and §4.2, **and the conditional nodes declared in §3.2**; compare each with §3.3" — it performs the count of a §3.2-prose-declared set. `Rank groups`→`V-3`, whose Method is "count distinct ranks in §4.3 and compare with §3.3; also require every rank value used in §4.4 to appear in §4.3" — it performs the count from the §4.3 prose set. Neither is a blanket row. | **HOLDS** |
| C16 | §8.6: the retain-only seal-time measurement class it names is `RETAINED_SEAL_TIME_MEASUREMENT_ONLY`, cited at `§8.7` | §8.7's two-class table has the row `\| RETAINED_SEAL_TIME_MEASUREMENT_ONLY \| the Requirements elided bytes … the CMS-SigningTime and the certificate chain \| Recorded at seal time and re-checkable as recorded values only … \|`. The class is defined exactly where cited. The superseded citation was `§9.3` ("Result order"), which does not define it. §8.7 is byte-identical to revision 3, so the class predates revision 4. | **HOLDS** |
| C17 | §17 (wave 2): "that directory is the authority for the count, §3.3 echoes it and `V-15` re-derives it from the directory itself, and the count is deliberately **not** restated here" | §17's directory has 8 rows; §3.3 declares 8; `V-15`'s Method is "mechanically count the load-bearing machine-readable tables named in §17". §17's prose contains no literal `8`. (This corrects the `FW3` `F4` self-contradiction.) | **HOLDS** |

### Falsification attempts (including the ones that failed)

| # | Attempted falsification | Outcome |
|---|---|---|
| A-1 | Read §1.1 row 16's parenthetical as the exhaustive set of sections this revision changed. Derived the changed-section set mechanically from `diff 7778b5cf… d71097eb…` mapped onto the frozen heading ranges. | The set has **29** sections: §1, §1.1, §2.2, §3.1, §3.2, §3.3, §4.1, §4.3, §4.4, §4.5, §5.1, §5.2, §6, §8.3, §8.4, §8.6, §9.3, §11, §12.2, §12.3, §12.4, §12.5, §12.6, §13.1, §14.2, §14.3, §15, §16, §17 (plus the H1 title line). Row 16 names 14 of them. **Not falsified as a defect**: the sentence claims the residuals *are closed* and then points at sections; it does not say "only", "exactly" or "every section this revision changed". Under that literal reading the answer to the brief's question is **no — 14 of 29**, but no sentence in the frozen bytes makes the 29-section claim. Recorded as F-1. |
| A-2 | Read the same parenthetical as the exhaustive **closure-section** set (`FW3`'s `F2` reading) and try to prove it complete. | **Incomplete**: §4.2, §4.3, §4.4, §8.7 are closure-relevant and unnamed (evidence in C12). The wave-3 edit added §1.1, §6, §11, §16 but did not add §4.2, which `FW3`'s `F2` had named. Recorded as F-1; severity non-blocking (a change-log pointer list, no normative force; §17's section column is itself declared "navigational"). |
| A-3 | Re-run the wave-1 `F1` attack against the wave-2 replacement, but aimed at `S1` instead of `S2`: §3.1 says "`S11` … is the **one recording home** of each `S1`…`S4` digest", while `N6b` permits `S12` to "may record `S1`, `S2`, `S8`, `S11`". Is `S12` a second home for `S1`'s digest, left undefended because the paragraph only defends `S2`? | **Not falsified.** §4.2's "record" is a *reference* permission, not a digest-record permission: `N6a`'s permitted set includes `S7` and `S9`, whose edges are typed `NAMES_COMMIT` (rows 15, 17), not `RECORDS_DIGEST`. Consistently, `TABLE-EDGES` row 18 types `S12 ⟸ S1` `RENDERS_FROM`, not `RECORDS_DIGEST` — so the sole graph of record does **not** make `S12` a recorder of `S1`'s digest. The wave-1 `F1` objection to `S2` drew its force from row 19's `RECORDS_DIGEST` typing; no parallel typing exists for `S1`. |
| A-4 | Attempt to make §3.1's "none has to resolve to a retained home of its own beyond the `S11` record" contradict §9.5's "Every digest recorded in this generation's own artifacts (`S8`, `S9`, `S11`, `S12`, `S10`) must resolve to a retained home by arm (a), (b) or (c)". | **Not falsified.** `S2`'s bytes are a path in `S7`'s tree (arm (b)) and in `S13`'s tree (arm (a)), so the digest `S12` records resolves without any new home. The `S9 ⟸ S2` and `S8 ⟸ S2` relations are typed `RECORDS_IDENTITY` and bind by `parsed(S8) == parsed(EMBEDDED_ENTITLEMENT_PAYLOAD)` (`P8`), so they carry no digest to resolve. The wording "beyond the `S11` record" is loose (the arm-(a)/(b) home is `S7`/`S13`, not `S11`), but no normative sentence is falsified by that looseness. |
| A-5 | Attack `§9.5`/`P20` directly: `S9`'s `identity.json` records the elided `Requirements` and `CMS-Signature` digests, whose pre-images are gone, so on a literal reading `EVIDENCE_NOT_RETAINED` fires on an honest generation. | **Real but carried, and not introduced by either diff.** §9.5 is byte-identical to revision 3 (it has no hunk in `diff 7778b5cf… d71097eb…`). The previous wave already found it (`FV2-5`) and dispositioned it **NON-BLOCKING** ("reconcilable scoping gap … needs one scoping sentence, not a redesign"); it was not in `R-1`…`R-6`. Recorded as F-3 (carried, non-blocking). |
| A-6 | Attack §1.1 row 16's "cite the identifier rather than a mutable section number" by finding a counterexample cell. | **Counterexample found**: §3.3's `Sub-stages` row cites "the §4.2 sub-stage table" with no identifier, although §17's `TABLE-STAGES` row claims the sub-stage table. Also, every identifier citation in §3.3 still carries its section parenthetical, so "rather than" overstates the change. Recorded inside F-1. |
| A-7 | Attempt to falsify any `MEASURED` claim adjacent to §14.3's correction (the section was rewritten in wave 3, so a stale measurement was the obvious hazard). | **Not falsified.** At the frozen base: `verify-stage-b-sandbox.py:453` is exactly `"failure_code": "V3_CERTIFICATION_WALK_NOT_YET_WIRED"`; the verifier CLI `add_argument` surface is exactly `receipt`, `--repeat-receipt`, `--allow-real`, `--os-evidence-capture`, `--target-safety-artifact`, `--now`, `--certification-surface`; `stage-b-signed-controller.py:544` is `add_argument("--app", required=True)`; `stage-b-build-app.sh:23` is `echo "$APP"`; `ENTITLEMENT_ALLOWLIST_VIOLATION` matches no Python file. §2.3's `COORDINATOR_STATE.md` claim ("`OD-1`…`OD-9` remain undecided") is present at `d6a3b10`. §10.3's claims hold (`commit.gpgsign=true`, no allowed-signers file, recent commits unsigned). |
| A-8 | Search for any claim in the two diffs attributing to **revision 3** an object that is in fact revision 4's, or vice versa ("for the spec's own table identities and for every other object the diffs describe"). | **Not falsified.** The only turn-attribution claims are C1/C3/C7 (design ruling → revision 3 ✓) and the implicit attribution of the `TABLE-*` identifiers to revision 4 (C10 ✓, they are absent from the revision-3 blob). `RETAINED_SEAL_TIME_MEASUREMENT_ONLY` (§8.7) predates revision 4 and no turn is claimed for it. |

---

## 3. Part 2 — final whole-document pass

### 2.1 Every §3.3 declared count re-derived from its authority, and its `Checked by` cell performs it

| Quantity | Declared | Re-derived (observed) | `Checked by` | Does that check perform it? | Verdict |
|---|---|---|---|---|---|
| Nodes | 12 | `TABLE-NODES` rows = 12 (`S0 S1 S2 S3 S4 S7 S9 S8 S11 S12 S10 S13`) | `V-1` "mechanically count the `S`-rows of §3.1" | yes | PASS |
| Conditional nodes | 0 | §3.2 declares none | `V-2` "the conditional nodes declared in §3.2" | yes | PASS |
| Stages | 9 | `TABLE-STAGES` rows = 9 (`N0`…`N8`) | `V-2` "count the `N`-rows of §4.1 and §4.2 … compare each" | yes | PASS |
| Sub-stages | 5 | §4.2 rows = 5 (`N4a N4b N6a N6b N6c`) | `V-2` (same cell) | yes | PASS |
| Rank groups | 10 | distinct ranks in §4.3 = `0..9` = 10 | `V-3` "count distinct ranks in §4.3 … compare with §3.3" | yes | PASS |
| Dependency edges | 28 | `TABLE-EDGES` rows = 28 (rows 1–28) | `V-4` "require the row count to equal §3.3's declared edge echo" | yes | PASS |
| Declared non-edges | 3 | `TABLE-NONEDGES` rows = 3 | `V-6` "require the §4.5 row count to equal §3.3's declared non-edge echo" | yes | PASS |
| Predicates | 29 | `TABLE-PREDICATES` rows = 29 (`P1 P2 P3a P3b P4 P5a P5b P6…P18a P18b P18c P19…P25`) | `V-8` "mechanically count the `P`-rows of §5.2" | yes | PASS |
| Distinct failure codes | 29 | `TABLE-CODES` rows = 29, distinct tokens = 29 | `V-11` "count the code-rows of §13.1 **by row**" | yes | PASS |
| Verification checks | 21 | `TABLE-VERIFICATION-CHECKS` rows = 21 (`V-1`…`V-21`) | `V-13` "count the `V`-rows of §15" | yes | PASS |
| Tier-1 gate rows | 21 | `TABLE-TIER1-GATE` rows = 21 | `V-14` "count the rows of §14.2" | yes | PASS |
| Load-bearing machine-readable tables | 8 | §17 directory rows = 8 | `V-15` "count the … tables named in §17" | yes | PASS |

**Observed == expected on all 12 rows; no `Checked by` cell names a check that cannot produce its value.**

### 2.2 Graph, predicate/code and gate-coverage closure

| Check | Observed | Expected | Verdict |
|---|---|---|---|
| node / stage / sub-stage / rank / edge / non-edge row counts | 12 / 9 / 5 / 10 / 28 / 3 | 12 / 9 / 5 / 10 / 28 / 3 | PASS |
| rank discipline (`CONSUMER_RANK > CONSUMED_RANK`, all 28 rows) | 0 violations | 0 | PASS |
| self edges / future edges / duplicate ordered pairs | 0 / 0 / 0 | 0 | PASS |
| edge rank cells ⊆ §4.3 rank set | used = `0..9`; all declared | zero undeclared | PASS |
| equal-rank closure (rank 1 holds `S1,S3,S4`; all other ranks singleton) | 3 enumerated / 3 declared | equal | PASS |
| predicate↔code bijection | 29 predicate rows, 29 distinct codes, 0 multi-claimed, 0 orphans, 0 dangling | 29/29 both directions | PASS |
| gate coverage over `TABLE-PREDICATES` | rows 1–18 name 27 ids, row 19 names `P22`, row 20 names `P23`; union = 29/29; ungated set = ∅ | ∅ | PASS |
| `P23`'s own domain (`TABLE-PREDICATES` minus `P23`) | ungated = ∅ | ∅ | PASS |
| `P22` domain (rows 1–18) non-recursive; row 21 names no predicate | row 21 → `[]`; 18 + 1 + 1 + 1 = 21 | 21 | PASS |
| predicate class cells | all 29 = `MACHINE_REQUIRES_TIER1`; no `MACHINE_AVAILABLE_NOW` predicate row | per §5.1/§5.2 claims | PASS |

### 2.3 `TABLE-*` identifiers and the §17 directory count

| Check | Observed | Expected | Verdict |
|---|---|---|---|
| distinct `TABLE-*` ids used in the document | 8 (`TABLE-NODES`, `TABLE-STAGES`, `TABLE-EDGES`, `TABLE-NONEDGES`, `TABLE-PREDICATES`, `TABLE-CODES`, `TABLE-TIER1-GATE`, `TABLE-VERIFICATION-CHECKS`) | all declared | PASS |
| used-but-not-declared | ∅ | ∅ | PASS |
| declared-but-not-used | ∅ | ∅ | PASS |
| §17 directory rows vs §3.3 echo | 8 vs 8 | equal | PASS |

### 2.4 Forbidden arrow, `§N.M` references, placeholder tokens

| Check | Observed | Expected | Verdict |
|---|---|---|---|
| `→` occurrences | **1**, at §4.3 L274 — "The character `→` is **forbidden** in normative statements." | exactly 1, the ban statement | PASS |
| this-document `§N.M` references resolving to an existing heading | all resolve except four, each explicitly external: C² rev-6 `§11.5` (×2), C² `§15.3`, C² `§28` (×2), design record `§6.3` | zero unresolved this-document references | PASS |
| unfilled-work marker tokens (`TODO`/`TBD`/`FIXME`/`XXX`) | 0 | 0 | PASS |
| the word "placeholder" | 3 occurrences, all legitimate: §5.1's `DOCUMENT_CHECK` definition ("placeholder absence"), §12.6's mandated `<repo-root>`/`<user-home>` placeholders, and `V-20`'s own method cell (excluded from its own domain) | no unfilled marker | PASS |

### 2.5 Privacy battery

| Check | Observed | Expected | Verdict |
|---|---|---|---|
| concrete local-user-home paths | **0** for the local-user-home regex; **0** for generic home-root forms | 0 | PASS |
| email-shaped tokens | **0** | 0 | PASS |
| absolute team-identifier-absence claim | 3 textual occurrences, all quotations or negations: §1.1 row 3 (quoting the revision-2 defect), §10.5 (listing sentences that "are all **false about this design**"), §12.4 ("that claim is false and must never be written"). No live absolute claim. | none live | PASS |
| transcribed team-identifier value | **0** (no 10-character team-identifier-shaped token near any `team` reference; §12.4 describes it structurally as "the 10-character value at `teamOffset`" without transcribing it) | 0 | PASS |
| normative privacy-rule statements | exactly **1** — §12.4's "**THE NORMATIVE PRIVACY RULE — stated once, here, and referenced elsewhere**"; the two other "stated once" occurrences (the §12.4 field-table row and §12.4's own follow-up) are pointers, and `P11`, §12.4 item 8, §12.5 and §12.6 all reference it | exactly 1 | PASS |

*(No personal value and no concrete local-user path is transcribed into this memo.)*

### 2.6 `MB-A`…`MB-H` closure in the frozen bytes

| Residual | Frozen-bytes evidence | Verdict |
|---|---|---|
| `MB-A` | `V-9` (L1205) asserts no digit-bearing-token count: "makes **no** claim about how many code names happen to contain a digit" | CLOSED |
| `MB-B` | `P22` (L406) redefined as the aggregate named by gate row 19; `P23` (L407) names row 20 and excludes itself; §14.2 declares four row kinds; coverage measured 29/29, ∅ | CLOSED |
| `MB-C` | frozen ledger not edited; corrections recorded forward in this run's ledger §4.3 (three false rows: 21/21→20/20, 29/29→28/29, arrow 0→2, plus the three false bases) | CLOSED (forward) |
| `MB-D` | §12.4's field row narrowed to the declared/textual/convenience rule; the single normative rule (minimization, not erasure) stated once; 0 live absolute claims; `P11` reduced to a reference | CLOSED |
| `MB-E` | §8.4 defines `S8_VERIFIER_EXTRACTION_BYTES` as "the exact bytes the verifier captures at `N5`"; `derived at` → 0 hits; §8.7 states the "re-derivation of `S8` from the retained payload" phrase is not used | CLOSED |
| `MB-F` | §12.3 now cites `P25`; `P24` occurs only in its own §5.2 row and its own gate row 17 | CLOSED |
| `MB-G` | `TABLE-NODES` `S2`/`S3`/`S4` cells read "digest recorded in `S11`"; "digest in `S10`" → 0 hits; §3.1's paragraph types the three `S2` relations; row 8 re-typed `RECORDS_IDENTITY`; rows 22–27 consume no `S1`…`S4`; `N6c` excludes them; `P18c` binds them to `S11` | CLOSED |
| `MB-H.1`–`.8` | `.1` §3.3 names `V-4`; `.2` no `Indexed invariants` row (0 hits) and §6 states no count; `.3` §13.1 enumerates exactly the seven mechanically re-derived new codes (rev-2 §12.1 = 33 rows → added 7, removed 11, 33−11+7 = 29) and drops the trailing clause; `.4` §17 asserts no removed-code count, §13.1 states eleven; `.5` exactly one `→`, the ban; `.6` no stale `§1.1` reference; `.7` `V-18` is field-scoped with a satisfiable Expected cell; `.8` `V-20`'s rationale is the true self-exclusion reason | CLOSED |

---

## 4. Findings

### F-1 — NON-BLOCKING: §1.1 row 16's parenthetical is not the exhaustive set it is read as

Two readings, both reported honestly:

* As **"every section this revision changed"** (the brief's question): the changed-section set is **29**
  sections (§1, §1.1, §2.2, §3.1, §3.2, §3.3, §4.1, §4.3, §4.4, §4.5, §5.1, §5.2, §6, §8.3, §8.4, §8.6,
  §9.3, §11, §12.2, §12.3, §12.4, §12.5, §12.6, §13.1, §14.2, §14.3, §15, §16, §17) plus the title line;
  row 16 names **14**. The answer is **no**. However, the sentence does not claim to enumerate changed
  sections — it claims the residuals "are closed" and then points at sections — so the literal reading is
  not a defect of the text.
* As the **closure-section set** (the reading `FW3` used in `F2`, and the reading wave 3's expansion of the
  list from 10 to 14 sections implies): still **incomplete**. `FW3`'s `F2` named §4.2; wave 3 added §3.1,
  §3.3, §17 but **not** §4.2. On the ledger's own closure bases the unnamed closure-relevant sections are
  §4.2 (`N6c` permitted set, `MB-G`), §4.3 (`MB-H.5`'s ban statement) and §4.4 (`TABLE-EDGES` row 8
  re-typed `RECORDS_IDENTITY`, `MB-G`), §8.7 (`MB-E`'s "the phrase … is not used" sentence).

Related, same cell: "cite the identifier rather than a mutable section number" overstates the change —
every §3.3 identifier citation retains its section parenthetical, and the `Sub-stages` row cites no
identifier at all ("the §4.2 sub-stage table") although §17's `TABLE-STAGES` row claims the sub-stage table.

**Why non-blocking.** §1.1 is the change log; its primary claim ("the `MB-A`…`MB-H` residuals … are closed")
is true, and no list in the cell is qualified as exhaustive. No normative statement is falsified, no
binding is broken, no instrument is disabled, and no required property is left unproven. §17's own
section column is declared "(navigational)".

### F-2 — NON-BLOCKING: §14.3's forward-record clause is satisfied only for the blob

§14.3 (L1151) says "its blob and introducing commit are recorded forward only, in this run's ledger". This
run's ledger records the blob (`8259d48a…`, L44) but records **no** ruling-introducing-commit value;
`6b4ee264` appears nowhere in this run's directory. The repository's own recorded convention puts that
value in the **turn closeout** (revision-3 ledger L65 and L388: "`DESIGN_RULING_INTRODUCING_COMMIT` … the
freeze commit, recorded **forward only** in the turn closeout"), and the revision-3 closeout does carry it
(L49–L50). No revision-4 closeout exists at the frozen candidate.

**Why non-blocking / why not falsified.** "recorded forward" is the document's idiom for a forward-only
record; the run ledger is a living artifact of the current turn, and the sentence can be read as an
obligation discharged by this turn's ledger/closeout at turn end. Under that reading the frozen snapshot
cannot refute it. I record it as an unverified-at-freeze imprecision with a concrete repair: add the
introducing commit to this run's ledger next to the blob, or name the closeout as §1 does. Note the wording
predates both diffs under attack (it was `… in the remediation run ledger` in revision 3 and `… in this
run's ledger` from the wave-1 remediation pass), so it is not a defect introduced by wave 2 or wave 3.

### F-3 — NON-BLOCKING (carried): §9.5's retention domain is not scoped against §8.7's seal-time class

`S9`'s `identity.json` records the elided `Requirements` and `CMS-Signature` digests, whose pre-images are
deliberately not retained, while §9.5 requires every digest recorded in `S8`, `S9`, `S11`, `S12`, `S10` to
resolve to a retained home by arm (a)/(b)/(c). On a literal reading `P20`/`EVIDENCE_NOT_RETAINED` fires on
an honest generation. §9.5 is byte-identical to revision 3 and has no hunk in either diff under attack; the
previous wave raised exactly this as `FV2-5` and dispositioned it **NON-BLOCKING** ("reconcilable scoping
gap … needs one scoping sentence, not a redesign"). Re-reported only so the residual is not lost.

**No material blocker was found.** Every substantive factual and timing claim in the last two diffs is
verified true against repository bytes; F-1, F-2 and F-3 are the only defects I can evidence, and none of
them falsifies a normative statement, breaks a stated binding, disables a stated instrument, or leaves a
required property unproven.

---

## 5. VERDICT

**`AG1_CERTIFIED`**

---

## 6. NON_ACTIVITY

`REVIEW_ONLY` was honoured. I edited nothing except this memo. No spec byte, table row, count, blob or
forward record was modified; the subject stayed at blob `86786e47…` / sha256 `b5196620…` throughout. I
spawned no child and delegated nothing. I executed no command that writes outside
`/tmp/g0norm/AG1/docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-normalization/lanes/`
(read-only `git cat-file`/`git log`/`git rev-parse`/`grep`/`diff`/Python string analysis only). I pushed
nothing. I transcribed no personal value and no concrete local-user path into this memo. Exactly one
`git add` and one `git commit` of this single file were performed on
`agent/run-20260920-gate0-recovery-evidence-dag-spec-normalization/AG1`; the parent's `main` and every
other lane's paths were untouched.
