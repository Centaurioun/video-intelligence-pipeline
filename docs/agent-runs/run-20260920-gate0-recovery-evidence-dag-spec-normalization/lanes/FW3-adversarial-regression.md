# Lane FW3 — adversarial regression hunt on the revision-4 remediation (`R-1`…`R-6`)

**Lane:** FW3 (wave-2 adversarial certifier; regression hunt on the remediation *result*, not a re-review
of the whole document)
**Frozen base SHA:** `2d21685795822c23157a234614d7d5bf0245ff2e`
**Branch:** `agent/run-20260920-gate0-recovery-evidence-dag-spec-normalization/FW3`
**Worktree:** `/tmp/g0norm/FW3`
**Effective model / reasoning, observed from this lane's own session descriptor:** the harness record for
this session's `subagent/descriptor` names provider `deepseek-official`, model **`deepseek-flash`**,
reasoning effort **`high`** (read from the lane's own persisted session descriptor, not from the spawn
contract text; no self-escalation and no self-de-escalation was performed).
**MODE: `REVIEW_ONLY`.** This lane edited exactly one path — this memo — and ran exactly one
`git add` + one `git commit` of that single file on its own branch. No push. No subagents/children were
spawned. No implementation, build, signing, probe, install, download, network request or protected-media
access. Every command below is read-only; the only writes are to scratch materializations under `/tmp/fw3/`
and to this memo.

## Verified subject identity (re-derived, not transcribed)

```
$ git rev-parse 2d216857...:docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
5eef39e8526d7b3b08cae969d5a843ae1a1fc785
$ git cat-file -p 5eef39e8526d7b3b08cae969d5a843ae1a1fc785 | shasum -a 256
7b0f62b424b7e73438ae9c8eca4a6ee6f021195e352ff8b23c1a7a968ac22b5c  -
$ git cat-file -p 5eef39e8526d7b3b08cae969d5a843ae1a1fc785 | wc -l
1320
$ git diff --stat 155c981e849fd09525917e09b3e0c0592408923b 5eef39e8526d7b3b08cae969d5a843ae1a1fc785
 ... 1 file changed, 57 insertions(+), 43 deletions(-)
```

All three subject-identity values equal the brief's `FROZEN_SPEC_BLOB` / `FROZEN_SPEC_SHA256` /
`FROZEN_SPEC_LINES`. Comparison objects were materialized read-only with `git cat-file -p`:
`155c981e…` = 1306 lines (revision-4 first draft; its header still self-identified as REVISION 3);
`7778b5cf…` = 1251 lines, sha256 `763931056aea14d35a6106e6f29155f42bbab0b40e9c0a54471c776372875179`
(revision 3); `1c0bc3e9…` = 1099 lines, sha256
`37ad082bd3eeca08803e0d726db87264151a3dfc6063daa64d363cf5ac0aef43` (revision 2). Bases
`7a1f75d9…` and `d6a3b108…` both resolve as commits. The six remediation regions were read from
`git diff 155c981e… 5eef39e8…`: header + §1.1 row 16 (`R-5`), §3.1 (`R-1`), §12.6 (`R-6`), §13.1
(`R-2`), §14.2 (`R-3`), plus the `TABLE-EDGES`/`TABLE-NONEDGES` renaming in §4.4/§4.5/§16/§17.

## ATTACKS

