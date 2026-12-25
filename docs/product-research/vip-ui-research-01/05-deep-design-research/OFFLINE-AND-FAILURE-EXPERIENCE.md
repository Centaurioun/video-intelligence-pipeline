# Offline Experience, Reliability & Exceptional States (Domain G)

**Research Track:** `VIP-UI-RESEARCH-01E` — Domain G: Offline Experience, Reliability & Exceptional States  
**Status:** `PROPOSED` (Design Research; no production code modified)  
**Governing Product Direction:** [PRODUCT.md](../../../PRODUCT.md) (`OWNER_APPROVED_PRODUCT_DIRECTION — 2026-12-01`) and [AI-first MCP retrieval design](../../superpowers/specs/2026-12-01-vip-ai-first-mcp-retrieval-design.md)

---

## 1. Core Epistemic & Custody Principles

Every offline, degraded, or failure state in VIP must uphold two non-negotiable invariants derived from the governing architecture (`VENDOR_DOCUMENTED` in `PRODUCT.md` and `2026-12-01-vip-ai-first-mcp-retrieval-design.md`):

1. **Missing Source $\neq$ Deleted Media:**
   - A temporarily disconnected external drive, unmounted NAS, or moved folder must **never** trigger destructive cleanup of catalog entries, semantic embeddings, pose evidence, or cached previews (`VENDOR_DOCUMENTED`).
   - Source bytes are immutable; source occurrence, revision, and bytes identity remain distinct (`VENDOR_DOCUMENTED`).
2. **Unavailable Evidence $\neq$ Negative Evidence:**
   - `NOT_OBSERVED` is an availability/status condition, not a sixth assertion class and not a negative finding (`VENDOR_DOCUMENTED`).
   - If a video is unindexed, partially indexed, lacks pose evidence, or has an unavailable preview, the UI and MCP responses must state that evidence is `NOT_OBSERVED` / unavailable—never implying "no match" or "no movement occurred" (`PROPOSED` / `VENDOR_DOCUMENTED`).
3. **No Silent Fallback or Fabricated Precision:**
   - When AI query expansion is unavailable, direct local semantic search remains available (`VENDOR_DOCUMENTED`). The UI must clearly indicate whether a result came from AI-assisted multi-query retrieval or direct local search (`PROPOSED`).
   - Never fabricate sub-second or frame-accurate timestamps; semantic/provider timestamps remain candidate regions (`VENDOR_DOCUMENTED`).

---

## 2. User-Facing Orthogonal State Model (`PROPOSED`)

Rather than collapsing system health into a single ambiguous "Offline" or "Error" badge, VIP exposes **five orthogonal state axes** across both the Desktop UI and MCP tool responses:

| Axis | Possible States | User-Facing Meaning | Non-Color-Only Indicator |
| :--- | :--- | :--- | :--- |
| **1. Source Availability** | `ONLINE`, `OFFLINE_DISK`, `MOVED_OR_RENAMED`, `PERMISSION_DENIED`, `UNSUPPORTED_FORMAT` | Whether original source bytes are currently readable for playback/re-indexing. | Icon + text badge (e.g., `Disk Offline`, `Permission Denied`) |
| **2. Index Coverage** | `COMPLETE`, `PARTIAL_WINDOW`, `NOT_INDEXED`, `STALE_REVISION`, `CORRUPTED_ARTIFACT` | Whether semantic/pose evidence covers the full source revision. | Progress ring / coverage fraction (e.g., `42% indexed`) |
| **3. Preview Cache State** | `CACHED_READY`, `PARTIAL_CACHE`, `MISSING_CACHE`, `CORRUPTED_CACHE` | Whether contact sheets, filmstrips, and hover-scrubbing frames are locally available. | Thumbnail placeholder with explicit label (`Preview Unavailable`) |
| **4. AI & Inference Mode** | `AI_CONNECTED`, `LOCAL_FALLBACK`, `QUOTA_EXHAUSTED`, `CLIENT_DISCONNECTED`, `LOCAL_INFERENCE_UNAVAILABLE` | Whether query expansion/reranking is active or running in direct local mode. | Mode pill in search bar (`AI-Assisted` vs. `Local Search`) |
| **5. Result Freshness** | `CURRENT`, `STALE_SOURCE_CHANGED`, `EXPIRED_CANDIDATE` | Whether a search result or collection item still matches the current source revision. | Warning banner + `Re-run` / `Inspect Revision` action |

