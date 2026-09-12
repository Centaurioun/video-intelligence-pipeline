# Gate-0 Launcher Evidence Certification Closure Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Status:** USER-DIRECTED PLAN FOR GOAL PREPARATION — implementation is not authorized by this file.  
**Planning date:** 2026-09-13  
**Tentative execution label:** Issue #14 — Close Gate-0 Launcher Evidence Certification Blockers  
**Tracker state:** GitHub Issue #14 was queried during planning and was not found; do not create one unless explicitly authorized.  
**Fresh canonical-main planning anchor:** `main@d1db45ceb300d227793e2e901a0eb98660221bde`  
**Issue #13 certified candidate:** `ce42cdc8e9137963e8941b4fed0c0a5accfacbd7`  
**Planning-history branch:** `planning/superpowers-orchestration-v2`

**Goal:** Close only the three remaining CERT-B Amendment-1 evidence/certification blockers B1/B2/B3, preserve the already-closed P0/R2/R3 behavior, and obtain a fresh terminal Gate-0 synthetic `COMPLETE` or `NEEDS_WORK` certification.

**Architecture:** Keep one serialized implementation ownership cone around `src/gate0/launcher_attestation.py` and one dedicated launcher test file. First persist the complete Amendment-1 mutation regression matrix without fabricating RED where current behavior already fails closed. Then use strict RED -> minimal GREEN for the two actual behavior/evidence changes: explicit final-observed-digest-to-attestation equality and an injectable exec seam proving the exact last-validated final argv reaches the exec boundary. After focused GREEN, run the full Gate-0 suite/verifier and freeze one certification SHA. Fresh review-only certifiers may run concurrently because they do not share implementation write paths.

**Tech Stack:** Python 3.11.9; pytest 8.3.3; repository-local `.venv-gate0`; existing `gate0.canonical_json` / `gate0.identity`; no new package, service, schema, runtime, or provider.

**Spec:**

- `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` on current canonical `main`;
- `docs/project/STATE_MAINTENANCE_PROTOCOL.md`;
- `docs/audits/2026-09-12-post-issue13-terminal-reconciliation.md` on `planning/superpowers-orchestration-v2`;
- `docs/superpowers/plans/2026-09-12-gate0-residual-closure-amendment-1-launcher-evidence-binding.md`;
- Issue #13 final CERT-B memo at `docs/agent-runs/run-20260912-issue13-residual/lanes/recert-b.md`.

## Global Constraints

1. At execution start, freshly fetch canonical `main`; the planning anchor `d1db45ce...` is evidence used to write this plan, not a promise that execution starts from that SHA.
2. Do not reopen P0, R2, R3, schemas, ordered-stage logic, semantic-closure logic, or T00–T11 wholesale unless a direct regression proves that one of those already-closed surfaces is broken by this exact launcher dependency cone.
3. No package installation/change, lockfile change, model download, provider/cloud call, external runtime network egress, real archive/media execution, source mutation, Gate 1–3 execution, Pilot 1, render/export, production promotion, or destructive cleanup.
4. Actual eligible Linux `/usr/bin/bwrap` + `/usr/bin/python3.11` execution may remain `NOT_OBSERVED`. Host unavailability is not a synthetic-certification failure if static/synthetic fail-closed behavior is complete.
5. Preserve the approved policy-shape digests exactly:
   - `argv_digest = 5034e67ec47676b9dcb85dfa9595cc91a2687a1bdea0f8a4d776f77a80e0fa8e`
   - `mount_policy_digest = 63640c6d0ca8685a3ddbcb059e493db50f90fa4da1f686756f98008b28bbd739`
6. Every behavior change must have observed RED -> minimal GREEN -> regression. Do not label a test RED when current behavior already passes it.
7. B1 is primarily a durable-evidence coverage gap. Its mutation tests may be baseline GREEN on current code. Record those honestly as characterization/regression evidence. If any required mutation unexpectedly passes, use `superpowers:systematic-debugging`, create an observed failing test for that defect, and fix only that direct launcher-policy defect.
8. On any unexpected failure, use `superpowers:systematic-debugging` before proposing or applying a fix.
9. Use one implementation writer. Do not manufacture separate B1/B2/B3 implementation lanes that contend on the same launcher/test cone.
10. Use a **new** bounded remediation budget: after initial fresh certification, at most one whole-branch remediation generation followed by one fresh recertification generation. Do not treat this as a hidden second Issue #13 remediation loop.
11. Pilot 1 remains blocked until a fresh terminal synthetic `COMPLETE` result is independently reconciled under `STATE_MAINTENANCE_PROTOCOL.md`.
12. Execution controllers own task-local ledger/memos/receipt/candidate evidence. They do not update `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` as part of their own success claim.

