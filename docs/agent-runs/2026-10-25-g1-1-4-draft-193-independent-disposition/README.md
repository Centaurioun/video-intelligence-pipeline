# G1.1.4 / PR #193 — Independent Disposition Review

- **Run id:** `2026-10-25-g1-1-4-draft-193-independent-disposition`
- **Goal id:** `VIP-WBS-G1-1-4-DRAFT-193-INDEPENDENT-DISPOSITION-20261025`
- **Status:** `INDEPENDENT REVIEW — DOCS ONLY — NO MERGE — NO AUTHORITY CHANGE`
- **Review base:** canonical `main@078fd6f4b25cc1f684b16e249700e241b79cbe1c`
- **PR under review:** [#193](https://github.com/Centaurioun/video-intelligence-pipeline/pull/193) — `docs/g1-1-4-representation-baseline-reconciliation-20261025`, immutable head `3b62824d7ebf80efee6c7018ada978eacc93c91f`, base `eaa90f3b984bae84f97f0cb229521378b24b7717`
- **Review dispatch:** four independent read-only lanes (A git/SHA, B citation, C test re-run, D authority text) plus a Lead lane E (local model-asset re-measurement, synthesis, decision matrix)
- **Prohibited operations observed:** no authentic SigLIP/SigLIP2 model load, no model download, no inference, no protected media, no provider call, no Gate promotion, no edit or merge of PR #193

## Conclusion

1. **PR #193 is still an OPEN DRAFT and its head is immutable.** Head `3b62824d7e…` is a single commit (`createdAt == updatedAt 2026-10-25T13:32:45Z`), not an ancestor of `origin/main`, base 11 commits stale, diff exactly four documentation files (+675/−0), and a clean merge-tree against current `main`. No Gate-1 source, test or contract file differs between its base and current `main`.
2. **The load-bearing G1.1.4 evidence holds.** Every value the reconciliation is built on was independently re-derived at the base commit: preserved ref/tree/ancestry, PR #160 merge identity and 7-path scope, byte-identical migration surface, the `require_committed_geometry` invariant with its error order and 8 refusal tests, and the three suites at their claimed counts (`310 passed/10 skipped`, `211 passed`, `1217 passed/1 xfailed`) — identical at base and at current `main`.
3. **Proven source-only completeness is separable from model provenance, and the reconciliation mostly separates it correctly.** The source/`ref`/test assertions close today. The historical pilot receipt, the 2026-10-11 unmerged `codex/*` receipts, and the local bundle's per-file digests remain reported/historical until re-derived; this review re-derived the local bundle digests by read-only hashing, which makes *asset identity* `MEASURED` on this host but does not discharge `03_V1_BASELINE_SNAPSHOT.md:154`.
4. **The `BLOCKED` completion-runtime statement at `:154` is preserved, not lifted.** `:158` explicitly does not rewrite the pilot receipt or prove historical full-environment reconstruction; PR #193 correctly declines to discharge `:154`; this review does not lift it either.
5. **No affirmative authority exists today for new authentic V2 Task-4/5 or authentic CLI source work.** Gate B remains `NO_GO_BLOCKED`; the native exception is `PROPOSED_NOT_ADOPTED — NOT_AUTHORIZED_FOR_EXECUTION`; adopted Amendment 2 covers synthetic Tasks 2–5 only and grants nothing by adoption alone; the migration plan is planning-only; ADR-0003's `DISABLED_BY_OWNER` removes enforcement without granting permission. **Recommendation: RETAIN PR #193 as an open draft with an eight-item revision packet; do not merge; do not treat the PR as authority.**
6. **Genuinely READY next work is documentation-only** (three scoped docs tasks, listed in §10). Every `src/` or `tests/` addition touching the authentic V2 surface is grant-gated, not merely unblocked.

---

## 1. Immutable review base and PR identity

| Item | Observed | Evidence |
| --- | --- | --- |
| `origin/main` at review start and end | `078fd6f4b25cc1f684b16e249700e241b79cbe1c` (unchanged across the review; `git fetch --prune` at both boundaries) | Lane A; Lead |
| PR #193 state | `OPEN`, `isDraft=true`, title `docs(gate1): G1.1.4 representation baseline reconciliation (DO NOT MERGE)` | `gh pr view 193` |
| PR head | `3b62824d7ebf80efee6c7018ada978eacc93c91f`, single commit, never force-pushed | Lane A |
| PR base | `eaa90f3b984bae84f97f0cb229521378b24b7717`; `git merge-base` with main = same; main is 11 commits ahead | Lane A |
| PR diff | exactly 4 files under `docs/agent-runs/2026-10-25-g1-1-4-representation-baseline-reconciliation/` (+675/−0) | Lane A |
| Merge simulation | `git merge-tree --write-tree origin/main 3b62824d7e` → `f25cd4fbb…`, no conflict | Lane A |
| Gate-1 surface drift base→main | `git diff --stat eaa90f3b 078fd6f4 -- experiments/persistent_local_index src/vip_fvs tests/gate1 tests/vip_fvs docs/decisions docs/migrations` → **empty** | Lead |
| Reviews / CI | `reviewDecision=""`, `reviews=[]`, latest reviews `[]`; 5/5 checks passing | Lane A |
| Merge guards | `mergeable=MERGEABLE`, `mergeStateStatus=CLEAN`, `main` branch **not protected** (`gh api .../protection` → 404) | Lane A |

**F-0 (governance, not a PR defect):** PR #193 is mechanically mergeable. Its only merge guards are `isDraft`, the title, and the absence of a human approval. Anyone with write access could merge it without a branch-protection rule stopping them. The "OPEN DRAFT / DO NOT MERGE" status stays valid only while those two guards hold; nothing in the repository enforces them.

## 2. What G1.1.4 actually requires

At current `main` (base-commit numbers in parentheses as PR #193 cites them):

```text
main:129 (:126)  - [ ] **G1.1.4 — Baseline, design and task reconciliation [P]**
main:130 (:127)    - [ ] Verify exact current V1 behavior, preserved ref and local model/runtime provenance.
main:131 (:128)    - [x] Distinguish implemented model-free profiles from incomplete V2 runtime or benchmark functions.
main:132 (:129)    - [x] Check ADR-0002 / Gate-B readiness, migration-plan authority and actual source/test symbols.
main:133 (:130)    - [x] Assign exclusive ownership for shared representation, index and FVS interfaces before writers start.
main:343 (:339)  **Checkmark policy:** `[x]` only after verifying the exact outcome on a cited immutable commit
                 with relevant test/report/runtime evidence. No automatic checkmark from PR existence or agent terminal prose.
```

Three consequences follow directly from the policy line:

- A checkmark must cite an **immutable commit**, so the reconciliation report must be committed to a durable ref before the WBS is flipped to cite it.
- "relevant test/report/**runtime** evidence" means the checkmark cannot assert runtime behavior that no permitted runtime operation established.
- The `[x]` on `main:133` already carries its evidence inline ("Gate-1 PR #160 and `GATE3_CLI_HANDOFF.md`; no shared CLI edits") — the ownership precondition for *new* writers is satisfied by `#160`'s single-owner scope, not by a standing registry, so any later packet that edits `src/vip_fvs/cli.py` must declare itself the single writer.

## 3. Independent verification of every proposed G1.1.4 assertion

`WBS_DELTA.md` proposes to check `main:129` and to split `main:130` into three separately evidenced lines. Independent verdicts:

| # | Proposed assertion | Independent verdict | Can it close without an authentic runtime? |
| --- | --- | --- | --- |
| V1 | **G1.1.4 reconciled** (`:129` → `[x]`), citing this report | **CLOSABLE AFTER MERGE** — but only if the report is merged (or cited at a durable commit) first. The WBS is currently unedited: `main:129` is still `[ ]`. | Yes — the item is a reconciliation, not a runtime claim |
| V2 | **Preserved ref exists and is correct**: `preservation/vip-v1-post-v2-design-20261009@3586eeaa904fc5a2e6a2745078611886f482f3de`, tree `a7fbe1b0dd1aa6c1dbcc14fda77e16b9958e7d0c`, ancestor of `main`, cited at `docs/INDEX.md:53` | **VERIFIED** (Lane A items 3) | Yes |
| V3 | **Exact current V1 behavior preserved**: the migration-surface code/test paths are byte-identical between `main@748818e8…` (tree `ad0d988f…`) and the preserved anchor, and current `main` still passes the V1 suites | **VERIFIED for source/test identity; NOT a runtime-behavior claim.** Snapshot `:150` verbatim; suites reproduce exactly at base and main; `test_model_profile.py:100`/`:127` cover space recreation and never-match. | Yes, **only if worded to exclude runtime behavior** |
| V4 | **Local model/processor identity at bounded scope**: seven per-file SHA-256 + aggregate processor/preprocessing/space digests match the 2026-10-11 values, no asset loaded | **VERIFIED by read-only re-measurement** (Lane E, §4.3) — with the provenance caveat that upstream chain-of-custody and license verification were not re-derived | Yes, as `MEASURED (local asset)` |
| V5 | **Local model/runtime "provenance" discharged** | **NOT CLOSABLE.** `03_V1_BASELINE_SNAPSHOT.md:154` remains `BLOCKED`; the 2026-10-11 runtime receipt is unmerged, pre-dates PR #160, and covers one synthetic-input pass, not a completion-runtime reconstruction | No |
| V6 | **Distinguish model-free profiles from incomplete V2 runtime** (`:131`) | **VERIFIED, already `[x]` at base** — three closed profiles, two with synthetic placeholder identity; zero `siglip2` hits in `src/` | Yes |
| V7 | **ADR-0002 / Gate-B readiness, plan authority, source/test symbols** (`:132`) | **VERIFIED with two wording corrections** (Lane D A3, A7) | Yes |
| V8 | **Exclusive ownership assigned before writers start** (`:133`) | **VERIFIED as recorded** (`#160` scope, `GATE3_CLI_HANDOFF.md`); note the "no shared CLI edits" precondition is load-bearing for any future `cli.py` packet | Yes |

No proposed checkbox rests on a wrong citation: Lane B checked 178 citation units with **165 CONFIRMED, 8 OFF-BY-N (NIT), 5 MISATTRIBUTED (MINOR), 0 ABSENT, 0 MAJOR**, and its explicit load-bearing answer is *no* — the §5 provenance chain (`INDEX.md:53`, snapshot `:150`/`:152`/`:154`/`:158`, `test_model_profile.py:100`/`:127`, pilot receipt path/values, `local_model.py:141-142`) verifies verbatim at the base commit.

## 4. Provenance separation — the central deliverable

### 4.1 Proven source-only completeness (`MEASURED` by this review)

| Claim | Verification |
| --- | --- |
| PR #160 is merged at `226cd3efa3fba35011d68553914fcb26316fd460`, `^1 = fe2e5352a2…`, changes exactly 7 paths (+1311/−32), and does not touch `src/vip_fvs/cli.py`, `embedding.py`, `local_model.py`, `local_semantic.py`, `model_profile.py`, `model_space.py` | Lane A item 2 — all verified, `edge`/`blame` clean |
| Preserved ref/tree/ancestry and `INDEX.md:53` citation | Lane A item 3 — verified |
| Owner backup `17edacbe…` untouched by PR #193 and an *ancestor* of `main` (276 behind) | Lane A item 4 — verified |
| The six `codex/*` evidence commits are genuinely unmerged; review tips are branch tips; producers vs tips attributed correctly | Lane A item 5 — verified |
| `require_committed_geometry(committed_rows, committed_bytes, row_width_bytes)` at `storage.py:330-351`, error order `COMMITTED_COUNTS_NEGATIVE` → `COMMITTED_BYTES_NOT_ROW_ALIGNED` → `COMMITTED_ROWS_BYTES_DISAGREE`, callers `storage.py:369,468,573`, `search.py:457`, live width from `indexer.py:61-66`, 8 refusal tests | Lane B items 13–37 — all confirmed |
| Suites at base **and** current main: `experiments/persistent_local_index/tests` `310 passed, 10 skipped`; `tests/gate1` `211 passed`; `tests/vip_fvs` `1217 passed, 1 xfailed`; only xfail is strict at `tests/vip_fvs/adversarial/test_temporal_evidence_v1_matrix.py:376` | Lane C — reproduced; base→main test-tree delta = 0 files |
| V2 source boundary: `open_siglip2_session` `:167-229`, no default loader `:200-203`, `authentic=True` refusal `:223-226`, inert 8-item checklist `:39-48`, no torch/transformers import, zero non-test callers, CLI real mode V1-only `cli.py:689-706`, `--model-profile-json` fake-only `:613-615` | Lane B items 57–67, 129–146 — confirmed |

The 10 skips are environmental (absent `/tmp/opt_media/{cfr,vfr}.mp4` generated fixtures), not modeling gaps; `ffmpeg/ffprobe 9.0.2` are present.

### 4.2 Historical / reported provenance (not re-executed here)

| Item | Class | Why it stays historical |
| --- | --- | --- |
| `docs/agent-runs/run-20260921-local-semantic-real-pilot/normalized-results.json` (MPS, 59 rows, generation `648dd739…`, space `3840a0f4…`, `PASS`) | Historical receipt (`MEASURED` at the time) | No dimension field in the JSON; `768-D` is supported by `owner-review-packet.md:32` and `EMBEDDING_DIM=768`, not by the receipt. Not re-executed. |
| Six unmerged `codex/*` receipt commits (`f8361c9b…`, `989c1bc6…`, `7356a1ee…`, `634bfed4…`, `e77690b9…`, `ce3f5700…`) | Unmerged, attributable, historical | Produced at `main@748818e8…` on 2026-10-11, **before** PR #160 changed `storage.py`/`search.py`; one bounded synthetic-input MPS pass (1 PIL image + 1 text, `[1,768]` finite, no network, no download, no protected media); a host inventory — no real media, no benchmark, no completion-runtime reconstruction |
| `03_V1_BASELINE_SNAPSHOT.md:152` pilot identity paragraph | Authority-preserved historical provenance | The snapshot itself says it "did not inspect or hash any local model asset" |
| 2026-10-11 published per-file digests (`cd85b3d2…`, `c6e405cb…`, `d6423dae…`, `2b6a1ff6…`, `1e5036be…`) | Reported, **not traceable at base** | Lane B: none of these five prefixes occurs anywhere in the base tree; only the weights, preprocessing, processor and space digests are base-traceable (`03…:152`, `owner-review-packet.md:32`). Their traceable source is the unmerged `artifact-identity.json`. |

### 4.3 Local model-asset re-measurement — `MEASURED`, bounded (this review, Lane E)

Read-only hashing of the already-present local bundle under `~/.codex/model-acquisition/gate0/google--siglip-base-patch16-224/7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed/` using the repository's own helpers at base `eaa90f3b` (no model load, no network, no decryption, no inference):

```text
2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8  812672320  model.safetensors
cd85b3d28829722820bcb89a2cfbb4160e55fd359249a3044da724166a8d9688        432  config.json
d11ccb80f15d358a11bdb070e92e2d889005874b7db15823d5f10d9b2533b14a        368  preprocessor_config.json
2b6a1ff67a27e0df9ac0c7d93250fc0d87431c7b366b3d5669217104f9088a26        409  special_tokens_map.json
1e5036bed065526c3c212dfbe288752391797c4bb1a284aa18c9a0b23fcaf8ec     798330  spiece.model
c6e405cb7c670d56636a9402c81023a55bc6c3c53d89cf02b92f5c5005bfe920    2399357  tokenizer.json
d6423dae508cc3a129d22ea443841c111832a1a73125b8f25ea8736951698bcb        711  tokenizer_config.json
(plus README.md 4116 B, BIG_VISION_LICENSE.txt 11356 B)
total_bytes: 815887399
digest_processor_assets:            4806b21bbf8b71362f21a021f2be993f6339e67c212f776f73b03b8f12ea7980
digest_image_preprocessing_assets:  d11ccb80f15d358a11bdb070e92e2d889005874b7db15823d5f10d9b2533b14a
semantic_space_id(from measured digests): 3840a0f423fa3ef6c273e61160131dd8c698c83873e9db99ee1917750e5cfe5a
row_width_bytes: 3072 (= 768 × float32)
```

All values equal the frozen V1 identity recorded at `03_V1_BASELINE_SNAPSHOT.md:152`, `11_V1_TO_V2_BASE_RUNBOOK.md:15` and `owner-review-packet.md:32`. **What this does and does not establish:**

- **Establishes:** the bytes present on this host reconstruct the exact frozen V1 semantic-space identity through the repository's own digest functions, including the aggregate processor and preprocessing digests and the `SemanticSpace` identifier.
- **Does not establish:** upstream authenticity/chain-of-custody (no network or receipt verification was performed), license review (the bundle ships `BIG_VISION_LICENSE.txt`, which was not adjudicated here), that this bundle is what the historical pilot or the preserved completion state loaded, or any runtime behavior. Those remain `NOT_OBSERVED` / `BLOCKED` as recorded.
- **Authority note:** hashing an already-present local file is not acquisition, loading or inference, so it stays inside the permitted envelope. It does not convert the bundle into an "authorized source" for authentic runtime work: WBS D-2 ("licensed model assets/host") is still `PENDING`.

### 4.4 What remains `NOT_OBSERVED` or `BLOCKED` after this review

- Exact completion-runtime applicability of the historical model and processor identities — **`BLOCKED`** (snapshot `:154`, unchanged).
- Historical full-environment reconstruction; tokenizer-emitted IDs; embedding-table compatibility; semantic correctness — **`NOT_OBSERVED`** (snapshot `:158`).
- Current MPS behavior, fresh authentic re-execution, present-day production inference — **`NOT_OBSERVED` / `NOT_AUTHORIZED`**.
- Any authentic SigLIP2 (V2) identity, checkpoint, tokenizer or space — **absent by construction** (synthetic placeholders, `model_profile.py:38-42`).
- Gate B readiness and the full migration — **`NO_GO_BLOCKED`**.

## 5. The `:154` `BLOCKED` statement is preserved, not lifted

`docs/migrations/siglip2-post-completion/03_V1_BASELINE_SNAPSHOT.md:154`, verbatim (file identical at base and `main`):

> `The existing 125-test record remains the exact prior evidence at preflight commit `b296b5ca5a805d151412cf848fa397266fe23052`; it is imported unchanged into the 2026-10-11 refresh evidence. Additional model-free synthetic coverage is recorded in the refresh run report. Neither test record establishes local model/runtime reproducibility. Exact completion-runtime applicability of the historical model and processor identities remains `BLOCKED` pending permitted evidence.`

Independent confirmation that **nothing supersedes it**: the file ends at `:158`; `:156` is only the heading `### Post-adoption receipt reconciliation`; `:158` says the later receipts "do not rewrite the historical pilot receipt or prove historical full-environment reconstruction" and re-states remaining `NOT_OBSERVED` items. PR #193 records this correctly (`README.md:107-112`, `INDEPENDENT_REVIEW.md` MAJOR #2) and does **not** claim to discharge it.

**Lane E adds one narrow fact and does not move the status.** The local bundle's identity now has a reproducible `MEASURED` basis on this host (§4.3). That is *asset identity*, not *completion-runtime applicability*: nothing here shows the preserved completion state actually ran against these bytes, and no permitted runtime evidence exists. **`:154` therefore remains `BLOCKED` and must not be edited, softened, or marked superseded by this review.**

## 6. Authority reconciliation

| Instrument | Exact recorded status | Effect today |
| --- | --- | --- |
| ADR-0002 base | `ACCEPTED — COMMITTED POST-COMPLETION WORK` (`ADR-0002:5`); `:11` "does **not** authorize that work to begin now" | Design decision only; no execution or acquisition authority |
| ADR-0002 Proposed Amendment 1 (Gate A/B two-stage entry) | `PROPOSED_FOR_EXACT_OWNER_REVIEW — NOT APPROVED — NOT ACTIVE — NOT AUTHORIZED_FOR_EXECUTION` (`:495`) | No route to begin |
| ADR-0002 Adopted Amendment 2 — "model-free synthetic Tasks 2–5" (heading `:519`) | `OWNER_ACCEPTED — CANONICALLY_ADOPTED — NOT_AUTHORIZED_FOR_EXECUTION` (`:521`); `:525` "No Task 2–5 work is READY from adoption alone" | Only per-slice exact grants can make a synthetic task READY; **none is recorded** |
| ADR-0002 Proposed Amendment 3 / T9-SYN (separate instrument, heading `:545`) | Governance text merged by PR #86 at `dab471b768811a7c1e3791e4f79de4539bd12d33`; `NOT_AUTHORIZED_FOR_EXECUTION` (`:547`); test-only | No execution grant; `:547` also records an unresolved mismatch with the pre-adoption `PREPARED_FOR_EXACT_OWNER_ADOPTION` record |
| ADR-0002 native-Base Task-4/5 source-only exception | `PROPOSED_NOT_ADOPTED — NOT_AUTHORIZED_FOR_EXECUTION` (`:535-:537`) | **This is the only instrument that could authorize authentic adapter/CLI source work, and it is not adopted.** Blocks the authentic halves of G1.2.3/G1.2.4 |
| Gate B / Task-0 receipt `26_COMPLETION_AND_MIGRATION_READINESS_CHECKLIST.md:32,:40` | `NO_GO_BLOCKED`; `receipt_completion_state: COMPLETE_BLOCKED_OUTCOME`, `readiness_status: NO_GO_BLOCKED` (`229d08f5…`) | Full Task 0 / V2 Bootstrap not startable |
| Migration plan `docs/superpowers/plans/2026-10-09-vip-v2-siglip2-migration-implementation-plan.md:14` | `OWNER_APPROVED_FOR_PLANNING; IMPLEMENTATION NOT AUTHORIZED` | Planning only |
| `docs/INDEX.md:53` | "**pending owner plan review and execution method selection**"; "no source-code/model/real-media execution is approved" | No execution |
| ADR-0003 | `Accepted by the repository Owner on 2026-10-24`; verifier must emit `DISABLED  development source authorization: DEVELOPMENT_SOURCE_AUTH_ENFORCEMENT=DISABLED_BY_OWNER` (`:53-55`), and a removed check is "never as a successful" pass (`:56-57`) | Removes a development-time guard; **grants nothing** |
| WBS `main:142` | "Complete Base and SO400M adapter source **under their own implementation authorization**" | The WBS itself conditions that work on separate authorization |
| WBS `main:320` (`VIP-G1-BASELINE`) | "read-only; no downloads, real runtime or provider" | Scopes the baseline lane to read-only work |

**Two recorded tensions the review must not paper over:**

1. **Plan status.** The plan says the owner accepted the exact reviewed plan blob `78127a9199a912531d5b2240eed66e93814d83f3` on PR #69 and labels itself `OWNER_APPROVED_FOR_PLANNING`, while `INDEX.md:53` says plan review is "pending" and checklist 26 records `PENDING_OWNER_PLAN_REVIEW`. Both texts are verbatim-correct; the repository is internally inconsistent about whether plan review happened. Nothing in either reading grants execution, so this does not change the authority conclusion — but it must be resolved by the owner before any document claims plan-phase closure, and PR #193 cites both texts without flagging the conflict.
2. **`gate2-reliability` vs this reconciliation.** `docs/agent-runs/2026-10-25-gate2-reliability-execution/lanes/host-and-real-v1-prerequisites.md:76` states, on current `main`, that the local bundle "**has not been re-hashed** — digest match is `NOT_OBSERVED`". PR #193's §5 asserts a full re-hash with matching values, and its four documents never mention that Gate-2 lane (grep: 0 hits). Both statements were true when written by their own authors, but a reader of `main` can now conclude two different things about the same load-bearing provenance claim. This is a same-day, unreconciled contradiction that a docs-only reconciliation note should close; the historical lane memo should **not** be rewritten.

**Net authority finding (Lane D §H, independently reproduced):** there is no affirmative execution authority for new authentic V2 Task-4/5 source work, authentic tokenizer contract work, or authentic CLI seam work at `main@078fd6f4…`. What exists is (a) already-merged source-only work from PR #160 (historical fact, not new authority), (b) adopted Amendment 2's framework with **no recorded per-slice grant**, (c) T9-SYN as test-only-not-authorized, and (d) docs-only reconciliation, which changes no authority and conveys none. **PR #193's §8 table is therefore a correct refusal of authority, not a grant of it.**

## 7. Unresolved tokenizer/BOS/EOS and product-CLI boundaries

### 7.1 Authentic tokenizer contract (WBS `main:143`) — the precise open question

The V2 text contracts are literal synthetic labels: `vip-v2-siglip2-base-224:text-synthetic:v1` and `vip-v2-siglip2-so400m-384:text-synthetic:v1` (`model_profile.py:38-42`, docstring `:5-7`). The profile revision/weights for both V2 arms are placeholders (`"1"*40`, `"c"*64`). The recall checklist item `text_special_token_ids_resolved_49406_49407_discrepancy` (`siglip2_native.py:41`) is inert.

PR #193 §6 describes BOS/EOS `49406`/`49407` as exceeding "the fixture vocabulary range". That phrasing is not supported: there is no fixture vocabulary in the repository. The only recorded range is the design spec's historical tokenizer warning about `0..31999` (`docs/superpowers/specs/2026-10-09-vip-v2-siglip2-integration-design.md:112`), while public configs cited elsewhere in the repository report `vocab_size=256000` (`12_V2_BASE_TO_SO400M_RUNBOOK.md:17`, `20_EXTERNAL_EVIDENCE_AND_SOURCE_PACK.md:202`), under which both IDs are *in* range.

**The genuinely unresolved question is not "are 49406/49407 out of range" but which upstream tokenizer family and vocabulary the authentic SigLIP2-Base / SO400M arms actually use, and what their BOS/EOS/padding IDs and text-pooling reduction are.** Under `0..31999` the IDs are anomalies; under `256000` they are ordinary special-token indices. The contract therefore cannot be specified from source alone: it needs either (i) an authoritative V2 model identity/revision plus a permitted asset read, or (ii) an owner-approved *provisional* contract statement explicitly labelled `NOT_OBSERVED` and non-executable. Until either exists, WBS `main:143` cannot be checked and G1.2.3 stays partially `BLOCKED`.

### 7.2 Product CLI boundary (WBS `main:145-147`)

- Real mode builds only the V1 runtime: `_real_runtime` at `src/vip_fvs/cli.py:689-706` constructs `LocalModelSpec` + V1 `SemanticSpace` + `checked_runtime`; there is no profile/V2 branch.
- `--model-profile-json` is fake-only: guard at `cli.py:615` (`MODEL_PROFILE_JSON_REQUIRES_EXPLICIT_FAKE_MODE`), flags at `:411`, `:431`, `:445`.
- `open_siglip2_session` has zero non-test callers and `src/` has zero `siglip2` hits — the authentic session exists only as an injected, refusing source boundary.
- There is no 1152-D product-path CLI test (`test_product_index_query.py` has no `1152` reference; 1152 coverage lives in storage/indexer tests), so `main:146` ("bind profile selection … with unchanged default V1 behavior") cannot be claimed.
- `main:147` ("preserve source-use policy check before authentic runtime open and isolate all vector spaces") is half-satisfied by construction (V1-only open path; `SemanticSpace` separation and cross-space refusal exist) but the *authentic* half has no runtime to order against.

Both remaining G1.2.4 bullets therefore stay `PENDING`; the second is `NOT_OBSERVED` in its authentic half.

### 7.3 Profile-identity placeholders

`vip-v2-siglip2-base-224` and `vip-v2-siglip2-so400m-384` carry placeholder revision/weights and synthetic text contracts. That is a deliberate, documented design (model-free profiles), and no frozen contract should be changed to "fix" it. But it means **every "V2 identity" statement is an identity of a placeholder**, which is why no V2 provenance claim can be promoted to `MEASURED`, and why any proposal to make those profiles authentic is an architecture/contract change requiring owner authority, not a source-only task.

## 8. Assertions that can close without an authentic runtime

**Closable now (source-only):**

1. G1.1.4 reconciled (`main:129`) — after the reconciliation report is durably committed (and, preferably, its docs merged).
2. Preserved ref/tree/ancestry and `INDEX.md:53` citation (`main:130`, first clause).
3. Exact current V1 *source and test* behavior preserved, byte-identical migration surface, suites green at base and current `main` (`main:130`, second clause) — worded to exclude runtime behavior.
4. Local model/processor identity at bounded scope, as `MEASURED` by read-only re-hash, with explicit provenance caveat (`main:130`, third clause) — must not be worded as provenance discharge.
5. Model-free profiles vs incomplete V2 runtime distinction (`main:131`).
6. ADR-0002 / Gate-B readiness, plan authority, symbol inventory (`main:132`) — with the T9-SYN scope and plan-status tension corrected.
7. Ownership precondition for new writers (`main:133`).

**Not closable without authentic runtime / authorization:** `main:143` authentic tokenizer contract (also needs an authentic identity); `main:144` is already `[x]` for the *source-only* refusal and must stay scoped that way; `main:146`/`:147`; `main:142`; all of G1.3/G1.4; the V2 halves of `main:131`/`:144`'s evidence; `03_V1_BASELINE_SNAPSHOT.md:154`; Gate B.

## 9. Findings register

### 9.1 Substantive corrections required in PR #193 before merge (exclusive writer)

| ID | Location | Finding | Required correction |
| --- | --- | --- | --- |
| S-1 | `README.md` §8 adopted-Amendment-2 row | Folds T9-SYN into Adopted Amendment 2; T9-SYN is a separate instrument (`ADR-0002:545`) | "Adopted Amendment 2 (synthetic Tasks 2–5)" and a separate T9-SYN row citing `:547` (and its recorded pre-adoption mismatch) |
| S-2 | `README.md` §8 migration-plan row | Juxtaposes plan `:14` `OWNER_APPROVED_FOR_PLANNING` with `INDEX.md:53` "pending owner plan review" without flagging the conflict or checklist 26's `PENDING_OWNER_PLAN_REVIEW` | State the doc-vs-doc tension explicitly; neither reading grants execution |
| S-3 | Whole document set | Does not reconcile `docs/agent-runs/2026-10-25-gate2-reliability-execution/lanes/host-and-real-v1-prerequisites.md:76` ("has not been re-hashed — digest match is `NOT_OBSERVED`") with its own re-hash claim | Add one reconciliation note citing the measured digests and the Gate-2 lane line; do not edit the historical lane memo |
| S-4 | `README.md:128-131` | Five per-file processor digests attributed to "the 2026-10-11 published per-file identities", but none is traceable at base | Cite the unmerged `artifact-identity.json` and this review's independent re-hash; the aggregate digests are the base-traceable ones |
| S-5 | `README.md:203`, `WBS_DELTA.md:145` | "`test_rejected_source_does_not_open_v2_model` absent repo-wide" is literally false (identifier at `GATE3_CLI_HANDOFF.md:81`,`:98`, plan `:38`,`:145`; no test definition/file) — contradicts the PR's own corrected G-4 wording | Use "no test definition or file exists; the identifier appears only as a future-test name at …" |
| S-6 | `README.md:178-179` | "BOS/EOS exceed the fixture vocabulary range" — no fixture vocabulary exists; documented warning range is `0..31999`; public configs say `256000` | Replace with the §7.1 precise statement: unresolved tokenizer identity / special-token mapping under conflicting vocabularies |
| S-7 | `README.md:78-79` | Says the SO400M checkpoint digest is "recorded as `NOT_VERIFIED`"; the plan pins it as frozen spike identity (`plan:26`) and only `Q8 real inference` is `NOT_VERIFIED` | Correct the attribution |
| S-8 | `INDEPENDENT_REVIEW.md:23` | Claims all NIT range drift was "corrected"; five ranges are still wrong and two further over-extended ranges are unlisted | Correct the disposition record or list residual ranges |

### 9.2 Minor/NIT (apply with S-1…S-8 if the author revises)

`SOURCE_TEST_MAP.md:80` V1 fixture span (`:19-97` fixture, V1 `:28-53`, V2 `:54-97`); `SOURCE_TEST_MAP.md:14` `ModelProfile :46-71` → `:46-66`; `:51` `create_adapter :88-109` → `:88-102`; `:71` `build_fake_profile_runtime :152-197` → `:152-196`; `README.md:98`/`SOURCE_TEST_MAP.md:42` `search.py:482-485` (statement `:483-485`); `:582-585` (block ends `:586`); `README.md:198` `:457-458` → `:457-459`; `README.md:140` "59 rows, 768-D" (dimension not in the JSON; cite `owner-review-packet.md:32`/`EMBEDDING_DIM`); `WBS_DELTA.md:132` precision ids `:29-36` → `:32-37`; `README.md:271-272` naming `validate_manifest_compatibility` as a standalone space validator.

### 9.3 This review's own corrections/limits

- Lane A's dirty-tree count is 231 porcelain entries (72 untracked), not the 378 recorded in the Lead's earlier recon; the 378 figure is withdrawn.
- The `verify-workspace.sh` "Python bootstrap … does not compile" FAIL is sandbox-induced (`/usr/bin/python3` 3.9.6 pycache redirect); with `PYTHONPYCACHEPREFIX` redirected it passes, and both scripts compile under `.venv`. The 4-FAIL record in PR #193 §13 is therefore environmental, not a source defect — but it is also not a clean verifier pass, and neither this review nor PR #193 may claim one.
- This review did not attempt an authentic runtime operation, did not adjudicate `BIG_VISION_LICENSE.txt`, and did not verify upstream chain-of-custody.

## 10. Recommendation and sequencing

**Recommendation: RETAIN PR #193 as an OPEN DRAFT. Do not merge it. Do not treat it as authority. Have its exclusive writer apply S-1…S-8 (or, if the author will not revise, keep it as historical evidence and land the corrections in the docs-only reconciliation below).**

| Step | Action | Owner | Gate |
| --- | --- | --- | --- |
| 1 | PR #193 stays draft; author applies S-1…S-8 and re-runs the citation audit; head may change but remains draft | PR #193 exclusive writer | none (docs only) |
| 2 | Land this independent review (this branch) as a docs-only PR; it records the disposition and the measured provenance | Lead reviewer | no merge of #193 implied |
| 3 | Docs reconciliation note for the `gate2-reliability` contradiction (S-3), exclusive scope: the new run directory only | any single docs writer | docs only |
| 4 | WBS delta packet (P-C): apply the split `main:130` lines + check `main:129`, citing merged, immutable report SHAs | single WBS writer | after steps 2–3 merge; not pending on any runtime |
| 5 | Only then consider G1.1.4 `[x]` in the WBS | WBS writer | step 4 |
| 6 | Authentic V2 work (adapter/tokenizer/CLI) | — | **BLOCKED**: requires a fresh exact owner grant and, for authentic behavior, Gate B resolution |

**READY now (docs-only, exclusive scopes, no authority conveyed):**

| Task | Exclusive write scope | Why READY |
| --- | --- | --- |
| D-1 `gate2-reliability` provenance contradiction reconciliation note | new file under `docs/agent-runs/2026-10-25-g1-1-4-representation-baseline-reconciliation/` (or a new dated run dir) | contradictions are doc-vs-doc; no measurement or runtime needed; this review supplies the measured values |
| D-2 Provisional V2 tokenizer/special-token/pooling contract statement, explicitly `NOT_OBSERVED`/non-executable | new file under `docs/migrations/siglip2-post-completion/` (no edit to existing frozen docs) | resolves the phrasing only; does not assert authenticity |
| D-3 WBS delta application packet (P-C) | `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md` (single writer) | depends on D-1/D-2 and merged review SHAs, not on authorization |

**CONDITIONAL_READY — blocked on an exact per-slice grant, not on architecture:** the synthetic three-profile space-contract test (P-B), the injected-loader adapter slice (P-A), and the fake-path CLI seam (P-D). Each needs a recorded exact grant under adopted Amendment 2 (or a new owner instrument) plus disjoint `src/`+`tests/` ownership; `cli.py` remains single-writer. Under the current record these are **not** READY.

**BLOCKED with exact reason:** G1.2.3 authentic adapter source and authentic tokenizer contract (`ADR-0002:535-537` not adopted; Gate B `NO_GO_BLOCKED`; WBS `main:142`/`:143`); G1.2.4 authentic halves; G1.3.1, G1.4.x; `03_V1_BASELINE_SNAPSHOT.md:154`; any V2 provenance promotion.

See [DECISION_MATRIX.md](DECISION_MATRIX.md) for the full authority/options/evidence/reconsideration table and [SIX_CYCLE_LEDGER.md](SIX_CYCLE_LEDGER.md) for the refinement ledger.

## 11. Non-claims

This review does **not**: authorize any Task-4/5, authentic-tokenizer, CLI, Gate-B or Gate-promotion work; modify the WBS, ADR-0002/0003, the migration plan, any frozen contract, PR #193, or any historical run record; discharge `03_V1_BASELINE_SNAPSHOT.md:154`; establish upstream model authenticity, license compliance, or runtime behavior; promote the local bundle to an "authorized source"; or assert that PR #193 is merge-ready. It is independent evidence and a disposition recommendation only.

## 12. Verification record

| Check | Command / method | Result |
| --- | --- | --- |
| Fetch and ancestry | `git fetch --prune origin`; `git merge-base`; `git rev-list --count` | `origin/main=078fd6f4…` unchanged at start and end; PR base 11 commits behind; head not ancestor of main |
| PR state | `gh pr view 193 --json …` | `OPEN`, `isDraft=true`, head `3b62824d7e…`, `MERGEABLE`/`CLEAN`, `reviews=[]` |
| Merge simulation | `git merge-tree --write-tree origin/main 3b62824d7e` | clean tree `f25cd4fbb…` |
| Gate-1 drift | `git diff --stat eaa90f3b 078fd6f4 -- <Gate-1 surface>` | empty |
| Suites (base and main) | `PYTHONPATH=src:experiments:scripts .venv/bin/python -m pytest <suite> -q -p no:cacheprovider` in `/tmp/vip-base-eaa90f3b` and `/tmp/vip-main-078fd6f4` | `310 passed, 10 skipped`; `211 passed`; `1217 passed, 1 xfailed` — identical both ways |
| Node counts | `pytest --collect-only -q` per file | 8/26/15/42/33/28/10/28 = 190, all match |
| Citations | 178 file:line units opened at base | 165 CONFIRMED, 8 OFF-BY-N, 5 MISATTRIBUTED, 0 ABSENT |
| Authority text | verbatim read at base and main | all status strings exact; 2 imprecise composites |
| Local bundle | read-only `sha256` over 9 files + `digest_processor_assets`/`digest_image_preprocessing_assets`/`semantic_space_id` at base | 7/7 per-file + 3/3 aggregate identities match frozen V1 (Lane E, §4.3) |
| Verifier | `scripts/verify-workspace.sh` at base | exit 1 with 4 FAILs (3 worktree-artifacts, 1 sandbox python-version artifact); secret scan PASS; `DISABLED_BY_OWNER` line as required |

Environment: repo `.venv` Python 3.14.9, pytest 8.3.3, numpy 2.5.3; `ffmpeg`/`ffprobe` 9.0.2 present. All lanes were read-only against tracked trees; the only writes were the lane memos and this run directory.
