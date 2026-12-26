# VIP — Recovery and Completion Plan (`PROPOSED_NON_EXECUTABLE`)

**Mission:** `VIP-SWARM-RECOVERY-2026-12-18` | **Status:** `PROPOSED_NON_EXECUTABLE` — Requires explicit Owner review and authorization before any code, runtime, Boost, or Teamwork execution. **Preserves `VIP-RUL-275` pause and all operational holds.**

---

## 1. Smallest Necessary Next Owner Decision

1. **Authorize Option B** (Simplified Product-First Qualification) and **supersede `F11 → F12`** for single-owner local `D24` with a proportionate local startup/clean-exit/refusal check (`2026-12-17-vip-discovery-packets.md:101`).
2. **Authorize `R1` (Convergence + `E11` restore)** and **`R2` (1-attempt `B12` Phase 0/1 diagnostic probe, release `M`)**.
3. **Authorize `R3` (Desktop Defects A–E)** and **`R4` (Media/Retrieval hardening & canonical Stack B unification)** in parallel (`Teamwork`-eligible).
4. **Confirm `C11` admission** of 5–10 local videos (release `P`) when ready for `R5` (`A22 → B23 → E21 + D24`).

---

## 2. Bounded Recovery Packets

| Packet | Owner / Mode | Hard Predecessors | Parallel Eligible | Affected Paths / Interfaces | Existing Evidence to Reuse | Minimal Change / Decision | Targeted Acceptance & Negative Check | Allowed Inputs / Approvals | Stop / Rollback | Effort / Confidence | Deliverable & Integrator |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **R1: Convergence & `E11` Restore** | Integrator | None | No (base) | `src/vip_fvs/mcp_server.py`, `tests/vip_fvs/integration/test_{mcp_server,personal_local_mcp}.py`, `requirements/` | `50589cf5`, `33cd0c27` (`E11`), `RUL-202` | Cherry-pick `E11` onto `50589cf5`; pin `mcp`+`anyio` in single `RUL-202` env; push 1 branch | Non-skipped `test_mcp_server.py`, `test_personal_local_mcp.py`, `test_desktop_shared_retrieval.py` | Repo-only; Owner branch auth | Revert branch if `E11` conflicts | Small / High | Pushed convergence branch / Main Integrator |
| **R2: `B12` Phase 0/1 Diagnostic Probe** | Runtime (`Boost` ONLY if Phase 1 hits native `SIGSEGV`) | `R1` | Yes (with `R3`/`R4`) | `src/vip_fvs/eg2_qualification.py`, `eg2_model_loader.py`, `eg2_candidate_identity.py` | `0061c8c6` (`R223`, `R233`), `f2cc0cf5` lock | Add `start_new_session=True`, `os.killpg`, 15s teardown reserve; decouple retired R221/R223 pins; run Phase 0 (env/MPS) + Phase 1 (1 text + 1 singleton image + MPS teardown) | Parent-written durable receipt; Phase 0 `exit 0`; Phase 1 finite `(1,768)` L2 + clean exit. *Neg:* `SIGSEGV` or timeout triggers `Boost` | Synthetic-only, 0 real media; Release `M` | Stop after 1 attempt; preserve stderr/receipt | Small–Med / High | `B12` receipt / Main Integrator |
| **R3: Desktop Live Wiring (Defects A–E)** | Desktop (`Teamwork`) | `R1` | Yes (with `R2`/`R4`) | `src/vip_fvs/bridge.py`, `apps/macos/VIPDesktop/Sources/{VIPDesktopApp,BridgeContracts,LibraryWorkspaceViews,PersonalLocalDiscoveryViews}.swift` | `50589cf5` SwiftUI + `BridgeEnvelopeTests` | Wire `media_presentation_authority` in `bridge.py:main()`; connect `sourcePresentation`; add `AVPlayer.seek(to: CMTime)` + `collection_add_window`; expose `realEG2*`; persist settings; add `willTerminate` | Live `VIPDesktop` <-> `vip_fvs.bridge` smoke; `AVPlayer.seek` PTS check; *Neg:* `O_NOFOLLOW` / missing-config refusal | Synthetic/local fixtures; Engineering auth | Revert PR/commit | Medium / High | Live UI PR / Main Integrator |
| **R4: Media & Stack B Unification** | Media + Retrieval (`Teamwork`) | `R1` | Yes (with `R2`/`R3`) | `src/vip_fvs/{real_source_probe,discovery_service,preview_cache,personal_local_video,personal_local_library_search,video_retrieval}.py` | `gate0/media/`, `multi_query.py` | Fix `real_source_probe` 3× `read_bytes()`; replace full-file SHA-256 on seek; fix `preview_cache` `O_NOFOLLOW` order; allow negative PTS; wire terminology + no-match threshold + single-read cache into Stack B | Unit + integration tests on VFR/negative-PTS/symlink-refusal/no-match | Synthetic fixtures; Engineering auth | Revert PR/commit | Medium / High | Hardened Stack B / Main Integrator |
| **R5: First Usable Slice (`A22→B23→E21+D24`)** | Operator + Client | `R2`, `R3`, `R4`, `C11` | `E21` \|\| `D24` | `A22`, `B23`, `E21`, `D24` | `C11` (5–10 videos) | Build 1 generation (`A22`), run smoke + negative control (`B23`), witness headless MCP (`E21`) and live Desktop (`D24`) | Witnessed `E21` + `D24` parity, seek, save, restart, reopen | Owner `C11` admission + `D24` auth | Park `D24` if UI fails; keep `E21` | Medium / Med | Slice acceptance / Owner |
| **R6: Useful Pilot (`C12→C22–C24`)** | Study Team (`Owner` for `C12`) | `R5` | No | `retrieval_study_{adapter,run}.py`, `metrics.py` | `C21` harness | Finalize `C12` protocol (incl. multilingual ballet), collect human truth + 2nd judge, run `C24` | `C24` blinded metrics | Owner `C12` + human judges | Negative/inconclusive is valid result | Medium / Med | Pilot report / Owner |
| **R7: Discovery v1 (`F22+F24`)** | Release | `R6` | No | `F22`, `F24` | `R5`–`R6` | Measure supported library size, restart/offline recovery, installable candidate, first-user acceptance | `F24` release checklist | Owner `F24` auth | Hold release | Medium / Med | Discovery v1 / Owner |

