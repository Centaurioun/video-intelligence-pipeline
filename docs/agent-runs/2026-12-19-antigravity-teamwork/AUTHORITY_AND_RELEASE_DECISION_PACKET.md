# Consolidated Principal Architect & Owner Authority Decision Packet (2026-12-19)

**Campaign Branch:** `antigravity/vip-teamwork-completion-20261219`  
**Status:** `INERT_DECISION_PACKET` — prepared from verified host custody and combined-tree checks; creates no operational authority on its own.  
**Purpose:** Track the consolidated external operational releases / host deployments for TW2 (B12 — now **CLOSED / PASSED**), TW3 (A22/B23 — **sole remaining host/Owner prerequisite**), TW4 (D24/E21), and TW5 (F22/C22–C24) on this Mac.

---

## 1. TW2 — B12 Controlled Local Runtime Qualification (**CLOSED — VERIFIED / PASS: `b12-rul363-operational-06`, `VIP-RUL-370`**)

- **Qualification Verdict:** **`B12_OPERATIONAL_06_SYNTHETIC_QUALIFICATION_PASS`** under `VIP-RUL-370` (100% PASS across worker, supervisor, and outer deadline observer).
- **Verified Immutable Target & Code Commitments (C1-H):**
  - Target commit / tree: `d8cf5ab9849d2e6b8a0f0f616d303eb7babd52bb` / `1a8f3e772738f079fee14b7d0ae72e41757fc88c` (Gate 1: `477 passed, 1 skipped` pytest + `331 passed, 7 skipped` Swift; Gate 2: PASS).
  - Consumed `src/vip_fvs/eg2_model_loader.py`: `08f09d2f...` / `331a7f1b...`; `src/vip_fvs/eg2_candidate_identity.py`: `b9bc39e2...` / `32765e1e...`.
  - Locked runtime (`requirements/vip-eg2-mps-py313-darwin-arm64-v2.lock`): `f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b`.
  - Protected EG2 model revision: `f9972ac22e696a105c482202646979e33e4b5a1e` (`weights_sha256`: `197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79`, `processor_digest`: `168f6a08522f3ce5dea596d94d003af2fd691742d4f41fe1f9d8cce76bfbf69c`, `model_inventory_sha256`: `2769fd6bf11808a068d036c5acc51a7a245a6dd6e77d00d7a0037960cc1f3e50`).
- **Verified Harness, Test, & Execution Evidence Digests (SHA-256):**
  - `test_execution_successor_v4.py`: `a58a8f35d9a4c979010228c123e68a134821dde99998041ffffcfab6c2f1e22d`
  - Inert `b12_execution_successor_v6b.py`: `6527ad1c8d807028bacf2717645e48270357b47da70fdca36b788895b2027323`
  - `test_execution_successor_v6b.py`: `e926a19854c0bd65f5e523bb0c13fda7edbcc525fb99d9f56d9684337b111b49`
  - Activated `b12_execution_activated_rul370.py`: `eec852ef18d34372a2465490f3e1a06345319da87fbe4e986516c1f8ca385886`
  - `b12-execution-result.json`: `8cbce3acdb855efa72651e41ee359f9af73fa609d2740280c6f2f4165116a869`
  - `outer-observer-result.json`: `2ff30f0130219599d3ed7ae5e0258e6ed66e30eedf4f82a7a50ba84c1af61990`
- **Observed Physical Qualification Metrics (`b12-rul363-operational-06`):**
  - Runtime path: `direct-modality-v2`, MPS `bfloat16`; `constructor_entry_count = 1`, `constructor_completion_count = 1`, `processor_observation_count = 2`, `model_entry_observation_count = 3`.
  - Synthetic outputs: text `[1, 768]` & image `[2, 768]` `float32`, finite, L2 unit-norm `[1.0]` / `[1.0, 1.0]`.
  - Resource bounds: Peak RSS `1,208,926,208` B (`1.126 GiB` < `4 GiB` abort), Peak MPS `2,665,283,584` B (`2.482 GiB` < `6 GiB` abort), `72` resource observations / `65` fresh MPS observations (`~7.8 Hz`).
  - Execution & containment: `10.136 s` supervisor / `10.646 s` observer (`returncode = 0` across worker, supervisor, observer), `DETACHED_VERIFIED`, `0` survivors, all 4 IPv4/IPv6 egress probes `DENIED_BY_POLICY`.
