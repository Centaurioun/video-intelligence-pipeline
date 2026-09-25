# ROOT N — CHATGPT PARALLEL REVIEW LANE D
## Gate-3 A-prime Receipt Caller Convergence / CFR-VFR Subject Binding Falsification


# Shared Root-N review authority

Repository: https://github.com/Centaurioun/video-intelligence-pipeline

This is a **fresh GPT-5.6 Sol / High ChatGPT review lane** for Root N of the Video Intelligence Pipeline software-architecture-completion program.

Use the Superpowers plugin. Apply:
- `using-superpowers`;
- `brainstorming` for architectural reasoning;
- `verification-before-completion` before any terminal review claim.

This lane is **STRICTLY READ-ONLY REVIEW / DESIGN ANALYSIS**.

NO implementation.
NO remediation.
NO code edits.
NO spec edits.
NO plan edits.
NO DeepSeek launcher generation.
NO GitHub writes.
NO branch/worktree creation.
NO merge/cherry-pick/rebase.
NO canonical-main mutation.
NO provider/model activity.
NO model download.
NO protected/archive media.
NO real workload execution.
NO production render/export.
NO Gate promotion.
NO destructive Git.
NO Root-O cold final audit.

GitHub is the technical source of truth. Do not substitute public web search for repository evidence.

The planning branch immediately before this five-lane prompt packet was:
`planning/software-architecture-torrent-completion-v1@0f6a8f809799f5b36ebd4eb71c78f91c38ccbda7`.

The prompt packet itself may be a documentation-only descendant of that planning SHA. Do not treat that expected documentation movement as product drift. Verify immutable inputs independently.

Canonical main expected:
`72c71b7474968fa2dc88ecf9145489226a4cc986`.

Root-N handoff:
`docs/handoffs/software-architecture-completion-20260925-v1/CHATGPT_FRESH_SESSION_ROOT_N_HANDOFF.md`
expected blob:
`31519fd4b7e5b0017c62e9c3918d908fe810da87`.

Immutable input manifest:
`docs/handoffs/software-architecture-completion-20260925-v1/root-n/IMMUTABLE_INPUTS.json`
expected blob:
`b9501ae504c77329a4fefd8da159800871327429`.

Master design:
`docs/superpowers/specs/2026-09-25-software-architecture-torrent-completion-design.md`
expected blob:
`bd82a8a878ff28771ff57f98ad617655869c1df7`.

Master execution plan:
`docs/superpowers/plans/2026-09-25-software-architecture-torrent-completion-execution-plan.md`
expected blob:
`54a882314f2abcb3e9dacb18c0fd478837591373`.

Immutable Root-N builder inputs:

- Root I durable head: `9a71350365d94e296255991d9628aeaf213bf459`
  - product terminal: `49a4ad780a3e6791ea34bc5e6ddb6c009e40a22f`
- Root J durable head: `5cc12163cb251b3fc0b48d5785f5690a1701342e`
  - product terminal: `bf861a9de7925f91aecdb9c88ffda026864f0c55`
- Root K durable head: `0c76c8fc7bc59985da4ab732fd64b9b3305cec9f`
  - product terminal: `ba4e0f84d957c048fd77f6b48e32506fd5975b73`
- Root L durable head: `10d496d723fcee601fe6e274e5325a3591fb74a9`
  - product terminal: `a04daad5a6494328d06561c8984fcb28a841d220`
- Root M durable head: `b6265e3d758b7d66937852165f7432f78b22a170`
  - product terminal: `ead6206a449c39ed8396220f1a6340ba56dc4f87`

Frozen K public-interface digest:
`ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18`.

Stable project invariants:

- semantic/model/provider timestamps are candidate evidence only;
- exact temporal/edit authority uses source-native PTS/timebase;
- never infer VFR frame positions as seconds × nominal FPS;
- source media is immutable unless separately authorized;
- assertion-level evidence classes are exactly:
  `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`;
- `NOT_OBSERVED` is an availability/state marker, not an evidence class;
- do not silently upgrade evidence strength;
- Root N is convergence, not a sixth feature-development root;
- canonical main remains read-only unless the owner later gives separate exact integration authorization.

Read at minimum:
1. `AGENTS.md`
2. `docs/INDEX.md`
3. the four current project handoff/protocol files named by the Root-N handoff
4. master design and execution plan above
5. Root-N handoff
6. immutable inputs manifest
7. the acceptance reviews for I/J/K/L/M
8. the exact code/docs named by this lane

Use the owner’s six-cycle reasoning overlay:
VERIFY/SURVEY
→ MAP/PARTITION
→ THREAT/RISK
→ DESIGN/COUNTEREXAMPLE
→ REFINE/RE-ATTACK
→ PROVE/HANDOFF.

Distinguish:
- VERIFIED repository fact;
- INFERENCE;
- PROPOSED design;
- NOT_OBSERVED;
- BLOCKED.

Do not trust prior ChatGPT/DeepSeek conclusions without repository verification.


# Mission

Attempt to falsify the proposed Root-N convergence for Root M’s accepted A-prime receipt authority.

