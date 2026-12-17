# A12 — Persistent Personal Local Snapshot Session

**Status:** CANDIDATE — independent verification and Architect disposition pending  
**Packet:** VIP-FIN-26 / A12 — Session  
**Base:** `5db57b9943684772422ea3cc10d851a8c1b4a93b`  
**Base tree:** `4737f60ac14a819b878da285fc12482097549dbc`  
**Branch:** `codex/vipfin26-a12-session-20261217`  
**Worktree:** `/Users/yusuf/.codex/worktrees/vipfin26-a12-session-20261217/video-intelligence-pipeline`

## Scope and route

This candidate exercises the accepted Personal Local producer, member verification, snapshot publication/read, persistent query authorization, and session reopen contracts using generated fixtures. It does not convert an A11 multi-source manifest or bypass producer admission. The production modules `personal_local_library_snapshot.py` and `personal_local_library_session.py` were unchanged; the new acceptance journey is in `tests/vip_fvs/integration/test_personal_local_library_snapshot.py`.

## Generated identity artifact

The generated golden contract is [`golden-snapshot.json`](golden-snapshot.json), SHA-256 `a244fab65139416e8dad412cc3eb09ecc975c571b7cf9ec0f5b0f3e58fc3eb4b` (13,795 bytes). Its canonical snapshot identity is `519174bbca0236548f49fd7523c843a08c8ba03969ce55c40af8cd931e48c8b0`; compatibility/profile fingerprint is `1b7c26865153681ffb866611f2075c98af7c57ae42a45474e9db4393bf48e536`.

The two verified members are:

| Attempt | Video generation | Video revision | Occurrence | Source revision |
|---|---|---|---|---|
| `a12-member-a` | `b0f68825dcdc5197a99321c75fdc8b9bd733de72fc9a806273203002a7bbc2cc` | `123e4567-e89b-42d3-a456-426614174000` | `a12-occurrence-a` | `source-revision-a12-occurrence-a` |
| `a12-member-b` | `48455ac5634f225473322c5e3d0e810b03b315d8cba18171d489183f1e2a34d7` | `123e4567-e89b-42d3-a456-426614174000` | `a12-occurrence-b` | `source-revision-a12-occurrence-b` |

Both members were made through the existing generated Personal Local producer test helper, then checked and published through `verify_library_member` and `publish_library_snapshot`. The persisted test fixture root used in this run is `/private/var/folders/7v/cl6dsv2d5vvb0_jy7b6_nm8m0000gn/T/pytest-of-yusuf/pytest-3081/test_two_member_snapshot_sessi0/output`. The JSON artifact records the exact generated snapshot manifest and its run-local output-root binding; it does not bundle the member database/vector artifacts and is not a standalone portable library.

## Journey and counts

The new test performs an initial query for “blue doorway”, closes that session, opens the existing authorized session from the persisted ledger, and queries “blue doorway from another angle”. Both results retain the same snapshot hash, compatibility hash, ordered member generation/revision/occurrence identities, and source-window identities.

The generated producer’s `PersonalLocalExecutionAccounting` observed two source build-encoding attempts and two successes total, one for each member. The query runtime double observed two query-time text-encoding calls, one per distinct query; the loader was entered twice, once per query. The source build counters stayed at 2/2 after close, reopen, and both queries, so A12 observed zero additional source encodings and zero additional index builds after reopen. This is synthetic accounting evidence; no real model or media was used.

The same test confirmed:

- a closed session rejects a query with `LIBRARY_SESSION_CLOSED`;
- corruption of a persisted member’s vector artifact refuses with `COMMITMENT_MISMATCH` before another runtime constructor;
- a changed query profile refuses with `LIBRARY_VIDEO_WINDOW_RUNTIME_INCOMPATIBLE` before another runtime constructor.

## Verification

Command:

```text
PYTHONPATH=src:experiments:scripts:tests/vip_fvs/unit:tests/vip_fvs/integration .venv/bin/python -m pytest --import-mode=importlib -q tests/vip_fvs/integration/test_personal_local_library_snapshot.py tests/vip_fvs/integration/test_personal_local_library_search.py tests/vip_fvs/unit/test_personal_local_library_snapshot.py tests/vip_fvs/unit/test_personal_local_library_session.py tests/vip_fvs/unit/test_personal_local_library_artifacts.py tests/vip_fvs/unit/test_personal_local_library_search.py
```

Result: **57 passed in 0.95s**. `git diff --check` passed. The codebase behavior already satisfied the new journey, so the candidate adds acceptance evidence rather than changing the snapshot/session production modules. Chronological behavior-failure RED was not observed.

The worktree-local Python 3.13.18 environment was provisioned with `uv`: pytest 8.3.3, NumPy 2.5.5, Pillow 13.0.0, and torch 2.15.0. `uv` reported a 132.1 MiB torch wheel download. Torch was needed only by a synthetic tensor fixture helper; no model weights were downloaded and no inference or provider activity occurred. The `.venv` is ignored and no dependency or lockfile changes were made.

## Limits and disposition

Evidence is generated-fixture test evidence only. It establishes no real-media behavior, production session durability, runtime/model qualification, retrieval quality, operational qualification, or Gate promotion. The snapshot JSON retains a private, run-local output path and does not contain the member storage artifacts, so B22 must consume the still-present generated fixture root or regenerate it through the same supported producer path.

Independent exact-candidate review and Architect disposition remain pending. No push, publication, canonical-main integration, or operational activity was performed.