---

## 1. Exact dependency structure

```text
fresh synchronized canonical main
        |
        v
T0  bootstrap + durable run ledger
        |
        v
T1  B1 durable mutation regression matrix
        |
        v
T2  B3 explicit final digest <-> transported attestation join
        |
        v
T3  B2 injectable exec seam + same-last-validated-argv regression
        |
        v
focused GREEN + full Gate-0 regression/verifier
        |
        v
CERTIFICATION_BASE_SHA
        |
   +----+----+----------------+
   |         |                |
 CERT-A    CERT-B           CERT-C
 spec/R2R3 Amendment-1     policy/security
 preservation evidence      no-egress
   \         |                /
    +--------+---------------+
             |
        union disposition
             |
     PASS -> closeout
             |
   BLOCKERS -> at most one bounded remediation
             |
        fresh recertification
             |
        COMPLETE / NEEDS_WORK
```

Implementation tasks T1/T2/T3 are deliberately serialized because they share one launcher/test ownership cone. The three final certifiers are review-only and may run concurrently from one immutable certification SHA.

---

## 2. Exclusive write ownership

### Implementation writer

Allowed production/test writes:

- `src/gate0/launcher_attestation.py`
- `tests/gate0/unit/test_launcher_attestation.py` (new)

Task-local evidence writes:

- `docs/agent-runs/run-20260913-issue14-launcher-evidence/ledger.md`
- `docs/agent-runs/run-20260913-issue14-launcher-evidence/lanes/implementation.md`
- `docs/gate0/implementation-receipt.md` only during terminal closeout to record new certification evidence

Read-only unless a direct regression proves otherwise:

- `config/gate0/default.json`
- `scripts/gate0-run.sh`
- `src/gate0/stages/preflight.py`
- `src/gate0/cli.py`
- `src/gate0/run_state.py`
- `src/gate0/contracts/validator.py`
- all `schemas/gate0/*`
- existing R2/R3 tests and fixtures

### Certifiers

Each certifier writes only its unique memo under:

- `docs/agent-runs/run-20260913-issue14-launcher-evidence/lanes/cert-a.md`
- `docs/agent-runs/run-20260913-issue14-launcher-evidence/lanes/cert-b.md`
- `docs/agent-runs/run-20260913-issue14-launcher-evidence/lanes/cert-c.md`

No certifier may modify implementation/test/config/schema files.

---

## 3. T0 — bootstrap and exact execution evidence

**Files:**
- Create at execution time: `docs/agent-runs/run-20260913-issue14-launcher-evidence/ledger.md`

- [ ] **Step 1: Freshly synchronize canonical main**

Record exact local `main`, `origin/main`, clean/known untracked state, Python/pytest versions, and current Goal/plan blob SHAs. Do not proceed from the planning anchor if canonical `main` has advanced without first reconciling the actual diff against this narrow dependency cone.

- [ ] **Step 2: Verify the narrow code surface has not materially drifted**

Confirm the following still hold:

```text
src/gate0/launcher_attestation.py owns:
- ARGV_TEMPLATE
- MOUNT_POLICY
- build_bwrap_argv
- normalize_actual_argv
- derive_normalized_mount_policy
- validate_launch_policy
- build_launcher_attestation
- encode_attestation/decode_attestation
- main exec path

config/gate0/default.json still binds the two approved policy-shape digests.
```

If not, stop and reconcile rather than guessing.

- [ ] **Step 3: Record starting regression floor**

Run:

```bash
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0 -q
```

Expected starting evidence: all current Gate-0 tests pass; Issue #13 committed evidence was `168 passed`, but execution must record the fresh actual count rather than hard-code that count as a success criterion.

---

## 4. T1 — B1 durable Amendment-1 mutation regression matrix

**Files:**
- Create: `tests/gate0/unit/test_launcher_attestation.py`
- Production change: none unless a required mutation unexpectedly passes

**Consumes:** current `build_bwrap_argv()`, `validate_launch_policy()`, approved config digests.  
**Produces:** a durable, named regression matrix for every Amendment-1 mutation class.

