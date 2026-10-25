# Lane A — Authority, ADR-0002 Amendments, PR #193/#196 Disposition State

**Status label:** `PROVISIONAL_ANALYSIS — NON_EXECUTABLE — GRANTS_NO_AUTHORITY`

| Field | Value |
| --- | --- |
| Run | `2026-10-25-g1-2-3-provisional-tokenizer-contract` |
| Lane | A — authority layer (what is decided, what is proposed-not-adopted, what a docs-only contract may claim) |
| Writer | `lane-a-authority` (worker) |
| Base commit (immutable) | `7b72e2b35716d4877d937c1eaff57cc160bc9c15` |
| Worktree | `.agents/worktrees/docs/siglip2-provisional-tokenizer-contract-20261025` |
| Write scope (this file only) | `docs/agent-runs/2026-10-25-g1-2-3-provisional-tokenizer-contract/lanes/lane-a-authority-and-adr.md` |
| Method | Read-only documentation analysis at the base commit: `read`/`grep`/`git log`. No model download, no model-asset inspection or hashing, no model load, no inference, no network/provider call, no protected media, no code/test/schema change. |
| What this file is | Evidence-and-authority analysis. It records what governing documents say and where; it does not itself decide anything. |

Outcome of the whole lane: **the repository currently authorizes a provisional, non-executable documentation statement of the SigLIP2 tokenizer/processor/pooling contract; it authorizes no authentic-source claim and no authentic model session.** See §6–§7.

## 0. Immutable anchors

All records below are at the base commit unless stated. `NOT_OBSERVED` is used where a fact is not observable at the base commit.

| Anchor | Value | Cited at |
| --- | --- | --- |
| Base commit / `origin/main` | `7b72e2b35716d4877d937c1eaff57cc160bc9c15` | Worktree `HEAD` (`git rev-parse HEAD`); the commit subject is `Merge pull request #201 from Centaurioun/docs/wbs-g1-evidence-it6-reconcile-20261025` (`git log -1`) |
| PR #201 merge | `7b72e2b35716d4877d937c1eaff57cc160bc9c15` (equals base) | Repo-wide grep for `PR #201` / `#201 ` under `docs/` at base: **0 matches**, so no document cites it. See §8 contradiction C-4 |
| PR #193 merge | `f489a639b658324fd95b4588bbcefec19db3af6e` | `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md:1`, `:136`, `:140`; `docs/project/01_CURRENT_STATE_AND_HANDOFF.md:3` |
| PR #193 accepted (corrected) head | `dc5779d003f84895501423440127fcda503cefab` | `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md:1`; `docs/project/01_CURRENT_STATE_AND_HANDOFF.md:3` |
| PR #193 pre-correction reviewed head | `3b62824d7ebf80efee6c7018ada978eacc93c91f` | `docs/agent-runs/2026-10-25-g1-1-4-draft-193-independent-disposition/DECISION_MATRIX.md:3`; same directory `README.md:7,13,28,266` |
| PR #196 merge (independent review) | `304af7fdbb2b55d29d0d6aba706b1d4714ff552a` | `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md:1`, `:136`, `:141`; `docs/project/01_CURRENT_STATE_AND_HANDOFF.md:3` |
| PR #196 review head | `b3ca7168174a24b08214fa153e2a182ed66dbb67` | `docs/agent-runs/2026-10-25-g1-1-4-representation-baseline-reconciliation/README.md:12-13`; `docs/agent-runs/2026-10-25-g1-1-4-representation-baseline-reconciliation/INDEPENDENT_REVIEW.md:45` |
| PR #200 merge | `2aab04d9acf3974ff1486e90403e27ac9960f1ee` | `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md:1`; `docs/project/01_CURRENT_STATE_AND_HANDOFF.md:3` (`documentation-only`) |
| PR #193 review base (canonical main) | `078fd6f4b25cc1f684b16e249700e241b79cbe1c` | `docs/agent-runs/2026-10-25-g1-1-4-draft-193-independent-disposition/DECISION_MATRIX.md:3` |
| PR #193 reconciliation canonical base | `eaa90f3b984bae84f97f0cb229521378b24b7717` | `docs/agent-runs/2026-10-25-g1-1-4-representation-baseline-reconciliation/README.md:5`; `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md:136` |
| Preserved V1 anchor | ref `preservation/vip-v1-post-v2-design-20261009@3586eeaa904fc5a2e6a2745078611886f482f3de`, tree `a7fbe1b0dd1aa6c1dbcc14fda77e16b9958e7d0c` | `docs/INDEX.md:53`; `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md:138` |
| Migration plan | status `OWNER_APPROVED_FOR_PLANNING; IMPLEMENTATION NOT AUTHORIZED`, accepted blob `78127a9199a912531d5b2240eed66e93814d83f3`, PR #69 merge `7f4a5ce1baf7de2aa580f1043502458336bf57fe` | `docs/superpowers/plans/2026-10-09-vip-v2-siglip2-migration-implementation-plan.md:14`; `docs/migrations/siglip2-post-completion/26_COMPLETION_AND_MIGRATION_READINESS_CHECKLIST.md:38` |
| Gate B receipt | `NO_GO_BLOCKED` | `docs/migrations/siglip2-post-completion/26_COMPLETION_AND_MIGRATION_READINESS_CHECKLIST.md:32`, `:40`; `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md:141` |

