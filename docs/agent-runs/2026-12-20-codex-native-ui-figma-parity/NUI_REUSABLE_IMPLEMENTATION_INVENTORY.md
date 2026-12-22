# NUI reusable implementation inventory

Status is assessed from the original NUI worktree at local HEAD `8af2150fb06787e41d0cc92abbf7f5ca0ec573cc` plus its uncommitted changes. Reuse requires RC03 review and adaptation. Presence in source is not functional acceptance.

| Slice | NUI evidence | RC03 value | Caveat / witness |
|---|---|---|---|
| Shared five-destination `DiscoveryView` root | `VIPDesktopApp.swift`, `WorkspaceSection` | P4 shell and navigation reference | NUI root integration has independent audit concerns. Do not transplant wholesale; preserve RC03 single-owner lifecycle. |
| Authenticated personal-library catalog | `BridgeContracts.swift`, `LibraryWorkspaceViews.swift`, `PersonalLibraryManagement.swift` | P3 source-oriented catalog | Validate contracts against RC03 bridge and source revision identities. |
| Per-source `library_samples` paging | `PersonalLibraryManagement.swift`, Python library management service | P3 Filmstrip/Contact Sheet | Bounded pages (32 maximum); generation, manifest, occurrence and revision binding. Verify on RC03 contracts. |
| Chronological samples | Rational source-native PTS/timebase ordering in service | P3 temporal ordering | Preserve integer PTS and rational timebase. Never order by nominal FPS or semantic seconds. |
| Automatic visible-hit preview queue | `PersonalLibraryManagement.swift`, `PersonalDiscoveryHitView.swift` | P2 search previews and P3 shared image loading | Local code has bounded concurrency/cache estimates. Independent real-app acceptance was not established in NUI. RUL-493 reports RC03 generated previews. |
| Search response identity and inspector | `PersonalLibraryManagement.swift` | P2/P4 detail and candidate/source distinction | Reconcile candidate-local window versus whole-source context; validate stale selection and generation transitions. |
| Collections and index surfaces | `VIPDesktopApp.swift`, existing workspace views and bridge contracts | P4 destinations | Keep existing RC03 typed operations and authorization; do not introduce another model or bridge owner. |
| Preview tests and bridge envelopes | `VIPDesktopTests/*`, Python unit test | P2/P3 contract regression candidates | Tests are source evidence only. Port only tests that match RC03 wire contracts and fixtures. |

Architecturally incompatible or unverified slices include the NUI standalone generated fixture launch route, any duplicate model/bridge ownership, assumptions that all source frames are available, broad root switch without RC03 state ownership, and UI-only success claims without correlated backend receipts. See the separate provenance and qualification handoff documents before selecting code.
