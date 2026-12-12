# Adaptive Workspace Design Alternatives — VIP-UI-RESEARCH-01E (Domain A)

**Date:** 2026-12-12  
**Role:** Domain A Specialist (Product Design & Information Architecture)  
**Scope:** Comparative evaluation of concrete workspace architecture alternatives for VIP's desktop UI, challenging prior 01D assumptions.  
**Status:** Design Research / Documentation Only. No production code modified.

---

## 1. Provenance & Framing

- `VERIFIED_SOURCE_CODE`: `PRODUCT.md` (5 required surfaces: `AI Search`, `Video Library`, `Collections`, `Index Manager`, `Settings`; ~400-hour target archive; local-first + AI-first; deferred Gate 3 editing/export).
- `OBSERVED_VISUAL_REFERENCE`: `DEEP-DIVE-SPECIFICATION-01D.md`, `WIREFRAME-WALKTHROUGH-01D.md` (Top Bar `Library | Search`, global `QueryBar`, `Cmd+B` Collections popover, global `Minimal/Dense` toggle).
- `EDITORIAL_INFERENCE` / `PROPOSED`: The three alternatives below and their trade-off analysis.

---

## 2. Three Concrete Workspace Alternatives

### Option A: **Dual-Mode Top-Bar Shell (01D Baseline, Refined)**
- **Structure:** Top Bar with `Library | Search` tabs, global `QueryBar`, `Collections` popover (`Cmd+B`), and `Index` status pill opening a modal. Right-side `Inspector` drawer.
- **Pros:**
  - Lowest initial implementation complexity; maps closely to existing 01D wireframes (`OBSERVED_VISUAL_REFERENCE`).
  - Maximum horizontal canvas width for video grids when `Collections` and `Inspector` are closed.
- **Cons (`EDITORIAL_INFERENCE`):**
  - **Mode confusion:** Global `QueryBar` blurs catalog filtering vs. semantic search.
  - **Under-served curation:** `Collections` as a popover is too small for multi-source moment comparison and offline-disk auditing.
  - **Hidden system truth:** Burying `Index Manager` and `Settings` behind a status pill makes partial/stale index coverage harder to diagnose.

### Option B: **Four-Workspace Left-Rail Shell + Persistent Inspector (Recommended)**
- **Structure:** Collapsible Left Rail (`Discover`, `Library`, `Collections`, `Index & System`) + Workspace Canvas + Right-side `Inspector` drawer.
  - `Discover` owns the **Semantic `QueryBar`** (AI-assisted + Local Fallback).
  - `Library` owns a **Local Catalog Filter** (filename, disk, indexed/offline/stale).
  - `Collections` is a full workspace for durable ref curation, notes, and availability auditing.
  - `Index & System` unifies `Index Manager`, AI/MCP disclosure settings, and diagnostics.
  - Global `Cmd+K` Command Palette routes intent explicitly (*Search moments* vs. *Filter library*).
- **Pros (`PROPOSED`):**
  - **Zero mode confusion:** Filtering `Library` never triggers an accidental semantic search or loses scroll position.
  - **First-class curation:** `Collections` gets full-screen space to organize saved moments—critical while Gate 3 export is parked (`VERIFIED_SOURCE_CODE`: `PRODUCT.md`).
  - **Transparent coverage:** `Index & System` is one click away with a live coverage badge (`Partial X/Y`, `Stale`, `Ready`).
  - **Per-workspace density:** `Library` can stay `Minimal` while `Discover` and `Collections` stay `Dense`.
- **Cons:**
  - Left rail consumes ~48–200px of horizontal space (mitigated by collapsing to icon-only rail).
  - Slightly more navigation surface than a 2-tab bar.

### Option C: **Split Catalog-and-Canvas (NLE-Bin Style)**
- **Structure:** Always-visible left pane showing `Library` / `Collections` tree, center pane for `Discover` results, right pane for `Inspector`.
- **Pros:**
  - Drag-and-drop feel between search results and collections; zero workspace switching.
- **Cons (`EDITORIAL_INFERENCE`):**
  - **High cognitive load & cramped canvas:** Three simultaneous panes leave too little room for duration-spread contact sheets and filmstrip scrubbing on laptop screens.
  - **Cache thrashing risk:** Keeping `Library` and `Discover` mounted simultaneously increases decoded-texture memory pressure (`OBSERVED_VISUAL_REFERENCE`: 01D §4.2).
  - **Premature NLE metaphor:** Encourages a timeline/editing mental model when Gate 3 editing/export is explicitly parked (`VERIFIED_SOURCE_CODE`: `PRODUCT.md`).

---

## 3. Decision Matrix

| Criterion | Option A (01D Top-Bar) | Option B (4-Workspace Rail) | Option C (3-Pane Split) |
|---|---|---|---|
| **Catalog Filter vs. Semantic Search Clarity** | Low (conflated) | **High (separated + `Cmd+K`)** | Medium |
| **Collections Curation Ergonomics** | Low (popover) | **High (full workspace)** | Medium (narrow bin) |
| **Index / Coverage / AI-Fallback Transparency** | Low (modal/pill) | **High (dedicated surface)** | Low |
| **Laptop Screen & Cache Efficiency** | High | **High (single active canvas)** | Low (3 panes mounted) |
| **Alignment with `PRODUCT.md` 5 Surfaces** | Partial (3 of 5) | **Full (5 of 5)** | Partial |

---

## 4. Recommendation

Adopt **Option B (Four-Workspace Left-Rail Shell + Persistent Inspector)** (`PROPOSED`). It directly resolves the mode-confusion, hidden-index, and cramped-collections flaws of Option A while avoiding the cognitive overload and cache thrashing of Option C.