## 1. ADR-0002 decision inventory

File: `docs/decisions/ADR-0002-post-completion-siglip2-migration-and-benchmark.md` (559 lines). Structural map used below (line anchors only; body read in full).

| # | Instrument / decision | State | Immutable citation | What it establishes (and does not) |
| --- | --- | --- | --- | --- |
| A-0 | ADR-0002 status | `ADOPTED` (accepted, committed) | `:5` verbatim `**ACCEPTED — COMMITTED POST-COMPLETION WORK**` | Commits the project to the post-completion migration *sequence*; scheduling commitment only |
| A-1 | Execution timing | `DEFERRED` | `:11` verbatim "This ADR does **not** authorize that work to begin now."; `:13` defers acquisition, migration, benchmark, protected/archive media, full-archive re-indexing | No execution authority is created by acceptance |
| A-2 | Six numbered decisions | `ADOPTED` (design) | `:21-34` | (1) complete+freeze V1 Base `google/siglip-base-patch16-224`; (2) migrate to V2 Base `google/siglip2-base-patch16-224`; (3) extend to So400m `google/siglip2-so400m-patch14-384`; (4) preserve all three runnable implementations; (5) three-way controlled benchmark on the same small corpus; (6) select representation from benchmark evidence before later full-archive indexing |
| A-3 | V1 identity freeze surfaces | `ADOPTED` (policy) | `:68-93` (§3) | Requires frozen repo SHA, model identity, frozen revision, weights hash, processor/preprocessing identity, embedding space, runtime/dependency identity, verification evidence |
| A-4 | V2 Base geometry | `ADOPTED` (design) | `:136-140`, `:142`, `:144` | 224 px, patch 16, 768-D; SigLIP1/SigLIP2 embedding spaces incompatible even at equal dimension; V1 embeddings not reusable |
| A-5 | So400m geometry | `ADOPTED` (design) | `:174-198`, esp. `:188-191` | 384 px, patch 14, 1152-D vs 768-D |
| A-6 | Three-way benchmark mandatory | `ADOPTED` (planning gate) | `:227-236` (§8) | Benchmark precedes selecting a preferred representation |
| A-7 | Evidence hierarchy for the decision | `ADOPTED` (policy) | `:324-338`, esp. `:336` | Public SigLIP2 benchmark evidence justifies testing only; project-specific benchmark evidence controls the final representation decision |
| A-8 | Space isolation | `ADOPTED` (invariant) | `:342-358` (§13) | Spaces must never be silently combined; raw cosine similarity is not cross-space comparable |
| A-9 | Benchmark before full-archive re-index | `ADOPTED` (ordering) | `:362-372` (§14) | No re-index ahead of project benchmark |
| A-10 | Preserved invariants | `ADOPTED` (invariant) | `:420-437` (§17) | Includes "model identity and preprocessing remain attributable" and, `:437` verbatim, "A stronger semantic model improves retrieval capability; it does not gain temporal authority." |
| A-11 | Amendment 1 — two-stage entry | `PROPOSED_NOT_ADOPTED` | `:493` heading; `:495` verbatim `PROPOSED_FOR_EXACT_OWNER_REVIEW — NOT APPROVED — NOT ACTIVE — NOT AUTHORIZED_FOR_EXECUTION`; `:497` | Would create Gate A (Task 1 semantic-space contract only, `:501`, `:503-505`) and keep Gate B intact (`:509-511`) |
| A-12 | Amendment 1 Gate A boundary | `PROPOSED` (not active) | `:507` verbatim "Gate A is not documentation-only preparation, but it also does not establish V2 model/runtime readiness, clear any Task 0 predicate, change a blocked receipt, or authorize Gate B. The full Task 0 `NO_GO_BLOCKED` decision remains separate and unchanged." | Gate A could not waive Gate B: `:511` verbatim "Gate A cannot satisfy, waive, or substitute for any Gate B condition." Activation requires four atomic conditions `:515` |
| A-13 | Amendment 2 — model-free synthetic Tasks 2–5 | `ADOPTED` but `NOT_AUTHORIZED_FOR_EXECUTION` | `:519` heading; `:521` verbatim `OWNER_ACCEPTED — CANONICALLY_ADOPTED — NOT_AUTHORIZED_FOR_EXECUTION`; adopted candidate `ae3939b9…`/tree `11c9089016f9b0b1a8bd5ee2704d3022d74ef421` by PR #91 merge `25c29c07a8010db551a2ac08fcde72a9147c25d3` | Supersedes only blanket Task 2–5 entry wording (`:525`); `:525` verbatim "No Task 2–5 work is READY from adoption alone." |
| A-14 | Amendment 2 slices and limits | `ADOPTED` (synthetic only) | `:527`, `:529`, `:531`, `:533` | T2-SYN storage/indexer, T3-SYN search, T4-SYN mocked adapter on `siglip2_native.py`, T5-SYN wiring on `embedding.py`/`cli.py`; synthetic arrays/generated inputs/in-memory doubles only; T4-SYN is permitted "without implementing or asserting authentic tokenizer, processor, model, device, or runtime semantics" (`:529`); `:531` verbatim "No synthetic result is evidence that satisfies a Task 0 predicate"; "Task 0 and Gate B remain `NO_GO_BLOCKED`" |
| A-15 | Native Task-4/5 source-only exception | `PROPOSED_NOT_ADOPTED` | `:535` heading "Proposed residual native-Base Task 4/5 source-only exception — not active"; `:537` verbatim `PROPOSED_NOT_ADOPTED — NOT_AUTHORIZED_FOR_EXECUTION` | Is the only instrument that would permit native Base Task 4 + checked CLI Task 5 source work; not adopted. Details §3 below |
| A-16 | Amendment 3 — T9-SYN preparatory slice | `PROPOSED`, no grant | `:545` heading; `:547` status; `:549` | Governance text merged by PR #86 at `dab471b768811a7c1e3791e4f79de4539bd12d33` from candidate `177b55df193f987d768ba0d029a79d451a531d32`/tree `0a4d9093b283a200e12a6cef0d8a70d3daff6da5`; `:547` verbatim "In either reading, T9-SYN has **no current execution grant** and is `NOT_AUTHORIZED_FOR_EXECUTION`." |

