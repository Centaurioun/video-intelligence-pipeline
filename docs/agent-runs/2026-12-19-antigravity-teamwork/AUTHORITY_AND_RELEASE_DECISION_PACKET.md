# Consolidated Principal Architect & Owner Authority Decision Packet (2026-12-19)

**Campaign Branch:** `antigravity/vip-teamwork-completion-20261219`  
**Status:** `INERT_DECISION_PACKET` — prepared from verified host custody and combined-tree checks; creates no operational authority on its own.  
**Purpose:** Provide the single consolidated set of external operational releases / host deployments required to unblock TW2 (B12), TW3 (A22/B23), TW4 (D24/E21), and TW5 (F22/C22–C24) on this Mac.

---

## 1. TW2 — B12 Controlled Local Runtime Qualification Release

- **Current Blocker:**
  - `/Users/yusuf/.codex/private/vip-fin-26/B12/recovery-v2-rul278-successor/B12-RUL332-INERT-DECISION-PACKET.json` (`8e73f35a1ed030257b1a5f3033f74a90c75afb0119272a779a2338f627954967`) remains `activation: "HELD"`, `operational_release_authorized: false`, `attempt: {"id": "b12-rul292-prospective-01", "state": "UNCREATED_UNCONSUMED"}`.
  - `candidate/b12_execution-rul311.py` (`f007dfd0e558d77f91d348a1c79bc9569d0188cf51334b275a4eb7bb68253de`) pins the historical RUL306 `TRUSTED_AUTHORITY_BINDING_SHA256` (`00edb834ea80b88d12eb9fbfec83e139aafd41be928e7597971a86b8618125f6`) and historical `loader_blob` (`3408dccc81acdfb4f42f43ed9ec1cc5716653c26`), and has an internal `loader_blob` 40-hex vs SHA-256 64-hex mismatch (`validate_release` line 858 vs `collect_runtime_preflight` / `_load_accepted_loader` lines 960–979).
- **Verified Candidate Commitments (Immutable Minimal Target):**
  - Worktree: `/Users/yusuf/.codex/worktrees/7fdf/video-intelligence-pipeline`
  - Commit / Tree: `79455d74cb4406b74c268c886caa09851762d2ca` / `43d57b6a50bb511650bc0986d7acd096e3d08b6f`
  - Consumed `src/vip_fvs/eg2_model_loader.py`: git blob `0e27fb23d9607af5e488557da92d091a9b5769df`, SHA-256 `067eddbefc3d3fa1e99115d393b6618570de7ee2354b629b2ed5af1dc79cf6a6` (unchanged on `antigravity/vip-teamwork-completion-20261219` through `bd48004bc92c45f8e3e0226bc64839b5ef657b31`).
  - Runtime lock SHA-256 (`requirements/vip-eg2-mps-py313-darwin-arm64-v2.lock`): `f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b`.
  - Model revision: `f9972ac22e696a105c482202646979e33e4b5a1e` (`weights_sha256`: `197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79`, `processor_digest`: `168f6a08522f3ce5dea596d94d003af2fd691742d4f41fe1f9d8cce76bfbf69c`, `model_inventory_sha256`: `2769fd6bf11808a068d036c5acc51a7a245a6dd6e77d00d7a0037960cc1f3e50`).
  - Model-free observer/executor pre-checks on host: `b12_execution-rul311.py --self-test` PASS (`0`), `pytest` (`test_b12_outer_deadline_observer_rul311.py` + `test_execution_rul311.py` + `test_scratch_identity.py`) `25 passed`, `unittest` (`test_execution_supervisor.py`) `58 passed`.
