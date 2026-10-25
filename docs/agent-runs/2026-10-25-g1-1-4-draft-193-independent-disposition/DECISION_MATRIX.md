# Decision Matrix — G1.1.4 reconciliation / PR #193 disposition

- **Base:** `main@078fd6f4b25cc1f684b16e249700e241b79cbe1c`; PR #193 head `3b62824d7ebf80efee6c7018ada978eacc93c91f`
- **Legend:** `READY` = executable today inside existing authority · `GRANT_GATED` = only an exact owner grant is missing · `BLOCKED` = a governing decision/evidence is missing · `OWNER` = the decision is the Owner's alone
- Every row lists the **existing authority text**, the alternatives considered, the alternatives **rejected and why**, the **evidence required**, and the **reconsideration trigger**. Nothing here creates authority.

## D-1 — May authentic SigLIP2 (V2) adapter source work begin? (WBS `main:142`)

| Field | Content |
| --- | --- |
| **Existing authority** | WBS `main:142` "Complete Base and SO400M adapter source **under their own implementation authorization**". ADR-0002 `:535` native-Base Task-4/5 source-only exception — "not active"; `:537` `PROPOSED_NOT_ADOPTED — NOT_AUTHORIZED_FOR_EXECUTION`. Gate B `NO_GO_BLOCKED` (`26_…:32,:40`; receipt `readiness_status: NO_GO_BLOCKED`). Plan `:14` `OWNER_APPROVED_FOR_PLANNING; IMPLEMENTATION NOT AUTHORIZED`. `INDEX.md:53` "no source-code/model/real-media execution is approved". PR #160's source-only session boundary is **merged historical fact**, not a grant. |
| **Status** | `BLOCKED` |
| **Proposed alternative A** | Adopt ADR-0002's native Task-4/5 source-only exception as an exact owner instrument, scoped to a *source-only, model-free, no-acquisition* slice (profile validation + injected-loader adapter + refusal semantics), with an explicit file-ownership map and no runtime open. |
| **Proposed alternative B** | Keep the exception unadopted; do only already-merged or docs-only work; leave `main:142`/`:143` open. |
| **Rejected: treat ADR-0002 "ACCEPTED — COMMITTED POST-COMPLETION WORK" as current authority** | `ADR-0002:11` "does **not** authorize that work to begin now"; `:13` defers acquisition/migration/benchmark. |
| **Rejected: treat ADR-0003 `DISABLED_BY_OWNER` as permission** | ADR-0003 removes a development-time *guard*; `:53-55` requires the verifier to print `DISABLED`, and `:56-57` forbids reporting a removed check as a pass. Enforcement disabled ≠ authorization. |
| **Rejected: infer a grant from adopted Amendment 2** | `ADR-0002:519` scopes it to "model-free synthetic Tasks 2–5"; `:525` "No Task 2–5 work is READY from adoption alone". No per-slice grant is recorded. |
| **Rejected: infer a grant from "G1.1.4 is next in the WBS"** | WBS `:343` checkmark policy forbids inferring completion/authority from task presence or agent prose; Gate-1 header `main:24` and WBS `main:320` keep the baseline lane read-only. |
| **Required evidence** | (i) a durable owner instrument (ADR amendment, PR-approved exact scope, or recorded decision) naming the slice, its contract fingerprint, and its write scopes; or an adopted native exception; (ii) Gate B re-decision for any authentic runtime behavior. |
| **Reconsideration trigger** | Owner adopts the native exception or Amendment 1's Gate A/B entry; or Gate B moves off `NO_GO_BLOCKED`; or the WBS records an exact per-slice grant for a source-only slice. |

## D-2 — How is the authentic tokenizer/processor/pooling contract specified? (WBS `main:143`)

