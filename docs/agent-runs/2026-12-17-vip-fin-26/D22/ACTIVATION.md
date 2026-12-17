# VIP-FIN-26 D22 activation and composition provenance

- **State:** `IMPLEMENTATION_ACTIVE` under VIP-RUL-211/212 delegated release.
- **D22 branch:** `codex/vipfin26-d22-20261217`.
- **Initial signed composition:** `fc8b6fd39aa06af452d0d6c6c4570db24579aac4`, parents A21 acceptance `0746f00887bace676626c219fad8a5f1c4693253` and accepted D21-C1 implementation `874a5b815ca75a14bc853cc3787f4cffdaf37bbf`.
- **D21 accepted implementation:** `874a5b815ca75a14bc853cc3787f4cffdaf37bbf`, tree `84c928121ec87a8926bf221e1c4111c584f22a54`.
- **D21 acceptance and corrected consumer contract:** `bd08fb060c6b69bfb5c55868665fd51f334a0f19`; D22 consumes contract v1.1.0, bridge protocol 1. The historical `05cc4fc5714d1a5a65eefe252d2f5627c4d77bb7` provenance is superseded.
- **A21 accepted implementation and lifecycle:** `92782d8d1d4ca57a4aedb106da282d59c8c54a44`.
- **A21 acceptance record:** [ACCEPTANCE.md](../A21/ACCEPTANCE.md). It records A21 `COMPONENT_VERIFIED` and SA21/VA21 `SATISFIED`.
- **D21 acceptance record:** [RECEIPT.md](../D21/RECEIPT.md). It records D21 `COMPONENT_VERIFIED` and BD21 `SATISFIED`.
- **D22 handoff status:** `DEVELOPMENT_HANDOFF_READY`; contract version remains `1.1.0`. This is a readiness/provenance update; no Bridge interface or semantic change.
- **Transferred obligation:** D13 UI refresh remains in D22 scope.
- **Exclusive ownership:** one D22 Swift composition writer owns `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift` and D22 journey coverage in `MediaWorkspaceIntegrationTests.swift` and `PersonalLocalDiscoveryTests.swift`. Shared contract/type changes must remain within assigned D22 ownership and be coordinated before editing.

## Scope and verification boundary

D22 implements the generated, model-free native journey from discovery through inspect, save, reopen, and authorized seek; it covers stale responses after context switches and the transferred refresh behavior. Tests must exercise reachable UI actions rather than only model methods.

No protected EG2 runtime, real media, model/provider activity, production operation, Gate promotion, or canonical-main integration is authorized. Existing B12/F11 operational holds remain unchanged. The A21 acceptance is generated component evidence; it does not establish real-media or operational qualification.
