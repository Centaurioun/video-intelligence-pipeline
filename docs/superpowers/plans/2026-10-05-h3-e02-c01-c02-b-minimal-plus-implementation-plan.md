# H3 E02 / C01 / C02 B-Minimal+ Implementation Plan

> **For agentic workers:** this plan is an implementation handoff pending owner review. Do not begin until the owner has reviewed this plan and provided implementation authorization. Use `dispatching-parallel-agents` for independent READY lanes; do not use stock `subagent-driven-development` as the general executor.

**Goal:** Advance the E02-produced shared contracts through one verified E02 successor and one atomically adopted controller root, then requalify C01 followed by C02 under the new contracts.

**Architecture:** Use the approved B-Minimal+ Governed Invalidate-and-Advance design. Create one complete non-authoritative controller candidate tree, pin its changed contract sources to the exact E02 successor SHA, verify that entire root, then move one designated controller ref using a linear, expected-old compare-and-swap update. After cutover, create and verify fresh C01 and then C02 generations; reconcile C03/E03 only after their exact dependencies are settled.

**Tech Stack:** Git refs/trees/commits; JSON Frozen Core metadata, Atlas and registry; existing Python Atlas verifier, shared remaining-work contract helpers, launch preflight and pytest suites.

**Spec:** `docs/superpowers/specs/2026-10-05-h3-e02-c01-c02-b-minimal-plus-transition-design.md`; decision: `docs/decisions/2026-10-05-h3-e02-c01-c02-governed-invalidate-and-advance-decision.md`.

## Global Constraints

- Approved design HEAD: `1f91b53a982b6efa5d5941cb2abf3c8a5f036b9c`.
- Recovery branch/SHA/tree: `snapshot/pre-h3-e02-c01-c02-b-minimal-plus-20261005` / `7c598e82a3713290613456c9cbf411b0114ef96a` / `b486ea879e082391db511edefe479626567b9b1f`; immutable and never moved.
- No historical E02/C01/C02 candidate or Frozen Core may be relabeled as a successor or retroactively authorized.
- No generic transition ledger, historical-consumer compatibility waiver, contract split, retroactive authority, separate staged-registry subsystem, or zero-gap C01/C02 VERIFIED requirement.
- Changed registry source refs must pin to the exact E02 successor candidate SHA, never `@main`.
- Content atomicity means one Git commit/tree contains the coherent controller generation. Authority atomicity means only an expected-old ref update changes which generation is authoritative.
- Proposal branch push is not adoption. CAS failure is `STALE_NOT_ADOPTED`; retry requires fresh base reconciliation, preflight, and whole-root verification.
- Before cutover the old authoritative generation remains current on failure. After cutover only a forward corrective generation may recover; no destructive rollback.
- Post-completion-only documentation is excluded unless the approved spec directly names it. It cannot add dependencies, contract deltas, DAG nodes, or authority.
- Do not perform product implementation, Atlas/registry mutation, controller adoption, canonical-main integration, Gate promotion, model/provider/network activity, or destructive Git operations during this planning task.
- In-flight A07, C03 repair, B05, and G01 work is independent. Preserve its exact outcome; re-resolve the latest accepted controller before any shared transition writer starts.

## Review Focus

- A proposal commit/branch is mistaken for current authority — require the exact authoritative ref and successful old-SHA CAS result in the adoption receipt.
- A syntactically valid candidate tree is trusted without resolving `<candidate_sha>^{tree}` — verifier tests must reject mismatch and missing objects.
- A verifier from mutable `main` or the working tree supplies whole-root verification — bind path, Git blob OID, SHA256 of exact bytes, and root/controller SHA.
- C01 is omitted from invalidation or C02 remains VERIFIED — whole-root assertions pin all five cutover node states.
- C03/E03 become READY before dependency, repair, contract, and overlay reconciliation — assert both remain dirty through cutover and have no candidate.

---

## File / Artifact Map

Planning artifacts in `docs/agent-runs/run-20261005-h3-e02-c01-c02-b-minimal-plus-plan/` are the durable evidence surface. The implementation tasks below name the only future write domains. Actual implementation must use fresh run-specific paths if existing concurrent work has occupied these paths.

## Execution DAG

```text
P0a fresh transition-base + controller authority/CAS bootstrap
        -> P0b candidate tree + verifier provenance hardening
        -> P1 E02-vNext core
                                                                  -> P2 E02 successor candidate
                                                                  -> P3 exact E02 verification
                                                                  -> P4 one complete C* proposal tree
                                                                  -> P5 whole-root independent verification
                                                                  -> P6 authoritative-ref CAS adoption
                                                                  -> P7 C01-vNext authority/build/exact verification
                                                                  -> P8 C01 adoption
                                                                  -> P9 C02-vNext authority/build/exact verification
                                                                  -> P10 C02 adoption
                                                                  -> P11a C03 reconciliation ─┐
                                                                  -> P11b E03 reconciliation ─┴ (parallel after shared boundary is reconciled)
```

P0a captures and freezes one transition base before P0b begins. P0a's pointer/CAS contract and P0b's verifier hardening remain separate write domains, but their dependency is serial to bind both to the same base. P1 onward is serial through P10. P11a and P11b may run concurrently only after P10 and only with disjoint path ownership.