| ID | TARGET | ATTEMPTED FALSIFICATION | EVIDENCE | RESULT |
|---|---|---|---|---|
| `A-1` | New §3.1 digest-home sentence vs `TABLE-EDGES` edge types | Check each type the sentence quotes against the sole graph of record, then test the sentence's own semantic claim against the type it quotes | frozen line 186 names "the `S12 ⟸ S2` `RECORDS_DIGEST` edge" and then says "none of them is a recorded digest of `S2` in its own right"; `TABLE-EDGES` row 19 (line 311) is `\| 19 \| S12 \| S2 \| RECORDS_DIGEST \| 7 \| 2 \| PASS \|`; §4.4 (line 288) declares that table "the sole graph of record" | **MATERIAL DEFECT FOUND** (finding `F1`) |
| `A-2` | New §3.1 sentence vs `N6b`/`N6c` permitted-record sets | Ask whether any later stage is permitted to record `S2`'s digest outside `S11` | `N6b` (line 256): "`S12` … may record `S1`, `S2`, `S8`, `S11`"; `N6c` (line 257) admits `S0`, `S7`, `S8`, `S9`, `S11`, `S12` and excludes `S1`…`S4`; §3.1's `S10 ⟸ S1…S4` exclusion is therefore correct, but the `S12` denial is contradicted by `N6b` | **MATERIAL DEFECT FOUND** (same clause as `F1`) |
| `A-3` | New §3.1 sentence vs `P18c` | Check whether "verifier computes their digests at `N5` and records them in `S11`" matches the anchor-digest predicate | `P18c` (line 394): "Anchor digest recording. `S11` records each anchored input's digest"; anchored set = `{S1,S2,S3,S4}` (§9.1, line 669) | NOT FALSIFIED |
| `A-4` | §13.1 added/removed code sets (line 1050-1060) | Compute the mechanical set difference rev-2 `TABLE-CODES` → frozen `TABLE-CODES` myself and compare to the enumerated lists and to the stated arithmetic | Parsed by regex from the two materialized blobs: rev-2 rows **33** (distinct 33), frozen rows **29** (distinct 29); `added(R2→R4)` = `AUTHORITY_CONSUMPTION_NOT_RECORDED`, `AUTHORITY_ECHO_MISMATCH`, `ENVELOPE_REFERENCE_NOT_ACCEPTED`, `GATE_COVERAGE_INCOMPLETE`, `RAW_DISCOVERY_RETAINED`, `S8_NOT_RETAINED_EXACTLY`, `SEAL_IDENTITY_HOME_INCOMPLETE` = **exactly the seven enumerated**; `removed(R2→R4)` = the eleven `OWNER_RULING_*`/`SUPERSESSION_DELTA_INVALID` rows; `33 − 11 + 7 = 29` ✓; `added(R3→R4) = ∅`, `removed(R3→R4) = ∅` | NOT FALSIFIED |
| `A-5` | §14.2 four-row-kind taxonomy (lines 1086-1095) | Partition all 21 rows of `TABLE-TIER1-GATE`; check every row lies in exactly one kind, and cross-check `P22`/`P23`/`V-10`/`V-14` | Machine-extracted per-row predicate ids: rows 1–18 name **27 distinct** predicate ids — every `TABLE-PREDICATES` id except `P22` and `P23` — and
each of those rows names at least one and none is empty; row 19 → `P22`; row 20 → `P23`; row 21 → `[]`; `18+1+1+1 = 21` = row count = §3.3 echo (line 223) = `V-14`'s instrument; all 29 predicates are `MACHINE_REQUIRES_TIER1` (29/29 class cells) and all 29 are named by some gate row; `P22`'s text scopes its domain to rows 1–18 and `P23`'s excludes only `P23` | NOT FALSIFIED |
| `A-6` | §12.6 single scope statement | Look for any other sentence stating/narrowing/widening the guarantee's scope, and for later scope references that do not point back | Line 964-967 carries the single scope sentence; line 979 is a pure reference ("the single statement made above; it is not restated here"); line 976-977 and `§12.5` (line 959) and `§12.4`'s closing item 8 point at `§12.4`/`§12.6`. Scripted count of "Its scope is stated exactly" = 1; the old second list ("This guarantee's scope is exactly:") is absent | NOT FALSIFIED |
| `A-7` | Count stability across the remediation | Re-derive all 12 §3.3 echoes from their named tables, and diff every row-count-bearing table between draft and frozen | Re-derived: nodes 12, conditional nodes 0, stages 9, sub-stages 5, rank groups 10, edges 28, non-edges 3, predicates 29, codes 29, checks 21, gate rows 21, tables 8 — all equal to the declared echoes; the remediation diff contains **no** table-row addition/removal and **no** §3.3 hunk (§13.1 table rows, §14.2 table rows and the §17 directory row count are byte-unchanged); `git diff` shows the code set identical between draft and frozen | NOT FALSIFIED |
| `A-8` | New unbound assertion: §14.2's claim that row 21's requirement "is `§8.7`/`I-9` rather than a §5.2 predicate" | Ask whether `§8.7`/`I-9` actually state an obligation whose subject is row 21 | `§8.7` (lines 642-660) declares the two-class re-verifiability division and its `INDEPENDENTLY_RE_VERIFIABLE_FROM_RETAINED_BYTES` member list is exactly row 21's machine check ("recompute member digests, the CodeDirectory identity, the code slots, the special slots −1/−3/−5/−7 … re-measure the retained exact `S8` bytes"); `I-9` (line 432) is the one-measurement-subject rule; row 21's check begins "from `B`'s tree alone". Loose but derivable | NOT FALSIFIED |
| `A-9` | Revision-4 header / change log vs the actual delta against revision 3 | Verify every identity the header claims, and check the change log's claim set against the real `7778b5cf… → 5eef39e8…` delta (220 insertions, 151 deletions) | Revision-3 identity in the header (1251 lines, blob, sha256, verdict `GATE0_RECOVERY_EVIDENCE_DAG_SPEC_REMEDIATION_NOT_READY`, residuals `MB-A`…`MB-H`) verified against the frozen closeout; revision-2 identity (1099 lines, blob, sha256, verdict `…_REVISION_NOT_READY`, thirteen blockers) verified against the revision-2 closeout; §1.1 row 16 is newly added by `R-5`. Defects: `F2` (closure-section parenthetical incomplete) | **FOUND** (`F2`) |
| `A-10` | Second spec-writing base vs §14.3 | Check whether the header's two-base statement contradicts §14.3's use of "the spec-writing base" | Header (lines 15-18): revision 4 written against `7a1f75d9…`, revision 3 against `d6a3b108…`, "The two bases are distinct"; §14.3 (line 1132) still reads "`MEASURED` at the **spec-writing base** `d6a3b10…`" and (line 1143) "did not exist at the spec-writing base `d6a3b10…`". `diff` of §14.3 between `155c981e…` and `5eef39e8…` → **IDENTICAL**, so the remediation changed the declared base in the header without touching §14.3's definite description | **FOUND** (`F3`) |
| `A-11` | Privacy battery on the frozen spec | Zero concrete local-user-home paths; zero email-shaped tokens; no absolute team-identifier-absence claim; exactly one normative signing-identity privacy statement | `grep -nE '/Users/[A-Za-z0-9._-]+'` → 0 hits; email-shape regex → 0 hits; also 0 hits for a generic home-root form. Absolute-absence claim: the only occurrences of the claim are quotations/negations (lines 51, 814, 904, 975) — line 975 is "**The guarantee does not assert the absence of the team identifier from the projection.**". The normative rule is stated once (`§12.4`, line 896-907) and every other reference (`P11` line 385, `§12.4` item 8, `§12.5` line 959, `§12.6` line 976) is a pointer | NOT FALSIFIED |
| `A-12` | Deliberate reading construction: can a normative sentence be made false? | (i) `§14.2` "`GENERATION B MUST NOT EXECUTE` until every row of `TABLE-TIER1-GATE` exists and verifies" — row 21 is `NO`, so the antecedent is unmet and the sentence holds; (ii) `§12.6` "No other sentence … narrows or widens that scope" — the historical-residual paragraph's "scoped out of the guarantee" excludes documents that are not in the scope sentence's list, so it clarifies rather than narrows; (iii) `§3.3`'s single-home rule read against `§17`'s "eight stable table identities, a count that … is deliberately **not** restated here" (line 1280-1281) — the clause restates the count it says it does not restate | (iii) is falsified by the clause's own text (`§3.3`'s echo row at line 224 also carries **8**); `V-15` re-derives it, so the *restating* is permitted, but the "not restated here" claim is false | **FOUND** (`F4`) on (iii); (i)/(ii) NOT FALSIFIED |
| `A-13` | Count-stability instrument identity | Re-run the run's own static battery against the frozen subject and compare the reported subject identity with the ledger's recorded one | `python3 …/battery.py docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` → `BATTERY: PASS (0 failures)`, `blob=5eef39e8526d7b3b08cae969d5a843ae1a1fc785`, `sha256=7b0f62b4…`, `lines=1320`; the run ledger §11.1 still records `SPEC_BLOB 155c981e…`, `SPEC_SHA256 9e3ec6fe…`, `SPEC_LINES 1306` while §12.1 records the frozen candidate | **FOUND** (`F5`, ledger record — not a spec defect) |

