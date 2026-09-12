# Goal — Issue #14: Close Gate-0 Launcher Evidence Certification Blockers

**STATUS: PREPARED — DO NOT EXECUTE UNTIL THE USER EXPLICITLY ACTIVATES THIS GOAL.**

Use Luna Medium for delegated children and follow repository model/reasoning policy exactly.

Work in:

`/Users/yusuf/Repos/video-intelligence-pipeline`

This Goal is a new bounded continuation after terminal Issue #13. It closes only the three remaining CERT-B Amendment-1 launcher evidence/certification blockers B1/B2/B3 and then obtains fresh whole-branch synthetic certification.

It does **not** authorize Pilot 1, real archive/media execution, model downloads, provider/cloud calls, external product/runtime network egress, package/dependency changes, Gate 1–3 execution, source mutation, real-media editing/render/export, production promotion, or destructive cleanup.

---

## 0. Activation rule

This file is prepared execution material only.

Do not change implementation state merely because this Goal exists.

Execution begins only when the user explicitly instructs Codex to execute this Goal or gives equivalent current authorization.

GitHub Issue #14 was checked during planning and was not found. Do not create or mutate a tracker Issue unless the activation instruction separately authorizes that action. The Git-backed run ledger is the durable execution evidence surface.

---

## 1. Exact approved planning material

Use this exact implementation plan:

- path: `docs/superpowers/plans/2026-09-13-gate0-launcher-evidence-certification-closure.md`
- plan creation commit: `2552d20cf651b2b79627ca60db3d9512528ca8c3`
- plan blob: `350d19de9895534c98a405ee5c694ee643219da4`

Also read the governing earlier launcher contract:

- `docs/superpowers/plans/2026-09-12-gate0-residual-closure-amendment-1-launcher-evidence-binding.md`
- blob: `0e8db8d78aaaa05f1843753ee893a42032c7a921`

And the terminal reconciliation inputs:

- canonical living handoff: `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`
- maintenance protocol: `docs/project/STATE_MAINTENANCE_PROTOCOL.md`
- planning reconciliation: `docs/audits/2026-09-12-post-issue13-terminal-reconciliation.md` on `planning/superpowers-orchestration-v2`
- Issue #13 final CERT-B memo: `docs/agent-runs/run-20260912-issue13-residual/lanes/recert-b.md`

The planning anchor used to write the plan was canonical `main@d1db45ceb300d227793e2e901a0eb98660221bde`, but **do not assume that is the execution base**. Freshly fetch and reconcile current canonical `main` at activation.

If the launcher/test dependency cone has materially changed since the plan was written, stop and report the drift rather than silently adapting the contract.

---

## 2. Mission

Close only:

### B1 — durable Amendment-1 mutation coverage

Persist durable focused regression tests proving fail-closed rejection of:

- meaningful bwrap security/control flag drift;
- mount mode drift;
- mount order drift;
- environment-binding drift;
- interpreter invocation drift;
- CLI argument-shape drift;
- config-bound `argv_digest` drift;
- config-bound `mount_policy_digest` drift.

Do not manufacture RED where current implementation already rejects a mutation. Baseline-GREEN characterization tests are valid evidence for B1 and must be recorded honestly.

If any required mutation unexpectedly passes, use `superpowers:systematic-debugging`, preserve the observed failing test as RED, and make only the smallest direct launcher-policy correction.

### B2 — exact validated argv reaches exec boundary

Add the approved injectable/observable exec seam so a durable test proves the argv delivered to `execv` equals the **last successfully validated final argv**.

This behavior change requires observed RED -> minimal GREEN -> regression.

### B3 — explicit final observed digest -> transported attestation join

Require explicit chained equality before exec:

```text
final observed argv digest
== transported attestation argv_digest
== config-bound argv_digest
```

and:

```text
final observed mount-policy digest
== transported attestation mount_policy_digest
== config-bound mount_policy_digest
```

The attestation digest fields must be populated from the validated observed policy result rather than treated as independent free-floating expected constants.

This behavior change requires observed RED -> minimal GREEN -> regression.

Preserve these approved digest values exactly:

```text
argv_digest = 5034e67ec47676b9dcb85dfa9595cc91a2687a1bdea0f8a4d776f77a80e0fa8e
mount_policy_digest = 63640c6d0ca8685a3ddbcb059e493db50f90fa4da1f686756f98008b28bbd739
```

---

## 3. Scope and write ownership

Use one implementation writer. Do not create artificial parallel B1/B2/B3 implementation lanes.

Authorized production/test write cone:

```text
src/gate0/launcher_attestation.py
tests/gate0/unit/test_launcher_attestation.py
```

Task-local evidence may be written under:

```text
docs/agent-runs/run-20260913-issue14-launcher-evidence/
docs/gate0/implementation-receipt.md
```

Treat these as read-only unless a direct regression in this exact dependency cone proves otherwise:

```text
config/gate0/default.json
scripts/gate0-run.sh
src/gate0/stages/preflight.py
src/gate0/cli.py
src/gate0/run_state.py
src/gate0/contracts/validator.py
schemas/gate0/*
existing R2/R3 tests and fixtures
```

Do not reopen P0, R2, R3, or T00–T11 wholesale.

If a required fix would need broader schema/CLI/run-state/semantic-validator redesign not directly caused by B1/B2/B3, stop `NEEDS_WORK` instead of widening scope.

---

## 4. Required execution method

At activation:

1. use `superpowers:using-git-worktrees` or verify equivalent isolated execution state;
2. freshly synchronize canonical `main` under repository sync protocol;
3. create durable run ledger:
   `docs/agent-runs/run-20260913-issue14-launcher-evidence/ledger.md`;
