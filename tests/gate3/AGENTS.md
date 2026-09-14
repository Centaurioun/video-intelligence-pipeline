# Gate-3 Test Instructions

Scope: `tests/gate3/**`.

Read repository root `AGENTS.md` and `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md`.

- TDD is mandatory for every behavior-changing repair.
- A repair RED test must be run on the pre-fix candidate and fail for the intended authority-derived reason.
- Do not weaken, delete, skip, xfail, loosen, or rewrite a test merely to make Candidate A pass.
- Preserve the exact historical B2 wrong-byte-with-real-wrong-digests regression as normative.
- Candidate-B B2 and M-8 contributions classified TEST_ONLY are supplementary; they do not create a second authority path.
- Include malformed scalar/container and adversarial authority cases required by the repair contract.
- Keep synthetic fixtures deterministic and local. Do not use the protected archive or external providers.
- Record exact commands, SHA, expected outcome and observed outcome in the lane memo.
- Unexpected failures trigger systematic debugging; do not patch by guessing.