Use this test scaffold:

```python
from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

import gate0.launcher_attestation as launcher

ROOT = Path(__file__).resolve().parents[3]
CONFIG = json.loads((ROOT / "config/gate0/default.json").read_text())["sandbox"]
CONTEXT = {
    "repo_root": "/repo",
    "input_root": "/input",
    "output_root": "/output",
    "run_id": "run-1",
    "run_dir": "/output/run-1",
    "stage": "preflight",
}


def valid_argv(attestation_json: str = "{}") -> list[str]:
    return list(launcher.build_bwrap_argv(CONTEXT, attestation_json))


def assert_policy_rejects(argv: list[str], config: dict[str, object] | None = None) -> None:
    with pytest.raises(ValueError, match="SANDBOX_ATTESTATION"):
        launcher.validate_launch_policy(argv, CONTEXT, CONFIG if config is None else config)
```

Add these exact mutation tests:

```python
def test_rejects_security_flag_drift():
    argv = valid_argv()
    argv.remove("--unshare-net")
    assert_policy_rejects(argv)


def test_rejects_mount_mode_drift():
    argv = valid_argv()
    i = argv.index("--ro-bind")
    argv[i] = "--bind"
    assert_policy_rejects(argv)


def test_rejects_mount_order_drift():
    argv = valid_argv()
    first = argv.index("--ro-bind")
    second = argv.index("--ro-bind", first + 1)
    first_triplet = argv[first:first + 3]
    second_triplet = argv[second:second + 3]
    argv[first:first + 3] = second_triplet
    argv[second:second + 3] = first_triplet
    assert_policy_rejects(argv)


def test_rejects_environment_binding_drift():
    argv = valid_argv()
    i = argv.index("PYTHONPATH")
    argv[i + 1] = "/unexpected"
    assert_policy_rejects(argv)


def test_rejects_interpreter_invocation_drift():
    argv = valid_argv()
    i = argv.index("/usr/bin/python3.11")
    argv[i] = "/usr/bin/python3.12"
    assert_policy_rejects(argv)


def test_rejects_cli_argument_shape_drift():
    argv = valid_argv()
    i = argv.index("--run")
    argv[i] = "--runtime-dir"
    assert_policy_rejects(argv)


def test_rejects_config_bound_argv_digest_drift():
    config = copy.deepcopy(CONFIG)
    config["argv_digest"] = "0" * 64
    assert_policy_rejects(valid_argv(), config)


def test_rejects_config_bound_mount_digest_drift():
    config = copy.deepcopy(CONFIG)
    config["mount_policy_digest"] = "0" * 64
    assert_policy_rejects(valid_argv(), config)
```

- [ ] **Step 1: Add the mutation matrix tests only**

Do not change production code yet.

- [ ] **Step 2: Run the focused matrix honestly**

Run:

```bash
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0/unit/test_launcher_attestation.py -q
```

Expected on the current planning evidence: these mutation tests should already PASS because the current validator is fail-closed. Record them as **baseline characterization/regression GREEN**, not RED.

If any required mutation does not reject, that is a newly observed direct B1 behavior defect. Apply `superpowers:systematic-debugging`, retain the failing test as genuine RED, make the smallest launcher-policy correction, then rerun to GREEN before proceeding.

- [ ] **Step 3: Commit the durable B1 evidence**

The implementation memo must state which B1 tests were baseline GREEN and must not claim fabricated RED history.

---

## 5. T2 — B3 explicit final observed-digest -> transported-attestation join

**Files:**
- Modify: `src/gate0/launcher_attestation.py`
- Test: `tests/gate0/unit/test_launcher_attestation.py`

**Consumes:** `build_bwrap_argv()`, `validate_launch_policy()`, `SandboxAttestation`, config-bound approved digests.  
**Produces:** `prepare_validated_launch()` returning the exact final argv and exact transported attestation only after explicit three-way digest equality.

### Required interface

Add:

```python
def prepare_validated_launch(
    context: Mapping[str, object],
    sandbox_config: Mapping[str, object],
    *,
    binary_probe: Callable[[Path], tuple[str, str]],
) -> tuple[tuple[str, ...], Any]:
    ...
```

Narrowly change `build_launcher_attestation()` so the digests placed into the attestation are supplied from the observed validated policy result rather than independently recomputed as expected constants:

```python
def build_launcher_attestation(
    sandbox_config: Mapping[str, object],
    *,
    argv_digest: str,
    mount_policy_digest: str,
    binary_probe: Callable[[Path], tuple[str, str]],
) -> Any:
    ...
```

The minimal intended algorithm is:

```python
def prepare_validated_launch(context, sandbox_config, *, binary_probe):
    placeholder_argv = build_bwrap_argv(context, "ATTESTATION_JSON")
    observed_argv_digest, observed_mount_digest = validate_launch_policy(
        placeholder_argv, context, sandbox_config
    )

    attestation = build_launcher_attestation(
        sandbox_config,
        argv_digest=observed_argv_digest,
        mount_policy_digest=observed_mount_digest,
        binary_probe=binary_probe,
    )
    encoded = encode_attestation(attestation)
    final_argv = build_bwrap_argv(context, encoded)
    final_argv_digest, final_mount_digest = validate_launch_policy(
        final_argv, context, sandbox_config
    )

    if not (
        final_argv_digest
        == attestation.argv_digest
        == sandbox_config.get("argv_digest")
    ):
        raise ValueError("SANDBOX_ATTESTATION")
    if not (
        final_mount_digest
        == attestation.mount_policy_digest
        == sandbox_config.get("mount_policy_digest")
    ):
        raise ValueError("SANDBOX_ATTESTATION")

    return final_argv, attestation
```

Do not remove the existing exact-template and config-bound checks inside `validate_launch_policy()`; the new equality is the explicit final join required by CERT-B, not a replacement for those checks.

### TDD

- [ ] **Step 1: Write the B3 RED tests first**

Add a valid probe:

```python
def fake_binary_probe(path: Path) -> tuple[str, str]:
    return ("synthetic", "a" * 64)
```

Add:

```python
def test_prepare_validated_launch_binds_final_observed_digests_to_transported_attestation():
    final_argv, attestation = launcher.prepare_validated_launch(
        CONTEXT, CONFIG, binary_probe=fake_binary_probe
    )
    observed_argv, observed_mount = launcher.validate_launch_policy(
        final_argv, CONTEXT, CONFIG
    )
    assert observed_argv == attestation.argv_digest == CONFIG["argv_digest"]
    assert observed_mount == attestation.mount_policy_digest == CONFIG["mount_policy_digest"]


def test_prepare_validated_launch_rejects_attestation_digest_mismatch(monkeypatch):
    real_builder = launcher.build_launcher_attestation

    def bad_builder(*args, **kwargs):
        attestation = real_builder(*args, **kwargs)
        from dataclasses import replace
        return replace(attestation, argv_digest="f" * 64)

    monkeypatch.setattr(launcher, "build_launcher_attestation", bad_builder)
    with pytest.raises(ValueError, match="SANDBOX_ATTESTATION"):
        launcher.prepare_validated_launch(CONTEXT, CONFIG, binary_probe=fake_binary_probe)
```

- [ ] **Step 2: Run RED**

Run:

```bash
PYTHONPATH=src .venv-gate0/bin/python -m pytest \
  tests/gate0/unit/test_launcher_attestation.py::test_prepare_validated_launch_binds_final_observed_digests_to_transported_attestation \
  tests/gate0/unit/test_launcher_attestation.py::test_prepare_validated_launch_rejects_attestation_digest_mismatch -q
```

Expected RED on the current code: `prepare_validated_launch` does not exist / the explicit final three-way join is absent.

- [ ] **Step 3: Implement only the minimal B3 behavior above**

No config/schema/preflight/CLI change.

- [ ] **Step 4: Run focused GREEN**

Run the exact RED command again. Expected: both tests PASS.

- [ ] **Step 5: Run all launcher-focused tests**

```bash
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0/unit/test_launcher_attestation.py -q
```

Expected: PASS.

---

## 6. T3 — B2 injectable exec seam and same-last-validated-final-argv proof

**Files:**
- Modify: `src/gate0/launcher_attestation.py`
- Test: `tests/gate0/unit/test_launcher_attestation.py`

**Consumes:** `prepare_validated_launch()`.  
**Produces:** one injectable launch function whose exec boundary receives exactly the final argv returned by the validated preparation path.

### Required interface

Add:

```python
def launch(
    context: Mapping[str, object],
    sandbox_config: Mapping[str, object],
    *,
    binary_probe: Callable[[Path], tuple[str, str]],
    execv: Callable[[str, list[str]], object],
) -> None:
    final_argv, _attestation = prepare_validated_launch(
        context, sandbox_config, binary_probe=binary_probe
    )
    execv(final_argv[0], list(final_argv))
```

Refactor `main()` only enough to build `context`, config, and the real host `probe`, then call:

```python
launch(context, config, binary_probe=probe, execv=os.execv)
```

Do not reconstruct argv after `prepare_validated_launch()` returns.

### TDD

- [ ] **Step 1: Write the exec-identity RED test**

Use the real validator but record every validated argv and compare the final validation to the exec seam:

```python
def test_launch_execs_exact_last_validated_final_argv(monkeypatch):
    validated: list[tuple[str, ...]] = []
    executed: list[tuple[str, ...]] = []
    real_validate = launcher.validate_launch_policy

    def recording_validate(actual_argv, context, sandbox_config):
        result = real_validate(actual_argv, context, sandbox_config)
        validated.append(tuple(actual_argv))
        return result

    def fake_execv(path: str, argv: list[str]) -> None:
        assert path == argv[0]
        executed.append(tuple(argv))

    monkeypatch.setattr(launcher, "validate_launch_policy", recording_validate)
    launcher.launch(
        CONTEXT,
        CONFIG,
        binary_probe=fake_binary_probe,
        execv=fake_execv,
    )

    assert len(validated) >= 2
    assert executed == [validated[-1]]
```

- [ ] **Step 2: Run RED**

```bash
PYTHONPATH=src .venv-gate0/bin/python -m pytest \
  tests/gate0/unit/test_launcher_attestation.py::test_launch_execs_exact_last_validated_final_argv -q
```

Expected RED on current code: `launch` does not exist / current `main()` has no injectable exec seam.

- [ ] **Step 3: Implement the minimal `launch()` seam and refactor `main()`**

Keep production semantics fail-closed. Do not add a fallback path.

- [ ] **Step 4: Run GREEN**

Run the exact RED command again. Expected: PASS.

- [ ] **Step 5: Run focused launcher regression**

```bash
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0/unit/test_launcher_attestation.py tests/gate0/unit/test_config.py tests/gate0/integration/test_preflight_egress.py -q
```

Expected: PASS.

---

## 7. Deterministic integration verification

After T1/T2/T3 are integrated, run all commands from the same candidate state.

- [ ] **Full Gate-0 suite**

```bash
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0 -q
```

All tests must pass. Preserve all still-applicable historical behavior; the count may exceed 168 because this continuation adds tests.

- [ ] **Full static/synthetic verifier**

```bash
PYTHONPATH=src .venv-gate0/bin/python scripts/verify-gate0.py \
  --config --digests --schemas --artifact-count=13 \
  --repeatability --repeat-comparison-closure \
  --synthetic-only --deny-network --secrets --redaction \
  --prohibited-artifacts --no-provider
```

Expected: every requested check PASS.

- [ ] **Semantic candidate closure verifier**

```bash
PYTHONPATH=src .venv-gate0/bin/python scripts/verify-gate0.py \
  --candidate-root tests/gate0/fixtures/semantic-closure \
  --schemas --artifact-count=13 --foreign-keys --manifest-closure --synthetic-only
```

Expected: `schemas=PASS`, `artifact_count=13`, `foreign_keys=PASS`, `manifest_closure=PASS`, `synthetic_only=PASS`.

- [ ] **Static quality**

```bash
PYTHONPATH=src .venv-gate0/bin/python -m py_compile src/gate0/launcher_attestation.py
git diff --check
bash scripts/verify-workspace.sh
```

Expected: PASS, subject only to already-documented local workspace prerequisites unrelated to this candidate. Any unexpected failure enters `systematic-debugging`; do not waive a real candidate regression as environment noise without root-cause evidence.

- [ ] Freeze the exact integrated state as `CERTIFICATION_BASE_SHA` only after the focused/full commands above are green.

---

## 8. Fresh certification structure

Run three fresh review-only certifiers concurrently from exact `CERTIFICATION_BASE_SHA`.

### CERT-A — preservation/spec regression

Verify:

- no P0/R2/R3 reopening;
- existing ordered-stage enforcement still passes;
- semantic foreign-key/manifest closure still passes;
- no schema/config drift beyond approved unchanged values;
- exact 13-artifact contract remains intact.

Disposition: `PASS` or `NEEDS_WORK` with concrete blocker evidence.

