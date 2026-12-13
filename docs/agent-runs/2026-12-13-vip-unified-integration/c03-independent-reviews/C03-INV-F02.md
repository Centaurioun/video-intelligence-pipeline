# C03 Independent Review — F02 Capability Evidence and Context Binding

**Review base:** `0b05a9447904116b407142be100eb3bec0abfb23` (`2dd2d4fbd2843248cf6c08c601d79dd0d86f2db5`)
**Scope:** source-only review of the macOS Bridge capability state introduced in the frozen C03 implementation. No media, model, provider, or app operation was performed.
**Disposition:** **Finding substantiated as a state-transition/API defect; current production false-positive reachability is not observed.**

## Finding

`DiscoveryModel.recordPersonalLocalLibrarySearchAccepted()` promotes the configured startup authorization to `.operationallyAccepted` without requiring or validating a backend response, request identity, current context, or response status. The method body only checks that some startup configuration exists and copies it into the accepted case (`apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift:1047-1050`). Its only caller in the frozen source tree is the unit test (`rg` over `apps/macos/VIPDesktop/Sources` finds no production call); therefore a false accepted state is **constructible** by a same-module caller but is not shown to arise on the current production request path. The enum state is currently not rendered or consumed outside `startupSettings`/launch argument construction (`:1024-1025, :1058-1075`), which limits present user-visible impact.

The state is also not invalidated with startup context. `handleStartupSettingsChange()` changes `startupContextID`, invalidates presentation and clears query/library state, but never changes `personalLocalLibrarySearchCapability` (`:1115-1123`). In this snapshot, the settings observers that call this handler are for hybrid/video config paths (`:1020-1021`); the Personal Local authorization/model arguments are startup-only. So the demonstrated case is a global startup-context change, not a proven edit to the authorization itself. Whether unrelated retrieval config changes should invalidate this capability is an open contract question; the implementation nevertheless retains the accepted assertion across a context ID change. This does not prove stale authorization is used by the backend: the value supplies explicit startup args, and the backend independently reopens the authorization record and verifies its pinned digest and modality identity (`src/vip_fvs/bridge.py:835-888`; equivalent MCP path `src/vip_fvs/mcp_server.py:366-424`).

The UI's ordinary search response handler does bind accepted query presentation to request token, mode, startup context, and settings (`:1200-1231`), but it never calls the capability transition. This is a useful counterexample: current query presentation rejects stale completions, and no production call to the capability setter was found. The search handler is about discovery presentation, though; it does not repair the unguarded capability setter.

## Root cause and severity

The accepted state is modeled as a freely callable mutator over configuration instead of a conclusion derived from a validated, current backend receipt. Context identity is used to protect result presentation but is not part of the capability evidence or its invalidation path. **Severity: moderate (latent / P2):** no current production caller or UI exposure was found, and backend authorization validation remains independently fail-closed. If a future caller uses the method as intended by its name, it can record acceptance without proof and preserve that state across configuration-context changes.

## Counterexamples and refutation attempts

- **No configured authorization:** the setter returns without promotion (`:1048`); this refutes promotion from the unconfigured state.
- **Malformed/partial startup args:** the parser returns `.invalid` (`:49-86`) and that state has no `startupConfiguration` (`:100-105`); the setter therefore cannot promote it. Tests cover absent, partial, and malformed inputs (`BridgeEnvelopeTests.swift:303-340`).
- **Backend unavailable:** the unavailable setter records an error (`:1052-1055`), and its unit test confirms this state (`BridgeEnvelopeTests.swift:342-365`). However, the same test first calls the unguarded accepted setter with no backend interaction, demonstrating the core counterexample to evidence-backed acceptance.
- **Live request acceptance:** no source call to `recordPersonalLocalLibrarySearchAccepted` was found. Thus current runtime false acceptance via the ordinary bridge request path is **NOT OBSERVED**; claiming it currently occurs would overstate the evidence.
- **Backend authorization:** Bridge/MCP independently read the pinned record, compare its expected SHA-256, validate the bound modality identity, and reopen the authorized session (`bridge.py:850-888`, `mcp_server.py:393-424`). This refutes a claim that Swift's state mutator alone bypasses backend authorization.
- **Configuration changes:** `handleStartupSettingsChange` invalidates request/presentation state and rotates context ID but leaves capability state unchanged (`VIPDesktopApp.swift:1115-1123`). This directly supports stale-state retention.

## Minimal recommendation

Replace the no-argument acceptance mutator with a transition that requires a typed successful backend receipt bound to the exact request ID, startup context ID, and startup configuration (including authorization digest). Validate those values before promotion. On context-changing startup settings, clear prior acceptance back to `.configured(configuration)`; retain invalid/unavailable semantics where appropriate. Keep backend authorization checks as the authority for whether the operation may run.

## Regression tests to add

1. Configured startup arguments alone cannot produce `.operationallyAccepted`; promotion requires a successful receipt.
2. Error, malformed, mismatched-request, and stale-context receipts cannot promote capability.
3. A valid receipt promotes only the exact configuration/context it names.
4. A startup-settings context change demotes accepted to configured and rejects a late response from the old context.
5. Existing backend authorization digest and identity mismatch refusal remains covered at the Bridge/MCP boundary.

## Alternatives and tradeoffs

- **Remove the accepted enum case and setter until wired to a real response:** smallest immediate change and eliminates an unused misleading state, but postpones an explicit capability status model.
- **Keep the enum and receipt-bind transitions (recommended):** supports the intended status while making the evidence and invalidation conditions explicit; requires a small receipt type and focused tests.
- **Treat startup configuration as operational acceptance:** smallest code, but conflates “configured” with “backend accepted,” contradicting the existing separate enum cases and the test's stated distinction.

## Evidence limitations

This is static source review at the frozen base. No Xcode test suite or app was run. Repository search establishes no production call site in the inspected tree, not absence of dynamic/reflection-based invocation in all possible builds. No backend/provider/model/media behavior was exercised. This memo is an independent finding, not acceptance or certification.
