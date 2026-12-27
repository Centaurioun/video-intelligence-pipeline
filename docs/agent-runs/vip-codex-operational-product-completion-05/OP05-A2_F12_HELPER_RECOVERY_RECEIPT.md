# OP05-A2 F12 Helper Recovery Receipt

**Campaign:** `VIP-CODEX-OPERATIONAL-PRODUCT-COMPLETION-05`
**Lane:** `OP05-A2`
**Authority:** `VIP-CODEX-OP05-RUL-005` (bounded independent synthetic helper/startup diagnosis)
**Disposition:** `INCOMPLETE — controlled native reproduction blocked during workspace authorization; original helper EOF cause NOT_OBSERVED`

## Candidate and lane identity

- Project: `video-intelligence-pipeline`
- Branch: `codex/op05-a2-f12-helper-recovery`
- Worktree: isolated A2 lane worktree (private temporary path omitted)
- Starting HEAD: `8f8652e1db7a41df3ea2dcda396955a0394cc2f1`
- Starting tree: `08bce791e5ef287010df9828f95d79a4dbe8d7e7`
- Parent: `91a25c7886d79f3048f86292a107048e10e9e36d`
- Worktree was clean at start. No F12 source or test file was changed.
- The OP05-A receipt and worktree were not modified.

## Preserved diagnosis and client error classification

The prior lane’s observations remain distinct: its first `processExited` was EOF before a bridge response; its later UI text was the Swift `BridgeError.invalidArguments` localized description. Current source shows that `index_manager` allows and requires an empty argument set in both Swift and Python, and the Index Manager call sends `{}`. Python’s `BRIDGE_ARGUMENTS_INVALID` is a structured error code; the UI text itself is emitted by the Swift client.

Therefore the later text is classified as a client-side `BridgeError.invalidArguments`, not evidence that Python returned `BRIDGE_ARGUMENTS_INVALID`. Static source identifies possible Swift throw paths in launch configuration and request encoding; the exact throw site for the earlier UI observation remains `NOT_OBSERVED`. With the current Index Manager arguments, request-encoding validation should accept `{}`.

## A2 controlled reproduction attempt

- Built the candidate app from the A2 worktree into private temporary build scratch using the existing Python 3.13.18 environment. `codesign --verify --deep --strict` passed for the ad-hoc signed temporary app. App Sandbox, app-scope bookmark, and user-selected read/write entitlements were present. This was not release signing or installation.
- Copied the previously generated-only workspace to a new private temporary location. It contains a generated clip, its manifests, an index directory, and no configured model references. The active workspace runtime target remained `2a6410f37ccb-2783bdb122e7`. No media or raw logs were copied into Git.
- **Incomplete setup attempt:** launched the app with ephemeral preferences but without manifest or index arguments, then authorized the copied workspace and opened Index Manager. The UI displayed `processExited`. Because the manifest and index settings were empty, this is invalid setup and is not evidence for the prior fully configured helper EOF.
- The Python Environment picker was opened and authorized the existing local `.venv`, but inspection showed the copied workspace’s `config/python-executable` still pointed to its original older app bundle and its digest was unchanged. No runtime pointer change was made in that workspace.
- **Complete settings attempt:** launched a fresh app instance with the copied workspace, generated manifest, index directory, and source manifest explicitly supplied. The app became unresponsive during the workspace authorization action; the CUA server timed out and accessibility state could not be recovered. Only that temporary A2 app process was terminated. The app never produced an observable Index Manager result in this attempt.

## Evidence and limits

| Observation | Evidence class | Limit |
|---|---|---|
| Candidate build and app entitlement presence | `MEASURED` | Ad-hoc temporary app only; no release signing or install. |
| Generated fixture copy identity and model count | `MEASURED` | Generated-only fixture copy; no source or preview operation completed. |
| Incomplete-settings app showed `processExited` | `VISUALLY_OBSERVED` | Manifest and index settings were empty; not a valid reproduction of the prior complete setup. |
| Complete-settings app authorization action timed out; app UI became unresponsive | `VISUALLY_OBSERVED` | No helper response, stderr, or final authorization state was observable. |
| Existing local crash reports include Python processes faulting in macOS App Sandbox initialization | `MEASURED` | They predate or cannot be correlated to the A2 app child; they do not establish the cause of either prior UI observation. |
| Recent unified-log query returned two VIPDesktop `AppSandbox` initialization messages and no matching denial/exec detail | `MEASURED` | No Python/helper event or denial was captured in that query. |
| Original prior-candidate helper EOF cause | `NOT_OBSERVED` | No valid complete-settings A2 helper launch yielded attributable child stderr or response. |
| Exact Swift throw site for the later `invalidArguments` | `NOT_OBSERVED` | The UI error class is Swift-generated; the earlier launch settings/environment were not fully captured. |

## M1 scope boundary

The Co-Owner’s new note reports that the preserved M1 report identifies a prior-candidate App Sandbox issue in `src/vip_fvs/preview_cache.py` and seven sibling root-traversal call sites. That historical lead is not current-candidate reproduction evidence. The Co-Owner scope confirmation is pending. No preview-cache or sibling-module source was changed, and no M1 reproduction was completed in this lane.

## Remaining status

- No F12 source or test change was justified.
- No protected or Owner media, model/provider/network activity, signing for release, installation, PR #569 change, canonical-main change, CodeScene run, or shared-register change occurred.
- The complete-settings native startup route, helper stderr/exit cause, generated indexing/contact-sheet/filmstrip, and source immutability across a completed read remain `NOT_OBSERVED`.
- The workspace authorization picker timeout prevented completing this A2 reproduction. The M1 correction remains blocked pending Co-Owner scope confirmation.