- **Preserved Historical Evidence:** Historical frozen RUL278/RUL311/RUL332 artifacts (`recovery-v2-rul278-successor/`) and consumed historical failed attempts `b12-rul363-operational-01` through `b12-rul363-operational-05` remain preserved untouched as immutable consumed evidence.
- **Status:** **CLOSED / PASSED** — no further TW2 B12 action required.

---

## 2. TW3 — A22 / B23 Deployment Operational Trust & Sample Execution

- **Live Verified Host Custody (`/Library/Application Support/Centaurioun/VIP/`):**
  - Path chain `/` -> `/Library/Application Support/Centaurioun/VIP/SourceAuthorityHelper` passes `root_protected_deployment_path() == True` (`root:wheel`, non-symlink, no group/other write, no extended ACLs).
  - **`SourceAuthorityHelper` (PRESENT & VERIFIED):** `root:wheel` `-rwxr-xr-x`, `269408` bytes, `bundle_identifier = org.centaurioun.vip.SourceAuthorityHelper`, `team_identifier = VF4LJB772J`, `signer_profile = APPLE_DEVELOPMENT_LOCAL_V1`, `entitlements = {}`, `code_signing_options = ["CS_REQUIRE_LV", "CS_RUNTIME"]`, `executable_sha256 = 22881fbeecf5090f211645863a19b03d2e10ac75bde583424a29f01fff8fe2b7`, `leaf_certificate_sha256 = 94c1d4ed57421e3ca9f4ba861f0610a84e0e25eb9210d83631ea04fa86a8d1c2`; live `check_code_identity` == **`True`**.
  - **`owner-key-pin.json` (PRESENT & VERIFIED):** `root:wheel` `-rw-r--r--`, SHA-256 `6a48d26d45b4956cd28827d6b8eafc21108b079ba5b0ccb6c2da39d49dad1a73`; enrolled Owner key `key_ref = vip.source-authority.owner.63e4455c-1489-4620-abcb-f1524274806f`, `fingerprint_sha256 = abe2c980463b44c71f8285efa9a429138ab6dc7ae0880453cd9c980a3d293d6d`; live read-only `SourceAuthorityHelper public-key` match == **`True`**.
  - **Missing Files (`operational-trust.json` & `operational-trust.sha256` — `VIP-RUL-363 §3.1` Independent Verification `VERIFIED_PASS`):** Required by `src/vip_fvs/pilot_trust_config.py::load_pinned_operational_trust_config()` (`vip_fvs.operational_trust_config.v3`, `scope_id = VIP07-R193-STAGE2`, `ECDSA_P256_SHA256`, roles `BUILD`, `OUTPUT_ATTESTATION`, `RETRIEVAL`). Exact canonical `operational-trust.json` payload (config ID `vip07-owner-local-trust-20261218-v1`, window `2026-12-18T00:00:00Z`–`2027-06-18T00:00:00Z`) has been dry-run verified in-memory and independently certified **`VERIFIED_PASS`** (`16b4a178`) with exact SHA-256 **`2bb3163f85097d3946536225b7a3f2815d3449d8a96b4917aa2c775b5b55c3e0`**. Exact non-destructive Owner `sudo install -o root -g wheel -m 0644` command has been handed to Owner for root-owned installation (no private signing key required for `operational-trust.json` itself; downstream Strict Authority `ordinary_v2_build` / `local_v2_authority` grant envelopes use the already-enrolled Owner key via `SourceAuthorityHelper sign`).
  - **Sample Inventory Verification (`/Users/yusuf/Movies/ballet-samples`):** All **8 / 8** `.mp4` files (`339,656,925` bytes total, `590.236294 s`) verified read-only and match `/Users/yusuf/.codex/private/vip-fin-26/C11/inventory.json` and `C11/admission-record.json` (`ADMITTED`) **100% byte-for-byte** (exact SHA-256 match, zero missing, zero extra, zero mutations); `C12` protocol freeze (`VC12 SATISFIED`) is present.
