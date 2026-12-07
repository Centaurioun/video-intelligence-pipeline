# Task 100A execution evidence

## Binding and scope

- Starting candidate: `38e3431e0b3fdbc0086489cad563dfcef5ab485c` (tree `ce045cd473d220980528f9a9b61e74b1b7081e4c`).
- Worktree: `codex/vip07-p5-100a-visual-generation-binding`.
- Canonical `main` and `origin/main` were equal at `92788977033515770c58444592dbcc65fde31ae6` at start.
- No P1/P2/P4/P5/S99 acceptance test was edited. Product changes are confined to `src/vip_fvs/visual_rag_evidence.py`; the new focused test module is `tests/vip_fvs/integration/test_p5_visual_generation_binding_100a.py`.
- Environment: cached CPython 3.13.18, pytest and existing cached MCP 2.3.0 packages. No package install, model/provider use, or media retrieval occurred.

## Behavioral RED and remediation

- `red_behavioral.log` / `.exit`: ordinary MCP and Bridge startup, each with image-reference and visual-evidence configs, retrieved a POINT identity and passed that identity directly into `inspect_visual_evidence` in the same session. Both assertions failed with `CANDIDATE_IDENTITY_UNVERIFIED` (2 failed, exit 1). This is the intentional pre-fix product RED accepted in Architect Ruling 100.1.
- `red_ordinary_startup.log` and `red_ordinary_startup_corrected.log` preserve earlier test-harness setup attempts. The first failed because the Bridge collection database was outside its fixture index root. The second was a temporary test that asserted the observed pre-fix refusal and therefore passed; neither is product RED.
- `green_initial.log` through `green_compatibility.log` preserve successive fixture-correction failures (missing attestation, manifest binding, occurrence fixture fields, and MCP response-envelope shape). They are harness authoring records, not additional product defects.
- The production loader now defaults old configs to schema v1. Schema-v2 startup requires explicit `generation_schema_version=2`, `provenance_contract_version=1`, and an `expected_generation_id` equal to the locally recomputed trusted spec. No candidate identity participates in spec construction; candidate identity checks are unchanged.
- Final focused 100A suite: `final_focused_transport.log` / `.exit`, 6 passed, exit 0. MCP now uses an initialized `ClientSession` over the normal stdio server transport for image retrieval followed by inspection in that same session; Bridge uses two requests on the same normally initialized Bridge server. Coverage includes dense score/provenance, null RRF, no fabricated query text, source-native PTS/timebase, authorized synthetic image digest, schema-v1 compatibility, and refusal of missing/wrong schema-v2 commitments including an incorrect expected generation ID.
- Independent reviewer found no production correctness issue and identified that the earlier MCP callback-only test did not exercise a client session. That coverage gap was corrected in the final focused run above. The review checkout itself could not collect pytest because its environment lacked the repository's top-level `tests` package import path; the exact same committed candidate's focused suite passed in this execution worktree.

## Regression executions

The following are fresh 100A executions with stdout/stderr in the named `.log` and actual process status in the matching `.exit` file:

| Command target | Result |
| --- | --- |
| `tests/vip_fvs/integration/test_reference_e2e_qualification_supplementary.py` | 6 passed, exit 0 (`s99.log`) |
| `tests/vip_fvs/integration/test_reference_e2e_qualification.py` | 15 passed, exit 0 (`p5_frozen.log`) |
| Frozen adjacent P2/P4 retrieval regression files listed in `p2_p4_frozen_regressions.log` | 71 passed, exit 0 |
| `tests/vip_fvs/unit/test_visual_rag_evidence.py tests/vip_fvs/unit/test_visual_rag_grounding.py` | 9 passed, exit 0 (`visual_rag_units.log`) |
| `tests/vip_fvs/integration/test_visual_rag_final_certification.py` | 1 passed, 2 failed, exit 1 (`visual_rag_regressions.log`) |
| Same final certification file excluding the two SDK-assertion cases | 1 passed, 2 deselected, exit 0 (`visual_rag_final_certification_remaining.log`) |

The two failing legacy Q66 cases stop at the frozen test adapter's access to `CallToolResult.isError`; the available MCP 2.3.0 object exposes `is_error`. They fail before reaching the inspected generation-binding behavior. Their tests are unchanged from the base; this is recorded as an existing test/runtime API mismatch, not attributed to 100A. See the full trace in `visual_rag_regressions.log`.

`git diff --check` passed on the tracked source diff before adding the raw output bundle. Pytest tracebacks preserve their exact whitespace; therefore, the staged whitespace check is scoped to source, test, Markdown and exit-code files while the raw `.log` files remain byte-for-byte command output. The required workspace verifier and staged secret scan are recorded after the candidate commit in this directory.

## Historical S99 artifacts

The accepted 38e3431 candidate's S99 record contains summaries but no raw S99 stdout/exit artifact. A search of its `docs/agent-runs/2026-12-07-wp-nt5-p5-point-098b/` bundle confirmed that original raw S99 logs are **unavailable**. The `s99.log` / `s99.exit` files above are a new exact-suite rerun against the 100A working candidate, not reconstructed historical output.

The raw original P5 and adjacent P2/P4 records that are available remain at `docs/agent-runs/2026-12-07-wp-nt5-p5-point-098b/formal_focused.log`, `formal_focused.exit`, `p2_p4_regressions.log`, and `p2_p4_regressions.exit`.
