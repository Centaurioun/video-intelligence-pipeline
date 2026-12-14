# VIP-F03-G2-B-PREP-001 — Aggregate Library over stdio

**Disposition:** preparation only; execution not authorized.
**Frozen candidate:** 684ae454e1c036730cb6dd863f03672edad2738c / tree 31751929dc54881dfc1cf85172c0a389f2148114.
**Harness:** f03_g2_b_stdio_harness.py; SHA-256 eb75569411124faed75b329c57f2d1b3727d58a8341dca45922763165628f7f9. Static Python syntax compilation passed; no harness function, MCP process, fixture or test was executed.

## Harness boundary

The scratch-only harness uses the accepted candidate's mcp_server._make_server, mcp_server._serve, mcp_tools.build_personal_local_library_search_tool, PersonalLocalLibrarySearchSession and the existing synthetic authorization fixture. It starts one independent child process using MCP stdio, then uses a normal MCP client over the child's stdin/stdout. Its synthetic executor returns one typed MATCHED hit with source revision/occurrence identity and source-native PTS/timebase. It expires in 2027 to avoid the existing fixture's 2026-12-14 expiry. The one authorized query budget is consumed by success; the second query must deterministically refuse. A child-written sentinel records session closure; the stdio context must retire the child.

This proves only a fake-executor aggregate MCP handler over actual interprocess stdio. It does not qualify the ordinary aggregate-library CLI's trusted authorization/model startup or real retrieval. G2-A separately accepted the ordinary CLI's actual stdio route for the base discovery server. No extra startup control is proposed because the B preparation's question is handler transport, while the model-backed CLI would exceed this synthetic scope.

## Proposed command and limits for adjudication

From the frozen candidate root, after a separate B execution release, create a fresh owner-only scratch and HOME and run once with an env -i environment:

    SOURCE=/Users/yusuf/.codex/worktrees/vip-f03-g2-a-001/video-intelligence-pipeline
    RUNTIME=/tmp/vip-f03-g2-a-001/runtime
    SCRATCH=/tmp/vip-f03-g2-b-001/scratch
    mkdir -m 700 -p "$SCRATCH" /tmp/vip-f03-g2-b-001/home
    env -i HOME=/tmp/vip-f03-g2-b-001/home TMPDIR="$SCRATCH" \
      PATH="$RUNTIME/bin:/usr/bin:/bin:/usr/sbin:/sbin" \
      PYTHONPATH="$SOURCE/src:$SOURCE/experiments:$SOURCE/tests/vip_fvs/unit" \
      PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 \
      PYTEST_ADDOPTS= VIP_G2B_SOURCE="$SOURCE" VIP_G2B_SCRATCH="$SCRATCH" \
      "$RUNTIME/bin/python" .orchestration/goals/VIP-EX-143/f03-g2-b-prep/f03_g2_b_stdio_harness.py

Proposed prospective ceiling: one harness invocation; one actual MCP child start; one synthetic executor call; two MCP tool calls (one budgeted success, one exhausted-budget refusal); 120 seconds; 256 MiB aggregate scratch; zero retries. Fake executor only; no model/provider/archive/media. The attempt and all limits require a separate binding release. Do not run now.

## Deterministic checks

- Only search_personal_local_library is listed by the spawned server.
- One query returns a typed successful synthetic response, including exact source identity, occurrence, source revision, PTS interval and timebase.
- A second query after the sole query/constructor budget is spent returns PERSONAL_LOCAL_LIBRARY_SEARCH_DENIED and no second executor call.
- Client closes stdio; server lifespan closes its session; child records session_closed=true and exits.

The harness was inspected and syntax-compiled only. No TDD execution, runtime startup, fixture generation, media, model or source/test edits occurred.
