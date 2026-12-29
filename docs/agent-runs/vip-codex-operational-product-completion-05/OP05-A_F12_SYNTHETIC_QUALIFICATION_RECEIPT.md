# OP05-A F12 Synthetic Qualification Receipt

**Campaign:** `VIP-CODEX-OPERATIONAL-PRODUCT-COMPLETION-05`
**Lane:** `OP05-A`
**Disposition:** `INCOMPLETE — live helper integration blocked; cached preview qualification NOT_OBSERVED`
**Authority:** `VIP-CODEX-OP05-RUL-001` (synthetic F12 post-fix qualification only)

## Candidate and lane identity

- Project: `video-intelligence-pipeline`
- Branch: `codex/op05-a-f12-live`
- Worktree: dedicated lane worktree (the assigned branch was initially unbound; it was attached without changing the primary checkout)
- Base and final source HEAD: `2a6410f37ccb8f8da165106559bbc77a34d4fc83`
- Source tree: `2783bdb122e7f32275ded9688bf34947054abee3`
- Tree remained clean apart from this lane receipt. No source fix was made.
- `origin/main` observed at `6fd926cbeae016047fdaf4d3acd2397c49795fed`. The lane branch had no upstream ref at initial verification; after the receipt commit was pushed, the local and remote lane tips were both `c02a0216bfe15c24bd59ca9a921401e48296cd61`.

## Observed evidence

| Area | Result | Evidence class and limit |
|---|---|---|
| App Sandbox package | Release app built in private temporary scratch. `codesign --verify --deep --strict` passed. App entitlements contained `com.apple.security.app-sandbox`, `com.apple.security.files.bookmarks.app-scope`, and `com.apple.security.files.user-selected.read-write`. The embedded helper carried App Sandbox plus inherited sandbox entitlements. Signature was ad-hoc. | `MEASURED`; packaging and entitlement presence only, no release-signing claim. |
| Live app confinement | The exact built app launched with `sandbox_check(pid, nil, 0) == 1`. | `MEASURED`; establishes the app process was sandboxed, not that every requested file operation succeeded. |
| User-selected bookmark and restart | In the native UI, a generated-only source folder was selected in the file panel and the app displayed it as authorized. After the app process was restarted, the configured folder path remained visible. | `VISUALLY_OBSERVED`; this establishes preference/configuration persistence. A live file read after restart was not established. |
| Stale/revoked bookmark behavior | `SecurityScopedAccessTests` covered persisted bookmarks, stale refresh, revocation, and playback lease lifecycle. | `MEASURED` unit evidence; OS-level revocation through the live app was `NOT_OBSERVED`. |
| Generated video | A synthetic H.264 clip was generated in private temporary storage (160×120, 3 seconds, `1/1000` timebase). A generated-only fixture already present in temporary qualification storage was also inspected. The existing fixture clip’s post-run SHA-256 matched its manifest-recorded digest. | `MEASURED`; generated sources only. No media or digest was added to Git. |
| Workspace/helper startup | Selecting the existing generated workspace, manifest, index folder, source folder, and installed Python environment in the sandboxed UI reached the Index Manager, but status failed first with `processExited`, then with `The bridge request arguments do not match this operation` after the temporary runtime pointer was directed at the bundled environment. The generated fixture’s original runtime pointer was restored afterward. | `MEASURED` failure; helper compatibility is not qualified. No model/provider activity occurred. |
| Cached contact sheet / filmstrip | Search did not become available and no `AXImage` or successful cached preview was observed. | `NOT_OBSERVED`; this run does not establish or clear the M1 contact-sheet lead. |
| Unauthorized filesystem refusal | `sandbox_check` confirmed the app process sandbox. A path-specific check returned the same result for selected and unselected paths and was not treated as a valid access test. No in-app unauthorized read attempt was completed. | `NOT_OBSERVED`. |
| Source immutability | Generated fixture clip digest matched the manifest-recorded digest after the run; no indexing or preview operation completed against it. | `MEASURED` post-run identity comparison; not an end-to-end immutability test during indexing. |

The Campaign04 M1 contact-sheet report itself was not present under the candidate’s `docs/agent-runs/vip-antigravity-operational-completion-04/`; that directory contained only the consolidated authorization packet and P0 reconciliation receipt. The prior note therefore could not be compared against a bound M1 raw trace in this lane.

## Focused verification

Commands ran with the installed Xcode Swift 6.4.4 toolchain and existing Python 3.13.18 environment. Scratch/build/test outputs stayed outside the repository.

| Command | Result |
|---|---|
| `xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path <lane-temp> --filter SecurityScopedAccessTests` | 7 passed, 0 failed |
| `xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path <lane-temp> --filter W06IsolationAndWorkspaceTests` | 10 passed, 0 failed |
| `xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path <lane-temp> --filter MediaImageCacheTests` | 12 passed, 0 failed |
| `PYTHONPATH=experiments:src:. <installed-python> -B -m pytest -q -p no:cacheprovider tests/vip_fvs/integration/test_local_preview_real_tools_generated.py tests/vip_fvs/integration/test_preview_fixture_cli.py` | 21 passed |

These checks cover component behavior and generated preview CLI behavior. They do not establish the blocked native bridge/helper route or live `CONTACT_SHEET` rendering.

## Scope boundary and remaining blockers

- No protected or Owner media was opened. No provider/model/network request, model download, production/release signing, installation, PR #569 change, shared register change, canonical-main change, or CodeScene run occurred.
- No F12-only fix was justified: the native helper request failed before the contact-sheet path could be exercised, so a cached preview defect was not isolated.
- Required follow-up evidence remains: valid sandboxed helper startup/status; generated-media indexing through that helper; live cached contact-sheet and filmstrip rendering; cold restart followed by actual access through the persisted bookmark; stale/revoked live failure; and an in-app unselected-path refusal plus source digest comparison across completed read operations.
- App release readiness and F12 qualification are not accepted by this receipt.
