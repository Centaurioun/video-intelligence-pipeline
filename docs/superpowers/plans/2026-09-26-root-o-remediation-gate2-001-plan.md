# Root-O Gate-2 001 Remediation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make Gate-2 workload evidence fail-closed at both producer and independent verifier boundaries so schema-complete but semantically forged workloads cannot be published or certified.

**Architecture:** Preserve the dependency-free Gate-2 design. Producer-side validation may reuse existing workload constants/derivation where appropriate, but the verifier must independently validate and re-derive the workload contract without importing producer validation logic. The shipped workload schema remains read-only; enforcement is repaired in runtime code.

**Tech Stack:** Python 3.14 project venv, pytest, stdlib-only runtime validation.

**Spec:** `docs/superpowers/specs/2026-09-26-root-o-remediation-package-v1-design.md`

## Global Constraints

- Base SHA: `458960a855800ff915a7ab26f7f511f6dcfbf557`.
- Root id: `root-o-remediation-gate2-001`.
- Writable product paths:
  - `src/gate2/artifacts.py`
  - `src/gate2/verify.py`
  - `src/gate2/workload.py` only if required for producer-side alignment.
- Writable tests:
  - `tests/gate2/unit/test_artifacts.py`
  - `tests/gate2/unit/test_workload.py`
  - `tests/gate2/integration/test_bundle_verifier.py`
- `schemas/gate2/workload.json` is read-only.
- No `jsonschema` or new dependency.
- `PROB-ROOT-O-007` is out of blocking scope unless implementation proves an inseparable invariant; do not opportunistically edit recovery/contracts.
- TDD is mandatory.
- No main mutation, Gate promotion, provider/model activity, downloads, protected media, production export, destructive Git, or force push.

## Review Focus

- A key-complete workload with `sources=[]` must fail at producer and verifier.
- Forged but syntactically valid 64-hex workload/identity digests must fail.
- Producer and verifier must not share one validation implementation.
- Cross-field facts duplicated from sealed preregistration must not drift silently.
- Existing valid workload documents must remain accepted byte-for-byte where the contract is unchanged.

---

### Task 1: Encode the current exploit as RED tests

**Files:**
- Modify: `tests/gate2/unit/test_artifacts.py`
- Modify: `tests/gate2/integration/test_bundle_verifier.py`

- [ ] **Step 1: Add producer-boundary RED**

Using an otherwise valid fixture workload, mutate one semantic field while preserving the complete key set and canonical JSON shape.

Minimum cases:
- `sources=[]`;
- `generator=""`;
- `dimension_bounds={}`;
- undeclared `scenario`;
- forged `identity_digest`;
- forged `workload_digest`.

Assert `write_bundle` refuses before governed bundle publication.

- [ ] **Step 2: Run producer RED**

Expected: current producer accepts at least the Root-O reproduced cases.

- [ ] **Step 3: Add verifier-boundary RED**

Create or mutate a canonical bundle so member digests/manifest bytes are internally consistent but workload semantics are invalid.

Assert `verify_bundle` returns invalid with a typed workload refusal and never `NO_DEFICIT_OBSERVED` as valid.

- [ ] **Step 4: Run verifier RED**

Expected: the Root-O reproducer remains accepted before implementation.

### Task 2: Define producer-side strict workload validation

**Files:**
- Modify: `src/gate2/artifacts.py`
- Optionally modify: `src/gate2/workload.py`
- Test: `tests/gate2/unit/test_artifacts.py`
- Test: `tests/gate2/unit/test_workload.py`

**Interfaces:**
- Produces: one producer-side workload document validator/refusal path.
- Does not produce an API imported by `gate2.verify`.

- [ ] **Step 1: Validate the closed top-level workload contract**

Require exact key set and trusted schema version.

- [ ] **Step 2: Validate scalar contract**

At minimum:
- non-empty workload/generator/generator_version/scenario identifiers;
- nonnegative integer seed;
- `scope == "synthetic_local"`;
- valid digest lexical form.

- [ ] **Step 3: Validate structured contract**

Require closed/non-empty structures and canonical field sets for:
- dimension bounds;
- parameters;
- sampling;
- generation;
- sources;
- vectors;
- queries;
- observations.

Apply the shipped schema's type/cardinality/enum/const constraints for the canonical document.

- [ ] **Step 4: Re-derive producer workload integrity**

Use the existing workload generation/document semantics where possible to verify:
- source/vector/query cardinality and dimensions agree with declared parameters/generation;
- identity/workload digest values correspond to the canonical workload derivation rather than merely matching a regex;
- duplicated generator/scenario/version facts are internally consistent.

Do not invent new scientific constraints beyond the existing workload contract.

- [ ] **Step 5: Verify producer GREEN**

Run focused producer/workload tests. Require 0 failed/errors.

### Task 3: Implement an independent verifier-side re-derivation

**Files:**
- Modify: `src/gate2/verify.py`
- Test: `tests/gate2/integration/test_bundle_verifier.py`

**Interfaces:**
- Consumes: decoded `workload.json` plus sealed preregistration already independently parsed by verifier.
- Produces: typed verifier failures; no producer imports.

- [ ] **Step 1: Expand `_validate_workload` independently**

Do not import the producer validator from `artifacts.py` or `workload.py`.

Validate the same closed document semantics from verifier-owned literals/helpers.

- [ ] **Step 2: Bind duplicated frozen facts to preregistration**

Where workload and sealed preregistration declare the same run/generator/scenario/dimension facts, require exact agreement under the existing architecture contract.

- [ ] **Step 3: Independently re-derive digest/integrity facts**

Do not accept `identity_digest` or `workload_digest` solely because they are lowercase 64-hex.

- [ ] **Step 4: Verify adversarial GREEN**

Every RED mutation from Task 1 must be refused with deterministic failure codes.

- [ ] **Step 5: Add producer/verifier independence oracle**

Add a structural test proving verifier does not import/call producer-side workload validation.

### Task 4: Regression and falsification

**Files:** Read-only outside authorized product/test paths.

- [ ] **Step 1: Run all Gate-2 tests**

```bash
PYTHONPATH=src:experiments:. /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest   tests/gate2 -q -p no:cacheprovider
```

Expected: 0 failed/errors.

- [ ] **Step 2: Re-run the original Root-O exploit**

Required result:
- producer refuses invalid workload, or verifier refuses a manually constructed canonical invalid bundle;
- no valid/NO_DEFICIT outcome for the forged workload.

- [ ] **Step 3: Run Gate-2 adjacent regression**

Run persistent-local-index and VIP-FVS sanctioned suites needed to prove no cross-root regression. Do not fix unrelated debt.

- [ ] **Step 4: Run K digest**

Require exact:
`ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18`

### Task 5: Fresh review and durable handoff

- [ ] **Step 1: Request fresh code review**

Reviewer attacks schema/runtime drift, forged digests, coordinated mutations, producer/verifier coupling, and accidental expansion into PROB-ROOT-O-007.

- [ ] **Step 2: Re-run full focused verification after review**

No completion claim from pre-review runs.

- [ ] **Step 3: Audit changed paths**

Require all product/test mutations inside authorized exact paths; schema unchanged.

- [ ] **Step 4: Push non-force and fetch back**

Require local == remote.

- [ ] **Step 5: Terminal state**

Success:
`ROOT_O_REMEDIATION_GATE2_001_COMPLETE`

Otherwise preserve evidence and return exact blocker.