## Findings

### `F1` — MATERIAL

**DEFECT.** The `R-1` rewrite of the §3.1 digest-home paragraph introduced a clause that denies, about the
sole graph of record, exactly what that graph's edge type asserts. Frozen §3.1, line 186:

> "The separate `S9 ⟸ S2` `RECORDS_IDENTITY` edge, the `S12 ⟸ S2` `RECORDS_DIGEST` edge and the
> `S8 ⟸ S2` `RECORDS_IDENTITY` edge are **sealed-payload, reproducibility and identity bindings**, not
> additional digest homes: **none of them is a recorded digest of `S2` in its own right**, and none of them
> has to resolve to a retained home of its own."

`TABLE-EDGES` row 19 is `S12 ⟸ S2` with `EDGE_TYPE = RECORDS_DIGEST`; `N6b` expressly permits `S12` to
record `S2` ("`S12` … may record `S1`, `S2`, `S8`, `S11`"). So one of the three named edges *is*, by the
document's own typing and its own permitted-record set, a recorded digest of `S2`. The clause is therefore
false on the document's own vocabulary.

Consequence for the paragraph's normative content: the bolded rule "**that is their only digest home**"
(for `S1`…`S4` → `S11`) is left without a consistent basis for `S2`. The only property that could exclude
`S12` from being a second recorder of `S2`'s digest is the property the sentence denies; conversely, if the
sentence is dropped as false, `S12` is an additional place where `S2`'s digest is recorded and the
"single-valued" rule for `S2` is unproven. The only reading that rescues the clause requires silently
substituting "digest home" for "recorded digest" — a substitution the document does not license, and one
that `§4.4`'s "No dependency may be inferred from prose: this table **is** the sole graph of record" works
against.

