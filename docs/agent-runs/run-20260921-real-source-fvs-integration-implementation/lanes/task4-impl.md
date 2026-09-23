# Task 4 implementation analysis — human decision artifact

## Preflight

```text
repository_root=/Users/yusuf/.codex/worktrees/real-fvs-task4-impl/video-intelligence-pipeline
worktree_path=/Users/yusuf/.codex/worktrees/real-fvs-task4-impl/video-intelligence-pipeline
branch=agent/run-20260921-real-source-fvs-implementation/task4-impl
base_sha=c5dc34e3f159412befa3f51883d7fe0705473698
head_sha=c5dc34e3f159412befa3f51883d7fe0705473698
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260921-real-source-fvs-integration-implementation/lanes/task4-impl.md
```

- Effective executor: `gpt-5.6-luna`, reasoning `medium`.
- `git status --short` was clean at preflight; no product files, tests, media,
  providers, models, or external dependencies were touched.
- Task 4 RED tests were not present in this frozen checkout; this memo therefore
  records the implementation seam and does not claim GREEN evidence.

## Read scope and authority

Inspected the repository reading order (`docs/INDEX.md`), lane protocol, the
integration ledger, the Task 4 human-decision matrix at
`docs/agent-runs/run-20260921-real-source-fvs-integration-implementation/lanes/f-human-tests.md`,
and these implementation surfaces:

- `src/vip_fvs/review_bundle.py`
- `schemas/vip_fvs/review_bundle.json`
- `src/gate3/editorial.py`
- `src/gate3/plan.py`
- `src/vip_fvs/editorial_plan.py`
- existing `tests/vip_fvs/adversarial/test_editorial_authority.py`

The ReviewBundle API is already the correct input boundary. `ReviewBundle.create`
deep-copies and validates a closed payload, requires
`AWAITING_EDITORIAL_DECISION` with `decision=None`, recomputes the dependency
digest, and emits the exact five-field envelope. `from_record` verifies envelope,
record digest, bundle ID, payload invariants, and dependency digest. The persistence
helpers write canonical JSON with a trailing LF atomically and refuse a different
sealed digest at an existing path. The dependency projection intentionally excludes
locator/display/creation fields but includes source identity, policy, query,
generation, candidate, refinement, and evidence identities.

Gate-3 editorial authority is a separate boundary. `EditorialDecision` accepts
only `human` or `SYNTHETIC_HUMAN` principals and `ACCEPT`, `REJECT`, or `MODIFY`;
model/tool principals and `DEFER` are rejected. Non-empty rationale is required,
but the current constructor does not establish principal authority evidence:
`principal_authority_evidence` is always `None`. `real_authority_eligible` is only
a shape predicate and must not be treated as export authority. `EditPlanRevision`
also requires binding-eligible measured refinement, exact evidence digest pins,
source revision cross-links, and a matching editorial decision; a REAL plan remains
`export_eligible=False` without evidence-backed principal authority.

The existing `vip_fvs.editorial_plan` is synthetic compatibility code. Task 4 must
not call its plan builders and must not import or call the future Task 5
`vip_fvs.real_plan` module.

## Minimal Task 4 implementation proposal

Add one exclusive product module (expected path: `src/vip_fvs/human_decision.py`)
plus its focused schema/tests once the RED tests are integrated. Keep the module a
decision/persistence boundary only:

1. Define a frozen `HumanDecisionArtifact` whose closed payload stores a new
   artifact identity/digest, the exact ReviewBundle `record_digest` and
   `dependency_digest`, `refinement_id`, refinement `evidence_digest`, source
   revision ID and source SHA, `target_plan_revision`, human principal reference,
   rationale, decision class, optional reviewed sub-interval reference, optional
   modification request, `EDITORIAL_INFERENCE`, disposition, plan action, and
   explicit supersession metadata where applicable.
2. Expose a constructor/persist function that accepts a *loaded sealed*
   `ReviewBundle`, not duplicated caller fields. Validate the bundle again (or
   resolve its path through `load_review_bundle`) and derive all pins from its
   payload. Require `principal_kind=human`, a non-empty stable principal reference
   that is not fixture-prefixed, exact classes `ACCEPT|REJECT|MODIFY`, a non-empty
   rationale, and a positive non-bool integer target revision. `MODIFY` additionally
   requires non-empty `requested_modification`.
3. Accept only a sub-interval reference that identifies the already reviewed
   refinement/interval. Do not accept raw ticks, semantic seconds, or a different
   refinement as new authority; those cases must require `MODIFY` and a new bundle.
4. Map dispositions without plan construction: `ACCEPT` →
   `ACCEPTED_FOR_PLAN` / `BUILD_REAL_PLAN`; `REJECT` → `REJECTED` / `NONE`;
   `MODIFY` → `MODIFICATION_REQUESTED` / `NONE`. In particular, ACCEPT emits only
   a validated disposition and never imports/calls `vip_fvs.real_plan`.
5. Persist the artifact using the same exact five-field canonical envelope/digest
   shape as ReviewBundle (or a clearly versioned decision-specific record type with
   the same closed-envelope rules). Atomic write, same-digest idempotency, and
   different-digest refusal should mirror `save_review_bundle`; load must re-resolve
   the bundle and revalidate every pin in a fresh process.
6. Preserve the original ReviewBundle unchanged and awaiting decision. Same input
   digest plus same choice/rationale/principal is idempotent. Any changed decision
   input creates a new immutable artifact with an explicit `supersedes` reference;
   never mutate or reseal the bundle in place.

No Task 5 plan object, Gate-3 placement, source-frame derivation, export artifact,
or authority evidence belongs in this module. The later Task 5 bridge may consume
an accepted artifact only after independently validating these pins.

## Focused verification plan

The integrated RED suite should cover the matrix in `f-human-tests.md`: closed
classes/schema, rationale/principal rejection, exact bundle/refinement/source/
evidence pins, positive plan revision, reviewed-sub-interval restriction,
ACCEPT/REJECT/MODIFY plan-action mapping, no-decision preservation, idempotency,
immutable supersession, fresh-process readback, and absence of export authority.

At this frozen base, `python3 -m py_compile` passed for the inspected Python
modules. `python3 -m pytest ...` could not run because this lane runtime has no
`pytest` module (`No module named pytest`); no dependency installation was attempted.

## Constraints and unresolved items

- The exact Task 4 RED test names/API are `NOT_OBSERVED` until the parent integrates
  the Task 4 test lane. Implement against the contract matrix, not guessed tests.
- The artifact schema filename/record type and supersession field shape remain an
  implementation choice for the candidate lane, but must be closed, canonical,
  digest-bound, and compatible with the ReviewBundle persistence conventions.
- Real media, provider/cloud inference, model downloads, real editorial decisions,
  rendering, and production export remain unauthorized and unperformed.

## Verdict

`READY_FOR_TASK4_IMPLEMENTATION_AFTER_RED_TEST_INTEGRATION`: the existing
ReviewBundle and Gate-3 APIs provide sufficient fail-closed seams. Implement one
decision-only artifact boundary that resolves and pins the sealed bundle, emits
dispositions without any `real_plan` import/call, and preserves the bundle's
immutable awaiting-decision state.

candidate_files_changed=NONE
checks=python3 -m py_compile (pass); pytest unavailable (not run)
candidate_head_sha=c5dc34e3f159412befa3f51883d7fe0705473698
memo_commit_sha=PENDING
