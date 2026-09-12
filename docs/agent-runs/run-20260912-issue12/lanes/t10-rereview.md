# T10 scoped re-review

- Run/lane: `run-20260912-issue12/t10-rereview`
- Base/fix range: `049b44d..450ab97`
- Head: `450ab97ea55b4a32de3fed9949e50079eb6ddbc9`
- Model/reasoning: `gpt-5.6-luna`, medium (verified by dispatch)
- Scope: immutable repeat attempt/transitions/comparison publication, strict `REPORTED` predecessor, frozen-identity tamper rejection/exit 20, evidence-based verifier flags, and new breakage.

## Verification

- `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/integration/test_cli_repeatability.py tests/gate0/integration/test_verifier.py -q` — **8 passed**.
- `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0 -q` — **128 passed**.
- `/Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python scripts/verify-gate0.py --repeatability --repeat-comparison-closure --synthetic-only --deny-network --secrets --redaction --prohibited-artifacts --no-provider` — all requested Gate-0 evidence flags **PASS**.
- `git diff --check` — **PASS**.
- `bash scripts/verify-workspace.sh` — expected lane limitations: fails because this is a non-`main` review branch, reference-pack source/map integrity is unavailable in the isolated worktree, and the preserved prototype `.env.local` check is not satisfied. No T10-specific failure was reported.
- Manual fresh-process probe confirms `frozen-index` repeat returns 0, while `full-pipeline` against the same frozen reported manifest returns exit 20.

## Findings

### 🔴 **Full-pipeline repeat cannot satisfy the required T10 mode contract**

`src/gate0/repeat.py:74-85` treats `manifest["frozen_input"]` as having one fixed `mode`, and rejects any requested mode that differs. `src/gate0/cli.py:59-64` then requires the caller's digest to equal the single top-level `manifest["frozen_input_digest"]`. Consequently, a manifest prepared for the normal `frozen-index` digest cannot accept the required `--mode full-pipeline` repeat (it exits 20 before creating an attempt); changing the snapshot to `full-pipeline` would instead invalidate the frozen-index digest. The implementation therefore does not implement the plan's explicit requirement that both `--mode frozen-index` and `--mode full-pipeline` create a repeat `AttemptRecord`, lifecycle transitions, and comparison from the reported run. Add a mode-independent frozen-input identity/projection or persist per-mode canonical digests, then add a fresh-process regression covering successful full-pipeline invocation and its idempotent second invocation.

### 🟡 **Malformed comparison state can escape the declared exit-code contract**

In `src/gate0/cli.py:65-74`, `repeat_comparisons` is iterated before checking that it is a list. If a malformed manifest stores a mapping, `comparison` is a string key and `comparison.get(...)` raises `AttributeError`, producing a traceback/non-contract exit rather than the specified illegal-state exit 20. Move the `isinstance(comparisons, list)` check before iteration and add a table-driven malformed-state test.

## Disposition

**SPEC: FAIL; QUALITY: FAIL.** The requested scoped fixes for strict `REPORTED`, frozen top-level identity tamper rejection, immutable attempt/lifecycle/comparison append publication, and evidence-backed T10 verifier flags are present and covered by passing tests. The full-pipeline mode blocker is load-bearing and must be fixed before T10 acceptance; the malformed-state issue is a secondary robustness gap. No unrelated new regression was observed.

Status: `NEEDS_WORK`; lane `t10-rereview`; base `049b44d`; candidate `450ab97`; blockers: full-pipeline repeat mode binding; malformed comparison-state exit handling; tests: focused 8 passed, full 128 passed, T10 verifier flags passed.
