> **READ-ONLY HISTORICAL DESIGN CANDIDATE — NOT ADOPTED / NOT AN EXECUTION GRANT.** Source: `codex/portfolio-wave-integration-design-20261026@83ed5503505fcb917516be9411d28a62442426db`, exact upstream Git blob `18ffdddba8e7e1e24ae45fb9f3de2734a73c725a`. Exported without replacing the separately frozen controller/Atlas state. Supplied evidence is read-only cross-branch analysis; no RED/GREEN test was run for this design, and a final holistic independent acceptance review is not established by this copy. B04/B05 source transplantation is not recommended absent an actual current-main behavior gap. All source changes require separate scope-specific authorization and TDD. Protected archive, actual model, provider, production and Gate promotions remain blocked.

# Five-Lane Integration Readiness Design Candidate v1

Run: `portfolio-wave-20261026`

Design base: controller branch `codex/portfolio-wave-20261026` at `32cb6c4495ddc2d71bd75c6ae0a291385f690f73`

Canonical main observed: `02b7bb3b80aff301b657733155780b934fa70fba`

Design branch: `codex/portfolio-wave-integration-design-20261026`
State: candidate; no source integration, tests, PR merges, or Gate acceptance are claimed.

## Executive disposition

Resolve the integration critical path by comparing candidate behavior with the current main implementation, not by transplanting historical branch trees. Current main already provides `index-local`, `query-local`, and `query-multi`, plus real-source authorization and source-snapshot controls. The B04/B05 candidates are not evidence that those operations are missing from main. Their code must not be merged wholesale: current-main and candidate merges conflict, and the candidate behavior is older in several load-bearing seams.

The B04 → B05 → C05 sequence remains a useful dependency order for any proved missing delta. It is not authority to re-integrate B04/B05 source. C05 must first consume a versioned contract bound to the actual current coordinator API. A02 and A04 remain separate disposition tracks.

## Immutable identities and lane receipts

All lane conclusions below are tied to the specified revisions. The five native Codex lane IDs are:

| Lane | Thread ID | Candidate / source identity | Worktree binding |
|---|---|---|---|
| A — B04 conflicts | `01a17703-ebb4-7ad1-8ac3-905210412113` | B04 `73959e08ce962d9d21d294b29a703afc69e54009`; main `02b7bb3b80aff301b657733155780b934fa70fba` | `/Users/yusuf/.codex/worktrees/258b/video-intelligence-pipeline`, clean detached at `32cb6c4495ddc2d71bd75c6ae0a291385f690f73`; final fetch matched `origin/main` and controller branch. Initial thread `01a176f0-f9cd-7361-ab33-7b52c8599ca6` is retained as history but its app cwd was the shared root, so the isolated recheck is the authoritative Lane A binding. |
| B — B05 stack | `01a176f1-7dd1-78e2-a678-707421358901` | B05 `2210b8de049dff989767b6375f8415184fdc1dd2`; B04 `73959e08ce962d9d21d294b29a703afc69e54009`; main `02b7bb3b80aff301b657733155780b934fa70fba` | `/Users/yusuf/.codex/worktrees/ac2d/video-intelligence-pipeline`, clean detached at `32cb6c4495ddc2d71bd75c6ae0a291385f690f73`. |
| C — A02/A03 lineage | `01a176f1-7dd1-78e2-a678-704366262e4d` | A02 `49b62f27fa70f499fac3cab3c3c9dded1054bd2a`; main `02b7bb3b80aff301b657733155780b934fa70fba` | `/Users/yusuf/.codex/worktrees/20ac/video-intelligence-pipeline`, clean detached at controller base before writing its isolated receipt. |
| D — A04 ownership | `01a176f1-7dc4-77b3-b39d-b397f869cd15` | H3-A04 `H3-A04-LEAF-CONTRACT-01`; controller base `32cb6c4495ddc2d71bd75c6ae0a291385f690f73` | `/Users/yusuf/.codex/worktrees/7265/video-intelligence-pipeline`, clean detached at controller base. |
| E — C05/WBS | `01a176f1-84d8-7a21-a497-4a1c877c96c6` | controller base `32cb6c4495ddc2d71bd75c6ae0a291385f690f73`; main `02b7bb3b80aff301b657733155780b934fa70fba` | `/Users/yusuf/.codex/worktrees/21ae/video-intelligence-pipeline`, clean detached at controller base. |

