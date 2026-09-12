# T08 review

run_id=run-20260912-issue12  
lane_id=t08-review  
model=gpt-5.6-luna  
reasoning_effort=medium  
candidate_sha=7c03ac7de5140c0abe560848bfcdaa7e3fb25808  
base_sha=5a699ba  
review_mode=review-only

## Verification

- Preflight: `python3 /Users/yusuf/Repos/video-intelligence-pipeline/.agents/skills/video-intel-orchestrator/scripts/preflight.py --json` returned `ok: true`; this linked worktree is clean before the memo.
- Focused: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_metrics_decision.py -q` → `3 passed`.
- Unit regression: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit -q` → `70 passed`.
- `git diff --check 5a699ba..7c03ac7de5140c0abe560848bfcdaa7e3fb25808` → clean.
- Direct probes confirmed that a malformed family allocation produces denominator `1` rather than rejection, and an adjudicated reviewer disagreement is resolved by silently taking the first row's grade.

## Contract review

### Findings

1. 🔴 **T08 does not implement the required Hit@10 matching contract.** `evaluate()` reduces judgments to `(query_id, arm_id) -> grade`, overwriting multiple windows, and treats any grade-2 judgment as a hit. It never consumes ranked candidate rank/top-ten membership, source-revision equality, typed interval mapping, half-open intersection, uncertainty, duplicate policy, or authoritative `gold_events.jsonl`. Consequently a grade-2 review for a rank-11/nonmatching window can become a primary hit, while a valid grade-2 event can be lost when another window overwrites the dictionary entry. This violates the T08 card and spec §6 and can produce an incorrect PASS/FAIL decision. The evaluator needs an explicit ranked/gold/judgment join and must distinguish empty/failed ranking from absent labels rather than defaulting missing joins to zero.

2. 🔴 **Family denominators are not fixed or validated.** The implementation computes `len(fam)` for whatever query rows carry a family, including zero or non-six populations, while still naming the population `evaluation_family_<family>_6`; it does not reject missing/duplicate/wrong-family query IDs. A malformed query set can therefore emit a metric with denominator 1 (or 0) and still reach report decision logic. The contract requires fixed six-query family membership and denominators, with invalid protocol rather than silently changing the population.

3. 🔴 **Adjudication does not establish the adjudicated grade.** `reviewer_judgments()` only checks that both disagreeing rows have a non-empty `adjudication_ref`, then returns `group[0].grade`. The adjudication reference is not resolved or required to contain a final grade, so reviewer ordering controls the metric and a disagreement can be converted into a false hit or miss. This is incompatible with the two-reviewer/adjudication and immutable judgment requirements; unresolved disagreement must remain invalid/not-run, or a validated adjudicated result must be consumed.

4. 🟡 **Reviewer input digests and token-map binding are caller-trust only.** `load_reviewer_input()` compares the envelope fields to caller-supplied expected strings but does not recompute `input_digest` from canonical bytes or `blind_mapping_digest` from the supplied token map. `_mapping_digest()` exists but is unused and hard-codes a zero config digest. A caller can therefore pass arbitrary expected digests/token mappings and accept tampered review input, contrary to the digest-bound blinding contract and run-manifest provenance.

5. 🟡 **Reviewer status/coverage is under-validated.** The loader accepts `UNREVIEWED`, `REJECTED`, and `AMBIGUOUS` rows as inputs, while the projection uses their grades as if they were accepted judgments. It also does not enforce complete expected query/window/arm coverage or reject an empty/partial envelope beyond requiring both token strings somewhere. This can turn incomplete or non-final review records into valid metrics.

6. 🟡 **Report publication is not bound to all required T08 inputs.** `render_gate_decision()` writes `result.judgments_digest` under `metrics_digest`, does not accept/validate an actual metrics artifact digest, and does not include or validate the run-manifest validity/status projection, policy/preflight digest/status, or repeat comparison identity. It only checks `gate_owner_id` when the optional argument is supplied; omitting it allows publication without proving equality to the configured/run-manifest owner. The erratum makes these inputs required and says the sole publisher must preserve their bindings.

7. 🟡 **Decision precedence and frozen thresholds are incomplete.** `decide_gate()` silently uses hard-coded threshold numerators when `thresholds` is omitted and accepts arbitrary caller thresholds without denominator/digest binding. Repeatability statuses other than `EQUAL`, `VALID`, or `NOT_RUN` are all projected to `INVALID_PROTOCOL`, with no explicit repeatability-failure state or precedence test. The required frozen per-run threshold digest and quality/resource versus repeatability distinction are not represented in the report inputs.

## Verdict

SPEC: **FAIL** — findings 1–3 are load-bearing deviations from the required T08 evaluation semantics; findings 4–7 are additional provenance/decision-contract gaps.

QUALITY: **FAIL** — the current tests cover only the happy path and a shallow token check; they do not exercise the required matching joins, fixed family cardinality, adjudication outcome, digest recomputation, coverage, or report input binding.

## Compact handoff

Status: NEEDS_WORK  
Candidate: `7c03ac7de5140c0abe560848bfcdaa7e3fb25808`  
Memo: `docs/agent-runs/run-20260912-issue12/lanes/t08-review.md`  
Changed paths reviewed: `src/gate0/evaluation.py`, `src/gate0/stages/evaluate.py`, `src/gate0/stages/report.py`, `tests/gate0/unit/test_metrics_decision.py`, golden judgment/metrics fixtures  
Verdict: SPEC_FAIL / QUALITY_FAIL  
Blockers: Hit@10 join semantics; fixed six-query family validation; validated adjudication result.
