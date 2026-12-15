# VIP-UI04-D6-RUL-121 — T10-A integration and inert B0 checkpoint

## Code-only integration

The two signed, reviewed, one-path T10-A candidates were integrated with normal signed merges into the designated D6 execution branch. Final execution HEAD: `44f08b24639469ee073474b6ebc4fb5ad6e9e777`; tree: `038dbe088a1f21a7979d09ae713a8682c238df43`. Merge parents are `f8a337b5919c1ef5f485ae346469f595c3ded02e` and `d7125e33e744302f174c8c883536cafc6c64c0ae`. Canonical `main`/`origin/main` stayed at `8b726fdb38835b808deddf6a654b22575abb3889`.

First-parent changes from the pre-integration checkpoint are exactly:

- `apps/macos/VIPDesktop/Tests/VIPDesktopTests/BridgeEnvelopeTests.swift`
- `tests/vip_fvs/unit/test_personal_local_library_session.py`

Accepted source production inputs match frozen T9 source `dbd74a99593c9ffa1d34419f22a549c67de37741`. Both candidate signatures and merge signatures were verified. Workspace verification passed with one external reference-pack integrity check `SKIPPED / NOT_OBSERVED` and source-authorization control `DISABLED_BY_OWNER`. Scoped Gitleaks over the integration commits found no matches. A broad historical no-Git scan found 27 pre-existing `generic-api-key` matches, retained as `UNTRIAGED`; no matched values are included here and nothing was cleaned up. The integration branch was local two commits ahead of its remote when this checkpoint was drafted; non-force publication/readback remain pending.

## T10-B0 evidence

Existing T6 worker `01a278b6-c6b4-7d93-89e0-07d4ea58cdd4` completed the inert read-only reconciliation on its preserved clean branch `codex/vip-ui04-d6-t10-a1-verify-20261215`, HEAD `9d60f59e3ab17ae6c10e88eb7c44719491010e71`, tree `62034ffd58429a733f1f62d8885c2bcf088e91d2`. It holds no write lease and is terminal/idle. No tests were rerun; no app, Bridge, fixture, model, provider, archive, VM or qualification authority was started or consumed.

Prior `NATIVE_SYNTHETIC_SOURCE_VISUAL_PASS` evidence is limited to mounted Library SOURCE image display and Next/Previous at PTS 0 and 1, timebase `1/30`. It does not establish aggregate search/ack, WINDOW, or A17-W acceptance. The screenshot was transient CUA output and no durable image was found. The preserved inspected fixture has two distinct 8×6 PNGs in `[0,2)` at `1/30`, not the requested ≥18 samples.

### Exact remaining technical blockers

1. **Media startup authority:** `src/vip_fvs/bridge.py:1173-1184` rejects a configured presentation when `authority is None` (`MEDIA_AUTHORITY_UNVERIFIED`); `bridge.py:1191` accepts authority only through explicit `_build_server` injection; `bridge.py:1415` CLI `main()` calls `_build_server(args)` without a provider. `VIPDesktopApp.swift:194-211` pairs config and expected digest, but that digest is integrity validation, not permission or verifier-issued capability. Do not add an alternate authority path until the Principal Architect adjudicates the minimum design.
2. **Host application-state isolation:** `VIPDesktopApp.swift:3936` constructs the mounted `DiscoveryModel` with `workspacePreferenceDefaults: .standard`; `WorkspacePresentation.swift:301-317` loads/saves the `vip.desktop.ui-preferences.v1` key through the supplied `UserDefaults`. `VIPDesktopApp.swift:194-211` forwards selected `PATH`, `TMPDIR`, locale, and offline environment values, not `HOME`. RUL-120 XCTest logs include failed Contacts/CoreData connection diagnostics; these do not prove VIPDesktop itself read or modified Contacts. Temporary HOME/TMPDIR or offline environment values do not establish OS isolation. No existing preferences were read or changed. The scope and containment of a future native synthetic launch remain unresolved.

## Minimum architecture alternatives for adjudication (no implementation)

- **Startup authority:** (A) preserve the current internal verifier and add only a child-local startup adapter that derives a verifier-issued media capability from an explicit local capability grant plus schema-validated configuration; bind the verified source/root identity and read/write purposes, keep roots explicit, and revalidate at use; or (B) accept an explicitly granted typed local capability object at the existing builder boundary, with a narrow CLI-to-child issuance/verification path that never treats config digest as permission. In either case, keep collection retention authority separate (ISS-008), avoid a daemon/custom IPC, and preserve independent read/write permission and offline behavior. Neither option is approved for implementation yet.
- **Host state:** (A) qualify with an already supported isolated macOS user/session and disposable per-user state, after verifying no access to existing preference, Contacts or protected roots; or (B) add a bounded qualification-only state adapter (including in-memory preference storage) and use a macOS OS-enforced sandbox/entitlement boundary with explicitly allowed fixture/cache/log roots and no Contacts capability. A separate app bundle ID or temporary environment variables alone is insufficient. The smallest viable boundary needs Principal Architect adjudication and evidence before B1.

The Principal Architect has held T10-B1 pending these two independent boundaries and requested a final inert B0 packet with exact source references, constraints, and viable alternatives. No owner action is identified. RUL-059/060 remain unresolved historical execution incidents: neither harm nor absence of historical side effects is inferred. No real media, model/provider, protected archive, production, canonical-main or Gate activity occurred.
