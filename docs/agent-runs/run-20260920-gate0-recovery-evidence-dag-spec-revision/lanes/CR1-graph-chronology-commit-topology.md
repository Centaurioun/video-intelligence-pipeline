# CR1 — Graph / Chronology / Commit-Topology Certification (REVIEW_ONLY)

**Run:** `run-20260920-gate0-recovery-evidence-dag-spec-revision`
**Lane:** `CR1-graph-chronology-commit-topology`
**Mode:** `REVIEW_ONLY` — exactly one file written (this memo). No spec/ledger/audit/contract/plan/code/test/schema/script/`COORDINATOR_STATE.md` edit. No `git add`/`commit`/`push`/`reset`/`clean`/`checkout`. No build/sign/probe/network/model/dependency operation. No nested delegation.
**Repo root referred to below as `<repo-root>`; branch `controller/gate0/portfolio-v1`.**

---

## 1. Effective model / reasoning — VERIFIED

| Source | Command | Observed |
|---|---|---|
| own session descriptor | `zstd -d -c ~/.dsh/sessions/--…-gate0--/7ac1457e-c032-4ec8-8341-aa00aa0f4ecf/session.v3.jsonl.zstd \| grep -o '"agentModel":"[^"]*"\|"agentReasoningEffort":"[^"]*"\|"agentProvider":"[^"]*"'` | `"agentModel":"deepseek-flash"` ×1, `"agentProvider":"deepseek-official"` ×1, `"agentReasoningEffort":"high"` ×1 |
| session header | same file, first line | `"id":"7ac1457e-…"`, `"origin":"subagent"`, `"delegationDepth":1`, `"parentSession":"session-83e63a82-252f-49bd-a75d-ab503719b77e"` — matches the assigned parent |
| settings | `cat ~/.dsh/settings.yaml` | `agent-default-model: {provider: deepseek-official, model: deepseek-flash, reasoningEffort: high}` |

**Result: `deepseek-official` / `deepseek-flash` / `high` — CONFIRMED. Not `MODEL_VERIFICATION_BLOCKED`.**

## 2. Frozen subject — VERIFIED (no `CR1_BLOCKED_SUBJECT_MOVED`)

| Value | Command | Observed |
|---|---|---|
| branch | `git rev-parse --abbrev-ref HEAD` | `controller/gate0/portfolio-v1` |
| commit | `git rev-parse HEAD` / `git cat-file -t 01d4794` | `01d479440fa303bfd9e663d732f36b369c65f00c` (type `commit`) |
| path | `git show 01d4794:docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` | resolves |
| blob | `git rev-parse 01d4794:<path>` | `1c0bc3e95ceee06935f35fae407ea01389ca9550` |
| sha256 | `git show 01d4794:<path> \| shasum -a 256` | `37ad082bd3eeca08803e0d726db87264151a3dfc6063daa64d363cf5ac0aef43` |
| lines | `git show 01d4794:<path> \| wc -l` | `1099` |
| worktree copy | `shasum -a 256 <path>` | identical sha256 → reviewed bytes == frozen blob |

All five declared values match. Every line number below is the frozen blob's.

## 3. Command / observation log (re-derived, no declaration trusted)

