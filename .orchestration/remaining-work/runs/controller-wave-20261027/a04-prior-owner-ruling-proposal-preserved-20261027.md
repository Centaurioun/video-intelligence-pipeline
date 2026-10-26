# H3-A04 Fixed-Leaf / Primitive Producer Contract

**Version:** `h3-a04-leaf-producer-ruling-proposal.v1.0.0`

**Status:** `PROPOSED_OWNER_RULING — NOT_ADOPTED — IMPLEMENTATION_NOT_AUTHORIZED`

**Problem:** `H3-A04-LEAF-CONTRACT-01`

**Run/lane:** `VIP contract-closure wave 20261027 / Lane D`

**Base:** commit `02b7bb3b80aff301b657733155780b934fa70fba`; tree `a5f21ff40cd1e40e94a29be41a2f08a12ee82d08`

## Decision summary

**Owner choice remains open.** The available frozen contracts and the observed source do not select one non-conflicting meaning of “fixed measurement leaf.” This proposal does not silently revise the Frozen Core, successor spec, or implementation plan. It presents the smallest plausible interpretation and the exact competing choice that the Owner must resolve before H3-A04 resumes.

**Recommended minimal interpretation, contingent on Owner approval:** treat `_run_codesign_entitlements(application)` as the one fixed *signer-observation* leaf, not as the producer or returner of `N4ABoundaryPrimitive`. The single existing N4A boundary constructor then constructs the primitive once from the exact S1 digest/length and the exact successful observation stdout digest/length. To adopt this interpretation, the Owner must explicitly amend the Frozen Core phrase “fixed measurement leaf is the sole N4ABoundaryPrimitive producer” so that “measurement leaf” means the single in-boundary measurement-and-primitive-production sequence, with `_run_codesign_entitlements` named as its observation subleaf. Without that narrow wording ruling, this recommendation conflicts with the literal Frozen Core and is not executable authority.

The alternative is to make a named fixed leaf return the exact primitive. That requires specifying a callable and inputs that provide both S1 bytes (or its verified digest and length) and the signer observation; the current `_run_codesign_entitlements(application)` interface supplies neither renderer-input field. It therefore cannot be inferred from current evidence, and changing it would be a larger interface/ownership decision.

## Authority and immutable evidence

This is a documentary proposal in the H3-A04 lane’s permitted run directory only. It is not adoption, a contract delta, source-write authority, test-write authority, Task-6 readiness, or permission to execute build/sign/codesign or live Stage-B work. No tests were run because this lane is contract-only, the Frozen Core prohibits build/sign/codesign execution, and the two producer alternatives cannot be distinguished by a runtime test without first choosing the contract.

Evidence bound at the verified base:

| Source | Immutable binding | Relevant statement |
|---|---|---|
| H3-A04 Frozen Core | `.orchestration/remaining-work/prompts/H3-A04/core.md` at base | Fixed measurement leaf is sole primitive producer and executes once; no second primitive constructor or measurement path. |
| Successor spec | blob `d3d7a4611e375317e651049bceb345fe0d879744` | §2 says the fixed measurement leaf is sole producer of the five-field primitive and its exact returned object is forwarded unchanged; §3.3 assigns Task 6 the “single measured primitive.” |
| Successor Task-6 plan | blob `5770a349b2b052e201d9c49b78092cb41bb38d39` | Task 6 consumes an “unchanged fixed measurement leaf,” then captures/projects, constructs one handoff, and forbids a second primitive constructor; it never specifies the leaf’s callable, signature, or return type. |
| Task-4 post-Task-3 amendment | blob `bb2a6ccb28ce6a09f3e6aa2481f20faa54d63d96` | §3.2 says Task 6 supplies source and primitive from one verifier-owned flow; §9 leaves Task 6 responsible for obtaining one measured primitive and same-flow binding. It does not identify the producer callable. |
| Current boundary implementation | `src/gate0/feasibility/macos_stage_b_evidence_boundary.py`, blob `309fa7436d61ff3c48cd6f078a452fa8577bb82ce` | `measure_and_handoff_n4a` calls `_run_codesign_entitlements(application)` once, validates a `subprocess.CompletedProcess` and byte stdout, then constructs one `N4ABoundaryPrimitive` inline using S1 SHA-256/length and stdout SHA-256/length; it registers that exact primitive and passes it to projection/handoff/result. |
| Current S8 observation leaf | `src/gate0/feasibility/macos_stage_b_evidence_s8.py`, blob `fd2f08de9ffaa5cd38cd6f078a452fa85709b1e2`, lines 143–150 | `_run_codesign_entitlements(application) -> subprocess.CompletedProcess[bytes]` returns the `subprocess.run(...)` result directly; it does not return `.stdout` or a primitive. |
| Focused boundary tests | `tests/gate0/unit/test_evidence_boundary.py`, blob `9113a6ee14cb7f2a8b3235da74f86dee71690649` | Existing tests mock `_run_codesign_entitlements`, assert one call, and assert primitive/handoff aliases; they do not establish that the returned `CompletedProcess` is itself the primitive. |

