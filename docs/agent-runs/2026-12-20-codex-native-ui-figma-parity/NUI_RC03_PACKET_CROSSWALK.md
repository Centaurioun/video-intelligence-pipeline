# NUI to RC03 packet crosswalk

| RC03 packet | NUI material to consult | Acceptance focus | Guardrail |
|---|---|---|---|
| P1 connected native foundation | NUI branch/ledger provenance and bridge contracts | Keep populated native GUI connected to one existing backend owner | Do not revive isolated NUI fixture launcher as product runtime. |
| P2 automatic previews | NUI visible-result queue, response identity guards, preview tests | Authenticated preview appears without selecting hits; stale generation, cancellation, resource bounds and failure states | RUL-493 reports generated search-card previews. Gallery previews remain distinct NQ01 evidence. |
| P3 source browsing | `library_samples` request/response, paging and rational PTS ordering; frames 15:335, 15:466, 15:1163, 16:334 | Per-source filmstrips, selected-source contact sheet, hover scrub, bounded paging and shared preview cache | Samples are indexed samples, not every decoded frame. No indexing or inference on display-mode change. |
| P4 unified workspace | Root shell, source catalog, Research/Focus distinction and five destinations | Integrate Library, Discover, Collections, Index & System, Settings while preserving one model/bridge and current backend contracts | Audit PR #395 selected Option C thin-shell convergence. Do not wholesale transplant NUI root architecture. |
| P5 integrated qualification/delivery | NQ01–NQ11 matrix and frame evidence | Actual GUI/backend receipts, restart persistence, playback, failure states, responsive preferences and signed candidate | Synthetic and operational evidence stay separate; production install/media boundaries follow RC03 authority. |

Selection rule: reuse a code slice only after comparing exact RC03 contract and owner/lifecycle. Document rejected slices and rationale. Preserve `NOT_OBSERVED` for unrun native interactions. The Figma node-to-packet detail is in `FIGMA_30_FRAME_AUTHORITATIVE_REFERENCE.md`.

## Actionable P3/P4 handoff

This section turns the design inventory into reviewable implementation slices and witness obligations. It is a docs-only handoff. RC03 owns any implementation or qualification changes; the original NUI branch and installed application remain untouched.

### P3 — Source browsing

| Slice to inspect in preserved NUI candidate | Authoritative frames | RC03 contract to verify before reuse | Required RC03 witness |
|---|---|---|---|
| `PersonalLibraryManagementView` source cards and `LibraryWorkspaceView` routing | 15:335, 15:1303 | Stable library/source identity, source revision, cached preview provenance and explicit appearance preference. P2 search-card preview does not establish Gallery behavior. | Populate Gallery from a connected library; show authentic previews without per-card clicks; prove preview-to-source binding and report missing/stale previews. Repeat with light appearance if supported. NQ01, NQ09. |
| `PersonalLibraryManagementView` filmstrip and `SourceContextSamples` | 15:466, 15:1163 | Source-scoped ordered sample IDs with native PTS and rational timebase; bounded page/continuation contract; preview work shares a bounded cache/owner. Pointer hover is not required to decode a new source outside that budget. | Two sources with distinct sample sequences; prove independent horizontal order, selected-source isolation, hover cancellation/stale rejection and page continuation. NQ02, NQ11. |
| Selected-source contact sheet | 16:334, 17:702 | `library_samples` request/response identity, total count semantics, continuation token, source revision and sample-level source timing. Display mode must not trigger inference/reindex. | Navigate every page of a multi-page fixture; reconcile totals, no duplicates/gaps, selected source and original timebase. NQ03, NQ11. |
| Lifecycle/state presentation | 15:1558, 16:508 | Job/attempt IDs, lifecycle statuses and availability conditions sourced from backend; distinguish cached, stale, offline and unavailable. | Demonstrate fresh, partial, changed-source, offline/cache-available and AI-disconnected states against controlled backend receipts. NQ09, NQ10, NQ11. |

### P4 — Unified workspace and investigation

| Slice to inspect in preserved NUI candidate | Authoritative frames | RC03 contract to verify before reuse | Required RC03 witness |
|---|---|---|---|
| `PersonalLibraryDiscoveryView` and workspace presentation | 15:702, 15:821, 21:557, 21:710, 21:873, 21:1034, 21:1195, 23:677, 23:776, 24:749 | One connected backend/model owner. Bind query and attempt IDs to result/source/revision/generation/window; preserve last valid results while pending; represent empty, partial, unavailable and terminal failure distinctly. Do not collapse semantic rank or source identity in grouped/raw layouts. | Run ready, pending, empty, partial and terminal-failure controlled cases; prove stale-result rejection and stable source attribution through raw/grouped/compact presentation. Capture request/response receipts and native UI states. NQ04, NQ10, NQ11. |
| Research candidate/source context (`SourceContextSamples`) | 15:920, 17:457, 17:796, 19:519, 21:1320, 24:814 | Distinguish candidate-local samples from whole-source samples; bind candidate, source revision, generation, window and source-native integer PTS/timebase. Planned retained references must be visibly marked planned/ineligible until backend admission evidence exists. | Select one candidate and a different source sample; prove context labels, provenance, eligibility and next-sample navigation. Record native minimum-window resize and any preference persistence separately. NQ05, NQ06, NQ10. |
| Focus and source viewer | 15:1095, 17:633, 19:727 | Selection and return navigation carry candidate/source/revision/generation; playback eligibility is checked against original source identity. No generated or proxy timestamp may masquerade as source-native playback position. | Candidate navigation and Research↔Focus round trip preserve selection; play an authorized fixture/original through the connected runtime and reject stale/mismatched identity. If playback authority/evidence is absent, mark NOT_OBSERVED. NQ06, NQ07. |
| `CollectionsWorkspaceView` | 16:427 | Persistent collection ID and saved candidate/source identity; stale-reference policy explicit, no silent retargeting. | Save and reopen collection across cold restart; validate saved result/source binding and controlled stale-source response. NQ08. |
| Settings and runtime shell | 16:609, 15:1434 | One native shell and one model/bridge owner; settings revision and runtime/index facts come from backend. Window size and inspector state are independent preferences if supported. | Open the same library through Desktop and MCP without duplicate model ownership; compare runtime/library facts, change supported preference, cold restart and verify. Keep unavailable paths explicit. NQ09, NQ10, NQ11. |

### Shared integration constraints and evidence bundle

- Compare RC03 request/response schemas and lifecycle owners before transplanting any NUI slice. Treat the NUI implementation as source material, not the target architecture. Keep PR #394, the original NUI worktree and installed application unchanged.
- Preserve a single authorized model/bridge owner. NUI routing, fixture launchers or mock records must not become alternate production execution paths.
- Identity chain for visible results/samples: library → source ID and revision → query/job attempt → generation/window/candidate/sample occurrence. Preserve source-native integer PTS plus rational timebase; never compute VFR positions from nominal FPS or interpret a semantic timestamp as an edit boundary.
- Each witness records candidate commit/tree, runtime and backend identity, fixture/source identity and whether synthetic or operational, exact interaction sequence, request/response or lifecycle receipt, expected/observed state, screenshot reference, and deviations. Private media and indexes stay local.
- The Figma reference’s full interactions are design prototype evidence only. Static frame sizes do not establish live responsiveness; use NOT_OBSERVED until an actual resize witness exists. Generated synthetic frames do not establish authentic source-media behavior.
- P5 consolidates the above and rechecks source-gallery NQ01, restart persistence, cancellation/stale rejection and bounded preview lifecycle. No large-archive or Gate claim follows from this handoff.
