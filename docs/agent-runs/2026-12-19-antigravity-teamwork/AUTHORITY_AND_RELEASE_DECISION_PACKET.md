# Consolidated Principal Architect & Owner Authority Decision Packet (2026-12-19)

**Campaign Branch:** `antigravity/vip-teamwork-completion-20261219`  
**Status:** `INERT_DECISION_PACKET` — prepared from verified host custody and combined-tree checks; creates no operational authority on its own.  
**Purpose:** Provide the single consolidated set of external operational releases / host deployments required to unblock TW2 (B12), TW3 (A22/B23), TW4 (D24/E21), and TW5 (F22/C22–C24) on this Mac.

---

## 1. TW2 — B12 Controlled Local Runtime Qualification Release

- **Current Blocker (4 Deterministic Blockers + 2 Operational Race Hazards in `b12_execution-rul311.py`):**
  - `/Users/yusuf/.codex/private/vip-fin-26/B12/recovery-v2-rul278-successor/B12-RUL332-INERT-DECISION-PACKET.json` (`8e73f35a1ed030257b1a5f3033f74a90c75afb0119272a779a2338f627954967`) remains `activation: "HELD"`, `operational_release_authorized: false`, `attempt: {"id": "b12-rul292-prospective-01", "state": "UNCREATED_UNCONSUMED"}` (all historical RUL278/RUL311/RUL318/RUL332 artifacts remain frozen and untouched).
  - End-to-end audit of `candidate/b12_execution-rul311.py` (`f007dfd0e2558d77f91d348a1c79bc9569d0188cf51334b275a4eb7bb68253de`) identified **4 deterministic execution blockers**:
    1. **40-hex Git blob vs 64-hex SHA-256 mismatch:** `validate_release` (line 858) pins the historical 40-char Git blob SHA-1 (`3408dccc81acdfb4f42f43ed9ec1cc5716653c26`), whereas `collect_runtime_preflight` (lines 959–962) and `_load_accepted_loader` (lines 978–980) compare a 64-char `hashlib.sha256` digest against `release["loader_blob"]` (mathematically unsatisfiable for any commit).
    2. **Historical `TRUSTED_AUTHORITY_BINDING_SHA256` pin:** Line 205 pins the historical RUL306 binding `canonical_digest` (`00edb834ea80b88d12eb9fbfec83e139aafd41be928e7597971a86b8618125f6`), which binds `b12-rul292-prospective-01` and historical commit `50589cf5...`.
    3. **Observer-bootstrapped `argv` crash (`supervise_worker`, lines 1306–1309):** In operational mode under `b12_outer_deadline_observer-rul311.py`, `worker_main` encodes `target_argv` (including `--sample-path`) inside `--bootstrap-target-b64`, causing `supervise_worker` to abort deterministically with `GateError('worker MPS sample path is missing')`.
    4. **Model-construction & output contract mismatch (`run_synthetic_probe`, lines 356–403 vs `src/vip_fvs/eg2_model_loader.py`):** Passes `revision=` instead of keyword-only `model_revision=`; passes `{}` dicts instead of `list` for `processor_observations_out` and `model_entry_observations_out` (`AttributeError` on `.append(...)`); and `validate_embedding_batch` rejects 2D `np.ndarray` / `np.float32` returned by `CheckedRealEG2Runtime`.
  - Plus **2 operational race hazards**:
    1. `collect_runtime_preflight` spawns `/usr/bin/git` subprocesses inside the worker process group (`pgid == p.pid`), racing with `monitor()`'s `UNEXPECTED_PROCESS_GROUP_DESCENDANT` check.
    2. `monitor()` grants only a `3.0 s` pre-sample startup grace before `sample_path` exists, racing with `collect_runtime_preflight`'s `20.0 s` ceiling for cold `import torch` + MPS initialization.
