# FX2 — Final adversarial verification lane

- **Lane:** `FX2` (final adversarial verification).
- **Frozen base SHA:** `1b76bf7f70a9f8e99698794ad5c307ab6acc2b99`.
- **Branch:** `agent/run-20260920-gate0-recovery-evidence-dag-spec-normalization/FX2`.
- **Effective model / reasoning (observed from my own session descriptor):** session record
  `{"type":"subagent/descriptor", ... "agentProvider":"deepseek-official","agentModel":"deepseek-flash","agentReasoningEffort":"high"}`
  — i.e. `deepseek-flash` / `high`, matching the assigned `deepseek-flash` / reasoning `high`.
  Also observed from the same descriptor: `origin: "subagent"`, `delegationDepth: 1`,
  `parentSession: session-38bc4ce2-…`, sandbox `danger-full-access`.
- **Mode:** `REVIEW_ONLY`. I edited nothing except this memo. One `git add` + one `git commit` of this
  single file, on this lane's branch. **Nothing was pushed. No child was spawned.**
- **Verified subject identity** (`docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`):
  - blob `git rev-parse HEAD:<path>` = `ee8ebebb7ab4ef2dd6fae739a846b5623efb0eff` — equals `FROZEN_SPEC_BLOB`.
  - `shasum -a 256` = `d294891b7edd97cd03b24610aaad6af372a5f483cfffaffd2abc8753d1a68c46` — equals `FROZEN_SPEC_SHA256`.
  - `wc -l` = `1325` — equals `FROZEN_SPEC_LINES`.
- **Superseded blobs used for diffing** (all resolve as `blob`): revision-3 `7778b5cf…` (1251 lines, header
  `REVISION 3`, 0 × `TABLE-NODES`); revision-4 first freeze `155c981e…` (1306 lines, header still
  `REVISION 3`); revision-4 second freeze `5eef39e8…` (1320 lines). The **last two edits** are
  `155c981e… → 5eef39e8…` (commit `2d216857`, `R-1`…`R-6`) and `5eef39e8… → ee8ebebb…` (commit `1b76bf7f`,
  wave-2 `F1` + non-blocking items).

## ATTACKS

