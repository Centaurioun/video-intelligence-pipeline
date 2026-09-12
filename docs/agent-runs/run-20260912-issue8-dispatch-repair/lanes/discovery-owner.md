# Issue #8 discovery-owner review memo

- **Lane:** `discovery-owner`
- **Run:** `run-20260912-issue8-dispatch-repair`
- **Mode:** `REVIEW_ONLY`
- **Model/reasoning:** `gpt-5.6-luna` / `medium` (Luna Medium)
- **Base SHA:** `13204e2b1bbca8e284dc148d344bb98f3fc5d3fe`
- **Preflight:** PASS; branch was `agent/run-20260912-issue8-dispatch-repair/discovery-owner`, HEAD and `origin/main` both matched the expected base, and the worktree was clean.

## Scope and commands

Reviewed the canonical discovery-authorization ownership in:

- `docs/implementation-spec-v1.1.1-erratum.md`
- `docs/plans/2026-09-12-gate0-implementation.md`
- `docs/audits/ISSUE8_GATE0_V1_1_1_ERRATUM_CLOSEOUT.md`
- `docs/audits/GATE0_SPEC_NORMALIZATION_REVIEW.md`

Commands run:

```text
git status --short --branch
git rev-parse HEAD
git rev-parse --verify origin/main
rg -n -i "discovery authorization|discovery_authorization|PolicyDecision|policy decision" docs/plans/2026-09-12-gate0-implementation.md
rg -n "embedded|discovery_policy_decision|sole serialized|T04-owned|policy_decision_id" docs/plans/2026-09-12-gate0-implementation.md docs/implementation-spec-v1.1.1-erratum.md docs/audits/ISSUE8_GATE0_V1_1_1_ERRATUM_CLOSEOUT.md docs/audits/GATE0_SPEC_NORMALIZATION_REVIEW.md
nl -ba docs/plans/2026-09-12-gate0-implementation.md | sed -n '436,449p'
```

## Finding

**BLOCKER — stale contradictory schema ownership in the implementation plan.**

The normative erratum states that `policy_decisions.jsonl` is the sole
serialized owner of every `PolicyDecision`, that a discovery-authorization row
contains only the scalar `policy_decision_id`, and that the discovery schema
owns only `DiscoveryAuthorizationRecord` and its reference field
(`docs/implementation-spec-v1.1.1-erratum.md:17-30`). The plan repeats the
same scalar-only contract in its handoff definitions
(`docs/plans/2026-09-12-gate0-implementation.md:301-307`) and in T02
(`:725-732`). The closeout audit also declares this remediation single-valued
and explicitly says discovery rows contain only scalar IDs
(`docs/audits/ISSUE8_GATE0_V1_1_1_ERRATUM_CLOSEOUT.md:26-30`).

However, the plan later says the `DiscoveryAuthorizationRecord` alias has
“embedded `discovery_policy_decision` fields” owned by
`schemas/gate0/discovery_authorizations.json`
(`docs/plans/2026-09-12-gate0-implementation.md:436-440`). This directly
reintroduces the exact duplicated/embedded decision ownership that Issue #8’s
erratum was intended to remove. A fresh implementation agent following the
alias-to-schema table could legally emit a second decision object or assign
the decision schema to the discovery artifact, violating the normative overlay,
the FK/cardinality contract, and the closeout’s claimed remediation.

The normalization-review audit records this class of issue as previously
closed (`docs/audits/GATE0_SPEC_NORMALIZATION_REVIEW.md:91-96`), which makes
the stale plan paragraph a regression in the current canonical handoff rather
than an intentional unresolved alternative.

## Verdict

`NEEDS_WORK` — canonical discovery authorization ownership is not single-valued
across the erratum and implementation plan. The plan’s alias-to-schema sentence
must be corrected (or removed) before this issue can be certified READY. No
production code, tests, fixtures, schemas, or other paths were changed.

## Handoff

- **Changed paths:** this memo only.
- **Candidate head before memo commit:** `13204e2b1bbca8e284dc148d344bb98f3fc5d3fe`.
- **Memo commit:** to be recorded after committing this file.
- **Blockers:** stale embedded `discovery_policy_decision` ownership at plan lines 439–440.

