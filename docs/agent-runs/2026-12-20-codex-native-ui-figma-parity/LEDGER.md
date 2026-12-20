# VIP Native UI — Figma Parity & Integration

VIP-RUL-467/468 released NUI-00 (design-to-code reconciliation) and NUI-01 (automatic visible-result previews). VIP-RUL-469 accepted takeover recovery and authorized publication of the recovered campaign branch after exclusive worktree ownership was established. Subsequent production workspace integration requires Architect disposition. Initial package allows generated fixtures only for runtime qualification.

Verified clean isolated checkout at `/Users/yusuf/.codex/vip-native-ui-figma-parity` on `codex/vip-native-ui-figma-parity`, starting commit `c02f53297f5e1d4714932e3d21eeccaeb795659b`, tree `8bae0104abe4c100c1a86424decd31a1170632ea`, Git signature status G. The remote RC02 branch advertised the same commit and the operational commit is an ancestor.

Figma MCP retrieved page `eHIFbQvyNcGJhKP4lXfD3Q / 15:334`. The following is the source frame inventory, pending per-frame visual evidence and implementation mapping.

- 15:335 | D4 • 01 Library / visual gallery
- 15:466 | D4 • 02 Library / filmstrip &amp; contact sheet
- 15:702 | D4 • 03 Discover / visual ranked results
- 15:821 | D4 • 04 Discover / grouped compact results
- 15:920 | D4 • 05 Research / candidate &amp; source context
- 15:1095 | D4 • 06 Focus / cached visual inspection
- 15:1163 | D4 • 07 Library / hover scrub state
- 15:1303 | D4 • 08 Library / light theme
- 15:1434 | D4 • 09 Research / compact inspector closed
- 15:1558 | D4 • 10 State board / actions and archive lifecycle
- 16:334 | D4 • 11 Library / full contact sheet
- 16:427 | D4 • 12 Collections / retained candidates
- 16:508 | D4 • 13 Index &amp; System / archive lifecycle
- 16:609 | D4 • 14 Settings / local and AI routes
- 17:457 | D4 • 15 Research / selected candidate sample 42:22
- 17:633 | D4 • 16 Focus / selected candidate sample 42:22
- 17:702 | D4 • 17 Contact sheet / selected source sample 1:02:16
- 17:796 | D4 • 18 Research / retained reference (planned)
- 19:519 | D4 • 19 Research / expanded evidence
- 19:727 | D4 • 20 Source viewer / independently eligible scenario
- 21:557 | D4 • 21 Discover / ready and explicit route
- 21:710 | D4 • 22 Discover / pending new query
- 21:873 | D4 • 23 Discover / completed with no hits
- 21:1034 | D4 • 24 Discover / runtime unavailable
- 21:1195 | D4 • 25 Discover / partial scope and preview states
- 21:1320 | D4 • 26 Research / minimum 900×620
- 23:677 | D4 • 27 Discover / raw compact list
- 23:776 | D4 • 28 Discover / grouped gallery
- 24:749 | D4 • 29 Discover / terminal request failure
- 24:814 | D4 • 30 Research / minimum 900×620 next sample

Takeover evidence: `lsof +D` showed only the current inspection shell (no competing process holding the campaign worktree); the worktree was otherwise clean except this existing untracked ledger. The shared primary checkout's pre-existing `AGENTS.md` modification was preserved. `git fetch --prune origin` advertised `main` at `4dda87bdc4e90d2b30cfb23280e91827d7b2ae50` and the RC02 branch at `c02f53297f5e1d4714932e3d21eeccaeb795659b`. Canonical main was observed only and not modified. The repository's remote fetch refspec tracks only the unrelated `codex/vip07-evidence-first-discovery`; direct `git ls-remote` confirmed remote refs.

Under RUL-469, published the existing `codex/vip-native-ui-figma-parity` branch at the signed baseline with `git push -u`; origin confirmed creation and upstream tracking. No source edit or PR yet.

Figma MCP session `28b38f50-0ec5-4a81-8dda-c574aa579fef` retrieved high-fidelity design context and screenshot responses for the 16 key workspace/state nodes listed above, plus interaction summaries for those nodes. Original file remained unmodified. Assets and sample content are synthetic design fixtures and were not copied into product code.

