# P4 Task 6 R158 Consolidated Candidate Review

## Disposition

**READY for Task 6 acceptance review, within the P4 session-provenance and adapter boundary on this exact consolidated candidate.** No blocking or non-blocking Task 6 findings were identified. This memo does not assess Task 7 acceptance, Task 8, integration, real-media qualification, production readiness, or Gate status.

## Exact binding

- Reviewed candidate: `302cd81daf73b6a4d97303180b4a6429c4884d32`
- Candidate tree: `4c1514141825e5ee3cf07906739f19d2e117a071`
- Published branch reported by controller: `origin/codex/vip07-p4-candidate-assembly-r155-20261208`
- Review branch: `codex/vip07-p4-task6-combined-review-r158-20261208`
- Review worktree: `/Users/yusuf/.codex/worktrees/vip07-p4-task6-review-r155-20261208/video-intelligence-pipeline`
- Exact assembly base: `6da327abd217e5212026ed586c93c542a3604511`
- Review memo: `docs/agent-runs/2026-12-08-p4-task6-review-r158/REVIEW.md` (only review-lane path written).

The bound HEAD signature verified with RSA fingerprint `SHA256:krasL3b0r/WLfZR85fBc7b8d3yMEs9qScDYfS5wN0+A`. HEAD's parent `8e3eaf6e7a01d740db49492de7c986de0d22d3f7` is an ancestor. The final R158 commit changes only the controller ledger. Its prior R157 whitespace cleanup changes two trailing-space-only receipt lines and removes one extra EOF blank line in the compatibility test; `git diff --check` is clean, and there is no source or executable-test delta from `8e3eaf6` to this reviewed HEAD.

## Task 6 review

The P4 plan assigns Task 6 exact session provenance and failure behavior across MCP/Bridge, including full identity, instance isolation, explicit `AMBIGUOUS` versus `NOT_OBSERVED`, and native temporal attribution (`docs/superpowers/plans/2026-12-08-p4-video-implementation.md:135-150`). Accepted R145/R147 evidence provides the synthetic loader/build-spec seam consumed by the composed tests (`docs/agent-runs/2026-12-08-p4-r145-context-remediation/RECEIPT.md:5-18`; `docs/agent-runs/2026-12-08-p4-r147-build-spec-compat/RECEIPT.md:1-20`).

- **Actual P3 search and context/handler construction:** The MCP Task 6 test creates the P3 fixture and validated serving context, constructs product handlers via `build_product_handlers`, then invokes the actual MCP handler dispatch (`tests/vip_fvs/integration/test_video_reference_adapters.py:280-318`). The Bridge Task 6 case builds a trusted `DiscoveryExecutionContext`, creates a real `BridgeServer`, and exercises actual search and inspection dispatch (`:649-686`). The additional composed compatibility case uses the actual closed config loader and checked code-bound synthetic encoder, constructs the MCP server and Bridge, and invokes the actual P3 service across all three adapters (`tests/vip_fvs/integration/test_video_reference_compatibility.py:112-193`).
- **Resolver and refresh:** MCP's visual inspector receives the actual callback from product handler construction (`src/vip_fvs/mcp_tools.py:817-843`); that callback refreshes the canonical session projection and resolves the complete stored identity before adding trusted reference/receipt attribution (`:500-519`). The MCP integration invokes the actual inspector after dispatch (`tests/vip_fvs/integration/test_video_reference_adapters.py:331-347`). Bridge wires the actual refresh callback into its inspector at startup (`src/vip_fvs/bridge.py:109-125`) and the integration test invokes that inspection through `handle_line` (`tests/vip_fvs/integration/test_video_reference_adapters.py:673-686`). No inspection test double refreshes history.
- **Transport-controlled history commit:** MCP clears pending state before the operation and commits only after successful handler invocation/JSON serialization (`src/vip_fvs/mcp_server.py:145-170`, `:184-201`). The composed failure test forces actual search payload serialization to raise and then verifies `NOT_OBSERVED` (`tests/vip_fvs/integration/test_video_reference_adapters.py:384-448`). Bridge compares the encoded response's request ID, status, and JSON-normalized result before commit; failed serialization or response mismatch discards the pending row (`src/vip_fvs/bridge.py:222-243`). Its actual search test forces the response budget to one byte and verifies the subsequent inspection is `NOT_OBSERVED` (`tests/vip_fvs/integration/test_video_reference_adapters.py:713-734`). Successful tests establish commit indirectly by observing matched history after serialized dispatch; neither directly calls the commit callback.
- **Full identity and query attribution:** The MCP integration forges source revision, rank, score, query, modality, reference ID, query digest, and caller `MATCHED` status; inspection reports retained canonical VIDEO_REFERENCE attribution, registered reference ID, query-media digest, rank, and score (`tests/vip_fvs/integration/test_video_reference_adapters.py:319-347`). A forged generation ID is refused as `CANDIDATE_IDENTITY_UNVERIFIED` (`:349-355`). Session lookup requires each of the six retrieval identity fields to match (`src/vip_fvs/video_reference_session.py:168-182`; per-field mismatch tests at `tests/vip_fvs/unit/test_video_reference_session.py:43-66`). The visual resolver additionally matches trusted source revision and occurrence identity (`src/vip_fvs/visual_rag_evidence.py:299-318`). The actual three-adapter P3 case checks candidate occurrence bindings and query source revision/PTS/stream attribution (`tests/vip_fvs/integration/test_video_reference_compatibility.py:191-237`).
- **PTS/timebase and disclosure:** MCP and Bridge tests compare the returned synthetic P3 candidate's half-open PTS interval and rational numerator/denominator with the admitted expected candidate (`tests/vip_fvs/integration/test_video_reference_adapters.py:315-319`, `:669-684`). The compatibility composition also checks positive rational values and exact fixture coverage (`tests/vip_fvs/integration/test_video_reference_compatibility.py:194-226`). Both inspection requests ask for images, but metadata-only disclosure returns `REDACTED`; MCP emits no image content and Bridge returns an empty image list (`tests/vip_fvs/integration/test_video_reference_adapters.py:331-347`, `:674-686`). These coordinates are explicitly synthetic and do not qualify real-source PTS.
- **Ambiguity, lifecycle, and bounds:** Repeated actual MCP and Bridge retrievals produce `AMBIGUOUS` (`tests/vip_fvs/integration/test_video_reference_adapters.py:375-381`, `:700-712`). A new server/Bridge instance cannot reuse history and returns `NOT_OBSERVED` (`:357-373`, `:688-699`). Session tests cover wrong keys/separate instances (`tests/vip_fvs/unit/test_video_reference_session.py:28-40`), exact identity (`:43-66`), duplicate and cross-modality ambiguity (`:69-87`), record/byte overflow (`:89-112`), expiry (`:114-122`), modality substitution (`:124-135`), and incomplete identity (`:137-145`). Unsupported multiplexed MCP transport hides video search and removes history refresh (`tests/vip_fvs/integration/test_video_reference_adapters.py:524-552`).