Verdict totals for ADR-0002: **7 adopted design/policy decisions + 2 adopted-but-inert amendments (Amd2 status; no execution)**; **3 non-adopted instruments** (Amendment 1, native Task-4/5 exception, Amendment 3). Zero instruments in this file authorize an authentic SigLIP2 model session at the base commit.

## 2. Gate B state

| Element | Recorded wording (verbatim where quoted) | Where recorded |
| --- | --- | --- |
| Current decision | `NO_GO_BLOCKED`. The GO box below remains unchecked. H3-C05 remains `UPHOLD_UNAUTHORIZED`; V2 Bootstrap remains `BLOCKED`. | `docs/migrations/siglip2-post-completion/26_COMPLETION_AND_MIGRATION_READINESS_CHECKLIST.md:32` |
| Post-adoption overlay | "Full Task 0 / V2 Bootstrap readiness remains `NO_GO_BLOCKED` / `BLOCKED`." | `docs/migrations/siglip2-post-completion/26_COMPLETION_AND_MIGRATION_READINESS_CHECKLIST.md:40` |
| Gate-1 tracking | "Gate B `NO_GO_BLOCKED`; native Task-4/5 exception `PROPOSED_NOT_ADOPTED`, separate T9-SYN/Amendment 3 not a grant." | `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md:141` |
| ADR-0002 | `:507` (Gate A does not authorize Gate B; full Task 0 `NO_GO_BLOCKED` separate and unchanged); `:511` (Gate B retains every applicable Task 0, model, runtime, media, provider, benchmark, indexing and promotion requirement; Task 2 and later remain behind the full-migration readiness gate) | `docs/decisions/ADR-0002-post-completion-siglip2-migration-and-benchmark.md:507,511` |
| Handoff restatement | "Gate B **NO_GO_BLOCKED** … No source/model execution authority emerges from #193/#196." | `docs/project/01_CURRENT_STATE_AND_HANDOFF.md:3` |

**What Gate B blocks** (aggregate of the four citations above): Task 2 and later migration work; authentic V2 Base/SO400M identity, tokenizer/processor correctness and model runtime; real model inference/MPS/device checks; real media and protected/archive access; provider/cloud/network activity; the three-way project benchmark and full-archive re-indexing; and any Gate promotion. Gate B also blocks the only instrument that could authorize authentic adapter/CLI source work, because that instrument is the un-adopted native exception (`§3`).

## 3. Native Task-4/5 exception — exact state

