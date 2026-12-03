# ADR-010: T6 original-source playback admission

**Disposition:** ACCEPTED_WITH_LIMITATIONS_CONTINUE  
**Candidate base:** `137fb38de6527ddfda81a7fef52f3676560322a2`  
**Scope:** T6 native app integration only; no publication or canonical-repository write.

## Accepted boundaries

- Original-source playback is a distinct capability from cached contact sheets, filmstrips, hover scrubbing, and indexed candidate detail. Do not make the library depend on the archive disk when cached artifacts are available.
- The private GUI operation accepts only a bounded live candidate reference. Public search/detail and MCP results remain path-free.
- Report source bytes as verified at admission. AVPlayer opens the locator in a separate filesystem operation, so playback byte identity continuity is not established.
- Keep source access policy distinct from digest validity. The current discovery context carries manifest provenance but does not independently revalidate a current source-use policy at each playback request. This remains an explicit qualification limitation before use beyond the generated synthetic fixture.
- Do not add a custom media loader, duplicate source files, or weaken digest verification without demonstrated need. Full-file hashing is acceptable for this synthetic slice, runs in the Python subprocess off the UI thread, and is not an archive-scale performance claim.
- Playback time is inspection-only. H.264 synthetic rendering, missing-source refusal, and FFV1/MKV unsupported-format refusal were observed in the running app. Native PTS mapping and AVPlayer byte identity continuity remain unqualified.

## Implemented candidate semantics

The private bridge operation is named `source_playback`, separate from cached-preview terminology. Its result reports `source_verification_state=VERIFIED_AT_ADMISSION` and `playback_identity_continuity=NOT_ESTABLISHED`; it returns a local source locator only after live-reference, manifest and current digest checks. Cached preview availability stays a separate candidate field and is not implemented by this operation.

The first SwiftUI `VideoPlayer` implementation aborted in `_AVKit_SwiftUI` during Objective-C superclass metadata resolution. `AVPlayerView` in a small `NSViewRepresentable` rendered the generated H.264 fixture successfully.

## Required follow-up

- Add a synthetic test that changes/replaces the source after admission and before player consumption; do not claim AVPlayer consumes the verified bytes.
- Before claiming broader product readiness, qualify actual source-use policy integration and native PTS mapping.
- During consolidated bridge review, provide an independent current source-use policy check; digest verification alone is insufficient.
- Preserve P0 persistent-index metadata filtering and stored-vector similarity work while T6 qualification continues.
