# VIP-RUL-410 CP05 coherent integration baseline

Status: generated-only local integration candidate. This is a staged Git tree, not a commit or published branch.

## Base and predecessor inventory

- Exact published base: `96da43e38dce3115d05b1d59770e77d10e69269c`.
- CP04-A–D predecessor: tree `95f9d34796fa4e8e63e0819aa798af7482c52082`, preservation checkpoint `/Users/yusuf/.codex/vip-rul405-preservation-20261219-08`.
- CP04-E semantic implementation: tree `6ac7decc459ce6c341dbce03da19ce96d6fd96c0`; receipt-only successor tree `d9ed45f22db1fd7d5025dfdf1eae3038c4d7f86b`, checkpoint `/Users/yusuf/.codex/vip-rul405-preservation-20261219-20`.
- CP05-A–D predecessor: tree `e333d2f8d0f4e778a40ed3f5c42ce4c95cbd4498`, checkpoint `/Users/yusuf/.codex/vip-rul405-preservation-20261219-09`.
- CP05-F0 predecessor: tree `34c85b5457f8a75c70f3366d765077d98c12e2e1`, checkpoint `/Users/yusuf/.codex/vip-rul405-preservation-20261219-18`.
- CP05 E0/F0 preparation receipt: [CP05_E0_F0_PREPARATION.md](../2026-12-19-vip-cp05-e0-f0/CP05_E0_F0_PREPARATION.md).
- CP04 integrated qualification: [CP04_FG_INTEGRATED_QUALIFICATION.md](CP04_FG_INTEGRATED_QUALIFICATION.md).

The candidate stages the CP04-E successor, the CP04 F/G generated qualification tests, CP05-A–D library modules/tests, and CP05-E0/F0 preparation evidence together. The predecessor path sets are disjoint except for CP04's shared execution client/IPC contract consumed by CP05; the CP05 candidate contains the capability-bearing protocol-v2 client and Controller together with the library code. No predecessor accepted change was omitted from this local union. CP05 adapter execution is not yet implemented, so compatibility is presently limited to the shared-owner request contract and the integrated library foundation.

## Integrated candidate and verification

- Worktree: `/Users/yusuf/.codex/worktrees/vip-rul410-cp05-integrated-20261219`.
- Base commit: `96da43e38dce3115d05b1d59770e77d10e69269c` (detached worktree).
- Staged source/test tree before this evidence document: `2202cc23babd5e4acf31f9ee2bf816156af87617`.
- Final tree including this document and its preservation inventory must be recorded separately after staging; no commit or remote branch is claimed.
- Combined focused qualification on the integrated source/test candidate: **149 passed in 11.96s** using the shared project environment (`.venv`, Python 3.13, pytest 8.3.3), `PYTHONPATH=src:experiments`, and `TMPDIR=/tmp`. The `/tmp` override is required on this host because the default pytest temporary path exceeds the platform AF_UNIX socket-path limit for several generated IPC tests. The run covered CP04 IPC, Controller, Guardian, resource monitoring, client, route/bridge/MCP integration and CP05 generation, reuse, inventory, jobs, and registry tests. It used generated fixtures and fake operations only; no model inference, media decoding, indexing, installation, or Owner data access occurred.

  Command:

  ```sh
  TMPDIR=/tmp PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -q \
    tests/vip_fvs/unit/test_personal_model_ipc.py \
    tests/vip_fvs/unit/test_personal_model_controller.py \
    tests/vip_fvs/unit/test_personal_model_guardian.py \
    tests/vip_fvs/unit/test_personal_model_resources.py \
    tests/vip_fvs/unit/test_personal_model_client.py \
    tests/vip_fvs/integration/test_personal_model_client_routes.py \
    tests/vip_fvs/integration/test_personal_local_search_transport.py \
    tests/vip_fvs/unit/test_personal_library_registry.py \
    tests/vip_fvs/unit/test_personal_library_inventory.py \
    tests/vip_fvs/unit/test_personal_library_jobs.py \
    tests/vip_fvs/unit/test_personal_library_reuse.py \
    tests/vip_fvs/unit/test_personal_library_generation.py
  ```
- A previous concurrent endpoint-startup test exposed that the bind loser reports `OSError` (`Errno 48`, address in use). The test now asserts one admitted owner and treats the competing bind failure as expected fail-closed behavior; the final 149-test combined run passed with the short temporary-root setting above.

## Contract and qualification boundaries

The frozen shared owner uses protocol-v2 `Request` messages and capability-bound cancellation. CP05 library inventory, job, reuse, and generation tests are integrated with that owner implementation, but no CP05 executable processing adapter has yet exercised the complete inventory-to-owner path. Text retrieval qualification does not establish image-embedding qualification. Any generated-operation extension remains constrained to one shared owner and lifecycle, bounded admission, fair scheduling, request cancellation, source-revision revalidation, monitoring, and Guardian stop behavior.

The matrix and observed CP04-R06 fail-closed limitation are documented in the linked CP04 qualification record. Independent review narrowed CP04 F01–F03 claims: existing evidence covers concurrent clients against a prestarted owner, endpoint bind contention, and generated route seams; simultaneous app-bootstrap convergence and model-constructor invocation counting remain NOT_OBSERVED. This candidate does not establish automatic Guardian recovery or product availability. CP05 publication, desktop/MCP folder workflows, runtime permission propagation, operational indexing, archive readiness, real models/media, signed publication, installation, and Owner activation are NOT_OBSERVED or unauthorized.

## Preservation and independent review

The exact staged tree, changed-path inventory, staged binary diff, source-file hashes, and reconstructed tree identity are preserved outside this worktree in a checkpoint whose manifest binds it to the exact base and tree. All listed hashes verified and reconstruction from the exact published base matched the candidate tree. Independent read-only review returned PASS for the baseline and found no blocker to conditional generated-only CP05-E work. That review did not rerun the suite; the 149-test result above was rerun separately on this candidate's unchanged code/test paths. The corrected CP04 evidence receipt and exact review are preserved in the separate CP04 integration checkpoint.
