# Task 9 projection/seal review

## Review identity

- Run/lane: `run-20260927-g0r/task9-projection-review`
- Review-only lane; no product paths changed.
- Review base: `bdb0d89c07d2e44059599eae0b3b7c164a12e182`
- Candidate reviewed: `5ac908cf46ce19076af66f2926fd32ceccc9d291` (the `8397fad934cf5ba6e8d8dcf14e6e13920e283b1c` projection candidate plus its additive-tree correction)
- Frozen plan blob: `aad90adfedd616eee25b8302ce4f937130462bd6`
- Frozen spec blob: `21e651503bff6dc2b369ad45923d16a3af8adf1c`

## Disposition

**BLOCKED / do not accept Task 9.** The candidate is not a valid GREEN implementation of the frozen Task 9 contract. The latest commit improves S7/B tree reread checks, but the projection-to-seal data path, primitive provenance, and projection schema remain load-bearing blockers.

## Findings

### 🔴 Projection is never bound to the capability consumed by N4b

`src/gate0/feasibility/macos_stage_b_evidence_seal.py:56-60` reads a projection from `record[5]`, but the candidate's boundary registry still stores the five-field tuple `(handle, context, generation, kind, used)` and `measure_and_handoff_n4a` only registers the capability at line 276 of the boundary module. `project_signed_image(...)` returns a projection, but no production or test path stores that exact result in the capability record. Consequently a capability produced by the accepted N4a boundary has `len(record) == 5` and every real `seal_n4b` call fails `S9 requires a capability-bound privacy-reduced projection`. The Task-9 RED fixture also discards the projection at `test_evidence_seal.py:35,43,50`.

**Why:** The frozen N4b signature is `seal_n4b(s7, n4a_result.seal_capability)`. There is no caller-selected projection argument or legal global side channel. The projection must be produced from the exact transient N4a observation and privately carried into that exact capability lifecycle.

### 🔴 N4b recomputes the four-field primitive from S7 instead of consuming N4a evidence

`macos_stage_b_evidence_seal.py:61-67` rereads `S1.json` and `S2.plist` from S7 and hashes them to construct `primitive`. This violates the frozen §8.2/§8.1 rule that N4b serializes the already measured five-field `N4A_BOUNDARY_PRIMITIVE_V1` returned by the immediately preceding N4a boundary, with no alternate scalar source or recomputation. The current boundary candidate has no primitive bound to the capability at all.

**Why:** S7 bytes are not a substitute for the contemporaneous N4a handoff measurements. Accepting this path would make a stale or altered boundary event indistinguishable from the measured one and falsify the required provenance.

### 🔴 The retained projection schema cannot supply all eight required member bytes

The frozen §8.3 member set is `code-region.bin`, `Info.plist`, `CodeResources`, `superblob-index.bin`, `CodeDirectory.bin`, `Entitlements.blob`, `DER-Entitlements.blob`, and `identity.json`. `SignedImageProjection` in the shared constants type contains the plist/resources/CodeDirectory/entitlement blobs and digests, but no executable region, superblob index, or identity manifest fields. The seal therefore uses `getattr(..., b"")` for `executable_region` and `bytes(52)` for `superblob_index` at `macos_stage_b_evidence_seal.py:77-82`. These are fabricated fallback bytes, not measured projection members.

**Why:** P5a/P12 require every retained member to be byte-exact and every elided member to carry its lawful digest. A zero-filled index or empty executable region cannot make the projection reconstructible or independently re-verifiable. Resolving this requires an explicitly authorized shared-interface/dataflow correction (or a contract-approved private carrier), not a silent fallback.

### 🔴 The projection tests are internally inconsistent with the implementation and cannot establish GREEN

`test_evidence_projection.py` constructs `SyntheticSignedImage` without `superblob_index`, and its positive fixture supplies `codedirectory=b"CodeDirectory team-id"`. The implementation requires a 52-byte index (`projection.py:50-53`) and a valid CodeDirectory magic/header, seven special slots, 32-byte hash size, and a valid slot area (`projection.py:54-66`). Thus the positive tests pass neither the required input shape nor the parser's own validity conditions. The seal tests use the same invalid `b"cd"` fixture and discard the projection before calling N4b.

The frozen plan specifically requires exact projection paths, byte-exact Requirements/CMS elision, all-zero -4/-6 state, forbidden declared/textual classes, truthful CodeDirectory team-identifier residual handling, and a first-capability/second-use seal test. The current tests cover only a weak `isinstance`, two zero values, one textual `email` case, and a commit-SHA absence assertion; they do not falsify the missing carrier, exact bytes, source-slot mapping, or primitive provenance.

### 🔴 Privacy scan is applied to the wrong set and the tests encode a false positive

`projection.py:23-33` scans only Info.plist, CodeResources, Entitlements, and DER-Entitlements. The candidate intentionally excludes CodeDirectory, which is consistent with P13's opaque-CodeDirectory exception, but its positive fixture puts the literal `team-id` in CodeDirectory and calls that a valid fixture (`test_evidence_projection.py:15-20`). That is acceptable only if the implementation and review explicitly preserve the spec's single rule: the opaque CodeDirectory is not scanned while its structural identity is retained truthfully. The candidate has no test proving the CodeDirectory is opaque residual rather than silently elided, and no test for each frozen prohibited declared/textual class or an elided recorded name. The privacy token list is also a locally invented subset; it must be checked against the exact §12.4 vocabulary rather than treated as complete by comment.

### 🟡 Latest tree correction is incomplete as a source-byte proof

The `5ac908c` addition does correctly reread `parent(B)`, `tree(B)`, expected paths, and staged member bytes (`seal.py:94-117`). However, it compares the committed bytes only with the already fabricated `members` tuple and does not first establish that each tuple value came from a verified transient signed-image source. It also checks `set(seen)` but does not compare each projection member's actual blob id against a source identity map. This is insufficient to close P5a when the source map itself contains `b""`/`bytes(52)` defaults.

## Verification evidence

- `git show --stat` and `git diff` verified that `5ac908c` changes only the seal tree checks over `8397fad`; the projection/dataflow defects are inherited.
- Static inspection was performed against the exact candidate Git objects and the frozen plan/spec blobs named above.
- The prescribed focused pytest attempt could not execute in this review environment: the repository's expected `python` command is absent and the available Python 3.14 environment has no `pytest` module. This is an environment limitation, not GREEN evidence. The static blockers above are independently sufficient for rejection.

## Recommendation

Keep Task 9 parked behind the existing primitive/projection provenance Problem. A repair must first establish one exact capability-bound continuity state containing the measured primitive and complete transient projection, consume and clear it once, validate all source bytes and CodeDirectory/superblob relationships, use the exact frozen member names, and add falsifying tests without expanding the frozen FV1 inventory. Re-review the resulting candidate from its exact full head SHA.

