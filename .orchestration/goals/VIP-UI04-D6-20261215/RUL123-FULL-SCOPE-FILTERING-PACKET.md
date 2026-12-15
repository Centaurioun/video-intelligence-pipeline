# VIP-UI04-D6-RUL-123 — full-scope metadata Library filtering packet

**Status:** `READY_FOR_PARENT_ADJUDICATION` — bounded contract reconciliation only; no implementation lease is active.

**Frozen base:** `25de72ee70118efcec80a40e0715f523559d7bf7`

**Frozen tree:** `d042b1a69055efa2d36412dc9a25b541d0cbcc8c`

## 1. Read-only custody

Existing backend worker `01a27a2d-6931-7660-95fc-c35a8fb22af2` verified native project `1c15c3b9-5df2-46fb-9d3b-285b8c2189ee`, local host, Luna/Medium, CWD `/Users/yusuf/.codex/worktrees/4a6f/video-intelligence-pipeline`, branch `codex/vip-ui04-d6-t10-a2-binding-check-20261215`, HEAD `d7125e33e744302f174c8c883536cafc6c64c0ae`, tree `935576b31cdcfde4ac68411c9d2de904af492dac`, clean tracked/untracked state, and preserved ignored Python caches. Frozen base is an ancestor; backend source and target Python test paths match that base. The worker did not rebind, edit, test, build or generate fixtures. It is terminal/idle and holds no lease.

## 2. Findings and route

The approved D5/D6 requirement is full declared-manifest metadata filtering before pagination, with truthful coverage and no dependency on AI or visual-media admission.

At the frozen base:

- `apps/macos/VIPDesktop/Sources/LibraryWorkspaceViews.swift:5-6` filters only `model.sources`, which is the currently loaded page.
- `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift:2874-2917` requests bounded 50-row pages through the existing `library` route without server filters. The `library` wire request/response does not have the full catalog filter shape.
- `src/vip_fvs/media_catalog_projection.py:223-257` already builds full-scope declared records, applies filters before pagination, limits page size to 1–50, reports declared/filtered counts, scope `CURRENT_MANIFEST`, and archive coverage `NOT_OBSERVED`; it emits actionable source identity only when exact identity is uniquely verified.
- `src/vip_fvs/bridge.py:644-658` routes `media_catalog` through the configured media-presentation service. That route already supports `filter`, `limit`, and `offset`, but makes metadata browsing dependent on media admission.

**Smallest compatible route proposed:** make the existing metadata projection/catalog operation available in the metadata-only workspace path without constructing or authorizing the media-presentation service. Reuse `project_media_catalog` and preserve the existing `media_catalog` request/response schema. Keep media manifest/image operations separately gated. Do not switch Library to `media_catalog` until its availability is independent of media authority. Extending `library` would change its frozen wire contract; client filtering on that page cannot meet full-scope semantics. No second filtering engine is needed.

## 3. Required behavior and compatibility

- Validate the existing closed filter keys and enumerated values. Build all declared records, filter across the complete declared scope, then paginate. Preserve page size 1–50, declared and filtered counts, counts, requested limit/offset, and `next_offset`.
- Preserve current vocabulary: presence `PRESENT/MISSING/UNKNOWN`; index `INDEXED/UNINDEXED/NOT_INDEXED/STALE/INCOMPATIBLE/UNVERIFIED/UNKNOWN`; preview `READY/UNAVAILABLE/NOT_OBSERVED/UNKNOWN`. Keep unknown distinct from missing/unavailable.
- Selection and preview ownership must use occurrence + revision + source digest + stream. Ambiguous or invalid identities may appear as metadata, but are non-actionable.
- Bind each page request to Bridge startup/context, filter generation and offset. A filter change invalidates prior page responses and restarts at offset zero. Accept only matching request ID, context/generation, filter and returned offset. Stale responses cannot replace rows, counts, scope or selection.
- Continue disclosing `CURRENT_MANIFEST`, declared-entry count and `archive_coverage_state: NOT_OBSERVED`. Never label filtered/page counts as archive coverage. Preserve `coverage_state: UNKNOWN` unless the existing contract specifies otherwise.
- Metadata projection performs no source-byte read, image decode, preparation, inference, AI/search or media-authority validation. Visual/media operations remain separately gated; collection retention and media permission are unchanged.
- Preserve existing catalog filter wire fields and response shape. `BridgeContracts.swift` should be unnecessary if this contract stays unchanged. Any required wire, authority, collection-retention or media-permission change returns for Architect adjudication before scope expands.

## 4. Proposed deterministic RED cases (not run)

1. More than 50 declared entries with a matching record after row 50: the match appears on the correct filtered page; counts are over the complete declared scope.
2. No media-presentation service configured: metadata catalog filtering and paging still work; media manifest/image continue to fail closed.
3. Exercise every valid filter and representative `UNKNOWN`, `NOT_OBSERVED`, `MISSING`, `UNAVAILABLE`, stale and incompatible states; invalid fields/values are rejected.
4. Verify next/previous/empty-page behavior and `next_offset`, including changing filters from a later page.
5. Ambiguous/invalid identities are non-actionable; same occurrence/revision/digest on distinct streams remains separate; selection continuity uses all four identity fields.
6. Hold an old page response, change filter or context, then deliver the old response; it cannot replace current data or selection.
7. Assert metadata browsing does not read source bytes, decode imagery, infer, prepare, or validate media authority.
8. Assert exact existing catalog wire shape and `archive_coverage_state: NOT_OBSERVED`.

These are a proposed test matrix, not execution results. No tests or builds were run in this reconciliation.

## 5. Proposed future exclusive lease and implementation sequence

The smallest practical future lease is:

- Backend source: `src/vip_fvs/bridge.py`, `src/vip_fvs/desktop_workspace.py`
- Backend tests: `tests/vip_fvs/unit/test_media_catalog_projection.py`, `tests/vip_fvs/integration/test_media_daily_use_bridge.py`
- Native source: `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift`, `apps/macos/VIPDesktop/Sources/LibraryWorkspaceViews.swift`, `apps/macos/VIPDesktop/Sources/LibraryPageState.swift`
- Native tests: `apps/macos/VIPDesktop/Tests/VIPDesktopTests/LibraryPageStateTests.swift`, `apps/macos/VIPDesktop/Tests/VIPDesktopTests/BridgeEnvelopeTests.swift`

This is a proposed lease only, not released. Suggested order after a future binding implementation release: (1) backend RED for unconfigured metadata catalog and full-scope filtering/paging; (2) separate metadata catalog dispatch/availability from media-service admission while reusing existing projection; (3) native RED for filter fields, filtered paging, generation invalidation, identity continuity and coverage; (4) bind Library UI/state to existing catalog contract; (5) verify wire compatibility and preserve denials for media operations.

Stop and return to the Architect if metadata projection requires media/service authority, source bytes or inference; if existing catalog shape cannot support Library without a wire change; if a second filtering engine appears necessary; if four-part identity cannot be preserved; or if stale responses cannot be bound to filter/context generation. No source edits, tests, runtime, media, model, provider, archive, app, VM, permission, collection-retention or canonical-main work is released by this packet.
