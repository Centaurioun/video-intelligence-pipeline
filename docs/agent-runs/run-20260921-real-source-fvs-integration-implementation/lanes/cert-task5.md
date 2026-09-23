# Task 5 REAL-plan certification

- run/lane: `run-20260921-real-source-fvs-integration-implementation/cert-task5`
- executor: `gpt-5.6-luna/medium`
- audited head: `ad24be577c280c2852ff1afac03c5bf194c733aa`
- scope: `src/vip_fvs/real_plan.py` and its Task 5 authority/persistence tests
- media/provider/model/network/dependency activity: `NO`

## Checks

The Task 5 bridge matches the approved construction map: it accepts only an
undecided sealed ReviewBundle plus an exact ACCEPT/ACCEPTED_FOR_PLAN/
BUILD_REAL_PLAN HumanDecision, checks bundle-record/dependency/source/revision/
evidence identities, rejects fabricated policy authority, and requires the
reviewed refinement ID for any accepted sub-interval. It constructs one typed
V1/order-0 half-open placement, a direct same-timebase source-PTS mapping, and
a REAL Gate-3 plan that remains structurally valid but export-ineligible.

Readback is closed-schema, versioned, canonical JSON with LF sealing and a
record digest. It recomputes mapping, placement, and plan digests, validates
placement-to-plan/mapping/decision/refinement/domain cross-links, and rebuilds
through the same binding-eligibility seam. Persistence uses exclusive
same-directory hard-link publication; same-digest saves are idempotent and a
different sealed plan cannot clobber the first writer. The construction seam
is lock-protected while the Gate-3 predicate compatibility assignment is in
effect.

Focused verification:

```text
pytest tests/vip_fvs/unit/test_real_plan.py \
  tests/vip_fvs/adversarial/test_real_plan_authority.py \
  tests/vip_fvs/unit/test_review_bundle.py \
  tests/vip_fvs/integration/test_review_bundle_persistence.py -q
37 passed

git diff --check
passed

same-artifact concurrent save probe (100 writers)
100 successful idempotent saves; canonical readback digest matched

different-artifact concurrent save probe (100 writers)
50 successful first-writer saves; 50 ValueError rejections; first sealed plan remained readable
```

## Verdict

`PASS` — no blocking findings for Task 5 at the audited head. The lane is
`COMPLETED_INACTIVE`; no source changes were made beyond this memo.
