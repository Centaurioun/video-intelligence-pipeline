# Stage C Qualified Product Run — Retained Artifact Inventory

- **Campaign**: `VIP07-STAGE-C-ACTUAL-EG2-REQUALIFICATION-058`
- **Executed Candidate**: `be7bcc28be31b91a7dd0c37613da0ebfdcb1432b` (tree `42a47e4abb7af914e6889d2edc0cbf4fdeae3ac6`)
- **Disposition**: `QUALIFIED_STAGE_C_PRODUCT` (admitted under `VIP07-PRODUCT-FRONTIER-20261206-059`)
- **Work Root**: `/tmp/vip07_stage_c_qual_run_03`

## Retained Artifacts (Archived Here)
- `stage_c_receipt.json`: Complete campaign verification receipt (5 step ledgers, 42 child observations summarized into 5 resource snapshots, parity flags).
- `fixture_evidence.json`: Generation/snapshot/admission commitments.
- `telemetry_fixture_prep.json`, `telemetry_cli_pt.json`, `telemetry_cli_vd.json`, `telemetry_mcp.json`, `telemetry_bridge.json`: Individual child process telemetry and resource snapshots.
- `video_admission_receipt.json`, `video_seal_receipt.json`, `video_generation_manifest.json`: Persisted `VIDEO_WINDOW` admission & seal receipts (`17eae0dfa56bb7a9467297aad567dda1ca2197d7690631e82a5fdcfbe9201fc7` / revision `873e931b-9d6a-4d64-9631-2f839aee81e2`).
- `point_generation_manifest.json`, `point_multi_source_binding.json`: Persisted `POINT` generation manifest (`b0c4df3b98916a3d920681590753570c71caceae50de23827fddac25e1c88a7f`).
- `hybrid_cfg.json`, `video_cfg.json`, `source_manifest.json`, `manifest.json`: Synthetic fixture manifests and interface config files.
- `mcp_server.pid`: Recorded MCP child PID (`99883`, verified `ProcessLookupError` after campaign).

## Explicitly `NOT_RETAINED` Artifacts
- **Raw CLI / MCP / Desktop Bridge retrieval JSON payloads**: `NOT_RETAINED`. `stage_c_harness.py` compares the 6 retrieval responses in-memory via `verify_cross_interface_parity(...)` and records `parity.hybrid_parity: true` (`hybrid_candidate_count: 2`) and `parity.video_parity: true` (`video_hit_count: 2`) without persisting the raw response JSONs to disk. They are NOT reconstructed here.
- **Prior Failed Campaigns (Preserved Historical Records)**:
  - Run 01 (`f2ecabf7`): `CLOSED_FAILED` — `docs/agent-runs/2026-12-06-stage-c-first-run-failure/` (`/tmp/vip07_stage_c_qual_run`)
  - Run 02 (`082ada54`): `CLOSED_FAILED` — `docs/agent-runs/2026-12-06-stage-c-second-run-failure/` (`/tmp/vip07_stage_c_qual_run_02`)
