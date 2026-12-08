# P4 Task7 R149 compatibility preparation receipt

**Goal/lane:** `VIP07-SUCCESSOR-20261208-R149` / `VIP07-P4-T7-PREP`  
**Base:** `7eecd99825b055d691bd91a60ef37e298c5890a2` (tree `9649b7e1c8dc6c02e0cde2ffd176f5f7b2006e67`)  
**Branch:** `codex/vip07-p4-task7-prep-r149-20261208`

## Preparation

Added `tests/vip_fvs/integration/test_video_reference_compatibility.py` with actual CLI `main`, MCP server `tools/list`/`tools/call`, and Bridge operation discovery/JSONL dispatch, while mocking only `video_serving.search_by_video_reference`. The synthetic mock follows the P3 response shape (`representation_kind`, `stream_index`, `occurrence_bindings`, `query_provenance`, and processor receipts). A shared semantic projection compares candidate order and identity, query/candidate source attribution, occurrence bindings, integer half-open source PTS and rational timebase, rank, and receipt fields across all three adapter envelopes. CLI stateless retrieval provenance remains `NOT_OBSERVED`; MCP and Bridge history lookups exercise only synthetic result bookkeeping.

The P3 search function is mocked. This is adapter-envelope contract coverage only: actual retrieval, candidate identity/native time emitted by P3, CLI config loader composition, and the CLI→loader→R145 encoder→R147→P3 path are **NOT_OBSERVED** and remain for controller follow-up after dependency acceptance. No adapter source was changed. No media, provider, model, Gate, production, or main-branch operation occurred.

## Verification

- Focused command: `PYTHONPATH=src:experiments /Users/yusuf/.codex/worktrees/vip07-p5-101a-compatibility-closure/video-intelligence-pipeline/.venv/bin/python -m pytest tests/vip_fvs/integration/test_video_reference_compatibility.py -q` — **2 passed** on the strengthened test.
- TDD evidence: the first stricter run failed because the old mock omitted fields present on P3's response contract (`representation_kind`); after shaping the mock to the P3 response and comparing all three actual adapters, the focused suite passed.
- Initial `pytest` lookup failed because the shell did not have a `pytest` executable; running the existing cached Python 3.13 environment with the required `PYTHONPATH` resolved this without installing or mutating dependencies.
- `bash scripts/verify-workspace.sh` — **failed with 2 expected checkout-context checks**: current branch is not canonical `main`, and reference-pack source/map integrity requires external sources absent from this isolated execution worktree. Remaining verifier checks passed, including tracked-file secret scan; development source authorization was reported `DISABLED_BY_OWNER`.
- Gitleaks 8.30.1 scoped scans of each changed file and the candidate commit range — **no leaks found**.

## R155 actual synthetic composition follow-up

**Goal/lane:** `VIP07-SUCCESSOR-20261208-R155` / `P4-T7-COMPOSE`
**Exact base:** `6da327abd217e5212026ed586c93c542a3604511` (tree `1f8ff7fcf320e049b1534a103b2d7382ad3715d7`)
**Branch:** `codex/vip07-p4-task7-compose-r155-20261208`

Added actual synthetic composition in the authorized compatibility test and a private deterministic video-window encoder binding in `src/vip_fvs/cli.py`. The encoder is fixed Python code supplied to the closed synthetic context loader; it is not selected through CLI flags, environment values, request fields, or config fields. The test constructs only temporary synthetic reference PNGs and an admitted synthetic index from the frozen P3 retrieval fixture, then calls the real CLI command/loader, P3 `search_by_video_reference`, MCP `_build_server`/tool dispatch, and Bridge startup/dispatch. The actual Bridge context predicate and real session components are used. No product adapter predicate, handler, P3 service, or history behavior is mocked in the actual-composition test.

The normalized envelopes matched across CLI, MCP, and Bridge for ordered candidate identity, query and candidate source attribution, occurrence identity, stream index, native half-open PTS and rational timebase, rank, processor receipt canonical SHA-256, query processor receipt canonical SHA-256, and video manifest SHA-256. The registered reference's actual source revision and candidate coverage coordinates are asserted. Unknown reference refusal codes match across all three adapters. Disabled route behavior and preservation of existing CLI `query-video`, MCP POINT/text-video tool names, and Bridge POINT/text-video operation names are covered.

One session-history limitation was observed: an actual successful Bridge response did not leave a record in that Bridge instance's history store (`NOT_OBSERVED` on follow-up lookup); the corresponding MCP history path is covered by the focused adapter suite. This lane owns no `bridge.py` path, so no Bridge implementation was changed. Task6/controller follow-up is needed to resolve this before claiming full provenance-history parity.

The encoder is deterministic and model-free. This run establishes local synthetic persisted retrieval and adapter behavior only. Real media, model inference, real-reference authorization, production serving, and retrieval usefulness remain **NOT_OBSERVED**. The R149 mock-boundary checks above are historical prep evidence; the R155 test uses actual P3.

### R155 verification

- `PYTHONPATH=src:experiments /Users/yusuf/.codex/worktrees/4c01/video-intelligence-pipeline/.venv/bin/python -m pytest tests/vip_fvs/integration/test_video_reference_compatibility.py tests/vip_fvs/unit/test_video_reference_context.py tests/vip_fvs/unit/test_video_reference_session.py tests/vip_fvs/integration/test_video_reference_adapters.py tests/vip_fvs/integration/test_video_reference_retrieval.py -q` — **39 passed**.
- `PYTHONPATH=src:experiments /Users/yusuf/.codex/worktrees/4c01/video-intelligence-pipeline/.venv/bin/python -m pytest tests/vip_fvs/integration/test_video_reference_cli.py tests/vip_fvs/integration/test_video_reference_bridge.py tests/vip_fvs/integration/test_mcp_server.py -q` — **13 passed**.
- Both commands used the specified cached CPython 3.13 environment; no dependency installation, network, provider, or model activity occurred.
- `bash scripts/verify-workspace.sh` — exit 1 with two environment-context checks: the isolated execution branch is not `main`, and external reference sources are absent in the checkout. All other checks passed, including tracked-secret scan; source-authorization enforcement reported `DISABLED_BY_OWNER`.
- Gitleaks 8.30.1 scanned the three assigned changed files — no leaks found. Candidate-range scan and final `git diff --check` are run after the signed checkpoint is created.