| Field | Recorded content | Citation |
| --- | --- | --- |
| Heading | "Proposed residual native-Base Task 4/5 source-only exception — not active" | `docs/decisions/ADR-0002-post-completion-siglip2-migration-and-benchmark.md:535` |
| Status | `PROPOSED_NOT_ADOPTED — NOT_AUTHORIZED_FOR_EXECUTION` | same file `:537` |
| Scope | "covers only fake-injected, model-free source work for genuine native SigLIP2 Base Task 4 and checked CLI Task 5"; does not convert or supersede T4-SYN/T5-SYN | `:537` |
| Exclusive Task 4 paths | `experiments/persistent_local_index/siglip2_native.py`, `experiments/persistent_local_index/tests/test_siglip2_native.py` | `:539` |
| Exclusive Task 5 paths | `experiments/persistent_local_index/embedding.py`, `src/vip_fvs/cli.py`, new `tests/vip_fvs/integration/test_native_base_cli_contract.py`; no ownership of `model_profile.py` or V1 `local_model.py` | `:539` |
| Entry conditions | Later owner must accept and canonically adopt the exact reviewed coordinated tree; each task needs its own grant; Task 4 also needs acceptable Gate B or this adopted exception; Task 5 has a dependency freeze | `:537`, `:541` |
| Bounded claim if granted | fake-injected local-only loader/adapter plus checked CLI wiring (source authorization before factory construction, preserved V1 no-flag behavior, distinct V1-768/V2Base-768 `SemanticSpace`/generation identities) | `:543` |
| Explicit exclusions | "This does not prove authentic tokenizer, processor preprocessing, masks, pooling, MPS/device behavior, or retrieval quality."; "Task 0/Gate B remain `NO_GO_BLOCKED`" | `:543` |
| Tracking state | `PROPOSED_NOT_ADOPTED`; the "only instrument that could authorize authentic adapter/CLI source work, and it is not adopted" | `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md:141`; `docs/agent-runs/2026-10-25-g1-1-4-draft-193-independent-disposition/README.md:152` |

**Therefore the exception does NOT authorize**: any authentic tokenizer/processor/pooling semantics; model identity assertion; precision/device/MPS behavior; real model load or inference; real media or asset reads; the project benchmark; or any Gate state change. It would authorize only fake-injected model-free source edits on the listed exclusive paths.

Proposal-only status is corroborated by the decision matrix, which marks authentic V2 adapter source work `BLOCKED` and cites ADR-0002 `:535`/`:537` as the unmet instrument (`docs/agent-runs/2026-10-25-g1-1-4-draft-193-independent-disposition/DECISION_MATRIX.md:11`, `:17-18`).

## 4. Amendment 2 and Amendment 3 scope — adoption grants no authentic-source authority

| Instrument | Adopted scope | Explicit non-authority | Citation |
| --- | --- | --- | --- |
| Amendment 2 (D) — synthetic Tasks 2–5 | Synthetic arrays, generated inputs, in-memory doubles, test-managed temporary files only; T2 768/1152 dims and 3072/4608-byte row geometry; T3 dimension-aware deterministic fake-vector search; T4 mocked interface + fail-closed checks; T5 synthetic wiring | Permits nothing authentic; `:529` forbids "implementing or asserting authentic tokenizer, processor, model, device, or runtime semantics"; `:531` "No synthetic result is evidence that satisfies a Task 0 predicate"; every slice needs its own exact grant (`:525`, `:531`) | `docs/decisions/ADR-0002-post-completion-siglip2-migration-and-benchmark.md:519-533` |
| Amendment 3 (E) — T9-SYN | Test-only new path `tests/vip_fvs/integration/test_three_profile_synthetic_space_contract.py`; permitted validations limited to three isolated synthetic spaces, fail-closed cross-space refusal, source-native integer PTS/rational timebase, non-binding MATCHED, fail-closed rejection of unauthenticated sources | "T9-SYN has no current execution grant and is `NOT_AUTHORIZED_FOR_EXECUTION`" (`:547`); PR #86 limited to governance and "does not authorize T9-SYN execution" (`:549`); no adoption or documentation refresh supplies permission (`:549`); strict exclusions of assets/model/processor/cache, network, real loading/inference/MPS (`:557`) | `docs/decisions/ADR-0002-post-completion-siglip2-migration-and-benchmark.md:545-559` |

Structural caution: Amendment 2 is an H3 subsection under Amendment 1's H2 (`:493`), whereas Amendment 3 (`:545`) is an H3 under the separate H2 at `:535` (the native exception), **not** under `:493` (recorded at `docs/agent-runs/2026-10-25-g1-1-4-representation-baseline-reconciliation/README.md:282-287`). Citing `:493` as Amendment 3's parent is a known citation hazard; the correct tree relationship matters because Amendment 1 is entirely non-adopted.

T9-SYN governance also carries a recorded mismatch: the preserved pre-adoption M3 adjudication record still reads `PREPARED_FOR_EXACT_OWNER_ADOPTION` while the refreshed text (`:547`) reports PR #86 as governance adoption; the mismatch is stated explicitly in the same line and the line still concludes no grant. See §8 C-3.

## 5. PR #193 + PR #196 disposition

