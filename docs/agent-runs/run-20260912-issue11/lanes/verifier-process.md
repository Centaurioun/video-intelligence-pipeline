# Issue 11 verifier/process lane memo

## Run envelope

```text
run_id=run-20260912-issue11
lane_id=verifier-process
task=review preserved Gate-0 verifier candidate and Issue 9/10 process evidence; define verifier, artifact-count, canonical-integration, and TDD/process acceptance checks
model=gpt-5.6-luna
reasoning=medium
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/issue11/verifier-process
branch=agent/run-20260912-issue11/verifier-process
base_sha=a79df90cf12f6e448c1e30ee1eeb29684a37cdaf
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260912-issue11/lanes/verifier-process.md
```

The worktree was clean at the assigned base. No implementation, schema,
fixture, test, configuration, or third-party path was changed. No network,
package, provider, or media operation was performed.

## Evidence inspected

- `docs/plans/2026-09-12-gate0-implementation.md`, especially the 13-artifact
  registry, T10/T11 verifier scope, task-to-test matrix, and static-verifier
  limits.
- `docs/goals/issue-11-bootstrap-and-t01-goal.md` and
  `docs/audits/GATE0_TEST_ENVIRONMENT_BOOTSTRAP_AUTHORIZATION.md` for the
  current exact-environment/TDD and canonical-integration obligations.
- Preserved Issue #9 candidate `codex/issue9-gate0`:
  `scripts/verify-gate0.py`, `src/gate0/contracts/{types,validator}.py`,
  `schemas/gate0/registry.json`, and T01 tests.
- Issue #9 review/re-review and recovery evidence:
  `docs/agent-runs/run-20260912-issue9/lanes/T01-{review,rereview}.md`,
  `docs/agent-runs/run-20260912-issue9-recovery/lanes/{process-integrity,
  t01-test-oracles,pytest-cache,python-runtime}.md`.
- Issue #8 `verifier-regression.md` for registry, policy/FK publication, and
  runtime-control boundary regressions.

## Candidate verifier assessment

`codex/issue9-gate0:scripts/verify-gate0.py` is a T00 bootstrap, not an
acceptance verifier. It checks the registry name/order and schema-file
existence, but its `--foreign-keys` path validates only an ad-hoc
`policy_decision_ids` mapping supplied by the verifier itself. It does not
load candidate artifacts, validate the normative envelope/record shape,
field-level payload contracts, typed `ArtifactRef`s, digest binding,
schema-version/timestamp grammar, or discovery authorization cardinality,
scope, purpose, expiry, revocation, and fail-closed publication semantics.
The preserved T01 reviews independently reject the same generic schemas and
vacuous FK path. Therefore this candidate must be treated as `CANDIDATE_LOCAL`
or `PARKED`, never as verifier evidence or an acceptance baseline.

The verifier extension must have one authoritative source of truth:
`schemas/gate0/registry.json`. It must fail closed for missing/duplicate or
out-of-order entries, schema paths outside the registry, extra result schema
files, `config.json` counted as a result, and runtime output outside the exact
13-file result allowlist (with only explicitly scoped atomic-publication temp
files tolerated). It must keep the historical 12-file wording from causing a
false failure and must assert that `discovery_authorizations.jsonl` is
present while `policy_decisions.jsonl` alone owns serialized PolicyDecision
objects.

## Artifact-count and verifier scope contract

The result registry is exactly 13 files, excluding the T00 control input
`config/gate0/default.json`:

```text
source_manifest.json
discovery_authorizations.jsonl
policy_decisions.jsonl
split_manifest.json
queries.jsonl
gold_events.jsonl
window_judgments.jsonl
window_sample_manifest.jsonl
run_manifest.json
ranked_candidates.jsonl
runtime_and_failure_ledger.json
metrics.json
gate_decision.md
```

The verifier must check a one-to-one registry/owner/schema mapping, exact
count, duplicate/missing/renamed outputs, and no fourteenth persisted result.
It must not count test-only goldens, receipts, lockfiles, logs, caches, or
the control config as runtime artifacts. For JSONL it must validate canonical
line ordering and record/envelope ownership; `gate_decision.md` needs its
separate exact-text/digest contract rather than a JSON Schema shortcut.

