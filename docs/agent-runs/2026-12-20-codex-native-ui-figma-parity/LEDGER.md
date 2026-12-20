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