**Reviewed material.** PR #193 (`f489a639…` merged) is the G1.1.4 source-only / provenance-identity reconciliation; PR #196 (`304af7fd…` merged) is its independent evidence/authority review. The review instrument itself was `RETAIN #193 AS OPEN DRAFT — apply an eight-item revision packet — DO NOT MERGE` (`docs/agent-runs/2026-10-25-g1-1-4-representation-baseline-reconciliation/README.md:432-434`).

**What survived independent review** (`docs/agent-runs/2026-10-25-g1-1-4-draft-193-independent-disposition/README.md`):

| Item | Disposition | Citation |
| --- | --- | --- |
| V1 — report closable after merge | CLOSABLE only once the report is durably merged | `README.md:64` (verdict table V1-V8 at `:64-71`) |
| V2 — preserved V1 ref/ancestry | VERIFIED | `README.md:65` |
| V3 — V1 source behavior | VERIFIED as source/test identity, **not** runtime behavior | `README.md:66`, `:55` |
| V4 — bounded local asset identity | VERIFIED as read-only re-measure | `README.md:67` |
| V5 — local model/runtime provenance "discharged" | NOT CLOSABLE: `03_V1_BASELINE_SNAPSHOT.md:154` stays `BLOCKED`; receipt unmerged; only one synthetic-input pass | `README.md:68`; `:136-142` |
| V6, V8 | VERIFIED | `README.md:69`, `:71` |
| V7 | VERIFIED with two wording corrections (Lane D scope label; plan-status composite) | `README.md:70` |
| Citation audit (Lane B) | 178 citation units: 165 CONFIRMED, 8 OFF-BY-N, 5 MISATTRIBUTED, 0 ABSENT/MAJOR | `:73` |
| Net authority finding | "no affirmative execution authority for new authentic V2 Task-4/5 source work, authentic tokenizer contract work, or authentic CLI seam work" | `:165` |

Tracking consequence: WBS G1.1.4 is `[x]` **only** as "SOURCE-ONLY / PROVENANCE-IDENTITY reconciliation complete, not model runtime or Gate-1 acceptance" (`docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md:136`), and the checkmark policy requires an immutable commit plus relevant test/report/runtime evidence with no automatic credit from PR existence or agent prose (`:354`).

**S-1 … S-8 corrections** (the eight-item revision packet; final table of findings and resolutions at `docs/agent-runs/2026-10-25-g1-1-4-representation-baseline-reconciliation/README.md:432-449`; original findings at `docs/agent-runs/2026-10-25-g1-1-4-draft-193-independent-disposition/README.md:211-218`):

| # | Finding (pre-correction) | Correction applied |
| --- | --- | --- |
| S-1 | The adopted-Amendment-2 row folded T9-SYN into Amendment 2 | Split: Amendment 2 = `ADR-0002:519`; T9-SYN is separate (`ADR-0002:545`, incl. its recorded pre-adoption mismatch) |
| S-2 | Migration-plan row juxtaposed plan `:14` `OWNER_APPROVED_FOR_PLANNING` with `docs/INDEX.md:53` "pending owner plan review" without flagging conflict (incl. checklist 26 `PENDING_OWNER_PLAN_REVIEW`, `26_…CHECKLIST.md:29`) | Doc-vs-doc tension stated explicitly; neither reading grants execution |
| S-3 | Unreconciled with `docs/agent-runs/2026-10-25-gate2-reliability-execution/lanes/host-and-real-v1-prerequisites.md:76` ("has not been re-hashed — digest match is `NOT_OBSERVED`") | Reconciliation note: later, separate read-only measurement; historical lane memo not rewritten |
| S-4 | Five per-file processor digests attributed to a "published" identity, none traceable at base | Re-attributed to the unmerged `docs/agent-runs/run-20261011-vip-v1-artifact-identity/artifact-identity.json` (blob `d08174dd…`); aggregate digests are the base-traceable ones |
| S-5 | "`test_rejected_source_does_not_open_v2_model` absent repo-wide" was literally false | Reworded: no test definition/file exists; identifier appears only as a future-test name (`docs/agent-runs/2026-10-25-gate1-v2-representation-execution/GATE3_CLI_HANDOFF.md:81`, `:98`; plan `:38`, `:145`) |
| S-6 | "BOS/EOS exceed the fixture vocabulary range" — no fixture vocabulary exists | Replaced by the precise unresolved-contract statement: tokenizer identity / special-token mapping unresolved under conflicting recorded vocabularies |
| S-7 | SO400M checkpoint digest described as "recorded as `NOT_VERIFIED`" | The plan **pins** `9f4f4a49…` as frozen SO400M spike identity (plan `:26`); only **Q8 real inference** is `NOT_VERIFIED`; tokenizer semantics separately unresolved (plan `:45`) |
| S-8 | `INDEPENDENT_REVIEW.md:23` claimed all NIT range drift corrected; five ranges still wrong, two over-extended ranges unlisted | Historical review row corrected; residual ranges recorded |