NUI-01 source trace: `PersonalLibraryManagementView` invokes `loadPreviewIfAvailable` only from result selection, and keeps one cancellable task, so previews are serial, selection-dependent, and not visibility-driven. `fetchPersonalPreviewImage` uses authenticated `media_manifest` / `media_image`, returns `NSImage?`, and collapses service failure, missing/non-ready samples and image decode failure to nil. The manifest contract exposes `MediaState` values; the implementation should distinguish non-ready/unavailable from transport or decode failure while preserving valid search results. Candidate code paths: `apps/macos/VIPDesktop/Sources/PersonalLibraryManagement.swift`, `PersonalDiscoveryHitView.swift`, and `VIPDesktopApp.swift`.

Current state: NUI-00 visual/context retrieval has started; implementation reconciliation and full 30-frame mapping remain incomplete. NUI-01 implementation, RED/GREEN regressions, generated GUI observation, and applicable review remain pending. No production app, user library, index, collection or media was touched. End-of-task synchronization/push and meaningful-delta draft PR remain pending.

## NUI-01 implementation checkpoint (2026-12-20)

Signed implementation commit: `6f8e203e289b57c03cc7131fdd6585390884ffd5` (signature G), pushed fast-forward to `origin/codex/vip-native-ui-figma-parity`; remote ref confirmed at the same SHA. The commit changes only `PersonalDiscoveryHitView.swift`, `PersonalLibraryManagement.swift`, `VIPDesktopApp.swift`, `MediaWorkspaceIntegrationTests.swift`, and `PersonalDiscoveryStateTests.swift`. A local SwiftPM `.build/` directory is untracked generated output and excluded.

Automatic preview work is enqueued from visible result cards/rows, with NOT_REQUESTED/LOADING/AVAILABLE/UNAVAILABLE/FAILED presentation states. It uses the existing authenticated `media_manifest` / `media_image` contract, preserves operation/transport failure codes, validates scope, manifest commitment, sample and derivative identity, deduplicates each hit, caps actual outstanding requests at three (including cancellation until completion), cancels offscreen work and rejects stale library/generation responses. Retry happens only on a later visibility callback. The existing in-memory cache caps estimated decoded pixel cost at 16 MiB, evicts oldest entries deterministically and clears on library/generation change. No semantic search or re-index request is issued by image retrieval.

Verification: `xcrun swift test --package-path apps/macos/VIPDesktop --filter 'PersonalPreview|PersonalDiscoveryStateTests'` passed 14 tests, 0 failures; `git diff --check` passed. One intermediate test run found compatibility regressions for logical-size NSImage objects; the estimator was fixed and the final focused rerun passed. An experimental XCTest native-window harness crashed in AppKit accessibility before assertions and was removed; no result is claimed from it.

A fresh strict generated-only runtime release assembled from the exact implementation commit successfully (source tree `1e91478719f534cc640b120c6eea1039b8086246`) using the repository allowlist builder. Activation did not proceed: the existing project Python `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python` lacks locked dependency `annotated-doc`. No package was installed. Earlier disposable GUI launch against a regular checkout was rejected by the fixture’s intended `-I -B` + generated-only workspace binding; native GUI acceptance, automatic thumbnails, scroll/cancellation, stale generation behavior and failure isolation remain NOT_OBSERVED. Existing prior qualification workspaces were not modified.

Draft PR #394 was opened at https://github.com/Centaurioun/video-intelligence-pipeline/pull/394 per RUL-471. GitHub reports 384 changed files (+137,579/-241) against `main` because of historical branch divergence; Architect disposition on the intended review base is requested. Canonical `main` remains untouched. Figma screenshot/context retrieval is recorded above for the 16 initial key nodes; completion of 30-frame mapping and GUI acceptance remains active.

## RUL-474 through RUL-482 continuation