- **Prepared Inert Successor (`VIP-RUL-363 §2.2–§2.4`, Model-Free Verified, No Operational Authority):**
  - Historical executor hash reconciliation: **PASS** (`candidate/b12_execution-rul311.py` SHA-256 `f007dfd0e2558d77f91d348a1c79bc9569d0188cf51334b275a4eb7bb68253de` exact match).
  - Directory: `/Users/yusuf/.codex/private/vip-fin-26/B12/recovery-v2-rul332-successor/` (historical `recovery-v2-rul278-successor/` untouched; reuses frozen `b12_outer_deadline_observer-rul311.py` `781d18f1...` unchanged).
  - Inert successor executor (updated post-remediation of certification items `D1–D7`, independently re-certified **`CERTIFIED_PASS`** by `1bdde7ef`): `/Users/yusuf/.codex/private/vip-fin-26/B12/recovery-v2-rul332-successor/candidate/b12_execution_successor.py` — SHA-256 `8a7671563c65b4aa1fd5b45372e52ac24bc19a2e3b3ed96087b268bff42690b9` (superseding initial `fa9f502f...`; `TRUSTED_AUTHORITY_BINDING_SHA256 = None`, fails closed in operational mode; fixes all 4 blockers + 2 race hazards + `D1–D7`; verified **`23/23` passed** model-free on both `.venv` and the protected EG2 Python interpreter).
  - Release template: `/Users/yusuf/.codex/private/vip-fin-26/B12/recovery-v2-rul332-successor/B12-RUL332-SUCCESSOR-RELEASE.template.json` — SHA-256 `06f5d454cb32cd7719f3a26026b9940de6504eb3be2920858e20be1c4d721036`.
  - Authority binding template (`vip-fin-26-b12-authority-binding-v2`): `/Users/yusuf/.codex/private/vip-fin-26/B12/recovery-v2-rul332-successor/B12-RUL332-SUCCESSOR-AUTHORITY-BINDING.template.json` — SHA-256 `15c5bba1540d166f78e1fc92ed0c9c6fba9f92a8bd25db3b7b6bf99b0df0bc6f`.
- **Verified Candidate Commitments (Immutable Minimal Target):**
  - Worktree: `/Users/yusuf/.codex/worktrees/7fdf/video-intelligence-pipeline`
  - Commit / Tree: `79455d74cb4406b74c268c886caa09851762d2ca` / `43d57b6a50bb511650bc0986d7acd096e3d08b6f`
  - Consumed `src/vip_fvs/eg2_model_loader.py`: git blob `0e27fb23d9607af5e488557da92d091a9b5769df`, SHA-256 `067eddbefc3d3fa1e99115d393b6618570de7ee2354b629b2ed5af1dc79cf6a6` (byte-for-byte identical on `antigravity/vip-teamwork-completion-20261219` at `7ded57b090b4fc208c9c41dc555905e50b415f33`, tree `5a352e9bdd4169bbced620830bdcb579570ab31e`).
  - Runtime lock SHA-256 (`requirements/vip-eg2-mps-py313-darwin-arm64-v2.lock`): `f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b`.
  - Model revision: `f9972ac22e696a105c482202646979e33e4b5a1e` (`weights_sha256`: `197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79`, `processor_digest`: `168f6a08522f3ce5dea596d94d003af2fd691742d4f41fe1f9d8cce76bfbf69c`, `model_inventory_sha256`: `2769fd6bf11808a068d036c5acc51a7a245a6dd6e77d00d7a0037960cc1f3e50`).
  - Historical RUL311 model-free pre-checks on host: `b12_execution-rul311.py --self-test` PASS (`0`), `pytest` (`test_b12_outer_deadline_observer_rul311.py` + `test_execution_rul311.py` + `test_scratch_identity.py`) `25 passed`, `unittest` (`test_execution_supervisor.py`) `58 passed`; updated successor (`8a767156...`) model-free suite **`23 passed`** on both `.venv` and protected EG2 python.
