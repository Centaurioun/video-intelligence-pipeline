# CR4 — privacy / failure vocabulary / completeness / record honesty

**Lane:** `CR4-privacy-vocabulary-completeness` · **Run:** `run-20260920-gate0-recovery-evidence-dag-spec-revision`
**Write mode:** `REVIEW_ONLY` — this memo is the only file written. No remediation performed.
**Branch:** `controller/gate0/portfolio-v1` (no git write).

---

## 1. Verified frozen identity

| Item | Declared | Observed | Result |
|---|---|---|---|
| commit | `01d479440fa303bfd9e663d732f36b369c65f00c` | `git rev-parse HEAD` → `01d479440fa303bfd9e663d732f36b369c65f00c` | MATCH |
| path | `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` | present, working tree clean (`git status --short` → empty) | MATCH |
| blob | `1c0bc3e95ceee06935f35fae407ea01389ca9550` | `git rev-parse 01d4794…:<path>` → `1c0bc3e95ceee06935f35fae407ea01389ca9550` | MATCH |
| sha256 | `37ad082bd3eeca08803e0d726db87264151a3dfc6063daa64d363cf5ac0aef43` | `shasum -a 256` (commit object **and** worktree) → same | MATCH |
| lines | `1099` | `wc -l` → `1099` | MATCH |

Working-tree bytes are byte-identical to the frozen blob, so all line citations below are frozen-blob line numbers.
**Effective model/reasoning (own DSH session descriptor, `~/.dsh/storages/session_projcache/sessions/<my session>.json` → `record.rows.modelSelection.val.lastUsed`) = `deepseek-official` / `deepseek-flash` / `reasoningEffort: high`**, agreeing with `~/.dsh/settings.yaml` → `agent-default-model` and with the lane contract. **Not** `MODEL_VERIFICATION_BLOCKED`.

## 2. Command log (observed output, abridged to the decisive lines)

```
$ git rev-parse HEAD                              → 01d479440fa303bfd9e663d732f36b369c65f00c
$ git rev-parse 01d4794…:<spec>                   → 1c0bc3e95ceee06935f35fae407ea01389ca9550
$ git show 01d4794…:<spec> | shasum -a 256        → 37ad082b…0aef43
$ git show 01d4794…:<spec> | wc -l                → 1099
$ grep -c '^$' <spec>                             → 186          (ledger §6.1 L200 claims 187)
$ git grep -o GENERATION_SCOPED_ONLY HEAD -- . | wc -l   → 14    (spec L93 / ledger L37 claim 0)
$ git grep -l -F "/Users/<user>" HEAD -- . | wc -l       → 209   (spec L478 claims 206 "at this base")
$ git grep -l -F "/Users/<user>" edfbd67… -- . | wc -l    → 206   (pre-revision base)
$ git ls-tree -r -l HEAD | awk '{s+=$4} END{print s}'    → 8300425 (spec L396 uses 8011923)
$ git ls-tree -r -l edfbd67… | awk '{s+=$4} END{print s}' → 8011923
$ grep -n "8,011,923\|206" <ledger>               → no match   (spec L407 claims they are recorded there)
$ git grep -l GENERATION_IDENTITY_COLLISION HEAD -- scripts src | wc -l → 0   (26 doc files match)
$ git grep -l O_EXCL HEAD -- scripts src | wc -l  → 0            (25 doc files match)
$ grep -rl ENTITLEMENT_ALLOWLIST_VIOLATION --include=*.py . | wc -l → 0
$ ls docs/gates/gate0/                            → COORDINATOR_STATE.md   (only)
$ grep -n 'add_argument' scripts/verify-stage-b-sandbox.py → receipt,--repeat-receipt,--allow-real,
        --os-evidence-capture,--target-safety-artifact,--now,--certification-surface
$ grep -n 'add_argument("--app"' scripts/stage-b-signed-controller.py → 544: required=True
$ sed -n '450,455p' scripts/verify-stage-b-sandbox.py → V3_CERTIFICATION_WALK_NOT_YET_WIRED
$ sed -n '9,13p' scripts/stage-b-build-app.sh → line 11 re-runs stage-b-discover-host.py inline
$ sed -n '14,17p;24p' scripts/stage-b-render-entitlements.py → roots keys (8) + 2 dependency lists + roots.output
```

Mechanical re-derivation of every declared count in the frozen blob (row regex over the table bodies):
`§3.1`=14 · `§4.1`=9 · `§4.2`=5 · `§4.4`=38 · `§4.5`=7 · `§6.2`=**26** · `§12.1`=**33** · `§13.2`=23 · `§14`=28 · `§5`=12.

## 3. Findings

`CLASS` ∈ {`MATERIAL_BLOCKER`, `NON_BLOCKING`, `POSITIVE_CONFIRMATION`}. `OBSERVED` cites frozen-blob lines unless marked otherwise. No personal value is transcribed anywhere in this memo.

