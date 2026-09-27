# Task8 N4A Primitive Provenance Follow-up

- Run/lane/task: `goal-20260924-g0-rev18` / `FIX-TASK8-N4A-PRIMITIVE-LINK` / resolve `P-G0R-T9-PRIMITIVE-PROVENANCE`.
- Executor request: `LUNA`, reasoning `medium`; continuation policy resolved as `gpt-5.6-luna`, reasoning `medium`.
- Base SHA: `96fab0aee0042e1238154a24dea75a22470e67a3`.
- Branch: `codex/g0r-task8-primitive-link`.
- Write scope: `src/gate0/feasibility/macos_stage_b_evidence_boundary.py`, `tests/gate0/unit/test_evidence_boundary.py`; unique lane memo only as required by the lane protocol.

## Finding and change

Task8 previously returned the measured five-field `N4ABoundaryPrimitive` beside an opaque `N4ASealCapability`, while the capability's verifier-private lifecycle state did not retain the measurements for Task9. The follow-up binds the exact immutable primitive to the private registry record for the exact capability and validates exact capability instance, repository context, generation, and lifecycle token at consumption. `_consume_n4a_primitive(capability, repository_context)` returns that same primitive once; successful consumption clears the registry primitive slot and sets a separate consumed bit, leaving the capability's general handle-use state intact. Copy, altered lifecycle, cross-generation, and replay attempts fail. Public capability fields and Task8 interface stay unchanged.

## Verification

- Exact collected Task8 test inventory: `105` cases.
- `PYTHONPATH=.:src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/pytest --collect-only -q tests/gate0/unit/test_evidence_boundary.py` — 105 collected.
- `PYTHONPATH=.:src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_boundary.py` — 105 passed.
- `PYTHONPATH=.:src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/pytest -q tests/gate0/unit` — 1341 passed.
- `git diff --check` — passed.

## Candidate and disposition

- Candidate code paths: the two assigned source/test paths above.
- Candidate head before this memo: `f3aa758c76ccec4271074b7e8dc4da285f6d9470`.
- Candidate code commits: `570b1cce3fb7465ec0430b7af11b882f06f52922`, `f3aa758c76ccec4271074b7e8dc4da285f6d9470`.
- Contract/schema deltas: none.
- Open blocker: independent read-only review requested by the main agent; acceptance/integration not yet observed.
- Authority boundary: synthetic/unit tests only; no build/sign, codesign, host/profile scan, provider/model request, protected media, Gate promotion, or canonical-main integration.
- Verdict: candidate is test-clean at the exact frozen 105-case inventory and ready for independent review; no acceptance inferred.
