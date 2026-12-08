# P4 Task 3 Ruling 142 Remediation Receipt

**Date:** 2026-12-08
**Lane:** `VIP07-P4-TASK3-MCP-R142-REPAIR`
**Status:** `LOCAL_UNCOMMITTED_FOR_CONTROLLER_VERIFICATION`

## Candidate and scope

- Exact signed starting candidate: `de61a7c860b18c6977661c3b26c555e68e7b3344`
- Starting tree: `b721a9621ef03a5ef64ab62442b201b62a16002b`
- Parent Task3 candidate: `6361696d66a629c6f45d771dd659d9a270ebf351`
- Branch: `codex/vip07-p4-task3-mcp-20261208`
- No commit or push was made; controller retains final commit and publication authority.

Changed paths:

- `src/vip_fvs/mcp_tools.py`
- `tests/vip_fvs/integration/test_video_reference_adapters.py`
- This remediation receipt.

No changes were made to `mcp_server.py`, Task1/P3, Bridge, CLI, or other product paths.

## Finding and repair

Capability validation now calls the existing `verify_registry_snapshot` using the startup context's independently anchored `expected_registry_snapshot_sha256`. It does not derive a replacement expected digest from the current registry. A replacement registry whose canonical-projection-covered `provenance_ref` changes is rejected; the MCP tool is absent, direct invocation returns `MCP_TOOL_UNKNOWN`, and P3 is not called. The valid Task1-loaded context remains enabled.

The regression covers the changed `provenance_ref` field in the current canonical registry projection. It makes no coverage claim for registry fields omitted from that projection.

F140-02 single-peer-stdio gating and F140-03 post-serialization history commit behavior were preserved and rerun.

## RED and verification evidence

Behavioral RED against exact starting candidate `de61a7c860b18c6977661c3b26c555e68e7b3344`:

```text
PYTHONPATH=src:experiments .venv/bin/python -m pytest tests/vip_fvs/integration/test_video_reference_adapters.py -q -k registry_commitment
1 failed, 8 deselected
```

Post-repair commands and results:

```text
PYTHONPATH=src:experiments .venv/bin/python -m pytest tests/vip_fvs/integration/test_video_reference_adapters.py -q -k 'registry_commitment or unsupported_transport or serialization_failure'
3 passed, 6 deselected

PYTHONPATH=src:experiments .venv/bin/python -m pytest tests/vip_fvs/integration/test_video_reference_adapters.py -q
9 passed

PYTHONPATH=src:experiments .venv/bin/python -m pytest tests/vip_fvs/integration/test_reference_interfaces.py tests/vip_fvs/integration/test_mcp_shared_parity.py -q
26 passed

PYTHONPATH=src:experiments .venv/bin/python -m py_compile src/vip_fvs/mcp_tools.py tests/vip_fvs/integration/test_video_reference_adapters.py
passed

git diff --check
passed
```

Environment was the existing local `.venv`, Python 3.13.18, pytest 8.3.3, MCP 2.3.0, NumPy 2.5.5, and Pillow 13.0.0. No installation or network access was used.

## Hashes and limitations

Before creating this receipt, the source/test diff from the exact starting candidate had SHA-256:

`1be383bd97f5ab3b19b41d6dbaff08cc6d51d1ec2f3f276c15fee662b81ea993`

The origin tracking ref was not present in the local repository, and no fetch was attempted under the no-network instruction. Thus the provided origin state was not independently refreshed in this repair. Current local candidate remains uncommitted and unpushed for controller verification.

Evidence is limited to synthetic adapter tests and static compilation. No real media, real model, provider, production operation, integration qualification, or Gate claim was performed.