- RUL-474: Removed the second `@State` image dictionary that duplicated cache references. Current candidate estimates a 16 MiB aggregate: at most three 2 MiB in-flight decoded images plus a 10 MiB cache, with incoming images over 2 MiB rejected. `xcrun swift test --package-path apps/macos/VIPDesktop --filter 'PersonalPreview|PersonalDiscoveryStateTests'` passed 14 tests, 0 failures after this change. `git diff --check` passes. These three source/test edits remain uncommitted; `.build/` is generated and excluded.
- RUL-475 through RUL-478: Existing approved VIP Python 3.13.18 environment was reused read-only and the exact generated release activation passed. RUL-478 disposable harness corrections (owner child `-I -B`, bounded 600-second owner lifetime) were applied only to the temporary qualification copy. The first generated attempt recorded `INTERRUPTED_UNCERTAIN / LIVE_OWNERSHIP_UNCONFIRMED`; its root `/private/tmp/vip-generated-nuifig02` remains preserved and fail-closed. No guard was weakened.
- RUL-479/480: A fresh synthetic root `/private/tmp/vip-generated-nuifig03` and matching synthetic owner were created. The native app child transport exited before a useful request; exact exit status/stderr was not captured in that attempt. Code-path comparison found the desktop fixture process initializes its own registry/jobs/index; the separate owner only serves model IPC. No authenticated populated generation or preview result was observed. Standalone fixture retries are stopped under RUL-481.
- RUL-481: NUI-01 remains provisionally implemented; native GUI qualification is `NOT_OBSERVED` and deferred to integrated GUI verification. One unified workspace integration proposal is in `UNIFIED_WORKSPACE_INTEGRATION_DECISION.md`. It records the required five-destination production root, typed personal-library adapter, separation of metadata catalog and semantic search, genuine source-scoped Filmstrip/Contact Sheet, preview reuse, preservation of existing services/preferences, and a dependency-aware implementation package. The complete Figma 30-frame matrix and screenshot evidence remain incomplete and must be finished in that implementation package.
- RUL-482: `git remote get-url origin` confirmed `https://github.com/Centaurioun/video-intelligence-pipeline.git`. Server-side `git ls-remote` reports the campaign branch at `817427414b924334cf4b7aab57540630bfe0cea0`; signed commit verification passed. A direct branch fetch corrected the stale tracking ref from `be9530553f219deb40c75cf5ffe72b8abca0b9aa` to the same `81742741…` SHA as local HEAD. No push or history rewrite was needed. PR #394 remains open/draft at that head against `antigravity/vip-rc02-product-delivery`.

The campaign worktree also contains prior signed local commits `6f8e203e289b57c03cc7131f1dd6585390884ffd5` and `817427414b924334cf4b7aab57540630bfe0cea0`, both verified signed; canonical `main` was not changed. Continue directly with the Architect's next ruling; do not voluntarily close while `end_turn=false`.

## NUI-02 implementation progress (VIP-RUL-483)

- The app root now mounts the five-destination `DiscoveryView` for normal workspace-configured production mode and debug mode, with the existing shared `DiscoveryModel`. Canonical labels are `Discover`, `Library`, `Collections`, `Index & System`, and `Settings`; minimum size follows the 900×620 workspace contract.
- `LibraryWorkspaceView` always mounts `PersonalLibraryManagementView` using the same model/bridge. The personal management surface is no longer limited to a debug generated-fixture branch. Workspace media metadata is explicitly labeled as separate from registered personal-library sources and semantic search.
- Added a typed client method for RC02 `library_catalog` and a registered-source list showing occurrence, source revision, relative display name, index state and digest. Catalog reads are generation-guarded against library status changes and remain distinct from ranked semantic results.
- Added a typed response regression for authenticated catalog rows. `xcrun swift test --package-path apps/macos/VIPDesktop --filter 'PersonalPreview|PersonalDiscoveryStateTests|LibraryPageStateTests|WorkspacePresentationTests'` passed 61 tests, 0 failures. `xcrun swift build --package-path apps/macos/VIPDesktop --product VIPDesktop` succeeded.
- A disposable debug app built from this source exposed all five destinations in AX and entered Library. Its legacy bridge child then exited (`processExited`) because the local debug launch had no configured production runtime; this is not production runtime evidence. No sources were enumerated, and no production backend or installed app was changed. Native GUI qualification remains pending.
- NUI-03/04 source-specific Filmstrip/Contact Sheet, Research/Focus integration, the remaining Figma matrix, and NUI-05 integrated native qualification remain in progress. No claims of visual parity or backend success are made from the root-shell observation alone.