The initial canonical-main and controller refs were equal to the pinned revisions; final fetch again observed `main == origin/main == 02b7bb3…` and `codex/portfolio-wave-20261026 == origin/codex/portfolio-wave-20261026 == 32cb6c…`. A final GitHub metadata read found PR #214 open/draft/unmerged at controller head `32cb6c…`, #215 open/draft/unmerged at B05 `2210b8…`, and #216 open/draft/unmerged at B04 `73959e…`. The shared root checkout is on an unrelated branch with extensive pre-existing modifications and untracked files; it was not modified by this controller work.

## Lane A — B04 three-conflict semantic matrix

Merge base: `2aa473ce8b7fa73ff686bffa93faa3e8fcd7381b`. Each path has a literal content conflict in the exact main/B04 comparison.

**Authority ownership matters:** the indexer and storage-test paths are in H3-B01’s exclusive write domain, not H3-B04’s. H3-B04 Frozen Core v1.0.0 owns the adapter files/tests and explicitly prohibits canonical-main integration. H3-B01 Frozen Core v1.0.0 owns `indexer.py` and the persistent-index test tree. Thus the first two conflicts are inherited engine-contract state in B04’s dependency stack; B04 is not their implementation owner. H3-B04’s consumed contract pins indexer `b61db242…` and storage `c95c180d…`; current main has advanced blobs. Any new change to these engine-owned paths needs a separately scoped B01 successor/owner disposition.

| Path | Merge-base blob | Main blob | B04 blob | Existing behavior and disposition |
|---|---|---|---|---|
| `experiments/persistent_local_index/indexer.py` | `b61db24259cf53f76b687ea572c24bee0037295b` | `c2a9b0a0aa028e33ece1437c4880b0bfb9fb7f69` | `f5c936dc039890ad6411cde7218a82e0a2879dd7` | Main indexes a private source snapshot, checks locator metadata around capture, then binds locator fingerprint and digest before association/commit; row geometry derives from semantic-space dimension. B04 indexes the live locator, uses `(dev, ino, size, mtime_ns, ctime_ns)` around hashing/commit, and fixes width at 768. Preserve main snapshot lifecycle and dimension-derived contract. Reject replacing it with B04’s live-locator/fixed-width implementation. |
| `experiments/persistent_local_index/tests/test_storage.py` | `5538f5c061811b5c707b660efbfbe658852e21d9` | `14cb9182a7009efcf0768af1fb9083842f87b4b6` | `c15d54d605c9ad6bdcca29f8c34c230003378bba` | B04 adds a separate-process writer-lock exclusion case and SQLite/byte-file consistency case. Main has broader dimension and consistency coverage. Consider only genuinely additive tests after a scoped gap is proved; do not replace main tests. |
| `src/vip_fvs/retrieval_adapter.py` | `473948ce43ecc41f1b5e68a0208f58b217457fd0` | `0f0268d83da4ff6c06c45ad54d85070071d6e155` | `348bf9979e5c2e0a77e338e7cb5ff84910db2ad6` | Both sides consume the `SemanticIndexEngine` seam and B04 retains injection. Main adds query-modality validation and compatibility hooks around default engine delegation; B04 lacks those current guards/hooks. Preserve the seam, main fail-closed modality behavior, compatibility hooks, generation/space identity and provenance. `tests/vip_fvs/unit/test_query_modality.py` covers unsupported references failing before embed/query/index mutation, text envelopes, and engine injection. |

Candidate B04 commits associated with these behaviors include `4bbb267c654dbe3c251041da4b297d7ef1f48556`, `33a322aaa2f49ade39360146017cc5a4702a8421`, `bc1dbaf7902f162cc3a5f93e1805dfb980190a0b`, and `c99b29d60aad945593ac160991f6d9b250460dbb`. Relevant main query-envelope commits recorded by the lane are `5571133f5759c2f39ce5ddf6b2f8746019100f01` and `28e8da2eca3f94e913c88f8df3b4e3d868ec855a`.

