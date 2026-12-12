# AI-Native Interaction & Agent-Assisted Research Design (Domain D)

**Document ID:** `VIP-UI-RESEARCH-01E / Domain D`  
**Owner Scope:** `docs/product-research/vip-ui-research-01/05-deep-design-research/AI-NATIVE-INTERACTION-DESIGN.md`  
**Governing Product Basis:** `PRODUCT.md` (2026-12-01 Owner-approved product direction) and `docs/superpowers/specs/2026-12-01-vip-ai-first-mcp-retrieval-design.md` (documentation-only; implementation not authorized by this research).

> **Provenance Legend:**  
> - `VERIFIED_SOURCE_CODE` — Directly observed in repository source/specs.  
> - `VENDOR_DOCUMENTED` — Documented in official external vendor/protocol specs (e.g., MCP).  
> - `OBSERVED_DEMONSTRATION` — Observed in prior spike/prototype runs.  
> - `OBSERVED_VISUAL_REFERENCE` — Observed in reference UI/UX (e.g., Video Hub App).  
> - `MEASURED` — Quantitatively measured on authorized workloads.  
> - `EDITORIAL_INFERENCE` — Derived design recommendation or editorial synthesis.  
> - `PROPOSED` — Candidate UI/interaction pattern not yet implemented or qualified.  
> - `NOT_OBSERVED` — Capability or runtime behavior not yet observed/verified.

---

## 1. Core Thesis: AI-First Discovery Without Turning VIP into a Chatbot

VIP is an **AI-first, local-first video discovery and archive exploration system** for a ~400-hour performing-arts archive (`VERIFIED_SOURCE_CODE` in `PRODUCT.md`). AI is the primary search mode when connected and available, **not** an optional afterthought, yet VIP must **not** collapse into a generic chat window.

**Design Principle (`EDITORIAL_INFERENCE`):**  
*Use natural language and AI reasoning to bridge human editorial intent to multi-scale visual evidence; use direct, deterministic UI controls for inspection, filtering, playback, and curation.*

| Interaction Need | Best Mechanism | Why |
| :--- | :--- | :--- |
| Describing a scene, movement, formation, or editorial mood | **Natural-language search bar + AI query expansion** (`PROPOSED`) | Open-vocabulary intent cannot be captured by rigid dropdowns. |
| Narrowing by duration, folder, disk availability, or profile | **Conventional faceted controls / chips** (`PROPOSED`) | Deterministic, zero-latency, inspectable, and reversible without token cost. |
| Clarifying ambiguous terms (e.g., Turkish *arabesk* = ballet *arabesque* vs music genre) | **Inline disambiguation / follow-up chip** (`PROPOSED`) | Resolves ambiguity in 1 click without a multi-turn chat thread. |
| Inspecting 20–50 candidate moments | **Visual contact sheets, filmstrips, hover scrubbing** (`OBSERVED_VISUAL_REFERENCE` / `PROPOSED`) | Spatial scanning of frames is orders of magnitude faster than reading text summaries. |
| Multi-step investigative research ("find all rehearsals where lighting changes mid-phrase, group by studio") | **Bounded research session / external Codex/Claude via MCP** (`PROPOSED`) | Conversational state is genuinely useful when hypotheses evolve across multiple queries. |

---

## 2. Qualified vs. Proposed Capability Boundary

| Capability | Current Status | Provenance |
| :--- | :--- | :--- |
| Shared VIP core + independent MCP server + desktop UI architecture | Approved direction; **integration pending** | `VERIFIED_SOURCE_CODE` (`2026-12-01` spec); `NOT_OBSERVED` in `src/` |
| EmbeddingGemma 2 + MediaPipe pose evidence | Historical spike candidates; **not yet admitted/qualified** in canonical product code | `OBSERVED_DEMONSTRATION` (spike); `NOT_OBSERVED` in `src/vip_fvs` |
| AI-assisted query rewriting, multi-query fusion, reranking | Approved product direction; **not yet implemented** | `PROPOSED` |
| Direct local semantic search fallback (no AI/offline) | Approved invariant; **not yet implemented** | `PROPOSED` |
| External Codex/Claude MCP workflows & session handoff | Approved direction (`Codex` preferred first headless client); **not yet implemented** | `PROPOSED` |

---

## 3. Natural-Language Search, Query Expansion & Multilingual Terminology

