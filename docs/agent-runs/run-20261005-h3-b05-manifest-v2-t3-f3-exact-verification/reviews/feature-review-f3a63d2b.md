# Feature Review — F3 Exact Candidate

**Task:** `H3-B05-MANIFEST-V2-T3-F3-EXACT-CANDIDATE-VERIFICATION`

**Candidate:** `f3a63d2b3960bd64eaace1a97950d20e1c956e3e`
**Base:** `a90f9d6b16d170c7f6a2f4c3f7ad01f14afe6673`
**Disposition:** `NEEDS_WORK`; this finding blocks `VERIFIED_PASS`.

## Finding

### [IMPORTANT] Authority provenance is asserted by the caller, not independently verified

`verify_transformation_authority` accepts `authority_bytes` and `expected_authority_sha256`, then considers the authority verified when the supplied bytes hash to that supplied digest and the JSON says `status=OWNER_AUTHORIZED` and `immutable=true` (`protected_model_release.py`, lines 385–437). It checks that `authority_source_ref` is a nonempty string but does not resolve the reference, bind it to a trusted issuer/key, or obtain the expected digest from a separately verified authority channel. The docstring says the expected digest must come from such a channel, but the API takes an ordinary string and does not enforce or consume a verified pin.

The test helper constructs an authority payload and passes `hashlib.sha256(raw).hexdigest()` straight back as the expected digest (`test_protected_model_release.py`, `authority_for`). Thus a caller can construct arbitrary bytes claiming `OWNER_AUTHORIZED`, choose an arbitrary reference, self-compute the digest, obtain `VerifiedTransformationAuthority`, and have the transform accepted if all self-selected expected fields agree. The HMAC seal prevents post-verification dataclass edits; it does not authenticate the origin of the document that was sealed.

This leaves the required independent authority binding unproven and makes the status field self-asserted at the trust boundary. The candidate needs a bounded interface that consumes an independently verified authority pin/object (including immutable object identity and trust decision), or an equivalent independently verifiable signature/reference mechanism. No repair was made in this verify-only task.

**Evidence:** `verify_transformation_authority` at `experiments/persistent_local_index/protected_model_release.py:385–437`; test helper `authority_for` at `experiments/persistent_local_index/tests/test_protected_model_release.py:303–335`; authority consumption at `verify_transformation_manifest` lines 454–458. The approved test matrix also expects authority reference swap refusal before source I/O (`A03_AUTHORITY_REFERENCE_SWAP`), which requires independent reference resolution.

## Verified observations

- F3 SHA/tree and the F2 merge base are exact; the F2→F3 delta contains exactly the requested two product files.
- F3→evidence-head changes exactly the two supplied receipt/review files.
- Required verifier entry points and `verify_transformation_authority` are present.
- Fresh focused tests: 29 passed. Fresh parser regression: 61 passed. `compileall` and `git diff --check F2 F3` passed.
- The compatible project interpreter reports Python 3.14.7, pytest 8.3.3, and `unicodedata.unidata_version == 16.0.0`.
- Fresh adversarial coverage includes closed-set, path, symlink, hardlink, special-file, race, identity, byte-preservation, transformation-accounting, forgery, and semantic-space cases. An additional direct check with `Straße` / `STRASSE` refused with `NFC_CASEFOLD_COLLISION`.
- The tracked high-confidence secret scan found no matches.

## Scope and disposition

No product/test repair was performed. `VERIFIED_PASS` and Task 4 unlock are withheld. Do not start Manifest-v2 Task 4 from this candidate until authority provenance is corrected under separate implementation authority and exact-candidate verification is rerun.
