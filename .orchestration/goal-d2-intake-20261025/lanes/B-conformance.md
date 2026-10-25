# Lane B — PKT-D2-3 editor-query / human-gold loader conformance (D-2)

Worktree: `.worktrees/goal-d2-intake-20261025`
Branch/base HEAD: `goal/d2-intake-validator-20261025` @ `48d33345b15dc33712ca4fc7201745d9ec38ef5c` (pinned)
Lane write path: `tests/gate0/unit/test_editor_and_gold_loader_conformance_d1.py` (new, untracked)
Mode: characterization-first (test file only; no production edits, no commits)

## Test command (verified)

```
cd /Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/goal-d2-intake-20261025
PYTHONPATH=src:experiments:scripts \
  /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest \
  -p no:cacheprovider -q tests/gate0/unit/test_editor_and_gold_loader_conformance_d1.py
```

Result: `42 passed in 0.09s` (42 = 34 test functions + parametrized groups; 0 failed, 0 skipped).
All tests pass on first green run: the assertions describe behavior that already
exists (ENFORCED) or actual observed behavior of documented gaps.

## Gap verdicts

| # | Contract point | Verdict | Evidence in test |
|---|---|---|---|
| 1 | 23 / 25 evaluation positives rejected; 24 accepted | ENFORCED | `build_queries` total 24 (`"invalid query cardinality"`); `_authorized_query_cardinality` total detail |
| 1b | 5-per-family rejected, 6 accepted | ENFORCED (guard only) | per-family `POSITIVE n != 6` fires in `_authorized_query_cardinality` / `prepare`. `build_queries` alone only checks the 24 total, not the 6-per-family split |
| 2 | 7 / 9 absent rejected; 8 accepted | ENFORCED | guard `EVALUATION ABSENT n != 8`; 7/9 also break 40-total in `build_queries` |
| 2b | absent rows must be EVALUATION split | NOT_ENFORCED (GAP) | 8 ABSENT DEVELOPMENT rows + full contract eval set pass `load_editor_queries`, the guard, and `prepare_authorized_label_inputs` |
| 3 | 7 / 9 development rejected; 8 accepted | ENFORCED | guard `DEVELOPMENT n != 8`; 7/9 break 40-total in `build_queries` |
| 4a | duplicate `query_id` | ENFORCED | loader reason `AUTHORIZED_EDITOR_QUERIES_INVALID`, detail `duplicate query_id` |
| 4b | duplicate gold assertion key `(query_id, revision_id, reviewer_id, start, end)` | ENFORCED | loader reason `AUTHORIZED_HUMAN_GOLD_INVALID`, detail `duplicate gold event` |
| 4c | duplicate reviewer set per assertion (2 rows, same reviewer) | ENFORCED (builder) | `ValueError("exactly two distinct reviewers required per assertion")` from `build_gold_events`; loader defers join rules by design |
| 4d | gold identity is representation-invariant | NOT_ENFORCED (GAP) | same interval as `[0,1]` vs `{"numerator":0,"denominator":1}` is not a duplicate: loader key uses `tuple(start)` for sequences but `repr(start)` for mappings |
| 5 | unknown `evidence_class` / `review_status` / `time_domain` | ENFORCED | typed reasons `AUTHORIZED_HUMAN_GOLD_*_UNKNOWN`; `NOT_OBSERVED` is not an evidence class and is rejected |
| 5b | missing `uncertainty` | ENFORCED | loader `AUTHORIZED_HUMAN_GOLD_INVALID` detail `missing ['uncertainty']`; builder `GOLD_UNCERTAINTY_NOT_DECLARED` |
| 5c | float uncertainty component | ENFORCED | loader detail `components must be integers`; builder `GOLD_UNCERTAINTY_INVALID` |
| 5d | grade 3 | ENFORCED | loader detail `grade 3`; builder `ValueError("invalid grade")` |
| 5e | third reviewer per assertion | ENFORCED (builder) | loader accepts 3 rows; `build_gold_events` rejects |
| 5f | inconsistent adjudication on disagreement | ENFORCED (builder) | loader accepts fields; builder `ValueError("reviewer disagreement requires consistent adjudication")`; consistent adjudication accepted, `adjudication_ref` carried into payload |
| 6 | reviewer-label isolation | ENFORCED | top-level keys exactly `{queries, gold_events, ranker_inputs, gold_excluded_from_ranker}`; `gold_excluded_from_ranker is True`; `ranker_inputs == {"queries"}` and each row exactly `{query_id,text,query_version,query_version_digest}`; no grade/rationale/reviewer/family/presence/adjudication/evidence keys anywhere in the ranker payload |
| 7a | empty gold event set | ENFORCED | loader `AUTHORIZED_HUMAN_GOLD_INVALID` non-empty detail; builder `gold event set cannot be empty` |
| 7b | synthetic/absent-origin gold must not look authentic | NOT_OBSERVED (GAP) | `SYNTHETIC_FIXTURE` is an illegal `evidence_class`; a row that omits `evidence_class` is emitted as `VISUALLY_OBSERVED`; no provenance/authenticity field exists on the gold schema |
| 8a | duplicate editor query TEXT (distinct ids) | NOT_ENFORCED (GAP) | accepted by loader and prepare; both rows keep distinct `query_version_digest` (digest binds `query_id`), so duplication is invisible |
| 8b | AI-rewritten editor text / authorship | NOT_OBSERVED (GAP) | `EDITOR_QUERY_FIELDS` is exactly 5 fields; `editor_id`/`authored_by`/`ai_rewritten` are rejected as unknown fields; a caller-declared `query_version` like `"human-editor-authenticated-v1"` is accepted verbatim. Provenance-blind by construction |
| 9 | editor-as-reviewer leakage | NOT_OBSERVED (structural) + ENFORCED (observable part) | no editor identity exists anywhere to cross-check; reviewer ids are copied only from gold rows and each assertion must have exactly 2 distinct ids. A reviewer id literally equal to an editor `query_id` is accepted (no cross-role check) |
| 10a | gold coordinate/identity coherence in `build_gold_events` | NOT_ENFORCED (real defect) | grouping uses `tuple(event.get("start", ()))`; for the schema's canonical mapping rational that tuple is the keys `("numerator","denominator")`. Two different intervals for one query/revision reviewed one-person-each are merged into a false 2-reviewer assertion; conversely a valid package with two mapping-form 2-reviewer assertions is falsely rejected |
| 10b | interval/uncertainty coherence | NOT_ENFORCED (GAP) | inverted interval (start 9 -> end 1) with uncertainty 0..2 disjoint from it passes loader + builder; `_declared_uncertainty` only rationalizes endpoints |

## Findings needing Lead adjudication (no production code touched)

1. **`labels.build_gold_events` assertion identity is representation-dependent** (10a).
   Frozen `src/gate0/labels.py`: grouping key `tuple(event.get("start", ()))`.
   For canonical mapping rationals this yields `("numerator","denominator")`,
   conflating distinct intervals and falsely rejecting valid packages. This is an
   equality bug in a frozen module, not a desired invariant; report for decision
   (no change made, no test asserts a fix).
2. **Absent-presence is EVALUATION-only (2b)** — contract rule with no enforcement
   in frozen `build_queries` or the prep-time guard.
3. **No authenticity/provenance surface for gold or editor queries (7b, 8b, 9)** —
   structurally NOT_OBSERVED; only a contract/schema addition could ever address it.

## Notes

- Tests use only tmp_path synthetic metadata; deterministic (no clock/random/network/media).
- Private `execution._authorized_query_cardinality` is imported directly per the task packet.
- Fixture builders were copied in-lane from the D-1 seam test style; nothing is
  imported from that test module.
