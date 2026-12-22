# VIP-RUL-560 installation readiness and final delivery checkpoint

**Goal:** `ACTIVE_INCOMPLETE — FINAL_DELIVERY_FRONTIER`
**Disposition:** RUL-560 accepts the independent code review and authorizes this consolidated readiness work. Production activation remains held pending this checkpoint's Architect acceptance.
**Candidate:** signed commit `363b38f47ac9e451f3688810f03851a14c1a6976`, tree `c8bb8c07593946a794b5783d48e8c571d28f1e2a`.

## NQ01–NQ11 dispositions

These are the final bounded dispositions under RUL-558 and RUL-560. “Accepted” refers to the specific observed or Architect-accepted behavior; it does not imply complete Figma parity or unobserved failure-state coverage.

| Requirement | Disposition | Boundary / remaining limitation |
|---|---|---|
| NQ01 Gallery | `ACCEPTED — authentic Gallery browsing and automatic cached previews` | Full six-source composition and exact visual parity are not established. Cached entries from an older implementation have uncertain provenance; see reversible handling below. |
| NQ02 Filmstrip | `ACCEPTED — authentic per-source browsing` | Exact Figma layout and every paging/hover state are not established. |
| NQ03 Contact Sheet | `ACCEPTED — authentic browsing` | Full 30-frame visual parity and all edge-state presentation are not established. |
| NQ04 Discover | `ACCEPTED — bounded real semantic query evidence and Desktop/MCP parity` | English 10/10 result identity and source-native temporal identity matched; Turkish parity was observed. Scores match only at the displayed three-decimal precision. No raw floating-point equality claim. No claim for every query state or corpus. |
| NQ05 Research | `ACCEPTED WITH LIMITATION` | Research navigation and transitions accepted; selected-sample previews remain partial/unavailable for some whole-source samples. |
| NQ06 Focus | `ACCEPTED — navigation behavior` | Exact visual parity and every Figma state are not established. |
| NQ07 Playback | `ACCEPTED AS WITNESSED — original source playback` | This does not assert frame-accurate edit boundaries or exact semantic timestamp-to-frame equivalence. Source PTS and rational timebase remain authoritative. |
| NQ08 Collections | `ACCEPTED — collection save and retrieval` | Do not broaden this to unobserved cold-restart durability or every stale-source case. Existing user collection data is preserved by the verified rollback snapshot. |
| NQ09 Library/index/runtime | `ACCEPTED FOR OBSERVED EXISTING LIBRARIES; candidate preflight passed` | Rollback custody includes both libraries: `ballet-samples` 8 sources/77 windows and `ballet` 87/411. The latter was preserved, not reprocessed in the latest qualification. No reindex occurred. |
| NQ10 Layout/preferences | `PARTIAL` | Compact, inspector-closed, light, minimum-size, and complete preference persistence visual states are not all evidenced against Figma. |
| NQ11 Preview/lifecycle | `ACCEPTED WITH LIMITATION` | Normal app/model-owner shutdown was observed. The timestamp-directed preview fallback was removed and independently reviewed. Some Research previews remain unavailable; full resource/performance qualification is not claimed. |

Historical Python suite discrepancy remains documented: the latest full `tests/vip_fvs` evidence is not green and was not rerun for this focused correction. The correction's two focused tests passed locally; Architect review inspected the published diff and test but did not independently rerun them. One non-blocking test-hygiene note (explicitly close generated registry/job-store handles) remains; RUL-560 says not to rebuild the production candidate for that alone.

## Authoritative Figma coverage (30 frames)

All 30 authoritative node IDs remain registered in `FIGMA_TRACEABILITY.md`. RUL-558 accepts the listed authentic functional interactions but explicitly says full 30-frame visual parity was not fully observed. No pixel-parity claim is made.

| Figma nodes | Coverage disposition |
|---|---|
| `15:335`, `15:466`, `16:334`, `17:702` | Authentic Gallery/Filmstrip/Contact Sheet browsing accepted. Exact composition, sizing and visual parity not established. |
| `15:702`, `15:821`, `21:557`, `21:710`, `21:873`, `21:1034`, `21:1195`, `23:677`, `23:776`, `24:749` | Discover behavior and real-query parity accepted for bounded observed queries. Pending, empty, partial, unavailable and terminal-error visual states are not all established. |
| `15:920`, `17:457`, `17:796`, `19:519` | Research transitions accepted; selected-sample preview remains partial. Exact composition and all sample states not established. |
| `15:1095`, `17:633`, `21:1320`, `24:814` | Focus navigation accepted where observed. Exact timestamp-specific Figma content, minimum-size comparison and full visual parity not established. |
| `15:1163`, `17:702` | Contact-sheet selection/inspector behavior accepted where observed. Hover-specific visual parity is not claimed. |
| `15:1303`, `15:1434`, `15:1558`, `16:508`, `16:609` | Theme, compact/closed inspector, lifecycle and settings/runtime states are not all visually qualified against their exact frames. |
| `16:427` | Collection save/retrieval behavior accepted; cold-restart visual state and exact composition not established. |
| `19:727` | Original source playback accepted as witnessed; exact frame-level design/timing parity not claimed. |

