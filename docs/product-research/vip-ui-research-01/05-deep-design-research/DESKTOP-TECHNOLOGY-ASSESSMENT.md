# Desktop Technology & High-Performance Media Presentation Assessment

**Workstream:** VIP-UI-RESEARCH-01E (Domain F: Desktop Technology & High-Performance Media Presentation)  
**Scope:** Evaluation of desktop implementation approaches for the Video Intelligence Pipeline (VIP) local-first macOS operator application, grounded in `PRODUCT.md` (`VERIFIED_SOURCE_CODE`) and `native/source-authority/Package.swift` (`VERIFIED_SOURCE_CODE`).  
**Constraint:** Research and architectural assessment only; no production code modified.

---

## 1. Provenance & Evidence Discipline

Every claim in this assessment carries an explicit provenance label:
- `VERIFIED_SOURCE_CODE`: Directly observed in repository files (`PRODUCT.md`, `native/source-authority/Package.swift`).
- `VENDOR_DOCUMENTED`: Documented behavior in official platform/framework documentation (Apple, Tauri, Electron, Qt, Chromium, W3C).
- `OBSERVED_DEMONSTRATION`: Observed in a live demo or prototype.
- `OBSERVED_VISUAL_REFERENCE`: Observed in visual/UI reference material.
- `MEASURED`: Empirically benchmarked on target hardware/corpus (note: no desktop UI runtime benchmarks exist in-repo yet, so runtime numbers are explicitly marked `NOT_OBSERVED`).
- `EDITORIAL_INFERENCE`: Architectural reasoning derived from documented mechanics and VIP requirements.
- `PROPOSED`: Recommended architectural direction for VIP.
- `NOT_OBSERVED`: Not measured or verified in this repository.

---

## 2. VIP Workload & Presentation Requirements

From `PRODUCT.md` (`VERIFIED_SOURCE_CODE`):
- **Corpus scale:** Target ~400-hour performing-arts archive (`NOT_OBSERVED` as a deployed corpus; design target).
- **Core surfaces:** AI Search, Video Library, Collections, Index Manager, Settings.
- **Media presentation:** Video Hub App-inspired contact sheets, filmstrips, cached hover scrubbing, compact visuals, and original-source playback/seeking when online, with honest missing-source/offline states.
- **Architecture:** Local-first desktop operator app + independent MCP server sharing one core and local index (`src/vip_fvs` Python core).
- **Existing native footprint:** `native/source-authority/Package.swift` (`VERIFIED_SOURCE_CODE`) already targets Swift 6.0 and `.macOS(.v13)`.

---

## 3. Candidate Desktop Stack Evaluation

### 3.1 SwiftUI + AppKit (Hybrid Native macOS)
- **Startup & Footprint:** `VENDOR_DOCUMENTED` — Native Mach-O binary; cold launch typically sub-second with minimal baseline RAM (~30–60 MB idle before media caches, `NOT_OBSERVED` for VIP).
- **Media & GPU:** `VENDOR_DOCUMENTED` — Direct access to `AVFoundation` / `AVKit` (`AVPlayer`, `AVPlayerLayer`), `VideoToolbox` hardware decode, `CGImageSource` / `ImageIO` for async thumbnail decode, and `Metal` (`MTKView` / `CAMetalLayer`) for zero-copy texture upload and GPU-accelerated sprite/atlas scrubbing.
- **Virtualization & Large Collections:** `VENDOR_DOCUMENTED` — `NSCollectionView` (AppKit) provides mature cell reuse, prefetching (`NSCollectionViewDataSourcePrefetching`), and layout invalidation for tens of thousands of items. SwiftUI `LazyVGrid` (`macOS 13+`) has historically exhibited layout-pass and scroll-hitch regressions at >5,000–10,000 heterogeneous items (`EDITORIAL_INFERENCE` / `VENDOR_DOCUMENTED` release-note patterns); wrapping `NSCollectionView` via `NSViewRepresentable` avoids this.
- **macOS Integration & Accessibility:** `VENDOR_DOCUMENTED` — First-class VoiceOver (`NSAccessibility`), Dynamic Type, Quick Look, Finder/drag-and-drop, and `.app` notarization/sandboxing.
- **Python Core Interop:** `EDITORIAL_INFERENCE` — Requires an IPC boundary (local Unix domain socket / HTTP+JSON / stdio JSON-RPC) to the Python core/MCP service, or embedding Python (fragile for notarization/GIL). IPC keeps the UI and Python core cleanly decoupled.