| ID | CHECK | OBSERVED | EXPECTED | VERDICT | CLASS |
|---|---|---|---|---|---|
| CR4-F1 | Team-identifier consistency (test 2) | **§7.6 L474–476 still asserts the retained projection "carries **no** … designated-requirement expression, or team identifier."** §11.4 L781–790 states the opposite ("**is** structurally present inside the retained `CodeDirectory`"; "does **not** claim 'no team identifier is retained anywhere' — that claim is false"); §15.3 L1063–1064 names it as a standing residual | one consistent claim; no "no team identifier" sentence | **FALSIFIED** — the exact `P-MB-16`-class overclaim the document says it avoids survives in prose; `P16` L330's scan domain is evaluable, but §7.6 contradicts it | **MATERIAL_BLOCKER** |
| CR4-F2 | Declared vs counted values (test 5) | `V-8` L991 Expected **27**; §6.2 body = **26**; §3.2 L151 = 26; §16 L1081 = 26; ledger L177 Observed 26. `V-9` L992 Expected **34**; §12.1 body = **33**; §12.1 L812 = "33 codes"; §3.2 L152 = 33; §16 L1081 = 33; ledger L178 Observed 33 | 26 and 33 | **FALSIFIED** — both Methods cannot produce their Expected; `V-23` L1006's "zero violations" is false; ledger L117 records the intended transition 27→26 / 34→33, so `V-8`/`V-9` are un-updated revision-1 numbers | **MATERIAL_BLOCKER** |
| CR4-F3 | Completeness instrument `V-24` runnable (test 6) | `V-24` L1007 defines `F_source` as "the source comment lists of every accepted lane and of the `P-MB-1`…`P-MB-18` adjudication"; ledger L138–140 defines it as "the union of the source comment lists of the revision-1 closeout, `FR1`–`FR4`, the architecture review, `LANE-F`, and this run's lane memos". **Two different definitions, no normalization key stated.** Under the ledger definition (executed): `F_source \ D = 32` (`F-1`…`F-23` lane-local, `FR4-B1`…`FR4-B5`, `E-1`…`E-9`, `MB-1`…`MB-5`, `B1`…`B5`, `B-1`…`B-9`, `AC-1`…`AC-5`, `MB-4`, `R10`, `RD-1`); `D \ F_source = ∅`. Under the `P-MB`-alias reading: both `∅` | both differences `∅`, deterministically | **NOT DETERMINISTIC** — the two defensible readings give opposite results; under the ledger reading `V-24`'s own rule ("a non-empty difference **blocks the ledger's disposition**") fires, yet ledger L164 asserts a clean partition and L137 says the certifier wave fills the review column | **MATERIAL_BLOCKER** |
| CR4-F4 | Owner-ruling provenance (adjudication A) | §2 L89–97 and ledger §2 L35–56 record the applied rulings only in the run-ledger prose section; `COORDINATOR_STATE.md` L102 still records `OD-1`…`OD-9` "remain undecided". §9.1 L564–567 lists among **rejected** homes "a run-ledger prose section (producer-owned, no id, no digest, no machine-checkable selection)" | applied rulings have a home the document itself accepts | **SELF-CONTRADICTORY** — see §5 | **MATERIAL_BLOCKER** |
| CR4-F5 | Self-falsifying instrument (test 5) | Spec L93: "`grep -rn GENERATION_SCOPED_ONLY .` returns no hits at this base." Ledger L37: "returns **0 hits**". Observed at the frozen base: **14** tracked hits, including the spec and the ledger that assert zero | 0 hits | **FALSIFIED** — the asserting text introduces the token; the same class as the predecessor's false recorded `PASS` | **MATERIAL_BLOCKER** |
| CR4-F6 | Stale "at this base" measurement + dangling cross-reference (test 5) | §7.6 L477–478: "a local user-path substring is already present in the tracked tree **at this base** (**206** tracked files)". Observed **209** at the frozen base; **206** at the pre-revision base `edfbd67…`. §7.3 L396 uses "**8,011,923** tracked bytes"; observed **8,300,425** at the frozen base, **8,011,923** at `edfbd67…`. §7.3 L406–408: "The tracked-bytes denominator and the local-user-path occurrence count are **measured at this base and recorded in the run ledger**"; neither figure appears anywhere in the ledger | counted values at this base, recorded where claimed | **FALSIFIED** (count) **and DANGLING** (cross-reference) | **MATERIAL_BLOCKER** |
| CR4-F7 | Spec/ledger/lane privacy scan (test 3) | Frozen **spec: 0** occurrences of email shape, CN value, personal name, team-id shape, DR expression, or local user-path. **Ledger L21** contains an actual local-user-path value (not transcribed); **LANE-B L19, L343** and **LANE-C L154** likewise. §15.3 L1065–1066 discloses only "**historical** personal-value occurrences in pre-existing tracked files"; `V-20` L1003's scan domain excludes this class | no net-new actual personal value in this run's tracked artifacts, or an explicit disclosure | **FALSIFIED for the run artifacts; spec text clean** | **MATERIAL_BLOCKER** |
| CR4-F8 | Count of load-bearing tables | §16 L1079–1081: "the load-bearing content is **five** machine-readable tables — <six listed: 38-row edge, 7-row non-edge, 26 predicates, 33 codes, 23-row `N8`, 28 checks>". Ledger L195–196 says "**six**" | one number | **FALSIFIED** (spec prose) | **NON_BLOCKING** |
| CR4-F9 | Stale cross-reference (test 5) | Ledger L55, L56, L122 cite "the specification's **§2.3**" three times; §2 (L61–97) has **no** subsections, so §2.3 does not exist. The referent is §2's closing paragraph L89–97 | existing section | **FALSIFIED** | **NON_BLOCKING** |
| CR4-F10 | `V-25` producible result | `V-25` L1008 Method = "scan this document for `TBD`, `TODO`…", Expected = "zero". L1008's own method text contains `TBD` and `TODO`. Ledger L186 records "1 hit, `V-25`'s own method text" | zero, self-consistently | **FALSIFIED** unless method text is excluded (undeclared exclusion) | **NON_BLOCKING** |
| CR4-F11 | `V-13` producible result | `V-13` L996 requires every §3.1 row to have "≥1 **named consumer**"; §3.1's header L108 is `ID · Semantic name · Purpose · Created at · Owner · Identity/digest home · Rank` — **no consumer column**; `S13` (L123) appears in no `CONSUMED` cell of §4.4 | "zero gaps" | **NOT PRODUCIBLE** from §3.1 | **NON_BLOCKING** |
| CR4-F12 | Zero/many-ruling ⇒ exactly one code (test 4) | Zero admissible → `OWNER_RULING_ABSENT` (L816) only; many admissible → `OWNER_RULING_AMBIGUOUS` (L817) only — **exactly one code each, and different** ✓. However L816's condition "zero **admissible** candidates" overlaps §9.4 L639 `RULING_REJECTED` ("one candidate present but failing an admission check" ⇒ zero admissible), so the closed `resolution_state` rows L637/L639 are not a strict partition | disjoint conditions | PASS on the stated test; **overlap noted** | **NON_BLOCKING** |
| CR4-F13 | Code↔predicate stage agreement | `SIGNING_ENTITLEMENTS_NOT_FROZEN` L833 `Evaluated at` = `N4a, N5`; only `P8` L322 names it, staged `N4a`. `GENERATION_B_TIER1_GATE_UNMET` L848 `Evaluated at` = `N8`; only `P26` L340 names it, staged "before entry, re-asserted before `N7`" | agreement | minor disagreement; `V-11` only requires ≥1 predicate | **NON_BLOCKING** |
| CR4-F14 | "matches no file" claims | §13.2 row 7 L894 "(`GENERATION_IDENTITY_COLLISION` matches no file)" — **26** tracked files match; row 9 L896 "(`O_EXCL` matches no file)" — **25** tracked files match. **0** matches under `scripts/` or `src/` | literal statement false; intended claim true | **FALSIFIED literally, SOUND substantively** (the capabilities genuinely do not exist) | **NON_BLOCKING** |
| CR4-F15 | Finding-disposition completeness | Ledger L87: "**All** lane findings were adjudicated by the parent". `LANE-A` `F-9`, `F-10`, `F-11`, `F-13`, `F-14` (5 of 15) have **no** row in ledger §4; `LANE-B` (23 findings), `LANE-D` (14), `LANE-E` (9) are represented only by ~6–8 unlabelled prose rows each, so by-identifier traceability is absent. §15.2 L1051 "No finding is dispositioned by omission" | every source finding dispositioned | **UNSUPPORTED** | **NON_BLOCKING** |
| CR4-F16 | Blank-separator count | Ledger L200: "**187** lines are blank separators"; observed `grep -c '^$'` = **186** | 187 | **FALSIFIED** (off by one) | **NON_BLOCKING** |
| CR4-F17 | `P-MB-5` closure text | Ledger L149: "`S7`'s consumer cell names `S10`" — §3.1 has no consumer cell; the substance is carried by §4.4 row 28 and §8.1 L493–494 | existing cell | stale reference | **NON_BLOCKING** |
| CR4-F18 | `P-MB-3` closure text | Ledger L147: "`V-4` replaced by `V-5`/`V-6`"; `V-4` still exists at L987 with different content (always-present node count) | accurate description | repurposed, not replaced | **NON_BLOCKING** |
| CR4-P1 | **Privacy rule set — render inputs (test 1)** | §11.2 L740–748 names exactly the **eight** `roots.*` read keys (`worktree, worktree_src, python, python_runtime, model, synthetic, ffmpeg, ffprobe`), the **two** dependency lists (`tool_dependency_roots`, `python_dependency_roots`) and the **effective write root** (`roots.output`), and asserts exact agreement with the renderer. **Independently verified**: `scripts/stage-b-render-entitlements.py` L15 reads exactly those 8 keys, L16–17 exactly those 2 lists, L24 `roots.output` | exact match | **CONFIRMED** | **POSITIVE_CONFIRMATION** |
| CR4-P2 | Ledger inside the privacy bar (test 1) | §11.3 L756–759: "**No raw-discovery bytes, digest, fingerprint, or personal field may appear in ANY tracked artifact, including the tracked run ledger**"; diagnostic hash stays "local and untracked". `V-19` L1002 names the ledger in its scan domain. No raw-discovery digest found in the ledger | ledger inside the prohibition | **CONFIRMED** | **POSITIVE_CONFIRMATION** |
| CR4-P3 | Signing-identity rules + `P16` domain (tests 1, 2) | §11.4 L769–779 gives a per-field-class retention table (bundle id retained in `S4`; CodeDirectory identity in the seal; both elided-blob digests as digests; CN/email/personal name/DR expression/subject-digest-proxy **NOT RETAINED**; team id not retained as a **declared** field). L781–790 states the honest limit and **defines `P16`'s scan domain** as "the declared and textual projection members plus the elided members' recorded names, **not** the opaque `CodeDirectory` byte blob" | evaluable, not unsatisfiable | **CONFIRMED** (`P16` L330 matches) | **POSITIVE_CONFIRMATION** |
| CR4-P4 | Elided blobs + unavailable-by-design (test 1) | §7.4 L413–416 describes both elided members (`Requirements` 220 B, digest **is** special slot −2; `CMS-Signature` 4,792 B, digest recorded in the seal) with a two-class re-verifiability statement L418–425. §11.5 L804–806 names exactly what cannot be inspected: "Raw discovery bytes, the `Requirements` blob, the `CMS` blob and its certificate chain, and the human-readable signing identity" | both blobs + digests + exact unavailability list | **CONFIRMED** | **POSITIVE_CONFIRMATION** |
| CR4-P5 | Failure-vocabulary closure (test 4) | 33 codes, every one with a non-empty single-line semantic condition and a non-empty `Reachable because`; `V-10` L993 **zero gaps**; `V-11` L994 **zero orphans** (mechanically re-derived); no duplicate condition string; all **three** removed codes carry written reasons (L850–857: `OWNER_RULING_NOT_PRIOR`, `OWNER_RULING_SCOPE_MISMATCH`, `TARGET_SAFETY_NOT_VALIDATED`) | closure both ways + reasons | **CONFIRMED** | **POSITIVE_CONFIRMATION** |
| CR4-P6 | Reachability of every code's condition | All 33 `Reachable because` cells re-read and judged constructible under the specified algorithm (each names a constructible divergence: absent/divergent/lapsed/reused ruling, re-run discovery, swapped render, substituted identity, widened keys, empty delta, misordered manifest, absent Tier-1 capability). No cell asserts an unreachable condition; the three documented removals are precisely the previously-unreachable ones | all reachable | **CONFIRMED** | **POSITIVE_CONFIRMATION** |
| CR4-P7 | Zero/many-ruling code uniqueness (test 4) | as CR4-F12: `OWNER_RULING_ABSENT` = zero admissible (one code); `OWNER_RULING_AMBIGUOUS` = more than one (one different code) | one each, different | **CONFIRMED** | **POSITIVE_CONFIRMATION** |
| CR4-P8 | Entitlement constants (test 1/4) | §9.6 L669–679 declares 3 permitted keys and 4 prohibited keys, and L692 forbids deriving the permit set from `S2`/`S8`/the bundle. Independently verified: the renderer emits exactly the 3 permitted keys; `DOCUMENTED_NETWORK_EXCEPTION_ENTITLEMENT_KEYS` in `src/gate0/feasibility/macos_stage_b_verdict.py` L80–85 is exactly the 4 prohibited keys | exact match | **CONFIRMED** | **POSITIVE_CONFIRMATION** |
| CR4-P9 | Spec-text personal values (test 3) | Frozen spec: **0** hits for email shape, CN value, personal name, team-id shape, DR expression, local user-path. All five "common name" hits are field-**class** names, not values; all four `STANDING` hits are removal/negation statements | 0 actual values | **CONFIRMED (spec only)** | **POSITIVE_CONFIRMATION** |
| CR4-P10 | Forbidden arrow / removed field | `→` occurs only at L39 and L196, both ban statements (matches ledger L188). `baseline_value` occurs only at L43 and L595, both removal statements | no normative use | **CONFIRMED** | **POSITIVE_CONFIRMATION** |
| CR4-P11 | Size/scope discipline (test 9) | The 227-row matrix is **referenced only** (L1025, L1086); no certification transcript, no owner-decision text, no repeated evidence narrative is embedded; §15's RC-A row L1030 cites representative members only | reference, not embed | **CONFIRMED** | **POSITIVE_CONFIRMATION** |
| CR4-P12 | §13.3 measured gap | All six independently re-checked: `ENTITLEMENT_ALLOWLIST_VIOLATION` → 0 Python files; verifier `add_argument` surface exactly as listed (7 args); `--app` `required=True` at L544; V3 stub returns `V3_CERTIFICATION_WALK_NOT_YET_WIRED`; `docs/gates/gate0/` contains only `COORDINATOR_STATE.md`; `stage-b-build-app.sh` L11 re-runs discovery inline | as stated | **CONFIRMED** | **POSITIVE_CONFIRMATION** |
| CR4-P13 | `N8` gate completeness | §13.2 = **23** rows; all **26** `MACHINE_REQUIRES_TIER1` predicates named by ≥1 row (`V-22` L1005 zero violations); **no** `OPEN-B2` row; evaluator (verifier role, L882–883) and recording artifact (`S11` + tracked ledger) named | complete, direction-safe | **CONFIRMED** | **POSITIVE_CONFIRMATION** |
| CR4-P14 | Edge/non-edge integrity | §4.4 = 38 rows, **0** rank violations, no self-edge, no duplicate ordered pair; §4.5 = 7 rows = the complete equal-rank pair set (rank 0: 1 pair; rank 1: C(4,2)=6) | 38 / 7 with zero violations | **CONFIRMED** | **POSITIVE_CONFIRMATION** |