**The reviewed statement about tokenizer / BOS-EOS / 256000 vs 0..31999** (post-S-6 wording, cited as reviewed at base):

- "There is no fixture vocabulary in the repository" (`docs/agent-runs/2026-10-25-g1-1-4-representation-baseline-reconciliation/README.md:224-235`, §6).
- Recorded contradiction: a historical warning range of `0..31999` (`docs/superpowers/specs/2026-10-09-vip-v2-siglip2-integration-design.md:112`) vs recorded 256,000-entry vocabulary evidence (`docs/migrations/siglip2-post-completion/12_V2_BASE_TO_SO400M_RUNBOOK.md:17` prose; `docs/migrations/siglip2-post-completion/20_EXTERNAL_EVIDENCE_AND_SOURCE_PACK.md:202`, literal `vocab_size=256000`).
- Consequence recorded in the review: special token IDs `49406`/`49407` are **out of range under a 32k vocabulary but in range under 256k**, so they cannot be asserted as authentic BOS/EOS, and V2 real runtime remains `NOT_OBSERVED` (`:224-235`; `docs/migrations/siglip2-post-completion/26_COMPLETION_AND_MIGRATION_READINESS_CHECKLIST.md:31`: token IDs, embedding-table row count and tokenizer semantic correctness remain `NOT_OBSERVED`; `docs/migrations/siglip2-post-completion/03_V1_BASELINE_SNAPSHOT.md:160`).
- The source-surface checklist item `text_special_token_ids_resolved_49406_49407_discrepancy` is inert (`experiments/persistent_local_index/siglip2_native.py:41`, inside the inert requirement block `:39-48`), and WBS records the same open question (`docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md:152`).

## 6. Authority envelope of THIS deliverable

Applies to this lane file and to any `PROVISIONAL` contract statement derived from it. Label precedent in-repo: `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING` (`docs/agent-runs/2026-10-24-deepseek-gate1-implementation-delivery/README.md:33`) and `PROPOSED_NON_EXECUTABLE` (`docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md:5`).

| MAY claim (documentation-only) | Authority basis |
| --- | --- |
| Record that the authentic tokenizer/processor/pooling contract is **unresolved** and enumerate the candidate families/vocabularies with both contradictory citations | `DECISION_MATRIX.md:27-29` — tokenizer contract `BLOCKED` for authentic, `READY` only as "clearly provisional, non-executable statement"; `01_CURRENT_STATE_AND_HANDOFF.md:3` NEXT item: "scoped G1.2.3 provisional tokenizer/vocabulary *documentation* (not executable)" |
| Mark every per-arm field (`vocabulary size`, special-token IDs, BOS/EOS, padding side/strategy, truncation, max length, image preprocessing, pooling) as `NOT_OBSERVED`, one per row | `26_COMPLETION_AND_MIGRATION_READINESS_CHECKLIST.md:31`; `WBS:152`; ADR-0002 `:529`/`:543` exclusions |
| State which IDs are anomalous under which vocabulary hypothesis, and record the contradiction without resolving it | `reconciliation/README.md:224-235`; §8 below |
| Cite source-only facts (inert checklist text, no default loader, `authentic=True` refusal, CLI real path V1-only) as **source identity**, never as runtime behavior | `disposition/README.md:81-87` (suites 310 passed/10 skipped, 211 passed, 1217 passed/1 xfailed); `:55` (checkmark "runtime evidence" unavailable) |
| Prescribe a fail-closed structure for a future executable contract (refuse before source access; unknown ⇒ refuse) | ADR-0002 `:555` (fail-closed validations); `docs/agent-runs/2026-10-25-gate1-v2-representation-execution/GATE3_CLI_HANDOFF.md:81` ordering requirement; `DECISION_MATRIX.md:53` (planned test named only) |
| Record that this documentation is a precondition for, and not a substitute for, G1.2.3/G1.3.1/G1.3.2 | `WBS:150-152`, `:159-165`; `01_CURRENT_STATE_AND_HANDOFF.md:3` |

