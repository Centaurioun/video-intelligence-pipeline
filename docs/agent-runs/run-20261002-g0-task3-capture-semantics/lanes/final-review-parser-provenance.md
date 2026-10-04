# Final Review: Parser Provenance

## Lane preflight

- Run/lane: `run-20261002-g0-task3-capture-semantics` / `FINAL-REVIEW-PARSER-PROVENANCE`
- Repository: `/Users/yusuf/Repos/video-intelligence-pipeline`
- Assigned worktree: `/Users/yusuf/.codex/worktrees/g0-task3-final-review-parser-20261002/video-intelligence-pipeline`
- Actual worktree: `/Users/yusuf/.codex/worktrees/g0-task3-final-review-parser-20261002/video-intelligence-pipeline`
- Branch: `agent/run-20261002-g0-task3-capture-semantics/final-review-parser-provenance`
- Exact base: `a7075eb1bf8b7e7344f937e72d96cf573b3174a9`
- Exact HEAD: `a7075eb1bf8b7e7344f937e72d96cf573b3174a9`
- Review diff: `820fbd8714d78859831a87a7ea930dd87c38fce5..HEAD`
- Write mode: `REVIEW_ONLY`
- Sole allowed write path: `docs/agent-runs/run-20261002-g0-task3-capture-semantics/lanes/final-review-parser-provenance.md`
- Initial worktree status: clean
- Preflight disposition: PASS; assignment identity and required revisions match.

## Review disposition

**PASS by inspection; no blocking or actionable findings.** The requested parser, descriptor acquisition, boundary refusal, and scope checks are supported by the actual source and tests in the reviewed tree. Tests were not run in this review lane; the run's verification record is reported only as supplied evidence, not independent execution.

| Area | Severity / disposition | Evidence and limits |
|---|---|---|
| CodeDirectory version/layout | PASS | `src/gate0/feasibility/macos_stage_b_evidence_projection.py:347-365` checks a minimum 44-byte base structure, exact declared length, and exact frozen version `0x20001`; then bounds identifier and special/code hash extents. The diff changes the version predicate from `>= 0x20001` to `== 0x20001`. Added malformed fixtures exercise next and future version rejection (`tests/gate0/unit/test_evidence_projection.py:149-162, 758-780`). I did not infer CPU, filetype, or reserved-field restrictions; those are not added by the candidate. |
| Malformed parser cases and superblob relations | PASS | Parser checks load-command bounds and uniqueness, signature extent, superblob magic/length/count, index bounds, unique slot inventory, each blob's bounds and slot-magic relation, and non-overlapping member ranges (`projection.py:299-345`). New fixtures cover duplicate LC_CODE_SIGNATURE, invalid dataoff/datasize, aliased index offset, partial overlap, truncated CodeDirectory hash extents, and unsupported versions; each asserts refusal, no returned source, descriptor cleanup, and unchanged synthetic tree (`test_evidence_projection.py:112-162, 758-806`). This review accepts the frozen fixture inventory and does not claim a general-purpose parser for other formats. |
| Three physical inputs / one executable acquisition | PASS | Capture reads exactly the retained `executable`, `info_plist`, and `code_resources` role descriptors, then passes those buffers to extraction (`projection.py:421-435`). Executable path fallback is prohibited in the test, which also asserts one graph acquisition for that role and reads the measured code region from the captured executable bytes (`test_evidence_projection.py:551-572`). |
| P08 before_read / before_publish | PASS | Identical-copy substitution is injected after `_begin_capture` before source reads and after extraction before publication. The parameter matrix covers all nine non-root graph edges in both phases; it checks byte/tree identity, distinct inode, refusal, and descriptor drain (`test_evidence_projection.py:706-756`). Root binding is separately exercised by the full namespace detach matrix at both phases (`:849-868`). |
| P02 no-follow / dir_fd / no absolute fallback | PASS | Descendant acquisition uses single child names relative to the exact retained parent fd with `O_NOFOLLOW`; directories also require `O_DIRECTORY` (`projection.py:72-85, 108-132`). Instrumented tests assert each parent fd, flags, and that descendant opens are non-absolute (`test_evidence_projection.py:390-437`); symlink substitution covers the ten graph edges (`:282-297`). Root itself is opened by the registered canonical root path, as expected. |
| P11 mixed Contents replacement | PASS | The parameterized test swaps `Contents` after the executable read and after the Info.plist read, then requires refusal and confirms reads came only from registered physical-input descriptors (`test_evidence_projection.py:807-835`). This covers mixed reads across a namespace replacement, not arbitrary concurrent filesystem adversaries beyond those modeled cases. |
| Continuous descriptor lifetime | PASS | The complete graph is retained at registration; capture validates it before reads, reads all three inputs through retained descriptors, validates after reads and extraction, publishes, then releases (`projection.py:108-140, 421-435`). Tests assert the descriptors remain live before capture, replacement at both boundary phases is rejected, and all ordinarily closable descriptors are drained on terminal paths. The unresolved-close case retains uncertain ownership without retry (`projection.py:181-210`; tests `:900-943`). |
| Scope | PASS | The proposed diff from the assigned review base changes two run evidence/receipt files, one lane review memo artifact, the parser module's single version predicate, and focused projection tests. No Task 4–12, provider/runtime, archive, or architecture changes appear in the diff. The code delta is limited to the plan-frozen version strictness; test additions stay in the assigned test file. |

## Verification boundary

No tests were run, as directed. `git diff --check` was not used as a substitute for tests. The supplied `docs/agent-runs/run-20261002-g0-task3-capture-semantics/verification.json` reports focused and full Gate-0 runs, but those results are not independently verified by this lane.
