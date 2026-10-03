# Persistent Indexer Ordered Transition Ledger v1

**Status:** OWNER-APPROVED DESIGN; implementation not authorized by this document.
**Approval:** owner-approved on 2026-10-03.
**Scope:** authenticate the ordered same-ID evolution of `persistent_index_indexer` from V1 to V2 to V3 while preserving immutable producer launch evidence.
**Planning base:** `0f5b2c22965870578a4f57bd5fdcf84569c07a89` (`origin/main` at task start).

## Problem

The Remaining Work Atlas has one current-value registry entry per contract ID. Its existing same-ID producer exception validates an output against the registry's current candidate-pinned source blob. That is sufficient for a single transition such as H3-B04, but it cannot authenticate an ordered history after the pointer moves through more than one same-ID generation. `persistent_index_indexer` has two real producer generations: H3-B01 produced V2 from the V1 baseline, then H3-B02 produced V3 while its immutable historical launch record continued to consume V1. A registry overwrite to V3 alone loses the proof that V2 was an intermediate generation and cannot validate both historical producers without rewriting one of their records.

## Authority and scope

This specification records the already approved design. It does not grant implementation, Atlas dispatch, Atlas state mutation, C03 Frozen Core mutation, canonical-main integration, Gate promotion, or product execution authority. The implementation is limited to one append-only ordered transition ledger for `persistent_index_indexer`, extension of the current verifier/preflight behavior, the required evidence reconciliation, and preparation of a separately versioned C03 successor Frozen Core after the ledger and registry reconcile. All shared Atlas/registry writes are controller-serialized. Historical launch records, Frozen Cores, manifests, receipts, and consumed fingerprints remain byte-for-byte unchanged.

The single contract ID remains `persistent_index_indexer`; version-specific IDs are prohibited.

## Verified repository inputs

The following were checked against Git objects and repository files from the task's freshly fetched `origin/main` base. `VERIFIED` describes the recorded fact, not approval to mutate that surface.