| Field | Content |
| --- | --- |
| **Existing authority** | WBS `main:143` "Specify authentic tokenizer/processor/pooling, model identity, precision, device and failure semantics." V2 text contracts are **synthetic labels** (`model_profile.py:5-7`, `:38-42`); V2 revision/weights are placeholders (`"1"*40`, `"c"*64`); `siglip2_native.py:41` keeps `text_special_token_ids_resolved_49406_49407_discrepancy` inert inside `AUTHENTIC_SESSION_REQUIREMENTS` `:39-48`. ADR-0002 `:531` full Task 0 `NO_GO_BLOCKED` remains. |
| **Status** | `BLOCKED` for an *authentic* contract; `READY` only as a clearly provisional, non-executable statement |
| **The precise unresolved question** | Not "are 49406/49407 out of range", but **which upstream tokenizer family/vocabulary each authentic SigLIP2 arm uses, and what its BOS/EOS/padding/pooling contract is**. Recorded evidence is contradictory: design spec `:112` records a historical tokenizer warning about range `0..31999`; public configs cited at `12_V2_BASE_TO_SO400M_RUNBOOK.md:17` and `20_EXTERNAL_EVIDENCE_AND_SOURCE_PACK.md:202` report `vocab_size=256000`, under which both IDs are in range. |
| **Proposed alternative A** | Docs-only *provisional contract statement*: enumerate both candidate tokenizer families, mark each field `NOT_OBSERVED`, state that 49406/49407 are anomalies under a 32k vocabulary and ordinary indices under a 256k vocabulary, and forbid using the statement to open an authentic session. |
| **Proposed alternative B** | Defer to authentic evidence: require an authoritative V2 model revision + permitted asset read (tokenizer config inspection) before writing any contract text. |
| **Rejected: pin 49406/49407 as out-of-range** | Refuted by the 256k configs the repository itself cites; PR #193's "fixture vocabulary range" phrasing has no referent in the tree. |
| **Rejected: derive the contract from the V1 `padding=max_length` contract** | V1 is a SigLIP-1 family contract (`model_space.py:30-32`, 7/7 MISS note); V2 identity/preprocessing digests are synthetic and cannot ground a tokenizer claim. |
| **Required evidence** | For A: one owner-visible doc with explicit non-authority banner and the dual-vocabulary table. For B: authentic identity/revision + permitted read of `tokenizer_config.json`/`tokenizer.json` — i.e. an authorized asset operation. |
| **Reconsideration trigger** | An authentic V2 profile identity is adopted; or the Owner authorizes asset inspection; or the Owner accepts a provisional statement as the planning basis. |

## D-3 — May the product CLI be bound to profile selection? (WBS `main:146`)

| Field | Content |
| --- | --- |
| **Existing authority** | WBS `main:146` "Bind profile selection into existing FVS/CLI/index/retrieval path with unchanged default V1 behavior." Real path is V1-only (`cli.py:689-706`); `--model-profile-json` is fake-only (`:613-615`). WBS `main:133` records "no shared CLI edits" as the ownership precondition. |
| **Status** | `GRANT_GATED` in its fake/synthetic form; `BLOCKED` in its authentic form (depends on D-1/D-2) |
| **Proposed alternative A** | Fake-only seam: bind `--model-profile-json` through `_product_runtime` for index/query/query-multi with synthetic vectors, unchanged V1 default, no real-model path, and a new 1152-D product-path CLI test. |
| **Proposed alternative B** | Authentic seam: extend `_real_runtime` to construct a V2 session via `open_siglip2_session(loader=...)` — requires D-1 authority and an authentic loader (not available). |
| **Rejected: do B now** | No authentic loader exists (`:200-203`), the authentic handoff requires a native acceptance instrument (`:223-226`), and `cli.py` is a single-writer shared surface. |
| **Rejected: claim `main:146` from the existing fake profile flag** | The flag is documented fake-only; there is no 1152-D product-path test; claiming the checkbox would violate `main:343`. |
| **Required evidence** | Exact grant under adopted Amendment 2 for a T5-SYN slice naming `src/vip_fvs/cli.py` and `experiments/persistent_local_index/embedding.py` as exclusive scopes, plus a green fake-path test suite. |
| **Reconsideration trigger** | Grant recorded; or D-1 adopted and a V2 loader exists (still needs Gate B for authentic behavior). |

## D-4 — Source-use policy check and vector-space isolation before authentic open (WBS `main:147`)

| Field | Content |
| --- | --- |
| **Existing authority** | WBS `main:147`. Space separation is already contract (`model_space.py:52-64`, `semantic_space_id`; cross-space refusal `test_ranking.py:86`; ADR-0002 §13). Source-use policy check exists only as an ordering requirement in `GATE3_CLI_HANDOFF.md:81`; its test `test_rejected_source_does_not_open_v2_model` does **not** exist (identifier only at `GATE3_CLI_HANDOFF.md:81`,`:98`, plan `:38`,`:145`). |
| **Status** | `BLOCKED` in the authentic half; the isolation half is `READY` as a test-only addition once granted |
| **Proposed alternative A** | Test-only refusal ordering test using an injected loader and a synthetic rejected source path — proves "no open before source verification" without loading a model. |
| **Proposed alternative B** | Wait for the authentic instrument. |
| **Rejected: claim `main:147` complete because space isolation exists** | Half the bullet is an ordering guarantee for the authentic open, which has no runtime to exercise. |
| **Required evidence** | The grant from D-3; test may be written model-free against the existing injected-loader seam. |
| **Reconsideration trigger** | Grant recorded; authentic open instrument adopted. |