| # | Check | Command shape | Observed |
|---|---|---|---|
| C1 | §3.1 node rows | `sed -n '110,123p' \| grep -c '^| \`S'` | **14** (ids `S0`…`S13`, 14 unique) |
| C2 | §4.1 stage rows | `sed -n '164,172p' \| grep -c '^| \*\*N'` | **9** |
| C3 | §4.2 sub-stage rows | `sed -n '182,187p' \| grep -c '^| \`N'` | **5** |
| C4 | §4.3 rank groups | parse `` `r`: `Sn`,… `` over L204–205 | **10** groups; rank map `{S0:0,S1:1,S2:2,S3:1,S4:1,S5:0,S6:1,S7:3,S8:5,S9:4,S10:8,S11:6,S12:7,S13:9}`, 14 nodes covered |
| C5 | §4.4 edge rows | `sed -n '214,251p' \| grep -c '^| [0-9]'` | **38** rows, numbers 1…38 unique, **38 distinct (consumer,consumed) pairs, 0 duplicates** |
| C6 | §4.5 non-edge rows | `sed -n '263,269p' \| grep -c '^| [0-9]'` | **7** |
| C7 | §6.2 predicate rows | `awk 'NR>=313&&NR<=340' \| grep -c '^| \*\*P'` | **26** rows; `P1`…`P26` 26 unique |
| C8 | §12.1 code rows (**by row**) | `awk 'NR>=816&&NR<=848' \| grep -c '^| \`'` | **33** rows; 33 unique codes (the digit-bearing code is `GENERATION_B_TIER1_GATE_UNMET`) |
| C9 | §13.2 `N8` rows | `awk 'NR>=888&&NR<=910' \| grep -c '^| [0-9]'` | **23** |
| C10 | §14 check rows | `awk 'NR>=984&&NR<=1011' \| grep -c '^| V-'` | **28**; `V-1`…`V-28` 28 unique |
| C11 | §5 invariants | `grep -o '\*\*I-[0-9]\+\*\*' \| sort -u \| wc -l` | **12** |
| C12 | §4.4 rank validation | `awk -F'\|' 'NR>=214&&NR<=251&&$2+0>0{…if(!(cr+0>pr+0))n++}'` | **VIOLATIONS=0 SELF=0**, all 38 `CHECK` cells `PASS`/`PASS (conditional)` |
| C13 | §4.4 rank cells vs §4.3 map | python cross-compare | **0 disagreements** |
| C14 | non-edge completeness | python: enumerate all C(n,2) shared-rank pairs vs §4.5 | 7 shared-rank pairs, 7 declared → **MISSING=[] EXTRA=[]**; **0 same-rank edges in §4.4** |
| C15 | `→` scan | `grep -n '→'` | **2 hits only**: L39 (describes rev-1 defect), L196 (declares the ban). **0 normative uses** |
| C16 | section cross-refs | `grep -o '§[0-9]\+\(\.[0-9]\+\)\?' \| sort -u` | every `§n.m` used exists as a heading; the only non-document refs are C²-scoped (`§28`, `§15.3`'s `N20`, `§7.1 items 3–4`) and read as external. **0 stale §x.y in the frozen spec** |
| C17 | consumer closure | python: `nodes − consumed` over §4.4 | **`S13` is the only node with no consumer** |
| C18 | V-10/V-11/V-12/V-14/V-22 | python closure | predicate→code gaps **0**; code→predicate orphans **0**; empty `Reachable because` **0**; every `MACHINE_REQUIRES_TIER1` predicate named by ≥1 §13.2 row **yes** |
| C19 | V-26 authority blobs | `git rev-parse 01d4794:<4 paths>` | `c0b665d7…`, `f0d070f6…`, `f6b89017…`, `1454b464…` — all four match §1 |
| C20 | ledger durability | `git cat-file -e 01d4794:<ledger>`; sha256 worktree vs blob | tracked; worktree sha256 == blob sha256 `e53edbf5…` |
| C21 | `COORDINATOR_STATE` | `git grep -n 'OD-[0-9]' 01d4794 -- docs/gates/gate0/COORDINATOR_STATE.md` | L102: "owner decisions `OD-1`…`OD-9` remain undecided — none is taken, decided or pre-empted here" |
| C22 | base-anchored measurements | `git grep -l -I '<local-user-path-substring>' <ref> \| wc -l` (value redacted by policy) | at `edfbd67`: **206**; at `01d4794`: 209 |
| C23 | `grep GENERATION_SCOPED_ONLY` | `git grep -l 'GENERATION_SCOPED_ONLY' <ref> \| wc -l` | at `edfbd67`: **0**; at `01d4794`: **4 files** (spec L85/L93/L594, ledger L37/L51, 2 lane memos) |
| C24 | tracked-bytes denominator | `git ls-tree -r -l <ref> \| awk '{s+=$4;n++}END{print n,s}'` | `edfbd67`: **674 files, 8011923 bytes**; `01d4794`: 680 files, 8300425 |
| C25 | blank separators | `grep -c '^$'`; `grep -c '^[[:space:]]\+$'`; `grep -c '^---$'` | **186** empty, **0** whitespace-only, **16** `---` rules |
| C26 | renderer consumed keys | read `scripts/stage-b-render-entitlements.py::render` | consumes `discovery["roots"]` ×8 named keys + `tool_dependency_roots` + `python_dependency_roots` + `output_root`. **No signing-identity policy is consumed.** |
| C27 | §7.3 figure home | `grep -rn '<figure>' docs/agent-runs/<run>/` | `8,011,923` / `70,154` / `0.876` / `264,342` / `265,101` appear in `lanes/LANE-C-…md` (L142/L152/L191–194/L500), **not in `ledger.md`** |

## 4. Findings

`CLASS ∈ {MATERIAL_BLOCKER, NON_BLOCKING, POSITIVE_CONFIRMATION}`. Line numbers are frozen-blob lines.

| ID | CHECK | OBSERVED | EXPECTED | VERDICT | CLASS |
|---|---|---|---|---|---|
| CR1-01 | §3.1 node rows vs §3.2 (L144) | 14 | 14 | PASS | POSITIVE_CONFIRMATION |
| CR1-02 | §4.1 stage rows vs §3.2 (L146) | 9 | 9 | PASS | POSITIVE_CONFIRMATION |
| CR1-03 | §4.2 sub-stage rows vs §3.2 (L147) | 5 | 5 | PASS | POSITIVE_CONFIRMATION |
| CR1-04 | §4.3 rank groups vs §3.2 (L148) | 10 | 10 | PASS | POSITIVE_CONFIRMATION |
| CR1-05 | §4.4 edge rows vs §3.2 (L149) | 38 (1…38, no dup) | 38 | PASS | POSITIVE_CONFIRMATION |
| CR1-06 | §4.5 non-edge rows vs §3.2 (L150) | 7 | 7 | PASS | POSITIVE_CONFIRMATION |
| CR1-07 | §6.2 predicate rows vs §3.2 (L151) | 26 | 26 | PASS | POSITIVE_CONFIRMATION |
| CR1-08 | **§14 `V-8` Expected predicate count (L991)** | **26** (counted; §3.2 L151, §6.2, §16 L1080, ledger L177/L156 all say 26) | **27** as written | **FAIL** | **MATERIAL_BLOCKER** |
| CR1-09 | §12.1 code rows vs §3.2 (L152), heading L812 | 33 | 33 | PASS | POSITIVE_CONFIRMATION |
| CR1-10 | **§14 `V-9` Expected failure-code count (L992)** | **33** (counted; §3.2 L152, L812, §16 L1081, ledger L178/L156 all say 33) | **34** as written | **FAIL** | **MATERIAL_BLOCKER** |
| CR1-11 | `N8` rows §13.2 vs §1.1 L47 ("twenty-three") | 23 | 23 | PASS | POSITIVE_CONFIRMATION |
| CR1-12 | §14 check rows vs §3.2 (L154) | 28 | 28 | PASS | POSITIVE_CONFIRMATION |
| CR1-13 | §5 invariants vs §3.2 (L153) | 12 | 12 | PASS | POSITIVE_CONFIRMATION |
| CR1-14 | §4.4 rank discipline (§4.3 law, I-1, V-5) | **0 violations / 38**; 0 rows unresolvable | 0 | PASS | POSITIVE_CONFIRMATION |
| CR1-15 | §4.4 rank cells vs §4.3 rank map | 0 disagreements | 0 | PASS | POSITIVE_CONFIRMATION |
| CR1-16 | no self edge / no future edge (V-6) | `CONSUMER==CONSUMED` = 0; `rank ≤` = 0 | 0 | PASS | POSITIVE_CONFIRMATION |
| CR1-17 | §4.5 completeness (V-7) | 7/7 shared-rank pairs; missing 0, extra 0; §4.4 has 0 same-rank edges | complete | PASS | POSITIVE_CONFIRMATION |
| CR1-18 | topology `parent(S9)=S7`, `parent(S13)=S9` | stated at L323 (`P9`), L545 (§8.6), L171 (§4.1 `N7`), L998 (`V-15`) | both stated | PASS | POSITIVE_CONFIRMATION |
| CR1-19 | per-hop additivity | all three hops `S7..S9`, `S9..S13`, **`S7..S13`** stated at I-3 L285–286, `P24` L338, §8.6 L546, `V-15` L998, `N8` row 21 L908 | three hops | PASS | POSITIVE_CONFIRMATION |
| CR1-20 | S9-restored-in-S13 detection | I-3 L286–287 names the exact case: "a modification in `S9` restored in `S13` is still caught"; L546 adds "at either hop" | explicit | PASS | POSITIVE_CONFIRMATION |
| CR1-21 | four reference classes (§8.4 L518–523) | `PATH_REFERENCE`, `FILE_BLOB_REFERENCE`, `COMMIT_OBJECT_REFERENCE`, `EXTERNAL_OWNER_RULING_REFERENCE` + arms (a)–(d) | 4 + arms | PASS | POSITIVE_CONFIRMATION |
| CR1-22 | commit SHA never a file path | §8.4 L522 "A commit SHA is never resolved by `git ls-files`; it is not a file"; §8.5 L536 exempts commit identities from path resolution; `V-16` L999 | present | PASS | POSITIVE_CONFIRMATION |
| CR1-23 | `S7` SHA home | §8.1 L493–494: forward-only homes `S10` (rank 3 < 8) and the tracked run ledger; concrete edge row 28 `NAMES_COMMIT`; §3.2 L126–129 | lawful, resolvable | PASS | POSITIVE_CONFIRMATION |
| CR1-24 | seal `B` SHA home | §3.2 L126–129 + §7.5 L464–466 (commit SHA resolved from the object DB; manifest also records `B`'s tree SHA + blob ids); edge row 29 `NAMES_COMMIT` | lawful, resolvable | PASS | POSITIVE_CONFIRMATION |
| CR1-25 | `S13`/commit `E` commit-identity home | no in-graph or ledger recording home is stated: `S10` must **exclude** `S13`'s SHA (L187, L844), and the forward-recording sentence at §3.2 L126–129 / §8.1 L493 names only `S7` and `B`. Falls back to §8.4 arm (c) reachability only | a named home | GAP | NON_BLOCKING |
| CR1-26 | `S2 ⟸ S1`; `S2` independent of `S3` | edge row 1 `RENDERS_FROM` rank 2>1; **no `S2` row has `S3` as CONSUMED**; §11.2 L751–752 states `S2` depends on `S1` alone, hence no `S3` dependency | as declared | PASS | POSITIVE_CONFIRMATION |
| CR1-27 | `S1⊥S3` real basis | §4.5 row 2 basis (L264) + §3.1 L113 (`S3` carries no copy/digest/path/subtree of `S1`) + §11.2's complete render-input field set; no `S1` byte/digest/path appears in `S3`'s declared field list | real basis | PASS | POSITIVE_CONFIRMATION |
| CR1-28 | `S4` carries no post-build value; no backward `S4 ⟸ S9` | `S4` has **zero out-edges** (only consumed at rows 8, 16); §3.1 L114; `P14` L328 (post-build values live only in the seal's `identity.json`, "never in `S4`"); §11.4 L771–773; `N8` row 14 tests exactly the wrong placement | none | PASS | POSITIVE_CONFIRMATION |
| CR1-29 | `N2` intra-stage order governed by an invariant | I-7 L290–292: "no artifact's bytes depend on a later **rank** — ranks are finer than stages, so this also governs the `S2 ⟸ S1` order inside `N2`"; §4.2 L189–192 | required | PASS | POSITIVE_CONFIRMATION |
| CR1-30 | acyclicity by construction | all 38 edges strictly decrease rank; §4.6 L271–275 argument valid; **every §3.1 identity/digest-home cell maps to a listed §4.4 edge**; §4.4 L210 bars prose-inferred edges | DAG | PASS | POSITIVE_CONFIRMATION |
| CR1-31 | `→` in a normative sense | 2 hits (L39, L196), both descriptive/ban | 0 normative | PASS | POSITIVE_CONFIRMATION |
| CR1-32 | stale `§x.y` in the frozen spec | 0 | 0 | PASS | POSITIVE_CONFIRMATION |
| CR1-33 | §16 L1079 "**five** machine-readable tables" | six enumerated in the same sentence (L1080–1081); ledger §6.1 L195 says **six** | five | FAIL | NON_BLOCKING |
| CR1-34 | §3.1 L105–106 "every node has … at least one named consumer" + `V-13` (L996) "zero gaps" | `S13` has no consumer (C17); `V-13` cannot reach zero gaps | ≥1 consumer / zero gaps | FAIL | NON_BLOCKING |
| CR1-35 | `V-25` placeholder scan (L1008) | the Method cell is itself the document's only `TBD`/`TODO` occurrence (1 hit); literal execution yields 1 ≠ 0 | zero | FAIL (literal) | NON_BLOCKING |
| CR1-36 | §3.1 L114 "the signing-identity policy **the renderer** and signer consume" | measured renderer consumes 8 roots + 2 dependency lists + write root only (C26); §11.2 L747–748 states that set is complete "matching the script's consumed keys exactly" — contradiction | no signing policy in the render path | FAIL | NON_BLOCKING |
| CR1-37 | §7.3 L396–397 "the tracked-bytes denominator and the local-user-path occurrence count … are recorded **in the run ledger**" | neither figure is in `ledger.md`; both are in `lanes/LANE-C-…md` (L152/L194/L500) at the same commit | recorded in the ledger | FAIL (mis-named home) | NON_BLOCKING |
| CR1-38 | `V-23` L1006 "no §14 row's Expected names a result its Method cannot produce … zero violations" | falsified by CR1-08, CR1-10, CR1-34, CR1-35 (4 rows) | zero | **FAIL** | **MATERIAL_BLOCKER** (entailed by CR1-08/CR1-10) |
| CR1-39 | ledger §6.1 L200 "187 lines are blank separators" | measured 186 empty, 0 whitespace-only, 16 `---` | 187 | FAIL (off by one) | NON_BLOCKING |
| CR1-40 | ledger §2 L55 / §4 L122 "the specification's **§2.3**" | the spec's §2 has **no subsections**; the spec itself (L96–97) correctly says "this section" | existing section | FAIL (stale ref) | NON_BLOCKING |
| CR1-41 | §2 L93–94 / ledger L37 `grep GENERATION_SCOPED_ONLY` → "no hits at this base" | true at the declared spec-writing base `edfbd67` (0 hits); false at the frozen revision commit `01d4794` (4 files, incl. the spec's own L85/L93/L594) | base-anchored claim | PASS at `edfbd67` | POSITIVE_CONFIRMATION (base-dependent, see note) |
| CR1-42 | §7.6 L478 "**206** tracked files"; §7.3 L396 "the 8,011,923 tracked bytes" | `edfbd67`: 206 files / 674 files / 8,011,923 B — exact | match | PASS | POSITIVE_CONFIRMATION |
| CR1-43 | `V-26` authority blobs | 4/4 match §1 | match | PASS | POSITIVE_CONFIRMATION |
| CR1-44 | V-10/V-11/V-12/V-14/V-22 closure | 0 gaps / 0 orphans / 0 empty cells / all 26 predicates gated | 0 | PASS | POSITIVE_CONFIRMATION |

### Blocking condition (exact)

`V-8` (L991) declares the §6.2 predicate count as **27**; the countable value is **26**, and every other declaration in the frozen blob and in the run ledger says 26. `V-9` (L992) declares the §12.1 code count as **34**; the countable value is **33**, and every other declaration says 33. Consequently the two `DOCUMENT_CHECK` rows cannot pass as written, and `V-23`'s "zero violations" is falsified by the document's own text. The run ledger's own record proves the direction of the error: ledger L117 — "counts **27→26** predicates, **34→33** codes" — and ledger L177–178 record 26/33 as PASS.

**No graph, rank, edge, non-edge, topology, acyclicity, reference-class or commit-home defect was found.** The blocker is two stale `Expected` cells (plus the entailed `V-23` claim); it is narrow and mechanically determined, not structural.

## 5. Adjudication A — owner-ruling provenance (`ledger.md` §2 as the durable home)

**Evidence.** (i) `ledger.md` is tracked and byte-identical at the frozen commit (C20). (ii) `COORDINATOR_STATE.md` L102 still records `OD-1`…`OD-9` as undecided (C21) and was not modifiable this turn. (iii) The spec states the limitation itself (L89–97) and names the ledger as the home. (iv) The ledger §2 table carries no `policy_decision_id`, no digest and no reference tuple, and the spec's own §9.1 **L566 explicitly lists "a run-ledger prose section (producer-owned, no id, no digest, no machine-checkable selection)" among the REJECTED homes** for a governed ruling. (v) The ledger is coordinator-authored; the underlying direct owner instruction is not independently verifiable from any tracked artifact.

**Verdict: ACCEPTABLE as an interim durable record for this design revision; NOT a material blocker — but NOT a lawful `S5`/`S6` home.** Reasons: the revision is a `…_REVISION_DRAFT` design that authorizes nothing, claims no `PASS`, and makes the lawful ruling path (`docs/gates/gate0/rulings/<RULING_ID>.md`) a Tier-1 prerequisite (§13.2 row 2, L889) while explicitly requiring a future turn to update §2 by reference (L94–97). The ledger therefore carries the design provenance honestly and durably **without** being treated as resolving `OD-1`…`OD-9` in the governing state surface. Conditions that must accompany acceptance: (1) no generation may consume these rulings as `EXTERNAL_OWNER_RULING_REFERENCE` until they exist at the governed path with a `policy_decision_id` and digest; (2) §2's provenance paragraph and ledger L55/L122 must stop citing the nonexistent "§2.3" (CR1-40); (3) the limitation is `NOT_OBSERVED`-class as to the owner instruction itself.

## 6. Adjudication B — line budget (1099 lines vs the 600–900 target)

**Evidence.** 1099 lines; 333 table rows; 186 empty lines; 16 `---` rules; six load-bearing tables (§4.4 38 rows, §4.5 7, §6.2 26, §12.1 33, §13.2 23, §14 28 = 155 rows + headers). The overage is **+199 over the 900 ceiling (~22 %)**, stated honestly in the spec §16 L1074–1088 and justified in `ledger.md` §6.1 L192–202 exactly as the inherited rule requires. `RC-E` is addressed by referencing the 227-row matrix, transcripts and owner texts by path/blob rather than embedding them (L1085–1088). §16 L1090–1091 forbids adding a node/stage/rank/predicate/code without naming what it replaces.

**Verdict: ACCEPTABLE (NON_BLOCKING).** The target is a size-discipline heuristic, not a content rule; the overage is structural — the enumerated closure tables are precisely the surface demanded by the `P-MB-*` findings — and no repeated narrative is embedded. Two corrections belong to the same family but are not disqualifying: §16's "five" must read six (CR1-33), and ledger §6.1's "187 blank separators" measures 186 (CR1-39). Recommendation: no further growth; the ledger's own §16 discipline already says so.

## 7. `NOT_OBSERVED` register

| Item | Why not observed |
|---|---|
| Any runtime execution of a generation; any `PASS` | No generation has run; no subject instance exists; the spec claims none (L16–20) |
| `V-15` (`S7`/`S9`/`S13` instance), `V-27`, `V-28`, and every `MACHINE_REQUIRES_TIER1` check | Requires §13.2 capabilities and real commits; commit `E` does not exist |
| §7.3/§7.4/§7.6 fixture measurements (byte counts, slot digests, zlib size, `teamOffset`, `sha256(CodeDirectory)`) | Fixture kept in an untracked scratch dir; not inspected by this lane (CR3/CR4 scope) |
| §13.2 "Exists today" column (13 `NO`, 2 `PARTIAL`) | Not re-run; outside lane scope |
| The direct owner instruction underlying ledger §2 | No independent tracked artifact records it; only coordinator-authored prose |
| Whether a later auditor can reconstruct/semantically inspect the elided `Requirements`/`CMS` bytes | Unavailable by design (§7.4) |
| `S13`'s commit-object existence / recording home | Forward requirement of a future generation (CR1-25) |

## 8. Verdict

**`CR1_BLOCKED` — blocking conditions: `V-8` Expected predicate count 27 ≠ 26 counted (§14 L991 vs §3.2 L151 / §6.2 / §16 L1080 / ledger L117, L177); `V-9` Expected failure-code count 34 ≠ 33 counted (§14 L992 vs §3.2 L152 / L812 / §16 L1081 / ledger L117, L178); and the entailed falsification of `V-23`'s "zero violations" (§14 L1006). No graph/rank/edge/topology/acyclicity/reference-class defect exists — all other checks in this lane are PASS.**
