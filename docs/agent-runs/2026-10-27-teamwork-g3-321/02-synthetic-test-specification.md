# G3.2.1 Proposed Synthetic Acceptance Matrix

**Status:** `PROPOSED_NOT_ADOPTED — NOT IMPLEMENTED — NOT EXECUTED`
**Contract packet:** [`01-corpus-separation-contract-packet.md`](01-corpus-separation-contract-packet.md)
**Base:** `main@e98660b32078ac163b7b74655651bc55ad8315d3`

This amends the original 28-test proposal. It is a design acceptance matrix only. No RED/GREEN result is claimed. Later tests require the exact Owner contract and exclusive path grants. In total this revision specifies **36 proposed cases** across **11 proposed refusal codes**.

## Proposed refusal-code mapping

| Code | Required refusal condition | Cases |
|---|---|---|
| `CORPUS_SEPARATION_ATTESTATION_REQUIRED` | Real admission lacks either Gate-0 corpus set | 14, 15 |
| `CORPUS_SEPARATION_EVIDENCE_INCOMPLETE` | Membership/provenance chain is missing, untrusted, stale or inconsistent | 12, 13, 16, 17, 29–32 |
| `CORPUS_SEPARATION_CANDIDATE_IDENTITY_REQUIRED` | Real candidate lacks authorization-bound revision identity | 11 (missing/blank/unbound), 18 |
| `CORPUS_SEPARATION_RELATION_COVERAGE_UNVERIFIED` | Candidate or frozen graph is incomplete/untrusted | 19, 33, 35 |
| `CORPUS_SEPARATION_OUTPUT_PATH_INVALID` | Output would enter protected Gate-0 data/label roots | 25 |
| `CORPUS_SEPARATION_DECLARATION_INVALID` | Declaration has invalid role, corpus ID or exclusions; malformed candidate digest or wrong-typed revision is rejected before processing | 10, 11 (wrong type), 20 |
| `CORPUS_SEPARATION_LABEL_VERSION_UNBOUND` | Authoritative held-out label version is not bound | 21 |
| `CORPUS_SEPARATION_DIGEST_COLLISION` | Candidate digest intersects an authoritative Gate-0 set | 2, 3, 5 |
| `CORPUS_SEPARATION_GROUP_COLLISION` | Combined complete relation graph has a cross-set component | 6, 7, 34 |
| `CORPUS_SEPARATION_ATTESTATION_DIGEST_MISMATCH` | Recomputed attestation body digest differs | 36 |
| `CORPUS_SEPARATION_GOLD_PROVENANCE_FORBIDDEN` | Gate-0 consumer receives verified Gate-3 origin | 24 (only after separate A-9 grant) |

## Proposed cases