| ID | TARGET | ATTEMPTED FALSIFICATION | EVIDENCE | RESULT |
|---|---|---|---|---|
| `A-1` | New §3.1 digest-home paragraph (final lines 183–192) vs `TABLE-EDGES` (all 28 rows), `N6a`/`N6b`/`N6c`, `P14`/`P15`/`P18c`, §9.5, §9.6 | Quote every sentence's claim against the sole graph of record and the permitted-record sets; specifically test the new clause "the `S12 ⟸ S2` `RECORDS_DIGEST` edge, whose value is the one already recorded in `S11`" and "None of the three records a *new* `S2` digest" | `TABLE-EDGES` row 12 = `S11⟸S2 RECORDS_DIGEST`, row 19 = `S12⟸S2 RECORDS_DIGEST`, rows 8/10 = `S9⟸S2`/`S8⟸S2 RECORDS_IDENTITY`; `N6b` (line 261) "may record `S1`, `S2`, `S8`, `S11`"; `N6c` (line 262) admits `S0,S7,S8,S9,S11,S12` and excludes `S1`…`S4`; `P18c` (line 399) "`S11` records each anchored input's digest"; a digest is a function of `S2`'s single frozen bytes, so `S11` and `S12` cannot hold different `S2` digest values; §9.5/P20 resolution of `S12`'s `S2` digest holds under arm (a) because `S2`'s path is retained in `S13`'s tree | **NOT FALSIFIED.** The superseded false clause ("none of them is a recorded digest of `S2` in its own right", `F1`) is gone; the replacement is consistent with the graph and the permitted sets |
| `A-2` | New §3.1 statement vs the **superseded revision-3** text of the same rule (rev-3 line 22–23: "…records them in `S11`. `S8`, `S9` and `S11`/`S12` are recorded in `S10`.") | Decide whether the change is stronger / weaker / differently scoped, and whether it is a fix or a wording dodge leaving the model inconsistent | rev-3's own `TABLE-NODES` cells for `S2`/`S3`/`S4` read "digest in `S10`" while the rev-3 paragraph was silent; rev-4 corrected the cells to "digest recorded in `S11`" and the paragraph now adds the exclusivity rule. The final text does not deny any table row; it reclassifies the `S12` record as a same-value "name" | **NOT FALSIFIED — it is a fix, not a dodge.** The new statement is *stronger* than rev-3's (explicit single-valued home) and *true* where rev-3's supporting cells were false (`MB-G`). Under the digest-is-a-function reading the model is consistent; the residual looseness (calling `S12` a "name" while its edge type is `RECORDS_DIGEST`; attributing the `S9⟸S2` binding to `P8`, which textually binds `S8`↔embedded payload) is imprecision, not a falsifiable contradiction |
| `A-3` | §14.3 base statement (final line 1137) | Verify "did not exist at **either** spec-writing base" and "introduced by revision 3's turn" against git, at both named bases | Header (lines 15–18) names the two spec-writing bases: rev-3 = `d6a3b108…`, rev-4 = `7a1f75d9…`. `git cat-file -e d6a3b108:<ruling>` fails (absent), but `git cat-file -e 7a1f75d9:docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md` **succeeds** (blob `8259d48aac1bac40878a5288fc70e95f353431ac`). `git log --oneline -- <ruling>` shows exactly one touching commit, `6b4ee264` ("revision 3 remediation…"), and `git merge-base --is-ancestor 6b4ee264 7a1f75d9` succeeds. The same blob is present at `HEAD` | **MATERIAL DEFECT FOUND** (`FX2-1`) |
| `A-4` | §1 authority table row (final line 42) vs §14.3 and git | Ask whether "introduced by **this revision's turn**" (in a document self-identified as REVISION 4) is true, and whether any other section contradicts it | Line 42: "introduced by this revision's turn; blob and introducing commit recorded forward only by that turn's run ledger and closeout". §14.3 now says the record was "introduced by revision 3's turn". `git log -- <ruling>` = only `6b4ee264`; the ruling blob at `7a1f75d9`, at `95547c7c`, at `47fe6566`, at `2d216857` and at `HEAD` is the *same* `8259d48a…`, so no revision-4 commit introduced or modified it | **MATERIAL DEFECT FOUND** (`FX2-2`) |
| `A-5` | §17 table directory and count (final lines 1279–1302) | Check the directory resolves, that the count is derived and not asserted, and that no sentence restates a count its own rule forbids | Directory rows counted mechanically = **8**; §3.3 echo row (line 229) = `8`, authority "row count of the table directory in §17", checked by `V-15`; §17 no longer contains the literal "eight/8" (the superseded `155c981e`/`5eef39e8` clause "eight stable table identities … deliberately not restated here" is deleted); run battery row `table-directory rows (TABLE- ids) observed=8 expected=8 PASS` | **NOT FALSIFIED.** Completeness against the undefined term "load-bearing machine-readable table" is a definitional matter (e.g. §8.3's projection table and §8.7's two-class table are arguably load-bearing); I could not convert that into a definite falsity, so it is recorded, not charged |
| `A-6` | §1.1 row 16 closure parenthetical (final line 64) | Verify each named section actually changed in the revision-4 delta, and that no changed section where an `MB-A`…`MB-H` residual closed is omitted | Named set `{§3.1, §3.3, §5.2, §8.4, §12.3, §12.4, §13.1, §14.2, §15, §17}` — all ten are in the computed changed-section set of `7778b5cf… → ee8ebebb…`. But `MB-H.5` closed in §8.4 **and §11**, `MB-H.2` in §3.3 **and §6**, `MB-H.6` in §1.1 itself, and `MB-G`'s basis cites §4.2; none of §6, §11, §1.1, §4.2 appears | **NON-BLOCKING DEFECT** (`FX2-3`). The `F2` item raised by wave 2 is only partially closed |
| `A-7` | Global count stability across the last two edits | Re-derive every §3.3 echo independently and diff every counted table between `5eef39e8…` and the frozen blob | Independently parsed row counts: nodes 12, stages 9, sub-stages 5, edges 28, non-edges 3, predicates 29, codes 29, gate rows 21, checks 21, table-directory 8; distinct ranks `0`…`9` = 10; conditional nodes = 0. Byte comparison of the `§3.3` echo table, `TABLE-EDGES`, `TABLE-PREDICATES`, `TABLE-CODES`, `TABLE-TIER1-GATE`, `TABLE-VERIFICATION-CHECKS` and the §17 directory between `5eef39e8…` and `ee8ebebb…` = **identical for all seven**. Run battery against the frozen file: `BATTERY: PASS (0 failures)`, `blob=ee8ebebb…`, `sha256=d294891b…`, `lines=1325`. `P22`/`P23`/`V-10` model unchanged: rows 1–18 name exactly the 27 non-`P22`/`P23` predicates, row 19 `P22`, row 20 `P23`, row 21 none | **NOT FALSIFIED** |
| `A-8` | Untouched section `§8.6` (final line 640) — latent contradiction left by the earlier remediation | Check whether the cross-reference for the retain-only seal-time measurement resolves | `§8.6`: "The CMS blob digest … is retained as a retain-only seal-time measurement **(§9.3)**". `§9.3` is "Result order" (`measurement (S8) ≺ S11 ≺ S12 ≺ S10 ≺ S13`); the `RETAINED_SEAL_TIME_MEASUREMENT_ONLY` class is defined in **§8.7**. The stale reference is present in revision 3 too (rev-3 line 618), so it predates revision 4 | **NON-BLOCKING DEFECT** (`FX2-4`) |
| `A-9` | Untouched section `§3.3` universal claim (final lines 207–210) | Construct a reading under which "**Every count in the table below is a non-normative *echo* of a table in this document**" is false | Two of the twelve echo rows have non-table authorities: "Conditional nodes | 0 | §3.2" (§3.2 is prose) and "Rank groups | 10 | distinct ranks in §4.3" (§4.3's ranks are stated in the prose sentence "**Ranks.** `0`: `S0`. …", not in a table). The same universal claim is verbatim in revision 3, so it is pre-existing | **NON-BLOCKING DEFECT** (`FX2-5`) |
| `A-10` | Deliberate false-reading construction on normative sentences outside the last two edits | Try to make a normative sentence false under a hostile reading | (i) §14.2 "GENERATION B MUST NOT EXECUTE until every row of `TABLE-TIER1-GATE` exists and verifies" — row 21 is `NO`, antecedent unmet, sentence holds. (ii) §12.6 "No other sentence … states, narrows or widens that scope" — the historical-residual paragraph scopes *out* documents that are outside the scope sentence's list, i.e. clarifies, does not narrow. (iii) §3.1's "one recording home" vs `TABLE-EDGES` row 19 — resolved by the paragraph's own same-value rule (see `A-1`) | **NOT FALSIFIED** |
| `A-11` | §14.3's remaining `MEASURED` claims at all three states (`d6a3b108`, `7a1f75d9`, frozen) | Re-read each cited file/line at each state | `scripts/verify-stage-b-sandbox.py:453` = `"failure_code": "V3_CERTIFICATION_WALK_NOT_YET_WIRED"` at all three; verifier CLI `add_argument` surface = `receipt`, `--repeat-receipt`, `--allow-real`, `--os-evidence-capture`, `--target-safety-artifact`, `--now`, `--certification-surface` at all three; `scripts/stage-b-signed-controller.py:544` = `parser.add_argument("--app", required=True)` at all three; `scripts/stage-b-build-app.sh:23` = `echo "$APP"` at all three; `git grep -c ENTITLEMENT_ALLOWLIST_VIOLATION HEAD -- '*.py'` → no file; `scripts/target-safety-validate.py:123-128` C07 takes a caller-supplied `inventory_path` and returns `_not_observed(..., "SIGNED_BUNDLE_NOT_PRESENT")` when `None`; the preserved fixture's `CodeResources` (2200 B) parses to `files={}` and `files2={}` | **NOT FALSIFIED** (except the ruling-path clause, `FX2-1`) |
| `A-12` | Privacy battery on the frozen subject | Scan for the local-user-path class and the email class | `grep -nE '/Users/[A-Za-z0-9._-]+\|/home/[A-Za-z0-9._-]+' <spec>` → **0**; email-shape regex → **0**; run battery reports `concrete local-user paths observed=0`, `email-shaped tokens observed=0`, `team-identifier value transcribed observed=0` | **NOT FALSIFIED** |

## Findings

### `FX2-1` — **SEVERITY: MATERIAL**

**DEFECT.** §14.3 asserts, inside its `MEASURED` sentence, that the design-ruling authority path "**did not
exist** at **either** spec-writing base". That is false for the revision-4 spec-writing base `7a1f75d9…`:
the authority record already exists there. The same sentence also states that the §14.3 measurements were
"re-verified unchanged at the **revision-4 spec-writing base** `7a1f75d9…`", so the stated read-only
instrument cannot produce the stated result at the base it names — the clause is both factually false and
self-inconsistent with its own verification claim. The clause was introduced by the **last edit** (commit
`1b76bf7f`, blob `ee8ebebb…`): the superseded `5eef39e8…` text named only the revision-3 base
(`d6a3b10…`), where non-existence is true.

**LOCATION.** `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` §14.3, frozen
line 1148; introduced by commit `1b76bf7f70a9f8e99698794ad5c307ab6acc2b99`.

**EVIDENCE.**
- Header, frozen lines 15–18: "revision 4 was written against base `7a1f75d92df8e460745134fb5a178f6f07452078`;
  revision 3 was written against `d6a3b10852dfcaf0ac9cfe6a460152fe809b1cf1`."
- `git cat-file -e 7a1f75d9:docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md`
  **succeeds**; the blob is `8259d48aac1bac40878a5288fc70e95f353431ac`.
- `git cat-file -e d6a3b108:<same path>` → `fatal: path … exists on disk, but not in 'd6a3b108'`.
- `git log --oneline -- <ruling path>` → the single commit `6b4ee264` ("revision 3 remediation - OD-1(a)-only
  narrowing, durable design ruling, MB-1..13 closure"); `git merge-base --is-ancestor 6b4ee264 7a1f75d9`
  succeeds, and the ruling blob is byte-identical at `7a1f75d9`, `95547c7c`, `47fe6566`, `2d216857` and `HEAD`.
- `git diff 5eef39e8… ee8ebebb…` shows the clause change: `-… did not exist at the spec-writing base
  d6a3b10… and now exists at the frozen candidate, introduced by this revision's turn`
  `+… did not exist at either spec-writing base and now exists at the frozen candidate, introduced by
  revision 3's turn`.

### `FX2-2` — **SEVERITY: MATERIAL**

**DEFECT.** §1's authority table states the durable design-authority record was "introduced by **this
revision's turn**". In a document whose own first line and header declare it `REVISION 4`, "this revision's
turn" is revision 4's turn. Git shows the record was introduced by revision 3's turn (`6b4ee264`) and that
no revision-4 commit modified it — so the cell is false, and it directly contradicts §14.3's corrected
statement that the record was "introduced by revision 3's turn". This is the same defect class the earlier
waves treated as material (`MB-G`, `F1`): prose/table text contradicting the repository facts. The cell was
carried forward untouched through the revision-4 normalization, which fixed the identical fact in §14.3 but
left the §1 cell stale.

**LOCATION.** `…-gate0-recovery-evidence-dag-design.md` §1 authority table, frozen line 42.

**EVIDENCE.**
- Frozen line 42: "… | introduced by this revision's turn; blob and introducing commit recorded forward only
  by that turn's run ledger and closeout |".
- Frozen line 1148 (§14.3): "… introduced by revision 3's turn; its blob and introducing commit are recorded
  forward only, in this run's ledger."
- `git log --oneline -- docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md` →
  exactly one commit, `6b4ee264` (revision 3's turn); the blob at revision-4's base and at `HEAD` is
  unchanged (`8259d48a…`), so revision 4's turn neither introduced nor touched it.
- The two cells cannot both be true; git falsifies the §1 cell.

### `FX2-3` — **SEVERITY: NON-BLOCKING**

**DEFECT.** §1.1 row 16's closure parenthetical remains incomplete (wave-2 `F2` only partly closed). It lists
`§3.1, §3.3, §5.2, §8.4, §12.3, §12.4, §13.1, §14.2, §15, §17`; the `MB-H` composite's closures also landed
in §11 (`MB-H.5`'s arrow fix), §6 (`MB-H.2`'s count restatement removal) and §1.1 itself (`MB-H.6`), and
`MB-G`'s basis cites §4.2.

**LOCATION.** §1.1 row 16, frozen line 64.

**EVIDENCE.** Changed-section set of `7778b5cf… → ee8ebebb…` includes §6, §11 and §1.1; every section named
in the parenthetical is in that set (so no dangling reference), but the omitted sections are exactly where
the corresponding `MB-H` sub-items are recorded in the ledger §9.1 (`MB-H.2` → §3.3/§6; `MB-H.5` → §8.4/§11;
`MB-H.6` → §1.1).

### `FX2-4` — **SEVERITY: NON-BLOCKING**

**DEFECT.** §8.6 points the retain-only seal-time measurement at "§9.3". §9.3 is "Result order"; the
classification is defined in §8.7's `RETAINED_SEAL_TIME_MEASUREMENT_ONLY` table. Untouched by the last two
edits and pre-existing (rev-3 line 618 carries the same text).

**LOCATION.** §8.6, frozen line 640.

**EVIDENCE.** `### 9.3 Result order` (frozen line 689); `### 8.7 Elided members, and the two-class
re-verifiability statement` (frozen line 647) contains the `RETAINED_SEAL_TIME_MEASUREMENT_ONLY` row naming
"the `CMS-Signature` elided bytes and their digest". The run battery's `unresolved this-document §N.M refs`
check returns `[]` because it verifies existence only, not target correctness.

### `FX2-5` — **SEVERITY: NON-BLOCKING**

**DEFECT.** §3.3's universal claim "**Every count in the table below is a non-normative *echo* of a table in
this document**" is false for two of its twelve rows: "Conditional nodes | **0** | §3.2" echoes a prose
declaration, and "Rank groups | **10** | distinct ranks in §4.3" echoes the prose "**Ranks.** `0`: `S0`. …"
sentence, not a table.

**LOCATION.** §3.3, frozen lines 207–210 and 219/222.

**EVIDENCE.** §3.2 contains no table ("**This revision declares no conditional node.**" is prose); §4.3's
rank assignment is a prose sentence below the notation-law table. Both rows' `Checked by` instruments
(`V-2`, `V-3`) correctly count the prose declarations, so the values are right; only the word "table" in the
universal sentence is over-broad. Verbatim in revision 3, so not introduced by revision 4.

## VERDICT

`FX2_BLOCKED`

Driving blockers: `FX2-1` (material — a false `MEASURED` base claim in §14.3, introduced by the last edit,
that the named read-only re-verification instrument cannot produce) and `FX2-2` (material — §1's authority
cell contradicts §14.3 and git on which turn introduced the design-authority record). `FX2-3`–`FX2-5` are
non-blocking and are recorded for the record, not charged as blockers. The §3.1 digest-home paragraph that
wave 2 froze on (`F1`) is **fixed** — I could not falsify it against `TABLE-EDGES`, the permitted-record
sets, `P8`/`P14`/`P15`/`P18c` or §9.5/§9.6. All twelve declared counts are stable and independently
re-derived; no counted table moved in the last two edits.

## NON_ACTIVITY

`REVIEW_ONLY` was honoured. Exactly one path was created or modified by this lane:
`docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-normalization/lanes/FX2-final-adversarial.md`.
The frozen subject `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`, the run
ledger, all other lane memos and every other tracked file were left byte-unchanged (`git status --porcelain`
was empty before this memo was written). Exactly one `git add` and one `git commit` of that single file were
run, on this lane's own branch; **nothing was pushed**. No child agent, workflow, background job or
replacement server was started. All reads and script runs were read-only and local: `git cat-file`/`git
diff`/`git log`/`git grep` against the worktree object database, the run's own `battery.py` re-run against
the frozen file, and `plistlib` parsing of the preserved fixture in the main checkout (read-only). No
implementation, build, sign, probe, install, download, network egress, model download or protected-media
access occurred. The fixture and ruling reads used repository-relative paths; **no concrete local-user path
and no personal value was transcribed into this memo** (verified: 0 hits on the local-user-path and email
patterns within this file).
