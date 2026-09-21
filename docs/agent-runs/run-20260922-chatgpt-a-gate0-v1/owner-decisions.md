# Gate-0 owner decisions

## Immediate owner action

`CURRENT_ACTIONABLE_OWNER_DECISION = NONE`.

The current frozen evidence-DAG implementation plan is explicitly
`PLAN_READY_FOR_OWNER_REVIEW=NO`. Asking the owner to approve it now would violate the plan closeout.

## Future required owner nodes

### O1 — revised implementation-plan approval

Trigger: a new plan revision closes PB-1..PB-12 and receives a clean required plan review.

Decision then required: approve/revise the exact frozen revised plan.

Current status: **PENDING, NOT YET ACTIONABLE**.

### O2 — Generation-B runtime policy decision

The evidence-DAG design ruling is design authority only and explicitly is not a runtime
`ALLOW`. Before any Generation-B execution, the runtime policy artifact required by
`CANONICAL_CONTRACTS.md` §5 must exist with its required scope/provenance fields.

Current status: **OWNER_REQUIRED / PRE-EXECUTION**.

### O3 — live Stage-B signed-probe authorization

Even with an approved plan and implementation, the live signed probe is a separate owner authorization
boundary. This ChatGPT-A task expressly withholds that authorization.

Current status: **OWNER_REQUIRED / FUTURE**.

### O4 — conditional environment changes

If future Mac-local validation demonstrates that a model download/change, dependency installation,
entitlement widening, signing-policy change, or similarly authority-expanding action is necessary, each
must be presented precisely and authorized separately.

Current status: **CONDITIONAL; NO AUTHORIZATION INFERRED**.

### O5 — future `OD-1(b)` reconsideration

The current certified evidence-DAG spec is `OD-1(a)`-only. A future desire to admit `OD-1(b)` requires
both:
- a new owner ruling; and
- a new governed spec revision.

Current status: **CONDITIONAL / NOT NEEDED FOR CURRENT A′ PATH**.

### O6 — Gate promotion

No Gate-0 promotion follows from plan repair, implementation, or a probe automatically. Promotion is a
separate owner decision after admissible gate evidence exists.

Current status: **BLOCKED / NOT REQUESTED**.

## Historical OD namespace clarification

At the final recertification of the old A1–A17 reproducibility-recovery design, `OD-1..OD-9` were all
undecided. That architecture was then assigned `REPLACE_WITH_HISTORY`.

The later evidence-DAG ruling uses some homonymous tokens at **design scope** and explicitly records:
`OD-1(a)`, `OD-4`, `OD-6`, `OD-8`, `OD-9`, `OPEN-B2`, and `OD-C1`.
It also says `OD-7` is not decided and warns not to conflate the two `OD-1` questions.

Therefore the old set of nine is preserved historically but is **not** copied wholesale into the current
actionable owner queue. No design-scope decision is upgraded into runtime authorization.
