# VIP Discovery RC02 — Supplemental Evidence Closure Packet (`VIP-RUL-459`)

- **Disposition:** **`RC02_GENERATED_QUALIFIED — EVIDENCE_CLOSURE_COMPLETE_WITH_BOUNDED_EC02_PARTIAL`**
  *(Operational acceptance `RC02_PERSONAL_LOCAL_OPERATIONAL_ACCEPTED` is **NOT** claimed and remains separately gated under held `SWARM-Q5`.)*
- **Frozen RC02 Candidate (Supersedes `521996a39`):**
  - **Branch:** `antigravity/vip-rc02-implementation-20261220` (`HEAD == origin`)
  - **Commit SHA:** **`5c5c1dbdc52589ea3c9f91c337c92557c3375043`** *(includes bounded `P-E2` UI integration)*
  - **Tree SHA:** **`2628f82bf8435fbc0e201d5b1b39ab5b87e4c5eb`**
  - **Signature:** `Good "git" signature for 86323645+Centaurioun@users.noreply.github.com with RSA key SHA256:krasL3b0r/WLfZR85fBc7b8d3yMEs9qScDYfS5wN0+A`
- **Docs Branch:** `antigravity/vip-reliability-correctness-scale-20261219` *(prior packet `RC02_GENERATED_QUALIFICATION_PACKET.md` was committed at `6a88aa8763ffc9ebf41813954a65554d140537f7`; this packet records the updated head)*

---

## `EC-01` through `EC-06` Evidence Closure Matrix

