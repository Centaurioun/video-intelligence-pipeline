# VIP — Architectural Simplification & Alternatives

**Mission:** `VIP-SWARM-RECOVERY-2026-12-18` | **Status:** Static Audit (`VERIFIED_SOURCE`)

---

## 1. Decision Archaeology & Governance Drift

- **Product Pivot (`VERIFIED_SOURCE`):** `2026-12-01` (`PRODUCT.md`, `2026-12-01-vip-ai-first-mcp-retrieval-design.md`) replaced Reels/editing (`ADR-0004`, Gate 3 parked) with local-first AI-assisted video/moment discovery + independent MCP. `2026-12-17` (`VIP-FIN-26`, `2026-12-17-vip-discovery-finish-design.md`) staged H0 into **First Usable Slice → Useful Pilot → Discovery v1 → ~400h**.
- **Governance Drift (`CONTRADICTED`):** `4dda87bd:AGENTS.md:3-8` still cites Dec 8 R164 (`6dbdc3c4`) as the current planning frontier, contradicting `docs/INDEX.md:3` and `01_CURRENT_STATE_AND_HANDOFF.md:1` (Dec 17 `VIP-FIN-26`). `ASTRA_DECISION_REGISTER.md` mixes timeless invariants (D05–D11, D17, D19–D20) with Gate-0-only limits (D03, D22, D26–D30) both marked `FROZEN_NOW`.
- **Surviving Legacy Constraints (`VERIFIED_SOURCE`):** `candidate_quality.py:21` imports `.reels_contracts`; `cli.py:25,364-367` imports `real_plan`/`gate3`; `bridge.py:1399-1402`, `cli.py:2549`, and `mcp_tools.py:41,69` retain `SYNTHETIC_ONLY` hard-gates in product entrypoints.

---

## 2. Invariants vs Proportionate Controls vs Avoidable Complexity

| Category | Items | Action |
|---|---|---|
| **Non-Negotiable Invariants** | Immutable source bytes & opaque `occurrence_id`/`revision_id`; 5 evidence classes + `NOT_OBSERVED`; source-native integer PTS & rational timebase (never nominal FPS on VFR); immutable `space_id`/`representation_id`; honest offline/empty states. | **KEEP** |
| **Proportionate Operation-Local Controls** | Fail-closed external egress/disclosure consent; `O_NOFOLLOW`/regular-file checks; bounded IPC frames (`MAX_LINE_BYTES=65_536`); revocation-checked playback policy; process-group watchdog with teardown reserve. | **KEEP (operation-local)** |
| **Avoidable Complexity** | 6 overlapping search stacks + `pilot_*`/`ordinary_v2_*`; dual Desktop modes (`Workspace` vs `PersonalLocal`); 20+ startup CLI flags & multi-layer SHA-256 pinning for single-owner local launch; `experiments/persistent_local_index/` living in `experiments/`; manual 155-path blob projection; append-only `AGENTS.md` palimpsests. | **SIMPLIFY / CONSOLIDATE** |

---

## 3. Comparative Matrix of Recovery Alternatives

| Dimension | Option A: Continue `VIP-FIN-26` As-Is | **Option B: Simplified Product-First Qualification (Recommended)** | Option C: Staged Limited Delivery (Synthetic/Fake-Embedder First) | Option D: Broad Rewrite |
|---|---|---|---|---|
| **Reusable Components** | All 14 `COMPONENT_VERIFIED` packets | All 14 + `E11` (`mcp_server.py`) + `gate0/media` + `video_persistence.py` | Same as B, minus real `B12` | Discards 14 verified components |
| **Guarantees Retained** | Full Stage-2 + `F11→F12` | All invariants + `O_NOFOLLOW` + clean-exit + refusal; `D3` retained for pilot | Same as B, but real semantic quality unproved | Must re-prove from scratch |
| **Changed/Removed Proof** | None | Supersedes `F11→F12` for local `D24` (`packets.md:101`); decouples `E21` from UI | Defers `B12` real EG2 | All |
| **Real Blockers** | `F12`, `B12`, missing `E11`, Defects A–E | `R1` (`E11`), `R2` (`B12` Phase 0/1), `R3` (Defects A–E), `R4` (Media/Stack B) | `R1`, `R3`, `R4` | Full rebuild |
| **User Value** | Slowest to first live discovery | **Fastest honest path to `E21` + `D24` First Usable Slice** | Demo-only; risks false confidence without `B12` | Highest delay & regression risk |
| **Effort Band** | High (process + code) | **Medium (bounded `R1–R4`)** | Low–Medium | Very High |
| **Falsification Trigger** | — | `B12` Phase 1 hits unresolvable MPS `SIGSEGV` or `D24` reveals deeper Swift/AVFoundation blocker | Owner rejects synthetic-only demo | — |

---

## 4. Keep / Retire / Defer / Replace Summary

- **KEEP:** `gate0/media/` contracts, `video_persistence.py`, `mcp_tools.py`, `mcp_server.py` (`33cd0c27`), `collections.py`, `retrieval_study_{adapter,run}.py`.
- **RETIRE / CONSOLIDATE:** Merge `F23` + `E11` into one pushed branch; consolidate 6 search stacks into **one canonical First Usable Slice path**; remove `SYNTHETIC_ONLY` locks from product entrypoints.
- **DEFER / PARK:** `VIPSandboxQualification` expansion, `F22` 400h scale, `C22–C24` human study (until after First Usable Slice), and Gate 3 Reels/editing.
- **REPLACE:** Supersede `F11 → F12` for local `D24` with a proportionate local startup/clean-exit/refusal check; replace ad-hoc venvs with one pinned `RUL-202` env.
