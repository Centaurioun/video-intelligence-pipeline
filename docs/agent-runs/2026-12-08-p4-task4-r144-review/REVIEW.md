# P4 Task 4 Bridge Review — R144

**Reviewer lane:** `R144-P4-T4-REVIEW`
**Candidate:** `3cea6e3de73ced363282f1e641fc2bda7b175d7c`
**Expected parent:** `efc95e2f608eaf43fa55fdd27becffb712214ecd`
**Candidate tree:** `f141e40f8d15322b4d3668472965bdca44b09e0f`
**Review branch:** `codex/vip07-p4-t4-review-20261208`

## Disposition

**PASS for the bounded Task 4 Bridge adapter change, with verification limits below.** No code defect was identified in the changed Bridge route. This is a feature-level code review, not P4 qualification or an integration/Gate approval.

## Review findings

No blocking or non-blocking code findings in the candidate diff.

The route is conditionally exposed from the `BridgeServer` instance’s validated startup context. Disabled direct calls retain `BRIDGE_OPERATION_UNSUPPORTED`; enabled requests accept only `reference_id` and optional `top_k`, and delegate to the shared `build_search_by_video_reference_tool` / P3 service path. It creates one server-owned `VideoReferenceSessionHistory` per Bridge instance and supplies the same history projection to visual inspection when configured.

The JSONL handler commits provenance only after `_encode` returns a response whose decoded `result` equals the original handler result. Serialization fallback and oversized-response envelopes have no matching result, so the pending history is discarded. Unknown request fields and invalid `top_k` fail before delegation. Session expiry and overflow poison the history and resolve as `NOT_OBSERVED`; repeated identities remain `AMBIGUOUS`, as specified.

The `build_product_handlers` boundary is also consistent with the registration requirement: it includes `search_by_video` only for an enabled validated context and requires the typed server-owned session history. The MCP server builder supplies that history, then `_make_server` applies conditional tool registration and transport gating. Bridge uses its own operation registration boundary rather than `build_product_handlers`; the adapter receives context by constructor injection. Normal product startup remains disabled pending separate provisioning, as the accepted plan specifies.

The bridge adapter returns the P3 service result without rewriting candidate timing fields. PTS and timebase preservation is therefore a pass-through property here; this review did not establish the correctness of the P3 composed retrieval or independently validate media timing.

## Verification

Observed at the exact candidate SHA and tree above:

```text
PYTHONPATH=src:experiments /Users/yusuf/.codex/worktrees/4c01/video-intelligence-pipeline/.venv/bin/python -m pytest \
  tests/vip_fvs/integration/test_video_reference_bridge.py \
  tests/vip_fvs/integration/test_video_reference_adapters.py \
  tests/vip_fvs/unit/test_video_reference_session.py -q
19 passed in 3.53s

git diff --check
passed
```

The initial test attempt found no `.venv` in this review worktree. The successful run reused an existing Python 3.13 environment in a sibling worktree; no environment changes were made. Tests are synthetic. Bridge delegation patches `search_by_video_reference`, so this is evidence for adapter routing, isolation, serialization/session behavior, expiry and overflow contracts—not actual composed P3 retrieval.

Static review also traced `BridgeServer.handle_line`, `_dispatch`, `_encode`, `is_video_reference_context_enabled`, `build_product_handlers`, the MCP server registration boundary, `VideoReferenceSessionHistory`, and the accepted P4 implementation plan. Ruling 144’s enumerated review points and the R143 registration requirement were checked against the supplied review packet and repository contracts; no separate ruling artifact was present in this checkout.

## Scope limits

- Actual composed P3 video-reference retrieval remains pending R145 and is **not claimed**.
- No real media, model, provider, production startup, or Gate operation was used.
- No source or test files were modified.
- No defect repair, integration, or main-branch operation was performed.