Root M intentionally left fail-closed caller wiring for Root N.

Known mandatory convergence:

1. K-owned `src/vip_fvs/coordinator.py` already holds the authoritative refinement in local variable `authoritative` and passes its ID as `subject_ref`, but omits `authoritative_subject_record`.
2. Root M records three exact VIP-FVS integration failures caused by this omission.
3. `src/gate3/functional_prototype.py` is a second unwired `build_receipt` caller and must receive an explicit semantic disposition.
4. Prior preflight observed a critical CFR/VFR distinction in the functional prototype:
   - ordinary path uses `rec`;
   - VFR discriminating receipt-axis path creates a separate CFR control refinement `crec` and uses `crec["refinement_id"]` as `subject_ref`.
   Therefore blindly passing `rec` to every functional-prototype receipt call may be wrong.

Verify all of this from code.

# Code/contracts to inspect

At minimum inspect accepted Root-M and K states for:

- `src/gate3/receipt.py`
- `src/gate3/evidence.py`
- `src/gate3/refinement.py`
- `src/gate3/qc.py`
- `src/gate3/functional_prototype.py`
- `src/vip_fvs/coordinator.py`
- all `build_receipt` call sites reachable after I/J/K/L/M convergence
- Root-M owner acceptance review
- Root-M final A-prime design/plan if needed
- the three exact failing VIP-FVS integration tests

Exact known failing nodes from Root-M acceptance:

- `tests/vip_fvs/integration/test_cli_acceptance.py::test_cli_run_emits_success_summary_and_artifacts[cfr_4s_shape]`
- `tests/vip_fvs/integration/test_vertical_slice.py::test_cfr_vertical_slice_preserves_provenance_and_digest_stability`
- `tests/vip_fvs/integration/test_vertical_slice.py::test_receipt_readback_is_independent_of_in_process_coordinator`

# Candidate design under review

For `src/vip_fvs/coordinator.py`:

```python
build_receipt(
    ...,
    subject_ref=authoritative["refinement_id"],
    authoritative_subject_record=authoritative,
    ...
)
```

No resolver. No persistence redesign. No authority invention.

For `src/gate3/functional_prototype.py`:

- establish one explicit local “receipt authoritative subject” that matches the exact record whose `refinement_id` is passed as `subject_ref`;
- ordinary/CFR branch: expected candidate is `rec`;
- VFR discriminating CFR-control branch: expected candidate is `crec`;
- pass that exact record via `authoritative_subject_record=...`.

Do not assume this is sufficient. Falsify it.

# Threats to construct

At minimum attack:

1. subject_ref from `crec` paired with authoritative record `rec`;
2. subject_ref from `rec` paired with `crec`;
3. missing authoritative record remains accidentally claimable;
4. caller supplies stale refinement record after subject ID changes;
5. source digest mismatch;
6. stream mismatch;
7. interval/time-domain/tail mismatch;
8. duplicate/multiple matching attestation observation ambiguity;
9. functional prototype intentionally diagnostic-only but accidentally upgraded to claimability;
10. coordinator patch fixes the three known tests by weakening receipt authority instead of supplying the existing record;
11. another hidden `build_receipt` caller remains semantically ambiguous;
12. nominal-FPS/seconds equivalence sneaks into caller logic.

# Questions you must answer

- Is the coordinator patch exactly one argument, or is any additional caller state required?
- In the functional prototype, which exact record must be paired with each possible `subject_ref`?
- Should the functional prototype remain claimability-capable or be frozen diagnostic-only? Base this on current intended behavior/tests, not preference.
- Are there any additional `build_receipt` callers after convergence?
- Do the three known failing tests form the complete expected RED set attributable to A-prime caller omission?
- What focused tests should later prove the CFR/VFR pairing is correct?
- What change would count as an impermissible weakening of A-prime?

# Non-goals

Do not reopen M3-OPEN-3 unless you prove it becomes load-bearing specifically because of integration.
Do not migrate attestation identity.
Do not create a resolver.
Do not change Gate-3 evidence taxonomy.
Do not perform production render or protected-media work.

# Required output

Return:

```
LANE_D_VERDICT=
COORDINATOR_EXACT_WIRING=
FUNCTIONAL_PROTOTYPE_DISPOSITION=
FUNCTIONAL_PROTOTYPE_CFR_RECORD=
FUNCTIONAL_PROTOTYPE_VFR_RECORD=
ALL_BUILD_RECEIPT_CALLS_AUDITED=
KNOWN_EXPECTED_RED_NODES=
ADDITIONAL_RED_NODES_IF_ANY=
A_PRIME_WEAKENING_RISKS=
FOCUSED_TEST_OBLIGATIONS=
ROOT_N_SPEC_REQUIREMENTS=
OPEN_QUESTIONS_FOR_COORDINATOR=
```

Allowed verdicts:

- `PASS_EXACT_CALLER_CONVERGENCE_WITH_SPEC_CONDITIONS`
- `NEEDS_DESIGN_REVISION`
- `BLOCKED_AMBIGUOUS_SUBJECT_AUTHORITY`

No implementation.