## D-5 — May the WBS G1.1.4 checkbox be flipped? (WBS `main:129-130`)

| Field | Content |
| --- | --- |
| **Existing authority** | WBS `main:343` checkmark policy: `[x]` only after verifying the outcome "on a cited immutable commit with relevant test/report/runtime evidence. No automatic checkmark from PR existence or agent terminal prose." |
| **Status** | `READY` (after the report is durably committed/merged) — **not** blocked by D-1/D-2 |
| **Proposed alternative A** | Apply `WBS_DELTA` after this review and the reconciliation are merged: check `main:129`, split `main:130` into three lines, check the two source/`ref` lines, check the bounded local-identity line with explicit provenance caveat, keep `:154` untouched. |
| **Proposed alternative B** | Hold the flip until Gate B resolves. |
| **Rejected: B** | G1.1.4 is a *reconciliation* item; its own text asks to verify current V1 behavior/ref/provenance, not to establish runtime. Holding it conflates reconciliation with acceptance and would leave the WBS lying about what has been verified. |
| **Rejected: flip now citing PR #193's unmerged head** | The PR is a draft from a writer whose head is mutable; the policy wants an immutable cited commit. Merging the report (or citing a durable branch commit) satisfies it; citing a draft head does not. |
| **Rejected: check `main:130` as one line** | The bundled wording mixes closable source/ref assertions with a `BLOCKED` runtime-provenance assertion; one checkbox cannot be honestly split. |
| **Required evidence** | Merged review + reconciliation SHAs; the split wording preserves `:154` verbatim and does not assert runtime behavior. |
| **Reconsideration trigger** | Any of D-1…D-4 resolves, which would allow the remaining lines to be checked in a later packet. |

## D-6 — What is the status of the V2 profile identity placeholders?

| Field | Content |
| --- | --- |
| **Existing authority** | `model_profile.py:5-7` "The V2 text IDs below are synthetic identity labels, not validated tokenizer specifications"; `:38-42` mapping; three closed profiles `:16-26`; profile closure is a frozen contract consumed by `SemanticSpace` validation (`model_space.py:298-334`). |
| **Status** | `READY` to document; `OWNER` to change |
| **Proposed alternative** | Document a "profile authenticity state" note in a *new* doc (not in the frozen profile module) recording which arms are authentic vs synthetic placeholders and what would be required to change any of them. |
| **Rejected: add an `authentic`/`provenance` field or change digests to make V2 look authentic** | Frozen-contract change; would invalidate `SemanticSpace` identities and the three-profile contract harness; outside source-only authority. |
| **Rejected: leave the placeholder values undocumented** | PR #193 §3 does label them "SYNTHETIC", but no standing doc states the consequence (all V2 identity statements are placeholder identities). |
| **Required evidence** | None for documentation. For a contract change: an owner-approved ADR/contract amendment plus a full identity re-derivation. |
| **Reconsideration trigger** | Owner authorizes an architecture change; authentic acquisition adopted. |

## D-7 — Retain or revise PR #193? (the disposition decision)

| Field | Content |
| --- | --- |
| **Existing authority** | The PR is a draft (no merge authority granted to it); WBS `main:24,:9` records "OPEN DRAFT / DO NOT MERGE". |
| **Status** | `READY` (docs-only decision) — recommendation below |
| **Proposed alternative A (recommended)** | **Retain as an open draft**, request S-1…S-8 from its exclusive writer; land this independent review as a separate docs-only PR; do not merge #193 until its own record is internally consistent. |
| **Proposed alternative B** | Merge #193 as-is and record corrections in a follow-up doc. |
| **Proposed alternative C** | Close #193 and carry its content into the reconciliation PR. |
| **Rejected: B** | The PR's own `INDEPENDENT_REVIEW.md:23` claims remediation that was not applied (5 residual range defects, 2 unlisted), and three substantive statements (S-1, S-2, S-3) misstate authority or leave a load-bearing contradiction open. Merging would make an overstating disposition record the canonical one. |
| **Rejected: C** | The PR's evidence is largely sound and load-bearing-§5-clean; closing it would discard attributable evidence and force re-derivation. Retaining it as a draft preserves the audit trail. |
| **Required evidence** | Author revision (or an explicit owner decision to accept the record as historical and not merge). |
| **Reconsideration trigger** | Author applies S-1…S-8 and a fresh citation audit is clean; or the owner rules the record historical-only. |