| Input | Verified fact | Evidence |
|---|---|---|
| Canonical base | `origin/main` was `0f5b2c22965870578a4f57bd5fdcf84569c07a89`. | Fresh `git fetch --prune origin`; `git rev-parse refs/remotes/origin/main`. |
| V1 baseline | V1 is blob `b61db24259cf53f76b687ea572c24bee0037295b`; at the base commit it is `experiments/persistent_local_index/indexer.py`. The current registry has ID `persistent_index_indexer`, kind `GIT_BLOB`, fingerprint V1, and a mutable `@main` source ref. | `git rev-parse 0f5b2c2:experiments/persistent_local_index/indexer.py`; `.orchestration/remaining-work/atlas/contract-registry.json`. |
| H3-B01 / V2 | Producer candidate commit `4bbb267c654dbe3c251041da4b297d7ef1f48556`, tree `ad288a556200e2f0aac31cca9c2b1987db079aad`; candidate blob at `experiments/persistent_local_index/indexer.py` is V2 `f5c936dc039890ad6411cde7218a82e0a2879dd7`. Its frozen core records V1 as the consumed indexer fingerprint. | `git show --no-patch`; `git rev-parse <candidate>:<path>`; `.orchestration/remaining-work/atlas/atlas.json`; `.orchestration/remaining-work/prompts/H3-B01/core.json`. |
| B01 launch-base evidence | The immutable B01 overlay at task-base commit pins base `dbc9fd46c7a9711bbfbdf054f1ecffc990ed2ba7`; that base's indexer blob is V1 and it is an ancestor of the B01 candidate. | `.orchestration/remaining-work/prompts/H3-B01/overlay.json` at task base; `git rev-parse <base>:experiments/persistent_local_index/indexer.py`; `git merge-base --is-ancestor <base> <B01 candidate>`. |
| H3-B02 / V3 | Producer candidate commit `f7f415648e4e7521502efe8da7fd0f352d8fc7bc`, tree `bf65b439798ab9484b77135406fdbf36256f98aa`; candidate blob at the same path is V3 `8400a3fb52945a539995b041f72f1c1370f64d40`. Its frozen core records V1, not V2, as the consumed indexer fingerprint. | `git show --no-patch`; `git rev-parse <candidate>:<path>`; `.orchestration/remaining-work/atlas/atlas.json`; `.orchestration/remaining-work/prompts/H3-B02/core.json`. |
| B01-to-B02 ancestry | B01 candidate commit is an ancestor of B02 candidate commit. | `git merge-base --is-ancestor 4bbb267c654dbe3c251041da4b297d7ef1f48556 f7f415648e4e7521502efe8da7fd0f352d8fc7bc` returned success. |
| B02 exact dependency evidence | The H3-B02 launch overlay pins `dependency_heads.H3-B01` to B01 candidate `4bbb267c654dbe3c251041da4b297d7ef1f48556`; its base is `d52009c312f1f57a7701d22758cc6e6c8f4aeb3a`, where the indexer blob is V1, and that base is an ancestor of B02 candidate. Overlay bytes are reachable at task-base commit `0f5b2c2` with Git blob `50c754c3be5b09a5b71fdcf9d2748563f3922240`. | `.orchestration/remaining-work/prompts/H3-B02/overlay.json` at task base; `git rev-parse <base>:<path>`; `git merge-base --is-ancestor <base> <B02 candidate>`. The candidate commit itself does not contain this overlay path. |
| Current B04 same-ID machinery | `scripts/remaining_work_contracts.py` has `authorized_self_transition`, `_candidate_blob`, and `produced_blob_mismatches`. Existing H3-B04 reconciliation preserves its historical consumed snapshot and pins produced blobs to the exact candidate commit. The machinery authorizes only the current registry output. | `scripts/remaining_work_contracts.py`; `.orchestration/remaining-work/runs/H3-B04/contract-transition-reconciliation.json`; H3-B04 tests in `tests/scripts/test_verify_remaining_work_atlas.py`. |
| Current verifier/preflight behavior | Atlas verification compares non-dirty consumers to the current registry and applies the B04 same-ID exception. Packet preflight performs the same contract check and returns `DIRTY_BY_CONTRACT_DELTA` on mismatch. | `scripts/verify-remaining-work-atlas.py`; `scripts/preflight-remaining-work-launch.py`; focused existing suite: `83 passed` in `tests/scripts/test_verify_remaining_work_atlas.py` and `tests/scripts/test_preflight_remaining_work_launch.py`, run with the known project `.venv-gate0` environment and `PYTHONPATH=src:scripts:.`. |
| Current C03 binding | H3-C03 v1.0.0 remains `PLANNED` and consumes V1 for `persistent_index_indexer`. Its existing core and JSON metadata are historical inputs and must remain unchanged. | `.orchestration/remaining-work/atlas/atlas.json`; `.orchestration/remaining-work/prompts/H3-C03/core.md`; `.orchestration/remaining-work/prompts/H3-C03/core.json`. |

## Approved model

### Registry and ledger responsibilities

The contract registry remains a current-value pointer keyed by contract ID. The ordered ledger is the authenticated historical source for multi-generation same-ID transitions. For the approved reconciliation, the ledger starts with V1 and contains exactly two ordered edges, V1 → V2 and V2 → V3. The final registry fingerprint and immutable source must point to V3 and its exact B02 candidate blob only after the complete ledger verifies.

The ledger is append-only. Existing records are never edited in place to describe a later generation. Any new generation is a new edge whose predecessor is exactly the previous edge's result. The bootstrap ledger records sequence 1, the fixed genesis anchor, and no previous ledger commit. Every later ledger snapshot increments its sequence, names the immutable commit containing the previous ledger snapshot, stores that snapshot's digest, and preserves every prior edge as a byte-semantically identical prefix. The verifier resolves the previous ledger at that commit and verifies its digest and edge prefix. One contract ID may have only one authenticated linear history. Duplicate edges, duplicate generation ordinals, forks, competing successors, and ambiguous producer identities fail closed.

### Initial baseline

The first ledger entry is an authenticated baseline, not a producer transition. For this approved bootstrap, it must bind to fixed immutable evidence anchor commit `0f5b2c22965870578a4f57bd5fdcf84569c07a89` and tree `6f90ab49e1ecea10b2f416e047891f594e17f447`. The verifier checks the exact Git blobs at that anchor for the Atlas, registry provenance, B01/B02 Frozen Core metadata, and B01/B02 launch overlays used by the ledger. This fixed genesis anchor prevents a coordinated edit of the current ledger, registry, and Atlas from substituting a different producer history.

It binds:

Verified anchor-path blobs are: `.orchestration/remaining-work/atlas/atlas.json` `61c6dac477427cc44ab9b782bc06c517daa67b69`; `.orchestration/remaining-work/atlas/contract-registry.json` `ec94c2ac5e2a13fe09acad0ee8a2759ab59ac8a8`; B01 core JSON/Markdown `89d09cf417ef54084a831c23dc2ccdc5466aad10` / `012ad8b34240198131ea1174952d30f9b212d1ba`; B01 overlay `6d983af355dc72b6b41a3adeaa7fc384c7b483a2`; B02 core JSON/Markdown `4ac7e07bf9585dbb6a137502a237c867567c2762` / `8dbb3b192db40310e86ef67b96dca2facefb5c78`; and B02 overlay `50c754c3be5b09a5b71fdcf9d2748563f3922240`.

- contract ID `persistent_index_indexer`;
- fingerprint V1;
- kind `GIT_BLOB`;
- source path `experiments/persistent_local_index/indexer.py`;
- an immutable Git commit and its tree at which that path resolves to the V1 blob.

The mutable registry source `@main` is not sufficient historical proof. At the fixed anchor, `experiments/persistent_local_index/indexer.py` resolves to V1.

### Transition edges

Each edge contains, at minimum:

- stable edge ID, contract ID, and monotonically increasing ordinal;
- exact predecessor and resulting Git-blob fingerprints;
- exact producer task ID;
- immutable candidate commit SHA and candidate tree SHA;
- safe repository-relative source path and candidate blob SHA;
- exact source evidence showing that `<candidate commit>:<source path>` equals the result fingerprint;
- for every noninitial edge, the predecessor producer task/commit/tree and the dependency evidence that connects this producer to that predecessor;
- the verification provenance/ref used to accept the candidate.

An edge's `predecessor_fingerprint` describes the prior contract generation in the authenticated lineage. It does not rewrite or reinterpret what the producer's historical launcher recorded in `consumed_contracts`. In particular, H3-B02's transition predecessor is V2 because B01 produced V2 and B02 has exact dependency/ancestry evidence for B01; B02's frozen core and candidate consumed snapshot remain V1.

Candidate commits are immutable full Git commit object IDs. Branch names, tags, `HEAD`, or other mutable refs alone are never producer identity or proof. Source paths must be repository-relative, normalized, and free of absolute paths or parent traversal. The result fingerprint must equal the candidate-pinned source blob.

### Dependency lineage

For V2 → V3, validate all of the following together:

1. The V2 edge identifies H3-B01, its exact candidate commit/tree, and its source blob.
2. The V3 edge identifies H3-B02, its exact candidate commit/tree, and its source blob.
3. B01 candidate commit is an ancestor of B02 candidate commit.
4. The immutable H3-B02 launch overlay evidence records `dependency_heads.H3-B01` equal to the exact B01 commit and is itself pinned by immutable Git object identity.
5. The V3 edge explicitly names the V2 fingerprint and B01 producer identity as its predecessor.

Git ancestry alone, `produced_contracts` alone, or dependency metadata alone is insufficient. No step changes the historical H3-B02 V1 consumed fingerprint.

### Historical consumption and currentness

Authenticated historical producers remain valid historical predecessors after registry advancement. H3-B01's launch remains V1-consumed and valid for the V1 → V2 edge. H3-B02's launch remains V1-consumed and valid for the V2 → V3 edge. The verifier must authenticate those historical facts from the ledger plus exact producer evidence; it must not rewrite the producer records or treat current pointer mismatch as grounds to erase history.

The registry's current fingerprint must equal the authenticated ledger tip, and its provenance must identify that tip's exact producer candidate source blob. A missing edge, invalid chain, or registry/tip mismatch fails closed. Downstream consumers that still bind V1 or V2 are stale against current V3 and must be marked/reported dirty according to existing Atlas semantics. Historical producer nodes are handled through ledger authorization; ordinary downstream consumers are not exempt. H3-C03 is currently the only downstream Atlas node consuming this contract; its v1.0.0 core remains historical evidence while it is dirty, and its successor core is prepared only after reconciliation.

### Serialization and digest

Ledger serialization is deterministic UTF-8 JSON using the repository's canonical JSON behavior: sorted object keys, compact separators, non-finite numbers rejected, and no locale- or platform-dependent formatting. Arrays whose order carries meaning—especially edges—retain explicit ordinal order; maps and unordered identifier sets are normalized deterministically. A ledger digest is SHA-256 over canonical bytes of the digest-excluded ledger payload. Stored JSON uses UTF-8 and one terminal LF. Later sequence snapshots must verify their exact prior committed snapshot and append-only edge prefix. The implementation plan pins the exact byte preimage and golden digest tests before code is written.