The governing H3-B04 Frozen Core is `.orchestration/remaining-work/prompts/H3-B04/core.md` (blob bound by controller candidate); H3-B01 and H3-B03 Frozen Cores are under their matching prompt paths. The source-byte binding invariant also appears in `docs/architecture/LOCATOR_SOURCE_OBSERVATION_SEMANTICS_V1.md`: locator metadata is not content authority, and consumers must use the same verified snapshot bytes. The H3-B04 receipt/consumed-contract verification at `.orchestration/remaining-work/runs/H3-B04/contract-consumed-verification-20261026.json` records exact candidate tests and contract transition, but does not authorize canonical-main integration. Query modality behavior is enforced by `src/vip_fvs/query_modality.py` and `tests/vip_fvs/unit/test_query_modality.py`.

**Independent review disposition:** the B04/B05 adversarial reviewer found no required behavior shown missing from main. In particular, B04 endpoint `73959e08…` adds retrieval-adapter provenance assertions whose test blob matches main; B05 endpoint `2210b8…` updates a receipt only. The reviewer confirmed main has the index/query operations and current authorization checks. This is bounded evidence, not exhaustive proof of all contracts.

**RED/GREEN if authorized:** for B01, RED must expose a demonstrated gap in snapshot mutation behavior, dimension handling or storage invariants; GREEN preserves the current B01 main implementation and ports only any still-required assertion under B01 ownership. For B04, RED must expose a gap in seam delegation, modality fail-closed behavior, compatibility hooks, or preserved retrieval/provenance; GREEN keeps the seam while preserving main’s current modality and compatibility behavior. No such RED/GREEN run is claimed here.

**Rejected resolutions:** take either full B01 file from one tree; drop the B04 adapter seam; remove main’s modality guard/compatibility behavior without checking contract and tests; or use historical candidate test receipts as proof that a newly resolved tree passes.

## Lane B — B05 stacked-candidate matrix

B05 is a descendant of B04. A direct B05→main merge reports six literal conflicts; the correct staged comparison is B04→main first, then B05-only changes against the resolved tree. No resolved B04 tree was created, so the second-stage conflict count is intentionally **not asserted**.

H3-B05 Frozen Core v1.0.1 (`.orchestration/remaining-work/prompts/H3-B05/v1.0.1/core.md`) owns CLI, coordinator and product index/query tests. It requires separate single-source index/query operations, authorization before real mode, query-local without a source path, index-local without downstream editorial/render work, deterministic summaries and preservation of V1 command behavior. It explicitly prohibits canonical-main integration. Current main additionally follows `LOCATOR_SOURCE_OBSERVATION_SEMANTICS_V1` by requiring verified private snapshot bytes for real indexing. Preserve this stronger current behavior in any successor contract.

| Path | Main blob | B04 blob | B05 blob | Staged disposition |
|---|---|---|---|---|
| `experiments/persistent_local_index/indexer.py` | `c2a9b0a0aa028e33ece1437c4880b0bfb9fb7f69` | `f5c936dc039890ad6411cde7218a82e0a2879dd7` | same as B04 | Resolve only if a concrete B04 invariant is absent. Keep main snapshot and dimension behavior. |
| `experiments/persistent_local_index/tests/test_storage.py` | `14cb9182a7009efcf0768af1fb9083842f87b4b6` | `c15d54d605c9ad6bdcca29f8c34c230003378bba` | same as B04 | Preserve main tests; assess B04’s two additions as isolated coverage only after proving a gap. |
| `src/vip_fvs/cli.py` | `c1d0581734ba3bb58248739cd8b8a5524079b507` | `821bcd239baa60d5feae77bf55db2aa8489a07c3` | `ac9a0fecd8b1c9ac85001bfa0ef0c4eca1508fb3` | B04’s old CLI surface is behind main. Main already has index-local/query-local/query-multi. Never replace the newer CLI with B05 wholesale. |
| `src/vip_fvs/coordinator.py` | `1696b31afc58d83269389f025759b2ef7dba7670` | `a4ed02c92cb03aa4e56ab600e34f4f1cb4fc416e` | `e8c2144935770b642baca22f1ef9a8e688ceba2f` | Main contains the operation but with stronger source-snapshot lifecycle and provenance. This is a consumed-contract change for C05. |
| `src/vip_fvs/retrieval_adapter.py` | `0f0268d83da4ff6c06c45ad54d85070071d6e155` | `348bf9979e5c2e0a77e338e7cb5ff84910db2ad6` | same as B04 | Preserve main typed query behavior from Lane A. |
| `tests/vip_fvs/integration/test_product_index_query.py` | `2fa63118647fc733e191e3878f7bdc3c326e2376` | absent | `d3be19666773cfce910dc343f30fd4605bd48809` | Main already has this product test path with B05-like coverage and additional snapshot-lifecycle cases; compare test intent before any selective addition. |