### 3.1 Single-Bar Entry with Transparent Expansion (`PROPOSED`)
- **Primary Entry:** A prominent **AI Search** bar (default surface) accepting natural language in English, French, or Turkish (`VERIFIED_SOURCE_CODE` in `PRODUCT.md`).
- **Transparent Query Plan:** When AI is active, VIP should display a compact, collapsible **"Query Plan"** strip beneath the search bar showing:
  1. **Interpreted Intent & Constraints** (e.g., movement + setting + camera framing).
  2. **Generated Sub-Queries** (e.g., canonical French term, English visual description, component motion, context).
  3. **Targeted Profiles** (e.g., `CONTEXT` ~10s, `ACTION` ~5s, `FINE` ~1s).
- **Why:** Prevents "black-box magic" and lets the researcher toggle or edit individual expanded queries without starting over.

### 3.2 Multilingual & Terminology Handling (`VERIFIED_SOURCE_CODE` / `PROPOSED`)
- **Canonical Preservation:** Keep canonical French terms and accents (e.g., *plié*, *dégagé*, *développé*, *pirouette*, *relevé*, *arabesque*, *attitude*, *tendu*).
- **Curated Aliases & Fuzzy Lookup:** Support Unicode normalization, case/diacritic-insensitive matching, and bounded Turkish/phonetic aliases (e.g., `arabesk → arabesque`, `atitüd → attitude`, `pile/pliye/plie → plié`, `tendo → tendu`, `degaje/degage → dégagé`, `develope/developpe → développé`, `piruet/pirüet → pirouette`, `röleve/releve → relevé`).
- **Ambiguity Guard:** Never silently override user intent. If a term is ambiguous (e.g., *arabesk* could mean ballet *arabesque* or Turkish music), present a non-blocking disambiguation chip (`Did you mean: Ballet pose (arabesque) | Music/genre (arabesk) | Search both`).
- **Local Fallback:** Without AI, execute the original query against local dictionaries/aliases and direct local semantic search; unknown terms remain searchable rather than blocked.

---

## 4. Conversational Discovery, Follow-Up Questions & Refinement

### 4.1 When Conversation Helps vs. When It Hurts (`EDITORIAL_INFERENCE`)
- **Hurtful (Avoid):** Requiring a chat bubble exchange to filter by folder, adjust time window, or ask "show me more like #3." Those belong to direct UI controls (filter chips, "Find Similar" button on a result card).
- **Helpful (Support):**
  1. **Refinement Drawer / Research Thread (Optional, Collapsible):** A side-panel or inline refinement strip where the user can type a follow-up (*"Exclude stage rehearsals, focus on studio mirrors"*, *"Narrow to moments with two dancers"*).
  2. **Proactive Bounded Clarification:** Only ask a follow-up question when query ambiguity would materially degrade recall/precision (e.g., compound constraints or ambiguous terminology).

### 4.2 Multiple Search Conditions & Compound Intent (`PROPOSED`)
- Support compound queries (e.g., *"soloist in blue costume, wide shot, slow movement, no audience"*).
- **Strict vs. Broad Match Separation:** Visually distinguish **Strict Matches** (all/most conditions supported by evidence) from **Broad Matches** (partial/contextual similarity) so the user understands why a result appeared.
- **Abstention:** If no indexed evidence supports a constraint, VIP must allow abstention (*"No strong matches for 'blue costume' in current index"*) rather than silently dropping the constraint.

---

## 5. Scope Selection, Visual-Reference Search & Related-Content Exploration

- **Scope Selection (`PROPOSED`):** Provide explicit, persistent scope pills next to the search bar:
  - *Archive Scope:* All Indexed Sources | Specific Folder/Collection | Online-Only vs. Including Offline Disks (cached previews).
  - *Temporal/Profile Scope:* Auto (multi-scale) | Scene/Context | Action | Fine Detail.
- **Visual-Reference Search & Related-Content Exploration (`PROPOSED`):**
  - Every result card and library item exposes **"Find Similar Moments"** (temporal interval similarity) and **"Find Similar Videos"** (whole-source similarity) as direct 1-click actions.
  - Drag-and-drop or frame-pinning from a filmstrip into the search bar acts as a visual-reference seed alongside optional text modifiers (*"like this frame, but faster"*).

---

## 6. Evidence-Backed Explanations & Uncertainty

VIP's evidence contract (`VERIFIED_SOURCE_CODE` in `PRODUCT.md` and `AGENTS.md`) forbids treating semantic scores as probabilities or fabricated exact cut boundaries. The UI must reflect this honestly:

