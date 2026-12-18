# VIP — Critical Path & 31-Packet Reconciliation

**Mission:** `VIP-SWARM-RECOVERY-2026-12-18` | **Source:** `4dda87bd:docs/superpowers/plans/2026-12-17-vip-discovery-packets.md` & `78246b60:.../F23/ACCEPTANCE.md`

---

## 1. Status of All 31 VIP-FIN-26 H3 Packets

| Status | Count | Packets | Evidence Basis |
|---|---|---|---|
| **Accepted (scoped synthetic/static)** | 14 | `A11`, `A12`, `A21`, `B11` (static), `B21`, `B22`, `C21`, `D13`, `D21`, `D22`, `E11` (omitted from F23), `E12`, `F11` (separate lineage), `F21` | `VERIFIED_RECEIPT_SCOPE` (local/unpushed branches) |
| **Partial** | 3 | `F23` (`78246b60`/`50589cf5`, omits `E11`), `D11`, `D12` (projected via `D22`, no standalone receipts) | `VERIFIED_SOURCE` / `CONTRADICTED` vs full integration |
| **Blocked** | 4 | `B12` (Release `M`, paused `RUL-275`), `F12` (Release `N`, held), `D23` (fixture + `F12` + Defects A/B/E), `C11` (Release `P`, `REPORTED_ONLY` 8 videos, 0 Git artifacts) | `VERIFIED_RECEIPT_SCOPE` / `NOT_OBSERVED` in Git |
| **Not Observed / Unstarted** | 10 | `C12`, `A22`, `B23`, `C22`, `C23`, `C24`, `D24`, `E21`, `F22`, `F24` | `NOT_OBSERVED` |
| **Total** | **31** | *(Reels/editing/export & 400h archive scale are parked outside this denominator)* | |

---

## 2. Minimal Critical-Path DAG (Hard Edges vs Chosen Proof-Policy Edges)

### Hard Technical / Data / Authority Edges (Cannot Be Bypassed)
1. **`R1` Convergence (`F23` + `E11` `mcp_server.py` + `RUL-202` env)** → hard code prerequisite for `E21` and unified testing.
2. **`B12` (Release `M`: bounded local EG2 forward pass)** **||** **`C11` (Authority `P`: Owner admits 5–10 local videos)** → hard runtime/data prerequisites for `A22`.
3. **`A22` (Build/admit 1 library generation)** → **`B23` (Smoke query + negative control)** → hard data prerequisite for `E21` and `D24`.
4. **`R3` (Desktop Defects A–E)** + **`R4` (Media/Retrieval hazards)** → hard code prerequisites for `D24` (note: **`E21` headless MCP has ZERO dependency on `R3`, `F11`, `F12`, or `D23`**).
5. **`E21` (Headless MCP) + `D24` (Live Desktop)** = **First Usable Slice**.
6. **`C12` → `C22` → `C23` → `C24`** = **Useful Pilot** (human truth + second judge + scoring).
7. **`F22` (Measured scale/restart/offline) + `F24` (Release)** = **Discovery v1**.

### Chosen Proof-Policy Edges (Changeable by Owner Ruling)
- **`F11 → F12 → D23` (Generalized Stage-2 Sandbox Harness):** `2026-12-17-vip-discovery-packets.md:101` explicitly allows superseding Stage 2 with a demonstrably adequate alternative. Replacing `F12` with a proportionate local startup/clean-exit/refusal check unblocks `D24` without relaxing `O_NOFOLLOW` or privacy invariants.
- **`C12–C24` before First Usable Slice:** Required for **Useful Pilot / Discovery v1**, not for an honestly labeled **First Usable Slice** (`E21 + D24`).
- **Manual 155-path blob projection:** Replace with normal Git branch convergence.

---

## 3. Merge / Replace / Park / Reorder Recommendations

- **MERGE:** Consolidate `F23` + `E11` (`mcp_server.py` + tests) + `R3`/`R4` fixes into one pushed convergence branch.
- **REPLACE:** Supersede `F11 → F12` Stage-2 harness for local single-owner `D24` with a proportionate local startup/refusal/clean-exit check; replace ad-hoc venvs with one pinned `RUL-202` env.
- **PARK:** Park `VIPSandboxQualification` expansion, `F22` 400h scale, and `C22–C24` until **First Usable Slice (`E21 + D24`)** is witnessed.
- **REORDER:** Run **`E21` (MCP client)** immediately after `B23`—delivering the first live user discovery without waiting on UI fixes or `F12`.

---

## 4. Effect of Recovery Options on Critical Path

- **Option A (Continue `VIP-FIN-26` as-is):** Blocked by `F12` + `B12` + missing `mcp_server.py` + Desktop Defects A–E; highest coordination overhead.
- **Option B (Simplified Product-First Qualification — Recommended):** Decouples `E21` from UI, supersedes `F12` for local `D24`, focuses engineering on `R1–R4`, reaches First Usable Slice in the fewest steps.
- **Option C (Staged Limited Delivery):** Similar to B, but if demonstrated on synthetic/fake-embedder only, does not prove real `B12` retrieval.
- **Option D (Broad Rewrite):** Rejected; discards 14 verified components and PTS/snapshot invariants.
