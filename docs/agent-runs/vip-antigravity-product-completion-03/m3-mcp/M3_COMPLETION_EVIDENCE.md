# M3 Independent MCP & Parity Completion Evidence (`VIP-ANTIGRAVITY-PRODUCT-COMPLETION-03`)

**Milestone:** `M3` — Independent Stdio MCP & Supported Client Parity (`E11`, `E12`, `E21`, plus `R11-B` Cycle 5 remediations)  
**Worktree:** `/Users/yusuf/.gemini/antigravity/worktrees/video-intelligence-pipeline/antigravity_vip_completion_03`  
**Branch:** `antigravity/vip-teamwork-completion-03` (branched from `61c4593377614018dbfa9a78562aff350d402460`)  
**Python Runtime:** `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python` (`Python 3.13.18`)  
**Scope:** Synthetic/generated fixtures only (`--fake-embedder`), GUI closed, zero real media, zero model downloads, zero external cloud egress, zero Personal Local authority issuance.

---

## 1. Remediations Implemented (TDD: Failing Test -> Minimal Fix -> Green Suite)

### 1.1 Standalone `sys.path` Import Defect (`tests/vip_fvs/integration/test_personal_local_mcp.py`)
- **Defect (`R11-B`):** Invoking `PYTHONPATH=src:experiments pytest -q tests/vip_fvs/integration/test_personal_local_mcp.py` standalone failed all 4 tests with `ModuleNotFoundError` (`test_personal_local_search_session`, `test_personal_local_library_session`, and `test_ordinary_v2_output_evidence` via `test_personal_local_library_search.py`).
- **Fix:** Appended repository root and `tests/vip_fvs/unit` to `sys.path` (if absent) at module import time in `tests/vip_fvs/integration/test_personal_local_mcp.py`.
- **Verification:** `PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -q tests/vip_fvs/integration/test_personal_local_mcp.py` now passes standalone (`5 passed`).

### 1.2 `search_hybrid` Registration & `per_query_top_k` Default Alignment (`src/vip_fvs/mcp_tools.py`)
- **Defects (`R11-B` Cycle 5):**
  1. `build_product_handlers` unconditionally registered `"search_hybrid"` even when `point_metadata_snapshot` and `expected_point_snapshot_sha256` were unconfigured, causing `tools/list` on basic `mcp_server` startups to advertise `search_hybrid` and return `ERROR: INVALID_EXPECTED_METADATA_SNAPSHOT` instead of omitting unconfigured tools or returning `UNAVAILABLE: HYBRID_SEARCH_UNCONFIGURED` (unlike `BridgeServer`).
  2. `search_hybrid_tracked` defaulted `per_query_top_k` to `20`, skewing from `build_hybrid_point_search_tool`, `search_admitted_points_hybrid`, and `BridgeServer` (all `10`).
- **Fixes:**
  1. In `build_product_handlers`, `"search_hybrid"` is registered only when both `point_metadata_snapshot` and `expected_point_snapshot_sha256` are configured on `hybrid_context` (matching `BridgeServer._search_hybrid`).
  2. In `build_hybrid_point_search_tool`, direct invocations on an unconfigured context (`point_metadata_snapshot is None and expected_point_snapshot_sha256 is None`, after argument validation) return `{"status": "UNAVAILABLE", "error_code": "HYBRID_SEARCH_UNCONFIGURED", "candidates": []}`.
  3. Aligned `search_hybrid_tracked` default to `per_query_top_k: int = 10`.
- **Verification:** `test_mcp_hybrid_unconfigured_and_per_query_top_k_default_parity` (`tests/vip_fvs/integration/test_mcp_shared_parity.py`) and `test_e11_cli_help_inventory_no_hidden_build_and_readme_startup` (`tests/vip_fvs/integration/test_mcp_server.py`) pass.

### 1.3 `build_personal_local_library_search_tool` Structured `ValueError` Refusal Projection (`src/vip_fvs/mcp_tools.py`)
- **Defect (`R11-B` Cycle 5):** `build_personal_local_library_search_tool` caught `PersonalLocalLibrarySearchDenied` and collapsed all other exceptions (including `ValueError("LIBRARY_QUERY_INVALID")`, `ValueError("LIBRARY_TOP_K_INVALID")`, `ValueError("LIBRARY_SEARCH_RESULT_BINDING_INVALID")`, `ValueError("INVALID_EVIDENCE_CLASS")`, `ValueError("INVALID_TEMPORAL_COORDINATES")`) into `DISCOVERY_FAILED`.
- **Fix:** Added explicit `query` / `top_k` validation and an allowlisted `except ValueError as exc:` handler (`_PERSONAL_LOCAL_LIBRARY_VALUE_ERROR_CODES`) preserving structured validation/refusal codes while still sanitizing non-allowlisted `ValueError` messages to `DISCOVERY_FAILED` and preserving `PersonalLocalLibrarySearchDenied -> PERSONAL_LOCAL_LIBRARY_SEARCH_DENIED`.
- **Verification:** `test_personal_local_library_tool_preserves_structured_validation_codes` (`tests/vip_fvs/integration/test_personal_local_mcp.py`) and existing hardening tests (`tests/vip_fvs/unit/test_personal_local_mcp_hardening.py`) pass.