1. **Evidence Basis Badges (`PROPOSED`):** Each candidate result card shows *why* it matched using grounded provenance:
   - `VISUALLY_OBSERVED` (e.g., contact sheet / frame match), `MATCHED` (e.g., lexical/alias match), `MEASURED` (e.g., source-native integer PTS/timebase), `AUDIO_OBSERVED`, or `EDITORIAL_INFERENCE`.
   - `NOT_OBSERVED` is shown explicitly when a modality or preview cache is absent.
2. **Candidate Interval Framing (`VERIFIED_SOURCE_CODE` / `PROPOSED`):** Display temporal locations as **candidate intervals** anchored to source-native PTS/timebase, not frame-accurate cut points.
3. **Score Transparency (`PROPOSED`):** Prioritize visual previews, match reasons, and source availability in the primary card; expose raw similarity scores, fusion ranks, and contributing sub-queries in a **diagnostic/inspector popover** for power users.

---

## 7. Saved Searches, Research Sessions & Structured Result Sets

- **Saved Searches (`PROPOSED`):** Users can save a natural-language query + scope + active filters as a **Saved Search** for recurring archive checks.
- **Research Sessions (`PROPOSED`):** A lightweight, inspectable **Research Session** captures a sequence of queries, refinements, and pinned candidate moments. Unlike a chat log, a Research Session is structured around **Queries → Candidate Sets → Pinned Moments (Collections)**.
- **Structured AI-Generated Result Sets (`PROPOSED`):** AI can group or summarize candidate moments (e.g., by source video, recurring motif, or confidence tier), but every group item must remain a **source-attributed candidate** linked to its immutable source identity and temporal interval—never a flattened text-only summary or an edit/timeline plan.

---

## 8. External Claude/Codex Workflows, Independent MCP & Session Transfer

### 8.1 Independent Headless MCP Access (`VERIFIED_SOURCE_CODE` / `PROPOSED`)
- The VIP MCP server runs **independently without an open GUI** (`PRODUCT.md`), sharing the single VIP core and local index.
- **Preferred First Client:** Native Codex MCP (`2026-12-01` spec); compatible with Claude or other MCP clients.
- **Bounded Read-Only Default:** MCP exposes structured discovery tools (single/multi-query search, similar moment/video retrieval, metadata filtering, candidate detail, cached contact sheets/filmstrips, pose evidence, inventory/availability, collections, index status). No unrestricted filesystem, arbitrary shell, or source-edit tools.
- **Opaque Identifiers:** MCP returns opaque source/candidate IDs and minimum necessary structured evidence; private local paths are resolved locally.

### 8.2 Transferring Externally Initiated Research Sessions into VIP (`PROPOSED`)
When a researcher conducts an investigation in Codex or Claude via MCP (e.g., running 10 exploratory queries and curating 15 candidate moments):
1. **Session / Result-Set Export:** The MCP client (or VIP core) can persist a **Research Session Manifest** (opaque source IDs, candidate intervals, query provenance, and agent rationale notes) into VIP's local workspace/Collections store.
2. **One-Click Visual Handoff:** Opening VIP (or refreshing the **Collections / Research Sessions** surface) immediately renders those externally discovered candidates as **visual contact sheets, filmstrips, and playable source intervals**—bridging headless AI reasoning with human visual inspection.

---

## 9. Direct Local Fallback & Explicit Disclosure Boundaries

- **Direct Local Fallback (`VERIFIED_SOURCE_CODE`):** When no AI account is connected, the provider is unavailable, a usage limit is reached, or the network is offline, VIP seamlessly falls back to **direct local semantic search + local dictionary/alias lookup**. The UI must clearly indicate `Local Mode (AI Unavailable)` without blocking search or library browsing.
- **Explicit Disclosure Boundaries (`VERIFIED_SOURCE_CODE`):**
  - **Local MCP ≠ Local Inference:** Using a local MCP server does not imply that the connected LLM (Codex/Claude) runs locally.
  - **Rights & Consent:** External media/derived-evidence disclosure to cloud providers requires explicit rights, participant consent where applicable, and supported account/API mechanisms (no quota bypass).
  - **Settings & Indicator:** VIP's **Settings** surface and active search header must clearly show whether AI assistance is **Connected (External Provider)**, **Local-Only**, or **Disabled**, and must never silently upload raw source media.