**LOCATION.** `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` §3.1,
frozen line 186 (blob `5eef39e8…`, sha256 `7b0f62b4…`). Introduced by the remediation (`R-1` in the run
ledger §12.4).

**EVIDENCE.**
- `TABLE-EDGES` row 19, frozen line 311: `| 19 | `S12` | `S2` | `RECORDS_DIGEST` | 7 | 2 | PASS |`.
- `TABLE-EDGES` rows 8 and 10 (lines 300, 302) type the `S9 ⟸ S2` and `S8 ⟸ S2` edges `RECORDS_IDENTITY` —
  those two quoted types are correct; only the semantic denial is wrong.
- `N6b`, frozen line 256: "may record `S1`, `S2`, `S8`, `S11`; **must not** record `S10`".
- `N6c`, frozen line 257: admits `S0`, `S7`, `S8`, `S9`, `S11`, `S12` and excludes `S1`…`S4` — §3.1's
  `S10`-exclusion half is correct; the `S12` half is not.
- `P18c`, frozen line 394, requires `S11` to record each anchored input's digest — consistent; `P18c`
  does not license the `S12` denial.
- Sibling precedent for the severity class: the revision-3 closeout's `MB-G` — "§3.1's digest-home cells
  for `S2`, `S3`, `S4` say 'digest in `S10`', contradicting §3.1's own single-valued rule, §4.2's `N6c`
  permitted set, §4.4 and `P18c`" — was `CONFIRMED` by four lanes and carried as a material blocker of the
  same document region and the same class (prose contradicting the graph tables). `R-1` was the fix for the
  *sibling* half of that paragraph; `F1` is introduced by that fix.
