# ADR-011: T6 source-use policy and cached preview frontier

**Disposition:** ACCEPTED_WITH_LIMITATIONS_CONTINUE  
**Decision ID:** VIP-G02-ADR-011  
**Candidate base:** `137fb38de6527ddfda81a7fef52f3676560322a2`  
**Scope:** Continue synthetic T6 work; no publication or canonical-repository write.

## Ruling

- The reported native app milestone is accepted with limitations. AppKit `AVPlayerView` hosted through `NSViewRepresentable` is the accepted bounded correction for the observed SwiftUI `VideoPlayer` runtime crash. Keep the current SwiftUI architecture.
- The running app behavior remains Codex-reported, not independently inspected by the Architect. Source-byte continuity between admission and AVKit consumption remains unestablished.
- Before any future real-archive playback qualification, the private `source_playback` operation must consume a current source-use decision bound to source, operation and execution context. Use the existing policy mechanism where possible and add synthetic allow/deny/revocation/unavailable cases. A digest does not grant use permission.
- The canonical `src/vip_fvs/preview_cache.py` contract must be reused for revision/configuration identity, admission, safe handle resolution and file lifetime. The exact checkpoint file was absent from this connector-populated source snapshot; it was restored locally from exact checkpoint `137fb38de6527ddfda81a7fef52f3676560322a2` with its exact checkpoint unit tests.
- Advance generated cached contact-sheet and filmstrip behavior. Keep those artifacts available when source media is detached, and report requested visual offsets separately from native media timing.
- Keep T2d metadata filtering, T2c stored-vector similarity, and durable candidate preservation/integration as P0. No Owner authorization is inferred for GitHub publication or a new durable destination.

## Implementation evidence

The local candidate now adds `SOURCE_PLAYBACK` to Gate-0's existing policy-purpose mapping and checks one policy decision per playback request. The synthetic bridge integration reloads a local decision artifact per request and covers ALLOW, DENY, explicit revocation, missing policy, changed source bytes and stale refs after bridge restart. The current artifact is a synthetic local fixture and has no independent authenticity evidence; real-use authorization remains unqualified.

The source-only snapshot was missing the checkpoint's canonical `preview_cache.py` and its contract tests. Both files were restored from the exact pinned checkpoint by the read-only GitHub connector. A small local catalog now binds generated contact sheets and filmstrips to that canonical revision/configuration identity, opens only opaque handles with the canonical safe resolver, and returns bounded image data over the existing bridge. A generated six-second fixture was searched in the running native app; both layouts rendered after the source was detached. Their six displayed positions are explicitly requested offsets, not measured native PTS.

Focused local evidence: bridge and preview-cache tests passed (16 tests); Swift envelope tests passed (3 tests); `compileall`, Xcode Swift tests and the release build passed. The UI showed the cached contact sheet and filmstrip from the detached-source cache. The workflow selects both Python test paths. These are local synthetic results; no hosted run was triggered.

## Open limitations

- Independent review of the updated source and app remains pending.
- Playback TOCTOU continuity remains unestablished.
- The local synthetic policy file is a test seam, not an authenticated production policy service.
- The catalog and generated preview path do not yet have independent authentication or a current `CACHE_READ` policy provider. Synthetic preview generation requires explicit opt-in; no real source was processed.
- Contact-sheet and filmstrip metadata currently report six requested second offsets. This does not establish duration-aware sampling or native PTS mapping.
- A durable local source-only candidate copy and matching archive are preserved outside `/tmp`; no remote publication, canonical-history modification, hosted CI, real-media access or real-archive qualification is claimed.
