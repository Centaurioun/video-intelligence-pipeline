# Owner Implementation Authorization: Persistent Indexer Ledger v1

**Run:** `run-20261004-persistent-indexer-ledger-v1-implementation-authorization`
**Decision:** `IMPLEMENTATION_AUTHORIZED = YES`
**Authority type:** durable owner authorization evidence
**Authorization date:** 2026-10-04
**Authorized implementation base:** `0f5b2c22965870578a4f57bd5fdcf84569c07a89`
**Approved planning branch/head:** `planning/persistent-indexer-ordered-transition-ledger-v1-20261003` / `d0693c8906b28213e9adff6028dc3ec59791df28`

## Owner ruling

The owner explicitly authorizes implementation of the approved Persistent Indexer Ordered Transition Ledger v1 plan, bound below. This record makes that implementation authority durable. It does not authorize canonical-main integration.

## Exact approved design and plan bindings

| Artifact | Exact path | SHA-256 |
|---|---|---|
| Design specification | `docs/superpowers/specs/2026-10-03-persistent-indexer-ordered-transition-ledger-v1.md` | `a5cb887ee8b40a01bdbe112de79a5af09422e71b2fcdaf29ce41fcab6ec5a1e7` |
| Implementation plan | `docs/superpowers/plans/2026-10-03-persistent-indexer-ordered-transition-ledger-v1-implementation-plan.md` | `374fa6eb4bcd456a5954a39f0f56968ff3452c38a714434da25682435bdddc06` |

The planning head is exactly `d0693c8906b28213e9adff6028dc3ec59791df28`, descended from the implementation base above. These bindings identify the approved artifacts; changes to either artifact require a new authorization decision.

## Bound contract history

The authorized ordered history is exactly one `persistent_index_indexer` contract with this fixed baseline and these two producer edges:

| Generation | Fingerprint (Git blob) | Producer candidate | Candidate tree | Source path |
|---|---|---|---|---|
| V1 baseline | `b61db24259cf53f76b687ea572c24bee0037295b` | Fixed genesis anchor `0f5b2c22965870578a4f57bd5fdcf84569c07a89` | `6f90ab49e1ecea10b2f416e047891f594e17f447` | `experiments/persistent_local_index/indexer.py` |
| V2 | `f5c936dc039890ad6411cde7218a82e0a2879dd7` | H3-B01: `4bbb267c654dbe3c251041da4b297d7ef1f48556` | `ad288a556200e2f0aac31cca9c2b1987db079aad` | `experiments/persistent_local_index/indexer.py` |
| V3 | `8400a3fb52945a539995b041f72f1c1370f64d40` | H3-B02: `f7f415648e4e7521502efe8da7fd0f352d8fc7bc` | `bf65b439798ab9484b77135406fdbf36256f98aa` | `experiments/persistent_local_index/indexer.py` |

H3-B01 and H3-B02 are the exact authorized producer candidates. Their immutable launch records and consumed-contract evidence remain V1. The V2 → V3 lineage must bind B02's immutable dependency evidence pinning H3-B01 to `4bbb267c654dbe3c251041da4b297d7ef1f48556`, along with the approved ancestry and overlay evidence. No historical B01/B02 launch evidence may be rewritten.

## Authorized implementation operation classes

Within the exact approved plan and contract history above, implementation may include:

- Ledger data model, strict schema, canonical serialization/digest, and ledger validation for this one contract ID and the V1 → V2 → V3 linear history.
- Local Git object, candidate/tree/blob, baseline, producer, dependency-lineage, append-only snapshot, and ambiguity/fork validation required by the approved design.
- Focused tests, synthetic/local-Git fixtures, and adversarial verification for valid history and fail-closed cases.
- Integration of the same authenticated ledger interpretation into the Remaining Work Atlas verifier and launch preflight, preserving existing B04 behavior and historical producer evidence.
- Exact V1 → V2 → V3 evidence materialization described by the plan.
- Controller-owned, serialized registry reconciliation to V3 and the required Atlas transition evidence, with the single registry contract ID retained and stale downstream state handled as specified.
- Preparation of the separately versioned H3-C03 successor Frozen Core (the plan's V3-bound preparation), preserving C03 v1.0.0, keeping C03 dirty, and not dispatching it.
- Plan-bounded verification and a compact implementation receipt/evidence record.

This authorization permits only the plan-bounded local/synthetic implementation and evidence work. Exact source writes must stay within the path ownership stated by the approved plan. The implementation must preserve source history and all historical launch evidence byte-for-byte.

## Explicit exclusions and unchanged authority boundaries

- **Atlas mutation in this authorization task:** no. This task creates authority evidence only. The future controller-owned Atlas transition evidence operation listed above is implementation-authorized under the plan.
- **Contract registry mutation in this authorization task:** no. The future controller-owned reconciliation to V3 listed above is implementation-authorized under the plan.
- **C03 mutation in this authorization task:** no. Future H3-C03 versioned successor-core PREPARATION is authorized only after the plan's ledger/registry prerequisite; C03 product implementation and dispatch remain unauthorized.
- C03 product implementation: not authorized.
- C03 dispatch or any other Atlas task dispatch: not authorized.
- Dependency installation, pip, and public-registry installation: not authorized.
- Network egress of any kind: not authorized.
- Protected/archive execution or media retrieval: not authorized.
- Provider/cloud calls: not authorized.
- Model or checkpoint downloads: not authorized.
- Gate promotion or production activity: not authorized.
- Canonical-main integration or mutation: not authorized.
- Destructive Git operations, force push, or unrelated contract/architecture changes: not authorized.
- Rewriting, replacing, or mutating historical B01/B02 launch evidence, frozen cores, overlays, manifests, receipts, candidate snapshots, or consumed fingerprints: not authorized.

## Required authority flags

```text
IMPLEMENTATION_AUTHORIZED = YES
CANONICAL_MAIN_INTEGRATION_AUTHORIZED = NO
NETWORK_EGRESS_AUTHORIZED = NO
DEPENDENCY_INSTALLATION_AUTHORIZED = NO
C03_PRODUCT_IMPLEMENTATION_AUTHORIZED = NO
```

The authorization applies to the approved implementation plan, not to canonical-main integration, dispatch, production, or any excluded activity. The current authorization-record branch is an evidence branch and does not itself integrate implementation into main.
