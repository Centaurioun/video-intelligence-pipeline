# A00 — SigLIP2 Base alpha: current-main capability, evidence and authority reconciliation

**Date:** 2026-11-16  
**Exact readback anchor:** `main@c40a9336b86b70330fcda317155daa8f6b94dc4a`  
**Status:** `A00_READ_ONLY_RECONCILIATION` / `ALPHA_NOT_ACCEPTED` / `MODEL_ASSETS_NOT_OBSERVED` / `NO_EXECUTION_GRANT`  
**Scope:** Owner requested the next evidence-backed alpha work item after merge of RS-01 PR #288, without reviving legacy PRs #215/#227 or performing speculative CodeScene refactoring. No source code, model files, archive data or Git main were changed by this assessment.

## 1. Governing decision

Read together:

- `docs/project/13_2026-11-14_OWNER_ALPHA_FEATURE_FREEZE.md`: **authentic** `google/siglip2-base-patch16-224` on **one explicitly authorized** video; persistent index reopened in a fresh process, natural-language query returns source-attributable measured-PTS `POINT` candidates and owner-operable CLI/receipts. No synthetic run can count as authentic alpha.
- `docs/project/14_2026-11-14_ALPHA_MUST_DO_AND_BACKLOG.md`: `A00–A06` design backlog; not execution authority. Later `D01–D09` and CodeScene debt remain deferred unless a demonstrable AC blocker.
- `docs/decisions/ADR-0002-post-completion-siglip2-migration-and-benchmark.md`: V1 preservation, V2 representation separation, later SO400M and three-way benchmark are committed decisions; this ADR does **not** automatically authorize model acquisition, Gate-B promotion or broad migration.
- `docs/migrations/siglip2-post-completion/32_PROVISIONAL_SIGLIP2_TOKENIZER_PROCESSOR_POOLING_CONTRACT.md`: dated 2026-10-25 **provisional, non-executable** evidence. Its statements that no authentic Python path existed are historical at its old SHA, not current code inspection. The **tokenizer/pooling semantic verification requirement remains open**; do not silently upgrade it to MEASURED.
- `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` top dated 2026-11-14: earlier main/ref and V1 acceptance; verify against this A00 readback rather than treating historical “next” claims as current.

## 2. Current source inspection: distinct implementation from executed proof

