# VIP07 P6 Task7 R146 Receipt

## Binding and candidate

- Goal/lane: `VIP07-SUCCESSOR-20261208-R146` / `VIP07-P6-TASK7-R146`
- Branch: `codex/vip07-p6-task7-r146-20261208`
- Exact base: `79ca322d1f8baf744412278815df79bd4d2e618f`
- Test implementation commit: `a9e8461d24f29878d1fd33d5f4117a0cc21de041`
- Test implementation tree: `260239efcc7f49ade13c772fb045865b57d7e0c6`
- Scope: the integration test path only. No runtime interfaces or production files changed.

## Composed caller coverage

The integration harness reuses the existing synthetic verified partition, annotation, and judgment fixture. Before evaluation, it independently retains the partition and annotation roots, ordered query/case population, component assignments, metric-input commitments, and per-arm result commitments. The caller checks the frozen roots and original result commitments before accepting paired or bootstrap reports.

Coverage demonstrates:

- independently frozen evidence authorities pass through query metrics, paired comparison, and component bootstrap;
- paired and bootstrap values are independently recomputed from the synthetic cases and deterministic seed, then both reports verify against their expected commitments;
- judgment/input mutation, post-commit judgment or partition mutation, a full legacy authority downgrade with a recalculated internal digest, and a replacement result with a recalculated digest are refused by the caller boundary;
- missing and reordered nominal query populations and forged component assignment are rejected;
- recalculating an embedded paired or bootstrap report digest after changing report data does not satisfy the caller's original report commitment.

## Verification

- Focused integration plus owning metrics suite: **96 passed**.
- `git diff --check`: passed.
- Changed-range high-confidence secret scan: no matches.
- `scripts/verify-workspace.sh`: **failed with two unrelated workspace/candidate-state checks**. It selected `canonical-main` mode and reported that this execution branch is not `main`; it also reported missing external reference sources for the reference-pack source/map integrity check. Its remaining reported checks passed, including its full tracked-file secret scan.
- No model/provider, archive, production, or Gate activity.

## Limits and handoff

All evidence is local synthetic control-flow evidence. It does not qualify P3, production operation, or a Gate. Production interfaces were not altered. Fresh independent review and controller acceptance remain pending; this worker receipt is not an acceptance disposition.