## Tasks

### P0a — Fresh transition base and narrow authority-pointer/CAS contract

**GOAL:** Select the current accepted transition base at execution time, then establish the single narrow authoritative Remaining-Work ref contract needed by the approved design.

**BASE:** Initially `7c598e82a3713290613456c9cbf411b0114ef96a` is the approved recovery controller base, tree `b486ea879e082391db511edefe479626567b9b1f`; re-resolve before execution. `5fe47047671d928614325f7a9fff954751a58f48` is earlier than 7c despite its branch title.

**DEPENDENCIES:** None.

**WRITE DOMAIN:** One authority protocol/receipt schema and, if needed, one bootstrap ref `refs/heads/controller/remaining-work/authoritative`. Do not edit Atlas/registry/core here.

**READ-ONLY INPUTS:** `AGENTS.md`; controller start/state; Atlas/registry; approved spec/decision; Main Agent Sync and Subagent Lane protocols; A06 adoption receipt; E02 reconciliation receipts; all in-flight task terminal receipts; current remote refs.

**IMPLEMENTATION STEPS:**

1. Fetch and inventory accepted controller candidates by evidence/disposition, not branch name or commit date alone. Record the selected base SHA/tree, parent lineage, node states, registry pins, and unresolved in-flight outcomes. This exact captured root is P0b's required base.
2. If any accepted relevant task has advanced since the design base, reconcile its exact candidate/verification/Problem evidence into a new transition base before shared writers begin. Never discard or rewrite its result.
3. Create the sole pointer `refs/heads/controller/remaining-work/authoritative`, initialized at the selected complete controller root only if absent. Bootstrap is create-if-absent: if two initializers race, exactly one ref creation succeeds and the other receives stale/already-exists without overwriting. Existing `controller/gate1/*` and `controller/gate2/*` refs are unrelated.
4. Define adoption as a single normal fast-forward Git ref update whose receive-pack old OID must equal the recorded expected-old SHA; the proposal commit must be based on that exact old root. Do not use force-push or a two-step read-then-unconditional-update. Verify repository/hosting permissions can reject stale updates before enabling cutover.
5. Record content SHA/tree, expected-old SHA, resulting pointer SHA, push/update result and actor in an append-only receipt. Any rejected/stale update is `STALE_NOT_ADOPTED`.

**TDD RED:** For the authority update behavior, prepare disposable bare-repository integration fixtures for (a) two proposals sharing one existing old SHA and (b) two concurrent first-time creates from an absent ref. Prove exactly one operation succeeds in each race and the loser is rejected stale/already-exists without moving the winning ref. These fixtures must not update repository authority.

**FOCUSED TESTS:** Authority contract/receipt tests and both disposable bare-Git ref update race tests (existing-ref CAS and absent-ref create-once); verifier/preflight regressions.

**REGRESSIONS:** Existing controller adoption receipts, branch naming and current Atlas state remain historical and are not rewritten as if a pointer existed earlier.

**CANDIDATE FREEZE:** Freeze the pointer contract/bootstrap candidate SHA and exact base. No Atlas cutover fields in this task.

**CODE REVIEW:** Independent read-only review of old-SHA enforcement, stale failure semantics, no force update, and first-pointer initialization.

**EXACT VERIFICATION:** Show ref absent-before/create-once or exact existing old SHA; demonstrate rejection for both stale competing update and competing absent-ref initialization in fixtures; prove selected controller tree matches captured base.

**TERMINAL RECEIPT:** `TASK=P0a`, `STATUS`, selected `BASE_SHA/TREE`, pointer ref, expected-old semantics, accepted outcome reconciliation refs, tests, review, `STALE_NOT_ADOPTED` behavior, `PROBLEMS`.

**UNLOCKS:** P1 after pointer/CAS bootstrap and current base are proven.

**STOP CONDITIONS:** No unique latest accepted root can be established; remote cannot perform the required exact-old update without force or a second mutable authority; in-flight accepted results cannot be reconciled; any purported current ref disagrees with candidate/root evidence. Stop as `B_MINIMAL_PLUS_PLAN_BLOCKED_ON_CONTROLLER_AUTHORITY` if a further owner architecture choice is needed.

### P0b — Candidate-tree and verifier-provenance hardening

**GOAL:** Make generic Atlas verification resolve candidate SHA to its exact declared tree and bind the verifier bytes/root used for validation.

**BASE:** Exact fresh accepted transition base captured by P0a; code baseline `1f91b53a982b6efa5d5941cb2abf3c8a5f036b9c` only for initial planning reference.

**DEPENDENCIES:** P0a exact base capture and pointer contract findings. This is serial to bind the tooling candidate to the same base; path ownership remains disjoint.

**WRITE DOMAIN:** `scripts/remaining_work_contracts.py` canonical helper; `scripts/verify-remaining-work-atlas.py` call site; `tests/scripts/test_remaining_work_contracts.py`; `tests/scripts/test_verify_remaining_work_atlas.py`; verification receipt schema/path only if required for provenance fields.

