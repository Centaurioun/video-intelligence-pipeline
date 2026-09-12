# Issue #13 Residual Closure — Amendment 1: Launcher Evidence Binding

**Status:** APPROVED — normative amendment to the Issue #13 residual-closure implementation plan; Goal preparation is permitted, execution is not started by this document.  
**Date:** 2026-09-12  
**Planning branch:** `planning/superpowers-orchestration-v2`  
**Base plan:** `docs/superpowers/plans/2026-09-12-gate0-residual-synthetic-certification-closure.md`  
**Base plan blob SHA:** `7db42f3cad4cf48c8ae957641e3769f556d95021`  
**Canonical code anchor rechecked:** `main@b8a05cc2fce21a4c7c48d68d54f1deff0c341c75`

## 1. Purpose

This amendment tightens only the evidence binding for the already-approved launcher policy digests in base-plan Section 4 and packet `R1A-ATTEST`.

It is **not** a new architecture decision, a new Gate, a new result artifact, a new scheduler, or an expansion of Issue #13 scope.

All other dependency structure, write ownership, TDD rules, review/certification boundaries, stop conditions, and COMPLETE/NEEDS_WORK semantics from the base plan remain unchanged.

The governing plan set for Issue #13 is therefore:

1. base plan blob `7db42f3cad4cf48c8ae957641e3769f556d95021`;
2. this Amendment 1;
3. explicit current user authorization at execution time.

Where this amendment conflicts with base-plan Section 4 or `R1A-ATTEST`, this amendment wins narrowly for launcher argv/mount-policy construction, normalization, digest derivation, validation, and execution binding.

---

## 2. Approved canonical digest values

The following config-bound policy-shape digests are approved:

```text
argv_digest =
5034e67ec47676b9dcb85dfa9595cc91a2687a1bdea0f8a4d776f77a80e0fa8e

mount_policy_digest =
63640c6d0ca8685a3ddbcb059e493db50f90fa4da1f686756f98008b28bbd739
```

They remain **normalized launcher-policy-shape digests**, not host/run identity digests.

Host-specific:

- bwrap version;
- bwrap binary digest;
- Python version;
- Python binary digest

remain separate observed attestation fields and may remain `NOT_OBSERVED` when the required host is unavailable.

---

## 3. Approved logical normalization vocabulary

Only these run-specific/logically variable values may be replaced by logical tokens during launcher-policy normalization:

```text
REPO_ROOT
INPUT_ROOT
OUTPUT_ROOT
RUN_DIR
RUN_ID
STAGE
ATTESTATION_JSON
```

No other flag, argument, mount mode, mount order, environment variable name, environment value, interpreter path, module name, CLI option name, or CLI option order may be normalized away.

Normalization must be positional/structural and fail closed on an unexpected shape. Do not implement broad global string substitution that could accidentally normalize a semantically different command.

---

## 4. Approved ARGV_TEMPLATE

The approved normalized actual argv must equal this ordered tuple exactly:

```python
ARGV_TEMPLATE = (
    "/usr/bin/bwrap",
    "--die-with-parent",
    "--unshare-net",
    "--clearenv",
    "--ro-bind", "REPO_ROOT", "REPO_ROOT",
    "--ro-bind", "INPUT_ROOT", "INPUT_ROOT",
    "--bind", "OUTPUT_ROOT", "OUTPUT_ROOT",
    "--dev", "/dev",
    "--proc", "/proc",
    "--ro-bind", "/usr", "/usr",
    "--ro-bind", "/lib", "/lib",
    "--ro-bind", "/lib64", "/lib64",
    "--ro-bind", "/etc/ld.so.cache", "/etc/ld.so.cache",
    "--chdir", "REPO_ROOT",
    "--setenv", "PATH", "/usr/bin:/bin",
    "--setenv", "PYTHONNOUSERSITE", "1",
    "--setenv", "PYTHONPATH", "REPO_ROOT/src",
    "--setenv", "GATE0_CHILD_NETWORK_SENTINEL", "1",
    "--setenv", "GATE0_SANDBOX_ATTESTATION_JSON", "ATTESTATION_JSON",
    "--", "/usr/bin/python3.11", "-m", "gate0.cli", "STAGE",
    "--run", "RUN_DIR",
    "--config", "config/gate0/default.json",
    "--input-root", "INPUT_ROOT",
    "--output-root", "OUTPUT_ROOT",
    "--run-id", "RUN_ID",
)
```

