# 097A P4 compatibility and evidence closure

## Scope and candidate

- Authorized by Principal Architect Ruling 097, task 097A.
- Starting published candidate: `cb1df19182c1e1ff18697dadd548ccae33cf008b`.
- Scope was limited to MCP SDK Python-field corrections in the existing visual-interface test module and publication of durable execution evidence. No production source changed.

## Verified test-harness correction

The existing Python assertions used camelCase aliases unavailable in the installed MCP 2.3.0 model. Runtime field inspection confirmed:

- `mcp.types.CallToolResult.model_fields` contains `is_error`.
- `mcp.types.ImageContent.model_fields` contains `mime_type`.

Changed only three Python test accesses in `tests/vip_fvs/integration/test_visual_rag_interfaces.py`: `isError` to `is_error` (two assertions), and `mimeType` to `mime_type` (one assertion). The JSON wire field names and every behavioral assertion remain unchanged. No production compatibility shim was added.

The complete pre-change visual-interface module reproduced **3 passed, 2 failed** (exit 1). The byte-preserved compressed raw output and exit record are `evidence/visual-interfaces-red.txt.gz` and `.exit`. After the test-only correction, the same full module ran without exclusions: **5 passed** (exit 0), recorded in `evidence/visual-interfaces-green.txt.gz` and `.exit`.

## Retained 096A evidence

- Pre-096A behavioral RED against the archived production source from e7c600a0: **8 failed, 2 passed**, exit 1. The exact raw run is `evidence/096a-baseline-red.txt.gz`; the baseline was extracted with `git archive` to `/tmp/vip096a-red.Y3bcZZ/archive/src/vip_fvs` and did not modify the worktree.
- 096A final GREEN: **10 passed**, exit 0, in `evidence/096a-coexistence-green.txt.gz` and `.exit`.
- Commands, environment identities, regression counts and exits for the required prior suites are in `evidence/verification-inventory.md`, with earlier full command records referenced there.
- The inventory preserves the known visual harness RED before the correction; this closure resolves that test harness issue without changing production behavior.

## Immutability and boundary checks

- Relative to `cb1df191`, production paths have no delta. This closure adds only the three test-field corrections and durable evidence records.
- Frozen acceptance blobs are unchanged: P1 `67c1666a4482b6d0e5e5639141576922e96f11c2`; P2 `10e3c2316d9636e6d09814df3325fb56a704fc0b`; AC94 `aa0272ff602b81e77fbaec1ed240ae3dccb326e2`.
- P5 remains preparation only. No P5 qualification or engineering-branch/canonical-main integration occurred.
- New test/evidence-only successor signature, workspace verifier, secret scan and remote publication are recorded after the successor commit is created.

## Disposition requested

Request independent review for `READY_FOR_P4_FINAL_CLOSURE`. No new production architecture work is requested.
