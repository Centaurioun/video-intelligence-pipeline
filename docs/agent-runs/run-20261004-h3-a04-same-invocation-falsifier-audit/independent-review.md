# Independent review — same-invocation falsifier audit

## Review scope and independence note

This is a fresh second-pass review of `audit.md`, the proposed reproducer disposition, and the candidate source at `56e6b975840a067c9ee66e15086d24d1a660d78e` / tree `ec8b12370f72d1dce351860e612614304987fb50`. It was authored by the top-level task agent; no separate reviewer agent was dispatched. The active orchestration constraint disallows unrequested subagent delegation, so this artifact does not claim independent authorship. It independently re-walks the public call paths and checks whether the audit overstates its conclusion.

## Review findings

1. **Fixture validity — supported.** The A06 proposal's two-successful-public-N4A fixture is invalid for this candidate. `measure_and_handoff_n4a` validates context/S1/build lineage, the public builder consumes build handles before returning its app, and successful N4A marks context and S1 used. The existing replay test encodes the intended second-call refusal. The runtime test was not run in this environment, and the audit discloses that limitation.
2. **Same-invocation data model — accurately qualified.** Capability and application use distinct lifecycle tokens; there is no explicit shared invocation-ID field. `_bind_n4a_handoff` proves same exact context/generation and exact capability/primitive/application registration, not equality between invocation tokens. The audit does not misstate this as a directly checked invariant; it distinguishes missing explicit binding data from the lack of a valid public counterexample.
3. **Reachability — conclusion is scoped to ordinary public calls.** A second exact-context app is not producible by the public builder after the first build-context consumption. A fresh repository context cannot satisfy the exact-context check. Bypassing this would require the excluded private registry/lifecycle manipulation or a malformed/cross-context fixture. This supports `UNREACHABLE_BY_PUBLIC_API` for the requested falsifier, not a claim that Python private state is tamper-proof.
4. **Claim/handoff lifecycle — supported.** The capability registry retains a weakref to the exact bound handoff; the N4B claimant checks that the referent `is` the supplied handoff before consuming the capability. The audit correctly separates that identity check from an explicit invocation-ID check.
5. **Verification wording — acceptable with limitation.** The targeted pytest could not start due to missing pytest/runtime environment. The audit labels this `NOT_RUN`, reports no runtime pass, and relies on source evidence plus the existing test's stated assertion. This is enough for a reachability disposition but not a successful dynamic falsifier run.

## Review disposition

**No confirmed product defect.** Accept the classification `UNREACHABLE_BY_PUBLIC_API` for the specific proposed two-invocation counterexample. Do not create a repair Problem from this audit. Preserve the lack of explicit invocation-ID comparison as a documented design fact, without treating that alone as a reachable defect under the user's fixture constraints.

## Declined to judge

- Whether arbitrary Python code importing underscore-private helpers should be considered an attacker: outside this audit's expressly ordinary-public-call model.
- Whether future N4B code exposes a new public path that can supply multiple same-context registered applications: not present in this exact candidate's searched production tree.