B05’s `index-local`/`query-local` commands and its authorization loader were added in candidate commits `6cfde12c4…` and `150b3a91286cd59a9d50226f3d2975cc9a72ab48`. Main’s CLI gates the complete query envelope before runtime construction and routes real indexing through owner authorization and snapshot quotas. Preserve this ordering, explicit source scope, model-free test paths, provenance and default V1 behavior.

**RED/GREEN if authorized:** RED must show a specific product contract required by the governing B05 task and absent from current main. GREEN requires the product test to prove authorization rejects before runtime/model opening; one explicit source is scoped to index operation; query opens no source or index-write path; runtime/model identity and provenance are recorded; existing query modes and default `run` behavior stay intact. No source delta is justified until that gap is identified.

## Lane C — A02/A03 no-loss reconciliation

A02 candidate `49b62f27fa70f499fac3cab3c3c9dded1054bd2a` has tree `88d420d9948929252dec740a4f0eeeca07d39856` and is not an ancestor of current main. Its exact adoption receipt is `.orchestration/remaining-work/runs/H3-A02/authority-reconciliation.json`, blob `1367581f9651a704ca3120d4288f6ebca38c1ec2`; it binds this candidate, states `CURRENTLY_ADOPTED_UNDER_EXPLICIT_OWNER_AUTHORIZATION`, and explicitly records `behavioral_tests_rerun: false`. A03 current main is `02b7bb3b80aff301b657733155780b934fa70fba`, tree `a5f21ff40cd1e40e94a29be41a2f08a12ee82d08`. A03 receipt: `.orchestration/remaining-work/runs/H3-A03/current-main-verification-20261026.json`, blob `3a5a94b1e999f7d557f59fa82c99fd8dff60505b`, commit `439a35ef6402c3c7e7147df1a2d8bb2cbd98c227`. It records a fresh 151-pass projection-module run at the pinned main SHA and says A02 convergence is separate.

| A02-side path | A02 blob | Current-main blob | No-loss disposition |
|---|---|---|---|
| `.orchestration/remaining-work/runs/H3-A02/dispatch.json` | `d8f959fb313813297e85905259c09d2012bc92de` | `5a12803c3c606dd558f42447bde42d095e14ae3f` | Provenance retention only. |
| `.orchestration/remaining-work/runs/H3-A02/handoff.json` | `9f88d115f16fee6b8e6ec9db8a38dd3a8806cd59` | `48511d206b97232f5b0ec575ec03e33636807ac6` | Provenance retention only. |
| `src/gate0/feasibility/macos_stage_b_evidence_boundary.py` | `bbf0f5b95bf6c21bda7cbda6850c222b67d68f83` | `309fa7436d61ff3c48bbc532280ccf2577bb82ce` | Independent contract disposition required. |
| `src/gate0/feasibility/macos_stage_b_evidence_constants.py` | `26fa8c71ed754af0a946bc119b5a49a0009445bf` | `ae684e98223c5de3c13da3f8aa9d47659af546f7` | Independent contract disposition required. |
| `src/gate0/feasibility/macos_stage_b_evidence_projection.py` | `fb370349d2e1652adc1eb56ccd9f1dedbe41fbd0` | `a4c00ba984d0950a0686a6fbcc0bd8ef28598ce2` | Preserve main A03-verified blob; A02 blob provenance only. |
| `tests/gate0/unit/evidence_dag_fixtures.py` | `42f9d1ce2e5b29a7e0081acab4f24937a24c0638` | `dd5666c369acafdef9ffd18280e80be0bd88b4b5` | Preserve main A03-verified blob; A02 blob provenance only. |
| `tests/gate0/unit/evidence_dag_interface_manifest.py` | `d9faf16241ea92bb0c3d3e45d4c9700bba651845` | `00feb4740b6d21e49b4340bf4b4b3443a9e2020c` | Independent contract disposition required. |
| `tests/gate0/unit/test_evidence_boundary.py` | `35b7091f4771d725dfb5710d53c5600a757d5bc1` | `9113a6ee14cb7f2a8b3235da74f86dee71690649` | Independent contract disposition required. |
| `tests/gate0/unit/test_evidence_projection.py` | `6a8c001eda81cc7dd395fe1dbc0952f62b9b47cc` | `b6fd06d73d8ef9984d105402793598a7b160e052` | Preserve main A03-verified blob; A02 blob provenance only. |

