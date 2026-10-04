# Independent Review: H3-A05 Tasks 7–8 Prebuild Audit

## Scope and evidence

Reviewed `audit.md` against A04 tree `ec8b12370f72d1dce351860e612614304987fb50`, successor spec blob `d3d7a4611e375317e651049bceb345fe0d879744`, plan blob `5770a349b2b052e201d9c49b78092cb41bb38d39`, and the H3-A05 core digest recorded in `owner-implementation-authorization.json`. Confirmed the supplied A04 object is a tree and matches its tree hash. Static review only; no tests run.

## Strengths

- Correctly distinguishes planned interfaces from absent A04 implementation and makes no RED/GREEN claim.
- Accurately maps the existing shared one-shot bit, legacy slot-5 reader, weakref handoff identity, and claim-before-content-validation ordering.
- Captures the Task 7 context seam (`seal_n4b(s7, handoff)` has no context argument while the claim helper requires one) and correctly keeps the registry/lock ownership in the boundary module.
- Task 8 oracle set covers exact parent, full inherited/additive tree comparison, committed-byte reread, self-reference, and refusal publication behavior.
- Minimal writer-path recommendation is defensible: Task 7's plan lists boundary as an allowed modified path, but the existing claim helper is already present; a boundary edit is conditional on a safe context adapter/signature seam. Task 8 lists only the seal module as product writer.

## Issues

### Critical

- **B path inventory is underspecified and stated inconsistently with the spec.** The audit calls the eight additions “flat, fixed projection path names” and enumerates root-level names such as `Info.plist`. Spec §3 requires the eight regular files beneath the existing generation-scoped flat `S9/` projection directory and says the repository’s already-frozen concrete generation prefix must remain unchanged. The audit must name or explicitly resolve that concrete prefix from the frozen predecessor/core and express the exact full paths under it. Otherwise Task 8's exact-tree oracle could accept a root-level tree or use a different generation path.

### Important

- **One required Task 7 RED oracle is missing.** The plan explicitly requires `test_n4b_succeeds_with_compatibility_slot_cleared`; the audit mentions clearing slot 5 inside `test_n4b_path_never_reads_compatibility_primitive_slot`, but does not retain the dedicated positive-success oracle as a separately named contract. Preserve the standalone required case and expected result (valid handoff still seals after slot 5 is cleared).
- **Task 7 test file ownership is incomplete in the task narrative.** The plan lists both `test_evidence_seal.py` and `test_evidence_boundary.py` as test paths; the audit says the seal test file is absent and describes the oracles but does not explicitly carry forward that Task 7 modifies boundary tests for cross-consumer behavior. Its minimal product writer path is acceptable, but task packet should retain both test paths.

### Minor

- The “exact B tree” list should state that these are additions below the concrete S9 generation prefix, not stand-alone repository-root paths. This is coupled to the critical inventory issue.
- The RED oracle table says the concurrent case should repeat enough schedules to exercise both winners; plan only requires a synchronized race allowing at most one success. This is a reasonable strengthening, but label it as supplemental design guidance rather than a plan requirement.

## Dismissed / out of scope

- No need to change `evidence_git.py` is consistent with Task 8's explicit Files block; the existing generic Git seam can be reused if compatible. A required helper/path delta should be raised before editing, as the audit says.
- Task 8 may leave unreachable content-addressed blobs after refusal if no B tree/commit/result is published; the audit appropriately distinguishes these from visible partial B publication, subject to any stricter plan clause.
- Do not run tests or classify existing A04 tests as GREEN in this review lane.

## Verdict

**NEEDS REVISION before the audit is treated as a fully executable Task 8 packet.** Resolve the full generation-scoped S9 paths and restore the dedicated cleared-slot positive oracle. The interface and ownership analysis is otherwise useful and aligned with the specified task order: Task 7 GREEN before Task 8 behavior changes; Task 8 oracle design may overlap Task 7 implementation.

## Review lane receipt

- Exact lane HEAD: `940ac4ec3f2404b0b999688a3ce12c1724382d40` (unchanged; no commit).
- Changed path: `docs/agent-runs/run-20261004-h3-a05-prebuild-oracle-audit/audit-review.md` only.
- Blocker status: no product blocker established; audit packet has one critical contract ambiguity and one required-oracle omission to reconcile before downstream Task 8 dispatch.

## Re-review disposition (updated primary audit)

Reviewed the revised primary `audit.md` against the same pinned A04 tree, successor spec, and plan. The original findings are retained above; their current status is:

- **S9 paths — CLOSED.** The audit now enumerates the exact eight `S9/...` paths and grounds the prefix in A04 `_IDENTITY_SOURCE_MEMBER_MAPPING["identity"] == "S9/identity.json"` together with spec §3's fixed S9 member directory. Its statement that no extra generation component or caller-selected prefix may be added is consistent with preserving that frozen concrete path.
- **Cleared-slot positive oracle — CLOSED.** The audit now includes the dedicated `test_n4b_succeeds_with_compatibility_slot_cleared` and asserts successful sealing from the handoff payload.
- **Task 7 test paths — CLOSED.** Both boundary and seal test paths are explicit in the revised task description.
- **Optional race schedules — CLOSED.** The audit now distinguishes winner-coverage repetitions as optional supplemental schedules, not a plan requirement.

No remaining material mismatch found in these reviewed points. **Revised verdict: ACCEPTABLE for the prebuild audit / Task 7–8 packet**, subject to the separately documented Task-7 exact-context resolution during implementation. Static review only; no tests run. Reviewer lane HEAD remains `940ac4ec3f2404b0b999688a3ce12c1724382d40`; changed path remains this memo only; no commit or push. Blocker status: none established by this review.