**READ-ONLY INPUTS:** Atlas schema, candidate-generation validator, ledger-specific Git object checks, launch preflight, existing verification receipts, P0a protocol.

**IMPLEMENTATION STEPS:** Add a single shared helper that resolves candidate commit and `git rev-parse <candidate_sha>^{tree}`, compares to metadata, and returns a typed failure for missing commit/tree mismatch. Call from Atlas verification for each candidate-bearing node. Keep ledger-specific checks but route their common primitive through the helper where practical. At verification, derive `verifier_path`, `verifier_blob_oid`, `verifier_sha256` of exact bytes, and `verifier_root_sha` from the exact root/controller tree, not `main` or mutable checkout.

**TDD RED:** Test valid-looking nonexistent SHA, real commit with false tree, correct SHA/tree, missing Git object, and modified verifier bytes/root pin.

**FOCUSED TESTS:** `python3 -m pytest -q tests/scripts/test_remaining_work_contracts.py tests/scripts/test_verify_remaining_work_atlas.py`.

**REGRESSIONS:** `python3 -m pytest -q tests/scripts/test_preflight_remaining_work_launch.py tests/scripts/test_render_remaining_work_launch_pack.py`; run the repository's Atlas/tooling verifier on a known accepted controller root.

**CANDIDATE FREEZE:** Freeze a tooling candidate rooted at P0a's base and record exact helper/verifier blob and digest.

**CODE REVIEW:** Independent feature review of missing-object and mixed-root cases.

**EXACT VERIFICATION:** Run all focused/regression commands against the exact frozen commit and verify emitted provenance values by independently resolving Git blob/tree and SHA256.

**TERMINAL RECEIPT:** `TASK=P0b`, base/head/tree, changed paths, candidate-tree cases, verifier provenance quadruple, tests/review, Problems.

**UNLOCKS:** P1 after P0a and P0b both pass.

**STOP CONDITIONS:** Cannot derive verifier bytes from exact candidate root; one verifier path is loaded from another root; generic tree check breaks legitimate historical/special candidate semantics; unbounded shared interface expansion.

### P1 — E02-vNext Frozen Core authority

**GOAL:** Create forward-only `h3-e02-core-v1.0.2` authorizing the exact shared service output and tests.

**BASE:** P0a resolved transition base + P0b tooling candidate.

**DEPENDENCIES:** P0a, P0b.

**WRITE DOMAIN:** `.orchestration/remaining-work/prompts/H3-E02/v1.0.2/core.md`, `core.json`, prompt index entry, and a version-specific authority receipt.

**READ-ONLY INPUTS:** Existing E02 v1.0.1 core/metadata/schema/validator; blocked candidate `68e43c3c4e833f3ec4b8cf40a5445c3bdef61b6e`; exact five-path diff; E02 candidate-focused evidence; source/tests listed below; E01 exact timebase authority.

**IMPLEMENTATION STEPS:** Preserve v1.0.1 byte-for-byte. Bind consumed `vip_fvs_real_source_service=f90ec1430a83e125f42e88d8a76e7c9d4910fb0f`. Add only demonstrated scope paths: `src/vip_fvs/real_source_service.py`, `tests/vip_fvs/unit/test_real_source_temporal_authority.py`, `tests/vip_fvs/integration/test_real_source_prepare.py` in addition to the existing editorial/review/human decision paths and their relevant tests. State intended output behavior: independently revalidate authoritative Gate-3 refinement binding and require measured timebase numerator exactly one before publication. Preserve prior E01 constraints.

**TDD RED:** No product behavior change is authorized in this authority task. Validate metadata/schema rejection for missing consumed fingerprint, omitted service write path, and unsupported version.

**FOCUSED TESTS:** Frozen Core authority/schema validator tests and hash/index consistency check.

**REGRESSIONS:** Atlas and launch preflight verification against P0 transition base.

**CANDIDATE FREEZE:** Freeze core bytes, `core.json` metadata, version/hash and prompt-index reference.

**CODE REVIEW:** Independent scope review: each path needed, no convenience widening, old version immutable.

**EXACT VERIFICATION:** Validator consumes the exact metadata/core bytes and confirms v1.0.2, old fingerprint input, intended outputs, write-domain coverage, unchanged v1.0.1 hash.

**TERMINAL RECEIPT:** Base/head, core version/hash, consumed/produced contracts, exact write paths, validator result, review, Problems.

**UNLOCKS:** P2.

**STOP CONDITIONS:** Existing schema cannot express producer authority without retroactive edit; product intent differs from the approved five-path behavior; required path cannot be justified by inspected code/tests.

### P2 — Build genuinely new E02 successor candidate

**GOAL:** Produce a new candidate generation authorized by P1 without relabeling `68e43c3…` or creating an empty commit.

**BASE:** P1 frozen core candidate and fresh launch-time reconciled dependencies.

**DEPENDENCIES:** P1.

**WRITE DOMAIN:** Only E02-v1.0.2 paths: the 5-path historical product delta (service, human decision, two unit tests, integration prepare test) if still valid; existing review/editorial paths only if current evidence requires them; `.orchestration/remaining-work/runs/H3-E02/` new generation/receipt. No controller Atlas/registry mutation.