Preserve A02 history and both run records. Do not transplant an A02 tree or alter A03 evidence. The isolated Lane C receipt contains this mapping and an explicit no-loss disposition.

## Lane D — A04 producer/leaf decision

`H3-A04-LEAF-CONTRACT-01` stays parked. `_run_codesign_entitlements(application)` currently yields `subprocess.CompletedProcess[bytes]`; `measure_and_handoff_n4a` hashes stdout and constructs `N4ABoundaryPrimitive`, and the existing test establishes that the constructed primitive is what the handoff receives. That does not prove the fixed leaf returns the primitive unchanged, nor provide the S1 digest/length at the leaf boundary.

No smaller interpretation was shown to satisfy all frozen wording without assigning producer ownership differently. The lane applied six refinement cycles: (1) restate invariant as one leaf call/one exact primitive/no second constructor; (2) compare current `_run_codesign_entitlements` process-output return to later boundary construction; (3) distinguish the existing aliasing test from proof that the leaf produced the primitive; (4) test whether the narrowest change can supply S1 digest/length without changing the leaf API; (5) reject a wrapper/second producer or silently retaining inline construction against the “sole producer” freeze; (6) leave the choice to a versioned contract owner disposition. The contract owner must select and version one of:

1. `_run_codesign_entitlements` is the primitive producer: define its exact signature and how S1 digest/length are supplied; or
2. the fixed measurement/boundary leaf constructs and returns the N4A primitive: distinguish that producer from the nested codesign observation call and clarify the phrase “existing fixed measurement leaf.”

Rejected alternatives: keep inline construction while claiming the nested `_run_codesign_entitlements` function produced the object (the test and current call graph do not support that claim); add a wrapper or second constructor (violates the sole-producer invariant); change the nested function to obtain S1 digest/length without contractually changing its inputs/return contract (widens responsibilities without authorization). Reconsider only after a versioned contract identifies producer, signature, inputs and owner, or explicitly selects the boundary-construction interpretation. No source repair or fabricated authorization.

## Lane E — C05 and WBS/Atlas

- C04 receipt path: `.orchestration/worker-receipts/C/C04-JOURNAL-EXACT-VERIFICATION/areaC-v3-20261006-0090.json`. The receipt’s candidate-ancestor claim is false against main. At `src/vip_fvs/real_source_service.py`, candidate blob `bfacd059456145b33a93825b724a877dda853ff1` differs from main `d308be5a1b300986f0c429a6a38b43c32ad0e777`; the other two checked C04 paths match. Current-main integration remains unconfirmed.
- C05 v1.0.1 core blob `cfca61b9d548fedb292fb69893291543a25938ea` (SHA-256 `f1bf779439bb640a2411e73b11bbd35958371504922b4089e68495e196e38843`) consumes coordinator blob `a4ed02c92cb03aa4e56ab600e34f4f1cb4fc416e`; current main is `1696b31afc58d83269389f025759b2ef7dba7670`. Refresh/version the consumed C05 contract before dispatch; this is a stale dependency, not approval to retrofit source.
- Atlas base states observed: C04 VERIFIED candidate `5d482a1016b97d663c57ad31d8bac21c19c8c799`; B05 VERIFIED candidate `2210b8de049dff989767b6375f8415184fdc1dd2`; C05 PLANNED; D02 PLANNED; D05 PLANNED; G01 PLANNED. Candidate verification, main integration, authentic runtime observation and Gate acceptance remain distinct.
- G1.1.2 was already checked; G1.2.4 remains unchecked. Do not change WBS checkboxes without integration evidence. B05’s local operations do not meet G1.2.4’s listed V2 runtime/1152-D evidence.

## Proposed bounded tasks and ownership

All tasks are proposals on the exact `main@02b7bb3…` base; no candidate PR branch is a write target. The source packets freeze exclusive role/path ownership, but no individual executor is named in those governing cores. The controller must bind the named native worker thread and exact source/base SHA at dispatch; do not infer a person or thread assignment from these role labels.

