# T3 — SDK-independent MCP handler contract

**State:** HANDLER_CANDIDATE; protocol integration not qualified.  
**Canonical base:** `3b38104ce2de00bedfae6fc4aa0c5dd4ef5c475d`.  
**Consumes:** T1 `DiscoveryRequest`, `DiscoveryResult` and `discover` contract.  
**Owner:** root coordinator; exclusive ownership of the handler and focused test.

## Scope

Provide the smallest read-only search handler that binds trusted process context, delegates to the shared T1 discovery service and projects an explicit path-free candidate allowlist. Keep original query text, raw score, evidence class, native PTS/timebase and separate availability values. Enforce query and top-k bounds before discovery and bound candidate count after service return.

Files: `src/vip_fvs/mcp_tools.py` and `tests/vip_fvs/unit/test_mcp_tools.py`. Reuse the existing `vip_fvs` source package because the canonical baseline has no root `pyproject.toml`, `setup.py` or `setup.cfg`, and no existing `src/vip_mcp` package. No new dependency, package configuration or protocol entrypoint is part of this slice.

## Verification

- RED: before the handler existed, the focused test failed importing `vip_mcp.tools` (`ModuleNotFoundError`); this also established that an unconfigured separate `vip_mcp` package path is not usable in the partial source snapshot.
- GREEN after co-locating under `vip_fvs`: `python3 -c 'import sys,types,runpy; p=types.ModuleType("vip_fvs"); p.__path__=["src/vip_fvs"]; sys.modules["vip_fvs"]=p; runpy.run_path("tests/vip_fvs/unit/test_mcp_tools.py",run_name="__main__")'` — 2 passed.
- `python3 -m py_compile src/vip_fvs/mcp_tools.py tests/vip_fvs/unit/test_mcp_tools.py` — passed.
- System Python 3.14.9 and the existing spike virtualenv Python 3.14.9 both report MCP SDK not installed. No SDK or dependency was downloaded or installed.

## Current implementation checkpoint

At the corrected implementation branch descendant of `071338dd24f63e12d9531bc4b1686635d0c7d2c9`, the handler now:

- Projects generation, space, revision and occurrence identities only as response-local opaque references.
- Preserves only known-safe service error codes; untrusted exception text and unknown error codes become `DISCOVERY_FAILED`.
- Resolves candidate detail only through the bound context's transient reference store and returns the existing path-free candidate allowlist.
- Rejects a detail lookup when the reference scope changes during resolution.

TDD regressions reproduced both the uppercase error-text leak and a deterministic scope change after candidate lookup. A synthetic CLI-independent check also exercised candidate detail through the actual discovery service and context-local reference store. On the partial snapshot, 10 MCP handler tests, 16 discovery-service tests and 8 multi-query tests passed together (34 total) using the namespace-package bootstrap that bypasses the incomplete package initializer. `py_compile` passed for the changed handlers, service, and focused tests. An independent read-only review found no remaining actionable issues.

This still does not implement an MCP SDK server, transport, registration, startup or client interoperability. Full package regression and real retrieval remain unverified; no SDK installation, model, media, protected index or provider was used.

## Boundary

This slice is an SDK-independent callable handler only. It does not implement an MCP server, transport, tool registration or protocol interoperability. The official Python SDK's current documentation describes the stable v2 line, Python 3.11+, and stdio/Streamable HTTP/SSE transports; pinning a version, adding dependency/configuration and running the SDK's protocol smoke remain a separate dependency-qualified follow-up. Sources: https://github.com/modelcontextprotocol/python-sdk and https://py.sdk.modelcontextprotocol.io/.
