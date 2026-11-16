# RS-01 Authoritative Refinement Scope Extraction — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Here the one-PR GitHub writer performs bounded steps and requires independent review and local full-suite execution before merge.

**Goal:** Isolate the post-adapter authoritative refinement scope/timebase validation from `prepare_real_source` without changing runtime/public behavior.

**Architecture:** Keep source authorization, snapshot, measured probe, retrieval, adapter call and persistence in the existing orchestrator. Extract only the contiguous evidence/scope/timebase guard into a pure, module-local helper taking the current measured record, selected probe, and already computed source PTS interval.

**Tech Stack:** Python 3.11/3.14; pytest; synthetic fixtures; GitHub Actions and CodeScene PR delta.

**Spec:** [RS-01 scoped design](../specs/2026-11-16-rs01-authoritative-refinement-scope-refactor.md).

## Global Constraints

- Working base `main@c72786ddf112576589e66219da7de4915b44e21b`; branch `refactor/rs01-authoritative-refinement-scope-20261116`.
- Do not modify PR #215/#227 source/test paths, source snapshots, source media, model/provider runtime, CodeScene settings or canonical main.
- Preserve exact error/refusal codes and precedence, original query/source/authorization validation and before-write Gate-3 digest validation.
- Only build synthetic tests and evidence; independent Mac full-suite run required before Owner integration review.

## Review Focus

1. Exact `MEASURED` evidence class and exact built-in type (not malicious subclasses).
2. Source revision/stream/digest and PTS endpoints reject non-identical claims.
3. Measured rational timebase must be present and match the probe.
4. Call/side-effect and refusal order must not change; no artifact before all checks.
5. Unauthorized or mutated source must still fail closed; direct tests do not replace full service regression.

---

### Task 1: Characterize scope/timebase gate (RED)

**Files:**
- Modify: `tests/vip_fvs/unit/test_real_source_service.py`.
- Preserve: `src/vip_fvs/real_source_service.py` unchanged in this commit.

1. Add a small factory for valid measured `authoritative` fields and `RealSourceProbeBinding`-compatible test input.
2. Add parameterized direct helper tests: valid, each refusal, strict str/bool, invalid timebase, precedence.
3. Execute `PYTHONPATH=src:experiments:scripts python -m pytest -q tests/vip_fvs/unit/test_real_source_service.py -k verified_authoritative_refinement_scope`.
4. Confirm **expected RED because the new helper does not exist**; if local execution is unavailable, record that instead of claiming a RED test run.
5. Commit the test-only changes separately. Never write production code before tests.

### Task 2: Extract validation (GREEN)

**Files:**
- Modify: `src/vip_fvs/real_source_service.py`.

1. Insert helper immediately before `prepare_real_source`.
2. Move the original evidence-class/scope/digest/interval/timebase validation block byte-semantically into the helper; return class and normalized timebase.
3. Replace the old block with `authoritative_evidence_class, tb = _verified_authoritative_refinement_scope(authoritative, probe, source_pts)`.
4. Preserve every later reference and ordering of all writes.
5. Execute the direct unit suite and integration suite on a clean isolated local checkout where available; document missing execution explicitly.
6. Commit implementation independently.

### Task 3: Verify and repair (review before Owner merge)

**Files:** no broad change without evidence.

1. Check exact PR file diff, `git diff --check`, source parse and installed optional lint tools.
2. Inspect actual GitHub Actions 3.11/3.14 and CodeScene delta for final SHA; no quality suppression.
3. Request independent code review; fix only demonstrated important defects after systematic debugging.
4. Require Codex Mac direct service unit/integration tests (the hosted synthetic smoke selects only one named service test), plus current supported repository workspace verifier.
5. Keep PR **DRAFT** and **UNMERGED** until independent local checks, semantic review and an explicit Owner merge authorization.

**Definition of done:** matching result/refusal/order contracts with direct synthetic verification and a non-regressing CodeScene delta. Code Health alone never proves equivalence.
