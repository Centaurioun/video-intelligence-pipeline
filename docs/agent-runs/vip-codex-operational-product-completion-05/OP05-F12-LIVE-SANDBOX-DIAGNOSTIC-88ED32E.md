# OP05 F12 live synthetic sandbox diagnostic

**Campaign:** `VIP-CODEX-OPERATIONAL-PRODUCT-COMPLETION-05`

**Authority:** `VIP-CODEX-OP05-RUL-010`

**Candidate:** `88ed32eb2660c7e3e0cc2bdc7bd37b300fc6cca2`

**Tree:** `0e1aabefcd88386155793b6a29358188944f14bc`

**Parent:** `4c0095a69fa819ebc8ce88f8ea693689862f5f8f`

## Scope and method

This was a bounded generated-fixture launch to observe the current native app's sandbox state and UI behavior. A Debug SwiftUI app was built from the candidate and manually packaged with the candidate's app `Info.plist` and `VIPDesktop.entitlements`; it was ad-hoc signed for this local diagnostic. No source media, real media, model, provider, or external network operation was involved.

The packaged executable SHA-256 was `8902ed12bd5d4d62128815bd3fb8875bac007fca7d54c7a6d3e1da80f7d28925`. The entitlements source SHA-256 was `ca8927abc597916cf68d0936cac09b57090c0e9c144d3e0bb250fd9161674252`. `codesign --verify --deep --strict` succeeded. A live process query through `sandbox_check` returned `1`, measured as sandbox enforcement active for the launched app process.

The app's native window was visibly observed. Video Library and Index Manager each showed zero items and a permission-denied error. No helper process was observed during the attempt, and captured stdout/stderr were empty. The UI did not display a contact sheet, preview, or source result.

## Disposition

- `MEASURED`: strict code-signature verification succeeded; the live sandbox check returned active.
- `VISUALLY_OBSERVED`: native Video Library and Index Manager showed permission denied with no displayed items.
- Helper response, successful source admission, indexing, contact-sheet generation, cached-preview retrieval, bookmark persistence/restart, revocation handling, and in-app unauthorized-read refusal remain `NOT_OBSERVED`.
- Root cause of the permission denial is `NOT_OBSERVED`. This diagnostic does not establish an application defect, historical root cause, or successful F12 qualification.
- No project source was changed by this diagnostic. Only the diagnostic app process launched by this task was terminated; a separately running user app was left untouched.

The next F12 step is to establish the permitted user-selected/bookmark path through the current candidate and collect instrumentation at the bridge boundary before considering any source change. Do not promote this result to native product acceptance.