4. verify Python 3.11.9 / pytest 8.3.3 / exact repository-local `.venv-gate0` environment;
5. run the fresh full Gate-0 starting regression before edits;
6. execute the approved plan in order T1 -> T2 -> T3;
7. use strict `superpowers:test-driven-development` for every behavior change;
8. use `superpowers:systematic-debugging` before fixing any unexpected failure;
9. request scoped review before accepting the implementation candidate;
10. use `superpowers:verification-before-completion` before any terminal success claim.

Do not install packages or contact the network.

Actual Linux `/usr/bin/bwrap` plus `/usr/bin/python3.11` child execution may remain `NOT_OBSERVED` if unavailable. Preserve fail-closed behavior and do not introduce a fallback.

---

## 5. Required focused evidence

The new dedicated launcher test file must contain durable named tests for the full B1 mutation matrix defined by the plan.

For B3, observe RED before adding `prepare_validated_launch()` / explicit digest-attestation join behavior. GREEN must prove both the positive three-way equality and fail-closed rejection of a deliberately mismatched attestation digest.

For B2, observe RED before adding the injectable launch/exec seam. GREEN must prove that the argv observed by the exec seam equals the last successfully validated final argv.

Do not claim baseline-GREEN B1 tests as RED history.

---

## 6. Full deterministic verification before certification

After focused GREEN, run from one integrated candidate state:

```bash
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0 -q
```

Then:

```bash
PYTHONPATH=src .venv-gate0/bin/python scripts/verify-gate0.py \
  --config --digests --schemas --artifact-count=13 \
  --repeatability --repeat-comparison-closure \
  --synthetic-only --deny-network --secrets --redaction \
  --prohibited-artifacts --no-provider
```

Then semantic candidate closure:

```bash
PYTHONPATH=src .venv-gate0/bin/python scripts/verify-gate0.py \
  --candidate-root tests/gate0/fixtures/semantic-closure \
  --schemas --artifact-count=13 --foreign-keys --manifest-closure --synthetic-only
```

Then:

```bash
PYTHONPATH=src .venv-gate0/bin/python -m py_compile src/gate0/launcher_attestation.py
git diff --check
bash scripts/verify-workspace.sh
```

All candidate-relevant checks must be green before freezing `CERTIFICATION_BASE_SHA`.

If an unexpected verifier/workspace failure occurs, diagnose root cause before deciding whether it is candidate-caused or an unrelated environment prerequisite.

---

## 7. Fresh certification

Freeze one immutable `CERTIFICATION_BASE_SHA` and run three fresh review-only Luna Medium certifiers concurrently.

### CERT-A — preservation/spec

Verify no regression of P0/R2/R3, ordered-stage enforcement, semantic closure, exact 13-artifact contract, and approved config/schema state.

### CERT-B — primary Amendment-1 certification

Verify all of:

1. every required B1 mutation class has a durable repository test;
2. those tests exercise the real launcher-policy validator and fail closed;
3. the exec seam proves executed argv equals the last successfully validated final argv;
4. final observed argv digest == transported attestation argv digest == config argv digest;
5. final observed mount digest == transported attestation mount digest == config mount digest;
6. production `main()` does not reconstruct a second command after validation;
7. host execution remains correctly `NOT_OBSERVED` if unavailable.

### CERT-C — policy/security/scope

Verify no network/provider fallback, no package change, no source mutation, no real media/archive execution, no secret/prohibited artifact regression, and no Gate 1–3/Pilot-1 scope creep.

Each certifier writes only its unique memo.

---

## 8. New bounded remediation budget

This Goal authorizes a new remediation budget distinct from Issue #13:

- after initial certification, union justified blockers once;
- allow at most **one** whole-branch remediation generation restricted to that union;
- every remediation behavior change requires RED -> GREEN -> regression;
- rerun full deterministic verification;
- freeze a new candidate SHA;
- run one fresh three-lane recertification generation.

No second remediation generation is authorized.

If any blocker remains after recertification, finish `NEEDS_WORK`.

---

## 9. Closeout evidence

Preserve exact distinctions:

```text
CERTIFIED_CANDIDATE_SHA
CLOSEOUT_HEAD_SHA
REMOTE_DURABILITY
```

Before terminal completion run:

```bash
git diff --check
bash scripts/verify-workspace.sh
# safe non-force push
bash scripts/verify-workspace.sh --require-pushed
```

Record externally observed remote durability after push/fetch; do not create an infinite self-attesting bookkeeping chain.

Update `docs/gate0/implementation-receipt.md` with actual fresh evidence and remaining `NOT_OBSERVED` facts.

Do **not** update `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` as part of the execution controller's own success claim. Independent reconciliation owns the global handoff after the terminal result.

---

## 10. Terminal verdict

Finish with exactly one substantive verdict:

```text
GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_COMPLETE
```

or:

```text
GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_NEEDS_WORK
```

and exactly one repository state:

```text
SYNCED
```

or:

```text
SYNC_BLOCKED_<reason>
```

A `COMPLETE` result does not itself activate Pilot 1. Pilot 1 remains blocked until the terminal result is independently reconciled into the repository-backed living handoff and the user separately authorizes the next orchestration step.

---

## 11. Stop conditions

Stop rather than widening scope when:

- canonical-main drift creates a material launcher-contract conflict;
- the approved digest normalization semantics become ambiguous;
- a package/dependency change appears required;
- a broader P0/R2/R3/T00–T11 redesign appears required;
- real host/network/provider execution becomes necessary to prove synthetic behavior;
- the one new remediation generation is exhausted with a remaining blocker.

No tracker Issue creation, Pilot-1 work, later-Gate work, or real-media work is authorized by this Goal.