| Task | Branch | Exclusive writer/path set | Dependency / start condition |
|---|---|---|---|
| B04 adapter-surface reconciliation | `codex/h3-b04-current-main-reconcile-20261026` | B04 adapter owner: `src/vip_fvs/semantic_index.py`, `src/vip_fvs/local_semantic.py`, `src/vip_fvs/retrieval_adapter.py`, their H3-B04 unit tests, and one unique receipt path | Candidate semantic_index/local_semantic blobs already match main; reconcile the retrieval-adapter candidate against current typed-query behavior. Existing H3-B04 authority does not allow canonical-main integration, so any implementation needs a newly scoped task packet. |
| B01 engine-contract reconciliation | `codex/h3-b01-current-main-reconcile-20261026` | B01 engine owner: `experiments/persistent_local_index/indexer.py`, `experiments/persistent_local_index/tests/test_storage.py`, and one unique receipt path | The B04 three-way conflict surfaces are inherited B01-owned paths. Start only if review finds a material B01 contract gap missing from main. Existing H3-B01 authority also prohibits canonical-main integration. |
| B05 product-contract reconciliation | `codex/h3-b05-current-main-reconcile-20261026` | B05 product-surface owner: `src/vip_fvs/cli.py`, `src/vip_fvs/coordinator.py`, `tests/vip_fvs/integration/test_product_index_query.py`, plus one unique receipt path | Depends on B04 disposition; require a versioned contract specifying behavior absent from current main. |
| C05 contract refresh | `codex/h3-c05-coordinator-contract-20261026` | C05 contract owner: C05 core/spec/plan and its exclusive contract test paths; no overlap with B05 writer | Depends on B05 coordinator input reconciliation; update exact consumed blob/API before C05 dispatch. |
| A02 four-path disposition | `codex/h3-a02-contract-disposition-20261026` | A02 successor owner: the four A02 boundary/constants/manifest/boundary-test paths and unique receipt | Requires per-path comparison with governing contract; preserve A03 blobs. |
| A04 producer decision | `codex/h3-a04-leaf-contract-successor-20261026` | Contract owner controls versioned contract paths; a later implementation owner receives only the newly authorized exclusive implementation paths | No implementation until owner decision fixes producer, signature, authority and source scope. |

### Runnable acceptance hooks (only after the stated authority gate)

These are the frozen-core commands and assertions for a future authorized task. No tests were run for this design packet. A behavioral RED must fail for the intended assertion on the unmodified, authorized base; collection/import failures do not count as RED. GREEN is the same focused command passing after the smallest authorized change.

| Task | Required RED/GREEN assertions | Focused command |
|---|---|---|
| B01 engine-contract reconciliation | If a B01 owner first proves a missing mutation/lifecycle contract, assert that regression against the current snapshot/indexer behavior and preserve semantic-space-derived dimensions. Storage-only additions must prove a gap not already covered by current main. | `PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m pytest -q experiments/persistent_local_index/tests/test_model_space.py experiments/persistent_local_index/tests/test_storage.py experiments/persistent_local_index/tests/test_indexer.py experiments/persistent_local_index/tests/test_source_lifecycle.py` |
| B04 adapter-surface reconciliation | Assert injectable/default adapter delegation and no hidden model/network behavior; for a typed-query gap, unsupported references fail before embed/query/index mutation while text envelopes and compatibility hooks remain valid. | `PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/unit/test_retrieval_adapter.py tests/vip_fvs/unit/test_local_semantic.py tests/vip_fvs/unit/test_semantic_index.py tests/vip_fvs/unit/test_query_modality.py` |
| B05 product-contract reconciliation | Assert injected-engine index and query are independently callable; authorization rejects before runtime/model open; query-local needs no source and does no indexing/decode/embed; index-local does no refinement/render/QC; repeated queries preserve generation/space/provenance and existing default V1 behavior. | `PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/unit/test_coordinator.py tests/vip_fvs/integration/test_cli_acceptance.py tests/vip_fvs/integration/test_product_index_query.py` |
| C05 contract refresh / later implementation | First refresh the versioned contract to the selected current coordinator API. Then prove exact manifest revision+digest binding, refusal on unbound/mismatched hits, occurrence identity for duplicate digests, MATCHED/nonbinding temporal locator semantics, query-multi read-only behavior, deterministic manifest CLI, and query identity/index immutability. | `PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/integration/test_multi_source_retrieval.py` |
| A02 four-path disposition | No behavior RED/GREEN is valid until the owner decides the contract for the four divergent files. After that decision, compare the exact boundary/constants/manifest/test paths and add only a contract-derived regression; keep A03 verified projections/fixtures/tests unchanged. | Conditional: `PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m pytest -q tests/gate0/unit/test_evidence_boundary.py`; run only if the successor contract authorizes a behavior change. |
| A04 producer decision | Contract-only task has no behavioral test. After a versioned contract chooses the producer/signature/inputs and authorizes implementation, add a focused regression proving the exact fixed leaf returns the required N4A primitive unchanged with the specified S1 digest/length; retain existing boundary/handoff regressions. | Conditional on the successor contract identifying the exact test module and signature; no command is claimed runnable before then. |

