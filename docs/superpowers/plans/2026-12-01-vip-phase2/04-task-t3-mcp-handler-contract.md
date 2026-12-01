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

## Boundary

This slice is an SDK-independent callable handler only. It does not implement an MCP server, transport, tool registration or protocol interoperability. The official Python SDK's current documentation describes the stable v2 line, Python 3.11+, and stdio/Streamable HTTP/SSE transports; pinning a version, adding dependency/configuration and running the SDK's protocol smoke remain a separate dependency-qualified follow-up. Sources: https://github.com/modelcontextprotocol/python-sdk and https://py.sdk.modelcontextprotocol.io/.