| Item | Status | Candidate | Verification Method & Evidence Location | Remaining Limitations |
|---|---|---|---|---|
| **`EC-01` — Actual Integrated Runtime Provenance** | **`PASS`** | `5c5c1dbdc` | Built allowlisted runtime release **`5c5c1dbdc525-2628f82bf843`** directly from committed Git objects (`scripts/vip_runtime/build_release.py`). Executed `verify_release_startup(release, py)` (`-I -B`): **`PASS`** (strictly binds `vip_fvs.bridge` and `vip_fvs.mcp_server` inside release tree). Manifest SHA-256: `3ed2a98f031e584b8e9cfc6129f6a2ffbc08b9f60ab054e28bbaff768cc68343`. | Live operational workspace activation remains held under `SWARM-Q5`. |
| **`EC-02` — Native Generated GUI Qualification** | **`PARTIAL`** | `5c5c1dbdc` | Added bounded **`P-E2`** (`b5394dfbf` → `5c5c1dbdc`): `PersonalDiscoveryHitView` & `PersonalDiscoveryResults` now render optional `NSImage` previews across `.gallery`/`.discovery`/`.research` with `"Source preview unavailable"` fallback and `"Save"` button; `PersonalLibraryManagementView` adds `PersonalPreviewCache` (invalidated on library/generation change and `.onDisappear`), `formatSavedCollectionReference`, and compact `Collections` section (`loadCollections`, `openCollection`, `Save Selected Hit`). Verified via `swift test`: **`375 executed, 7 skipped, 0 failures`** and `swift build -c release`: **`Build complete (15.73s)`**. | `DiscoveryModel.mediaExchange` is `private` in `VIPDesktopApp.swift` and `DiscoveryModel` lacks a `collectionError` field (outside `P-E2`'s 4-file scope), so live preview-image fetching from `PersonalLibraryManagementView` remains fallback-only until a follow-up `VIPDesktopApp.swift` wiring pass. Interactive live GUI launch (`SWARM-Q5`) was not executed. |
| **`EC-03` — Independent Executable IPC Qualification** | **`PASS`** | `5c5c1dbdc` | Fresh independent non-authoring subagent (`d2cb0869-6268-4589-bb5c-4a3b3efd45d2`) executed all 6 suites read-only against `5c5c1dbdc` (`test_personal_model_guardian_concurrent.py`, `test_personal_delivery_recovery.py`, `test_personal_model_guardian.py`, `test_personal_model_controller.py`, `test_personal_library_jobs.py`, `test_rc02_end_to_end_generated.py`): **`84 passed in 39.32s`** (`exit 0`). | `VIP-AUD-B003` mid-MPS `SIGKILL` orphan remains bounded by `OWNER_ORPHAN_LOCK_BUSY` fail-closed refusal. |
| **`EC-04` — Runtime Activation/Rollback Consistency** | **`PASS`** | `5c5c1dbdc` | Fresh independent non-authoring subagent (`d2cb0869`) executed `test_vip_runtime_activation.py`, `test_vip_runtime_resolver.py`, `test_vip_runtime_build_release.py` against `5c5c1dbdc`: **`26 passed in 1.96s`** (`exit 0`). Interrupted two-step `current`/`runtime.json` updates fail closed at `launch.verify_delivery()` and recover idempotently via `rollback_release()`. | Individual update steps are atomic (`fsync`+`os.replace`+dir `fsync`); multi-file updates are crash-recoverable fail-closed rather than a single OS transaction. |
| **`EC-05` — Audit Register Correction** | **`PASS`** | `5c5c1dbdc` | Reconciled all **52** original PR #390 findings (`A001`–`A015` = 15, `B001`–`B013` = 13, `C001`–`C010` = 10, `D001`–`D014` = 14) with **exact 1:1 non-overlapping dispositions** below. Resolved `A011`/`A012` as `OPEN_LIMITATION` (local-trust hygiene). Kept `RCS-17` (archive throughput) and `RCS-18` (semantic retrieval accuracy) strictly **outside** the 52-finding count. | Evidence tier explicitly distinguished: static inspection vs. executed generated tests vs. unobserved operational claims. |
| **`EC-06` — Durable Candidate Custody** | **`PASS`** | `5c5c1dbdc` | Private (`chmod 700`), versioned, non-operational custody directory **`<USER_HOME>/VIP-Candidates/vip-rc02-5c5c1dbdc/`** (strictly outside `/tmp` and operational workspace). `codesign --verify --deep --strict --verbose=2`: `valid on disk`, `satisfies its Designated Requirement`. Stale docs-branch SHA corrected above. | Installed RC01 app and Candidate 05 remain untouched. |

### Exact Durable Custody Paths & Checksums (`<USER_HOME>/VIP-Candidates/vip-rc02-5c5c1dbdc/`)
- **Runtime release:** `runtime/releases/rc02-5c5c1dbdc/` (release ID `5c5c1dbdc525-2628f82bf843`)
  - `release-manifest.json`: `3ed2a98f031e584b8e9cfc6129f6a2ffbc08b9f60ab054e28bbaff768cc68343`
- **Signed Release app:** `app/VIPDesktop.app`
  - `Contents/MacOS/VIPDesktop`: `d60a0382908875dac34e4759fa1d593fdac484e574339374a148b4032ed05bc2`
  - `Contents/Info.plist`: `dc25a5ae6d38eec020a00b9862ea7ec740048a4070dbb5eb4b66ca26f4cf2b31`
  - `Contents/_CodeSignature/CodeResources`: `6686de10a28a2fe11b36cbb86dcbacc827cfc4ea116b4dabf1845e5aee629e9b`
- **Checksums file:** `CUSTODY_MANIFEST.sha256`

---

## Corrected 52-Finding Disposition Summary (`EC-05` — Exact Sum = 52)

- **`CLOSED_VERIFIED` (Executed generated tests / verified code): 35**
  `A001`, `A002`, `A004`, `A005`, `A006`, `A009`, `A010`, `A013`, `A014`, `A015`, `B001`, `B002`, `B004`, `B005`, `B007`, `B009`, `B012`, `B013`, `C001`, `C003`, `C004`, `C005`, `C006`, `C007`, `C008`, `D001`, `D002`, `D003`, `D004`, `D005`, `D008`, `D010`, `D011`, `D013`, `D014`
- **`PARTIALLY_REMEDIATED` (Bounded RC02 fix; remaining UI/ops edge tracked): 6**
  `A003`, `B006`, `B008`, `B010`, `D007`, `D009`
- **`OPEN_LIMITATION` (Retained local-trust / platform / signing boundary): 7**
  `A007`, `A008` (intentional lockfile split — no-op), `A011`, `A012`, `B003` (mid-MPS `SIGKILL` orphan fails closed), `B011` (host RSS excludes MPS driver memory), `D006` (local ad-hoc codesign only)
- **`DEFERRED_WITH_AUTHORITY` (Post-RC02 `Wave G` / optional polish): 4**
  `C002` (512-frame / `1 GiB` cap), `C009` (MKV/double-Lanczos perf; `DECODE_TIMEOUT` & AVKit fixed in RC02), `C010` (manifest/record/artifact caps), `D012` (extended GUI polish beyond C05)
- **Sum check:** `35 + 6 + 7 + 4 = 52` (exact 1:1 coverage of `A001`–`A015`, `B001`–`B013`, `C001`–`C010`, `D001`–`D014`).
- **Outside the 52-finding count (`NOT_OBSERVED`):** `RCS-17` (~400h archive throughput) and `RCS-18` (bilingual `EN`/`TR` semantic retrieval accuracy).