## D-8 — Does Gate B need to move for G1.1.4? (scope question)

| Field | Content |
| --- | --- |
| **Existing authority** | Gate B `NO_GO_BLOCKED` (`26_…:32,:40`; ADR-0002 `:531`; receipt `readiness_status: NO_GO_BLOCKED`). |
| **Status** | `OWNER` — but **not required for G1.1.4** |
| **Proposed alternative A** | Leave Gate B untouched; G1.1.4 reconciliation does not cross it. |
| **Proposed alternative B** | Re-open Gate B as part of accepting the migration plan — owner-only, and outside this review's scope. |
| **Rejected: treat G1.1.4 completion as a Gate-B prerequisite/waiver** | G1.1.4 is documentation reconciliation; Gate B governs the full Task-0/V2 bootstrap. Conflating them would either delay reconciliation or smuggle execution authority. |
| **Required evidence** | Owner-only decision record. |
| **Reconsideration trigger** | Owner directs Gate-B work; or an ADR amendment changes the Gate-B condition. |

## D-9 — How is the local V1 bundle's provenance classified? (`03_V1_BASELINE_SNAPSHOT.md:154`)

| Field | Content |
| --- | --- |
| **Existing authority** | Snapshot `:152` (historical pilot identity, "did not inspect or hash any local model asset"), `:154` exact completion-runtime applicability `BLOCKED`, `:156` heading, `:158` later receipts do not prove reconstruction. `gate2-reliability` lane `:76` records digest match `NOT_OBSERVED`. |
| **Status** | `READY` to record; `BLOCKED` to discharge |
| **Proposed alternative A (done in this review)** | Read-only re-hash of the already-present bundle with repository helpers; record `MEASURED (local asset)` per-file and aggregate identities; state explicitly that this is not a completion-runtime claim and does not lift `:154`. |
| **Proposed alternative B** | Leave the contradiction with `gate2-reliability:76` unreconciled. |
| **Rejected: B** | Two same-day documents would continue to assert incompatible states of the same load-bearing provenance claim on `main`. |
| **Rejected: rewrite `03_V1_BASELINE_SNAPSHOT.md:154` or the `gate2-reliability` lane memo** | The snapshot is append-only authority text; the lane memo is a historical run record. Both must stay as written; the reconciliation belongs in a new document. |
| **Rejected: treat the successful re-hash as authorization for authentic runtime** | Hashing is not acquisition or load; WBS D-2 ("licensed model assets/host") remains `PENDING`. |
| **Required evidence** | For discharge of `:154`: a permitted authentic completion-runtime operation with attributable receipts — not available today. |
| **Reconsideration trigger** | An authorized authentic V1 runtime re-execution produces receipts bound to the same space identity. |

## D-10 — May any V2 provenance claim be promoted to `MEASURED`?

| Field | Content |
| --- | --- |
| **Existing authority** | No authentic V2 identity exists: placeholder revision/weights, synthetic text contracts, no V2 bundle, zero `siglip2` in `src/`, no authentic loader. |
| **Status** | `BLOCKED` |
| **Proposed alternative** | None available that stays inside the prohibited envelope. |
| **Rejected: extrapolate V1 digests to a V2 claim** | Different model family, different revision, different tokenizer/preprocessing; nothing transfers. |
| **Rejected: infer identity from public Hugging Face configs** | Public documentation is not runtime validation and the repository's own AGENTS rule says so; no acquisition is authorized. |
| **Required evidence** | Authentic V2 checkpoint + permitted identity operation + Gate B/acceptance instrument. |
| **Reconsideration trigger** | D-1 resolution plus an authentic acquisition grant. |

## Summary

| Status | Rows |
| --- | --- |
| `READY` (docs-only, no authority conveyed) | D-5 (after report merge), D-6 (documentation only), D-7, D-9 (record only) |
| `GRANT_GATED` (only an exact owner grant missing) | D-3 (fake/synthetic form), D-4 (test-only half) |
| `BLOCKED` (governing decision/evidence missing) | D-1, D-2, D-3/D-4 (authentic forms), D-10 |
| `OWNER` (owner decision) | D-8, D-6 (any contract change) |

**The only work executable today is documentation-only reconciliation.** Nothing in this matrix opens authentic model, tokenizer or CLI work.