| MAY NOT claim | Authority basis |
| --- | --- |
| That any tokenizer family, vocabulary size, BOS/EOS ID, padding side/strategy, truncation or pooling semantics is **authentic** for either profile | `26_…CHECKLIST.md:31`; `WBS:152`; ADR-0002 `:531`, `:543`; `DECISION_MATRIX.md:27-28` |
| That `49406`/`49407` are the authentic BOS/EOS (or that they are out of range) | `reconciliation/README.md:224-235`; S-6 correction row in `reconciliation/README.md:447` (§16 table `:432-449`) |
| Any model load, inference, device/MPS, precision or memory/latency statement | ADR-0002 `:11`, `:543`; WBS `:29` ("No authentic SigLIP2 loader/tokenizer/MPS inference or comparative benchmark has been verified"); `26_…CHECKLIST.md:30` |
| That Gate B, `03_V1_BASELINE_SNAPSHOT.md:154`, or any `NO_GO_BLOCKED` status is cleared, softened or superseded | `26_…CHECKLIST.md:32`, `:40`; `disposition/README.md:136-142` ("must not be edited, softened, or marked superseded"); ADR-0002 `:507` |
| That ADR-0003's disabled development authorization creates permission | `docs/decisions/ADR-0003-development-source-authorization-enforcement-removed.md:53-57`, `:84-98` (DISABLED never a PASS; preserved real-model/provider/protected-media controls); `DECISION_MATRIX.md:17-18` |
| That Amendment 2 / Amendment 3 / the native exception authorizes anything | ADR-0002 `:525`, `:531`, `:537`, `:547`, `:549` |
| That public Hugging Face configs establish project model identity or runtime behavior | ADR-0002 `:336`; `WBS:179`; AGENTS.md rule that public documentation is not runtime validation |
| That PR #193/#196 or this lane produces execution authority | `disposition/README.md:165`, `:259`; `01_CURRENT_STATE_AND_HANDOFF.md:3`; `DECISION_MATRIX.md:6` ("Nothing here creates authority.") |
| That a checkmark may be flipped because this documentation exists | `WBS:354` checkmark policy |

## 7. Entry conditions for authentic model runtime adoption

| Question | Governing authority | Current state | What would need to change |
| --- | --- | --- | --- |
| May authentic SigLIP2 adapter/CLI **source** work start? | ADR-0002 `:535`/`:537`; WBS `:150-152` ("under their own implementation authorization"); Gate B | `BLOCKED` — exception un-adopted; no grant | Owner acceptance + canonical adoption of the exact reviewed coordinated tree, plus a per-task exact grant (`:537`); Task 5 dependency freeze satisfied (`:541`) |
| May the tokenizer/processor/pooling **contract** be stated as authentic? | `26_…CHECKLIST.md:31`; ADR-0002 `:543`; `DECISION_MATRIX.md:27-28`; WBS `:152` | `BLOCKED` for authentic; `READY` only as explicit provisional/non-executable documentation | Permitted read of `tokenizer_config.json`/`tokenizer.json`/processor config with recorded identity, or an authorized authentic session; until then every field `NOT_OBSERVED` |
| May real model weights be acquired / loaded / run? | ADR-0002 `:11`, `:13`; `26_…CHECKLIST.md:30`; WBS `:29`; Gate B | `NOT_AUTHORIZED`; V2 Base revision/checkpoint/processor/preprocessing identity `BLOCKED`; no authentic session | Gate B acceptance plus separately applicable current authorization (ADR-0002 `:511`); G1.3.1 host/checkpoint/licence readiness (`WBS:159-161`) |
| May G1.3.1 exact checkpoint/host readiness be closed? | WBS `:159-161`; plan `:26` (SO400M pinned `9f4f4a49…`, Q8 real inference `NOT_VERIFIED`) | `[ ]` unchecked | Verify the seven local asset identities as authentic-session-applicable (currently only bounded local asset-ID, `WBS:139`), genuine CPU/MPS availability, licence/precision/fallback documentation |
| May G1.3.2 bounded native evidence (Base embeddings, then SO400M) be produced? | WBS `:162-165` (`[D: G1.2, G1.3.1; A]`) | `[ ]` unchecked; real runtime `NOT_OBSERVED` | G1.2.3 + G1.3.1 satisfied, then exact owner authorization; SO400M under separately scoped approval verifying 1152-D/precision |
| May the three-way benchmark / G1.4 run? | ADR-0002 `:227-236`, `:362-372`; WBS `:167-179` | `BLOCKED` | Gate B + authentic G1.3 evidence; project-specific evidence controls the selection decision (`ADR-0002:336`) |
| Does the provisional documentation change any of the above? | `01_CURRENT_STATE_AND_HANDOFF.md:3`; `disposition/README.md:259`; `DECISION_MATRIX.md:6` | No | Nothing; only an owner instrument changes authority |

## 8. Contradictions recorded, not resolved

Per the lane rule, both sides are recorded with citations; none is resolved by preference.