---

## 3. Six-Cycle Iterative Refinement Record

1. **Product Scope:** *Initial:* Audit all 31 packets equally. *Challenge:* `2026-12-17` spec separates First Usable Slice from Useful Pilot (`C12–C24`) and Discovery v1 (`F22–F24`). *Revision:* Tiered `R5 → R6 → R7`; parked 400h/Reels. *Uncertainty:* Exact `C11` video count.
2. **Repository Evidence:** *Initial:* Audit `main` (`4dda87bd`). *Challenge:* `main` lacks `apps/` and `F23`; `50589cf5` lacks `mcp_server.py`. *Revision:* Reconciled `4dda87bd`, `50589cf5`, `78246b60`, `33cd0c27`, `0061c8c6`. *Uncertainty:* Private `B12`/`F12`/`C11` logs remain `NOT_OBSERVED`.
3. **Dependencies:** *Initial:* Assume `F12` blocks everything. *Challenge:* `E21` (MCP) has zero UI/`F12` dependency, while `D23`/`D24` are blocked by code Defects A–E regardless of `F12`. *Revision:* Decoupled `E21`; paired `R3`/`R4` with `F12` supersession. *Uncertainty:* Whether `B12` Phase 1 is `exit 1` or `SIGSEGV`.
4. **Parallelism:** *Initial:* 8-lane wave. *Challenge:* Sequential dependencies between `inventory` and specialist lanes. *Revision:* Rolling frontier (`inventory` → `media`/`mcp`/`evidence` → `verifier`) + `Teamwork` for `R2`/`R3`/`R4`. *Uncertainty:* Host Mac concurrency limits.
5. **Failure / Safety:** *Initial:* Relax `F12` broadly. *Challenge:* Verifier flagged shortcut risks (orphan Bridge on `Cmd+Q`, `O_NOFOLLOW` bypass, Stack B no-match false positives). *Revision:* Required clean-exit + `O_NOFOLLOW` + no-match threshold in `R3`/`R4`; kept `D3` for pilot. *Uncertainty:* `AVPlayer` VFR seek accuracy on macOS.
6. **Execution Simulation:** *Initial:* Jump to `D24`. *Challenge:* `R1` (`mcp_server.py` + `RUL-202` env) and `R2` (`B12` Phase 0/1) must precede `A22`/`B23`/`E21`. *Revision:* Ordered `R1 → (R2 || R3 || R4) → R5 (E21 || D24)`. *Uncertainty:* None on static order.

---

## 4. Verifier Disposition

Independent adversarial `verifier` (`#21`, Gemini 4 Neon Medium) **CONFIRMED** all P0/P1 source claims (with 2 minor line-number offsets corrected and `eg2_candidate_identity.py` R234/R251 schema nuance incorporated) and **CONFIRMED** Option B's `F11 → F12` supersession and `E21` decoupling as spec-compliant provided `R3`/`R4` guard clean-exit, `O_NOFOLLOW`, and Stack B no-match thresholds.
