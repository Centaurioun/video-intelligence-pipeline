# Task 4/5 native source-entry governance: delta matrix

**Candidate state:** `PROPOSED_NOT_ADOPTED — NOT_AUTHORIZED_FOR_EXECUTION`.
**Source snapshot:** frozen V2 integration `1b55bea06dd580896cab3557ee3eaf47bec959b7`; approved Atlas v0.4 `8b015cd7d9f958e57b6876a27c711cde6c20eb5e`.

| Contract surface | Existing rule / preserved evidence | Proposed additive clarification | Scope effect |
|---|---|---|---|
| ADR-0002 | Gate A remains Task 1 only; Gate B/full Task 0 remains `NO_GO_BLOCKED`; T4-SYN/T5-SYN is a separately proposed synthetic route. | Add distinct native Base Task 4 and checked CLI Task 5 conditional entry with exact separate grants and adoption prerequisites; require Task 1 `ModelProfile` interface acceptance before Task 4 and a Task 4 interface freeze before Task 5 BUILD. | No predicate, historical status, receipt or gate promotion. |
| Migration plan | Tasks 2–5 ordinary route remains behind Gate B; prior T4-SYN/T5-SYN are fake/mock slices with their own paths and conditions. | Name the two native task leases, exclusive paths, Task 4 dependency on the accepted Task 1 `ModelProfile` interface, Task 5 dependency on accepted Task 2/3 fingerprints and either a Task 4 accepted interface whose receipt binds its exact source SHA and whose fingerprint binds Task 5's exact base, or an independently reviewed frozen Task 4 interface bound to both exact bases before overlapping BUILD (retaining Task 1 binding), and fake-injected claim limits. | Missing/stale/mismatched interface acceptance or freeze blocks launch; changed interfaces stale descendants; no dispatch or reclassification of prior synthetic work. |
| 00 / 01 entry and activation | Preparation stays dormant unless its existing activation conditions apply. | Clarify the new proposal is not active; **a per-task exact grant is always required**, and the alternate entry condition is either accepted applicable Gate B or independent review plus owner/canonical adoption of this exact source-only exception. | Gate B can replace the exception-adoption condition only; it never replaces the exact task grant. No change to other dormant work. |
| 19 refresh protocol | Thirteen numbered steps and full-migration disposition remain unchanged. | Place the proposed exception outside the sequence and preserve blocked receipt/matrix. | No step edits or new evidence. |
| 24 / 25 launch and orchestration | Existing future packets retain Gate B stop and old synthetic controls. | Require Task 4 accepted Task 1 fingerprint (or receipt-bound accepted snapshot), Task 5 accepted Task 2/3 fingerprints (or exact accepted snapshot evidence), plus either accepted Task 4 interface whose acceptance receipt binds its exact source SHA and whose fingerprint binds Task 5's exact base, or independently reviewed frozen Task 4 interface for overlapping BUILD bound to both exact bases; final Task 5 VERIFY requires accepted Task 4 SHA retaining Task 1 binding. Each task has a separate grant. | Missing/stale/mismatched interfaces stop launch; changed interfaces stale descendants; no implicit worker or test grant. |
| 26 checklist | Existing readiness predicates and old synthetic proposal retain meaning. | Explicitly state the native proposal changes no predicate, H, receipt, or readiness state. | No checklist boxes/status changes. |

## Exact future leases (proposal only)

- Task 4: `experiments/persistent_local_index/siglip2_native.py`; `experiments/persistent_local_index/tests/test_siglip2_native.py`.
- Task 5: `experiments/persistent_local_index/embedding.py`; `src/vip_fvs/cli.py`; new `tests/vip_fvs/integration/test_native_base_cli_contract.py`.
- Frozen source readback: the two Task 4 paths and Task 5 `embedding.py`/`cli.py` exist at the stated integration ref; the named Task 5 contract-test path is absent there. No source was modified or executed.
- No other test paths are implied. Excluded ownership: `model_profile.py`, V1 `local_model.py`, the other task's exclusive paths, and canonical main.

## Proposed claim ceiling

Permitted only if later granted: fake-injected, model-free implementation and tests for a local-only Task 4 loader entry/guarded adapter and Task 5 checked dispatch/source authorization order, existing V1 no-flag preservation, and distinct V1 768-D vs V2 Base 768-D `SemanticSpace` and generation identity. This cannot evidence authentic tokenizer, processor/preprocessing, attention-mask/pooling, MPS/device behavior, retrieval quality, or any model/runtime/media readiness.
