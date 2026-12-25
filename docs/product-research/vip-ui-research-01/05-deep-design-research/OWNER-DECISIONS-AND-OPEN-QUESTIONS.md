# Owner Decisions & Open Questions — VIP-UI-RESEARCH-01E

**Role:** Refinement & Adversarial Synthesis Specialist (`refiner`)  
**Scope:** Consolidated decision register and unresolved engineering/product questions surfaced across the 10 specialist documents and 6 refinement cycles.  
**Status:** Documentation Only (no implementation, model/provider activity, or Gate promotion authorized).  
**Provenance Legend:** `VERIFIED_SOURCE_CODE`, `VENDOR_DOCUMENTED`, `EDITORIAL_INFERENCE`, `PROPOSED`, `NOT_OBSERVED`.

---

## 1. Owner Decisions Required Before Implementation

1. **Desktop Stack Confirmation (macOS-Only vs. Cross-Platform):**
   - *Recommendation (`PROPOSED`):* **SwiftUI + AppKit (`NSCollectionView`) + `AVFoundation` + `Metal`/`ImageIO`** over typed local IPC to `src/vip_fvs`, aligning with `native/source-authority/Package.swift` (`VERIFIED_SOURCE_CODE`).
   - *Decision Needed:* Confirm macOS-first native delivery, or declare Windows/Linux cross-platform delivery a hard requirement (which triggers the **Tauri** fallback).
2. **Primary Navigation Shell (4 Workspaces vs. 5 Top-Level Tabs):**
   - *Recommendation (`PROPOSED`):* **3-Zone Fixed Shell** with **4 primary workspaces** in the Left Rail (`Discover`, `Library`, `Collections`, `Index & System` with `Settings` as a sub-tab + `Cmd+,`) + toggleable Right `Inspector`.
   - *Decision Needed:* Approve merging `Index Manager` and `Settings` into `Index & System` in the primary rail, or require 5 separate rail items.
3. **Default Appearance Theme:**
   - *Recommendation (`PROPOSED`):* **Darkroom** (`#0E1116` neutral charcoal) as default for accurate stage lighting/skin-tone judgment, with **Archival Light** (`#F5F4F0`) toggleable in `Settings`.
   - *Decision Needed:* Confirm default appearance.
4. **AI Provider & Disclosure Boundary for External Query Expansion:**
   - *Context (`VERIFIED_SOURCE_CODE`):* `PRODUCT.md` requires explicit disclosure/consent boundaries and supported account mechanisms (no quota bypass), and notes local MCP != local inference.
   - *Decision Needed:* Specify which external AI provider/account mechanism is authorized for desktop query expansion when implementation is authorized, and whether external MCP Research Session Manifests require an explicit user confirmation prompt before importing into `Collections`.

---

## 2. Unresolved Technical & Verification Questions (`NOT_OBSERVED`)

1. **IPC Transport & Schema (`NOT_OBSERVED`):**
   - Exact local IPC protocol between the SwiftUI/AppKit desktop app and `src/vip_fvs` (Unix domain socket vs. localhost HTTP+NDJSON) is not yet specified.
2. **Sprite-Atlas Format & Cache Eviction Policy (`NOT_OBSERVED`):**
   - Exact packed texture-atlas format (e.g., 5×5 or 8×8 JPEG/WebP/HEIF), memory budget, and LRU eviction policy (e.g., protecting `Collections`-pinned previews under disk pressure) require benchmarking on a representative 100–400h corpus.
3. **10,000-Item `NSCollectionView` + Atlas Scrubbing Benchmark (`NOT_OBSERVED`):**
   - No runtime UI benchmarks exist in-repo (`MEASURED` target pending authorization): verify 60/120 Hz scroll and hover-scrubbing under simulated `QoSClass.utility` background indexing load.
4. **MCP Error-Code Standardization (`NOT_OBSERVED`):**
   - Exact MCP structured error/status codes for `OFFLINE_DISK`, `PARTIAL_INDEX`, `STALE_REVISION`, and `LOCAL_FALLBACK` need alignment with the `mcp_server.py` contract on the engineering branch.
5. **macOS TCC / Full Disk Access & Security-Scoped Bookmarks (`NOT_OBSERVED`):**
   - Exact macOS sandbox/entitlement strategy for persisting read-only access to external archive volumes across app restarts.