### 3.2 Pure AppKit
- **Strengths:** `VENDOR_DOCUMENTED` — Maximum control over `NSCollectionView`, `CALayer` / `CAMetalLayer`, `AVPlayerLayer`, and main-thread run-loop scheduling.
- **Weaknesses:** `EDITORIAL_INFERENCE` — Higher UI boilerplate for forms, settings, and complex search-filter states compared to SwiftUI.

### 3.3 Tauri (Rust Backend + WKWebView Frontend)
- **Startup & Footprint:** `VENDOR_DOCUMENTED` — Uses system `WKWebView` on macOS (no bundled Chromium), keeping binary size small (~5–15 MB) and idle RAM lower than Electron (~80–150 MB, `NOT_OBSERVED` for VIP).
- **Media & GPU:** `VENDOR_DOCUMENTED` — `WKWebView` uses WebKit's media stack; custom `<video>` seeking and canvas/WebGL2 sprite-atlas scrubbing work well, but lacks direct `Metal` texture sharing with Rust without custom `WKURLSchemeHandler` or IPC overhead.
- **Large Collections & Virtualization:** `EDITORIAL_INFERENCE` — Relies on DOM virtualization (e.g., TanStack Virtual). Smooth at 60–120 Hz if DOM nodes are strictly recycled and image decode is offloaded via `createImageBitmap()` + WebGL/Canvas, though rapid scroll + simultaneous thumbnail decode can still trigger WebKit main-thread GC/layout jank.
- **Python Core Interop:** `EDITORIAL_INFERENCE` — Rust sidecar/IPC to Python core is straightforward.

### 3.4 Electron (Chromium + Node.js)
- **Startup & Footprint:** `VENDOR_DOCUMENTED` — Bundles Chromium + V8; higher baseline RAM (~150–300+ MB idle) and larger app bundle (~100+ MB).
- **Media & GPU:** `VENDOR_DOCUMENTED` — Chromium's `VideoDecoder` (WebCodecs), `createImageBitmap`, and WebGL2/WebGPU provide strong cross-platform media/atlas rendering, but codec licensing/support (e.g., ProRes, HEVC/H.265 variants in performing-arts archives) can be more constrained than native `AVFoundation`/`VideoToolbox` (`EDITORIAL_INFERENCE`).
- **macOS Integration:** `VENDOR_DOCUMENTED` — Good, but non-native feel and heavier energy/memory impact during background indexing.

### 3.5 Qt / PySide6
- **Startup & Footprint:** `VENDOR_DOCUMENTED` — Direct in-process Python binding (`PySide6`) eliminates IPC serialization for metadata, but shares the Python process/GIL unless worker threads/subprocesses are carefully isolated.
- **Media & GPU:** `VENDOR_DOCUMENTED` — `QQuickView` / `QML` scene graph (Metal-backed on macOS via RHI) supports GPU textures and `ListView`/`GridView` virtualization; `QtMultimedia` on macOS wraps `AVFoundation`, though custom frame-accurate scrubbing and hover-atlas UX require custom C++/QML items.
- **macOS Integration & Packaging:** `EDITORIAL_INFERENCE` — `PyInstaller`/`briefcase` bundling of Qt + Python + ML dependencies is notoriously brittle for macOS code signing and notarization compared to a native `.app` + sidecar.