- **Bounded Prospective Envelope:** `120 s` total (`90 s` active + `30 s` teardown reserve), `256 MiB` APFS scratch, `4 GiB` RSS abort, `6 GiB` MPS abort, `>=1 Hz` telemetry (`3 s` stale), isolated empty `TMPDIR` (required by `eg2_model_loader.py` `temp_root.rglob("*")` check), 1 physical model construction, 1 synthetic text embedding + 2 generated in-memory RGB images (`real_media: false`, `persistent_index: false`).
- **Required Architect / Owner Action:** Issue a fresh `attempt_id` operational release JSON + `vip-fin-26-b12-authority-binding-v1` + `TRUSTED_AUTHORITY_BINDING_SHA256` derivative of `b12_execution-rul311.py` pinned to `79455d74` (and aligning `loader_blob` vs `loader_sha256`).

---

## 2. TW3 — A22 / B23 Deployment Operational Trust & Sample Execution

- **Current Blocker:**
  - `/Library/Application Support/Centaurioun/VIP/` currently has `SourceAuthorityHelper` and `owner-key-pin.json`, while `operational-trust.json` and `operational-trust.sha256` required by `src/vip_fvs/pilot_trust_config.py::load_pinned_operational_trust_config()` (`vip_fvs.operational_trust_config.v3`, `APPLE_DEVELOPMENT_LOCAL_V1`, `["CS_REQUIRE_LV", "CS_RUNTIME"]`, `ECDSA_P256_SHA256`, roles `BUILD`, `OUTPUT_ATTESTATION`, `RETRIEVAL`) are **ABSENT**.
  - Sample admission (`C11/admission-record.json` = `ADMITTED`, 8 `.mp4` files in `/Users/yusuf/Movies/ballet-samples`, `339,656,925` bytes, `590.236294 s`) and `C12` protocol freeze (`VC12 SATISFIED`) are already present in `/Users/yusuf/.codex/private/vip-fin-26/C11/`.
- **Required Architect / Owner Action (after TW2 B12 passes):** Provision root-pinned `/Library/Application Support/Centaurioun/VIP/operational-trust.json` + `operational-trust.sha256` and issue the A22 build / B23 retrieval operational release bound to the qualified runtime and `antigravity/vip-teamwork-completion-20261219`.

---

## 3. TW4 — E21 Independent MCP + Real EG2 Runtime Environment Decision

- **Observed Dependency Split (`ENV_ADMIN` Read-Only Check):**
  - **A22, B23, and D24 (`bridge.py` / `VIPDesktop`):** Require **zero** environment changes — `bridge.py` does not import `mcp`, so `VIPDesktop`'s `--python-path` can use the unmodified protected EG2 runtime directly.
  - **E21 (`mcp_server.py` with real EG2):** `mcp_server.py` imports `mcp==2.3.0` at module load AND executes `SentenceTransformer` in-process. Neither `.venv` nor the protected EG2 runtime has both (`mcp` is absent from protected runtime; `sentence-transformers`/`transformers`/`safetensors` are absent from `.venv`). Both `vip-eg2-mps-py313-darwin-arm64-v2.lock` (in `/Users/yusuf/VIP-Workspace/runtime/cache/uv`) and `vip04-mcp.lock` (in `~/.cache/uv`) are cached locally (`uv pip install --dry-run --offline` resolved with 0 network bytes).
- **Required Architect / ENV_ADMIN Authorization:** Authorize serialized `ENV_ADMIN` to create one isolated py3.13.18 serving venv (e.g. `/Users/yusuf/VIP-Workspace/environments/vip-eg2-v2-mcp-py313`) offline from the two local caches (leaving both `.venv` and the B12/A22 protected runtime untouched) to run `python -m vip_fvs.mcp_server` against the TW3 sample generation.

---

## 4. TW5 — C22–C24 Human Utility Study Prerequisites

- **Observed Status:** `C11` admission and `C12` cumulative protocol freeze (`RUL-249`) exist; `additional_judges` / `SECOND_JUDGE_AUTHORIZATION` remains `PENDING_EXPLICIT_IDENTIFICATION`.
- **Disposition:** `BLOCKED_HUMAN_EVIDENCE` (non-blocking for first usable local sample slice, per PR #387 §5 TW5). Formal positive utility and full Discovery v1 acceptance remain unclaimed until two independent qualified human judges execute `C23` and `C24` recomputes fixed metrics.