---

## 3. Comprehensive Exceptional State Matrix (`PROPOSED`)

### 3.1 Storage, Source & Media Availability

| Scenario | System Behavior | User-Facing UI & MCP Experience | Recovery Action |
| :--- | :--- | :--- | :--- |
| **Disconnected Source Drives** | Catalog, semantic index, and cached previews remain fully queryable (`VENDOR_DOCUMENTED`). No destructive cleanup. | Results display cached contact sheets/filmstrips with a clear `Source Disk Offline` badge. Playback/seek actions are disabled with tooltip: *"Connect volume `<VolumeName>` to play original media."* MCP returns `source_availability: "OFFLINE_DISK"` alongside cached metadata. | Auto-detect volume remount; offer manual `Locate / Relink Volume` action. |
| **Changed Source Files** (bytes/mtime/size mismatch) | Preserve old revision evidence; mark current occurrence as `STALE_REVISION` (`VENDOR_DOCUMENTED` identity separation). | Badge: `Source Modified Since Indexing`. Search results from prior revision are flagged `STALE_SOURCE_CHANGED` so the user knows candidate timestamps may have shifted. | One-click `Re-index Changed File` (incremental queue). |
| **Unsupported Media Formats** | Skip decode gracefully; record `UNSUPPORTED_FORMAT` with codec/container details. | Item appears in Index Manager / Library with `Unsupported Format` status and codec reason. Never silently omitted from inventory. | `Inspect Details` / `Exclude from Index` (non-destructive). |
| **Unavailable Playback** (codec missing, corrupt container, or offline source) | Do not crash player; fall back to cached contact sheet / filmstrip inspection. | Inline player state: *"Original playback unavailable (`<reason>`). Cached preview frames remain inspectable below."* | `Retry Playback`, `Open in External Player`, or `Show in Finder`. |
| **Permission Failures** (OS TCC/sandbox, read-only/locked share) | Fail closed at the file boundary; log exact path and OS error. | Clear `Permission Denied` banner with the specific folder/file path and OS-level remediation hint (e.g., macOS Full Disk Access / folder grant). | `Grant Access` / `Re-authorize Folder` button. |

### 3.2 Index, Cache & Derived Artifact Integrity

| Scenario | System Behavior | User-Facing UI & MCP Experience | Recovery Action |
| :--- | :--- | :--- | :--- |
| **Missing Cached Previews** | Still return indexed temporal candidates and metadata (`VENDOR_DOCUMENTED`). | Card shows a structured placeholder (`Preview Not Cached`) with source name, candidate time range, and match reason. | `Generate Preview` (if source is online) or `Queue Preview Build`. |
| **Partial Semantic Indexes** | Query available windows; explicitly report coverage gap. | Result header/card shows `Partial Index (e.g., 65% covered)`. Unindexed regions are marked `NOT_OBSERVED`, never "no match." | `Resume Indexing` in Index Manager. |
| **Interrupted Indexing** (crash, sleep, user pause, power loss) | Checkpoint-based resumable indexing (`VENDOR_DOCUMENTED`). Preserve completed windows/embeddings. | Index Manager shows `Paused / Interrupted at <N>/<M> files` with exact resume point. | `Resume` (continues from last committed checkpoint) or `Restart File`. |
| **Corrupted Derived Artifacts** (corrupt SQLite/vector/JPEG cache) | Isolate corrupt artifact; never delete source media. Mark affected scope `CORRUPTED_ARTIFACT`. | Non-blocking alert in Index Manager: *"Derived cache/index for `<scope>` failed integrity check. Source media is untouched."* | `Rebuild Derived Artifact` (targeted repair without full-archive wipe). |

### 3.3 AI, MCP & Search Freshness