Node `17:702` appears in the original inventory as a Contact Sheet frame; it is covered in the first and fifth rows for its distinct documented design/behavior aspects. Existing per-frame details and deviations are preserved in `FIGMA_TRACEABILITY.md`.

## Corrected production candidate provenance

- Source commit/tree: `363b38f47ac9e451f3688810f03851a14c1a6976` / `c8bb8c07593946a794b5783d48e8c571d28f1e2a`.
- Commit signature: verified; remote campaign branch matched the signed commit at RUL-560 review. PR #396 is OPEN / DRAFT.
- Runtime release: `363b38f47ac9-c8bb8c075939`; runtime manifest SHA-256 `24eea788bef30c1d49601ad9b8672e7a25a0a00fe0743c968e7b0cc7b850a75d`.
- Application bundle ID: `org.centaurioun.vip.local-discovery`.
- Operational workspace embedded in candidate: `~/VIP-Discovery`.
- App executable SHA-256: `8e8570a94ef0697a9386e0afe8d4498f78013183cd8b1a29dee421c5d76cbd23`.
- Candidate bundle signature is ad-hoc; strict deep code-signature verification passed. Delivery manifest/runtime verification passed against the candidate's matching release. Candidate is prepared locally and has not been installed or activated.
- RUL-560 independently reviewed the exact published source diff and accepted the correction: a failed timestamp-directed extraction no longer falls back to an untimed first frame; unavailable remains unavailable. The regression ensures the untimed extraction is not attempted.

## Rollback custody and reversibility

The complete local snapshot is `~/VIP-Discovery-Backups/pre-rc03-20261222`, outside Git. Its private inventory receipt is `ROLLBACK_CUSTODY_INVENTORY.json` (SHA-256 `dadeeca0033c08ae85fdcaa9b77dbfc771f0090db889305a84c9f881bcf3df9`; host-local). Copy integrity was verified for the workspace (1,687 file/symlink entries), installed RC02 app, both preference plists, and the existing Codex config. The copy contains both registered library identities and the active RC02 runtime pointer. The historical pre-RC02 backup remains preserved but is incomplete relative to current state because it does not contain the second live library.

No restore has been performed. Before activation, re-verify snapshot receipt and source/target inventory identities, and confirm no live writer/SQLite sidecar is present. For rollback, stop only the uniquely identified VIP candidate through its normal app Quit path, preserve the candidate and logs, then restore the app/workspace/configuration from the verified snapshot using a staged copy and identity checks. Do not overwrite or delete the snapshot, original media, or authenticated index generations.

### Preview-cache handling

RC03 uses `preview-cache` under the configured index root. Some cached preview derivatives created under the previous implementation could theoretically include a first-frame image incorrectly attributed to a requested timestamp; no such occurrence was demonstrated. Preserve all existing cache bytes and metadata. Do not bulk-delete or rewrite cache entries and do not modify authenticated indexes. At installation preflight, retain a verified copy/snapshot of the cache as part of the already verified workspace rollback custody. On activation, the corrected implementation must fail closed for timestamp extraction failures. If an entry is later positively identified as suspect, first record its exact path/hash and preserve a byte-identical quarantine copy outside the active cache; only then may that single entry be made unavailable through a reversible, same-filesystem rename, with a receipt. Never perform that targeted action without a concrete identity and no active writer. If identity is uncertain, leave the entry intact and report the uncertainty.

## Controlled installation and post-install acceptance

This is the proposed procedure after Architect acceptance; no activation is authorized by this report alone.

1. Confirm the exact candidate source commit/tree, runtime release/manifest and app executable hashes above. Verify signature, bundle ID, embedded production workspace and runtime delivery pins again.
2. Reconfirm the complete rollback snapshot is readable and matches the recorded inventories; confirm both registered libraries and current runtime pointer are present. Preserve preferences and Codex MCP configuration.
3. Verify only the intended VIP app/model owner is inactive before making the application replacement. Do not target absent or unrelated PID values; identify a live candidate by bundle ID, executable path and workspace before any normal Quit operation.
4. Stage the candidate under a new path in `~/Applications`, verify the staged bytes and signature, then atomically place it as `~/Applications/VIP Discovery.app` while retaining the existing RC02 app and snapshot for rollback. Do not change the RC02 workspace, runtime pointer, MCP configuration or indexes during staging.
5. Launch the installed app normally, check its bundle ID and runtime/workspace receipt, verify existing library and collection visibility without reindexing, and verify MCP remains connected to the intended local library. Check the corrected preview behavior and normal shutdown. Do not submit additional semantic queries or start another model-owner lifetime without a new binding ruling; current allowance is exhausted.
6. If any check fails, use the staged rollback procedure above. Preserve failure receipts and candidate artifacts. Do not force-kill processes or modify canonical main.

## State and boundaries

The installed RC02 application has not been changed or activated. Original media, indexes, collections, preferences, unrelated clients and Antigravity remain preserved. No private videos, model weights, credentials, indexes, raw personal query text or sensitive local evidence are included in Git. The existing untracked `apps/macos/VIPDesktop/.build/` remains untouched. Canonical `main` remains observational only. Goal closure requires the exact Architect-issued `VIP-RC03-GOAL-COMPLETE` token.