- **SOLE Remaining External Host / Owner Action (TW2 B12 is now CLOSED / PASSED):** Owner executes root-owned `sudo install` of `/Library/Application Support/Centaurioun/VIP/operational-trust.json` (`2bb3163f85097d3946536225b7a3f2815d3449d8a96b4917aa2c775b5b55c3e0`) + `operational-trust.sha256` and signs the A22/B23 grants via Owner Secure Enclave (`SourceAuthorityHelper`), unlocking TW3 (`A22` real sample indexing + `B23` semantic retrieval), TW4 (`D24` real-media Desktop journey + `E21` real-EG2 MCP serving), and TW5 (`F22` real-workload performance measurements).

---

## 3. TW4 — E21 Independent MCP + Real EG2 Runtime Environment (`VIP-RUL-363-ENV-01`: COMPLETE & VERIFIED)

- **Observed Dependency Split & Completed `ENV_ADMIN` Build (`VIP-RUL-363-ENV-01`):**
  - **A22, B23, and D24 (`bridge.py` / `VIPDesktop`):** Require **zero** environment changes — `bridge.py` does not import `mcp`, so `VIPDesktop`'s `--python-path` can use the unmodified protected EG2 runtime directly.
  - **E21 (`mcp_server.py` with real EG2):** `mcp_server.py` imports `mcp==2.3.0` at module load AND executes `SentenceTransformer` in-process.
  - **Completed 2-Step Offline `uv` Build (`COMPLETE & VERIFIED`):** Under `VIP-RUL-363-ENV-01`, serialized `ENV_ADMIN` created `/Users/yusuf/VIP-Workspace/environments/vip-eg2-v2-mcp-py313` (CPython `3.13.18` `arm64`, offline `0` network bytes, `65` packages total: `49` `vip-eg2-mps-py313-darwin-arm64-v2.lock` pins from `--cache-dir /Users/yusuf/VIP-Workspace/runtime/cache/uv` + `16` exact MCP-only pins from `vip04-mcp.lock` via `--cache-dir ~/.cache/uv`, retaining EG2's `httpcore2==2.18.1`, `httpx2==2.18.1`, and `idna==3.21`).
  - **Post-Build Verification:** `uv pip check` **PASS**, model-free MCP stdio smoke test **PASS**, `.venv` (`6c0aff86...`) and protected EG2 runtime (`bbb5e24b...`) **100% unchanged**; manifest digest `fce1fe2e...`, resolved lock digest `1615810a...`.
- **Remaining E21 Gate:** TW2 (`B12`) is **CLOSED / PASSED** and the E21 environment (`VIP-RUL-363-ENV-01`) is **COMPLETE & VERIFIED**; real-EG2 E21 serving now awaits only TW3 (`A22`/`B23`) sample generation (sole remaining host/Owner blocker: Owner `sudo install` of `operational-trust.{json,sha256}` + Owner Secure Enclave A22/B23 grant signing).

---

## 4. TW5 — C22–C24 Human Utility Study Prerequisites

- **Observed Status:** `C11` admission and `C12` cumulative protocol freeze (`RUL-249`) exist; `additional_judges` / `SECOND_JUDGE_AUTHORIZATION` remains `PENDING_EXPLICIT_IDENTIFICATION`.
- **Disposition:** `BLOCKED_HUMAN_EVIDENCE` (non-blocking for first usable local sample slice, per PR #387 §5 TW5). Formal positive utility and full Discovery v1 acceptance remain unclaimed until two independent qualified human judges execute `C23` and `C24` recomputes fixed metrics.