**READ-ONLY INPUTS:** P1 core; historical candidate diff/tree; current E01 and E02 contracts; current C03 ownership; existing E02 candidate evidence.

**IMPLEMENTATION STEPS:** Start at fresh base. Reuse verified product bytes from the blocked candidate only after rechecking current source and dependencies. Add substantive successor-specific run/evidence material and any actual code repair required by RED tests; create a real commit with P1 authority and new exact verification evidence. Do not create a meaningless empty commit or copy a historical SHA into a new generation label.

**TDD RED:** Reproduce preimplementation failures only for any behavior found missing on the fresh base; environmental failures are not behavioral RED. For reused code, demonstrate tests exercise the named behavior.

**FOCUSED TESTS:** `tests/vip_fvs/unit/test_real_source_temporal_authority.py`; `tests/vip_fvs/integration/test_real_source_prepare.py`; plus E02 tests `tests/vip_fvs/unit/test_human_decision.py`, `tests/vip_fvs/unit/test_review_bundle.py`, `tests/vip_fvs/integration/test_editorial_resume.py`.

**REGRESSIONS:** Exact P1 metadata validator, E01 constraints/timebase tests, existing E02 focused suite.

**CANDIDATE FREEZE:** Record new candidate SHA/tree/core version/consumed fingerprints and changed path list; no later edits to frozen candidate.

**CODE REVIEW:** Queue H3 feature-level code review on VERIFY frontier before convergence.

**EXACT VERIFICATION:** Verify tests and `candidate_sha^{tree} == candidate_generation.tree`; all receipts name exact SHA; changed contract blob OIDs match actual candidate tree.

**TERMINAL RECEIPT:** Candidate SHA/tree, base, diff, tests, contract outputs, review state, verifier provenance, Problems, durability pointer.

**UNLOCKS:** P3.

**STOP CONDITIONS:** Required behavior not covered; C03 has an active writer on shared service path; changed output outside P1 authority; reused product bytes fail tests; candidate identity accidentally equals historical candidate.

### P3 — Exact E02 successor verification

**GOAL:** Independently verify the new exact E02 candidate and establish controller-level VERIFIED eligibility.

**BASE:** P2 frozen candidate SHA/tree.

**DEPENDENCIES:** P2.

**WRITE DOMAIN:** Unique E02 verification/review receipts only.

**READ-ONLY INPUTS:** Frozen candidate; P1 core; exact consumed-contract pins; independent verifier from P0b.

**IMPLEMENTATION STEPS:** Run E02 exact-candidate tests and verifier in isolated read-only workspace at exactly candidate SHA; validate its tree and all declared output blobs; check authority/provenance and no prohibited activity.

**TDD RED:** None; verification only.

**FOCUSED TESTS:** Same focused tests as P2, executed on exact candidate SHA.

**REGRESSIONS:** Atlas candidate/tree verifier; authority core validator; no changed path outside write domain.

**CANDIDATE FREEZE:** Candidate remains immutable; receipt binds exact SHA and tree.

**CODE REVIEW:** Complete independent feature review with no unresolved critical/important findings.

**EXACT VERIFICATION:** Record verifier path/blob OID/SHA256/root SHA, candidate SHA/tree, test command/output digest, contract fingerprints, review result.

**TERMINAL RECEIPT:** `STATUS=VERIFIED` or fail-closed Problem with exact failure evidence.

**UNLOCKS:** P4 only on VERIFIED.

**STOP CONDITIONS:** Candidate SHA/tree mismatch, candidate moved, tests/review fail, verifier root mismatch, incomplete E02 producer evidence.

### P4 — Construct one complete non-authoritative controller candidate C*

**GOAL:** Create one internally coherent future controller Git tree containing all approved registry and Atlas transitions.

**BASE:** P0a exact current authority pointer SHA/tree; P3 exact VERIFIED E02 successor SHA; P0b frozen tooling candidate SHA/tree.

**DEPENDENCIES:** P3; re-resolve transition base and all accepted in-flight outcomes immediately before write.

**WRITE DOMAIN:** Exclusive single writer across `.orchestration/remaining-work/atlas/contract-registry.json`, `atlas/atlas.json`, `.orchestration/remaining-work/prompts/index.json`, `.orchestration/remaining-work/prompts/H3-E02/overlay-b-minimal-plus-cutover-20261005.json`, `.orchestration/remaining-work/runs/H3-E02/reconciliation/b-minimal-plus-cutover-20261005.json`, `.orchestration/remaining-work/runs/H3-E02/problems/H3-E02-BOOTSTRAP-001-b-minimal-plus-closure-20261005.json`, and integration of the exact P0b verified tooling commit into C*. P3 writes `.orchestration/remaining-work/runs/H3-E02/verification/b-minimal-plus-successor-20261005/receipt.json`. Change controller-state only if P0a contract requires it. No product files.

**READ-ONLY INPUTS:** Exact E02 candidate tree; P0a pointer/protocol; P0b verifier; current controller root; accepted A07/C03/B05/G01 and other intervening outcome receipts.