For each future implementation packet, the dispatched native thread identity, pinned base SHA, exact write set, and test command/result must be recorded together. This document supplies task/path ownership only; it does not assign or launch implementation workers.

### Existing authority by proposed slice

| Slice | Governing instrument at the pinned base | What it authorizes / does not authorize | Disposition |
|---|---|---|---|
| B01 indexer/storage | H3-B01 Frozen Core v1.0.0 plus `LOCATOR_SOURCE_OBSERVATION_SEMANTICS_V1` | Assigns the engine/indexer/test paths to B01 and specifies snapshot/dimension/lifecycle behavior. It does not authorize transplanting the older B04 dependency tree or canonical-main integration. | No current-main source gap demonstrated; no implementation task is READY. Reopen only for a contract-derived B01 behavior gap. |
| B04 adapter | H3-B04 Frozen Core v1.0.0 | Defines the injectable adapter seam and focused tests. It explicitly excludes canonical-main integration. | Candidate-specific changes are not justified by current-main comparison; no integration source slice authorized by this evidence. |
| B05 product operations | H3-B05 Frozen Core v1.0.1 | Defines index-local/query-local behavior and focused tests against its consumed dependencies. It explicitly excludes canonical-main integration. | Main already has the operations plus newer authorization and snapshot behavior. No source transplant or compatibility retrofit is authorized by the current evidence. |
| C05 multi-source retrieval | H3-C05 Frozen Core v1.0.1 | Defines MATCHED, nonbinding, manifest-bound, read-only query behavior, but its consumed coordinator blob differs from main. | Packet is `DIRTY_BY_CONTRACT_DELTA`; refresh/version the dependency contract first. This core does not authorize rewriting the coordinator to match the stale input. |
| A02 divergent paths | Exact A02 authority-reconciliation receipt, blob `1367581f9651a704ca3120d4288f6ebca38c1ec2` | Records explicit owner authorization and candidate-bound adoption while stating behavioral tests were not rerun. It does not settle each of the four divergent source/test paths against A03 current-main evidence. | Preserve history and receipt; require per-path contract disposition before any import or source change. |
| A04 primitive producer | Parked `H3-A04-LEAF-CONTRACT-01` problem and frozen Task-6/core wording | Requires exact primitive return but leaves the producer/signature/input boundary ambiguous. | No implementation authority until a versioned contract-owner decision resolves the producer and its exact inputs/owner. |

Accordingly, no source implementation slice met the authority-and-gap gate in this wave. The authorized output is this design/disposition packet on the isolated execution branch; canonical-main integration, candidate merges, runtime work, and Gate promotion remain outside the authorized scope.

## Blocker and decision register

