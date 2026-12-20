# 06 — Data Preservation & Rollback Audit

**Audit ID:** `VIP-UI-REGRESSION-AUDIT-01` (Agent F — `data-qual`)  
**Mode:** Strictly read-only metadata and integrity inspection of `~/VIP-Discovery`.  
**Privacy:** All user home paths normalized to `~`. No private media filenames, source paths, screenshots, or credentials are included.

## 1. Executive Summary

- **Data integrity:** All observed operational stores in `~/VIP-Discovery` are intact and readable in SQLite read-only mode (`?mode=ro`). Zero evidence of corruption or modification by the Codex UI campaign.
- **New library (411 windows):** Confirmed present in `registry`, `jobs`, `job_units`, `index/`, and `preview-cache/` as `lib_777eab2f076e4b369ddc4843109363b9` with a `COMPLETE` 411-unit indexing job (`2026-12-20 18:05:40` → `18:09:42`).
- **Earlier library (77 windows):** Confirmed present as `lib_39ab62310473429eb116f50cdc1377b5` with two `COMPLETE` 77-unit jobs (`2026-12-19`).
- **Note on 87-video count:** The 411-unit window count is directly verified from `jobs` and `job_units`. The per-video count (`87`) resides inside the sealed generation manifest and was intentionally not opened to avoid exposing private media filenames/paths.
- **Rollback readiness:** **READY** for runtime pointer and configuration rollback. Two prior read-only (`dr-x------`) release bundles and `runtime.json.bak` are preserved; rolling back requires no re-indexing.

## 2. Operational Store Verification (`~/VIP-Discovery`)

### 2.1 Library Registry (`~/VIP-Discovery/personal/registry`)
- File size: `20,480` bytes (mtime `Dec 20 21:05`).
- Tables: `registry_meta` (`1` row), `libraries` (`2` rows).
- Registered libraries (paths and names omitted):
  | Library ID | Created (UTC/DB) | Updated (UTC/DB) | Role |
  |---|---|---|---|
  | `lib_39ab62310473429eb116f50cdc1377b5` | `2026-12-19 20:00:26` | `2026-12-19 20:18:53` | Earlier library |
  | `lib_777eab2f076e4b369ddc4843109363b9` | `2026-12-20 18:05:35` | `2026-12-20 18:05:35` | Newer library |

### 2.2 Jobs Store (`~/VIP-Discovery/personal/jobs`)
- File size: `409,600` bytes (mtime `Dec 20 21:09`).
- Tables: `job_store_meta` (`1` row), `jobs` (`3` rows), `job_checkpoints` (`565` rows), `job_units` (`565` rows).
- Job records:
  | Job ID | Library ID | State | `total_units` | `job_units` rows | `error_code` | Window |
  |---|---|---|---|---|---|---|
  | `job_ee0583f995ad4d5da9beff42f637e49b` | `lib_39ab62310473429eb116f50cdc1377b5` | `COMPLETE` | `77` | `77` | `None` | `2026-12-19 20:00:26` → `20:02:09` |
  | `job_df2ca4b7c42b4196802f7b9c50a559da` | `lib_39ab62310473429eb116f50cdc1377b5` | `COMPLETE` | `77` | `77` | `None` | `2026-12-19 20:18:56` → `20:18:57` |
  | `job_043d341ef8ce468ca7f9cf7f69b3d7ff` | `lib_777eab2f076e4b369ddc4843109363b9` | `COMPLETE` | `411` | `411` | `None` | `2026-12-20 18:05:40` → `18:09:42` |
- Reconciliation: `77 + 77 + 411 = 565`, matching both `job_checkpoints` (`565`) and `job_units` (`565`) with zero errors.

### 2.3 Index Generations & Preview Cache
| Library ID | Sealed Index Generation | `current` pointer | `.publisher.lock` | `preview-cache` entries |
|---|---|---|---|---|
| `lib_39ab62310473429eb116f50cdc1377b5` | `5d63c815ffdd7ba0117d6fb6dbe8364a7aae179945e984219ca0b2839d3619e8` | Present | Present | `3` |
| `lib_777eab2f076e4b369ddc4843109363b9` | `fcf38a53287163d616a0de557720f6df2ff1f433aa5aa951d4c4a6b01ef527ad` | Present | Present | `823` |

- `~/VIP-Discovery/personal/index/video_generations/` is also present (`Dec 20 21:07`).

### 2.4 Collections Store (`~/VIP-Discovery/personal/collections.sqlite3`)
- File size: `36,864` bytes (mtime `Dec 20 15:27`).
- Tables: `collections` (`1` row), `selections` (`0` rows), `window_references` (`1` row).

## 3. Runtime Selection & Rollback Readiness

- Active runtime symlink (`~/VIP-Discovery/runtime/current`): `releases/31695f19fe82-d34f7857bbe7` (`Dec 20 04:56`).
- Preserved prior immutable (`dr-x------`) release bundles under `~/VIP-Discovery/runtime/releases/`:
  - `a2fe43f053f5-9010e2fd5d8b` (`Dec 19 23:08`)
  - `d63a8e726186-7ed9a9a3f78b` (`Dec 19 23:14`)
- Configuration files under `~/VIP-Discovery/config/`:
  - `runtime.json` (`Dec 20 15:21`): pins `authority: PERSONAL_LOCAL`, `eg2` model revision `f9972ac22e696a105c482202646979e33e4b5a1e`, and `delivery_pins.manifest: 673ff9d0746432b9cca190d9b8fd6027a5e04a8de2fe9828dc91171b9e686685`.
  - `runtime.json.bak` (`Dec 20 15:21`): identical `python`, `ffmpeg`, `ffprobe` pins and `eg2` revision; prior `delivery_pins.manifest: c0e51f7a36298391d7102b7e5d0aa8c70bfdb04c18787690a4304094611ea41e`.
- **Rollback conclusion:** Runtime rollback is low-risk and fully reversible at the pointer/config layer (`runtime/current` + `runtime.json.bak`) without touching `personal/` indexes, `registry`, `jobs`, or `collections.sqlite3`. Do **not** execute rollback as part of this read-only audit.