### 3.6 Rust-Based Native UI (egui / iced / GPUI)
- **Status:** `EDITORIAL_INFERENCE` — High frame-rate GPU rendering, but immature macOS accessibility (VoiceOver), IME/accented-text input (critical for VIP's French canonical terms and Turkish/phonetic aliases in `PRODUCT.md`), and `AVFoundation` video-layer embedding.

### 3.7 Local Web Interface (Browser-Hosted)
- **Status:** `EDITORIAL_INFERENCE` — Zero packaging overhead, but weakest macOS integration (no native file-bookmark persistence across restarts, constrained local file:// access, no native `AVFoundation` ProRes/HEVC playback, browser tab lifecycle).

---

## 4. Deep-Dive: High-Performance Media Presentation Mechanics

Regardless of framework, a 400-hour archive (~10,000–50,000+ indexed moments/clips) requires strict engineering across these axes:

1. **Image Decoding & Thumbnail Caching:**
   - Decode off the main thread (`ImageIO` `CGImageSourceCreateThumbnailAtIndex` on macOS; `createImageBitmap` in web).
   - Two-tier cache: bounded in-memory LRU (e.g., 256–512 MB for decoded textures/bitmaps) + disk cache (content-addressed or profile-versioned JPEG/WebP/HEIF).
2. **Sprite / Atlas Presentation & Hover Scrubbing:**
   - `EDITORIAL_INFERENCE`: Storing contact-sheet frames as packed texture atlases (e.g., 5×5 or 8×8 grids per video/segment) reduces file-open syscall overhead by 25–64× compared to individual frame files and enables instant UV-offset scrubbing on hover without re-decoding.
3. **Virtualized Scrolling, Lazy Loading, Prefetching & Cancellation:**
   - Only materialize views/textures for the visible viewport + a small overscan window (e.g., 1–2 rows).
   - Every thumbnail/atlas request must carry a **cancellation token** tied to cell reuse/scroll velocity; cancel in-flight decode/IO immediately when a cell scrolls out of the overscan window.
4. **Concurrent Preview Requests & Background Indexing Interference:**
   - Cap concurrent decode workers (e.g., `min(4, active_cores / 2)`).
   - Isolate background indexing (FFmpeg/embedding/media I/O) at `QoSClass.utility` / `background` (or separate worker process with `nice`/`taskpolicy`) so UI scroll and hover-scrub remain locked at 60/120 Hz (`VENDOR_DOCUMENTED` macOS QoS scheduling).
5. **High-DPI & Color:**
   - Request thumbnails at `pointSize * backingScaleFactor` (2× on Retina) capped to atlas resolution; preserve color space (`sRGB` / `Display P3`) without per-frame CPU conversion.
6. **Python Core Interoperability:**
   - `PROPOSED`: Keep Python (`src/vip_fvs` + MCP server) as a local daemon/sidecar communicating over Unix domain socket or localhost HTTP+JSON/NDJSON. The desktop UI owns presentation, local texture/disk-cache reads, and `AVFoundation` playback; Python owns search, indexing, and provenance.

---

## 5. Comparative Matrix

| Dimension | SwiftUI + AppKit (`NSCollectionView` + `AVFoundation` + `Metal`) | Tauri (Rust + `WKWebView`) | Electron (Chromium) | Qt / PySide6 |
| :--- | :--- | :--- | :--- | :--- |
| **Startup & Idle RAM** | Fastest / Lowest (`VENDOR_DOCUMENTED`) | Fast / Low-Med (`VENDOR_DOCUMENTED`) | Slower / High (`VENDOR_DOCUMENTED`) | Medium (`EDITORIAL_INFERENCE`) |
| **Codec / ProRes / VFR Playback** | Native `AVFoundation` (`VENDOR_DOCUMENTED`) | WebKit `<video>` (`VENDOR_DOCUMENTED`) | Chromium (`VENDOR_DOCUMENTED`) | `QtMultimedia` (`VENDOR_DOCUMENTED`) |
| **10k+ Grid Virtualization** | `NSCollectionView` (`VENDOR_DOCUMENTED`) | DOM Virtual + Canvas (`EDITORIAL_INFERENCE`) | DOM Virtual + WebGL (`EDITORIAL_INFERENCE`) | QML `GridView` (`VENDOR_DOCUMENTED`) |
| **macOS Accessibility & IME** | First-class (`VENDOR_DOCUMENTED`) | Good (`VENDOR_DOCUMENTED`) | Good (`VENDOR_DOCUMENTED`) | Fair (`EDITORIAL_INFERENCE`) |
| **Python Core Interop** | IPC / Local Socket (`PROPOSED`) | IPC / Sidecar (`EDITORIAL_INFERENCE`) | IPC / Sidecar (`EDITORIAL_INFERENCE`) | In-process (GIL risk) (`EDITORIAL_INFERENCE`) |
| **Repo Alignment** | Matches `native/source-authority` (`VERIFIED_SOURCE_CODE`) | New stack | New stack | New stack |

---

## 6. Recommendation (`PROPOSED`)

For VIP's macOS-first local operator application:
1. **Primary Recommendation:** **SwiftUI shell + AppKit (`NSCollectionView`) for virtualized media grids + `AVFoundation`/`AVKit` for source-native playback + `Metal`/`ImageIO` for sprite-atlas hover scrubbing**, communicating with the shared Python core/MCP service over a local IPC boundary (Unix socket or localhost HTTP). This aligns directly with `native/source-authority/Package.swift` (`VERIFIED_SOURCE_CODE`), provides native ProRes/HEVC/VFR handling, and guarantees VoiceOver/IME support for French/Turkish queries.
2. **Fallback / Cross-Platform Alternative:** **Tauri** if cross-platform (Windows/Linux) delivery becomes a hard requirement, accepting WebKit codec constraints and custom `WKURLSchemeHandler` work for local atlas streaming.
3. **Next Verification Step (when implementation is authorized):** Build a minimal throwaway benchmark (`MEASURED` target) testing 10,000-item `NSCollectionView` scroll + 8×8 atlas hover scrubbing under simulated background indexing load.
