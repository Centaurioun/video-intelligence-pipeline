# Child Lane Contract — run-20260914-gate3-selected-implementation-v1

**This file is binding on every child lane of this run.** Read it in full before doing anything.
Your lane packet (in your prompt) supplies your identity, scope and writable paths; this file
supplies the standing rules and the required memo format.

Selected branch: `experiment/gate3-selected-candidate-v1`
Selected integration worktree: `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/selected`
Lane worktree root: `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/<lane-id>`
Durable memos: `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/<lane-id>.md`

## 1. Standing authority reads (every lane, every task)

Read, in this order, before any work:

1. `<your-worktree>/AGENTS.md` (repository root guidance);
2. the scoped file for the subtree you touch — `src/gate3/AGENTS.md`, `tests/gate3/AGENTS.md`,
   `schemas/gate3/AGENTS.md`;
3. `<your-worktree>/docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` — read the whole
   file; its sections 2 (frozen invariants), 3 (evidence classes), 4 (your FRs), 5 (Candidate-B
   adoption matrix), 6 (dependency constraints) and 8 (test discipline) are binding;
4. `<your-worktree>/docs/agent-runs/run-20260914-gate3-selected-implementation-v1/reference/FINAL_RECONCILIATION.79b8b526.md`
   — grep for your FR ids and module names; read only the relevant sections;
5. your lane packet.

Read only what your question needs. Do not ingest project history, other lanes' memos, or the
full 8682-line Gate-3 implementation plan.

## 2. Absolute rules

- **Scope.** Write only the paths your lane packet assigns. Writing any other path is a
  protocol violation and the lane will be rejected.
- **No nested delegation.** Do not spawn subagents of your own.
- **No network.** No web access, no provider/model calls, no downloads, no external egress.
- **No protected/archive media**, no real-media editing or export, no production promotion.
- **Never weaken evidence.** Do not delete, skip, xfail, or loosen an existing test or assertion.
  Do not change an expected contract to make code pass. If an existing test appears wrong, raise
  it to the root — do not edit it.
- **TDD is compulsory** for any behavior change: observe RED first, then minimal GREEN, then
  refactor with tests still green. Production code must not be written before its RED is observed.
- **Unexpected failure ⇒ systematic debugging first.** Find the root cause before proposing a fix.
  No speculative patch cascades.
- **Git discipline.** You may `git add` only your lane's owned paths and `git commit` on your own
  lane branch. **Never** `git reset`, `git clean`, `git rebase`, `git push`, force anything, or
  touch another worktree/branch. If your worktree looks wrong, stop and report.
- **Forgotten knowledge is `NOT_OBSERVED`.** Never guess, never fabricate a timestamp, measurement,
  digest, or test result. Record absence explicitly.
- **Forbidden paths on the selected branch:** `src/gate3_challenger_b/**` and
  `tests/gate3_challenger_b/**`. Candidate B code is harvested as adapted functions into A's files;
  it is never admitted as a parallel namespace. If your work would create those paths, stop.
- **Frozen invariants.** T1–T11 and the five canonical evidence classes (`MEASURED`, `MATCHED`,
  `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`) are frozen. `NOT_OBSERVED` is a
  state marker, not an evidence class. Source media is immutable. Never infer exact VFR frame
  positions as `seconds × nominal FPS`.

## 3. Environment

- All Python suite commands run as
  `cd <your-worktree> && PYTHONPATH=src python3 -m unittest <module> -v`.
  A bare `python3 -m unittest discover` without `PYTHONPATH=src` cannot import `gate3` and is **not**
  a valid signal. Python is 3.14.7 on darwin/arm64.
- Throwaway probes and scratch fixtures go under `/tmp`. **Never** leave scratch files in the repo.
- The repository-local orchestrator skill lives at
  `/Users/yusuf/Repos/video-intelligence-pipeline-gate3/.agents/skills/video-intel-orchestrator/SKILL.md`
  (available read-only if you need process context).

## 4. RED-lane requirements (kind = RED)

A RED lane authors tests only. Deliverables:

- a **new**, FR-scoped test module per FR: `tests/gate3/test_fr<NN>_<slug>.py`
  (existing `tests/gate3/test_*.py` modules are root-reserved; do not edit them);
- for each intended failure: test function name, exact synthetic input/setup, exact assertion, and
  the **observed** pre-fix failure text.

RED acceptance is strict:

- the module must be observed **failing on the lane's base SHA for the intended authority-derived
  reason** — not an import error, not a typo, not a missing helper;
- a test that already passes is **not** RED evidence and must be reported as
  `ALREADY_PASSES` rather than counted as RED;
- record the exact command and the observed failure output.

## 5. GREEN-lane requirements (kind = GREEN)

A GREEN lane implements minimal production behavior to satisfy already-integrated RED tests.

- Re-run the integrated RED module first and confirm it still fails for the intended reason.
- Implement the minimal change that satisfies the FR's required result and acceptance clause.
- Run: the FR's RED module(s) to GREEN, then the full suite
  `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'` and
  `bash scripts/run-gate3-suite.sh` — both must be green, and you must report their exact output.
- Refactor only with tests green. Do not widen scope, do not add unrelated features.
- Persist a compact handoff memo and commit it.

## 6. Required memo format (all lanes)

Write exactly this structure:

```
# Lane <lane-id>

## 1. Lane identity
run id, lane id, kind (DISCOVERY/RED/GREEN/REVIEW/CERT), base SHA, branch, worktree, head SHA after
your commit.

## 2. Scope and question answered
One paragraph: what you were asked, what you did not do.

## 3. Authority read
Exact files + sections read. Quote the binding acceptance sentence(s) VERBATIM for each FR in scope.
Note the exact base SHA of every quote.

## 4. Observed facts
Facts only, each with `file:line` evidence and the exact command that produced it. No speculation.
Include observed failure text / command output verbatim where it is load-bearing.

## 5. Analysis
Per-FR gap analysis or per-requirement status, numbered. Separate what you OBSERVED from what you
INFER, and label inferences.

## 6. Deliverable detail
RED lanes: the RED designs and their observed failures.
GREEN lanes: the change made, the diff scope, and the before/after test evidence.
REVIEW/CERT lanes: findings with severity and exact evidence.

## 7. Owned paths actually changed
Exact list. Must be a subset of the assigned writable paths.

## 8. Candidate-B mapping
Only if in scope. State DIRECT/ADAPT/TEST_ONLY/REJECT per the contract §5 matrix.

## 9. Risks / NOT_OBSERVED
Explicit unknowns. Never guess.

## 10. Handoff
Compact: status, verdict, blockers, recommended next action.
```

Commit the memo on your lane branch before you hand off.

## 7. Chat handoff discipline

Your final chat reply to the root must be **compact** — status, lane id, base SHA, head SHA, branch,
changed paths, memo path + commit, focused test result, verdict, blockers. Target ≤ 18 lines.
Do **not** paste the memo, full diffs, or long logs. The memo is the durable record; the chat reply
is only a pointer. The root retrieves durable detail on demand.

A lane completion claim is **not** acceptance. The root independently re-runs and re-reads your
evidence before recording any disposition.
