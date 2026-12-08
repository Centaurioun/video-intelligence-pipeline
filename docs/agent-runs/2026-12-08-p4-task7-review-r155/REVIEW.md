# P4 Task 7 independent review — R155

## Disposition

**READY FOR TASK 7 ACCEPTANCE, WITH AN ADJACENT TASK 6 SESSION-HISTORY LIMITATION.** The candidate's added composition test exercises the real CLI loader, P3 synthetic retrieval and CLI/MCP/Bridge result envelopes without mocking the adapter handlers or P3 retrieval service. The normalized identity, query and candidate attribution, integer source PTS, rational timebase, rank, and processor receipts agree across the three routes. The separate Bridge history issue below is reproducible, but is outside the Task 7 changed paths and semantic-parity claim.

This is an independent local review, not engineering/main integration or formal Gate/production qualification.

## Binding and candidate

- Goal/lane: `VIP07-SUCCESSOR-20261208-R155` / `P4-T7-FEATURE-REVIEW-R155`.
- Project/worktree: `/Users/yusuf/.codex/worktrees/7677/video-intelligence-pipeline`; isolated Git directory `/Users/yusuf/Repos/video-intelligence-pipeline/.git/worktrees/video-intelligence-pipeline115`.
- Review branch: `codex/vip07-p4-task7-review-r155-20261208`.
- Exact candidate: `8126680bbb25692beda12e6639edfbd280f9e23e`; tree `66d6dbca922b5d0ac85bcb9ab1eb1e9602add6d7`; base `6da327abd217e5212026ed586c93c542a3604511`.
- Controller verified the isolated binding and clean tree before review. Post-bind tree remained exact; this review changed only this memo.

### Candidate changed paths and blob IDs

| Path | Base blob | Candidate blob |
|---|---|---|
| `docs/agent-runs/2026-12-08-p4-task7-r149-preparation/RECEIPT.md` | `b0d7ce5f` | `79389c67eb1aed51566402027055d8df35375686` |
| `src/vip_fvs/cli.py` | `a276ca3d` | `697878256b81cd18f3788f6a1796acf56c732b1d` |
| `tests/vip_fvs/integration/test_video_reference_compatibility.py` | `e754c170` | `404add8ba6a432a02d5f85f7c2aea7f589782726` |

## Review evidence

Reviewed the exact three-path diff, the R145 loader seam/remediation receipt, R147 immutable build-spec compatibility receipt, the P4 route/session design, the R155 test fixture and adjacent adapter tests. R145 supplies the optional checked synthetic encoder seam; R147 confines nested immutable mapping detachment to video identity projection. The candidate uses the seam as intended: `_trusted_cli_video_reference_encoder` is fixed Python code, creates `preflight` receipts with no consumed-tensor digests, and returns the checked synthetic profile's two-dimensional batch. It is not selectable from request or config input and makes no model-inference claim.

The new test builds a temporary admitted synthetic index and PNG reference fixtures, uses the real CLI command and loader, invokes real P3 retrieval, and dispatches through MCP and Bridge. It asserts ordered candidate identity, query provenance, occurrence binding, stream and source PTS/timebase, ranks and receipt content/digests; it also checks unknown-reference refusal and disabled route discovery while preserving POINT/text-video route names. The direct context injection into MCP/Bridge is consistent with the shared-context adapter contract; it does not qualify independent production startup/configuration paths.

## Independently executed checks

- `PYTHONPATH=src:experiments /Users/yusuf/.codex/worktrees/4c01/video-intelligence-pipeline/.venv/bin/python -m pytest tests/vip_fvs/integration/test_video_reference_compatibility.py tests/vip_fvs/unit/test_video_reference_context.py tests/vip_fvs/unit/test_video_reference_session.py tests/vip_fvs/integration/test_video_reference_adapters.py tests/vip_fvs/integration/test_video_reference_retrieval.py -q` — **39 passed**.
- `PYTHONPATH=src:experiments /Users/yusuf/.codex/worktrees/4c01/video-intelligence-pipeline/.venv/bin/python -m pytest tests/vip_fvs/integration/test_video_reference_cli.py tests/vip_fvs/integration/test_video_reference_bridge.py tests/vip_fvs/integration/test_mcp_server.py -q` — **13 passed**.
- `git diff --check 6da327abd217e5212026ed586c93c542a3604511...HEAD` — passed (no output).
- Independently executed a model-free history probe using `_make_reference_fixture`, the actual CLI context loader, and `BridgeServer.handle_line` for a successful `search_by_video`. Observed `status=OK`, `result_status=OK`, `records=0`, and `resolver_projection_count=0`.

All execution was local and synthetic. The specified cached CPython 3.13 environment was used. No dependency acquisition, network, provider, model, real media, Gate, production, or engineering/main operation occurred.

## Findings, prioritized

### F1 — Bridge successful-search history is not recorded in actual synthetic composition (Task 6-owned)

**Severity: Moderate for full retrieval-provenance/session parity; not a Task 7 candidate blocker.** The successful Bridge call was independently observed to leave both the canonical history and resolver projection empty (`records=0`, projection count `0`). `BridgeServer.handle_line` compares the JSON-decoded response result with the original Python result before committing history (`src/vip_fvs/bridge.py:227-231`). JSON normalization can change nested tuple values to lists, causing that equality check to discard an otherwise successful result. The actual cause should be confirmed/fixed by the Task 6 owner.

The new R155 compatibility test checks the Bridge status and payload parity at `tests/vip_fvs/integration/test_video_reference_compatibility.py:180-192`, but does not inspect the Bridge history after search. The existing Bridge handoff test at `tests/vip_fvs/integration/test_video_reference_adapters.py:480-533` patches `search_by_video_reference` with a result double, so it does not reproduce the actual P3 result serialization behavior. The R155 receipt discloses the observed limitation, but the candidate's Task 7 tests do **not** reproduce or assert it. This does not invalidate the candidate's route-level semantic parity checks; it does mean that full session-history parity remains unqualified.

### No Task 7 correctness blocker found

The actual R155 composition test contains no monkeypatched CLI/MCP/Bridge handlers or P3 search service. Remaining synthetic substitutes are explicit: `_make_reference_fixture` builds an in-memory `CheckedSyntheticEG2Runtime`, a fixed-vector video encoder, and a synthetic admitted index with synthetic receipts; the candidate CLI encoder also emits deterministic preflight-only vectors/receipts. These fixtures establish composition and provenance plumbing, not retrieval usefulness, real decoding/model processing, or production trust. The other focused adapter tests include isolated P3/search doubles by design; they are not evidence of actual end-to-end history behavior.

## Scope and limitations

- Semantic projection does not compare ranking score values; it compares result order/rank and identity. The Task 7 assignment's requested rank and provenance fields are covered.
- MCP receives the actual CLI-loader-built context as an injected shared capability, and Bridge is directly instantiated with that context. Their product-specific independent startup/config loaders are not exercised here.
- Retrieval is synthetic and uses deterministic constant vectors. No claim about useful ranking quality is supported.
- No hosted CI, real media/provider/model run, Gate decision, production operation, or canonical-main integration was performed.
