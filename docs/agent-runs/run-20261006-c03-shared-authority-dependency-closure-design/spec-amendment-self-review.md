# H3-C03 Shared-Authority Reconciliation — Planning-Discovery Amendment Self-Review

**Date:** 2026-10-06  
**Status:** READY_FOR_OWNER_RE-REVIEW

## Why the approved written spec required amendment

Implementation planning expanded the accepted dependency closure mechanically from verified task write domains and exact candidate blobs.

That audit found two facts the prior written spec did not capture correctly:

1. the exact C03-DCM1 v1 materialization write set is 18 paths: 14 replacements, 4 additions, 0 deletions;
2. two materialized registry-backed files — `src/vip_fvs/source_adapter.py` and `experiments/persistent_local_index/search.py` — differ from current registry fingerprints, but their verified producer tasks did not declare those successor blobs as produced contracts and H3-C03 does not consume those contract IDs.

Promoting either registry entry merely because its implementation blob is present would manufacture authority and could dirty unrelated consumers.

## Amendment disposition

The amended spec therefore freezes the exact 18-path materialization set and classifies:

- `vip_fvs_source_adapter`: `MATERIALIZED_WITH_HISTORICAL_CONTRACT_AUTHORITY`
- `persistent_index_search`: `MATERIALIZED_WITH_HISTORICAL_CONTRACT_AUTHORITY`
- `persistent_index_indexer`: `VERIFIED_PRODUCER_TRANSITION_REQUIRED`

Only `persistent_index_indexer` advances because H3-C03 directly consumes that exact contract and executes against the accepted C02 indexer successor.

## Authority laundering check

PASS.

The amendment removes the prior proposal to retroactively promote H3-C01 source-adapter output merely from implementation presence.

It likewise does not promote H3-B03 search output.

## Dependency-closure check

PASS.

The exact materialization set is derived from accepted task ownership and verified descendant precedence, not from the whole C02 branch diff.

No dependency orchestration/control-plane path is included.

No DELETE is authorized.

## Scope check

PASS.

Owner decision A remains binding.

Successor-enumeration/snapshot remains outside C03.

C04/C05 remain locked.

No product implementation, provider/model/protected-media/Gate/main authorization is added.

## Recommendation

Owner should approve the amended written spec before implementation planning resumes.
