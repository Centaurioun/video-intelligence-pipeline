# VIP Discovery RC02 Product Delivery Ledger

- **Date:** 2026-12-20
- **Campaign:** VIP Discovery RC02 Product Delivery (`antigravity/vip-rc02-product-delivery`)
- **Terminal Disposition:** `RC02_PERSONAL_LOCAL_OPERATIONAL_ACCEPTED — INSTALLED_AND_READY_FOR_DAILY_USE`
- **Branch:** `antigravity/vip-rc02-product-delivery`
- **Base Commit:** `eb4b47d9a929acbd6732334e42093befdbe7df80` (tree `7e7c9cbd22d7192bd26279c12612c9845069e92e`)
- **Draft PR:** `#392` targeting `antigravity/vip-rc02-implementation-20261220` (remains Draft; not merged into canonical `main`)
- **Frozen Operational Candidate & Activated Runtime:** `31695f19fe82-d34f7857bbe7` (code commit `31695f19fe828d1a9f43cbaedbc62ced56cca104`, tree `d34f7857bbe7ace8767cce68ecf520a5f982a883`, `310/310` custody manifest files verified)

---

## 1. Signed Engineering & Delivery Checkpoints

| Checkpoint | Commit SHA | Tree SHA | Scope |
| --- | --- | --- | --- |
| Base | `eb4b47d9a929acbd6732334e42093befdbe7df80` | `7e7c9cbd22d7192bd26279c12612c9845069e92e` | RC02 implementation base (`P-E3`) |
| A1–A4 | `9c92e2e49e0af85a4484dba038e1888164321be2` | `aa6fc1277705231eccbba6e610620f3e4c8b017e` | Stage A lifecycle, collections, preview, playback & challenger boundary fixes |
| A5 | `93572fdedff4958a161bcee03db846b7b31925ba` | `e4c3b624db8225afdca9774abbf6186d32fd9c4e` | Preview sink `OrderedVideoFrame.frame_id` and `window_fingerprint` resolution |
| A6 | `b86b91d9a3425251560d489ba3aae6be9e2bda7d` | `c1dedd184de799f6f1fb10c9c494799f6131c7cf` | `library_cancel` state-transition ordering (`CANCELLING` before aborting in-flight embed) |
| A6-bis | `31695f19fe828d1a9f43cbaedbc62ced56cca104` | `d34f7857bbe7ace8767cce68ecf520a5f982a883` | Controller `CANCELED` code acceptance during `library_cancel` completion |
| Stage A–B Docs | `9b91282527141520bd6074ea160366a4550624d0` | `09cf32da0dfa7e7e3e7f91e4e2faff2ac4e90c7a` | Stage A–B ledger/handoff checkpoint prior to Owner-authorized host quiescence |

---

## 2. Stage Completion Summary

### Stage A — Engineering Remediation, Verification & Independent Review: **PASS**
- **Remediated Defects:** `A1`–`A6` and `A6-bis` (covering `PersonalCollectionWorkspace` lifecycle/shutdown cleanup, bridge collections & `HitKey` contract alignment, on-demand bounded preview extraction & strict `MediaScope`/`MediaSample` wire compatibility, playback `relative_path` resolution, preview sink metadata resolution, and `library_cancel` state-transition/status handling).
- **Gate 1 (Automated Verification):**
  - `32/32` primary, challenger, and end-to-end tests passed.
  - `105/105` related Python tests passed.
  - `377/377` Swift tests passed.
- **Gate 2 (Independent Non-Author Review):** **PASS**.

### Stage B — Generated Functional Native GUI Qualification & Candidate Freeze: **PASS**
- **Native GUI Qualification (`W01`–`W06`):** Passed on an isolated generated library (search & Gallery/Discovery/Research layout switching, authentic bounded previews, collection persistence across restart, original-source playback & fail-closed rejection, indexing/cancellation/error handling, and clean `Cmd-Q` shutdown with socket/lock release).
- **Release Hook Inaccessibility Checks:** `0` static matches for qualification hooks in the Release binary; `3/3` launcher fail-closed checks passed.
- **Signed Operational Candidate Freeze:** Candidate `31695f19fe82-d34f7857bbe7` frozen with strict ad-hoc signature and `310/310` custody manifest files verified.

