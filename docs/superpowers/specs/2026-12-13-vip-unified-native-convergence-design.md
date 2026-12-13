# VIP Unified Native Convergence Design (C02)

Status: **Draft for binding Principal Architect approval; no implementation authority**
Task: `UNI-H3-C02`
Authority: `VIP-EX-025`, continued by `VIP-EX-026`
Accepted implementation baseline: `a25fca9bac54bb41f1e9c49a4b8f6b371f6781d2`
Tree: `3fd4c95316a3b6a72ca6ac048c5bdceca0765cca`
Parent: `a9ec4107642e70f7caa020fc7fb009af870a1377` (E02)

## 1. Purpose and decision boundary

Converge the accepted R279 Personal Local aggregate retrieval behavior and accepted N4 Discover presentation into one macOS application path. This packet freezes architecture and implementation boundaries only. It authorizes no product-source changes, runtime launch, model/provider activity, source-media access, Gate promotion, or operational qualification. A04 and C03–C05 remain held until the Architect accepts this packet and issues their finite leases.

The exact adopted baseline is B02 above. Its 11 N4 postimages, 26 accepted R279 product blobs, and E02 postimages are frozen inputs. The accepted Git adoption proves path/tree compatibility only; combined compilation, semantic compatibility, and operation qualification remain `NOT_OBSERVED`.

## 2. Existing accepted composition to preserve

The adopted N4 shell is `VIPDesktopApp` → `DiscoveryView` → `WorkspaceSection.search` (`Discover`) and its existing `searchWorkspace` composition. N4's `WorkspacePresentation`, adaptive layout, focus, result selection, and inspector behavior remain the sole permanent Discover presentation. Keep the Library, Collections, Index & System, and Settings routes. Keep the R279 UI-independent retrieval contracts and its standalone tests.

R279's `PersonalLocalDiscoveryModel` and `PersonalLocalDiscoveryView` currently form a separate presentation/client seam. They are accepted standalone behavior and test fixtures, not a second permanent application shell, process, or player. C05 must route accepted typed Personal Local results into the adopted Discover workspace and retire duplicate permanent ownership only after the unified path is proven. Do not delete or weaken the standalone contract tests to make integration easier.

## 3. Single ownership model

After convergence there is exactly one owner for each live concern:

| Concern | Sole owner | Contract |
|---|---|---|
| Root window and navigation | `VIPDesktopApp` / `DiscoveryView` | Existing N4 routes; Discover is the search route |
| Query admission, identity, cancellation, and stale-result rejection | `DiscoveryModel` (or a C02-approved extracted collaborator owned by it) | One monotonically changing request identity plus startup-context identity; all route/mode/query-context changes invalidate prior results |
| Python process and serialized stdin/stdout | One app-owned `PythonBridge` | One process per immutable startup configuration; requests remain serialized; no second bridge for Personal Local |
| Personal Local DTO parsing | One passive adapter/decoder used by the shared model | Decode operation-specific payload after common envelope; preserve exact evidence fields |
| Playback and AVPlayer lifetime | `DiscoveryModel` | One `AVPlayer?` and one `PlaybackPresentationOwner`; stop/replace is centralized |
| Presentation | N4 `Discover` route | R279 results are rendered in the shared results/detail area; no second permanent screen or parallel player |

An extracted type is permitted only if it remains a collaborator under the single owner and does not create a second independently mutable authority. No SwiftUI view starts or terminates the Python process directly.

## 4. Route and view composition

Freeze these route semantics:

1. `.search` retains the user-visible title `Discover` and N4 workspace layout/focus/inspector composition.
2. Existing R279 retrieval mode is represented as a capability-backed mode within Discover, not as another top-level route. The entry point may be a segmented mode selector or equivalent existing control, subject to preserving all accepted N4 navigation and layout behavior.
3. Personal Local query entry and accepted result cards appear in the existing Discover search/results/detail composition. The existing N4 candidate list/detail remains available for its supported retrieval modes.
4. Library remains manifest browsing; it must continue to say browsing does not execute semantic search. Collection and index-manager actions retain their current operations and permission/capability messaging.
5. Unsupported Personal Local capability is shown as unavailable with a stable reason. Never silently fall back to a different mode, local reranking, generated authorization, or a permissive default.