| # | Contradiction | Side A | Side B | Status |
| --- | --- | --- | --- | --- |
| C-1 | Migration-plan approval status | Plan `:14`: `OWNER_APPROVED_FOR_PLANNING; IMPLEMENTATION NOT AUTHORIZED`, accepted blob `78127a91…` via PR #69; checklist `:38` repeats `OWNER_APPROVED_FOR_PLANNING` | `docs/INDEX.md:53`: plan "pending owner plan review and execution method selection"; checklist `:29`: plan "remains `PENDING_OWNER_PLAN_REVIEW` until the owner accepts the exact final plan SHA" | UNRESOLVED — flagged in `disposition/README.md:160-161`; neither reading grants execution; owner must resolve |
| C-2 | Whether the local model-asset bundle was re-hashed | PR #193 reconciliation reports an independent re-hash (`reconciliation/README.md:141-169`) | `docs/agent-runs/2026-10-25-gate2-reliability-execution/lanes/host-and-real-v1-prerequisites.md:76`: "has not been re-hashed — digest match is `NOT_OBSERVED`" | RECONCILED AS TEMPORAL (both true when written; later separate measurement) per `reconciliation/README.md:171-180`; historical memo must not be rewritten (`disposition/README.md:162-163`) |
| C-3 | T9-SYN governance adoption state | ADR-0002 `:547` reports PR #86 as governance adoption | Same line preserves the pre-adoption M3 adjudication record reading `PREPARED_FOR_EXACT_OWNER_ADOPTION`; mismatch stated explicitly | UNRESOLVED — but both readings conclude no grant (`:547`) |
| C-4 | Which PR is the latest recorded integration | `docs/project/12_…WBS.md:1` and `docs/project/01_CURRENT_STATE_AND_HANDOFF.md:3` record PR #196/#193/#200 | Base commit is the PR #201 merge (`git log -1` subject) and no file under `docs/` mentions `#201` at base | UNRESOLVED DOCUMENTATION GAP — the base tree contains PR #201 content that no document cites; do not cite `#201` as authority without a new record |
| C-5 | Tokenizer vocabulary scale | `docs/superpowers/specs/2026-10-09-vip-v2-siglip2-integration-design.md:112`: historical `0..31999` warning range | `docs/migrations/siglip2-post-completion/12_V2_BASE_TO_SO400M_RUNBOOK.md:17` prose and `20_EXTERNAL_EVIDENCE_AND_SOURCE_PACK.md:202` (`vocab_size=256000`) | UNRESOLVED BY DESIGN — S-6 requires the statement remain unresolved; in-range/out-of-range membership of 49406/49407 is hypothesis-dependent |

Not contradictions, but recorded absences: no authentic tokenizer/processor identity for either arm; no authentic BOS/EOS/padding/pooling semantics; no authentic runtime evidence; no Gate B acceptance; no adopted native exception; PR #193's own review record was not rewritten by the remediation (deliberate — `reconciliation/README.md:432-434`, `:491-500`).

## 9. Non-claims and verification record

- This file creates no authority, changes no Gate state, lifts no `BLOCKED` status, and authorizes no source, test, model, asset, media, provider or network operation.
- It does not assert authentic tokenizer identity, authentic BOS/EOS, padding semantics, pooling, model identity, precision, device behavior, or model load.
- It records `NOT_OBSERVED` for anything not observable at `7b72e2b35716d4877d937c1eaff57cc160bc9c15`.
- Verification performed: `git rev-parse HEAD` = base SHA; clean worktree (`git status --porcelain` empty at start and after writing only this file); all cited lines re-read in the worktree at the base commit via `read`/`sed`/`grep`; repo-wide `grep` for `#201` under `docs/` returned 0 matches. No external/public claim is upgraded to VERIFIED anywhere in this file.
- Lane files are analysis, not evidence of execution: `WBS:354` forbids inferring checkmarks from agent prose, and this file is agent-produced prose.

## 10. Handoff summary (for the Lead)

1. Base = `7b72e2b3…`; PR #193 merge `f489a639…`, #196 merge `304af7fd…`, #200 merge `2aab04d9…`; **PR #201 is the base commit itself and is cited nowhere** (§0, C-4).
2. ADR-0002: 7 adopted design/policy decisions; Amendment 2 adopter-but-inert; **three non-adopted instruments** (Amendment 1, native Task-4/5 exception, Amendment 3) (§1).
3. Gate B = `NO_GO_BLOCKED` (checklist 26 `:32`, `:40`; WBS `:141`), and Gate A cannot waive it by design (ADR-0002 `:507`, `:511`).
4. Native Task-4/5 exception = `PROPOSED_NOT_ADOPTED`; would authorize only fake-injected model-free source edits on five listed paths, never authentic semantics (ADR-0002 `:535-543`).
5. Amendment 2/3 adoption grants no authentic-source authority (ADR-0002 `:525`, `:529`, `:531`, `:547`, `:549`).
6. PR #193's load-bearing V1 source-only evidence survived review; only G1.1.4 as source-only reconciliation was checked, `03_V1_BASELINE_SNAPSHOT.md:154` remains `BLOCKED` (WBS `:136-140`).
7. The reviewed tokenizer statement is deliberately unresolved: no fixture vocabulary exists; `0..31999` vs `256000` conflict; `49406`/`49407` status is hypothesis-dependent (reconciliation `:224-235`).
8. A docs-only provisional contract is the correct instrument (`DECISION_MATRIX.md:27-29`; `01_CURRENT_STATE_AND_HANDOFF.md:3`), provided every field is `NOT_OBSERVED` and no authority language is used (§6).
