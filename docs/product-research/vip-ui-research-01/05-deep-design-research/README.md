# VIP-UI-RESEARCH-01E — Deep Design Research Index

**Workstream:** `VIP-UI-RESEARCH-01E`  
**Date:** 2026-12-12  
**Status:** Design Research & Synthesis Only (No production code modified)  
**Governing Product Basis:** `PRODUCT.md` (`VERIFIED_SOURCE_CODE`, 2026-12-01 Owner-approved product direction) and `docs/superpowers/specs/2026-12-01-vip-ai-first-mcp-retrieval-design.md` (`VERIFIED_SOURCE_CODE`).

---

## 1. Purpose & Provenance Discipline

This directory contains the **VIP-UI-RESEARCH-01E** deep design research package—an independent, multi-domain investigation into the desktop operator application, shared core/MCP boundary, high-performance media presentation, offline/failure resilience, and accessibility for the Video Intelligence Pipeline (VIP).

Every factual claim across this package is tagged with an explicit provenance label:
- `VERIFIED_SOURCE_CODE`: Directly observed in repository source files, `PRODUCT.md`, or governing specs.
- `VENDOR_DOCUMENTED`: Documented in official external vendor/platform/protocol specifications (Apple, MCP, Video Hub App, etc.).
- `OBSERVED_DEMONSTRATION`: Observed in prior spike/prototype runs.
- `OBSERVED_VISUAL_REFERENCE`: Observed in prior UI/UX reference artifacts (including `01D` wireframes/specs).
- `MEASURED`: Empirically benchmarked on target hardware/corpus (note: desktop UI runtime benchmarks are currently `NOT_OBSERVED`).
- `EDITORIAL_INFERENCE`: Analytical synthesis or critique derived from verified constraints.
- `PROPOSED`: Candidate architecture, interaction, or UI recommendation.
- `NOT_OBSERVED`: Capability, file, or runtime behavior not yet observed/verified in this repository.

---

## 2. Executive & Synthesis Deliverables

| Document | Scope | Owner |
| :--- | :--- | :--- |
| [EXECUTIVE-RESEARCH-SYNTHESIS.md](./EXECUTIVE-RESEARCH-SYNTHESIS.md) | Cross-domain synthesis, key tensions resolved, and clear separation of prior `01A–01D` work vs. original `01E` findings. | Executive Synthesizer |
| [RECOMMENDED-PRODUCT-DIRECTION.md](./RECOMMENDED-PRODUCT-DIRECTION.md) | Concrete, actionable product, IA, visual, technical, and accessibility direction for VIP's desktop UI and MCP handoff. | Executive Synthesizer |
| [SOURCES-AND-EVIDENCE.md](./SOURCES-AND-EVIDENCE.md) | Consolidated register of verified repo sources, external references, and `NOT_OBSERVED` gaps. | Executive Synthesizer |

---

## 3. Domain Specialist Research Documents (01E)

| Domain | Document | Core Focus |
| :--- | :--- | :--- |
| **Domain A** | [PRODUCT-AND-INFORMATION-ARCHITECTURE.md](./PRODUCT-AND-INFORMATION-ARCHITECTURE.md) | Critique of 5 `01D` assumptions; 4-workspace left-rail shell + persistent Inspector; separated semantic search vs. local catalog filter. |
| **Domain A** | [ADAPTIVE-WORKSPACE-DESIGN-ALTERNATIVES.md](./ADAPTIVE-WORKSPACE-DESIGN-ALTERNATIVES.md) | Comparative evaluation of 3 workspace shell alternatives (01D Top-Bar vs. 4-Workspace Rail vs. 3-Pane Split). |
| **Domain B** | [VISUAL-DESIGN-AND-INTERACTION-RESEARCH.md](./VISUAL-DESIGN-AND-INTERACTION-RESEARCH.md) | 4 visual directions (*Archival Light Table*, *Precision Telemetry Deck*, *Quiet Cinema Stage*, *Semantic Atlas*), wireframes, tokens, density modes. |
| **Domain C** | [MEDIA-BROWSING-AND-INSPECTION.md](./MEDIA-BROWSING-AND-INSPECTION.md) | View modes, read-only temporal context, cached hover/keyboard scrubbing, 1–3h+ zoomable scrubbers, aspect-ratio integrity, 2-up/4-up comparison. |
| **Domain D** | [AI-NATIVE-INTERACTION-DESIGN.md](./AI-NATIVE-INTERACTION-DESIGN.md) | AI-first without chatbot trap; transparent query plan; French/Turkish aliases; independent MCP & Codex/Claude session handoff; local fallback. |
| **Domain E** | [MODULAR-UI-ARCHITECTURE.md](./MODULAR-UI-ARCHITECTURE.md) | 4-tier state separation, unidirectional `GUI -> IPC -> Core <- MCP` dependency, async cancellation, capability-driven presentation. |
| **Domain E** | [SOURCE-CODE-REUSE-REGISTER.md](./SOURCE-CODE-REUSE-REGISTER.md) | Module-by-module reuse disposition for `src/vip_fvs/`, `native/source-authority/`, `src/gate3/`, and `prototypes/google-video-analyzer/`. |
| **Domain F** | [DESKTOP-TECHNOLOGY-ASSESSMENT.md](./DESKTOP-TECHNOLOGY-ASSESSMENT.md) | Evaluation of SwiftUI+AppKit, AppKit, Tauri, Electron, Qt/PySide6, Rust UI, and local web; recommends SwiftUI + `NSCollectionView` + `AVFoundation` + `Metal`. |
| **Domain G** | [OFFLINE-AND-FAILURE-EXPERIENCE.md](./OFFLINE-AND-FAILURE-EXPERIENCE.md) | 5-axis orthogonal state model and 18 exceptional/offline scenarios; enforces *Missing Source ≠ Deleted Media* and *Unavailable Evidence ≠ Negative Evidence*. |
| **Domain H** | [ACCESSIBILITY-AND-USABILITY.md](./ACCESSIBILITY-AND-USABILITY.md) | Keyboard-only operation, roving tabindex, VoiceOver/ARIA, non-hover scrubbing, reduced motion, adversarial critique of Adaptive Workspace, 9 acceptance criteria (`A11Y-01..06`, `USAB-01..03`). |
