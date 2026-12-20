# Unified Native Workspace Integration Decision

Status: architecture proposal under VIP-RUL-481. NUI-01 native GUI acceptance remains `NOT_OBSERVED` and is carried into integrated GUI qualification. This document does not authorize production activation, provider/model use, real-media access, or protected index mutation.

## Decision

Mount the existing five-destination `DiscoveryView` as the sole application root in normal production mode. Keep one `DiscoveryModel`, one `PythonBridge`, and one model owner for the lifetime of the app. The current `VIPDesktopApp.body` selects a standalone `PersonalLibraryManagementView` whenever the bundle has `VIPDiscoveryWorkspace`; that makes the five-destination shell unreachable in production. Remove this root-level fork only as part of the coordinated integration implementation, after backend ownership and state transfer are explicit.

The destinations remain AI Search, Video Library, Collections, Index Manager, and Settings. The Library destination composes two distinct data surfaces: a source catalog backed by metadata-only `media_catalog` and a personal library search panel backed by typed `library_*` operations. A catalog page must never imply semantic ranking or archive-wide coverage. A personal search result must retain its generation, occurrence, source revision, window and source-native timing identities.

Filmstrip and Contact Sheet use source-scoped verified sample data for the selected library and generation. They do not derive images from the metadata catalog and do not trigger inference or indexing. The NUI-01 visible-result preview queue is reused for personal search hits; the catalog's contact-sheet metadata state remains a distinct availability signal.

## Ownership and state

- `DiscoveryModel` remains the single `@StateObject` and owner of bridge startup configuration, section navigation, search state, collection state, index status and workspace preferences.
- Extract a typed personal-library client/adapter from `PersonalLibraryManagementView`'s `manageLibrary` call path. Adapt `library_list`, `library_status`, `library_search`, `library_create`, `library_relink`, `library_index`, `library_retry`, `library_cancel`, and `library_playback` without routing them through generic AI search.
- Keep the personal-library search results and preview scheduler as Library-owned presentation state. Switching library or generation invalidates stale hits, tasks and cache; navigating between destinations does not construct a second bridge or model owner.
- Keep Collections mutations on existing typed, identity-bound collection operations. Keep Index Manager status and reconciliation behavior under current fail-closed authorization. Settings continue to update the same startup settings object and invalidate outstanding request ownership when configuration changes.
- Preserve existing MCP service and owner lifecycle. UI adapters do not create an independent model owner or expand MCP scopes.

## Dependency-aware implementation package

1. **Root and lifecycle:** mount the five-destination shell in normal production mode and retain its one-model lifecycle. Add a root-selection regression for both production workspace configuration and debug fixture mode.
2. **Typed Library composition:** adapt current personal-library management/search operations into the shared Library destination; keep metadata catalog and ranked search in separate sections with separate status and scope disclosure.
3. **Verified visual surfaces:** add genuine selected-source Filmstrip and Contact Sheet rows from verified manifests and sample identities; reuse the current automatic preview mechanism for result cards; preserve unavailable/error distinctions and stale-generation cancellation.
4. **Figma parity matrix:** reconcile the 30 inventoried frames against the shared five-destination shell, including layouts, display modes, theme, inspector, lifecycle, empty/error/partial states and minimum-window Research states. Capture a real app screenshot for each materially distinct integrated state.
5. **Integrated qualification:** run focused regressions, exercise search, playback, collection retention, indexing controls and preferences through the unified root, then perform the deferred NUI-01 GUI witnesses (automatic previews, concurrency/cancellation, stale generation, errors and no inference/reindex). Keep generated and production evidence separate.

## Integration risks and gates

- The current `PersonalLibraryManagementView` owns selection, busy state, detail, cache and playback locally. Integration needs a deliberate state owner so root navigation does not reset valid work unexpectedly or retain stale generation data.
- The current production workspace branch uses an 800×620 minimum, while the design workspace uses a 900×620 minimum. The integrated root should use the 900×620 design minimum and validate the compact 900×620 Research frame.
- Library metadata catalog and personal-library index results currently report different scope models. Keep each response contract and disclosure explicit; do not merge counts or claim archive coverage.
- Current preview memory accounting reserves 6 MiB for three outstanding decoded images (2 MiB each) and 10 MiB for the shared cache, for a 16 MiB estimated aggregate. Integrated verification must confirm no additional retained-image copy defeats that budget.
- Native GUI preview behavior remains pending until the integrated runtime provides an authenticated populated generated library. The standalone fixture harness is parked per RUL-481; preserve its existing failure evidence and do not repeat that campaign.

## Source mapping observed

- Root switch and shared navigation: `VIPDesktopApp.swift` (`VIPDesktopApp.body`, `DiscoveryView`, `WorkspaceSection`).
- Metadata catalog: `DiscoveryModel.loadLibraryCatalog` and `media_catalog` contract.
- Personal library search and visible preview integration: `PersonalLibraryManagement.swift` and `PersonalDiscoveryHitView.swift`.
- Collections and index status: `DiscoveryModel.loadCollections` / `loadIndexManager` and the existing workspace views.
- Workspace presentation persistence and minimum size: `WorkspacePresentation.swift` and `WorkspacePreferenceStore`.