- No instrument checks this sentence: the run's own `battery.py` contains the `MB-G` instrument
  ("digest-in-S10 cells for `S1`..`S4`") but no check over the three bindings or over `S12`'s edge type,
  and re-running it reports `PASS (0 failures)` (attack `A-13`).
- The remediation diff for the clause is observable: the draft read "The separate `S9 ⟸ S2`
  `RECORDS_DIGEST` edge and `S8 ⟸ S2` `RECORDS_IDENTITY` edge are **sealed-payload and identity
  bindings**"; the ledger's `R-1` intent was "none is a recorded digest of `S2` **requiring its own
  retained home**". The frozen text separated that qualifier out, leaving the bare false clause.

### `F2` — NON-BLOCKING (cross-reference incompleteness in a newly written change-log cell)

**DEFECT.** §1.1's new revision-4 row (`R-5`, frozen line 64) says the `MB-A`…`MB-H` residuals "are closed
(§5.2, §8.4, §12.3, §12.4, §13.1, §14.2, §15)". That list omits the sections where two of the residuals
actually closed: `MB-G` closed in §3.1 (`TABLE-NODES` home cells and the §3.1 single-valued paragraph) and
§4.2 (`N6c`), and the `MB-H` composite closed partly in §3.3 and §17. Read as the closure-section set it
claims to be, the parenthetical is incomplete.

**LOCATION.** Frozen spec §1.1 row 16, line 64.

**EVIDENCE.** Run ledger §9.1 `MB-G`: "`TABLE-NODES` cells for `S2`, `S3`, `S4` now read 'digest recorded
in `S11`' … `§3.1`'s single-valued paragraph now states that `S10` is not a digest home"; the same row's
basis names "§4.2's `N6c` permitted set". Ledger §9.1 `MB-H.1`/`MB-H.2` name §3.3 and `MB-H.4` names §17.
None of §3.1, §4.2, §3.3, §17 appears in row 16's parenthetical. All sections named in the parenthetical
do exist (numbering is identical between revisions 3 and 4 — verified by comparing the `^## ` heading
sets), so this is incompleteness, not a dangling reference.

### `F3` — NON-BLOCKING (but contradicts the header the same remediation introduced)

**DEFECT.** `R-5` replaced the single "Spec-writing base SHA: `d6a3b108…`" header line with a two-base
statement: "revision 4 was written against base `7a1f75d9…`; revision 3 was written against `d6a3b108…`.
The two bases are distinct, and a revision-3 measurement is **not** silently attributed to the revision-4
base." §14.3 was not updated and still uses the definite singular for the *revision-3* base: "`MEASURED` at
the **spec-writing base** `d6a3b10…`" (line 1132) and "did not exist at the spec-writing base `d6a3b10…`"
(line 1143). A reader of a document whose declared spec-writing base is `7a1f75d9…` cannot resolve "the
spec-writing base" to `d6a3b10…` without the header's disambiguation; the header's own non-attribution
claim is therefore left only partly satisfied. The run ledger's `R-6` non-blocking list asserts "§14.3's
base is disambiguated", which the frozen bytes do not show.

**LOCATION.** Frozen spec header lines 15-18 vs §14.3 lines 1132 and 1143.

**EVIDENCE.** `diff <(sed -n '/### 14.3 Measured/,/### 14.4/p' spec-r4draft.md) <(sed -n '/### 14.3
Measured/,/### 14.4/p' spec-frozen.md)` → no output (`IDENTICAL`); `grep -n "spec-writing base"
spec-frozen.md` → 5 hits, all of them the revision-3 base `d6a3b10…` plus the header's two-base statement;
`git cat-file -e 7a1f75d9…:<ruling path>` succeeds and `d6a3b108…:<ruling path>` fails, so §14.3's dependent
claim ("did not exist … now exists") is coherent only under the revision-3 reading, which is precisely the
reading the header's singular base name no longer supports.

### `F4` — NON-BLOCKING (self-contradicting sentence about the document's own duplication)