Proposed view seam (names are design-level; C03/C04 freeze exact declarations after Architect acceptance):

```swift
struct DiscoveryWorkspaceView: View {
    @ObservedObject var model: DiscoveryModel
    var body: some View // N4 layout + one mode selector + shared results/inspector
}

struct PersonalLocalResultPresentation: View {
    let hit: PersonalLocalSearchHit
    let playbackAvailable: Bool
    let onSelect: (PersonalLocalSearchHit) -> Void
    let onPlayOriginal: (PersonalLocalSearchHit) -> Void
}
```

The result view is passive: it cannot construct or persist authorization, create a query lease, call PythonBridge, own an AVPlayer, or infer permission from a hit.

## 5. Transport: envelope versus operation payload

The bridge uses a common newline-delimited JSON transport. The logical common envelope is (`protocol_version`, `request_id`, `status`, optional `error_code`), but the current Swift `BridgeEnvelope` embeds legacy `BridgeResult` and `PythonBridge.exchange()` decodes that shape. Aggregate responses must not depend on successful decoding of those legacy optional fields. C03 must separate raw common-envelope validation from operation-specific payload decoding, retaining the existing decoder behavior for legacy operations. Do not flatten Personal Local result fields into the broad optional-field `BridgeResult` and then treat absent fields as success.

The existing Python aggregate search response carries `operation: "personal-local-library-search"`, `query_id`, `snapshot_sha256`, `query_sha256`, `compatibility_sha256`, and typed `hits`; each hit includes generation/revision and row identity, occurrence and source revision identity, source hash, integer stream and PTS bounds, rational timebase numerator/denominator, evidence class, policy/processor receipts, and binding eligibility. Decode this payload into the accepted `PersonalLocalSearchResponse` only after checking the common envelope status, protocol version, request ID, and operation discriminator.

Freeze typed bridge calls (adapter-facing signatures):

```swift
@MainActor
protocol PersonalLocalDiscoveryClient {
    func searchPersonalLocalLibrary(query: String, topK: Int) async throws -> PersonalLocalSearchResponse
    func playOriginalSource(occurrenceID: String, sourceRevisionID: String) async throws -> PersonalLocalPlaybackResponse
}
```

This accepted protocol already exists in R279 and remains the only Personal Local client seam. C03 supplies the concrete adapter over the one `PythonBridge` and the existing operation names/payloads; C04 supplies passive DTO/view integration. Neither task changes Python wire semantics absent a separately accepted discrepancy.

Common envelope acceptance requires: supported protocol version; response `request_id` exactly equals the submitted request ID; and envelope status is recognized. For successful aggregate responses, the operation-specific raw result must exist and its `operation` discriminator must match before decoding into `PersonalLocalSearchResponse`. Mismatch, duplicate JSON keys, wrong type, missing required identity, or unknown successful payload fails closed and clears only the current request's result with an explicit unavailable/error state. Legacy operations continue through their current typed `BridgeResult` path.

## 6. Capability admission and six trusted aggregate startup settings

Aggregate Personal Local search is admitted only when all six trusted startup inputs are present and validate as one immutable configuration:

1. authorization record path;
2. expected authorization-record SHA-256;
3. model root;
4. model revision;
5. model weights SHA-256;
6. processor digest.

These values are the exact six `personal_local_library_*` startup arguments currently consumed by `_open_personal_local_library_search_from_transport_args` in `src/vip_fvs/bridge.py`. The authorized session record supplies/binds the aggregate snapshot identity. Values must originate from the existing trusted startup configuration path; UI text fields, a search hit, or a prior response cannot mint or widen them. The Python startup path must continue its existing full preflight and cross-binding checks. The capability matrix is:

| Capability | Required state | UI behavior |
|---|---|---|
| Existing synthetic retrieval | Existing valid synthetic startup profile | Preserve current modes and statuses |
| Personal Local aggregate search | All six trusted values valid; manifest/model/snapshot and authorization bindings pass startup checks | Enable Personal Local query mode |
| Personal Local source playback | Search hit has unique verified `(occurrence_id, source_revision_id)` and bridge resolves that exact pair with preserved custody | Enable original playback action |
| Ambiguous/unverified occurrence | Missing, multiple, changed, or unverified exact occurrence/revision | Keep hit displayable as evidence; disable source binding/playback |
| Missing/invalid aggregate startup capability | Any required value missing or a binding check fails | Search unavailable; no fallback and no generated authorization |
| Index mutation/reconciliation | Existing separate trusted synthetic recovery authorization only | Preserve existing explicit capability state; search authority never implies mutation authority |

The six settings are process-startup scoped. A change invalidates query, selection, preview, and playback identities before a new process configuration can be used. Never modify auth/snapshot files to make admission pass.

## 7. Query identity, snapshot binding, stale responses, and draining

For every accepted submission the shared owner captures `(requestID, startupContextID, submittedQueryDigest, capability/configuration identity)`. It verifies response query digest against the submitted query and requires nonempty query, snapshot, and compatibility identities for success/no-match responses. Swift field-presence checks do not independently verify that a snapshot is authorized. The verified Python backend remains authoritative: it binds the result query ID to the consumed lease and checks snapshot, compatibility, submitted-query digest, and result count against the authorized session. UI must preserve these identities unchanged and may not create a second authorization or invent an expected-snapshot startup handshake. The model then checks that request/context/configuration identities are current before publishing hits. A response arriving after a new query, startup-setting change, mode change, route identity change, or shutdown is discarded. Stale callbacks cannot clear `isWorking` or state belonging to a newer operation.

Invalidating presentation identity and draining work are different operations. The existing serial PythonBridge must finish or explicitly cancel the active request before another request can use that live process context. Do not report drained merely because a Swift `Task` was cancelled or its response ignored. A → B → A settings/mode transitions must not let the first A operation regain authority because the visible value matches again. Retain the operation's ownership token through actual completion/drain for success, failure, stale, and duplicate responses. Process replacement sequence: close admission → invalidate presentation identity → await active exchange completion/cancellation acknowledgement → stop and join child process → clear stream buffers and old configuration → start the new immutable configuration → reopen admission. Bounded shutdown has a finite timeout; if child exit is not observed, report a blocked bridge and do not start a competing process.

Searching another route must not secretly create parallel bridge instances. Navigation may proceed only according to existing `WorkspaceInteractionPolicy`; when a capability change requires teardown, the model owns the transition and reports its state.

## 8. Exact source occurrence/revision and temporal evidence

An accepted hit remains evidence, not authority. Preserve `generation_id`, `revision_id`, `row_id`, `expected_ordinal`, `window_fingerprint`, `occurrence_id`, `source_revision_id`, `source_sha256`, `stream_index`, `start_pts`, `end_pts_exclusive`, `timebase_num`, `timebase_den`, `evidence_class`, binding eligibility, policy, and processor receipt. Do not convert integer PTS to floating-point seconds for identity, selection, or source resolution.

Playback request uses the exact unique `(occurrence_id, source_revision_id)` pair from the hit. The Python `source_identity_playback` operation already accepts optional `source_revision_id`, but the current Swift `PythonBridge.sourceIdentityPlayback(occurrenceID:)` sends only the occurrence. C03 must change its typed call to require and transmit both values; it must not invoke the operation with occurrence alone for Personal Local results. The bridge re-resolves the pair against the current manifest and verifies source identity, revision, custody, and locator before returning a path. If revision or occurrence changed, identity is ambiguous, or path is unavailable, reject playback. Show semantic/model time only as approximate context; native PTS/timebase is the exact source coordinate. No edit boundary or frame accuracy is inferred.

The shared player displays original-source playback. Selection changes pause and clear the previous player before binding a new one. Preview/artifact state remains bound to its existing source/revision/request identity and cannot overwrite original playback state.

## 9. Startup, operation, drain, and player lifecycle