## 4. `V-24` completeness set difference (executed)

`D` = first column of the `P-MB-1`…`P-MB-18` closure table (ledger L145–162) = `{P-MB-1 … P-MB-18}`, **18** elements (verified).

`F_source`, built from the source comment lists named by the task (ledger L138–140's definition):

| Source artifact | Comment-list IDs extracted | Count |
|---|---|---|
| revision-1 closeout `…spec-final-review-closeout.md` §"Material blockers" | `P-MB-1`…`P-MB-18` | 18 |
| `FR1` §7 MATERIAL BLOCKERS | `B1`…`B5` | 5 |
| `FR2` §4 MATERIAL BLOCKERS | `B-1`…`B-9` | 9 |
| `FR3` §3 MATERIAL BLOCKERS | `MB-1`…`MB-5` | 5 |
| `FR4` §6 MATERIAL BLOCKERS | `FR4-B1`…`FR4-B5` | 5 |
| architecture review (finding identifiers present) | `MB-4`, `RD-1`, `R10` (+ its 227-row matrix, not enumerated — see residual) | 3 |
| `LANE-F` §8 (18-row classification) | `P-MB-1`…`P-MB-18` | 18 |
| `LANE-F` §10 (new defects) | `AC-1`…`AC-5` | 5 |
| `LANE-A` §8 | `F-1`…`F-15` | 15 |
| `LANE-B` §4 | `F-1`…`F-23` | 23 |
| `LANE-C` §7 | `F-1`…`F-13` | 13 |
| `LANE-D` §8 | `F-1`…`F-14` | 14 |
| `LANE-E` §7 | `E-1`…`E-9` | 9 |

**Result (ledger's `F_source` definition):**

```
F_source \ D  = 32 non-empty   →  {F-1..F-15, F-1..F-23, F-1..F-13, F-1..F-14 (lane-local),
                                   E-1..E-9, FR4-B1..FR4-B5, B1..B5, B-1..B-9, MB-1..MB-5,
                                   AC-1..AC-5, MB-4, R10, RD-1}
D \ F_source  = 0  (empty)      →  D ⊂ F_source
```

**Result (`P-MB`-alias normalization, i.e. `F_source` := the `P-MB` groups each comment names):**

```
F_source \ D  = ∅        D \ F_source = ∅
```

**Residual I could not classify.** (a) `V-24` and ledger L138–140 do **not** state a normalization key, and the two readings above give **opposite** outcomes (blocking vs passing) — so `F_source` is **not specified well enough to be run deterministically**. (b) The architecture review's and `LANE-F`'s 227-row matrix identifiers were not fully enumerated; only the §8/§10 summary lists were read. (c) Several lane comments carry a `P-MB` alias in prose (e.g. `LANE-C` `F-1`→`P-MB-16`, `LANE-A` `F-5`→`P-MB-5`, `LANE-E` `E-2`→`P-MB-15`) while others carry none (`LANE-A` `F-6`, `F-9`…`F-14`, `LANE-B` `F-21`…`F-23`); I could not determine from the documents whether alias-less comments are inside `F_source`. **No repair attempted.**

## 5. `P-MB-1` … `P-MB-18` row-by-row judgement

`ADDRESSED?` judges whether the stated `REVISION CHANGE` in the **frozen spec** actually reaches the stated `ROOT CAUSE`.

| Row | ROOT CAUSE (abridged) | Frozen-spec evidence for the change | ADDRESSED? | STATUS honest? |
|---|---|---|---|---|
| `P-MB-1` | `S2` rendered from `S1` **and** consumed `S3` at the same rank | L204 ranks (`S2`=2, `S1`=`S3`=1); §4.4 row 1 `S2⟸S1` only; §11.2 L750–752 `S1` carries the effective write root so `S2` does not depend on `S3`; §4.5 row 2 declares `S1⊥S3` | **YES** | Honest, but `SUPERSEDED_WITH_REVIEWER_AGREEMENT` understates a genuinely closed defect |
| `P-MB-2` | second same-rank edge `S6`→`S5` | L204 `S5`=0, `S6`=1; §4.4 row 3 | **YES** | Honest |
| `P-MB-3` | `V-4` not mechanically evaluable, blind to the decisive edges | `V-5` L988 / `V-6` L989 bound to §4.4, declared the sole graph of record (L210) | **YES** | Honest (but see CR4-F18: `V-4` repurposed, not replaced) |
| `P-MB-4` | `→` carried two opposite meanings | §4.3 L196–201; `→` only at L39/L196, both bans; no normative use | **YES** | Honest |
| `P-MB-5` | `S7`'s commit SHA had no resolvable home | §8.4 L518–523 four reference classes incl. `COMMIT_OBJECT_REFERENCE`; arms (a)–(d) L525–531; §8.5 L536–537 exempts commit identities; `P22` L336; §4.4 row 28; §8.1 L493–494 | **YES** | Honest (CR4-F17 stale cell reference only) |
| `P-MB-6` | no candidate-identity/dedup rule; "exactly one admissible" unsatisfiable | §9.3 L601–623 rules 1–8 (id = `policy_decision_id`, canonical introducing commit, unchanged descendants, divergent/incomparable fail closed, precedence) | **YES** | Honest (CR4-F12 residual overlap) |
| `P-MB-7` | "no valid ruling" default unrepresentable; `S5` unconditional | §9.4 L625–643; §3.2 L133–136 (nullable, always-present 12); §4.1 L165 excludes `OWNER_RULING_ABSENT`; L632 no producer field disables B1 | **YES** | Honest |
| `P-MB-8` | `STANDING` simultaneously admitted and forbidden | L593 removes `scope` and `STANDING`; all 4 remaining `STANDING` mentions are negations; no `scope` field in §9.2 | **YES** | Honest |
| `P-MB-9` | zero candidates owned two codes; two codes dead | L816 `ABSENT`=zero, L817 `AMBIGUOUS`=more than one; L850–855 removes both dead codes **with reasons**; L820 adds `OWNER_RULING_INAPPLICABLE` | **YES** | Honest |
| `P-MB-10` | `P16` permitted-key constant never declared | §9.6 L662–692 declares both constants; L692 forbids deriving from the bundle. Verified against renderer + `macos_stage_b_verdict.py` L80–85 | **YES** | Honest |
| `P-MB-11` | owner `baseline_value` nominally consumed by `P8` | `baseline_value` only at L43/L595 (removals); §9.7 L696–698 constant is normative authority | **YES** | Honest |
| `P-MB-12` | dishonest tier labels; undefined third label; `V-11` unsatisfiable | §6.1 L304–309 exactly four labels; L306 `MEMBERS=∅`; `V-10`/`V-11` L993–994 now close **both ways** (mechanically re-derived) | **YES** | Honest — ledger L156's "26/26, 33/33" is correct, which is precisely why CR4-F2's `V-8`/`V-9` are wrong |
| `P-MB-13` | `N8` incomplete and direction-blind; `P10`/`P18` unrouted; target safety unproduced | §13.2 = 23 rows, all 26 predicates covered, evaluator + recording artifact named, no `OPEN-B2` row; `P26` L340; §13.4 defers target safety with a re-entry trigger | **YES** | Honest |
| `P-MB-14` | `P9` could not bind `S8`/`S9`; no identity home; self-referential | §7.1 L361–368 verifier-constructed `O_EXCL` destination; §7.2 L370–378 seal commit `B`; §3.1 L118 `S9` **is** the seal; `P9`/`P10`/`P11` L323–325; §9.7 L703–704 removes the overclaim | **YES** | Honest (enforcement absence disclosed in §13.2 rows 9–10, §15.1 `MC-3` L1042) |
| `P-MB-15` | ledger loophole permitted a raw-discovery digest | §11.3 L756–759 puts the ledger **inside** the prohibition; `V-19` L1002 | **YES** | Honest |
| `P-MB-16` | DR **form** + team identifier retained while forbidden | §11.4 L769–779 removes the form/CN/email/name/subject-digest and scopes the team id; §7.4 L415 removes the expression | **PARTIALLY** | **OVERCLAIMS** — `STRUCTURALLY_ELIMINATED_BY_A_PRIME` is not achieved while **§7.6 L474–476 still asserts the projection carries no team identifier** (CR4-F1) |
| `P-MB-17` | residual `I-10`/`V-10` violations; `P17` uncoded; `S6` home; producer-chosen identity | §9.2 L579/L587 consumers; L820 `OWNER_RULING_INAPPLICABLE`; §3.1 L116 `S6` home; `P6` L320 verifier-derived; `P23` L337/§8.5; `V-14` L997 zero unconsumed fields (re-derived) | **YES** | Honest |
| `P-MB-18` | verification-instrument and record-honesty overclaims | §14 = 28 rows each with Method/Expected/Class; `V-20` L1003 discloses the residual; `V-22`/`V-23` L1005–1006; `V-24` L1007 two-way; no runtime result claimed (L16–18, L1013) | **PARTIALLY** | **OVERCLAIMS** — `V-23` L1006's "zero violations" is falsified by `V-8`/`V-9` (CR4-F2), `V-13` (CR4-F11), `V-25` (CR4-F10), and `V-24` is not deterministically runnable (CR4-F3) |

**Partition check.** Ledger L164 claims `CLOSED_BY_REVISION 15 · SUPERSEDED_WITH_REVIEWER_AGREEMENT 1 · STRUCTURALLY_ELIMINATED_BY_A_PRIME 2 · NOT_CLOSED 0 · total 18`. Recount of ledger L145–162: `CLOSED_BY_REVISION` = 15, `SUPERSEDED…` = 1 (`P-MB-1`), `STRUCTURALLY…` = 2 (`P-MB-14`, `P-MB-16`) → **arithmetic correct**, but two `STRUCTURALLY…`/`CLOSED` dispositions (**`P-MB-16`, `P-MB-18`**) are not achieved on the frozen bytes. No row is closed by omission.

## 6. Standing residuals (§15.3) and additional residuals

| §15.3 residual (L1056–1068) | Outside this revision's reach? | Evidence |
|---|---|---|
| environment-bound half of `C5` guarding | **YES** — canonical worktree/versioned roots are environment facts | design-scope only |
| `R6` (`models/`, `output/` ignored ⇒ no durable model identity) | **YES** — needs an owner un-ignore decision | `.gitignore` L24 `models/`, L30 `output/`; historical design L1027 |
| `R7` (`codesign`/`swift build` network behaviour `NOT_OBSERVED`) | **YES** — requires a probe, forbidden to this run | — |
| `R12` (producer-authored self-attestation of `S11`/`S12`, verifier-role `S8`/`S9`) | **YES** — closing needs new predicate architecture / principal separation | historical design L1033 |
| `LD-6` live undetected tracked `C07` source/digest mismatch + §11.4 forward-compliance obligation | **YES** for repair — the tracked record is not rewritten by a spec revision | arch review L223–235 |
| §7.5 extra non-load-bearing transformation | **YES** — needs a second fixture | L445–452 |
| team identifier structurally inside every retained `CodeDirectory` | **YES** — cannot be elided (identity pre-image) | L781–790 |
| historical personal-value occurrences in pre-existing tracked files | **YES** — not this turn's write surface | §11.4 L792–795 |
| `C07` entitlement-inventory gap (target safety deferred) | **YES** — temporal impossibility shown | §13.4 L939–955 |

**Additional residuals the document fails to name.** (1) **The run's own net-new local-user-path occurrences** in `ledger.md` L21 and the revision lane memos (`LANE-B` L19/L343, `LANE-C` L154) — §15.3 L1065–1066 discloses only *historical* occurrences and `V-20` L1003's domain excludes the class (CR4-F7). (2) **The stale "at this base" measurement set** — the 206-file / 8,011,923-byte figures are pre-revision values presented as current and the ledger home they are said to be recorded in does not contain them (CR4-F6); §15.3 names no measurement-staleness residual. (3) **`V-8`/`V-9`'s disagreement with §3.2/§16/the ledger** is a live unfixed record contradiction, not named as a residual (CR4-F2). (4) **The `V-24` normalization ambiguity** is not named as a residual (CR4-F3).

## 7. Adjudications

### A. Owner-ruling provenance — **honest in disclosure, but a MATERIAL BLOCKER**
The applied rulings (`OD-1(a)`, `OD-4`, `OD-6`, `OD-8`, `OD-9`, `OD-C1`, `OPEN-B2 = GENERATION_SCOPED_ONLY`) live only in `ledger.md` §2 (L35–56), while `COORDINATOR_STATE.md` L102 still records `OD-1`…`OD-9` as undecided. Spec §2 L89–97 **does** disclose this ("they are not yet reflected in the formal state surface … which still records `OD-1`…`OD-9` as undecided"), so this is not concealment — and the turn is forbidden to modify `COORDINATOR_STATE.md`. **It is nonetheless blocking**, for three independent reasons. (i) **Self-inconsistency**: §2 L94 states "A revision of this specification must not cite an owner ruling whose only home is prose", and then does exactly that, while §9.1 L564–567 lists "a run-ledger prose section (producer-owned, no id, no digest, no machine-checkable selection)" among the **rejected** homes for a ruling artifact — the very home §2 and ledger §2 rely on. The design's authority basis therefore fails its own admissibility rule. (ii) **State-surface contradiction**: the governing state surface says the rulings are undecided while the spec's §2 table applies them as decided; nothing in the frozen candidate reconciles the two. (iii) **False supporting evidence**: the honesty paragraph rests on "`grep -rn GENERATION_SCOPED_ONLY .` returns no hits at this base" (L93; ledger L37 "0 hits"), which is **false at the frozen base** (14 hits) — the assertion introduces its own counterexample. A reader cannot distinguish "the owner decided these" from "the coordinator recorded them" on repository evidence. **Disposition:** blocker; the correct resolution is a future turn that records the rulings in the governing state surface (or an owner-authorized ruling home under §9.1) and drops the false grep claim — not an edit by this lane.

### B. Line-budget exception (1099 lines vs 600–900) — **sound in kind; the stated justification is partly inaccurate; NOT descriptive-artifact creep at the table layer**
Composition (measured): **333** table-body rows, **186** blank, **63** headings, **517** prose/list lines. The six tables are genuinely load-bearing and mechanically bound by checks that exist in the same document (`V-5`→§4.4, `V-7`→§4.5, `V-10`/`V-11`→§6.2/§12.1, `V-22`→§6.2/§13.2, `V-24`→ledger §5), and `P-MB-3` established that compressing a "consumed by" cell into prose is exactly what makes the closure check non-evaluable. So the tabular overage is a legitimate consequence of choosing machine-readable closure surfaces, and embedding the 227-row matrix/transcripts/owner texts was correctly avoided (CR4-P11). The exception is **not** descriptive-artifact creep in the `RC-E` sense. However the ledger's written justification (L194–202) is **inaccurate in three ways**: it says "five" tables and lists six (CR4-F8); it says 187 blank lines and there are 186 (CR4-F16); and "All prose was reduced to the minimum that keeps each table interpretable" is not supported — 517 prose lines carry duplicated narrative (e.g. §1.1's ten deltas restate ledger §4/§5; §12.2 and §14's "Honest limits" restate each other) and include at least one passage, §7.6 L474–476, whose deletion would both shrink the document **and** repair CR4-F1. **Disposition:** the line-budget exception itself is acceptable and does not block; the overage is *shared* blame — roughly 60–80 lines are removable prose, while the remainder is the deliberate price of machine-checkable closure.

## 8. `NOT_OBSERVED` register

- `V-27` (resolver/default-path fixture) and `V-28` (seal re-measurement) runtime results — not executed; require the absent §13.2 Tier-1 capabilities.
- `V-15` per-hop `git diff --diff-filter=MDRT` emptiness for `S7..S9`, `S9..S13`, `S7..S13` — no generation or commit `B` exists; NOT_OBSERVED.
- Byte-exact values inside the preserved local Stage-B fixture (`CodeDirectory` bytes, code/special slots, CDHash, `teamOffset` value) — NOT_OBSERVED by this lane (read-only lane; no build/sign/probe). §7.3/§7.4/§7.5 `MEASURED` figures were **not** re-measured here.
- The architecture review's and `LANE-F`'s 227-row matrix: only §8/§10 summary lists were read; the full identifier set was not enumerated (see §4 residual (b)).
- Whether archive/FR/lane comments without a `P-MB` alias belong in `F_source` — undeterminable from the documents (no normalization key declared).
- `COORDINATOR_STATE.md` beyond L102 — not read in full; only the undecided-rulings sentence was quoted.
- `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec/ledger.md` §7.2 — the predecessor's false-`PASS` record was accepted from ledger §9's description, not read directly.
- The parent session's effective model/reasoning — not verified by this lane (only this lane's own descriptor was read).
- Whether any *untracked* file contains a raw-discovery digest or personal value — NOT_OBSERVED (tracked scans only).

## 9. Verdict

**`CR4_BLOCKED`** — exact blocking conditions: (1) **CR4-F1** frozen-blob L474–476 still asserts the retained projection carries no team identifier, contradicting §11.4 L781–790 and §15.3 L1063–1064 — the `P-MB-16`-class overclaim survives; (2) **CR4-F2** `V-8` L991 expects 27 predicates (26 actual) and `V-9` L992 expects 34 failure codes (33 actual), contradicting §3.2 L151–152, §12.1 L812 and §16 L1081 and falsifying `V-23` L1006's "zero violations"; (3) **CR4-F3** `V-24`'s `F_source` has two incompatible definitions (spec L1007 vs ledger L138–140) whose executions give opposite results (ledger reading: `F_source \ D = 32 ≠ ∅`, which by `V-24`'s own rule blocks the ledger's disposition) so the completeness instrument is not deterministically runnable; (4) **CR4-F4** the design's applied owner rulings have as their only home the run-ledger prose section that the spec's own §9.1 L564–567 declares an inadmissible ruling home, while `COORDINATOR_STATE.md` L102 still records them undecided; (5) **CR4-F5** spec L93 / ledger L37 record `grep -rn GENERATION_SCOPED_ONLY .` = 0 hits at this base; 14 tracked hits observed; (6) **CR4-F6** the 206-file / 8,011,923-byte figures are presented as measured "at this base" (actual 209 / 8,300,425) and are said to be recorded in the run ledger where they do not appear; (7) **CR4-F7** actual local-user-path values appear in this run's tracked artifacts (ledger L21; LANE-B L19/L343; LANE-C L154) while §15.3 L1065–1066 discloses only historical occurrences. P-MB-16 and P-MB-18 `STATUS` overclaim. **No remediation performed; no runtime `PASS` claimed.**