The prior terminal analysis also found: no separate primitive-producing callable exists in the observed call path; registration validates exact identity only after a primitive exists; and current code constructs exactly one primitive. Those facts establish current behavior, not the intended ownership meaning of “leaf.”

## Competing readings and ruling boundary

| Reading | Producer/signature | Fit and conflict |
|---|---|---|
| **A — return-the-primitive leaf** | A named fixed measurement callable returns `N4ABoundaryPrimitive`; caller forwards that same object. | Literal reading of “sole producer” and “exact returned object.” No such callable/signature is identified by the plan or present in the observed path. `_run_codesign_entitlements` returns `subprocess.CompletedProcess[bytes]` directly from `subprocess.run`; the boundary validates its return code and `.stdout` bytes, then separately derives S1 and signer digest/length values. A conforming producer signature cannot be inferred here. |
| **B — observation leaf plus one boundary constructor** | `_run_codesign_entitlements(application) -> subprocess.CompletedProcess[bytes]` runs once; the existing boundary validates its successful return code and byte stdout, extracts stdout bytes, then derives the five-field primitive once from S1 and stdout; that exact primitive is forwarded. | Matches the observed path and the Task-6 plan’s ordering (“measurement leaf, then capture/project, constructs handoff”) with no second constructor. It requires the explicit Frozen Core terminology amendment stated above; without it, “leaf is sole producer” is violated literally. |

**Proposed disposition:** Keep `H3-A04-LEAF-CONTRACT-01` open until the Owner accepts B with the narrow terminology amendment or specifies A’s exact callable/signature/inputs/outputs and authorizes the required contract delta. No implementation may proceed on inference alone. The smallest viable clarification appears to be B, but only the Owner may resolve its conflict with the frozen sentence.

## Contract requirements after an Owner selects an option

These are the common requirements either ruling must preserve:

1. One invocation per `measure_and_handoff_n4a` flow of the selected fixed observation/measurement callable; no retry, second measurement route, or synthetic/fabricated measurement fields.
2. The primitive has exactly the existing five fields and meanings: `format`, `renderer_input_sha256`, `renderer_input_octets`, `signer_entitlements_sha256`, `signer_entitlements_octets`. Renderer values must derive from the exact accepted S1 bytes; signer values must derive from the exact successful byte observation. No guessed or placeholder values.
3. One exact primitive object is produced and all downstream consumers receive it unchanged: registration compatibility slot, Task-4 input, Task-5 projection input, `N4ASealHandoff.measured_primitive`, and `N4AProductionResult.primitive`. Require identity (`is`), not dataclass equality or a reconstructed equal value.
4. The same invocation’s exact registered transient application is retained by the source capture and becomes `handoff.source_application` and `result.transient_application`; the exact capability becomes `handoff.capability` and `result.seal_capability`. Preserve all three frozen result/handoff `is` aliases, capability registration, lifecycle identity, and Task-3 write-free capture/refusal/cleanup behavior.
5. Task 6 remains the sole owner of source↔primitive same-flow association. Task 3 remains unchanged and accepted; Task 4 preserves the supplied primitive/source identities without claiming to authenticate their origin.
6. No second primitive constructor, alternate measurement path, compatibility shim, optional/default handoff, wrapper that fabricates an observation, or duplicate primitive measurement is permitted.

## Six-cycle refinement

