# Lane A — `spec-anchor`: governing-authority anchors at `813f1982`

- Date: 2026-10-25. Worktree base SHA: `813f1982416fda7cb5619c903a607df148df2140` (= origin/main, PR #204). PR #203 merged at `13e3c96d5be8a22564a52dd34cdaad7085b86291`.
- Lane type: docs-only, read-only except this memo. **This memo creates no authority.** It resolves citations; it does not choose a policy.
- Status: verification complete for the documents listed below; no test suite, verifier, or source execution was run in this lane.

## Method (commands actually run)

- `git rev-parse HEAD` → `813f1982...`; `git status --porcelain` → clean (no tracked/untracked changes at start).
- Full/partial reads (read tool): disposition packet 394 lines; `authority-disposition-matrix.md` 93 lines; `2026-10-25-g3-a3-aprime7-bounded-owner-decision.md` 66 lines; `src/gate3/AGENTS.md` 17 lines; composition design 464 lines (§§6,7,10–19); WBS rows; handoff rows; `CHATGPT_CONTINUITY_START_HERE.md:130-152`.
- `git diff --stat 7b72e2b3..HEAD -- <anchor docs + container.py/fixturegen.py/real_source_probe.py>` → only `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` changed (+4 lines at top); the other anchor docs and code files are unchanged in content.
- `git show 7b72e2b3:<file> | sed -n ...` vs current `sed -n ...` for WBS/handoff drift.
- `grep -n` for every cited anchor; `grep -rn` for `ORDINAL_DISPLACEMENT`, `tkhd`, `NO DELTA`; `test -d docs/gates/gate3` → MISSING.
- No tests, verifier, network, or media access. All runtime/code claims below are CODE-STATE from static inspection unless marked MEASURED (quoted from the packet).

## Anchor table (all at 813f1982)

### A. Root `AGENTS.md` (192 lines)

| Anchor | Verbatim (≤2 lines) | Grants / denies |
|---|---|---|
| `AGENTS.md:58` (item 10) | "Record source identity/revision, run/attempt identity, artifact provenance, model/tool/configuration identity, evidence state, and applicable policy for every derived claim that later work materializes." | Grants the duty to record demuxer identity (B-10); denies treating an unrecorded build as observed. |
| `AGENTS.md:67` (item 13) | "When evidence is absent, write `NOT_OBSERVED` rather than guessing." | Requires `NOT_OBSERVED`; denies inferring a mapping proof. |
| `AGENTS.md:90` (item 18) | "Verify important claims with actual commands or primary current documentation as appropriate. Do not label unobserved state as `VERIFIED`." | Denies `VERIFIED` without execution. |
| `AGENTS.md:50` (item 7) | "Never fabricate sub-second or frame-accurate timestamps." | Denies any timestamp-based identity shortcut. |
| `AGENTS.md:46` (item 6) | Five evidence classes; `NOT_OBSERVED` is "an availability/status condition, not an evidence class". | Classifies acceptance claims. |
| `AGENTS.md:106` (item 24) | "Code/tests live in commits; scheduler state and Problem records use compact machine-readable artifacts... Do not require a narrative Markdown memo from every child and do not use chat as the only durable record." | A lane memo is durable evidence, not authority; denies chat-only records. |
| `AGENTS.md:192` (item 59) | "DEVELOPMENT SOURCE-AUTHORIZATION ENFORCEMENT IS DISABLED BY OWNER DECISION (2026-10-24)." | No grant/witness bureaucracy; denies fabricated `AUTHORIZED_CURRENT`/`PASS`. |
| (absence) | `grep -n "gate3\|tests/\|docs-only\|NO DELTA\|T1–T11" AGENTS.md` → only unrelated items `:96,:191`. | **Root AGENTS names no subtree freeze and no `tests/**` rule.** A docs-only lane therefore needs no root source authority and receives none. |

### B. `src/gate3/AGENTS.md` (17 lines)

| Anchor | Verbatim | Grants / denies |
|---|---|---|
| `src/gate3/AGENTS.md:5` | "Read repository root `AGENTS.md` and `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` before changing this subtree." | **CODE-STATE: that path is MISSING at 813f1982** (`test -d` fails); matrix:M8 still true. Dangling pointer. |
| `src/gate3/AGENTS.md:7` | "T1–T11 are frozen. Do not redesign them." | Freezes T1–T11; does **not** by itself create a `src/gate3/**` no-delta rule (matrix `:28` notes the same). |
| `src/gate3/AGENTS.md:13` | "Every behavior change requires observed RED → minimal GREEN → refactor/regression." | Behaviour changes need RED; a docs-only lane cannot produce GREEN. |
| `src/gate3/AGENTS.md:15` | "Obey the repair/task's exact writable ownership. Do not widen your own scope." | Binds this lane to one memo. |
| `src/gate3/AGENTS.md:9-12` | Preserve provenance; no silent evidence upgrade; immutable media; synthetic/local only. | Denies real-media or upstream-evidence shortcuts. |

### C. S1 — Root G design (the actual "S1 §8" source)

`docs/superpowers/specs/2026-09-25-root-g-real-source-temporal-revision-closure-design.md`

| Anchor | Verbatim | Grants / denies |
|---|---|---|
| `:155` (§3.4) | "Root G MUST NOT call `parse_iso_bmff_timing` (or any other container parser) inside `real_source_service.py` to recreate a measurement the authoritative refinement path already produced." | Denies composition inside `prepare_real_source` (A-1); says nothing about `tkhd`. |
| `:53` (§1.3) | Within "What this spec is NOT authority for": "- Gate-3 changes (`src/gate3/**`);" | Root G grants no Gate-3 write. |
| `:340` (§8 table) | "\| `src/gate3/**` \| NO DELTA \| Uses the existing, unmodified `gate3.plan.new_revision`; no predicate, bound or record shape changes \|" | **A Root-G interface-delta row with a stated reason** — not a general frozen-subtree rule. matrix `:84` / packet `PA-5` promote it into "S1 §8 `src/gate3/**` = NO DELTA". |
| `:346` (§8 table) | "\| Existing test files outside the five-path scope \| NO DELTA \| Explicitly outside Root-G authority \|" | Root-G-scoped; grants no general `tests/**` freeze. |

### D. `docs/decisions/2026-10-25-g3-a3-aprime7-bounded-owner-decision.md` (66 lines)

| Anchor | Verbatim | Grants / denies |
|---|---|---|
| `:3` | "`DESIGN_DECISION_APPROVED_BY_OWNER_IN_CHAT`" / "`SOURCE_IMPLEMENTATION_NOT_STARTED`" / "`INTEGRATION_NOT_AUTHORIZED_BY_THIS_RECORD`". | Approves a bounded design; grants no integration. |
| `:5` | Owner: "verdiğin iki promptu başlattım. önerini de onaylıyorum." ... "Do not infer consent for operational work." | Denies reading A′-7 as A-7 adoption. |
| `:24` | "`stream_identity_derivation`: exact nonempty `str` naming the parser's actual selection mode; this **does not prove** equality with an FFprobe global stream index;" | The owner-approved sealed field explicitly denies FFprobe-global equality (B-3). |
| `:27` | "Result: **20 body keys + `evidence_sha256` = 21 total evidence keys**, closed exact set... do not alter frozen `src/gate3/container.py`." | Denies adding a stored proof key without a D-2 successor (B-3); denies container.py edits (B-2). |
| `:44` | "**A-1 composition placement, A-5 stable names, A-6 dedicated composition module, A-7 FFprobe-global↔ISO-BMFF track correspondence, A-11 provenance derivation, and A-12/IT-6 terminal-tail policy remain PENDING** where not already narrowly authorized." | A-7 remains PENDING (B-1). |
| `:45` | "**IT-8 remains PARKED_BLOCKED**. A′-7 does not invent a snapshot in the fixture chain or establish stream mapping." | Denies fixture/snapshot inference (B-7). |
| `:47` | "No edits under `src/gate3/**`, Gate-0, shared preview/verifier, and no change to v1 historical evidence contracts in this scope." | Scope-bound to the A′-7 record; bars gate3 there; **does not name `tests/**`**. |

### E. `docs/agent-runs/2026-10-25-g3-cprime-v1/authority-disposition-matrix.md` (93 lines; unchanged since packet base)

| Anchor | Verbatim | Grants / denies |
|---|---|---|
| `:29` (A-7) | "(c) PENDING ... Design §18: "Not resolved here." ... **Decision (Owner/contract owner):** adopt a mapping rule or the refusal rule. Interim code may implement **refusal only** ..." | B-1/B-2 require a new Owner + contract-owner disposition; refusal-only interim is the only grant. |
| `:28` (A-6) | "(c) PENDING ... New module `src/gate3/composed_temporal.py` ... **Decision (Owner/contract owner):** approve a new Gate-3 module and resolve the §13-vs-§17 inconsistency ... S9 freezes T1–T11 but neither bars nor authorizes a new file." | No Gate-3 module approved; only `composed_temporal.py` is even named as a candidate (B-2). |
| `:27` (A-5) | "(c) PENDING ... Failure-code names are a cross-contract surface ... **Decision (contract owner):** freeze the §11 names ... or require reuse of existing codes." | Refusal/acceptance code naming is not delegated. |
| `:23` (A-1), `:33` (A-11), `:38` (IT-3) | A-1 "(c) PENDING"; A-11 "(b) AUTHORIZED_BY_OWNER_APPROVAL (refusal subset only)"; IT-3 "(c) PENDING ... Blocked on A-6 ..., A-5..., A-3..., A-7". | A-7 blocks IT-3 acceptance; A-11 refusal subset proceeds. |
| `:43` (IT-8) | "(b) AUTHORIZED_BY_OWNER_APPROVAL ... refusal subset only. Do not fabricate or derive byte/stream/timescale facts without a separate disposition." | Covers B-5 refusal hardening; denies derivation. |
| `:62` (READY NOW 3) | "IT-8 refusal-only: guard must require `source_bytes_sha256`/`stream_index`/`media_timescale` rather than vacuously skip." | B-5 is explicitly READY without new authority. |
| `:73` (blocked table A-7) | "**Owner + contract owner** ... Choose explicit probe→trak mapping rule or uniform refusal when a non-video stream precedes the selected video. Refusal branch may be implemented meanwhile." | Names the exact decision owners for B-1/B-2. |
| `:84` (NOT AUTHORIZED) | "Editing `src/gate3/container.py` or `src/gate3/refinement.py` in V1 (design §13 leaves both untouched; S1 §8 `src/gate3/**` = NO DELTA)." | Bans those two files in V1; the parenthetical is the promoted S1 reading (see Drift/Risks). |

### F. `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md` (377 lines)

| Anchor | Verbatim | Grants / denies |
|---|---|---|
| `:1` | "**2026-10-25 — POST-#202/#203 WBS RECONCILIATION (source/docs only; latest).**" ... "**A-7 adoption remains [ ] / PENDING**, even though the documentation packet is [x] ... IT-8 stays PARKED_BLOCKED." | Latest checkpoint; A-7 not adopted. |
| `:9` | (Wave-3 checkpoint) "IT-8's actual obstacles are FFprobe-global↔ISO-BMFF-track proof (A-7) and missing snapshot in fixture preview, **not** a missing v2 copy..." | Defines IT-8's blockers (packet cites this as WBS `:7`). |
| `:15` | "**LATEST WBS TRACKING RECONCILIATION (checkpoint only; not new Gate authority).**" | Checkpoint, not authority. |
| `:255` | "**A-7(c) refusal-only namespace protection (synthetic):** PR #183 ... **A-7 positive FFprobe-to-trak mapping decision remains PENDING and IT-8 remains PARKED_BLOCKED.**" | Refusal-only shipped; positive mapping PENDING (B-5 vs B-1). |
| `:256` | "**A-7 positive-mapping alternatives and synthetic RED packet prepared (docs-only):** ... This checkbox closes documentation, **not** acceptance or implementation." | Docs-only packet is [x]; grants nothing. |
| `:257` | "**[ ] A-7 positive-mapping adoption (PENDING; documentation packet prepared):** ... **Adoption is NOT granted:** A-7 stays `PENDING`, IT-8 stays `PARKED_BLOCKED`, `src/gate3/**` is unchanged, and no mapping behaviour is implemented." | **Authoritative current pending row**; B-1 needs new disposition. |
| `:258` | "**A′-7 schema-v2 temporal evidence (synthetic source-only):** ... `IT-6 (G-4)` terminal-tail admission remains PENDING; A-5 refusal namespace, positive stream mapping, full C′ composition and real-media IT-8 remain NOT COMPLETED..." | Bounds A′-7; mapping remains open. |

### G. `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` (754 lines)

| Anchor | Verbatim | Grants / denies |
|---|---|---|
| `:3` (new latest block) | "The A-7 contract owner has **NOT adopted** that rule and no positive mapping source code was changed; **A-7 = PENDING, IT-8 = PARKED_BLOCKED**." | Consistent with matrix/WBS; no adoption. |
| `:25` (A′-7 & A-7 checkpoint) | "**A-1 composition placement, A-5 failure-code/consumer policy, A-6 module, A-7 provable stream mapping, A-11 residual and IT-8 fixture-chain snapshot custody remain PENDING/BLOCKED** and must not be inferred as complete." | Denies inferring completion; "do not invent a mapping". |

### H. `docs/project/CHATGPT_CONTINUITY_START_HERE.md` (181 lines; unchanged since packet base)

| Anchor | Verbatim | Grants / denies |
|---|---|---|
| `:137` | "**A-7:** FFprobe **global stream index** and ISO-BMFF `trak` **ordinal** are different namespaces; same integer ≠ proven match. Only explicit source-backed correspondence may admit; otherwise **fail-closed refusal**. A-7 refusal-only path can be prepared independently where contract permits." | Authorizes refusal-only preparation; denies guessed mapping. |
| `:146` | "**Parallel READY actions after verifying live main:** ... such as A-7 **refusal-only** negative tests with no guessed mapping ..." | B-5 preparation is READY; not adoption. |
| `:148` | "Once A-3 is accepted and scope frozen: ... Gate-3 IT-8 still requires a separate A-7/snapshot capture decision." | IT-8 remains blocked on A-7. |

### I. `docs/superpowers/specs/2026-10-25-gate3-dual-temporal-authority-composition-design.md` (464 lines; `DESIGNED_PENDING_APPROVAL`)

| Anchor | Verbatim | Grants / denies |
|---|---|---|
| `:158` (§6) | "[T]he container index is the *N-th timing-bearing `trak`*. These coincide for the current synthetic corpus but are **not logically the same namespace**..." | States the (incorrect — see code below) premise; grants no mapping. |
| `:280` (§11) | "\| `TEMPORAL_AUTHORITY_STREAM_IDENTITY_DIVERGENCE` \| probe video index cannot be mapped to the container trak selector \| yes \|" | The design's named divergence code. |
| `:306` (§11.1) | "differing stream identity \| index-level only; `ffprobe` global stream index vs `moov` `trak` ordinal is **unasserted** (`container.py:166-171`) \| `TEMPORAL_AUTHORITY_STREAM_IDENTITY_DIVERGENCE` (OQ-1 decides the mapping rule)" | Marks identity unasserted; OQ-1 decides. |
| `:333` (§13) | "**New evidence object** `ComposedSourceTemporalAuthority` (schema `vip_fvs.composed_temporal_authority.v1`)..." | Names an `vip_fvs.` schema id (see §13-vs-§17 drift). |
| `:339` (§13) | "**`src/gate3/temporal.py` (T1–T11)** untouched ... **`src/gate3/refinement.py` and `container.py` are untouched in V1** — which is why V1 needs no new Gate-3 authority; V2 does (A-9)." | Denies Gate-3 edits in V1; does not authorize a new module. |
| `:373` (§14 F-6) | "the refusal works, but `ffprobe` stream indices and container `trak` indices are different namespaces (OQ-1)." | Describes namespaces as different (no timing-filter claim here). |
| `:427` (§17 A-6) | "Approve `src/gate3/composed_temporal.py` as a new Gate-3 module (T1–T11 untouched)." | Contradicts `:339`; requires owner approval. |
| `:428` (§17 A-7) | "**A-7:** Decide OQ-1 (stream index namespace) — see §18." | Cross-reference only; asserts no premise. |
| `:439` (§18 OQ-1) | "`container.py`'s selector counts timing-bearing `vide` traks ... Needs either (a) an explicit probe→trak mapping rule, or (b) a refusal ... **Not resolved here.**" | The authoritative open question; B-1 needs a new disposition. |
| `src/gate3/container.py:165` | `traks=[x for x in _boxes(raw,moov[0],moov[1]) if x[0]==b"trak"]` | Enumerates **all** direct `moov/trak` children. |
| `src/gate3/container.py:167-169` | `for idx,(_t,a,b,_p) in enumerate(traks): ... if t:t["traks_index"]=idx;timing.append(t)` | Assigns the ordinal **before** the timing filter (all-trak ordinal). |
| `src/gate3/container.py:171,199` | `selected,identity=_select_stream(timing,selected_stream_index)`; `"stream_count":len(traks)` | Selector and count are all-trak, not "timing-bearing vide trak". |

## Drift list (packet citation → corrected anchor at 813f1982)

1. **WBS**: packet's `:252` → **`:255`** (A-7(c) refusal-only); `:253` → **`:258`** (A′-7); `:7` → **`:9`** (Wave-3/IT-8 obstacles); `:13` → **`:15`** (tracking reconciliation). Cause: four new checkpoint rows inserted above (current `:1`, `:3`, `:5`, `:7` region).
2. **WBS rows absent from the packet's crosswalk**: `:1` (post-#202/#203 reconciliation), `:256` (docs-only packet [x]), and **`:257` (adoption `[ ]` PENDING)** — `:257` is now the authoritative "not adopted" row; packet's `:252` is only the refusal-only row.
3. **`docs/project/01_CURRENT_STATE_AND_HANDOFF.md`**: +4 lines inserted at the top (verified by `git diff`), so its older line numbers shift +4. The A′-7 & A-7 checkpoint now sits at `:25`; the latest block is `:3`. Any numeric citation into 01 from the packet base must shift +4.
4. **Design premise citation is overbroad.** Packet line 392 cites design `:158,:306,:373,:428,:439` as all asserting the container selector addresses the "N-th timing-bearing `vide` trak". Correct content: `:158` and `:439` assert the timing-bearing predicate; `:306` says "`moov` `trak` ordinal"; `:373` says "container `trak` indices" with no timing filter; `:428` is only "Decide OQ-1 ... see §18" and asserts nothing. Corrected premise anchors: `design:158` + `design:439` + code `container.py:165-169` (which contradicts them).
5. **Design internal cross-reference drift**: `design:158` says "see §15 OQ-1"; OQ-1 is §18 (`:439`). CODE-STATE doc defect, not authority.
6. **Design code citation drift**: `design:306` cites `container.py:166-171`; actual all-trak ordinal assignment is `:165-169` (selector at `:171`). 1–2 line drift, no meaning change.
7. **Packet §2 crosswalk anchor for "FFprobe global index"** (`src/vip_fvs/real_source_probe.py:163-167,198-206`) **does not resolve to index logic**: `:163-167` is the ffprobe argv (`-show_streams ...`), `:198-206` is canonical JSON/digest publication. Correct anchors: `src/vip_fvs/real_source_probe.py:98-117` (`_select_stream`; `stream["index"]` used at `:110,:114`), `:191`, `:217`.
8. **No drift**: matrix `:27-29,:38` resolve as claimed (A-5, A-6, A-7, IT-3); a3 `:24,:27,:32,:44,:45,:47` resolve as claimed (`:32` = frozen v1 `bind_temporal_authority` signature/shape); CHATGPT `:137,:146,:148` resolve as claimed (file unchanged since packet base).
9. **§13-vs-§17 inconsistency confirmed** (matrix `:28` already demands resolution): `design:333` names an `vip_fvs.`-prefixed schema id and `design:339` says V1 needs "no new Gate-3 authority", while `design:427` requires approving a new `src/gate3/composed_temporal.py` module.
10. **Dangling authority pointer**: `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` required by `src/gate3/AGENTS.md:5` is MISSING at 813f1982 (CODE-STATE; matrix:M8 unchanged).

## Authority split for B-1, B-2, B-3, B-5, B-7, B-10

| Item | Verdict | Governing clause |
|---|---|---|
| **B-1** adopt `P2` verified positional identity | **needs-new-disposition** | `authority-disposition-matrix.md:29` "(c) PENDING ... **Decision (Owner/contract owner):** adopt a mapping rule or the refusal rule"; `design:439` "**Not resolved here.**"; `WBS:257` "**Adoption is NOT granted:** A-7 stays `PENDING` ... no mapping behaviour is implemented"; `a3:44` lists A-7 as remaining PENDING; `a3:24` states the sealed field "does not prove equality". |
| **B-2** placement of a `tkhd` reader (new `src/gate3/` module) | **needs-new-disposition** | `matrix:28` "(c) PENDING ... **Decision (Owner/contract owner):** approve a new Gate-3 module and resolve the §13-vs-§17 inconsistency"; `matrix:84` "Editing `src/gate3/container.py` ... NOT AUTHORIZED"; `WBS:257` "`src/gate3/**` is unchanged"; `a3:47` "No edits under `src/gate3/**`". No document grants a new Gate-3 module for A-7; `composed_temporal.py` is only the A-6 candidate. |
| **B-3** store the mapping proof vs re-derive it | **needs-new-disposition** | `a3:24` (derivation "does not prove equality"); `a3:27` "**20 body keys + `evidence_sha256` = 21 total evidence keys**, closed exact set"; packet S4 stop-and-report ("recording the proof ... is an A′-7 D-2 successor schema amendment, not S4"). Re-derive-only still depends on B-1. |
| **B-5** harden the refusal surface before A-7 | **covered (refusal-only), with scope caveat** | `matrix:33` A-11 "(b) AUTHORIZED_BY_OWNER_APPROVAL (refusal subset only)"; `matrix:43` IT-8 "(b) ... refusal subset only. Do not fabricate or derive byte/stream/timescale facts"; `matrix:29` "Interim code may implement **refusal only**"; `matrix:62` "IT-8 refusal-only: guard must require ..."; `WBS:255` A-7(c) refusal-only [x]; `CHATGPT:137` "A-7 refusal-only path can be prepared independently where contract permits." Caveat: `a3:47` bars "shared preview/verifier" edits *in the A′-7 scope*, on the very surface `matrix:33/:43` authorize (Risk 2). |
| **B-7** `src/gate3/fixturegen.py` delta | **needs-new-disposition** | `src/gate3/fixturegen.py:21` (`_tkhd`) and `:65` (`trak` construction) are inside the frozen subtree; `matrix:84` (S1 §8 no-delta); `WBS:257` "`src/gate3/**` is unchanged"; `a3:47` "No edits under `src/gate3/**`". No grant exists for test-fixture-generator edits inside `src/gate3`. |
| **B-10** record the demuxer build before `P2` acceptance | **split**: recording duty **covered**; acceptance precondition **needs-new-disposition** | Recording: `AGENTS.md:58` (item 10) + `AGENTS.md:90` (item 18). Making a recorded build a *precondition of P2 adoption* adds a condition to the A-7 decision itself, so it inherits B-1's status (`matrix:29`; `design:439`; `WBS:257`). |

## NOT_OBSERVED

- No document at 813f1982 states a general, Root-G-independent `src/gate3/**` NO-DELTA freeze: **NOT_OBSERVED**. The only primary text is `S1:340`, a Root-G interface-delta row with a reason; `matrix:84` and packet `S2`/`PA-5` promote it.
- No document at 813f1982 freezes or authorizes `tests/**` generally: **NOT_OBSERVED**. `a3:47` names only `src/gate3/**`, Gate-0, shared preview/verifier; `S1:346` is Root-G-scoped. Packet `PA-5` ("`src/gate3/**` and `tests/**` take no delta", packet:295) is **not supported** by the cited `a3:47` for `tests/**`.
- No Owner/contract-owner disposition adopting `P2` or a `tkhd` reader was located: **NOT_OBSERVED**.
- Demuxer/`ffprobe` build identity: **NOT_OBSERVED** (the packet records only "ffprobe 9.0.2 measured"; no build record).
- Real-media validation of `streams[i].id` ↔ `tkhd.track_ID` equality: **NOT_OBSERVED** (synthetic only; packet E-23).
- The packet's 1223 passed / 1 xfailed suite and 14-case predicate probe are CODE-STATE captured at `7b72e2b3`; not rerun at 813f1982 (**NOT_OBSERVED at this base**).
- Matrix-cited companion sources S2/S3/S5/S6/S8/S9/S10 were not read in this lane beyond S1: **NOT_OBSERVED** here.

## Risks — authority ambiguities the packet must not paper over

1. **`S1 §8` is scope-bound, not a subtree freeze.** `S1:340` says NO DELTA *because* Root G "uses the existing, unmodified `gate3.plan.new_revision`" — an interface-delta claim. `matrix:84` and packet `S2`/`PA-5` convert it into "`src/gate3/**` = NO DELTA" without the reason. Under a literal-subtree reading B-2/B-7 are barred; under a scope-bound reading they are ordinary deltas that still need their own grant. No primary text selects a reading.
2. **`a3:47` vs `matrix:33/:43` conflict on `real_preview_verifier.py`.** `a3:47` says "No edits under ... shared preview/verifier" *in this scope*; the matrix authorizes the A-11/IT-8 refusal subset precisely there. The packet must state which record governs and that `a3:47` is not a permanent freeze.
3. **The design premise/code mismatch is load-bearing for B-1.** `design:158`/`:439` describe the container selector as the *N-th timing-bearing `vide` trak*; `container.py:165-169` assigns `traks_index` over **all** `moov/trak` before the timing filter. Adopting `P2` on the design framing risks treating "namespace drift" as the residual A-7 risk when synthetic evidence already shows no displacement (packet E-23) and the real open items are track-ID usability and payload attribution. Also, `ORDINAL_DISPLACEMENT` (packet:47) is **packet-coined**; the design's named code is `TEMPORAL_AUTHORITY_STREAM_IDENTITY_DIVERGENCE` (`design:280,:306`) — do not attribute packet vocabulary to the design.

---
*Lane A `spec-anchor` — file written 2026-10-25; no tracked source/tests/schemas/WBS/decision docs modified; no git commit/push/merge performed.*