| # | Proposed synthetic case | Acceptance / refusal assertion |
|---:|---|---|
| 1 | Valid complete, synthetic exact-byte-disjoint fixture | Deterministic projection reports only the checks actually performed; cannot label it a real pilot. |
| 2 | Candidate digest exactly equals Gate-0 evaluation digest | `CORPUS_SEPARATION_DIGEST_COLLISION`. |
| 3 | Candidate digest equals Gate-0 development digest | `CORPUS_SEPARATION_DIGEST_COLLISION`. |
| 4 | Candidate locator text matches but digest/revision do not | Locator alone causes no match or identity claim. |
| 5 | Exact digest collision after authoritative membership expansion | `CORPUS_SEPARATION_DIGEST_COLLISION`. |
| 6 | Direct candidate-to-Gate-0 relation | `CORPUS_SEPARATION_GROUP_COLLISION`. |
| 7 | Cross-corpus transitive path through intermediate relation node | `CORPUS_SEPARATION_GROUP_COLLISION`; no unknown-node exception. |
| 8 | Cyclic but fully covered graph with no shared component | Stable finite result; cycle does not bypass coverage validation. |
| 9 | Duplicate/reordered relation rows | Canonical projection and component result remain stable. |
| 10 | Candidate digest malformed | `CORPUS_SEPARATION_DECLARATION_INVALID` before content processing. |
| 11 | Revision ID blank/missing/unbound or wrong-typed | Missing, blank or unbound identity yields `CORPUS_SEPARATION_CANDIDATE_IDENTITY_REQUIRED`; wrong type yields `CORPUS_SEPARATION_DECLARATION_INVALID`. |
| 12 | Gate-0 set has malformed digest or duplicate conflicting revision binding | `CORPUS_SEPARATION_EVIDENCE_INCOMPLETE`. |
| 13 | Empty evaluation or development set | `CORPUS_SEPARATION_EVIDENCE_INCOMPLETE`. |
| 14 | Real path has no Gate-0 evaluation set | `CORPUS_SEPARATION_ATTESTATION_REQUIRED`. |
| 15 | Real path has eval but no dev set (or vice versa) | `CORPUS_SEPARATION_ATTESTATION_REQUIRED`. |
| 16 | Manifest self-hash is well-shaped but does not recompute from canonical bytes | `CORPUS_SEPARATION_EVIDENCE_INCOMPLETE`. |
| 17 | Manifest hash recomputes but exact expected split membership/count is missing or inconsistent | `CORPUS_SEPARATION_EVIDENCE_INCOMPLETE`. |
| 18 | Real candidate revision identity absent | `CORPUS_SEPARATION_CANDIDATE_IDENTITY_REQUIRED`; zero snapshot/model/FFmpeg calls. |
| 19 | Real candidate relation coverage is absent, unbound, stale or untrusted | `CORPUS_SEPARATION_RELATION_COVERAGE_UNVERIFIED`. |
| 20 | Invalid corpus role, blank ID, missing eval/dev exclusions or malformed declaration | `CORPUS_SEPARATION_DECLARATION_INVALID`. |
| 21 | Held-out label-version digest omitted or does not resolve to the bound version artifact | `CORPUS_SEPARATION_LABEL_VERSION_UNBOUND`. |
| 22 | Same fixed inputs and pinned `checked_at`, different mapping key order | Byte-identical canonical output and digest. |
| 23 | Same semantic input at different `checked_at` values | Same deterministic-input projection; full bytes and artifact digest differ. |
| 24 | Structurally valid Gate-3-origin judgment passed to actual Gate-0 gold consumer | `CORPUS_SEPARATION_GOLD_PROVENANCE_FORBIDDEN`; schema mismatch alone is not a pass. **Not executable without separate A-9 grant.** |
| 25 | Output path is inside or aliases Gate-0 data/label root | `CORPUS_SEPARATION_OUTPUT_PATH_INVALID`. |
| 26 | Metadata refusal occurs before candidate content read, snapshot, model, FFmpeg, index, report/attestation or output write on every granted route | All spy counters remain zero on refusal; path metadata probes such as `is_file()` are not described as content reads. |
| 27 | CLI index/prepare/run; direct coordinator and `prepare_real_source`; direct multi-source index/reconcile/recovery; downstream `preview-real` | Refusal precedes each route's first content read or side effect. A runtime or snapshot already constructed by an external caller is outside the callee's pre-construction guarantee; preview requires a checked preparation capability or a separately approved typed reference. |
| 28 | Metadata check passes but candidate bytes change before capture/index/preview | Capture, multi-source digest check, or preview's bound-source check refuses before snapshot acceptance, index mutation or render; no stale pass-shaped receipt. |
| 29 | Eval and dev manifests each exactly match the same frozen run's split allocation | Complete fixture passes membership validation. |
| 30 | Inventory reference absent, wrong run, wrong role or wrong digest | `CORPUS_SEPARATION_EVIDENCE_INCOMPLETE`. |
| 31 | Split allocation omits an inventory revision or assigns one revision to both sets | `CORPUS_SEPARATION_EVIDENCE_INCOMPLETE`. |
| 32 | Self-digested source artifacts lack the required trusted Owner/rights provenance anchor | `CORPUS_SEPARATION_EVIDENCE_INCOMPLETE`; self-digest does not authenticate issuer. |
| 33 | Relation artifact omits revision coverage or includes an unknown/untrusted edge source | `CORPUS_SEPARATION_RELATION_COVERAGE_UNVERIFIED`. |
| 34 | A relation component crosses eval/dev or candidate/Gate-0 boundaries | `CORPUS_SEPARATION_GROUP_COLLISION`. |
| 35 | A later relation invalidates frozen split coverage | `CORPUS_SEPARATION_RELATION_COVERAGE_UNVERIFIED`; no stale split reuse. |
| 36 | Attestation tampered while self-digest remains unchanged | `CORPUS_SEPARATION_ATTESTATION_DIGEST_MISMATCH`; authentic issuer still requires separate trusted-anchor validation. |

## TDD and path conditions for a future Goal

These cases are not permission to implement. After exact Owner adoption, a later Goal must first obtain an executable plan and explicit exclusive path grants. Cases 1–23, 25–28, and 29–36 belong to the granted pure module/tests and explicitly granted coordinator/CLI/direct-service/multi-source/preview/report/auth paths. Case 24 additionally requires the independent A-9 Gate-0 decision and exact grants for `src/gate0/labels.py`, `src/gate0/execution.py`, `src/gate0/evaluation.py`, relevant named tests, and any affected schema/fixture. Hook tests must cover every route named in case 27 before capture/processing/writes to the extent each boundary controls them; a prebuilt runtime or caller-created snapshot cannot support a pre-construction/pre-capture claim. Any test that cannot be run under granted scope remains `NOT_RUN`, not passed.