**IMPLEMENTATION STEPS:** Start from P0a's fresh base, incorporate the exact P0b verified tooling commit (cherry-pick/rebase only with unchanged verified content; otherwise re-run P0b checks on the resulting root), and include those verifier files in C* before freeze. Advance exactly these entries and pin every source to E02 candidate SHA: `vip_fvs_real_source_service` `f90ec1430a83e125f42e88d8a76e7c9d4910fb0f` → `0649d75ef004bf164407d3e69b4b3fe0334f118d`; `vip_fvs_review_bundle` `7224d355e885f7bcedaf82b095e9b3c51f44657d` → `0e0f802385e8393caf63c92e9b4629cefb2bc258`; `vip_fvs_human_decision` `91a442e74b8109aaa195a422c7b7e1d46039f5c7` → `ecc7c76ff8153f75c85e7e328a4bd22c38fea18d`. Set E02 VERIFIED with P3 candidate; C01, C02, C03, E03 `DIRTY_BY_CONTRACT_DELTA`, each candidate_generation null. Preserve E03 Problem IDs and all unrelated outcomes. Generate one tree/commit only after complete.

**TDD RED:** No product behavior change; negative fixtures assert any old fingerprint/current VERIFIED consumer or `@main` source pin fails whole-root verification.

**FOCUSED TESTS:** Registry/Atlas schema and consistency validators; negative mixed-root and incorrect-pin fixtures.

**REGRESSIONS:** Full Atlas + launch pack + preflight verification on exact proposal root.

**CANDIDATE FREEZE:** Freeze one proposal SHA/tree with no authority pointer update.

**CODE REVIEW:** Independent review of path set, exact registry and five node states, in-flight reconciliation, one-tree consistency.

**EXACT VERIFICATION:** Whole-root verifier opens Atlas, registry, core/index, P0b verifier code and receipts from the same C* root; provenance path/blob OID/SHA256/root SHA are recomputed from C* itself. Assert all three source commits equal E02 SHA and all blob IDs equal approved outputs; candidate tree matches commit.

**TERMINAL RECEIPT:** C* candidate SHA/tree, base SHA, changed paths, pins, states, in-flight outcomes, verifier provenance, preflight/review results, Problems.

**UNLOCKS:** P5.

**STOP CONDITIONS:** Any in-flight result missing or overwritten; source points to `@main`; mixed controller roots; wrong fingerprint/blob; C01 omitted or C02 remains VERIFIED; C03/E03 become READY; E02 exact verification absent.

### P5 — Whole-root independent verification

**GOAL:** Independently prove the entire C* proposal is coherent and eligible for authority CAS.

**BASE:** Frozen P4 proposal SHA/tree.

**DEPENDENCIES:** P4.

**WRITE DOMAIN:** Unique read-only verification receipt only.

**READ-ONLY INPUTS:** Exact C* commit/tree; P0b verifier bytes pinned by blob OID/SHA256/root SHA; approved spec.

**IMPLEMENTATION STEPS:** Use detached/read-only checkout at exact proposal SHA; resolve candidate tree and verifier from same root; run full Atlas/registry consistency and controller preflight; attack old pins, invalid C01/C02 states, missing dependencies, and mixed-root files.

**TDD RED:** None; verifier adversarial fixtures should fail closed.

**FOCUSED TESTS:** Whole-root verification/preflight commands and named mutation fixtures in disposable roots.

**REGRESSIONS:** Exact E02 candidate verification receipt and all relevant Atlas verification tests.

**CANDIDATE FREEZE:** C* unchanged throughout.

**CODE REVIEW:** Independent read-only review of P4 proposal diff and receipts.

**EXACT VERIFICATION:** All checks PASS on exact SHA; record root/tree/verifier pins and output digest.

**TERMINAL RECEIPT:** `PASS` or `FAIL`, exact C* SHA/tree, verifier identity, tests, Problems.

**UNLOCKS:** P6 only on PASS.

**STOP CONDITIONS:** Any data came from another tree; root SHA/tree changed; any assertion is only syntactic; receipt does not bind verifier.

### P6 — Adopt C* by authoritative-ref CAS

**GOAL:** Move authority once from exact expected-old controller SHA to the fully verified C* commit.

**BASE:** P0a authoritative ref SHA; P4 C* SHA/tree; P5 PASS.

**DEPENDENCIES:** P5.

**WRITE DOMAIN:** Only `refs/heads/controller/remaining-work/authoritative` plus append-only adoption receipt.

**READ-ONLY INPUTS:** P0a CAS contract; exact ref read; P5 receipt; expected-old SHA.

**IMPLEMENTATION STEPS:** Re-fetch and read pointer. If pointer differs from P0a expected-old SHA, return `STALE_NOT_ADOPTED` without updating; reconcile, rebuild/re-preflight/reverify. Otherwise issue one normal non-force fast-forward update to the exact C* commit and read back the ref. Proposal push alone is not adoption.

**TDD RED:** Use disposable bare remote race test from P0a; do not race against real authority.

**FOCUSED TESTS:** Ref contract test only; no product tests.

**REGRESSIONS:** Re-read candidate and verifier hashes after successful pointer readback.