### CERT-B — Amendment-1 primary certification

Must independently verify:

1. durable named tests exist for every B1 mutation class;
2. mutation tests actually exercise `validate_launch_policy()` and reject drift;
3. B2 exec-seam test proves the argv reaching `execv` equals the last successfully validated final argv;
4. B3 final observed argv digest equals transported attestation argv digest equals config-bound argv digest;
5. B3 final observed mount-policy digest equals transported attestation mount-policy digest equals config-bound mount-policy digest;
6. production `main()` uses the same preparation/launch path and does not reconstruct a second command after validation;
7. unavailable real Linux host execution remains `NOT_OBSERVED`, not upgraded to PASS.

Disposition: `PASS` or `NEEDS_WORK`.

### CERT-C — policy/security/scope

Verify:

- fail-closed bwrap/no-network path preserved;
- no provider/cloud/network fallback;
- no package/lockfile change;
- no source-media mutation;
- no real archive/media execution;
- no Gate 1–3 or Pilot-1 scope;
- no secret/prohibited artifact regression.

Disposition: `PASS` or `NEEDS_WORK`.

Union justified blockers once.

### New bounded remediation budget

If any certifier blocks:

1. persist the unioned blockers;
2. allow **one** whole-branch remediation generation restricted to those findings;
3. require TDD for every behavior change in that remediation;
4. rerun full deterministic integration verification;
5. freeze a new certification SHA;
6. run three fresh certifiers once more.

No second remediation generation is authorized by this plan. If any blocker remains after recertification, terminal disposition is `NEEDS_WORK`.

---

## 9. Closeout and evidence semantics

Terminal run evidence must distinguish:

```text
CERTIFIED_CANDIDATE_SHA = exact state certified
CLOSEOUT_HEAD_SHA = later receipt/ledger-only head, if any
REMOTE_DURABILITY = externally observed remote ref after non-force push/fetch
```

Do not self-attest an indefinitely recursive final bookkeeping SHA.

Before terminal completion:

```bash
git diff --check
bash scripts/verify-workspace.sh
# safe non-force push
bash scripts/verify-workspace.sh --require-pushed
```

Update `docs/gate0/implementation-receipt.md` with the newly certified candidate, actual fresh test/verifier evidence, remaining `NOT_OBSERVED` host facts, and terminal certifier dispositions. Do not update global `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`; independent reconciliation owns that after the run.

Terminal substantive verdict must be exactly one of:

```text
GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_COMPLETE
GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_NEEDS_WORK
```

and repository state must report exactly one of:

```text
SYNCED
SYNC_BLOCKED_<reason>
```

A `COMPLETE` verdict only closes synthetic Gate-0 implementation certification. It does not authorize real archive/media execution, model downloads, provider/cloud access, Gate 1–3, or Pilot 1 by itself. Pilot 1 remains blocked until an independent reconciliation confirms the fresh COMPLETE result and updates the repository-backed living handoff.

---

## 10. Stop conditions

Stop `NEEDS_WORK` rather than widening scope if any of the following occurs:

- a required fix needs schema, CLI, run-state, semantic-validator, or broader T00–T11 redesign not directly caused by the launcher dependency cone;
- the approved digest normalization contract becomes ambiguous or cannot be satisfied without changing its semantics;
- a package/dependency change appears necessary;
- a real host/runtime/network/provider dependency is required to prove synthetic behavior;
- the one new remediation generation is consumed and any certifier blocker remains;
- canonical main advances during execution with a conflicting change to the launcher/test dependency cone.

Use `systematic-debugging` before classifying an unexpected test failure as a design problem.

---

## 11. Self-review result

Spec coverage: B1/B2/B3, new bounded remediation budget, host `NOT_OBSERVED`, full regression/verifier, fresh certification, closeout semantics, and Pilot-1 block are all mapped to explicit tasks above.

Placeholder scan: no implementation `TBD`/`TODO` steps are permitted by this plan.

Type/interface consistency: `prepare_validated_launch()` returns `(final_argv, attestation)`; `launch()` consumes that exact path and injects only `binary_probe` and `execv`; existing `validate_launch_policy()` remains the policy-shape/config binding authority.

## Planning conclusion

No new architecture or contract ambiguity is present on the fresh repository evidence used for this plan. The remaining work is a bounded implementation-and-certification closure of already-approved Amendment-1 semantics.
