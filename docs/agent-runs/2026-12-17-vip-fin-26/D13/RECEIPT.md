# VIP-FIN-26 D13 receipt

- **Packet:** D13 · Selection
- **Base:** `f0f2238a063a93f9da214907b0abcf28aef00896` (tree `ce1215cff5d84610b30f021184eeadf0d40f01bb`)
- **Candidate:** test-only D13 change set on the existing branch; based directly on the pinned base.
- **Branch:** `codex/vipfin26-d13-20261217`
- **Scope:** Generated WINDOW and POINT collection persistence, removal, and source playback policy checks. No protected or user source media, provider/model, operational launch, push, or main integration.

## Work

Added generated lifecycle tests to `tests/vip_fvs/unit/test_media_window_collections.py`. They save POINT and WINDOW records, close and reopen SQLite, and assert exact revision, digest, stream, PTS and rational timebase identity. They remove both records, verify a failed subsequent WINDOW verification does not recreate either removed record, and confirm the empty state after another reopen. A second test binds reopened generated records to the supported source-identity playback resolver using generated source bytes and a synthetic live authorization.

The resolver test confirms matching revision/stream/source digest and timing resolve to the generated source; it also confirms fail-closed refusal for a swapped revision, an ambiguous occurrence mapped to two stream entries, and a missing original. The existing WINDOW roundtrip test covers exact hit identity, duplicate refusal, reopen, and removal. The source playback policy suite covers explicit live authorization and fails closed on revision-scope mismatch, wrong artifact type, revoked/expired/denied policy, and other policy mismatches.

## Verification

- Repository runtime bootstrap from this worktree: `READY_MODEL_FREE`; inference and model loading were not performed.
- Focused command: `PYTHONPATH=src:experiments:scripts ~/VIP-Workspace/runtime/environments/vip07-r215-test-py313/bin/python -m pytest -q tests/vip_fvs/unit/test_media_window_collections.py tests/vip_fvs/unit/test_source_playback_policy.py`
- Result: **30 passed** (`0.11s`).
- The initially selected system Python 3.14 lacked `pytest`; no behavior result was inferred from that environment error. The repository runtime bootstrap environment also lacks `pytest`; the existing project test environment supplied it.

## Boundaries and limitations

- Evidence is generated, local, and test-only. The playback resolver reads and hashes only temporary generated source fixture bytes; it does not access protected or user media, launch a player, or qualify a UI journey.
- `CollectionStore` roundtrips POINT and WINDOW source identity fields without converting PTS to nominal frame time. Its WINDOW verifier is an injected store-construction dependency, not a live-source resolver.
- `CollectionStore` persists source revision and stream identity; the generated resolver test independently checks the matching current manifest and original-byte digest. No production source behavior changed.
- Failed verification after removal was exercised as a failed subsequent add attempt, followed by empty-state checks and another reopen. No collection refresh API exists in the authorized storage module; a separate UI refresh path was not exercised.
- No implementation change was needed in `collections.py` or `source_playback_policy.py` based on these focused checks.

## Changed paths

- `tests/vip_fvs/unit/test_media_window_collections.py`
- `docs/agent-runs/2026-12-17-vip-fin-26/D13/RECEIPT.md`

No Problem ID opened. No contract/shared-surface delta. No push or main integration performed.

## Delegated acceptance

- **Disposition:** `COMPONENT_VERIFIED` for the generated storage and playback-policy scope.
- **Accepted candidate:** commit `3eddeba261d3e34fbd73f7ff55d417c5db714778`, tree `c7eaa35fff3b5f494c1293d6d052ba312ac42794`.
- **Independent review:** reviewer thread `01a2846b-4e10-7050-898a-4a5aae5c99fe` reproduced the focused 30/30 result and confirmed the required source identity and refusal cases. Root disposition: PASS for this bounded scope.
- **Limit:** No distinct UI refresh path or mounted/live playback was exercised. Failed post-removal verification and reopen confirmed no resurrection through the assigned collection store; this does not establish UI refresh behavior.
