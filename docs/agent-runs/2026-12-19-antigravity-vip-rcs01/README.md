# VIP-RCS-01 — Phase 0 Planning, Architecture & Decision Index

- **Campaign:** `VIP-RCS-01` — Reliability, Correctness & Scale Readiness (Phase 0 Planning & Architecture)
- **Campaign Mode:** Documentation-only + selective bounded generated-fixture diagnostics in `/tmp` (Benchmark Integrity Mode)
- **Working Branch:** `antigravity/vip-reliability-correctness-scale-20261219`
- **Target Draft PR:** `VIP Discovery RC02 — Reliability, Correctness & Scale Readiness (Teamwork)` → `codex/vip-operational-delivery-20261219` *(unmerged Draft)*
- **Current Checkpoint:** **Wave 1 Complete (Checkpoint 1 Seed)** — Wave 2 (`M4`) Active; Wave 3 (`M5-Draft`), Stage 3 (`Gate 2` + `Gate 1`), and `M5-Finalize` Pending
- **Privacy & Redaction:** Local user paths, private workspaces, and private media identifiers are redacted (`<USER_HOME>`, `<VIP_WORKSPACE>`, `<MEDIA_ROOT>`, `<PRIVATE_CORPUS>`).

> **Phase 0 Authority Notice:** Phase 0 authorizes architectural investigation, six-cycle iterative refinement, bounded generated-fixture diagnostics in `/tmp`, provisional implementation planning, durable documentation publication, and Draft PR updates. It does **not** authorize product code changes, operational app modification, real-media indexing, live model inference, dependency installation, or Gate promotion.

---

## 1. Verified Baseline, Ancestry & GitHub PR Inventory

Independently verified on `2026-12-19` via read-only `git` and `gh pr`:

| Artifact / Ref | Verified Commit SHA | Verified Tree SHA / Scope | State / Relationship |
|---|---|---|---|
| **Operational Implementation Baseline (`codex/vip-operational-delivery-20261219`)** | `d63a8e726186c6ef757916504238bc42a481596e` | Tree `7ed9a9a3f78b934727be5525735d56d38fac2ebb` | **PR #389** (`OPEN`, `isDraft: true`, base `main`, `mergeStateStatus: UNSTABLE`) — **Exact Campaign Base** |
| **Engineering Baseline (`codex/vip-personal-product-completion-20261219`)** | `ff7dd46a3f9b3ac080c76228833c0788ce188d94` | Tree `b39f45fe7bbc788a62de5ef7e4ef0f40831c3f04` | **PR #388** (`OPEN`, `isDraft: true`, base `main`, `mergeStateStatus: UNSTABLE`) — CP08 engineering candidate |
| **Independent Antigravity Audit Baseline (`antigravity/vip-independent-operational-audit-20261219`)** | `95597b96de23927f086d6d410ba7ad4bb33a44d8` | Tree `ba6217ad0d0f7ff22ec6b7f54be26ca4fb7ebd42` (14 audit docs) | **PR #390** (`OPEN`, `isDraft: true`, base `codex/vip-operational-delivery-20261219`, `mergeStateStatus: CLEAN`) |
| **Canonical `main` / `origin/main`** | `4dda87bdc4e90d2b30cfb23280e91827d7b2ae50` | Tree `149c5ecf218c331f9f3bc3bc8aad684727208475` | Protected ancestor; does **not** contain delivered product |
| **Campaign Working Branch (`antigravity/vip-reliability-correctness-scale-20261219`)** | Base `d63a8e726186c6ef757916504238bc42a481596e` | Docs-only under `docs/agent-runs/2026-12-19-antigravity-vip-rcs01/` & planned `docs/superpowers/` | Branched directly from operational baseline (never from `95597b96d`) |