- **Bounded Prospective Envelope:** `120 s` total (`90 s` active + `30 s` teardown reserve), `256 MiB` APFS scratch, `4 GiB` RSS abort, `6 GiB` MPS abort, `>=1 Hz` telemetry (`3 s` stale once active; `20 s` pre-telemetry startup grace), isolated empty `TMPDIR` (required by `eg2_model_loader.py` `temp_root.rglob("*")` check), 1 physical model construction, 1 synthetic text embedding + 2 generated in-memory RGB images (`real_media: false`, `persistent_index: false`).
- **Required Architect / Owner Action (`VIP-RUL-363`):** Target commit `79455d74` / tree `43d57b6a` is **APPROVED** and fresh attempt ID `b12-rul363-operational-01` (`VIP-FIN-26-B12-OPERATIONAL-RELEASE-RUL363-01`) is assigned. Lane A independent re-certification of `b12_execution_successor.py` (`8a7671563c65b4aa1fd5b45372e52ac24bc19a2e3b3ed96087b268bff42690b9`, `23/23` model-free PASS) returned **`CERTIFIED_PASS`** (`1bdde7ef`); now awaits Principal Architect confirmation of the updated `inert_executor_sha256` (`8a767156...`) for single-attempt activation pinning `TRUSTED_AUTHORITY_BINDING_SHA256`.

---

## 2. TW3 — A22 / B23 Deployment Operational Trust & Sample Execution

- **Live Verified Host Custody (`/Library/Application Support/Centaurioun/VIP/`):**
  - Path chain `/` -> `/Library/Application Support/Centaurioun/VIP/SourceAuthorityHelper` passes `root_protected_deployment_path() == True` (`root:wheel`, non-symlink, no group/other write, no extended ACLs).
  - **`SourceAuthorityHelper` (PRESENT & VERIFIED):** `root:wheel` `-rwxr-xr-x`, `269408` bytes, `bundle_identifier = org.centaurioun.vip.SourceAuthorityHelper`, `team_identifier = VF4LJB772J`, `signer_profile = APPLE_DEVELOPMENT_LOCAL_V1`, `entitlements = {}`, `code_signing_options = ["CS_REQUIRE_LV", "CS_RUNTIME"]`, `executable_sha256 = 22881fbeecf5090f211645863a19b03d2e10ac75bde583424a29f01fff8fe2b7`, `leaf_certificate_sha256 = 94c1d4ed57421e3ca9f4ba861f0610a84e0e25eb9210d83631ea04fa86a8d1c2`; live `check_code_identity` == **`True`**.
  - **`owner-key-pin.json` (PRESENT & VERIFIED):** `root:wheel` `-rw-r--r--`, SHA-256 `6a48d26d45b4956cd28827d6b8eafc21108b079ba5b0ccb6c2da39d49dad1a73`; enrolled Owner key `key_ref = vip.source-authority.owner.63e4455c-1489-4620-abcb-f1524274806f`, `fingerprint_sha256 = abe2c980463b44c71f8285efa9a429138ab6dc7ae0880453cd9c980a3d293d6d`; live read-only `SourceAuthorityHelper public-key` match == **`True`**.
  - **Missing Files (`operational-trust.json` & `operational-trust.sha256` — `VIP-RUL-363 §3.1` Independent Verification `VERIFIED_PASS`):** Required by `src/vip_fvs/pilot_trust_config.py::load_pinned_operational_trust_config()` (`vip_fvs.operational_trust_config.v3`, `scope_id = VIP07-R193-STAGE2`, `ECDSA_P256_SHA256`, roles `BUILD`, `OUTPUT_ATTESTATION`, `RETRIEVAL`). Exact canonical `operational-trust.json` payload (config ID `vip07-owner-local-trust-20261218-v1`, window `2026-12-18T00:00:00Z`–`2027-06-18T00:00:00Z`) has been dry-run verified in-memory and independently certified **`VERIFIED_PASS`** (`16b4a178`) with exact SHA-256 **`2bb3163f85097d3946536225b7a3f2815d3449d8a96b4917aa2c775b5b55c3e0`**. Exact non-destructive Owner `sudo install -o root -g wheel -m 0644` command has been handed to Owner for root-owned installation (no private signing key required for `operational-trust.json` itself; downstream Strict Authority `ordinary_v2_build` / `local_v2_authority` grant envelopes use the already-enrolled Owner key via `SourceAuthorityHelper sign`).
  - **Sample Inventory Verification (`/Users/yusuf/Movies/ballet-samples`):** All **8 / 8** `.mp4` files (`339,656,925` bytes total, `590.236294 s`) verified read-only and match `/Users/yusuf/.codex/private/vip-fin-26/C11/inventory.json` and `C11/admission-record.json` (`ADMITTED`) **100% byte-for-byte** (exact SHA-256 match, zero missing, zero extra, zero mutations); `C12` protocol freeze (`VC12 SATISFIED`) is present.