| Area | Current-main source observation (verified file and function) | Honest disposition |
|---|---|---|
| Native Base session entrypoint | `experiments/persistent_local_index/siglip2_native.py`: `AuthenticSiglip2Session`, `build_authentic_siglip2_base_profile`, `open_authentic_siglip2_session`, `load_authentic_siglip2` **exist**. `AutoProcessor/AutoModel.from_pretrained(..., local_files_only=True, trust_remote_code=False)` appears in the real path; CPU/MPS selection and weight/asset digest checks are present. | `SOURCE_PRESENT`; actual pinned model asset existence, successful load and authentic embedding/pooling semantics **NOT_OBSERVED**. No rewrite from scratch. |
| Earlier injected “source-only” path | Same module: `open_siglip2_session` still **requires injected loader** and refuses an injected double that claims authentic. This is a separate boundary, **not a contradiction** of the now-present `open_authentic_siglip2_session`. | `SOURCE_PRESENT`; preserve both intended contracts. |
| Profile/pinning | `model_profile.py` defines a closed `vip-v2-siglip2-base-224` profile, 768-D, separate semantic space. Native module pins revision `75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2` and a weight digest. | `SOURCE_PRESENT`; **actual asset bytes and effective runtime identity NOT_OBSERVED**. Synthetic profile labels cannot substitute for native proof. |
| Existing persistent index/query | `experiments/persistent_local_index/indexer.py` persists source/sample metadata and source-native PTS; `search.py` contains `open_generation_for_query`, `query_generation`, exact top-k and PTS/timebase. `cli.py` already has separate `index` and `query` commands, with SigLIP2 detection routed through `embedding.load_session`. | `SOURCE_PRESENT`; authentic Base end-to-end source → persist → **new process** query **NOT_OBSERVED** at this main SHA. Do not rebuild engines. |
| Synthetic CLI test | `experiments/persistent_local_index/tests/test_cli_e2e.py::test_cli_index_and_query_with_siglip2_base_assets` uses **fake local weights** and `--fake-embedder` for both commands; it checks synthetic generation and JSON output. The manifest contains `siglip2-base-224:text-authentic:v1` **identity label** despite test-only fake vectors. | `SYNTHETIC_ONLY`; **not** an AC-01/AC-04 authentic acceptance receipt. Verify against possible misleading evidence interpretation; do not claim a defect without a reproducible failing contract. |
| Session/unit tests | `tests/test_siglip2_native.py` uses fake-injected adapter tests; `tests/test_siglip2_session.py` tests SOURCE refusal and negative authentic-open paths with in-memory fixtures, not successful load on a real pinned checkpoint. | `SYNTHETIC_NEGATIVE_COVERAGE`; authentic paired image/text verification **NOT_OBSERVED**. |
| Latest merged maintenance | PR #285, #286 and #288 merged on prior main. RS-01 extracts measured authority checks in `real_source_service.py`. GitHub Actions at `main@c40a9336...` completed **8/8 synthetic/receipt jobs SUCCESS** (separate Dependabot SUCCESS). | `HOSTED_SYNTHETIC_CI_PASS`; unrelated to actual authentic SigLIP2 acceptance. |
| Prior real pilot | [Issue #237](https://github.com/Centaurioun/video-intelligence-pipeline/issues/237) concerns an earlier, expired-scope local pilot and old measured-probe constraints. V1 M3 real receipt is SHA-specific. | `HISTORICAL`; **not** current SigLIP2 Base permission or evidence. |

**Observed potential source/evidence mismatch:** the dated `A02` table describes the authentic loader as absent; it is present now. This finding corrects only **source existence**, not `A02 COMPLETED`. Likewise, the old provisional tokenizer document remains a historically valid observation at its original SHA.

## 3. Gate-aligned alpha gap/authority matrix (no auto-promotion)

| Work item / AC | Current evidence | Minimum next proof | Authority / state |
|---|---|---|---|
| `A00` / AC-01…07 | Current source and historical decisions inspected at exact main. | Owner chooses scoped, offline local inspection/verification boundary and confirms no Gate B/frozen-contract clause silently bypassed. | `MUST_FOR_ALPHA`: planning evidence; decision still required for restricted operations |
| `A01` / AC-01 | Pinned root, revision and digest declared **in code**; local Mac state inaccessible here. | Read-only local files/runtime availability/processor/tokenizer inventories and exact pinned asset digests (where explicitly permitted); **no download, model open or inference** in inventory stage. | `OWNER_BLOCKED_MUST` for asset acquisition/open; `NOT_OBSERVED` on local assets |
| `A02` / AC-01 | Native loading source **exists**; unit tests do not prove authentic model semantics. | Independently check tokenizer/preprocessing special-token IDs (including historical 49406/49407 dispute), actual processor behavior, image/text pooling and 768-D finite normalized aligned embeddings on pinned model. | **Not authorized** to open model/run native inference; require explicit Owner scope and applicable Gate ruling |
| `A03` / AC-02,06 | `indexer`, `embedding.load_session`, CLI real/fake routing and authorization abstractions exist. | Only if A01/A02 prove a real gap, write **minimum** TDD repair. Check existing source authorization / identity and true offline operation at exact candidate SHA. | `PARTIAL / RUNTIME_NOT_OBSERVED`; no speculative rewrite |
| `A04` / AC-02–04 | Durable SQLite/generation and independent `query` APIs exist. | One explicitly authorized source: real Base index, close the process, fresh process query same generation **without video decode/re-embed**; preserve immutable source. | `OWNER_BLOCKED_MUST` for real video/model access; receipt missing |
| `A05` / AC-04–06 | PTS/timebase and ranked `POINT` projection source exists; V1 historic smoke only. | Attributable Base Top-K and source-native measured PTS evidence; small predeclared genuine known-moment positives and negative paths. No exact cut claim. | `NOT_OBSERVED` for authentic Base |
| `A06` / AC-07 | CLI exists. | Owner-operable Mac command recipe bound to actual accepted commit, model digest, source and a reviewed real receipt. | `NOT_OBSERVED` for completed Base alpha |

**Do not conflate**: CodeScene Code Health / synthetic CI / type-safe SOURCE APIs / model files on disk / authentic open / query relevance / full alpha acceptance. Each is a different evidence level.

## 4. Alternatives and decision

1. **Repeat the old CodeScene 20-file refactor campaign:** **REJECT** for this alpha step. Low score alone does not prove a causal blocker to AC-01…AC-07; historic debt remains `DEFERRED_COMMITTED`.
2. **Write another SigLIP2 runtime and/or index engine:** **REJECT** while existing authentic entrypoint and index/query paths are present. Risk of duplication and unauthorised architecture drift.
3. **Preferred:** exact-SHA A00 readback → **A01 read-only Mac inventory** → Owner/Gate decision for authentic pinned model test → single-video A02/A03/A04 proof → A05/A06 receipt; only TDD a demonstrated gap. No download, protected media or inference by implication.

If A01 shows assets missing, **STOP** with a named asset-provisioning decision; do not automatically fetch. If a Gate B/frozen-contract authority conflict exists, request the narrow successor ruling and preserve prior NO_GO_BLOCKED as historical truth.

## 5. Immediate next packet and stop conditions

**A01 inventory operator:** one local Codex isolated worktree/verified `main` checkout, read-only to current source/repo and model-file *metadata*; no mutation and no model load.

**Packet output:** (a) exact `main` and local checkout SHA; (b) declared vs observed model-root location, model/revision/weights/processor/tokenizer file presence, supported CPU/MPS environment and existing dependencies; (c) whether safe local digest check can run without unwanted downloads or side effects; (d) classification for each AC as `SOURCE_PRESENT`, `SYNTHETIC_ONLY`, `NOT_OBSERVED`, `OWNER_BLOCKED_MUST`; (e) any true alpha-critical missing contract with evidence; (f) a **bounded** Owner decision request for the next restricted operation, not a broad standing permission.

**Explicit no-go:** model download/install, authentic model open/inference, real/protected media read/index, provider egress, Gate status/promotions, archive processing, production export, Codescene policy changes, speculative source refactoring, `main` merge or destructive cleanup.

**Conclusion:** A00 source reconciliation is recorded at this SHA. **A01 local asset state, authentic model semantics and one-video acceptance remain PENDING/NOT_OBSERVED**. This is an evidence record and executable *read-only inventory handoff only*, not approval to run the model.