### Owner-Authorized Quiescence & Stage C — Bounded Real Local Operational Qualification: **PASS**
- **Graceful Quiescence:** Under explicit Owner authorization, a minimal graceful disconnect of the prior `personal_delivery mcp` attachment allowed the prior owner to shut down normally via its idle lifecycle (no `SIGKILL`, no lock deletion, no unrelated application termination). Verified `0` VIP processes, absent `owner.sock`, and free `attachments` and `actual-pilot-mps.lock` locks before proceeding.
- **Isolated Qualification on Approved 8-Video Sample Library (Reusing Authenticated 77-Window Generation):**
  - Pre-inference checks passed (strictly signed app, validated release manifest & dependency pins, offline containment via `sandbox-exec` + `HF_HUB_OFFLINE=1` + `TRANSFORMERS_OFFLINE=1`, local model revision present, free global MPS lock, `8/8` source pre-SHA-256 verified).
  - Authenticated sample library opened automatically (`8` sources, `77` windows, `0` excluded).
  - Unchanged-library `library_index` completed in `<1s` with `0` unnecessary embeddings and `0` rebuilds.
  - English and Turkish natural-language queries returned ranked hits across Discovery, Gallery, and Research layouts while preserving selection and generation across layout switches with `0` extra queries.
  - On-demand source-derived previews rendered as bounded JPEGs (`<= 40,960` B) with verified generation/PTS/timebase attribution.
  - Original-source video playback mounted live `AVPlayer` controls cleanly without modifying source media.
  - Saved collection persisted cleanly across app restart (`collection_seek_request` verified `AUTHORIZED_AT_RESOLUTION_TIME`).
  - Single-owner Desktop + `personal-mcp` consistency passed with `0` competing owners: `10/10` exact ordered hit identities, exact temporal fields, and `max_abs_score_diff = 0.0`.
  - Clean `Cmd-Q` and idle owner shutdown verified (`0` `AttributeError`, `0` `Traceback`, free locks, absent `owner.sock`, `8/8` original sources byte-identical).
- **Budget Used in Stage C:** `1` model-owner lifetime | `10` real text queries | `0` rebuilds.

### Stage D — Safe Installation & Atomic Activation: **PASS**
- **Pre-Activation Custody & Guarded Sidecar Cleanup:** Re-verified rollback backup (`~/VIP-Discovery-Backups/pre-rc02-20261220/`, `24/24` manifest OK) and candidate custody (`310/310` OK). Removed two stale empty SQLite WAL/SHM sidecar files (`0`-byte WAL and `32` KB SHM from earlier read-only inspection) from the live sealed generation only after confirming `0` open file handles and verifying `index.sqlite` and `vectors.f32` SHA-256 digests matched `seal-receipt.json`.
- **Atomic Runtime Activation:** Staged and atomically activated release `31695f19fe82-d34f7857bbe7` at `~/VIP-Discovery/runtime/current` via `activate_release`, retaining prior releases `d63a8e726186-7ed9a9a3f78b` and `a2fe43f053f5-9010e2fd5d8b` plus `~/VIP-Discovery/config/runtime.json.bak` and updating `delivery_pins.manifest`. Read-only verification via the activated release confirmed `completed_generation_with_inventory` returned `COMPLETE` (`8` sources, `77` windows, `0` WAL sidecars recreated).
- **Atomic App Installation & Preferences:** Atomically installed strictly ad-hoc signed `~/Applications/VIP Discovery.app` (`CFBundleIdentifier = org.centaurioun.vip.local-discovery`, `0` fixture hook string matches) via sibling swap, re-verified strict `codesign`, preserved user UI preferences across both domains, and left `~/.codex/config.toml` untouched.
- **Budget Used in Stage D:** `0` model-owner lifetimes | `0` real text queries | `0` rebuilds.