- **Required Architect / Owner Action (after TW2 B12 passes):** Owner installs root-owned `/Library/Application Support/Centaurioun/VIP/operational-trust.json` (SHA-256 `2bb3163f85097d3946536225b7a3f2815d3449d8a96b4917aa2c775b5b55c3e0`) + `operational-trust.sha256` via `sudo`, and Principal Architect issues the A22 build / B23 retrieval operational release bound to the qualified runtime and `antigravity/vip-teamwork-completion-20261219`.

---

## 3. TW4 — E21 Independent MCP + Real EG2 Runtime Environment (`VIP-RUL-363-ENV-01`: COMPLETE & VERIFIED)

- **Observed Dependency Split & Completed `ENV_ADMIN` Build (`VIP-RUL-363-ENV-01`):**
  - **A22, B23, and D24 (`bridge.py` / `VIPDesktop`):** Require **zero** environment changes — `bridge.py` does not import `mcp`, so `VIPDesktop`'s `--python-path` can use the unmodified protected EG2 runtime directly.
  - **E21 (`mcp_server.py` with real EG2):** `mcp_server.py` imports `mcp==2.3.0` at module load AND executes `SentenceTransformer` in-process.
  - **Completed 2-Step Offline `uv` Build (`COMPLETE & VERIFIED`):** Under `VIP-RUL-363-ENV-01`, serialized `ENV_ADMIN` created `/Users/yusuf/VIP-Workspace/environments/vip-eg2-v2-mcp-py313` (CPython `3.13.18` `arm64`, offline `0` network bytes, `65` packages total: `49` `vip-eg2-mps-py313-darwin-arm64-v2.lock` pins from `--cache-dir /Users/yusuf/VIP-Workspace/runtime/cache/uv` + `16` exact MCP-only pins from `vip04-mcp.lock` via `--cache-dir ~/.cache/uv`, retaining EG2's `httpcore2==2.18.1`, `httpx2==2.18.1`, and `idna==3.21`).
  - **Post-Build Verification:** `uv pip check` **PASS**, model-free MCP stdio smoke test **PASS**, `.venv` (`6c0aff86...`) and protected EG2 runtime (`bbb5e24b...`) **100% unchanged**; manifest digest `fce1fe2e...`, resolved lock digest `1615810a...`.
- **Remaining E21 Gate:** Real-EG2 E21 serving execution awaits upstream TW2 (B12) and TW3 (A22/B23) sample generation (environment prerequisite is now complete).

---

## 4. TW5 — C22–C24 Human Utility Study Prerequisites

- **Observed Status:** `C11` admission and `C12` cumulative protocol freeze (`RUL-249`) exist; `additional_judges` / `SECOND_JUDGE_AUTHORIZATION` remains `PENDING_EXPLICIT_IDENTIFICATION`.
- **Disposition:** `BLOCKED_HUMAN_EVIDENCE` (non-blocking for first usable local sample slice, per PR #387 §5 TW5). Formal positive utility and full Discovery v1 acceptance remain unclaimed until two independent qualified human judges execute `C23` and `C24` recomputes fixed metrics.
