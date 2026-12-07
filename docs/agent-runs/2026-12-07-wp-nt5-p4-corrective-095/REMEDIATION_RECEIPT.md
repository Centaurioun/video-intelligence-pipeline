# Ruling 095.1 P4 corrective remediation receipt

## Authorization and scope

Executed under Principal Architect Ruling 095.1 (`ROOT_CAUSE_TRACE_ACCEPTED`, `RED_PHASE_AUTHORIZED`). The lane is limited to synthetic image-to-POINT CLI, MCP, and Bridge exposure and the five named F95 regressions. No P1/P2 implementation, P5 qualification, P6, real-model execution, archive access, or canonical-main integration was performed.

## Root causes addressed

- Image-reference startup now uses one shared fixed synthetic EG2 test-double resolver, with an explicitly constructed schema-v2 `GenerationSpec` and semantic space.
- Trusted serving binds the metadata snapshot to the independently loaded source manifest digest and trusted revision. A configured expected revision is checked against the manifest; the single-entry manifest fallback is used only when unambiguous. Snapshot scope is checked against the independently derived spec/runtime scope.
- CLI startup configuration uses no-follow file opening and a bounded read that refuses input above 1 MiB before allocating the full file.
- Matched visual evidence retains reference ID, query modality, and query media digest; query-level evidence explicitly has null reference attribution.
- Session retrieval history uses a shared collision guard for image-reference and existing POINT/VIDEO_WINDOW retrieval writers. Conflicting histories mark that key ambiguous; visual evidence abstains for ambiguous history.
- Test-double output is identified as `synthetic-eg2-test-double`, not `real-eg2`.

## RED and GREEN evidence

- Pre-implementation focused RED is preserved in `evidence/f95-red.txt`: six intended behavioral failures, including acceptance of wrong/unbound trusted metadata, unbounded configuration read, dropped visual provenance, and silent history overwrite. This is the original pre-change run; it has not been replaced.
- Final focused command: `PYTHONPATH=src:experiments:/Users/yusuf/.cache/uv/archive-v0/9gryDrLbYTS5UoNj/lib/python3.13/site-packages /Users/yusuf/.local/share/uv/python/cpython-3.13.18-macos-aarch64-none/bin/python3.13 -m pytest -q tests/vip_fvs/integration/test_p4_ruling_095_regressions.py` — exit 0, **10 passed**.
- Frozen P4 interface command: same Python 3.13 environment, `pytest -q tests/vip_fvs/integration/test_reference_interfaces.py tests/vip_fvs/integration/test_reference_interfaces_supplementary.py` — exit 0, **31 passed**.
- MCP compatibility command: same Python 3.13 environment, `pytest -q tests/vip_fvs/integration/test_mcp_server.py tests/vip_fvs/integration/test_mcp_shared_parity.py` — exit 0, **7 passed**.
- Persistent Bridge subprocess: `PYTHONPATH=src:experiments /Users/yusuf/VIP-Workspace/environments/vip07-mcp-qual-py314/bin/python -m pytest -q tests/vip_fvs/integration/test_bridge_discovery.py` — exit 0, **1 passed**.
- P1/P2 contract regression command: same Python 3.14 qualification environment, `pytest -q tests/vip_fvs/integration/test_reference_consumption_integration.py tests/vip_fvs/unit/test_image_reference_retrieval.py` — exit 0, **58 passed**.
- `git diff --check` — exit 0.

The first combined Python 3.13 compatibility invocation included the persistent Bridge subprocess and failed because that subprocess selected a Python 3.14 interpreter without NumPy (`ModuleNotFoundError: numpy`); the seven in-process compatibility cases passed. Running the Bridge subprocess test in the established Python 3.14 qualification environment passed. No dependency was installed or environment mutated. Earlier evidence files in this directory record the broader pre-final focused/regression passes; the results above are the final-source reruns.

## Frozen acceptance identities

Each current file hash equals its base `1e3251c9df2c853657380827e8e81a58836d80e3` blob:

- P4 `tests/vip_fvs/integration/test_reference_interfaces.py`: `aa0272ff602b81e77fbaec1ed240ae3dccb326e2`.
- P1 `tests/vip_fvs/integration/test_reference_consumption_integration.py`: `67c1666a4482b6d0e5e5639141576922e96f11c2`.
- P2 `tests/vip_fvs/unit/test_image_reference_retrieval.py`: `10e3c2316d9636e6d09814df3325fb56a704fc0b`.

These are byte-for-byte unchanged. No frozen P1/P2/P4 acceptance file was edited.

## Publication state

This receipt documents the local corrective candidate only. Signed commit, workspace verifier, secret scan, and fast-forward-safe publication evidence will be appended after preflight and push. P4 reac acceptance remains subject to independent Architect review; the engineering branch is not canonical main.