### Stage E — Installed Product Acceptance: **PASS**
- **Normal User-Facing Entry Point:** Launched `~/Applications/VIP Discovery.app` through the normal macOS entry point (`open -a`) with zero environment overrides, zero terminal backend startup, zero development-checkout fallback, and zero qualification hooks.
- **Verified Installed End-to-End Capabilities:**
  - Active RC02 runtime `31695f19fe82-d34f7857bbe7` verified in live process provenance with offline containment (`HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`).
  - Authenticated `8`-source / `77`-window sample library opened automatically (`0` rebuilds).
  - English and Turkish natural-language search returned ranked hits across Discovery, Gallery, and Research layouts with selection preserved across layout switches (`0` extra queries).
  - Authentic source-derived bounded JPEG previews (`<= 40,960` B) materialized and rendered with generation/PTS/timebase attribution; original-source `AVPlayer` playback opened cleanly.
  - Installed `personal-mcp` (via `~/.codex/config.toml` `[mcp_servers.vip_discovery]` command pointing to `~/VIP-Discovery/runtime/current/launchers/vip-runtime.sh personal-mcp`) shared the exact same single model owner (`0` competing owners) and matched installed GUI top hits `4/4` across English and Turkish queries before exiting cleanly on EOF.
  - Saved collection persisted cleanly across full `Cmd-Q` shutdown #1 and full cold-start relaunch #2 (`open -a`), followed by clean `Cmd-Q` shutdown #2 (`0` `AttributeError`, `0` `Traceback`, `0` WAL sidecars recreated, final host quiescence verified).
  - Post-acceptance integrity passed: `8/8` original sample sources byte-identical, `~/.codex/config.toml` untouched, `~/Applications/VIP Discovery.app` strict `codesign` PASS, rollback backup `24/24 OK`, candidate custody `310/310 OK`.
- **Budget Used in Stage E:** `2` model-owner lifetimes (initial session + cold-start relaunch) | `8` real text queries (`4` GUI + `4` MCP) | `0` rebuilds.

---

## 3. Cumulative Real Operational Budget Ledger (Stage C + Stage E)

| Resource | Authorized Total | Stage C Used | Stage D Used | Stage E Used | Cumulative Used | Remaining |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Model-owner lifetimes | 3 | 1 | 0 | 2 | **3 / 3** | 0 |
| Real text queries | 24 | 10 | 0 | 8 | **18 / 24** | 6 |
| Full library rebuilds | 1 | 0 | 0 | 0 | **0 / 1** | 1 |
| Concurrent model owners | 1 | 1 | 0 | 1 | **1 / 1** | — |

---

## 4. Explicit Scope Boundaries & Remaining Limitations

- **Personal Local Operational Scope Only:** Acceptance applies strictly to ordinary personal local use on the verified 8-video sample library. It does **not** establish 400-hour archive-scale readiness or general archive-scale qualification.
- **Bilingual Execution vs. Formal Retrieval Study:** Turkish and English natural-language query execution is verified operationally across Desktop and MCP; this is **not** a formal bilingual semantic retrieval accuracy study.
- **Preserved Product & Resource Limits:** Existing long-video handling constraints, bounded memory/preview policies (`<= 40,960` B derivatives), and single concurrent model-owner concurrency limits remain explicit. Automated editing, montage/Reels generation, rendering, export, and Gate promotion remain out of scope and untouched.
- **Local Personal Code Signature:** `~/Applications/VIP Discovery.app` uses a strict local ad-hoc signature (`Signature=adhoc`) scoped to personal local use rather than Apple notarized third-party distribution.
- **Repository Hygiene & Branch Policy:** Canonical `main` remains untouched; Draft PR `#392` targets `antigravity/vip-rc02-implementation-20261220`. No private host paths with usernames, raw personal media filenames/hashes, raw PIDs, `ps`/`lsof` dumps, private screenshots, credentials, or tokens are committed to Git.

---

## 5. Daily Usage & Rollback Reference

- **Daily Desktop Use:** Open `~/Applications/VIP Discovery.app` directly from Finder or `~/Applications` (no development checkout, terminal command, or manual backend startup required).
- **Codex MCP Integration:** `[mcp_servers.vip_discovery]` in `~/.codex/config.toml` invokes `~/VIP-Discovery/runtime/current/launchers/vip-runtime.sh personal-mcp` automatically and shares the single local model owner when Desktop is also open.
- **Verified Rollback Artifacts:** Pre-RC02 backup remains verified (`24/24 OK`) at `~/VIP-Discovery-Backups/pre-rc02-20261220/`, and prior runtime release `d63a8e726186-7ed9a9a3f78b` plus `~/VIP-Discovery/config/runtime.json.bak` remain retained in `~/VIP-Discovery/` for deterministic rollback via `rollback_release` and app restoration if ever needed.