### Findings

None for the assigned Task 6 scope on the exact R158 candidate.

## Test doubles and evidence boundary

- `_video_result()` is a hand-built result double used for isolated argument, disabled-route, history-unit, and serialization-boundary tests (`tests/vip_fvs/integration/test_video_reference_adapters.py:12-42`). Focused actual-composition success cases do not monkeypatch `search_by_video_reference`; they use generated local fixtures, the checked synthetic runtime, the admitted synthetic index, and actual handler/resolver paths.
- Failure injection is scoped: MCP replaces `mcp_server.json.dumps` only to force a serialization error (`tests/vip_fvs/integration/test_video_reference_adapters.py:407-423`); Bridge temporarily caps `_encode` to one byte (`:719-729`). These establish commit-abstention behavior, not fault injection in a live transport process.
- The compatible all-adapter composition constructs synthetic source bytes, generated reference frames, and a local synthetic index. The loader, P3 retrieval, CLI/MCP/Bridge adapter paths are exercised without model/provider inference (`tests/vip_fvs/integration/test_video_reference_compatibility.py:112-226`).
- No real/archive media, real model/provider calls, live MCP stdio connection, or production deployment was used. Results qualify only the tested synthetic/model-free contract. No Task 7 acceptance conclusion is made.

## Independent verification

Both suites ran from this exact candidate worktree with the existing cached environment at `/Users/yusuf/.codex/worktrees/4c01/video-intelligence-pipeline/.venv`, `PYTHONPATH=src:experiments`; no installation or network activity occurred.

```text
PYTHONPATH=src:experiments /Users/yusuf/.codex/worktrees/4c01/video-intelligence-pipeline/.venv/bin/python -m pytest tests/vip_fvs/integration/test_video_reference_compatibility.py tests/vip_fvs/unit/test_video_reference_context.py tests/vip_fvs/unit/test_video_reference_session.py tests/vip_fvs/integration/test_video_reference_adapters.py tests/vip_fvs/integration/test_video_reference_retrieval.py -q
39 passed in 1.54s

PYTHONPATH=src:experiments /Users/yusuf/.codex/worktrees/4c01/video-intelligence-pipeline/.venv/bin/python -m pytest tests/vip_fvs/integration/test_video_reference_cli.py tests/vip_fvs/integration/test_video_reference_bridge.py tests/vip_fvs/integration/test_mcp_server.py -q
13 passed in 5.68s
```

`git diff --check 6da327abd217e5212026ed586c93c542a3604511..HEAD` passed. The whitespace-successor and final ledger-only deltas were separately inspected; executable files are identical between `8e3eaf6` and the reviewed R158 SHA.