1. App creates one `DiscoveryModel`; model owns one `PythonBridge`, one active operation registry, and one player.
2. On an eligible request, model snapshots trusted startup settings, validates capability, allocates request ID and operation kind, then asks bridge to start/reuse exactly that configuration.
3. Bridge serializes one request and returns raw envelope bytes. Typed adapter validates common envelope and decodes operation payload.
4. Model validates request/context/query/snapshot identities; only then updates presentation state.
5. On mode/config change, model closes admission and invalidates identities. It waits for actual bridge operation completion before process restart.
6. On result/source selection, model pauses and clears old player; exact source-resolution intent is requested only for an eligible pair. One verified response creates one AVPlayer and assigns one owner token.
7. On app shutdown, model stops admitting operations, awaits/drains current exchange up to the finite bound, then terminates and joins the child process and pauses/releases the player. Timeout is an explicit blocked state.

## 10. Implementation decomposition and compile dependencies

The adopted target currently compiles the presentation and `VIPDesktopApp.swift` sources together in the same desktop target. `PersonalLocalDiscoveryModel.swift` and `PersonalLocalDiscoveryViews.swift` are already in the accepted baseline. Exact build-system file membership must be rechecked at A04 before code; do not assume adding a file is automatic.

| Task | Proposed ownership (subject to A04 exact lease) | Depends on | Compile relationship |
|---|---|---|---|
| C03 transport/lifecycle | `VIPDesktopApp.swift` bridge/model seams and the C02-named adapter file if needed; focused bridge/model tests | A04, frozen C02 interface | Defines concrete adapter and any shared operation registry first. C04 imports these declarations; it cannot independently invent matching signatures. |
| C04 passive presentation/result contract | `PersonalLocalDiscoveryModel.swift`, `PersonalLocalDiscoveryViews.swift`, exact assigned tests | A04, frozen C02 interface | Can compile only after C03's public/internal adapter declarations are fixed. Parallel source edits are allowed only if C03 interface is already frozen and path-disjoint; integration/test verification remains serialized. |
| C05 single-shell integration | `VIPDesktopApp.swift`, shared Discover composition and assigned integration tests | C03 and C04 accepted | Final composition/integration owner; remove duplicate permanent authority only here after unified tests prove behavior. |

No temporary stubs or false defaults are allowed to make parallel files compile. First freeze a compile-valid shared interface, then permit disjoint implementation. If actual project membership or symbols differ from this source-bound description, stop at that boundary and request a narrow C02 amendment rather than silently expanding the contract.

## 11. Focused acceptance tests and assertions

Existing tests remain intact. The following additions/assertions are required under C03–C05 leases:

1. **Envelope contract:** valid common envelope + Personal Local discriminator decodes; wrong protocol, request ID, operation, duplicate JSON key, missing payload field, malformed type, and unknown successful operation reject closed.
2. **Capability matrix:** all six values valid enables aggregate search; each missing/malformed/mismatched value disables it; no synthetic fallback, authorization generation, or mutation capability gain.
3. **Query identity:** exact submitted query digest and nonempty query/snapshot/compatibility identity required for `OK` and `NO_MATCH`; Python backend tests/contract prove query lease, authorized snapshot and compatibility binding. Swift must not claim it independently verifies an expected authorized snapshot; mismatched query or missing identity publishes no hit.
4. **Stale response:** response from old request, context, mode, or startup configuration cannot change results, `isWorking`, status, selection, or player for current request.
5. **Drain:** cancellation/invalidation is not reported as drain until the serialized exchange completes or child exit is observed; a timed-out child prevents a second process from starting.
6. **Exact playback:** hit with unique occurrence/revision emits both IDs in the `source_identity_playback` arguments; ambiguous pair emits no request; returned response must match both IDs, verified occurrence state and preserved custody; revision mismatch/unavailable locator creates no player.
7. **Temporal evidence:** PTS integers, exclusive end, rational timebase, stream attribution, source hash, evidence class and provenance survive decode/display unchanged; no float-roundtrip or inferred cut boundary.
8. **Single ownership:** one app model, bridge/process, operation authority and AVPlayer; route switches do not instantiate duplicates; old R279 standalone tests still compile/pass.
9. **N4 preservation:** existing routes, Discover title, adaptive layouts, focus and inspector behavior remain; Library remains browsing-only; accepted selection/preview and player-owner protections stay effective.
10. **Failure truthfulness:** unsupported or partially configured state renders unavailable with reason and does not claim runtime/model/media qualification.