**CANDIDATE FREEZE:** No C* changes after P5; any change requires new verification.

**CODE REVIEW:** Review CAS receipt and exact old/new relation.

**EXACT VERIFICATION:** Remote pointer equals C* SHA; commit parent/base and successful server update evidence recorded; immutable recovery ref still equals original SHA/tree.

**TERMINAL RECEIPT:** Expected old, actual old read, new SHA/tree, CAS outcome, pointer readback, recovery ref identity.

**UNLOCKS:** P7 only if pointer readback equals C*.

**STOP CONDITIONS:** Any old-SHA mismatch, ambiguous push result, force required, pointer updated to unexpected SHA, recovery ref changed. Never rollback destructively.

### P7 — C01-vNext authority, candidate and exact verification

**GOAL:** Create a new C01 Frozen Core/candidate generation consuming service blob `0649d75e…` and requalify it on the exact candidate.

**BASE:** Adopted C* pointer SHA.

**DEPENDENCIES:** P6.

**WRITE DOMAIN:** C01 versioned core/metadata/index/overlay and C01 product/test/run paths already owned by its core; no C02 or C03 paths. Add `src/vip_fvs/real_source_service.py` only if evidence proves a product change and C03 ownership is explicitly resolved.

**READ-ONLY INPUTS:** Historical C01 candidate `c52b1b8089b2f903cab08ceb673913bab736d5d0`/tree `fe0e97ca12ad5855b595affd177afb2c8aa9b40e`; exact core and diff; new registry/service SHA; current accepted C03 ownership.

**IMPLEMENTATION STEPS:** Current C01 metadata/index/Atlas pin `h3-c01-core-v1.0.0`; create `h3-c01-core-v1.0.1`, preserving v1.0.0 bytes. Bind `vip_fvs_real_source_service=0649d75ef004bf164407d3e69b4b3fe0334f118d` and adopted E02 dependency. Inspect actual behavior for incompatibility; perform only required product changes. A requalification-only generation is valid if tests support it, but must have new authority/evidence and candidate identity (no historical relabel/empty commit).

**TDD RED:** For any evidenced behavior regression, add exact failing C01 case before change; otherwise no invented product change.

**FOCUSED TESTS:** Existing C01 core tests: `tests/vip_fvs/unit/test_source_adapter.py`, `tests/vip_fvs/unit/test_real_source_service.py`; add only directly implicated test.

**REGRESSIONS:** Candidate tree, current consumed contracts, C01 core validator, C* registry consistency.

**CANDIDATE FREEZE:** New SHA/tree/core/fingerprint/dependency set.

**CODE REVIEW:** C01 feature review before adoption.

**EXACT VERIFICATION:** Verify exact C01 SHA/tree and tests with pinned verifier; confirm consumed service OID exact.

**TERMINAL RECEIPT:** New C01 SHA/tree, core/version, consumed fingerprints, test/review/verifier evidence.

**UNLOCKS:** P8.

**STOP CONDITIONS:** Product incompatibility unresolved, shared service path still owned by C03 writer, old candidate reused, stale C* dependency, exact test/evidence mismatch.

### P8 — Adopt C01 successor

**GOAL:** Publish C01 VERIFIED successor state through a complete controller root and CAS.

**BASE:** Current authoritative pointer after P6.

**DEPENDENCIES:** P7.

**WRITE DOMAIN:** One controller proposal tree/commit containing only C01 state/evidence/index/overlay changes and any required progress summary, plus pointer CAS receipt.

**READ-ONLY INPUTS:** P7 exact verified candidate; current authoritative root; other accepted outcomes.

**IMPLEMENTATION STEPS:** Reconcile latest root; assert E02 VERIFIED and C02/C03/E03 remain dirty; construct one proposal; whole-root verify; CAS expected-old pointer update.

**TDD RED:** Not applicable.

**FOCUSED TESTS:** Atlas/controller consistency tests.

**REGRESSIONS:** Whole-root verifier and P7 exact candidate evidence.

**CANDIDATE FREEZE:** Freeze one C01 adoption proposal.

**CODE REVIEW:** Independent diff and state review.

**EXACT VERIFICATION:** Pinned verifier PASS, correct expected-old/new pointer, recovery anchor unchanged.

**TERMINAL RECEIPT:** old/new pointer SHAs, C01 candidate, all node-state deltas, CAS result.

**UNLOCKS:** P9.

**STOP CONDITIONS:** CAS stale, C01 candidate/evidence changed, unrelated in-flight outcome missing, any dirty node incorrectly promoted.

### P9 — C02-vNext authority, candidate and exact verification

**GOAL:** Create a fresh C02 successor consuming service blob `0649d75e…` and exact VERIFIED C01-vNext dependency.

**BASE:** Adopted C01 controller root after P8.

**DEPENDENCIES:** P8; C01-vNext must be VERIFIED and adopted.

**WRITE DOMAIN:** C02 versioned core/metadata/index/overlay and its existing product/test/run paths. Do not write `src/vip_fvs/real_source_service.py` while C03 owns it; ownership must first be narrowed/resolved or scope remains out.

