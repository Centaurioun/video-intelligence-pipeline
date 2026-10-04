# Independent Read-Only Review

- Review lane: `H3-A06-AUDIT-REVIEW-01`
- Model/reasoning requested: GPT-6 Luna Medium
- Candidate reviewed: `484de9f0f5a57985fbe54bc88050eb0fd9d3a748` (tree `c6dbaff64dbb6d1e94032a109e2f3da069a31e5c`)
- Scope: audit completeness, test-oracle validity, path ownership, and suspected Task-6 same-invocation binding behavior
- Writes/tests: none

## Findings and disposition

1. **Fixture validity — addressed.** The first proposed reproducer used two public N4A calls with the same repository context. The successful flow consumes context and anchored-S1 handles (`macos_stage_b_evidence_boundary.py`, `_validate_n4a_lineage`/`measure_and_handoff_n4a`), so the second public call is not an independently valid fixture. The audit now requires a valid isolated private-helper setup that changes only the invocation association; if no compliant fixture exists, the hypothesis stays unproven.
2. **Same-invocation concern — remains suspected, not confirmed.** `_bind_n4a_handoff` appears to check exact capability/app registry entries, shared context/generation, and primitive identity, but no comparison between the distinct capability and app/capture invocation tokens is visible. This should route to prior owner H3-A04 / Task 6 only if a valid falsifier confirms it.
3. **Path ownership — addressed in the proposed map.** The first proposal assigned both Task9 slot/concurrency and Task10 named assertions to `test_evidence_seal.py`. The audit now gives Task9 concurrency/slot tests `test_evidence_boundary.py` plus `evidence_dag_fixtures.py`, and Task10 exclusive ownership of `test_evidence_seal.py` plus the interface manifest. If an actual slot oracle cannot fit its assigned paths, reconcile ownership before dispatch; do not overlap writers.
4. **Other audited claims — no additional blocker found.** Existing boundary copy/equality/dead/stale/unrelated/ref-identity and threaded race tests match their stated coverage. The weakref referent uses `is`; slot 5 is read only by the legacy branch; lifecycle mutation is serialized by `_REGISTRY_LOCK`. No tests were executed.

Review assessment: the prebuild audit is suitable to guide controller reconciliation, with the same-invocation issue explicitly unresolved and no A05 product defect confirmed.
