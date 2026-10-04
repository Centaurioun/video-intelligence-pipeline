# H3-A04 same-invocation falsifier audit

## Result

**Disposition: `UNREACHABLE_BY_PUBLIC_API`.** No defect is confirmed. The suspected mixed-invocation counterexample requires a second exact registered application and a second live N4A capability under the same exact repository context. The candidate's ordinary API lifecycle permits one such N4A result per context/build-context/S1 lineage. A second public call is rejected as stale/consumed before it can produce another app, measurement, capability, or handoff. A fresh verified context creates a different registration token and fails the exact-context association checks. Constructing or registering alternate private lifecycle state would violate this audit's fixture constraints.

This is a structural reachability disposition grounded in the candidate source and the existing replay test. The focused runtime test could not be executed here: the prescribed `.venv-gate0/bin/pytest` and system `pytest` are absent. That limitation is recorded as `NOT_RUN`, not as a pass. No product/test files were changed and no counterexample was fabricated.

## Exact candidate

- Commit: `56e6b975840a067c9ee66e15086d24d1a660d78e`
- Tree: `ec8b12370f72d1dce351860e612614304987fb50`

## Public API model

- `verify_repository_context` creates and registers a new exact `VerifiedRepositoryContext`, with a fresh registration token, for a validated authority/evaluation pair (`src/gate0/feasibility/macos_stage_b_evidence_git.py:181-205`). Calling it again does not produce another handle for the *same context identity*.
- `resolve_anchored_s1` validates the anchor/context and creates a newly registered exact S1 handle (`macos_stage_b_evidence_anchor.py:226-245`). That operation alone does not make a second N4A transaction valid after the boundary has consumed the context.
- `measure_and_handoff_n4a` is the ordinary N4A producer. It validates context, S1 and build-context lineage; invokes the build; measures the signer observation once; registers one capability for the measured primitive; captures/projects the returned application's source; then binds and returns that exact handoff (`macos_stage_b_evidence_boundary.py:572-605`).
- `invoke_stage_b_build_app` is callable, but consumes the supplied build context, destination and signing identity when it produces its one registered transient application (`macos_stage_b_evidence_boundary.py:468-517`). A second invocation with those handles fails registration validation. The only build-context constructor in this module is private (`_create_verifier_owned_build_context`, lines 386-428) and establishes an exclusive `.stage-b-build` directory.
- `_bind_n4a_handoff`, `_claim_n4a_lifecycle`, `_register`, and `_create_verifier_owned_build_context` are underscore-private lifecycle machinery. Using them to manufacture another valid registered participant is outside the requested ordinary-public-call model.

## Lifecycle map

### Context

The first call to `measure_and_handoff_n4a` causes `_validate_n4a_lineage` to register the exact context in the boundary registry if not already present. On successful return, the boundary marks that context consumed together with the S1 handle (`macos_stage_b_evidence_boundary.py:520-542, 601-605`). A later call fails the consumed-record check at lines 523-533. Independently, `verify_repository_context` issues a fresh registration token for each context instance (`macos_stage_b_evidence_git.py:181-205`), and boundary registration checks use object identity for the context.

### S1 handle

`resolve_anchored_s1` binds the exact handle and frozen S1 artifact to the exact context (`macos_stage_b_evidence_anchor.py:226-255`). N4A validates that registration, then consumes the S1 record on success (`macos_stage_b_evidence_boundary.py:520-542, 601-605`). Re-resolving the anchor creates a distinct S1 handle; it does not restore the consumed context or build context.

### Build/app handle

The build context is validated before use. The successful build path marks the build context, sealed destination and signing identity used before it registers the one transient app (`macos_stage_b_evidence_boundary.py:468-517`). The build-context constructor also refuses an already existing build parent (`lines 403-418`). Thus the ordinary path cannot obtain a second same-context app by calling the builder twice.

### N4A invocation and handoff identity

The data model has separate lifecycle tokens on `N4ASealCapability` and `N4ATransientApplication`; there is no explicit shared invocation identifier in either record (`macos_stage_b_evidence_constants.py:96-103`). The ordinary `measure_and_handoff_n4a` function supplies the same app it built to the signer observation, source capture, projection, handoff construction and binding in one ordered call (`macos_stage_b_evidence_boundary.py:572-600`). `_bind_n4a_handoff` checks the exact registered capability, primitive, source app, shared context and generation (`lines 267-293`), and stores a weak reference to the exact handoff using the capability lifecycle token. A consumer claim requires that exact live registered handoff object (`lines 296-340`).

The code therefore does not encode a separately comparable N4A invocation ID in capability and app records. That is the shape that prompted the suspicion. However, the suspected cross-invocation pair cannot be assembled through valid ordinary public calls under the same exact context: the only public app-producing path consumes its build context on its first success, and the only ordinary capability producer simultaneously consumes context and S1. A second independently verified context is rejected by exact context identity/registration-token checks before it can serve as the same-context counterexample.

## Valid-fixture attempt

The strongest proposed case was: obtain valid N4A result A and result B, then pair A's exact capability and primitive with B's exact app/projection while changing no other association. Its prerequisite fixture cannot be constructed by ordinary public calls:

1. The first valid `measure_and_handoff_n4a(S1, S2, build_context)` returns one result and consumes context, S1, build context, destination and signing identity.
2. Repeating the call with those values is an invalid replay, not a second valid invocation. The existing test `test_destination_absent_before_build_and_same_after_checkpoint` asserts that the replay raises `EvidenceDagError` and that the build call count remains one (`tests/gate0/unit/test_evidence_boundary.py:765-790`).
3. Making a second `VerifiedRepositoryContext` yields a different context object/registration token. Pairing its app with result A's capability is a cross-context fixture, which the candidate explicitly rejects in `_bind_n4a_handoff` (`macos_stage_b_evidence_boundary.py:275-289`).
4. Obtaining a second app from the first context via the public builder is blocked because that builder consumes its build-context handles (`lines 468-517`). Creating/altering registry records or lifecycle tokens to bypass these guards would be private-state forgery and is excluded.

No `VALID_REPRODUCER` exists under the required constraints. No handoff claim or seal was attempted with invalid or forged state. No repair is authorized or proposed.

## Verification record

- Exact candidate and tree: verified with Git object queries.
- Focused command attempted: `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_boundary.py::test_destination_absent_before_build_and_same_after_checkpoint`.
- Result: `NOT_RUN`; `.venv-gate0/bin/pytest` does not exist. `python3 -c 'import pytest'` also returned `ModuleNotFoundError`. No packages were installed.
- Static source path: traced as cited above, including the existing replay assertion.
- Changes to product/test files: none.

## Disposition fields

- `VALID_REPRODUCER`: `null` (no valid public-API counterexample could be assembled).
- `DISPOSITION`: `UNREACHABLE_BY_PUBLIC_API`.
- `OWNING_PATH`: none; no defect confirmed. The relevant source boundary remains `src/gate0/feasibility/macos_stage_b_evidence_boundary.py`.
- `REPAIR_REQUIRED`: `false`.
- `PROBLEMS`: none created.