**READ-ONLY INPUTS:** Historical C02 candidate `44a7d4d931d5219efc781f8da54fab850ba8bcc1`/tree `5206b1f5c326596a02ec2295202db374f8d42ce5`; C02 v1.0.2 core; new service blob; adopted C01 SHA/tree; C03 Task 3/4 receipts and active writer state.

**IMPLEMENTATION STEPS:** Create next version `h3-c02-core-v1.0.3`; consume service blob `0649d75ef004bf164407d3e69b4b3fe0334f118d`; hard-depend on exact VERIFIED C01-vNext. Determine product delta from fresh tests. If no incompatibility is found, create a genuine new generation through new authority/evidence plus exact requalification, not empty commit or candidate relabel. If service path changes are required, first reconcile and narrow C03 task writer ownership.

**TDD RED:** Only for evidenced incompatibility, against exact new baseline.

**FOCUSED TESTS:** `tests/vip_fvs/integration/test_multi_source_indexing.py`, `experiments/persistent_local_index/tests/test_indexer.py`, and any directly implicated real-source service tests.

**REGRESSIONS:** Exact E02/C01 dependencies, C02 core validator, candidate-tree helper, launch preflight.

**CANDIDATE FREEZE:** New C02 SHA/tree/core, exact E02/C01 dependency heads, consumed fingerprints.

**CODE REVIEW:** C02 feature review prior to adoption.

**EXACT VERIFICATION:** Exact tests, candidate tree equality, C01 dependency ancestry, service fingerprint, verifier quadruple.

**TERMINAL RECEIPT:** Candidate, tree, dependencies, tests, code review, exact verification, Problems.

**UNLOCKS:** P10.

**STOP CONDITIONS:** C01 not VERIFIED; C03 writer conflict; stale service fingerprint; tests fail; identity reused; output exceeds core.

### P10 — Adopt C02 successor

**GOAL:** Adopt one complete controller root that records the exact VERIFIED C02 successor.

**BASE:** Current authoritative pointer following P8.

**DEPENDENCIES:** P9.

**WRITE DOMAIN:** One controller proposal generation/state/evidence/overlay and pointer CAS receipt.

**READ-ONLY INPUTS:** P9 exact verified candidate; latest accepted controller pointer/root; unrelated outcomes.

**IMPLEMENTATION STEPS:** Reconcile latest root; preserve E02 and C01 VERIFIED; keep C03/E03 dirty pending separate reconciliation; whole-root verify; CAS old-to-new once.

**TDD RED:** Not applicable.

**FOCUSED TESTS:** Whole Atlas/controller state and dependency consistency tests.

**REGRESSIONS:** Exact P9 verifier evidence and P0b tool regressions.

**CANDIDATE FREEZE:** One frozen C02 adoption tree.

**CODE REVIEW:** Independent controller diff review.

**EXACT VERIFICATION:** Candidate/root tree and exact dependencies; pointer readback; recovery ref immutable.

**TERMINAL RECEIPT:** old/new pointer, C02 candidate, whole-root verification/provenance, node states.

**UNLOCKS:** P11a/P11b only after fresh reconciliation confirms separate write ownership.

**STOP CONDITIONS:** Stale pointer, changed dependency, failed verification, C03/E03 accidentally READY, recovery anchor moved.

### P11a — C03 reconciliation (later, not READY in this plan)

**GOAL:** Reconcile C03 only after adopted, VERIFIED C02-vNext; preserve and incorporate accepted Task 3/Task 4 evidence without rewriting it.

**BASE:** P10 adopted root plus fresh C03 accepted task heads.

**DEPENDENCIES:** P10.

**WRITE DOMAIN:** C03 core/overlay/Problem/reconciliation and distinct run receipts. Before Task 5 continuation, narrow packet-level ownership so `src/vip_fvs/real_source_service.py` is not owned concurrently unless a specific task requires it.

**READ-ONLY INPUTS:** C03 Atlas/core/current repair plans; Task3/Task4 candidate, review and verification receipts; C02-vNext; new service fingerprint.

**IMPLEMENTATION STEPS:** Reconcile dependency move from historical C02 to exact C02-vNext; preserve accepted Task3/4 results append-only; read current repair state; resolve/narrow overlapping service writer; refresh overlay and preflight; only then decide task readiness.

**TDD RED:** Owned by later authorized C03 behavior task only.

**FOCUSED TESTS:** C03 Task5 tests from its current approved plan after fresh base/dependency resolution.

**REGRESSIONS:** Existing Task3/4 exact verification receipts and C03 Atlas schema.

**CANDIDATE FREEZE:** This reconciliation does not create a C03 product candidate unless separately authorized and explicitly READY.

**CODE REVIEW:** Review reconciliation and exclusive ownership map.

**EXACT VERIFICATION:** Current C02 ancestry/fingerprint, Task3/4 receipt identity, Problem status, overlay preflight.

**TERMINAL RECEIPT:** C03 remains dirty or explicitly reconciled state with candidate null unless independent later authority permits build.

**UNLOCKS:** C03 continuation only when its fresh packet is READY.

**STOP CONDITIONS:** C02 not adopted/verified; Task3/4 outcome unclear; competing writer; missing exact receipt.

