# Gate-0 v1.1.1 Erratum and Plan-Closeout Task

**Authorization:** the user explicitly authorizes a narrowly scoped Gate-0
Implementation Specification v1.1.1 erratum to resolve the discovery-
authorization / policy-decision envelope contradiction and directly dependent
schema/ownership wording. This authorization does **not** authorize production
implementation, test/fixture/schema implementation, real-media execution, model
downloads, provider requests, cloud egress, or later gates.

## Scope

The erratum may change only the specification language needed to make discovery
authorization and processing policy ownership, envelope references, cardinality,
foreign-key validation, and no-duplication semantics single-valued. Do not use
this task to redesign unrelated Gate-0 architecture.

The implementation plan may also receive bounded non-architectural corrections
for the already-known residual execution-review blockers:

1. discovery-policy canonical owner/cardinality/FK closure;
2. `PolicyUseContext` purpose closure;
3. exact T08 `evaluate --review-input` CLI closure;
4. exact repeat-mode CLI closure;
5. explicit `gate_decision.md` gate-owner/report ownership handoff.

No broad six-cycle restart is required. Preserve all prior Issue #7 evidence and
avoid repeating already completed review work.

## Throughput policy

This task MUST use the repository's parallel-first lane protocol. After the
start-of-turn sync gate, freeze one base SHA and launch all materially useful
independent Luna Medium review lanes in one wave. For this task, target 10–12
independent lanes when the harness allows it, with distinct scopes rather than
duplicate prompts. Suggested scopes include:

- normative discovery-authorization ownership;
- envelope cardinality/FK semantics;
- no-duplication/serialization authority;
- spec-vs-plan authority precedence;
- policy-purpose/use-context closure;
- T08 reviewer-input CLI closure;
- repeat CLI closure;
- gate-decision ownership;
- static/verifier/schema-registry consequences;
- regression/no-scope-widening check;
- implementation-agent ambiguity check;
- documentation/authority-chain closeout.

Each lane uses an isolated verified worktree/branch, writes only its durable lane
memo, returns a compact handoff, and is closed immediately after its memo is
verified and dispositioned.

The main agent then deduplicates the union of justified findings and performs one
canonical remediation pass. Run deterministic/static checks before certification.

Certification is parallel: launch 3 fresh Luna Medium certifier lanes from the
same post-remediation frozen SHA. If justified blockers remain, integrate their
union once and allow at most one additional 3-certifier generation. Do not enter
an unbounded reviewer→patch loop.

## Required output

- a normative v1.1.1 erratum surface (prefer a compact overlay unless an
  integrated version is necessary for unambiguous authority);
- the existing canonical implementation plan updated only as needed for the five
  known blockers and the erratum authority;
- an audit/closeout record under `docs/audits/`;
- durable run ledger and lane memos;
- updated authority/read-order references where necessary;
- fresh repository, secret, plan-conformance, lane-integrity, and pushed-state
  verification.

## Final verdict

End with exactly one:

`GATE0_V1_1_1_ERRATUM_AND_PLAN_READY_FOR_USER_EXECUTION_APPROVAL`

or

`GATE0_V1_1_1_ERRATUM_AND_PLAN_NEEDS_WORK`

and exactly one repository state:

`SYNCED`

or

`SYNC_BLOCKED_<reason>`.

Even READY does not authorize implementation execution; explicit user approval
is still required.
