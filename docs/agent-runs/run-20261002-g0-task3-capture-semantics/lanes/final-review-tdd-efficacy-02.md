# Final TDD and Test Efficacy Review 02

- Run/lane: `run-20261002-g0-task3-capture-semantics` / `FINAL-REVIEW-TDD-EFFICACY-02`
- Review mode: `READ_ONLY`; only this memo is added.
- Reviewed range: `820fbd8714d78859831a87a7ea930dd87c38fce5..a7075eb1bf8b7e7344f937e72d96cf573b3174a9`
- Product/test changes in range: parser CodeDirectory version check and projection tests; no `test_evidence_boundary.py` change in this range.
- Repository mutation: `NO` (no product/test edits).

## Verdict

No Critical or Important findings. The new unsupported-version cases discriminate the intended parser behavior: v1.0.1 candidate code accepted all versions at or above `0x20001`, while the current code requires exactly `0x20001` (`macos_stage_b_evidence_projection.py:353-356`). The malformed fixtures are registered through `invoke_stage_b_build_app`; capture uses the resulting binding and real graph registration path (`test_evidence_projection.py:156-201, 783-790`). The tests assert refusal, exact binding state, session release, descriptor closure/EBADF, and an unchanged synthetic tree (`:793-803`).

P08 replacement coverage now exercises nine named edges at both `before_read` and `before_publish` (`test_evidence_projection.py:690-765`). It checks equal manifests for the original and replacement, distinct inodes, retained descriptor identity/readability, refusal, terminal descriptor closure, and preserved replacement content. This is an effective oracle against reopening a byte-identical namespace replacement.

## Findings

### Minor — alias fixture is refused by the wrong parser check

`test_capture_malformed_signed_image_refuses_without_publication` calls the fixture `superblob_offset_alias`, but that mutation points the requirements slot at the CodeDirectory start (`test_evidence_projection.py:136-138`). The asserted reason is `blob magic does not match its slot type` (`:772`), which is raised by the slot-magic check before the parser's overlap check (`macos_stage_b_evidence_projection.py:341-346`). Thus this case proves fail-closed behavior for a mistyped slot, but does not independently prove exact-offset alias rejection as its label suggests. Consider asserting the overlap reason by arranging two correctly typed blobs at the same offset, or rename the case to describe the wrong-slot-magic condition. This does not undermine the separate partial-overlap case.

## Test execution and chronology

- Attempted only the two assigned nodes: `pytest -q tests/gate0/unit/test_evidence_projection.py::test_capture_malformed_signed_image_refuses_without_publication tests/gate0/unit/test_evidence_projection.py::test_capture_byte_identical_replacement_refuses`.
- Result: `NOT_OBSERVED`; the isolated review worktree has no `pytest` executable (`zsh: command not found: pytest`). No dependency installation or alternate environment was used.
- The existing `external-review-remediation.json` records 235 focused projection/boundary passes and 1,472 Gate-0 unit passes on frozen candidate `820fbd8`; these are parent-run results, not reproduced by this lane.
- No new RED chronology is claimed. The new unsupported-version test cases are regression/test-efficacy evidence for behavior already corrected in the current commit, not a historically observed RED. Existing TDD chronology and its prior findings remain unchanged.

## Disposition

Acceptable for parent disposition, with the minor alias-fixture oracle note above. No code changes recommended as a release blocker.
