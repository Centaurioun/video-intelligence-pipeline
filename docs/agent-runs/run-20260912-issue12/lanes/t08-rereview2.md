# T08 scoped fix re-review 2

run_id=run-20260912-issue12  
lane_id=t08-rereview2  
model=gpt-5.6-luna  
reasoning_effort=medium  
review_mode=SCOPED_FINAL_FIX_REVIEW  
write_mode=REVIEW_ONLY  
base_sha=ed7e313  
fix_head=1b67169fb6b851e1f1f36c04027c6b1b8f11bfe9  
review_range=ed7e313..1b67169

## Scope and verification

Reviewed the second T08 fix range for the previously reported vacuous family
decision, typed mapping/origin/time-base requirements, uncertainty expansion,
and regressions. The family omission path is fixed: `decide_gate` now requires
all four frozen semantic family IDs before threshold evaluation, and the added
negative test returns `INVALID_PROTOCOL` rather than allowing an empty `all()`
to pass.

Observed commands:

- `python3 /Users/yusuf/Repos/video-intelligence-pipeline/.agents/skills/video-intel-orchestrator/scripts/preflight.py --json` — `ok: true`; clean linked worktree at `1b67169`. The lane-local `.agents` path is absent, so the canonical repository skill path was used.
- `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_metrics_decision.py -q` — `8 passed`.
- `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit -q` — `75 passed`.
- `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0 -q` — `110 passed`.
- `git diff --check ed7e313..1b67169` — clean.

## Findings

### 🔴 Blocker — malformed typed evidence can still produce a hit

`_intersects()` checks only truthiness for `mapping_ref`, `origin`, and
`time_base`; it does not validate the required rational/object shape or use
the declared mapping to derive the candidate semantic interval. A direct
probe with `origin={"bogus": 1}` and `time_base={"bogus": 1}` returns `True`
when raw `start`/`end` overlap. The contract requires deterministic
stream-origin mapping and treats missing/invalid mapping, origin, or time-base
conversion as `INVALID_PROTOCOL`, not a valid match. The current path can
therefore turn malformed evidence into a grade-2 Hit@10.

### 🔴 Blocker — uncertainty wire shape and conversion failure are not fail-closed

The normative gold-event schema uses an uncertainty object with `lower` and
`upper` exact values, while `_intersects()` requires `uncertainty.start` and
`uncertainty.end` and converts all values through `float()`. A schema-shaped
uncertainty object is silently treated as no match (the `KeyError` is caught
and `False` returned), rather than invalid protocol; non-numeric values likewise
return `False`. This violates the explicit requirement that uncertainty
conversion failures yield `INVALID_PROTOCOL`, and it abandons exact-rational
semantics. The positive expansion case added by the fix does demonstrate
half-open overlap after expansion, but only for the ad hoc float/start-end
shape.

## Verdict

`T08_REREVIEW_NEEDS_WORK`: the missing-family vacuous-PASS blocker is addressed
and all focused/unit/Gate-0 tests are green, but malformed typed mapping and
schema-shaped/invalid uncertainty can still be scored as an ordinary miss or
even a hit. No production files were modified in this review lane.

## Compact handoff

Status: NEEDS_WORK  
Candidate: `1b67169fb6b851e1f1f36c04027c6b1b8f11bfe9`  
Memo: `docs/agent-runs/run-20260912-issue12/lanes/t08-rereview2.md`  
Changed paths reviewed: `src/gate0/evaluation.py`, `src/gate0/stages/report.py`, `tests/gate0/unit/test_metrics_decision.py`, T08 lane evidence  
Verdict: FAMILY_FIX_PASS / TYPED_JOIN_FAIL  
Blockers: validate mapping/origin/time-base structures and exact uncertainty conversion; fail closed as INVALID_PROTOCOL.