### 1.4 `README.md` Base Synthetic MCP Startup Snippet (`README.md`)
- **Defect (`R11-B`):** Copy-pasting the base `vip_fvs.mcp_server` invocation snippet omitted `--fake-embedder`, hitting `MCP_SERVER_STARTUP_FAILED` (`RUNTIME_MODE_REQUIRED`).
- **Fix:** Updated the `README.md` snippet to include `--fake-embedder` cleanly while preserving `'Architecture audit complete'` and `'GATE-0 IMPLEMENTATION SPECIFICATION'` verbatim.
- **Verification:** `bash scripts/verify-workspace.sh --feature-worktree` passes.

---

## 2. Synthetic Slice Closures (`E11`, `E12`, `E21`)

### 2.1 `E11` — CLI `--help`, Tool Inventory vs. Bridge-Only Actions, and Restart Without Hidden Build
- **CLI `--help` Reproducibility:**
  - Command: `PYTHONPATH=src:experiments:scripts /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m vip_fvs.mcp_server --help`
  - Observed exit code: `0` (verified in terminal and `test_e11_cli_help_inventory_no_hidden_build_and_readme_startup`).
  - Documented options verified: `--manifest`, `--index-root`, `--fake-embedder`, `--model-profile-json`, `--source-manifest-json`, `--attribute-verified-occurrences`, plus optional config flags.
- **Tool Inventory vs. Bridge-Only Actions:**
  - Unconfigured optional-route startup (`--manifest <tmp>/manifest.json --index-root <tmp>/index --fake-embedder --model-profile-json <tmp>/profile.json`) exposes exactly `{"search", "search_intelligence", "similarity", "candidate_detail"}`.
  - `search_hybrid` and Bridge-only actions (`preview`, `play`, `save`, `reopen`, `index`, `build_index`, `source_playback`, `cached_preview`, `collection_create`, `library`, `index_manager`, `media_catalog`) are absent from `tools/list`.
  - All exposed tools carry read-only annotations (`readOnlyHint=True`, `destructiveHint=False`, `openWorldHint=False`).
- **GUI-Closed Stdio Startup & Restart With Zero Hidden Index Build:**
  - Verified across two consecutive stdio client sessions (`ClientSession` + `stdio_client`) with GUI closed: all index artifacts (`vectors`, `index.sqlite`, `.vip_fvs_multi_source_binding.json`) and `manifest.json` retain identical SHA-256 digests before and after startup, query, and restart; any transient SQLite WAL sidecar remains `0` bytes.
  - Missing playback policy reports explicit limitation: `source_availability == "UNKNOWN"`, `source_availability_evidence == "NOT_OBSERVED"`, and `interval_availability == "UNAVAILABLE"` for `POINT` hits.

### 2.2 `E12` — Current-Candidate `R07-B` Transient-Ref Lifecycle & Multi-Query CLI-vs-MCP Parity
- **Direct Current-Candidate `R07-B` Execution:** `test_stdio_protocol_exposes_only_bounded_discovery_tools` (`tests/vip_fvs/integration/test_mcp_server.py`) executed directly on this branch and passed (`candidate_ref` issuance, multi-query retention, `candidate_detail` / `similarity` resolution, restart invalidation -> `DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED`).
- **Multi-Query CLI-vs-MCP Parity (`test_e12_and_e21_multi_query_cli_mcp_parity_fallback_and_refusals`):**
  - Matching queries (`"red dance"`, `"blue"`, `"arabesque"`): `cli query-multi --response-version discovery-v1` vs. stdio MCP `search` + `candidate_detail` match on status (`OK`), cardinality, rank, `candidate_type`, `score`, `source_sample_pts`, `source_timebase_num`, `source_timebase_den`, `selected_stream_index`, `evidence_class` (`MATCHED`), `interval_availability` (`UNAVAILABLE`), and normalized `source_revision_ref` / `source_occurrence_ref` partition labels.
  - Empty / `NO_MATCH` parity: `metadata_filter={"codec": "not-a-real-codec"}` returns `status == "NO_MATCH"` and `candidates == []` on both CLI and MCP.
  - Refusal parity:
    - Incompatible/missing model profile or tampered generation binding fails closed with `MULTI_SOURCE_MANIFEST_IDENTITY_MISMATCH`.
    - Stale/unknown `candidate_ref` fails closed with `DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED`.
  - Playback availability limitation: MCP hits consistently emit `source_availability == "UNKNOWN"` and `source_availability_evidence == "NOT_OBSERVED"` without path/locator disclosure.

