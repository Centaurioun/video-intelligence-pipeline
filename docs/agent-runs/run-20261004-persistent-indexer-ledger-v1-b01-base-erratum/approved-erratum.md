# Persistent Indexer Ledger v1 B01 Overlay Base Erratum

**Task:** `PERSISTENT-INDEXER-LEDGER-V1-B01-OVERLAY-BASE-ERRATUM-APPROVAL-RECORD`
**Status:** `APPROVED_FACTUAL_EVIDENCE_ERRATUM`
**Approval date:** 2026-10-04
**Planning head:** `d0693c8906b28213e9adff6028dc3ec59791df28`

## Approved correction

This versioned erratum supersedes exactly two statements in the approved planning documents for implementation and verification interpretation:

1. The “B01 launch-base evidence” row in the approved specification.
2. Task 5, Step 1 in the approved implementation plan.

Those statements document `dbc9fd46c7a9711bbfbdf054f1ecffc990ed2ba7` as the immutable H3-B01 overlay base. The correct immutable base, parsed from the exact overlay blob at the fixed genesis commit, is `ee376e50936be6859b4b08dbbf57dbd8642f36fd`.

For all downstream Ledger v1 Tasks 8–15, the approved interpretation of the B01 overlay base is `ee376e50936be6859b4b08dbbf57dbd8642f36fd` when resolving the exact immutable genesis overlay blob.

The historical approved specification and implementation plan remain unchanged. This erratum does not authorize editing or replacing either historical file.

## Bound evidence

| Evidence | Bound value |
|---|---|
| Original planning head | `d0693c8906b28213e9adff6028dc3ec59791df28` |
| Approved specification | `docs/superpowers/specs/2026-10-03-persistent-indexer-ordered-transition-ledger-v1.md` |
| Specification blob at planning head | `b351e9305275339bb467f8dc77c044925c8a0218` |
| Approved implementation plan | `docs/superpowers/plans/2026-10-03-persistent-indexer-ordered-transition-ledger-v1-implementation-plan.md` |
| Plan blob at planning head | `4ddadf4373dd30d05d5b5d572923ae1bfb1d2d1f` |
| Fixed genesis commit / tree | `0f5b2c22965870578a4f57bd5fdcf84569c07a89` / `6f90ab49e1ecea10b2f416e047891f594e17f447` |
| B01 overlay path / exact genesis blob | `.orchestration/remaining-work/prompts/H3-B01/overlay.json` / `6d983af355dc72b6b41a3adeaa7fc384c7b483a2` |
| Overlay `base_sha` and `reconciled_at_head` | `ee376e50936be6859b4b08dbbf57dbd8642f36fd` |
| Incorrectly documented base | `dbc9fd46c7a9711bbfbdf054f1ecffc990ed2ba7` |
| Correct immutable B01 base | `ee376e50936be6859b4b08dbbf57dbd8642f36fd` |
| Indexer source path at correct base | `experiments/persistent_local_index/indexer.py` |
| V1 indexer blob at correct base | `b61db24259cf53f76b687ea572c24bee0037295b` |
| B01 candidate and ancestry | `4bbb267c654dbe3c251041da4b297d7ef1f48556`; correct base is its ancestor |
| Implementation candidate | `6fc6650186e76c8730bd948cb34ae6a30abe92e6` |

## Preservation and implementation disposition

`dbc9fd46c7a9711bbfbdf054f1ecffc990ed2ba7` remains valid historical evidence for `canonical_main_at_reconciliation`, including `.orchestration/remaining-work/reconciliation/pre-dispatch-reconciliation-20261003.json` and the chunk E/F/G closeout records. This erratum changes only the semantic claim that this SHA was the immutable B01 overlay base; it does not globally replace the SHA.

The implementation candidate does not hard-code `dbc9fd46c7a9711bbfbdf054f1ecffc990ed2ba7` as the B01 overlay base. It binds the fixed genesis commit, authenticates the exact B01 overlay blob, parses `base_sha` from that immutable blob, verifies the V1 indexer source content, and verifies ancestry to the B01 candidate. Therefore:

`IMPLEMENTATION_FIX_REQUIRED = false`

## Scope flags

- `design_change=false`
- `behavior_change=false`
- `contract_change=false`
- `authority_change=false`
- `implementation_change=false`
- `atlas_change=false`
- `registry_change=false`
- `historical_spec_rewritten=false`
- `historical_plan_rewritten=false`

## Approval and disposition

The owner approves the previously prepared B01 overlay-base erratum with the exact scope above. Disposition: `APPROVED_FACTUAL_EVIDENCE_ERRATUM`.

- `SPEC_CHANGED=false`
- `PLAN_CHANGED=false`
- `CODE_CHANGED=false`
- `ATLAS_CHANGED=false`
- `REGISTRY_CHANGED=false`

The approval authorizes this durable factual record only. It does not authorize implementation edits, Atlas/registry changes, changes to launch packs or Frozen Cores, or canonical-main integration.