**Verified Linear Ancestry (`git merge-base --is-ancestor`):**  
`4dda87bdc4e90d2b30cfb23280e91827d7b2ae50` (`main`) ≺ `ff7dd46a3f9b3ac080c76228833c0788ce188d94` (PR #388) ≺ `d63a8e726186c6ef757916504238bc42a481596e` (PR #389 / Campaign Base) ≺ `95597b96de23927f086d6d410ba7ad4bb33a44d8` (PR #390).

### Governance & Ruling Context
- **`VIP-RUL-436` Honesty Note:** `ORIGINAL_REQUEST.md` and PR #390 cite single-owner operational acceptance `PERSONAL_LOCAL_OPERATIONAL_ACCEPTED` under `VIP-RUL-436`. Direct inspection of `d63a8e726` confirms `docs/agent-runs/2026-12-19-operational-delivery/STATUS.md` records through `RUL-434` and `RUL-435` and does not yet commit the literal `VIP-RUL-436` string.
- **Product Scope (`PRODUCT.md` & `2026-12-01` Override):** Source-attributed natural-language video/moment discovery, quality-first reusable multi-scale local indexes, AI-first query expansion with local fallback, independent MCP server, shared core, and visual desktop library/search UI. Automated cutting, Reels/timeline, NLE, rendering, export, and Gate 3 QC remain **parked / preserved (not removed)**.
- **Completion-First Priority (`R164`):** Finish and harden the approved product before optional feature expansion (`docs/superpowers/specs/2026-12-08-vip-post-integration-completion-design.md`).
- **Additive Principal Architect Clarification (`2026-12-19T20:55:06Z`):** Restoring and unifying the approved Figma/`UI-04` native macOS desktop experience (`DiscoveryView`, collections, visual sample previews, source filenames, scores, diagnostics, canonical `VIP Discovery` product identity) over the single operational `DeliveryService` + shared-model-owner backend (`RCS-10` + `RCS-09`) is a **mandatory RC02 requirement**, not an optional visual extra.

---

## 2. Campaign Artifact Index

### Available Wave 1 & Living Control Deliverables (`docs/agent-runs/2026-12-19-antigravity-vip-rcs01/`)

| Artifact | Role / Milestone | Status | Summary of Contents |
|---|---|---|---|
| [`CAMPAIGN_LEDGER.md`](./CAMPAIGN_LEDGER.md) | `M5` Step 1 (Living Ledger) | **ACTIVE (Wave 1 Seed)** | Tracks Completed, Active, Pending, Blocked, and Independently Reviewed work plus the Exact Continuation Point for session resumption. |
| [`AUDIT_TRACEABILITY_AND_TEST_MATRIX.md`](./AUDIT_TRACEABILITY_AND_TEST_MATRIX.md) | `M1` + `M1-Diag` | **COMPLETED (Wave 1)** | Independently adjudicates all 52 PR #390 findings (`31 VERIFIED_DEFECT`, `16 VERIFIED_LIMITATION`, `5 PARTIALLY_VERIFIED_WITH_QUALIFICATION`, `0 FALSE_POSITIVE`), verifies local Python/Swift/FFmpeg baselines (`5,693` collected; `181+5` / `26/26` / `5/5` Swift / `6/6` build-release), records bounded `/tmp` Probes 1–5, reconciles all 16 `HTE-01`..`HTE-16` + `test_verify.py`, and traces `Findings ↔ REM-01..13 ↔ RCS-01..19`. |
| [`SIX_CYCLE_REFINEMENT_AND_ARCHITECTURE.md`](./SIX_CYCLE_REFINEMENT_AND_ARCHITECTURE.md) | `M2` (Refinement) | **COMPLETED (Wave 1)** | Verifies retained frozen invariants and executes six-cycle iterative refinement across Decision Families `D1` (RC02 scope boundary), `D2` (owner IPC/stale socket/`HEALTH`/cancel/reconcile), `D3` (`ffprobe`/`ffmpeg` TOCTOU/launcher/rollback parity), and `D4` (single-pass digest & artifact cache/`.DS_Store`/streaming scale split), cross-referencing `M3` for `RCS-10`. |
| [`PORTFOLIO_PRIORITIZATION_AND_QUALIFICATION.md`](./PORTFOLIO_PRIORITIZATION_AND_QUALIFICATION.md) | `M2` (Portfolio & Scale/Quality) | **COMPLETED (Wave 1)** | Full `RCS-01`..`RCS-19` ↔ `REM-01`..`REM-13` ↔ 52-finding traceability, classification across all 9 RC02 scope categories (`RCS-10` mandatory `RC02_REQUIRED_CORRECTNESS`), minimum coherent RC02 release vs. post-RC02 tracks, retained risk & acceptance authority register, `Levels 0–6` scale strategy (~400h target, anti-extrapolation rule), and `EN`/`TR` semantic retrieval qualification proposal (`RCS-18`). |
| [`NATIVE_UI_PRESERVATION_AND_INTEGRATION.md`](./NATIVE_UI_PRESERVATION_AND_INTEGRATION.md) | `M3` (Additive Clarification) | **COMPLETED (Wave 1)** | Delivers all 10 Additive Clarification sections: Design Authority Register, Architectural Lineage & `VIPDiscoveryQualification` diagnosis, Feature-Parity Matrix, Reuse Assessment, unified `DeliveryService` + `BridgeServer` integration design, 6-cycle unified `DiscoveryView` UX design, RC02 UI acceptance criteria, scoped packets `UI-P1`..`UI-P6`, Stage A/B/C GUI qualification strategy, and Unavailable Design Evidence Register. |

### Scheduled Wave 2, Wave 3 & Stage 3 Deliverables *(Pending — Not Yet Written)*

| Planned Artifact Path | Owner Milestone | Status |
|---|---|---|
| [`../../superpowers/specs/2026-12-19-vip-rcs01-design.md`](../../superpowers/specs/2026-12-19-vip-rcs01-design.md) | `M4` (Active Wave 2) | **IN PROGRESS** (`PROPOSED — PRINCIPAL ARCHITECT APPROVAL PENDING`) |
| [`../../superpowers/plans/2026-12-19-vip-rcs01-implementation-draft.md`](../../superpowers/plans/2026-12-19-vip-rcs01-implementation-draft.md) | `M4` (Active Wave 2) | **IN PROGRESS** (`PROPOSED — PRINCIPAL ARCHITECT APPROVAL PENDING`, Waves A–G + UI packets) |
| `docs/agent-runs/2026-12-19-antigravity-vip-rcs01/ORCHESTRATION_AND_EXECUTION_PACKETS.md` | `M4` (Active Wave 2) | **IN PROGRESS** (Antigravity capability assessment, cross-session protocol, Boost & Swarm packets) |
| `docs/agent-runs/2026-12-19-antigravity-vip-rcs01/PRINCIPAL_ARCHITECT_DECISION_PACKET.md` | `M5-Draft` → `M5-Finalize` | **PENDING** (after `M4`) |
| `docs/agent-runs/2026-12-19-antigravity-vip-rcs01/INDEPENDENT_ARCHITECTURE_REVIEW.md` | Stage 3 `Gate 2` Reviewer | **PENDING** (after `M5-Draft`) |
| `docs/agent-runs/2026-12-19-antigravity-vip-rcs01/HANDOVER.md` | `M5-Draft` → `M5-Finalize` | **PENDING** (terminal Phase 0 handover) |

---

## 3. Evidence Separation Discipline

All campaign documents strictly maintain canonical assertion classes (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`, with `NOT_OBSERVED` strictly as an availability marker) across six non-interchangeable tiers:
1. **Verified Repository State (`d63a8e726`, `95597b96d`, `ff7dd46a3`, `4dda87bdc`)**
2. **Verified Generated-Fixture Behavior (Offline Unit Suites & `/tmp` Probes 1–5)**
3. **Previously Reported Operational Evidence (`STATUS.md` `RUL-434`/`435`, cited `VIP-RUL-436`)**
4. **Current Operational Behavior (`NOT_OBSERVED` in Phase 0)**
5. **Theoretical Capacity Estimates (Code-Constant Arithmetic Bounds)**
6. **Independently Measured Scale & Retrieval Performance (`NOT_OBSERVED` in Phase 0; deferred to `RCS-17`/`RCS-18`)**