The static/synthetic verifier may establish registry, schema, FK/cardinality,
digest, secret/redaction, prohibited-artifact, no-provider/no-egress sentinel,
atomicity, tombstone non-searchability, child-process deny-boundary,
`attempted_bytes != transmitted_bytes` semantics where applicable, and target
slot aggregation checks. It must report evidence state and must not claim
FFmpeg behavior, model quality, real-corpus feasibility, provider capability,
or thermal/resource validation. Real archive/model/runtime performance remain
`NOT_OBSERVED`.

For discovery publication, verifier fixtures must prove that an invalid or
missing FK, duplicate/per-row decision, unknown/mismatched scope, wrong
allowed-artifact set, expired/revoked decision, embedded PolicyDecision, or
discovery decision presented for PROCESS/CACHE_READ/PROJECTION_READ rejects
before any discovery artifact is published. HASH and PROBE map to DISCOVER;
other purposes require their own matching decision. Matching payload digests,
typed refs, lowercase 64-hex digests, finite values, canonical timestamps,
closed fields, and exact schema versions are required.

## TDD and process checks required before acceptance

For T01, the owning tests must run in the authorized exact environment with
the literal command:

```bash
python -m pytest tests/gate0/unit/test_identity.py \
  tests/gate0/unit/test_canonical_json.py \
  tests/gate0/unit/test_schemas.py -q
```

Acceptance requires durable evidence of intended RED before production
behavior, minimal GREEN with the same command, then REFACTOR/regression with
the command still green. Compile checks, manual Python snippets, or a
verifier run cannot substitute for pytest. The test set must include valid
and invalid golden cases for all 13 artifact contracts, unknown fields,
finite-number/order rules, ID syntax, envelope/ref/digest binding, and the
cross-artifact FK/cardinality/purpose matrix. The verifier command is a
post-GREEN oracle, not proof that the TDD sequence occurred.

The main-agent process must additionally preserve a compact receipt for every
candidate disposition containing candidate head, canonical main head before
integration, resulting canonical head, exact authorized changed paths, and
the verifier/test commands plus outputs. Reserve `INTEGRATED` for a candidate
whose accepted commit and required paths are on canonical `main`; use
`CANDIDATE_LOCAL`/`PARKED` while it exists only on a lane/task branch. The
receipt must prove ancestry/path presence and tracked ledger presence, for
example:

```bash
git merge-base --is-ancestor <accepted_head> main
git ls-tree -r --name-only main
test -e docs/agent-runs/run-20260912-issue11/ledger.md
```

The implementation and ledger checkpoint must be main-agent-owned, followed
by fetch/compare, non-force push, and `bash scripts/verify-workspace.sh
--require-pushed`; a synchronized branch with only review memos is not
acceptance. Child lane completion remains subject to explicit
`INTEGRATED`/`REJECTED`/`PARKED` disposition and memo verification before
closure.

## Findings and disposition

1. **P0 — verifier candidate is not acceptance-capable.** Its registry/count
   check is useful bootstrap evidence, but the FK fixture is self-supplied and
   does not exercise artifact publication or the erratum contract. Do not
   carry forward its `foreign_keys=PASS` as T01 evidence.
2. **P0 — exact artifact count must be enforced from the authoritative
   registry and output directory.** Count 13 runtime results only; exclude
   config/test inputs and reject a fourteenth or an unregistered result.
3. **P1 — TDD/process acceptance remains independent of static verifier
   output.** The prior T01 reviews recorded unavailable pytest and manual
   substitutes; those are not RED/GREEN evidence. Issue #11's exact Python
   3.11.9 / pytest 8.3.3 gate and durable command/output receipt must close
   this blocker.
4. **P1 — canonical integration is an acceptance invariant.** Issue #9
   process evidence established that “integrated” meant only the task branch;
   implementation and ledger were absent from canonical `main`. Issue #11
   must verify ancestry, required paths, ledger presence, pushed equality, and
   workspace/secret checks before resuming Issue #9 at T02.

## Verdict

`NEEDS_WORK — VERIFIER_PROCESS_AND_CANONICAL_INTEGRATION_GATES_REQUIRED`.

The preserved verifier is a bootstrap candidate only. T01 remains blocked
until field-level schemas/validator and executable FK/publication oracles are
implemented, exact RED→GREEN→REFACTOR pytest evidence is durable, exactly 13
runtime artifacts are verified from the registry, and the accepted candidate
plus Issue #11 ledger are integrated and pushed on canonical `main` with
fresh verifier/workspace evidence.