### P11b — E03 reconciliation (later, not READY in this plan)

**GOAL:** Reconcile E03 only after exact E01 and adopted VERIFIED E02 successor evidence exists.

**BASE:** P10 adopted root plus exact E01 current evidence.

**DEPENDENCIES:** P10 and exact E01 successor verification.

**WRITE DOMAIN:** E03 versioned core/metadata/overlay/preflight/problem/reconciliation and E03-specific receipts only.

**READ-ONLY INPUTS:** E03 current core/Atlas; E01 reconciliation for `H3-E01-CD-001`; E02 successor exact SHA; new ReviewBundle and HumanDecision fingerprints; current registry.

**IMPLEMENTATION STEPS:** Reconcile E02 dependency and both changed consumed contract fingerprints; preserve the existing E03 Problem lineage and E01 resolution evidence; create a fresh reconciliation overlay/preflight against current base that explicitly keeps E03 DIRTY_BY_CONTRACT_DELTA and candidate_generation null. Do not mark READY until all remaining consumed contracts and dependencies match.

**TDD RED:** Belongs to later E03 implementation if behavior changes are needed.

**FOCUSED TESTS:** E03 authority/overlay/preflight validation and exact dependency binding.

**REGRESSIONS:** E01/E02 exact candidate receipts; whole controller verifier.

**CANDIDATE FREEZE:** No E03 product candidate is created by reconciliation alone.

**CODE REVIEW:** Independent reconciliation review.

**EXACT VERIFICATION:** E02 successor fingerprints and E01 dependency provenance resolve from exact adopted roots; Problem state remains accurate.

**TERMINAL RECEIPT:** E03 remains dirty with candidate null; record dependencies, fingerprints, non-READY overlay/preflight, and open Problem IDs.

**UNLOCKS:** E03 implementation only if later packet is explicitly READY.

**STOP CONDITIONS:** E01/E02 evidence absent/stale; registry fingerprint mismatch; unresolved Problem or other contract delta; proposal attempts premature READY.

## Failure / Recovery Matrix

| Failure point | Required disposition | Recovery |
|---|---|---|
| Before P6 cutover | old authority remains current; C* is proposal only | preserve proposal/evidence; retry only after fresh base reconciliation and full verification |
| P0a CAS/bootstrap cannot enforce exact expected-old | `B_MINIMAL_PLUS_PLAN_BLOCKED_ON_CONTROLLER_AUTHORITY` | stop; request owner architecture decision; do not substitute force lease/two-step update |
| P4/P5 mixed root, bad pin, wrong state, missing verifier | reject proposal | repair a new proposal generation; verify whole root again |
| Pointer changed before P6 | `STALE_NOT_ADOPTED` | reconcile intervening accepted outcomes; regenerate, preflight and reverify C* from new base |
| P6 response ambiguous | no presumed adoption | read pointer; if exact new SHA, reconcile receipt; otherwise remain old/unknown and stop shared writes pending resolution |
| After P6 any defect | current adopted root remains history | create a forward corrective controller generation with its own verification and CAS; never reset or move snapshot |
| C01/C02 generation fails | node remains dirty/blocked with Problem | bounded systematic debugging; preserve current authority; do not promote stale consumer |
| C03/E03 readiness unclear | keep dirty and candidate null | wait for exact dependency/Problem/ownership reconciliation |

## Parallelization / Exclusive Writers

- P0a captures the exact base and defines the pointer/CAS contract; P0b follows against that same base. Their code/path write domains remain disjoint.
- P1→P10 are serialized because core authority, candidate identity, controller generation and CAS each depend on the prior exact result.
- P11a and P11b may run in parallel only after P10 and E01 dependency resolution; C03 and E03 must own disjoint paths/receipts.
- One controller-root writer at a time for Atlas, registry, controller state, current prompt index and pointer adoption. No child edits overlapping controller root paths.
- C02 must not write the service file while C03 owns it. C03 task-level ownership is narrower than the broad historical Atlas domain for current Task3/4; resolve via current accepted packet before Task5.
- All writer lanes use isolated branches/worktrees at exact base SHA. Read-only verifier/reviewer lanes bind exact frozen commit SHA.

## Plan Self-Review

- All approved design steps 1–11 are represented by P1–P11.
- The 68e43c3… candidate remains historical evidence and is not relabeled.
- C01 and C02 both invalidate at cutover; C02 follows C01 successor adoption.
- Registry sources pin all three blobs to one exact E02 successor commit.
- Candidate tree and verifier provenance are checked against exact roots.
- C03/E03 remain dirty and candidate-null pending separate reconciliation.
- No generic transition ledger or compatibility waiver is introduced.
- Every shared-root write is preceded by fresh accepted-base reconciliation; no stale outcome is overwritten.
- No post-completion-only material is included.
- Code review is feature-level/asynchronous where specified and whole-root independent before CAS; no reviewer swarm is planned.

## Required Owner Review

Review this plan and the evidence bundle before authorizing any implementation. This task deliberately produces no implementation, Atlas/registry mutation, controller pointer, controller adoption, canonical-main integration, or Gate promotion.
