# T03 review lane

repository_root=/private/tmp/issue12-t03-review
worktree_path=/private/tmp/issue12-t03-review
branch=agent/run-20260912-issue12/t03-review
base_sha=82cc9f4aca366ad1ca52e8ebbddfc5b0d8ae341c
head_sha=cbaeb786e5167f186d115527e2413d2c539c01c2
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260912-issue12/lanes/t03-review.md

## Scope and evidence

- Reviewed the complete `82cc9f4..cbaeb786` T03 diff: `src/gate0/split.py`,
  `src/gate0/labels.py`, `tests/gate0/unit/test_split_labels.py`,
  `tests/gate0/fixtures/golden/labels.json`, and the implementation memo.
- Authorities read: T03 card in
  `docs/plans/2026-09-12-gate0-implementation.md`, Sections 4 and 9.2 of
  `docs/implementation-spec-v1.1.md`, and the prior T01 contract findings.
- Observed command:
  `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_split_labels.py -q`
  → `5 passed`.
- The candidate memo reports the wider unit result `46 passed`, `git
  diff --check` clean, and the T03 verifier invocation as unsupported in the
  current verifier. Those claims were treated as evidence reported by the
  candidate, not as a substitute for the focused review.
- No network, provider, model, archive, or package-install activity was used.

## Findings

### Critical

None observed.

### Important

1. **Post-freeze relation crossings cannot be detected or invalidated.**
   `freeze_relation_split()` computes components from the input edge set and
   allocates them once, but there is no operation that accepts a frozen split
   plus a later relation inventory and rejects a newly discovered edge that
   crosses `DEVELOPMENT` and `EVALUATION`. `validate_split()` only checks row
   uniqueness, allocation enum, and the prefilled `leakage_status`; a caller
   can pass `VALID` rows without any edge/component consistency check. This
   misses the normative rule to invalidate and version a split after a
   post-freeze crossing rather than silently accepting it, and it leaves the
   required leakage oracle incomplete. **Suggested fix:** retain/consume the
   frozen component-to-allocation mapping and add a post-freeze validation
   function that recomputes each new relation's endpoints, returns an
   invalid result/version requirement on cross-allocation edges, and tests the
   unchanged frozen version.

2. **The reviewer cardinality check is global, not per assertion.**
   `build_gold_events()` accepts two different reviewers spread across
   unrelated events (for example, one assertion by `u1` and another by `u2`),
   even though no assertion has two independent reviews. It also permits an
   empty event set with `reviewer_count=2`. The implementation therefore does
   not enforce the two-reviewer/adjudication boundary for each gold assertion;
   its existing test only covers the trivial one-reviewer global case. **Suggested
   fix:** group by typed assertion key (query/revision/interval), require two
   distinct reviewers per group for evaluation gold, and explicitly represent
   or reject unresolved disagreement according to the label protocol.

3. **`ranking_inputs()` exposes the query label fields and provides no hard
   boundary.**
   It returns the complete query records, including `presence`, `family`, and
   `split`, while setting a string `labels_access: FORBIDDEN`. The sentinel does
   not prevent a ranking caller from reading those fields, and there is no
   runtime assertion that gold/label data is absent. The T03 card requires no
   ranking-readable labels; the test only checks that the key
   `gold_events` is absent. **Suggested fix:** project an opaque ranking query
   view containing only the fields ranking is allowed to consume (at minimum
   query ID and unchanged text, plus explicitly justified execution metadata),
   and add a negative test proving gold/presence/label payloads cannot enter
   the ranking input.

### Minor

1. `split.py` and `labels.py` import `canonical_bytes`/`digest_bytes` without
   using them. Remove the dead imports or use the single canonical digest
   helper consistently.

2. The reported RED evidence is collection failure due to the missing module,
   rather than a behavior-specific failing leakage/cardinality/blinding test.
   It demonstrates test-first ordering but is weaker evidence for the required
   protocol guards than a RED run that reaches the new assertions.

## Verdicts

- **SPEC: FAIL** — the candidate covers transitive components and the stated
  32+8 query cardinality, but misses post-freeze crossing invalidation and
  does not enforce the ranking-label boundary or per-assertion reviewer
  cardinality required by the T03 card/spec.
- **QUALITY: FAIL** — focused tests are green and deterministic, but the
  missing negative tests allow the important protocol gaps above to pass
  unnoticed.

## Compact handoff

STATUS: COMPLETE
RUN/LANE: run-20260912-issue12/t03-review
BRANCH: agent/run-20260912-issue12/t03-review
BASE_SHA: 82cc9f4aca366ad1ca52e8ebbddfc5b0d8ae341c
HEAD_SHA: cbaeb786e5167f186d115527e2413d2c539c01c2
MEMO: docs/agent-runs/run-20260912-issue12/lanes/t03-review.md
CHANGED_PATHS: docs/agent-runs/run-20260912-issue12/lanes/t03-review.md
VERDICT: SPEC FAIL and QUALITY FAIL; three Important protocol gaps require remediation.
BLOCKERS: post-freeze leakage invalidation; per-assertion two-reviewer enforcement; ranking label isolation
DETAILS_PERSISTED: YES