Use deterministic unit tests for state/decoder behavior and target build tests for compile integration. No real media, provider, model load, GUI acceptance, or production operation is implied by these tests.

## 12. Lease and successor proposal

After Architect design approval, issue A04 as a finite convergence ownership record bound to this exact design digest and adopted B02 SHA/tree. A04 must name one integration owner, exact per-task exclusive file sets, exact base SHA/tree, test entrypoints, allowed runtime (model-free Swift/Xcode tests only), and close conditions. Shared `VIPDesktopApp.swift` ownership is serialized: C03 first for bridge/model seam, then C05 for shell composition; C04 may proceed independently only after signatures are frozen and no shared path collision exists.

Proposed sequence: A04 binding → C03 adapter/operation lifecycle contract → C04 passive DTO/view integration against frozen interface → C05 one Discover shell integration and duplicate-owner removal → focused Swift test/build verification → Architect review. Refill unrelated READY tasks where dependencies permit; do not create artificial work.

No worker is claimed available at this point. The previously inspected native creation API rejected its one authorized exact-base creation call with `invalid arguments`; the prepared exact-R attachment did not switch native CWD. Therefore no fresh native worker has a verified project/worktree/base binding for C02. Direct design preparation is expressly released by EX-025/026; ask Architect to decide dispatch or direct-writer exceptions for implementation rather than substituting subagents or an unbound session.

## 13. Design review record (six-cycle refinement)

1. **Problem framing:** two accepted implementations currently provide separate route/model/player ownership; simply copying source files does not create a functioning combined desktop path.
2. **Constraints:** preserve N4 behavior and R279 evidence/security contracts; no Python changes; one shell/bridge/operation owner/player; exact B02 baseline; source rights and model/media remain held.
3. **Alternatives:** (A) retain two complete flows in separate routes — rejected because it leaves duplicate permanent state/process/player and fails the unified-app objective; (B) replace N4 with Personal Local UI — rejected because it discards accepted presentation behavior; (C) make N4 Discover the sole shell and adapt Personal Local DTO/operations into its owner — selected because it preserves both accepted contracts while making ownership singular.
4. **Failure/adversarial review:** malformed/wrong-operation envelopes, stale responses after config/mode change, delayed process exit, aggregate snapshot mismatch, duplicate/ambiguous occurrence, revision drift, and player replacement all fail closed with no inferred authority.
5. **Boundary review:** startup capability comes only from trusted six-field configuration; query authorization remains separate from mutation; no local reranking; PTS stays integer/rational; no media processing or production claim.
6. **Self-review:** source signatures are mapped to accepted files, compile ordering is explicit, test assertions are falsifiable, exact base is frozen, and residual build-system membership / actual runtime behavior are marked for A04 or later verification. The Python dispatch accepts both `search_personal_local` and `search_personal_local_library`; C03 must select and freeze one operation spelling by matching the actual accepted R279 transport/tests. Swift currently exposes no Personal Local search method, `BridgeEnvelope` embeds legacy `BridgeResult` and `PythonBridge.exchange()` decodes it, and the source identity playback method omits revision. These are explicit C03 adapter gaps. C03 must preserve legacy operations and independently decode the aggregate result; it must send the exact revision ID for aggregate playback. Backend snapshot/compatibility/query binding remains authoritative.

## 14. Approval requested

Please approve or amend this C02 design and its implementation boundaries. Specifically confirm the N4 Discover sole-shell composition, six-field aggregate admission, common-envelope/typed-payload split, query/drain ownership, C03-before-C04 compile dependency, C05 integration ownership, focused test contract, and proposed A04 lease structure. Until binding approval and exact A04 lease are issued, C03–C05 remain held and no product source is modified.