| Scenario | System Behavior | User-Facing UI & MCP Experience | Recovery Action |
| :--- | :--- | :--- | :--- |
| **Disconnected AI Clients** (Codex / external MCP client offline) | Desktop UI continues operating via shared local core (`VENDOR_DOCUMENTED`). | Settings / status bar shows `MCP Client: Disconnected` (informational, not an error). | `Copy MCP Config` / `Check Server Status`. |
| **Unavailable Local Inference** (EmbeddingGemma 2 / MediaPipe unavailable) | Disable semantic/pose execution cleanly; preserve lexical/metadata/cached browsing. | Search bar indicates `Semantic Engine Unavailable — Metadata & Tag Search Only`. | `Diagnose Engine` / `Restart Local Worker`. |
| **AI Provider / Quota Unavailable** | Automatic or user-selected fallback to direct local semantic search (`VENDOR_DOCUMENTED`). | Search bar pill switches to `Local Search (AI Unavailable)` with brief reason (e.g., network offline, quota limit). No silent failure. | `Retry AI` when back online; continue searching locally immediately. |
| **Stale Search Results** (index updated or source changed after query ran) | Tag result snapshot with index/revision fingerprint. | Subtle top banner: *"Library updated since this search ran."* | `Refresh Results` button. |
| **Expired Candidate References** (e.g., in saved Collections or MCP handle) | Resolve opaque ID; if revision changed or source removed from catalog, preserve reference metadata. | Collection item shows `Reference Expired (Source Revision Changed)` with original timecode/note preserved. | `Relocate in Current Revision` or `Remove from Collection`. |

### 3.4 Lifecycle, Scale & Resource Pressure

| Scenario | System Behavior | User-Facing UI & MCP Experience | Recovery Action |
| :--- | :--- | :--- | :--- |
| **First-Run Initialization** | Guide user through library root selection, non-destructive scan, and optional AI/MCP setup. | Clean onboarding checklist: (1) Add Media Folder, (2) Initial Scan & Preview Policy, (3) Optional AI/MCP Setup. | `Start Scan` / `Skip AI Setup (Use Local)`. |
| **Empty Libraries** | Show clear empty state without fake sample data masquerading as user media. | Actionable empty state: *"No video sources added yet."* | `Add Video Folder` / `Open Index Manager`. |
| **Very Large Collections** (~400-hour archive scale) | Virtualized grid/list rendering, paginated/bounded MCP responses (`VENDOR_DOCUMENTED`), incremental background indexing. | Responsive browsing with progressive loading, explicit total vs. indexed counts, and bounded result sets. | Filter/scope narrowing; background queue throttling. |
| **Resource Pressure** (low disk space, high RAM/CPU/thermal) | Pause/throttle background indexing and preview generation before OOM or disk-full crash. | Status banner: *"Indexing paused: Low disk space (<X> GB free)"* or *"Throttled due to system load."* | `Free Cache Space`, `Adjust Concurrency`, or `Resume`. |
| **Recovery and Restart** | Reconcile in-flight jobs from durable checkpoints; verify volume mounts on startup. | Brief startup status: *"Recovered <N> interrupted tasks; <M> volumes online, <K> offline."* | Automatic reconciliation; user only prompted if manual relink/permission needed. |

---

## 4. Accessibility & Ergonomics in Exceptional States (`PROPOSED`)

- **Non-Color-Only State:** Every status (offline disk, partial index, AI fallback, permission error) must pair color with an explicit icon and human-readable text label (`VENDOR_DOCUMENTED` accessibility requirement).
- **Keyboard-Accessible Recovery:** All recovery actions (`Retry`, `Resume`, `Relink Volume`, `Switch to Local Search`) must be reachable via keyboard focus with visible focus rings.
- **No Modal Storms:** Background failures (e.g., 12 files on an offline drive) must aggregate into a single non-blocking status summary or Index Manager badge rather than spawning repeated modal dialogs.

---

## 5. Open Questions & Implementation Decisions (`NOT_OBSERVED` / Pending)

- Exact preview cache eviction policy (LRU vs. pinned collections) under disk pressure is `NOT_OBSERVED` in current code and remains an implementation decision.
- Exact MCP error-code schema for `OFFLINE_DISK`, `PARTIAL_INDEX`, and `LOCAL_FALLBACK` is `NOT_OBSERVED` and should be standardized during MCP adapter implementation.
