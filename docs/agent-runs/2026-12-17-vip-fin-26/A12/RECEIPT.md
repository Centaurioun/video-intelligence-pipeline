# A12 — Persistent Personal Local Snapshot Session

**Status:** COMPONENT_VERIFIED — independent portable handoff reproduction passed
**Packet:** VIP-FIN-26 / A12 — Session  
**Base:** `5db57b9943684772422ea3cc10d851a8c1b4a93b`  
**Base tree:** `4737f60ac14a819b878da285fc12482097549dbc`  
**Branch:** `codex/vipfin26-a12-session-20261217`  
**Worktree:** `/Users/yusuf/.codex/worktrees/vipfin26-a12-session-20261217/video-intelligence-pipeline`

## Scope and route

This candidate exercises the accepted Personal Local producer, member verification, snapshot publication/read, persistent query authorization, and session reopen contracts using generated fixtures. It does not convert an A11 multi-source manifest or bypass producer admission. The production modules `personal_local_library_snapshot.py` and `personal_local_library_session.py` were unchanged; the new acceptance journey is in `tests/vip_fvs/integration/test_personal_local_library_snapshot.py`.

## Generated identity artifact

The generated golden contract is [`golden-snapshot.json`](golden-snapshot.json), SHA-256 `dc6dad7f7e140f33ecf87c142294e6bff0da19b439809d53d2047e13fd243c5e`. Its snapshot-manifest projection replaces only the generated root's absolute paths with `<generated-root>`; the observed producer snapshot digest is retained with an explicit path-binding scope. The verified profile fingerprint is `1b7c26865153681ffb866611f2075c98af7c57ae42a45474e9db4393bf48e536`.

The two verified members are:

| Attempt | Video generation | Video revision | Occurrence | Source revision |
|---|---|---|---|---|
| `a12-member-a` | `b0f68825dcdc5197a99321c75fdc8b9bd733de72fc9a806273203002a7bbc2cc` | `123e4567-e89b-42d3-a456-426614174000` | `a12-occurrence-a` | `source-revision-a12-occurrence-a` |
| `a12-member-b` | `48455ac5634f225473322c5e3d0e810b03b315d8cba18171d489183f1e2a34d7` | `123e4567-e89b-42d3-a456-426614174000` | `a12-occurrence-b` | `source-revision-a12-occurrence-b` |

Both members were made through the existing generated Personal Local producer test helper, then checked and published through `verify_library_member` and `publish_library_snapshot`. The portable JSON records exact generated member/generation/revision/occurrence/source-revision identities, verified profile, artifact inventory/digests/sizes, source-window and temporal commitments, and distinct query/counter expectations without a host-specific absolute path. The persisted member database/vector files are generated outputs, not checked-in binaries.

Reproduce the consumable member build artifact from a clean isolated checkout with the A12 environment and exact candidate sources using:

```text
PYTHONPATH=src:experiments:scripts:tests/vip_fvs/unit:tests/vip_fvs/integration .venv/bin/python -m pytest --import-mode=importlib -q --basetemp=<owner-private-safe-temp-parent>/vip-fin-26-a12 tests/vip_fvs/integration/test_personal_local_library_snapshot.py::test_two_member_snapshot_session_reopens_without_rebuilding_and_refuses_stale_or_incompatible_inputs
```

The parent must be a private, owner-controlled directory that passes the existing Personal Local path safety checks; a world-writable `/tmp` root is refused. The generated consumer root is `<basetemp>/test_two_member_snapshot_sessi0/output`. The test writes a golden record to `<basetemp>/test_two_member_snapshot_sessi0/golden-snapshot.json`. The member generation IDs and their artifact digests reproduce across isolated roots; the enclosing snapshot digest changes because the actual manifest commits to each isolated storage path. The consumer must use the generated manifest/snapshot digest from its own run rather than substitute the path-bound digest recorded from this producer run.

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

The worktree-local Python 3.13.18 environment was provisioned with `uv` from the public package index: pytest 8.3.3, NumPy 2.5.5, Pillow 13.0.0, and torch 2.15.0. `uv` reported a 132.1 MiB torch wheel download. Torch was needed only by a synthetic tensor fixture helper; no model weights were downloaded and no inference or provider activity occurred. The `.venv` is ignored and no dependency or lockfile changes were made. This is not the qualified EG2 runtime and does not establish model execution readiness.

## Limits and disposition

Evidence is generated-fixture test evidence only. It establishes no real-media behavior, production session durability, runtime/model qualification, retrieval quality, operational qualification, or Gate promotion. A first isolated-root probe under a world-writable `/tmp` ancestor was rejected by the production path safety check; rerunning beneath a private pytest temp parent passed (**1 passed**) and generated both member DB/vector artifacts and the snapshot. B22 should consume the output from that successful run or regenerate it in its own private root with the recipe above.

## Independent exact-candidate review and handoff disposition

Read-only review of exact candidate `f3c6cf944649cc32fefd1554fa423e0bb8eb5d38` (tree `2c489d3376f397e9919d4503603f73d88acb261d`, parent `10dda837e7edfdc3d8efc3ca49af5b5bc2d18348`) returned **PASS**. The candidate signature verified and its worktree was clean at review. The reviewer independently regenerated and consumed the complete Personal Local artifact set in a different private `--basetemp` root: **1 passed**. It confirmed the same two member generation IDs and artifact inventory digests, plus a correctly new root-bound snapshot digest, without access to the original pytest output root. The A12 journey itself verifies supported producer/admission, snapshot publish/read, close/reopen, distinct queries, zero source re-encoding/index rebuilding after reopen, and stale/profile refusal before runtime construction.

The orchestrator's focused selection on this candidate passed **57 tests**. The independent reviewer reproduced the focused A12 integration journey and portable handoff (**1 passed**) and did not rerun the 57-test selection. Therefore the exact-candidate and consumer-handoff acceptance criteria are **COMPONENT_VERIFIED** under RUL193/RUL194 delegated acceptance. BA12 is satisfied. The frozen golden expectation is `golden-snapshot.json`, SHA-256 `dc6dad7f7e140f33ecf87c142294e6bff0da19b439809d53d2047e13fd243c5e`; member identities/profile/inventory expectations are fixed while each consumer run uses its own generated snapshot manifest and root-bound digest. No real media/model/production qualification is claimed.

This acceptance is limited to generated-fixture component behavior and handoff. No push, publication, canonical-main integration, operational activity, or Gate promotion was performed.