| ID | Status | Required resolution |
|---|---|---|
| `WAVE-B04-MAIN-EQUIVALENCE` | Reviewed; no missing behavior demonstrated | Keep main’s B01 engine files; candidate-specific B01 guard/test deltas require B01 owner review. Reconcile only an evidenced B04 adapter gap, with main query guards preserved. |
| `WAVE-B05-MAIN-EQUIVALENCE` | Reviewed; no missing behavior demonstrated | Current main has the operations and authorization boundary. Do not wholesale merge older CLI/coordinator. Reopen only if a governing contract identifies a behavior absent from main. |
| `WAVE-C05-CONSUMED-CONTRACT` | Blocked pending versioned contract refresh | Replace stale coordinator input `a4ed…` with the chosen main contract identity and reconcile APIs. |
| `WAVE-A02-FOUR-PATHS` | Open contract disposition | Decide each listed boundary/constants/interface-manifest/test path independently. |
| `H3-A04-LEAF-CONTRACT-01` | Parked | Contract owner selects producer and exact signature in a versioned instrument. |
| `WAVE-C04-ANCESTRY-CLAIM` | Reconciliation required | Correct ancestry statement and adjudicate the divergent `real_source_service.py` blob; do not infer runtime proof. |
| `WAVE-ATLAS-WBS` | No change justified yet | Update candidate/integration labels only after exact main comparison; keep G1.2.4 unchecked until its evidence is observed. |
| `WAVE-INDEPENDENT-REVIEWS` | Completed with bounded scope | Two isolated Luna Medium reviewers completed at the exact base. Their findings support no wholesale B04/B05 integration and preserve A02/A04/C04/C05 limitations; see the review record below. |
| `WAVE-REMOTE-DURABILITY` | Local design-branch commit only; remote push withheld | The required workspace verifier exited 1 on this branch: branch must be `main`, reference-pack source/map integrity failed, and `prototypes/google-video-analyzer/.env.local` was absent. The embedded secret checks passed (no tracked credential environment file; no high-confidence tracked-file matches). The final fetch also failed because SSH agent signing failed for both configured GitHub keys (`Permission denied (publickey)`); cached refs still matched the last pinned values, but no fresh remote sync is claimed. Do not push this candidate until verifier and transport blockers are resolved. |

## Independent adversarial review record

Two native reviewer threads were created with GPT-6 Luna, medium reasoning, each in a separate clean worktree at `32cb6c4495ddc2d71bd75c6ae0a291385f690f73` and each received the candidate document as an untrusted proposal.

1. **B04/B05 equivalence review:** thread `01a17700-1f1d-73e0-9b89-bf1b764dbff7`, worktree `/Users/yusuf/.codex/worktrees/f88a/video-intelligence-pipeline`. Verdict: no required B04/B05 behavior was shown missing from pinned main; no basis to reverse no-wholesale-merge. The reviewer verified B04 endpoint commit `73959e08…` adds assertions to `tests/vip_fvs/unit/test_retrieval_adapter.py`, whose blob matches main; B05 endpoint commit `2210b8…` updates a receipt only, while its historical source commits are represented by current main operations and authorization checks. The reviewer did not independently reproduce every conflict or audit the wider lane/WBS records.
2. **A02/A04/C04/C05 disposition review:** thread `01a17700-2667-71d1-8442-5246335623b0`, worktree `/Users/yusuf/.codex/worktrees/ef24/video-intelligence-pipeline`. Verdict: mostly supported with limits. It confirmed A02 and C04 are not ancestors of main, the A03 receipt records 151 tests and separate A02 convergence, the C04 source path differs, and C05 consumes the stale coordinator blob. It did not verify every A02 path hash or Atlas/WBS label. It cautioned that A04’s two contract-owner options are proposals, not necessarily exhaustive.

Both reviewers made no changes and ran no tests. These reviews are evidence-bound challenges, not certification or implementation approval.

The initial Lane A thread binding was corrected with native recheck thread `01a17703-ebb4-7ad1-8ac3-905210412113`, clean detached worktree `/Users/yusuf/.codex/worktrees/258b/video-intelligence-pipeline`. That recheck confirmed all three base/main/B04 blob triples in the matrix and the H3-B01 versus H3-B04 path ownership. Its added disposition is precise: retain main B01 indexer/storage files; if B04 source mutation guard or storage assertions remain required, have the B01 owner reconcile them against snapshot semantics; retain the B04 adapter seam while preserving main modality guards and compatibility hooks. The recheck ran no tests and made no changes.

## Verification limits

No tests were run in this controller lane. This document records source/blob/receipt comparisons and proposed RED/GREEN acceptance criteria. It does not claim that B04/B05 have been integrated as commits, that C04 is on main, that A02 converged, that C05 is ready, that authentic runtime behavior was observed, or that any Gate was accepted. PRs #214, #215 and #216 remain outside this document’s mutation scope.