1. **Ownership and naming:** separated signer observation (`CompletedProcess`/stdout) from N4A primitive construction. The noun “measurement leaf” still has two contract readings; this is a true unresolved choice, not a test gap.
2. **Inputs and outputs:** the five-field primitive needs two paired observations: S1 bytes → digest+octet count, and successful signer stdout bytes → digest+octet count. The current signer helper alone cannot supply all four values.
3. **Cardinality and exactly-once:** retain one selected leaf invocation; the existing observed call count is one. Tests must instrument the selected callable and fail on a second construction or measurement path.
4. **Identity and lifecycle:** preserve one object from producer through registration, projection, handoff, and result. Value equality is insufficient; capability/application aliases and lifecycle binding remain exact-instance checks.
5. **Adversarial/failure behavior:** failed/nonzero/malformed signer observations refuse before a primitive is published; source capture/projection/handoff failures retain current refusal and cleanup behavior. No test may substitute fabricated bytes or infer physical evidence from a mock value.
6. **Scope and acceptance:** do not reopen Task 3 or Task 4, add a second parser/constructor, change schemas, or perform native build/sign/live execution. Contract selection precedes behavior tests; tests can verify a chosen contract but cannot select it.

## Later TDD acceptance matrix (only after Owner ruling and separate execution authority)

| Predicate | Required test behavior |
|---|---|
| Exact interface | Assert selected producer callable name, exact signature, accepted exact input types, and exact output type/shape. Under option B, explicitly assert `_run_codesign_entitlements` returns the successful `subprocess.CompletedProcess[bytes]` from `subprocess.run`; the boundary validates it and consumes `.stdout` as bytes, and the helper is not described as returning either stdout or the primitive. |
| One invocation | Instrument the selected leaf and assert exactly one invocation for a successful flow; inject failure and assert no retry/second route. |
| Primitive derivation | Use synthetic S1 and stdout bytes; assert the five exact field values against independently computed SHA-256 and byte counts. Reject nonzero return code, non-bytes stdout, empty/unavailable evidence where the existing contract requires nonempty bytes, and malformed input before publication. |
| One constructor / no shim | Instrument or statically inspect the authorized boundary and assert the primitive is constructed exactly once; reject any second constructor, compatibility branch, or alternate measurement path. |
| Same object through handoff | Assert registration slot primitive `is` projection input primitive `is` handoff primitive `is` result primitive; ensure equal-but-distinct primitive objects are not substituted. |
| Exact source and capability aliases | Assert `result.transient_application is handoff.source_application`, `result.seal_capability is handoff.capability`, and registered handoff referent `is handoff`; preserve lifecycle-token identity. |
| Task-3 preservation | Re-run existing descriptor-anchored source capture/refusal/cleanup and write-free lifecycle regressions as regression coverage; no new source acquisition or alternate provenance path. |
| Task-6 association | Pair source/primitive/capability/application values from separate invocations and assert fail-closed refusal without consuming or corrupting the live valid registration. |
| Result contract | Assert exact five-field `N4AProductionResult` field order/types and mandatory non-optional `n4b_handoff`; all existing construction sites transition atomically. |

The Frozen Core’s focused test names remain the initial acceptance hooks: `test_n4a_result_legacy_fields_and_additive_handoff_are_exact`, `test_successor_interface_manifest_matches_frozen_spec`, `test_n4a_boundary_returns_exact_primitive_capability_application_aliases`, `test_n4a_measurement_leaf_runs_once_and_same_object_enters_handoff`, and `test_n4a_boundary_has_no_second_primitive_constructor_or_measurement_path`. The later authorized implementation must also run the full prescribed boundary regression command. RED must be a behavioral assertion/API failure, never collection/import/environment failure.

## Bounded next task

Owner: choose **B** and explicitly narrow the Frozen Core’s “sole producer” phrase to the one-shot boundary measurement-and-primitive-production sequence with `_run_codesign_entitlements` as its observation subleaf; **or** choose **A** and provide the exact producer name/signature/input/output contract plus the necessary frozen-contract delta. Then have the contract owner publish a versioned adopted ruling and reconcile the affected Frozen Core/plan fingerprints. Only after that, issue a separate exact Task-6 execution grant. Until both steps are complete, keep H3-A04 parked; no source/test changes, commit, push, build/sign/codesign, or live Stage-B work follows from this proposal.
