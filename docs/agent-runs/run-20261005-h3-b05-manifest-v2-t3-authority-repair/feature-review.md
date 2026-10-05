# T3 authority repair feature review

## Candidate observed

- Candidate commit: `547bffd0bb819bf31ad23b592ac7dac985ef0525`
- Candidate tree: `c57351ad26ecf23f111ac0924f28b3ea27e75b29`
- Review checkout `HEAD` and `HEAD^{tree}` matched those exact identifiers. The worktree was clean before writing this memo.
- Compared against approved design commit `2cd4e7393c15b216ce155a7418c955963423d2f3` and implementation plan commit `734d85b9bbb7e975af231240488907135fbd2856`.

## Findings and reassessment

### Earlier Important finding — WITHDRAWN

The initial review raised an Important finding that a caller able to choose both `selection_authority` and `resolve_authority_source` could self-author the inputs and mint `VerifiedTransformationAuthority` (`protected_model_release.py:385-398,407-425,476-477`). After reassessing the exact task-defined interface and threat boundary, that finding is withdrawn.

The interface intentionally accepts the independently trusted selection binding and a separately supplied resolver from the caller. The code refuses a payload digest supplied without the binding/resolver pair: it requires a callable resolver (`:397-398`), resolves the bound reference (`:412-423`), verifies the bytes against the binding digest (`:424-426`), and cross-checks authority expectations (`:448-456`). Under the task contract, the designated local trust-channel component is responsible for supplying those two trust inputs. A caller authorized to provide that binding and resolver is inside the trust boundary; a caller that can replace both is outside it. Requiring this helper to establish their provenance would add a trust service or authentication mechanism, contrary to the explicit non-goal of publisher authentication/PKI. The docstring states this precondition and disclaims publisher authentication (`:390-395`).

The test fixture builds inputs directly because it exercises the verifier seam; that alone does not establish that an untrusted runtime caller may choose the production trust inputs. The tests check absent-resolver and digest-mismatch refusal (`test_protected_model_release.py:390-421`), consistent with the seam's requirements. No remaining Minor finding is recorded.

## Requested checks

1. **Self-author/self-pin:** A payload and self-computed digest alone are insufficient: the API also requires the separately supplied selection binding and resolver. Their trusted provenance is the designated caller's responsibility under this interface; the function does not claim to authenticate that caller.
2. **`authority_source_ref` resolution:** Yes, the callback is called with the bound reference and errors refuse (`protected_model_release.py:412-423`). The document reference is checked against the binding (`:444-447`). Resolver trust provenance remains the finding above.
3. **Resolver bytes/digest independent of transformation bytes:** Yes, authority bytes are resolved and hashed in `:419-426`; transformation bytes are separately hashed against their expected digest in `:489-495`, and the authority's expected transform digest is compared to that digest in `:497-498`.
4. **Selection expectations cross-checked:** Yes for model/revision, raw weights, weight-set, processor, preprocessing, space, role assignment, source/release set, and transformation digest (`:448-456`); schema-version expectation is constrained to the exact v2 literal at `:410-411`. The later transform verifier recomputes file-set, role, weight, processor, preprocessing, and semantic identity expectations (`:512-562`).
5. **Publisher authentication claim:** No. The docstring explicitly disclaims publisher authentication and cryptographic identity (`:390-395`); the approved design also says integrity digests do not authenticate publishers (`design:49`).
6. **Transform/tree protections:** The inspected code retains sealed verified source/release inputs, closed-set path records, exact transform digest binding, source/release projection and digest matching, semantic-space recomputation, full disposition accounting, copied-byte equality, and complete release accounting (`:480-510,512-590`). The candidate diff changes only the authority-verification function and its tests; schema and tree-scanning code are unchanged.

## Final disposition

- Critical findings: **0**
- Important findings: **0**
- Minor findings: **0**
- Review result: **PASS** for the assigned candidate scope and caller trust boundary.
- Verification was a source/diff inspection; no tests were run.