Under the repository's current `gate0.identity.digest_json()` / canonical JSON rules:

```text
digest_json(ARGV_TEMPLATE)
= 5034e67ec47676b9dcb85dfa9595cc91a2687a1bdea0f8a4d776f77a80e0fa8e
```

---

## 5. Approved MOUNT_POLICY

The normalized mount sequence must equal this ordered tuple exactly:

```python
MOUNT_POLICY = (
    {"mode": "ro", "source": "REPO_ROOT", "target": "REPO_ROOT"},
    {"mode": "ro", "source": "INPUT_ROOT", "target": "INPUT_ROOT"},
    {"mode": "rw", "source": "OUTPUT_ROOT", "target": "OUTPUT_ROOT"},
    {"mode": "dev", "target": "/dev"},
    {"mode": "proc", "target": "/proc"},
    {"mode": "ro", "source": "/usr", "target": "/usr"},
    {"mode": "ro", "source": "/lib", "target": "/lib"},
    {"mode": "ro", "source": "/lib64", "target": "/lib64"},
    {"mode": "ro", "source": "/etc/ld.so.cache", "target": "/etc/ld.so.cache"},
)
```

Under the same repository canonicalization:

```text
digest_json(MOUNT_POLICY)
= 63640c6d0ca8685a3ddbcb059e493db50f90fa4da1f686756f98008b28bbd739
```

---

## 6. Normative evidence-binding rule

The implementation must not emit approved digest constants independently of the command that is actually going to be executed.

For every launcher invocation eligible to proceed:

1. construct the **actual final bwrap argv** from the real run inputs and the planned attestation transport;
2. derive the ordered **actual mount sequence** from that same actual argv representation;
3. normalize only the seven approved logical values listed in Section 3;
4. require:

```text
normalized_actual_argv == ARGV_TEMPLATE
normalized_actual_mount_policy == MOUNT_POLICY
```

exactly, including ordering;
5. compute:

```text
observed_argv_digest = digest_json(normalized_actual_argv)
observed_mount_policy_digest = digest_json(normalized_actual_mount_policy)
```

6. require:

```text
observed_argv_digest == config.sandbox.argv_digest
observed_mount_policy_digest == config.sandbox.mount_policy_digest
```

and therefore, for the approved configuration, exact equality to the two approved digest values;
7. bind those observed normalized digests into the `SandboxAttestation` transported to the child;
8. execute **the same validated final argv** that produced those observations.

If any equality or structural parse fails, emit/funnel the existing `SANDBOX_ATTESTATION` prerequisite failure and exit 20. Do not silently recompute a new acceptable policy digest from a changed launcher shape.

---

## 7. Single source of truth — approved minimal implementation shape

The earlier base-plan shell-wiring text is narrowed as follows.

### 7.1 Shell remains a thin fail-closed entrypoint

`scripts/gate0-run.sh` may retain responsibility for:

- deriving `REPO_ROOT`, `INPUT_ROOT`, `OUTPUT_ROOT`, `RUN_ID`, `RUN_DIR`, and `STAGE`;
- required-value checks;
- early executable presence checks;
- invoking the repository launcher helper with `PYTHONPATH="$REPO_ROOT/src"` so the helper is importable on the host.

It must **not** separately maintain an independent full bwrap argument list after Amendment 1 is implemented.

### 7.2 Launcher helper owns materialization and final exec

`src/gate0/launcher_attestation.py` is the single authority for:

- actual ordered bwrap argv materialization;
- mount-sequence derivation from that argv;
- approved logical normalization;
- exact ARGV_TEMPLATE / MOUNT_POLICY equality checks;
- normalized digest computation;
- config-bound digest checks;
- host binary/version observation when available;
- canonical attestation encoding;
- insertion of the resulting attestation JSON into the child environment binding;
- final `os.execv()`/equivalent handoff to `/usr/bin/bwrap` using the **same validated argv**.

No `jq`, package, service, second launcher DSL, or new result artifact is introduced.

### 7.3 Attestation self-reference is handled by a two-pass materialization, not by disconnecting evidence

Because the final argv carries `GATE0_SANDBOX_ATTESTATION_JSON` and that JSON contains `argv_digest`, use this bounded sequence:

1. materialize an argv candidate through the same builder with a reserved internal attestation placeholder;
2. normalize and validate that candidate against `ARGV_TEMPLATE` / `MOUNT_POLICY` to obtain the policy-shape digests needed to form the attestation;
3. build canonical `SandboxAttestation` using those digests plus observed/synthetic binary identity evidence;
4. encode the attestation;
5. rematerialize the **final actual argv** through the same builder with that exact encoded attestation value;
6. normalize the final actual argv again;
7. derive its final actual mount sequence again;
8. require exact equality to both approved templates;
9. recompute both observed normalized digests from the final actual representations;
10. require those final observed digests to equal both the attestation fields and config-bound expected digests;
11. immediately pass that same final argv to the exec boundary.

Only the second/final validation is sufficient evidence for execution. The first pass exists solely to break the benign attestation-value self-reference.

Do not attest the placeholder argv as the executed argv.

---

## 8. Required R1 API amendment

The base-plan examples `expected_argv_digest()` and `expected_mount_policy_digest()` must not be implemented as free-floating functions that merely return accepted constants and are then treated as runtime evidence.

The R1 production surface should instead expose a small set of behavior-oriented primitives, names may vary if semantics are identical:

```python
def build_bwrap_argv(context, attestation_json: str) -> tuple[str, ...]: ...
def normalize_actual_argv(actual_argv, context) -> tuple[str, ...]: ...
def derive_normalized_mount_policy(actual_argv, context) -> tuple[dict[str, str], ...]: ...
def validate_launch_policy(actual_argv, context, sandbox_config) -> tuple[str, str]: ...
def build_launcher_attestation(...): ...
def encode_attestation(...): ...
def decode_attestation(...): ...
def sentinel_ledger_events(...): ...
```

`validate_launch_policy()` must derive both returned digests from the supplied actual argv/mount representation after normalization and exact-template validation.

Approved template constants remain **expected contract fixtures**. They are not substitutes for observing the actual materialized command.

---

## 9. Mandatory RED tests added to R1A-ATTEST

In addition to the base-plan R1 tests, add explicit RED tests showing that meaningful launcher drift invalidates attestation/template validation.

At minimum cover these independent mutation classes:

### 9.1 Launcher security/control flag

Starting from a valid materialized actual argv, mutate a meaningful bwrap flag, for example remove or change `--unshare-net`.

Expected result: `validate_launch_policy()` rejects; the approved digest is not emitted as a successful observation.

### 9.2 Mount mode

Change one approved `--ro-bind` to `--bind` or vice versa.

Expected result: normalized argv and/or derived mount policy no longer equals the approved contract; validation rejects.

### 9.3 Mount order

Reorder two otherwise valid mount entries.

Expected result: validation rejects. Mount order is part of the approved policy shape.

### 9.4 Environment binding

Change a meaningful child environment binding, for example:

```text
PYTHONPATH=REPO_ROOT/src
```

to a different value, remove the binding, rename the variable, or move it into an unapproved argument shape.

Expected result: validation rejects.

### 9.5 Interpreter invocation

Change:

```text
/usr/bin/python3.11 -m gate0.cli
```

to a different interpreter path, module, or invocation shape.

Expected result: validation rejects.

### 9.6 CLI argument shape

Remove, rename, reorder, or semantically alter one of:

```text
STAGE
--run RUN_DIR
--config config/gate0/default.json
--input-root INPUT_ROOT
--output-root OUTPUT_ROOT
--run-id RUN_ID
```

Expected result: validation rejects.

### 9.7 Exec-binding identity

Add a test around the launcher helper's exec seam proving that the argv supplied to the exec boundary is the exact final argv returned by the validated materialization path, not a separately reconstructed sequence.

An injectable exec function is acceptable for synthetic testing if it only observes the final argv and does not alter production policy meaning.

### 9.8 Config mismatch

With otherwise valid actual argv/mount policy, mutate either config-bound expected digest.

Expected result: validation rejects before exec.

---

## 10. Revised R1 RED / GREEN evidence expectations

R1 RED evidence must show failures for both missing implementation and drift-detection behavior.

Focused RED command remains:

```bash
PYTHONPATH=src .venv-gate0/bin/python -m pytest \
  tests/gate0/unit/test_config.py \
  tests/gate0/integration/test_preflight_egress.py -q
```

If the executor places launcher-policy unit cases in a new dedicated test file, that file must be included explicitly in the focused RED/GREEN command and receive an exclusive R1 write path before dispatch. Do not silently create an overlapping test owner.

GREEN is not established merely because the two approved constants appear in config or code. GREEN requires:

- valid actual argv -> exact normalized template -> approved observed digest;
- valid actual mount sequence -> exact normalized mount policy -> approved observed digest;
- config equality;
- attestation binding;
- same-final-argv exec binding;
- every mutation class above failing closed.

The existing full Gate-0 regression and `git diff --check` requirements remain unchanged.

---

## 11. Certification amendment

### CERT-A

In addition to existing scope, verify that the contract has one execution-binding authority and that approved launcher/mount template constants are validation targets rather than independent runtime evidence producers.

### CERT-B

Must independently establish from code/tests that:

1. the final actual argv is materialized before execution;
2. normalization is limited to the seven approved logical values;
3. final normalized argv equals `ARGV_TEMPLATE` exactly;
4. final derived normalized mount sequence equals `MOUNT_POLICY` exactly;
5. both digests are computed from those final normalized actual representations;
6. both equal config-bound expected digests;
7. the attestation carries those observed values;
8. the same validated final argv reaches the exec boundary;
9. mutation tests cover flag, mount mode/order, environment, interpreter, CLI shape, and config-digest drift;
10. unavailable real bwrap/Python host execution remains `NOT_OBSERVED` when unavailable.

### CERT-C

No new scope. It continues to verify no network/provider/package/archive side effect and correct fail-closed evidence handling.

---

## 12. Compact consistency check

One compact consistency pass was performed against the approved plan and current canonical launcher.

### 12.1 Digest recomputation

Using the repository's current canonical JSON semantics (`sort_keys=True`, compact separators, UTF-8, SHA-256; tuples encoded as JSON arrays), recomputation produced exactly:

```text
ARGV_TEMPLATE
5034e67ec47676b9dcb85dfa9595cc91a2687a1bdea0f8a4d776f77a80e0fa8e

MOUNT_POLICY
63640c6d0ca8685a3ddbcb059e493db50f90fa4da1f686756f98008b28bbd739
```

No digest change is required.

### 12.2 Current launcher alignment

Current canonical `scripts/gate0-run.sh` at `main@b8a05cc2...` already contains the same fundamental ordered bwrap control/mount shape:

- `--die-with-parent`;
- `--unshare-net`;
- `--clearenv`;
- repository/input read-only binds;
- output writable bind;
- `/dev`, `/proc`, `/usr`, `/lib`, `/lib64`, `/etc/ld.so.cache`;
- `--chdir REPO_ROOT`;
- PATH and `PYTHONNOUSERSITE`;
- child sentinel;
- `/usr/bin/python3.11 -m gate0.cli STAGE` plus run/config/input/output/run-id args.

The approved base plan adds the two missing child bindings required by the intended implementation:

- `PYTHONPATH=REPO_ROOT/src`;
- `GATE0_SANDBOX_ATTESTATION_JSON=ATTESTATION_JSON`.

Amendment 1 does not change those approved semantics. It only requires them to be derived from and validated against the actual final argv that is subsequently executed.

### 12.3 No new shared-writer conflict

The amendment remains entirely within existing `R1A-ATTEST` ownership plus its already-planned config/test paths. It does not require R2, R3, P0, or I1 ownership changes.

If a dedicated R1 launcher-policy test file is created, it belongs exclusively to R1 and must be declared before Wave-1 dispatch.

### 12.4 Dependency graph unchanged

The approved DAG remains:

```text
P0 -> {R1A, R2A, R3A in parallel}
R1A + R2A -> I1
R3A independent until integration boundary
all accepted -> deterministic verification -> three parallel certifiers
```

No additional serialization barrier is introduced.

### 12.5 Scope unchanged

Still forbidden:

- package/dependency changes;
- network/provider/cloud calls;
- model downloads;
- real archive/media execution;
- Gate 1–3 execution;
- source mutation;
- Pilot 1;
- production promotion.

---

## 13. Approval / transition state

After explicit user approval of:

- the base Issue #13 residual-closure plan;
- the two canonical digest values;
- the logical-token normalization approach;
- this actual-command evidence-binding amendment;

the plan state is:

`ISSUE13_RESIDUAL_CLOSURE_PLAN_APPROVED_FOR_GOAL_PREPARATION`

No unresolved architecture or contract-design ambiguity remains that blocks preparing the Codex execution Goal.

This approval does **not** execute the Goal. Actual Issue #13 implementation begins only after a later explicit user instruction activates the prepared execution Goal.
