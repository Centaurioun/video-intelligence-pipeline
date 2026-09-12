# T07 ranking review lane memo

- Run/lane: `run-20260912-issue12/t07-review`
- Candidate: `b8c7c0ad9c6f17b4b62e8a64a0e2fdb61c37e9e5`
- Base: `f5f0701e26f78e653f5a43817de016f0378cea8f`
- Scope: review-only; deterministic local cosine ranking, total-order tie
  contract, status retention, and no-label/provider boundary.
- Preflight: `python3 /Users/yusuf/Repos/video-intelligence-pipeline/.agents/skills/video-intel-orchestrator/scripts/preflight.py --json`
  returned `ok: true`, clean linked lane. The repository-local skill path is
  absent in this linked worktree, so the absolute script was used.

## Verification

- `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_ranking.py -q` → **9 passed**.
- `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit -q` → **67 passed**.
- `git diff --check f5f0701..b8c7c0a` → clean.
- The candidate's requested `scripts/verify-gate0.py --ranking --determinism`
  flags are not implemented by the current verifier (reported as
  `NOT_OBSERVED` in the candidate memo); no runtime/model/provider/network
  execution was attempted.

## Findings

### 🔴 Spec blocker — absent window starts silently become `(0, 1)`

`src/gate0/ranking.py:41-43` maps `None` to `(0, 1)`, and line 97 calls
`_window_start(starts.get(candidate_id))`. Thus a successful representation
with no `window_starts` entry is ranked as if its normalized rational window
start were zero. T07's frozen tuple requires the actual normalized rational
window start; inventing a zero changes ordering for ties and can make two
different windows appear equivalent. Missing or malformed mapping evidence
must be a protocol/ranking error (or an explicit non-rankable status), never a
silent default. Add a failing test for a missing start and reject it before
constructing the tie key.

### 🟡 Important test/contract gap — total ordering is not exercised in a
fresh independent process

The committed T07 test suite only calls `rank_candidates` in-process. The lane
memo's "repeatability" is two fresh pytest invocations, which does not compare
serialized ranking output from independent Python processes and does not
exercise the candidate's golden file. T07 explicitly requires byte-identical
candidate ordering across fresh processes and fixed-order numeric behavior.
Add a subprocess/golden assertion that invokes the ranking seam twice with the
same fixture and compares canonical output, including finite scores and the
reduced rational tie key. Keep the test local-only and synthetic.

### 🟡 Important quality gap — successful rank rows are not validated against
the required representation descriptors

For `representation_status == "SUCCEEDED"`, `rank_candidates` validates only
the separately supplied vector (`src/gate0/ranking.py:88-97`). It does not
require the rank-eligible `RepresentationRecord` to carry the required
`vector_digest`, `vector_digest_algorithm`, `vector_encoding`, `vector_length`,
`normalization`, `pooling`, and `accumulation_order` fields frozen by the plan.
A caller can therefore rank a record with missing or contradictory provenance
metadata. T06 may produce valid records, but T07's boundary should reject an
incomplete rank-eligible record or have an explicit contract assertion; add a
negative test for missing descriptors so the ranking artifact cannot be
published without replay identity.

## Positive observations

- Primary scored rows use finite local dot products and deterministic fixed
  tuple ordering with UTF-8 byte keys for revision/window/candidate IDs.
- Candidate-ID duplicates are rejected before ranking, failed records remain
  status rows outside the primary rank, and the public API has no gold or
  judgment parameter path.
- Normalized-rational tuple inputs are reduced by GCD, and non-finite,
  zero, dimension-mismatch, and non-normalized vectors are covered by tests.

## Verdict

- **SPEC: ❌ NOT APPROVED** — the silent missing-window-start default violates
  the required typed mapping/tie contract. The independent-process and
  descriptor checks are additional important acceptance gaps.
- **QUALITY: ❌ NOT APPROVED** — focused unit tests pass, but the load-bearing
  missing-mapping case and fresh-process/golden behavior are not proven.

## Compact handoff

STATUS: COMPLETE
RUN/LANE: run-20260912-issue12/t07-review
BRANCH: agent/run-20260912-issue12/t07-review
BASE_SHA: f5f0701e26f78e653f5a43817de016f0378cea8f
HEAD_SHA: b8c7c0ad9c6f17b4b62e8a64a0e2fdb61c37e9e5
MEMO: docs/agent-runs/run-20260912-issue12/lanes/t07-review.md
CHANGED_PATHS: docs/agent-runs/run-20260912-issue12/lanes/t07-review.md
VERDICT: SPEC FAIL and QUALITY FAIL
BLOCKERS: missing normalized rational window start is silently defaulted to zero; fresh-process/golden ranking and descriptor-boundary tests are absent
DETAILS_PERSISTED: YES