**DEFECT.** §17 says the load-bearing content is "the set of machine-readable tables enumerated in the
directory below — **eight** stable table identities, a count that §3.3 echoes and `V-15` re-derives from
this directory, and that is deliberately **not** restated here". The clause restates the count (`eight`,
also carried as `8` in §3.3's echo row) in the same breath as claiming it is not restated here. `§3.3`'s
single-home rule permits the restatement because `V-15` re-derives it — so only the "not restated here"
claim is false; the value itself is correct.

**LOCATION.** Frozen spec §17 lines 1280-1281 (introduced by the revision-4 normalization; revision 3's §17
carried a different sentence with a "**six** machine-readable tables" enumeration).

**EVIDENCE.** `sed -n '/Line budget, stated honestly/,/Table directory/p' spec-frozen.md` shows the clause;
§3.3's echo row (line 224) reads "Load-bearing machine-readable tables | **8** | row count of the table
directory in §17 … | `V-15`"; §17's directory has exactly 8 `TABLE-*` rows (machine count); `§3.3` line
206-208 states the permission condition ("must not be restated in prose unless a named mechanical check
re-derives it from that table").

### `F5` — NON-BLOCKING (run-ledger record, not a spec defect; parent-owned)

**DEFECT.** The run ledger's §11 is titled "Deterministic static battery — run by the parent on the frozen
candidate", but its §11.1 identity table records `SPEC_BLOB = 155c981e…`, `SPEC_SHA256 = 9e3ec6fe…`,
`SPEC_LINES = 1306` — the *superseded first freeze* that §12.2 of the same ledger names — while §12.1
records the certified subject as `5eef39e8…` / `7b0f62b4…` / `1320`. Re-running the run's own
`battery.py` against the frozen file prints the frozen identity and `PASS (0 failures)`, so the instrument
was run against the frozen bytes at some point but §11.1's identity echo was not updated. The ledger's
count-stability evidence is therefore durably tied to the wrong blob.

**LOCATION.** `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-normalization/ledger.md`
§11.1 vs §12.1 (ledger is main-agent-owned; this lane did not and may not edit it).

**EVIDENCE.** `python3 docs/agent-runs/…/battery.py docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`
→ tail shows `BATTERY: PASS (0 failures)`, `blob=5eef39e8526d7b3b08cae969d5a843ae1a1fc785`,
`sha256=7b0f62b424b7e73438ae9c8eca4a6ee6f021195e352ff8b23c1a7a968ac22b5c`, `lines=1320`; ledger §11.1 rows
`SPEC_BLOB`/`SPEC_SHA256`/`SPEC_LINES` still carry `155c981e…` / `9e3ec6fe…` / `1306`. `battery.py`
contains remediation-specific checks ("§14.2 declares four row kinds", "§13.1 enumerates no non-added code
name", "§12.6 second scope list removed"), which cannot have been written against the pre-remediation
draft, confirming the re-run. This does not change the spec verdict: I independently re-derived every
count (`A-7`) against the frozen bytes.

## VERDICT

`FW3_BLOCKED`

Driving blocker: `F1` (material). `F2`–`F5` are non-blocking; `F5` is a ledger record defect the parent
owns. Note explicitly for the parent: the run's own static battery and the wave-1 review could not have
caught `F1` — the clause was written *by* `R-1` after wave 1, and no battery check covers the three
binding edges.

## NON_ACTIVITY

`REVIEW_ONLY` was honoured. Exactly one path was created or modified by this lane:
`docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-normalization/lanes/FW3-adversarial-regression.md`.
The frozen subject `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` and every other
tracked file were left byte-unchanged (`git status --short` at commit time shows only this memo). Exactly
one `git add` and one `git commit` of that single file were run, on this lane's own branch; nothing was
pushed. No child agent, workflow, background job or replacement server was started. No implementation,
build, sign, probe, install, download, network egress, model download or protected-media access occurred;
all reads and script runs were read-only and local. No personal value and no concrete local-user path was
transcribed into this memo.
