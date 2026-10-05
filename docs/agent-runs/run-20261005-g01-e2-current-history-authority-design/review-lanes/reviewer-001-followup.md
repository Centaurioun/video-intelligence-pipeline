# Focused Follow-up Review — Reviewer 001

**Reviewed commit:** `b4865e4eb20a3f0ee61efff866baa25f7404df10`
**Review scope:** prior Important findings on target-writer fencing and governed target-head advancement only
**Disposition:** `APPROVE_WITH_CHANGES` — target-head advancement and recovery are now specified, but the out-of-controller writer alternative still does not fully fence the reservation interval.

## Finding

### 🟡 Important — first-mutation CAS alone does not exclude later target writes before reservation commit

The revision correctly requires approved-target writers to participate in the same serialization domain, with E2 blocked if this cannot be guaranteed. It adds an alternative: G02's first target mutation uses expected-head CAS from the reserved target commit. That CAS rejects a target already changed before the first update, but it does not prevent an out-of-controller writer from moving the target again after G02's first update and before the joint governed-record/reservation `COMMITTED` CAS. In that interleaving, the governed vector could commit G02's result as current while the actual target has already advanced independently.

**Required clarification:** retain shared serialization as the required option, or define the expected-head operation as a single atomic operation that also updates the governed target binding and commits/releases the reservation. A first target CAS that only moves the target ref is insufficient if external writers remain free during the rest of G02's reservation interval. If such atomic coupling is unavailable, require all target writers to participate and keep E2 blocked otherwise.

## Finding resolved

The second prior finding is addressed at the design level: `COMMITTED` must jointly advance the governed target head and bind the exact target identity, result, attempt receipt, consumed vector generation, and matrix digest. The revision also states crash/lost-response recovery by comparing immutable attempt receipt, actual target state, and governed record, completing only the same idempotent terminal CAS or entering `RECOVERY_REQUIRED`. This closes the previously unspecified stale-governed-head and ambiguous terminal-transition gap, subject to the unresolved external-writer interval above.

No other issues were evaluated in this focused follow-up. This remains design review, not owner approval or implementation authority.