### 2.3 `E21` — Ordinary Local Client Invocation, Direct Mode, Assisted-Unavailable Fallback & Parity Log
- **Ordinary Local Client Setup (Redacted README Shape):**
  ```sh
  PYTHONPATH=src:experiments python -m vip_fvs.mcp_server \
    --manifest <tmp>/manifest.json \
    --index-root <tmp>/index \
    --fake-embedder \
    --model-profile-json <tmp>/profile.json
  ```
- **Assisted-Unavailable Fallback & Zero Cloud Egress:**
  - Verified `discover_with_terminology("arabesque", ..., assisted_expander=<raising RuntimeError("ASSISTED_UNAVAILABLE")>)` with `socket.create_connection` monkeypatched to fail on any network attempt: zero external socket calls occurred, query variants fell back deterministically to `["arabesque", "ballet dancer standing on one supporting leg with working leg extended straight behind", "arabesk"]`, and ordered PTS keys matched MCP `search_intelligence` and CLI/MCP direct mode (`rank=1..2`, `pts=0`, `timebase=[1, 16384]`, `stream=0`, `evidence_class="MATCHED"`).
- **Captured Redacted Parity Log (Observed 2026-12-27):**
  ```json
  {
    "server_name": "vip-fvs",
    "enabled_tools_unconfigured_hybrid": [
      "search",
      "search_intelligence",
      "similarity",
      "candidate_detail"
    ],
    "cli_direct_ordered_keys": [
      {"rank": 1, "pts": 0, "tb": [1, 16384], "stream": 0, "evidence_class": "MATCHED"},
      {"rank": 2, "pts": 0, "tb": [1, 16384], "stream": 0, "evidence_class": "MATCHED"}
    ],
    "mcp_direct_ordered_keys": [
      {"rank": 1, "pts": 0, "tb": [1, 16384], "stream": 0, "evidence_class": "MATCHED", "source_availability": "UNKNOWN", "source_availability_evidence": "NOT_OBSERVED"},
      {"rank": 2, "pts": 0, "tb": [1, 16384], "stream": 0, "evidence_class": "MATCHED", "source_availability": "UNKNOWN", "source_availability_evidence": "NOT_OBSERVED"}
    ],
    "mcp_intelligence_queries": [
      "arabesque",
      "ballet dancer standing on one supporting leg with working leg extended straight behind",
      "arabesk"
    ],
    "assisted_fallback_queries": [
      "arabesque",
      "ballet dancer standing on one supporting leg with working leg extended straight behind",
      "arabesk"
    ],
    "assisted_fallback_ordered_keys": [
      {"rank": 1, "pts": 0, "tb": [1, 16384], "stream": 0, "evidence_class": "MATCHED"},
      {"rank": 2, "pts": 0, "tb": [1, 16384], "stream": 0, "evidence_class": "MATCHED"}
    ]
  }
  ```

---

## 3. Verification Summary

| Check | Command | Outcome |
|---|---|---|
| Standalone `test_personal_local_mcp.py` | `PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -q tests/vip_fvs/integration/test_personal_local_mcp.py` | `5 passed` |
| Targeted M3 integration suites | `PYTHONPATH=src:experiments:scripts VIP_REQUIRE_FFMPEG=1 /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -q tests/vip_fvs/integration/test_mcp_server.py tests/vip_fvs/integration/test_mcp_shared_parity.py tests/vip_fvs/integration/test_personal_local_mcp.py` | `19 passed` |
| Related MCP unit & integration regressions | `PYTHONPATH=src:experiments:scripts VIP_REQUIRE_FFMPEG=1 /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -q tests/vip_fvs/unit/test_mcp_tools.py tests/vip_fvs/unit/test_mcp_refusal_codes_and_schemas.py tests/vip_fvs/unit/test_personal_local_mcp.py tests/vip_fvs/unit/test_personal_local_mcp_hardening.py tests/vip_fvs/integration/test_desktop_shared_retrieval.py tests/vip_fvs/integration/test_video_reference_compatibility.py tests/vip_fvs/integration/test_mcp_video_reference_stdio.py` | `146 passed` |
| CLI `--help` | `PYTHONPATH=src:experiments:scripts /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m vip_fvs.mcp_server --help` | Exit `0` |
| CI manifest coverage-drift audit | `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python scripts/audit_active_synthetic_ci_manifest.py audit --repo-root . --manifest docs/testing/ACTIVE_SYNTHETIC_CI_MANIFEST.json` | `PASS: 311/311` |
| Workspace verifier | `bash scripts/verify-workspace.sh --feature-worktree` | `PASS` (1 expected `SKIPPED / NOT_OBSERVED` for absent external reference sources) |
| Diff hygiene | `git diff --check` | Exit `0` (clean) |