### Verifier and launch preflight

The Atlas verifier extends the existing same-ID producer transition machinery. It validates the ledger schema, baseline, every edge's continuity and immutable provenance, producer evidence, noninitial dependency evidence, uniqueness/linearity, digest, and exact registry-tip correspondence. Existing single-transition B04 behavior and all unrelated contracts without an ordered multi-producer ledger continue under current rules.

Launch preflight applies the same authenticated ledger interpretation. A current launchable consumer must consume the registry tip or have an explicit, separately recorded reconciliation reflected in its current versioned Frozen Core/overlay. A historical producer may validate against its recorded predecessor only when its exact candidate is authenticated by the ledger. A forged or edited ledger and registry pair cannot authorize a transition without immutable Git commit/tree/blob, producer, and dependency proof.

### Registry and C03 sequencing

The controller validates the full ledger package against an expected V3 registry tip before changing shared state. Ledger evidence, registry provenance/current pointer, and any required Atlas transition annotations are written by one serialized controller owner and committed as one reviewed Git snapshot. The final registry entry is:

```json
{
  "id": "persistent_index_indexer",
  "kind": "GIT_BLOB",
  "fingerprint": "8400a3fb52945a539995b041f72f1c1370f64d40",
  "source": "experiments/persistent_local_index/indexer.py@f7f415648e4e7521502efe8da7fd0f352d8fc7bc"
}
```

Only after the verifier accepts the committed V1 → V2 → V3 ledger and registry tip may the controller prepare a new, versioned H3-C03 Frozen Core whose consumed indexer fingerprint is V3. C03 v1.0.0 and its historical launch binding stay unchanged. This design does not implement C03 product behavior or dispatch C03.

## Failure behavior

All malformed, unrecognized, discontinuous, duplicate, ambiguous, forged, or unverifiable states fail closed. The verifier and preflight emit stable reason codes that identify the failing invariant without silently modifying inputs. Missing required Git objects, missing intermediate transitions, blob mismatch, wrong commit/tree, wrong source path, mutable-ref-only identity, non-ancestor lineage, dependency-pin mismatch, ledger digest mismatch, registry not at chain tip, and competing successors all block authentication. Existing history remains available for diagnosis and is not rewritten as recovery.

## Migration and backward compatibility

The ordered-ledger mechanism is opt-in by contract ID and required only where a contract ID has an ordered multi-producer history. Existing contracts with no such ledger continue to use current registry and B04 self-transition rules. The new ledger schema does not force unrelated registry entries to migrate. A ledger cannot downgrade, omit a previously recorded edge, or reinterpret an existing contract as a new ID to bypass stale-consumer behavior.

## Rejected alternatives

- **Registry overwrite only:** rejected because it cannot authenticate the intermediate V2 generation or retain two producer transitions.
- **Rewrite H3-B02 consumed fingerprint to V2:** rejected because it falsifies immutable historical launch evidence; B02 remains V1-consumed.
- **`produced_contracts` plus Git ancestry without an explicit predecessor edge:** rejected because ancestry does not bind a contract fingerprint transition and does not by itself establish the intended lineage.
- **One contract ID per version:** rejected because the approved identity is one stable `persistent_index_indexer` ID with ordered generations and a current-value pointer.

## Non-goals

- Redesigning the contract registry beyond representing the final pointer and provenance needed for this contract.
- Rewriting historical launch records, candidate metadata, receipts, manifests, cores, consumed fingerprints, or producer commits.
- Changing any Atlas task state or dispatching any task as part of design/plan work.
- Changing C03 Frozen Core before ledger/registry reconciliation, or implementing C03 behavior.
- Product/controller code changes in the current planning task.
- Unrelated contract migrations, protected archive execution, provider/cloud calls, model downloads, Gate promotion, production use, or canonical-main merging.

## Reconsideration triggers

Return to the owner rather than weakening the approved model if immutable evidence cannot bind the baseline or either candidate source blob; if B01 ancestry or the pinned B02 dependency evidence fails; if the current Atlas schema cannot represent the necessary evidence without changing historical facts; if a same-ID third-party producer creates a competing successor; if existing verifier semantics would require rewriting historical consumption; or if correct serialization cannot be made deterministic with repository-supported primitives. Implementation placement among a dedicated artifact/schema, an orchestration-state extension, or another existing closed representation remains open for the plan to settle with the smallest compatible surface; these placement choices may not change the approved semantics.
