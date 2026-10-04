# Independent Review V4 — G01 Root Candidate Handoff Milestone B

**Result: NEEDS_WORK**

Reviewed implementation candidate:

- SHA: `ddfcc51d06aa5bb11b14ec4ce93bd4acca282eef`
- Tree: `8c8012ddecd0b297c9730ad98d140ad4c24cdafd`
- Review lane: `G01-ROOT-CANDIDATE-HANDOFF-V1-MILESTONE-B-REVIEW-V4`
- Exact assigned review base/head: `ddfcc51d06aa5bb11b14ec4ce93bd4acca282eef`

## Findings

### P1 — Complete history does not authenticate each historical generation's evidence

`validate_history` resolves the immutable handoff bytes and verifies canonical encoding, schema, semantic identity/order, candidate Git identity, ledger ancestry, and checkpoint chain for each record (`scripts/g01_root_candidate_handoff.py:550-570`). However, it does not resolve every immutable ref in each historical handoff or call `_validate_embedded_evidence` for those generations. The latter checks stale-base evidence, feature-review binding/digest, contract snapshot contents, Problem/delta bytes and scope, and complete inventory (`:327-405`). Only the selected proposal/current handoff passes those checks through `validate_handoff` (`:416-434`).

As a result, a complete-history validation can accept prior handoff bytes whose Problem/delta, inventory, contract snapshot, feature-review, stale-base, or other evidence refs are missing, digest-invalid, scope-mismatched, or inconsistent with their embedded handoff fields. This weakens the claimed complete accepted-history basis used by idempotency and rollback/race validation. For every record in `validate_history`, resolve and verify all immutable refs and apply the embedded-evidence checks using that record's generation context; add regression coverage that corrupts or substitutes evidence referenced only by a prior generation while leaving its immutable handoff bytes and checkpoint chain intact.

## Reviewed areas

- Canonical serialization rejects noncanonical byte encodings, duplicate keys, invalid UTF-8, non-finite values, and non-JSON values.
- Generation ordinal uses exact `int` type, binds task and eight-digit ID component, and feature-review identity is cross-checked.
- Candidate/base IDs must resolve as full commit objects; base ancestry, tree equality, and exact changed paths are verified.
- Evidence refs resolve locally to commit/path/blob with exact object ID and digest; no mutable name or network fallback is used.
- Stale status uses exact SHA equality and evidence binds comparison target/status/head.
- Contract arrays and snapshots are ordered, unique by stable ID, and content-bound; explicit empty snapshots are checked.
- Current-generation Problem/delta stable IDs, exact bytes, scopes, inventory, and empty inventories are checked.
- History ordinal continuity, predecessor ref/ID, supersedes, prior ledger head ancestry, candidate ancestry, checkpoint chain and external pin are checked. The P1 above is the remaining history gap.
- `validate_next_generation` validates the candidate proposal before the idempotency shortcut and binds a new generation to the accepted checkpoint and ledger/history tail. Exact retry compares canonical bytes to accepted bytes.
- Race simulation validates the authenticated accepted history before returning exact-retry semantics; distinct tuples cannot jointly claim its next ordinal.
- No publication lock, writer, commit/push/CAS, or checkpoint-writing logic was found in the reviewed module.

## Checks run

- `/private/tmp/vip-ledger-seq1-bugfix-venv/bin/python -m pytest -q tests/scripts/test_g01_root_candidate_handoff.py` — **60 passed**.
- Read-only source and frozen-schema inspection of the assigned implementation candidate.

