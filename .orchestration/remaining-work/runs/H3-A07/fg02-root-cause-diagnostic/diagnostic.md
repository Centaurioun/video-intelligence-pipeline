# H3-A07 FG02 fixture/literal root-cause diagnostic

**Task:** `H3-A07-FG02-FIXTURE-LITERAL-ROOT-CAUSE-DIAGNOSTIC`
**Status:** `DIAGNOSTIC_COMPLETE`
**Type:** diagnostic design only; no product/test repair
**Product base:** `e6c77d4365e8df4a13112d4ea42553ef752618f5`
**Product tree:** `21b49f887eca0266a48a37f377fc6416405ea1e5`
**Gen1 evidence head:** `5b614743751e8322ba0b1625eab0165339ff4973`
**Gen2:** no candidate and no push (task input; no Gen2 receipt was found in the available repository paths)
**Core:** `h3-a07-core-v1.0.0`, SHA-256 `999d100bcb7f79e9f4f3d1335944cfe3ffad8f2b59bf9cfc1f65334560699ce7`

## Governing evidence and limits

The Frozen Core says independent false-green tests must prove expectation-fed fixtures cannot pass and names `test_projection_fixture_does_not_supply_expected_values_to_verifier`. Its write domain permits both test files and `evidence_dag_fixtures.py`, but this diagnostic made no product or test edits. The successor spec's canonical fixture vector is explicitly illustrative, exactly 1,589 bytes, and must not be presented as measured media evidence. The Task-11 independent literal is a test-only serializer oracle, not a declared golden output of `capture_registered`.

Task 11's `oracle-results.json` calls FG02 PASS because its fixture returns input bytes, the expected vector is independently literal, and that literal is unchanged by mutated input bytes. Gen1 feature review found the live valid captured projection was only checked for return type and was never compared with the independent identity literal. Gen1's repair receipt therefore correctly ended `REPAIR_NEEDS_WORK`. Its efficacy record proves only that the bad-magic capture mutation matters: disconnecting that mutation produced `DID NOT RAISE EvidenceDagError`. It does not prove independence of expected canonical identity values. The task input reports Gen2 produced no candidate/push; no further Gen2 evidence was available in the inspected repo paths.

## Intended dataflow

1. `capture_bundle_bytes` creates deterministic synthetic Mach-O bytes; `write_capture_bundle` materializes them beneath the registered synthetic app.
2. `capture_registered` binds that application and retains registration-origin descriptors. Its parametrized `failure` value can change the physical executable before registration.
3. `capture_signed_image_projection_source(application)` reads/validates those retained physical members and returns a real `VerifiedSignedImageProjectionSource` from the capture path.
4. `_task5_projection` supplies the N4A primitive and calls `project_signed_image(source, primitive)`, which creates the canonical identity from the source digests, CodeDirectory identity, primitive, and fixed schema/member mapping.
5. `_INDEPENDENT_CANONICAL_IDENTITY_JSON` is another, manually authored synthetic vector. `test_identity_json_literal_fixture_bytes_and_sha256` parses it and directly constructs a `VerifiedSignedImageProjectionSource` whose fields are chosen from that JSON. The arbitrary byte members (`b"abc"`, `b"plist"`, etc.) are not captured fixture bytes. It then verifies the serializer can reproduce the vector exactly.
6. `test_manifest_expected_bytes_are_independent_literal` only verifies that the canonical serializer round-trips the static JSON bytes and pinned digest. Neither test binds the literal to the real captured source.
7. FG02 must test that the expected canonical identity remains independently specified when the actual registered fixture/projection path runs, and that changing actual behavior cannot update the expected value through fixture feedback.

## Identity comparison

The known digest is independently reproducible from the fixture construction stated in the task: `sha256(blob(0xFADE0B01, b"SYNTHETIC_CMS_PREIMAGE")) = 7b37a9312103a8a1f0c61ada45e14cadf2b44d8fadfab387fa2e4605c03487f4`. The literal's corresponding value is 64 `8` characters. This alone proves the valid real capture output cannot equal the literal.

| Field | Real registered capture/projection | Frozen literal | Value origin / comparison |
|---|---|---|---|
| `schema_version` | `G0_S9_IDENTITY_V1` | `G0_S9_IDENTITY_V1` | Fixed protocol constant; same |
| `requirements_blob_sha256` | `08dd17999a02956f1f91fd6bad0024b5cc314dd2f22174d6e00d71a2b9bbd2bf` | 64 `4` characters | Real fixture byte digest vs manually synthetic test-only value; differs |
| `cms_signature_blob_sha256` | `7b37a9312103a8a1f0c61ada45e14cadf2b44d8fadfab387fa2e4605c03487f4` | 64 `8` characters | Real fixture byte digest vs manually synthetic test-only value; differs |
| CodeDirectory identity `sha256` | `373327ac0c65f4d75918b5edb17325d70fd548af83adb93ee422b3a894d6de45` | 64 `1` characters | Production-derived digest vs manually synthetic test-only value; differs |
| `code_limit` | 512, from the deterministic synthetic CodeDirectory/Mach-O layout | 3 | Fixture construction value vs manually synthetic test-only value; differs |
| `page_size` | 4096 (CodeDirectory page-size exponent 12) | 4096 | Fixed fixture/protocol layout; same |
| `code_slot_sha256` | `114ffbeaef8a50f402bdb9a8dc9a18497e82adc5c072701666890cc9f027419a` (one SHA-256 over the 512-byte fixture code region) | one 64-`2` digest | Real fixture byte digest vs manually synthetic test-only value; differs |
| special slot −1 | `4b902f1c8327204f4973a0e2b62cae9534846d3b9f76bdcc508e83964301100c` (Info.plist) | 64 `3` characters | Real fixture byte digest vs manually synthetic test-only value; differs |
| special slot −2 | `08dd17999a02956f1f91fd6bad0024b5cc314dd2f22174d6e00d71a2b9bbd2bf` (Requirements) | 64 `4` characters | Real fixture byte digest vs manually synthetic test-only value; differs |
| special slot −3 | `dde7dbcf98756467af0a8a1482922a1fcd750022064fff9f4551d150bd6cbe53` (CodeResources) | 64 `5` characters | Real fixture byte digest vs manually synthetic test-only value; differs |
| special slot −4 | `null` (structural zero) | `null` | Fixed CodeDirectory structural-zero rule; same |
| special slot −5 | `d87923ce17ec6f107d8ac9683ecdffe2bf722bff75a236ed99546f4c6178be86` (Entitlements) | 64 `6` characters | Real fixture byte digest vs manually synthetic test-only value; differs |
| special slot −6 | `null` (structural zero) | `null` | Fixed CodeDirectory structural-zero rule; same |
| special slot −7 | `5ee70472dc60a1de31b1fb41a2bc18eb7fa3ef99fe43e714e2ad8bb3dbf2b0bc` (DER entitlements) | 64 `7` characters | Real fixture byte digest vs manually synthetic test-only value; differs |
| `n4a_boundary_primitive.format` | `N4A_BOUNDARY_PRIMITIVE_V1` | same | Fixed protocol constant; same |
| primitive renderer input digest/octet count | 64 `9` characters / 12 | same | N4A primitive input; same |
| primitive signer-entitlements digest/octet count | 64 `a` characters / 5 | same | N4A primitive input; same |
| `members` | Fixed eight-name S9 inventory | Same eight-name inventory | Fixed protocol constants; same |
| `source_member_mapping` | Fixed source path mapping in projection serializer | Same mapping | Fixed protocol constants; same |

The valid real identity was freshly extracted by a temporary pytest hook around the existing named FG02 test (the hook was removed after the run). It serialized to 2,112 bytes with SHA-256 `f432a8e46abf4d4ac8aeb57712963b19c0d03f78504b99c36d6e598169fa3f34`. The existing literal is 2,110 bytes with SHA-256 `44391c8f9e0bde48dd2a5738526428f993056e7bf1a3a211f2f9def8b78ec310`. The real canonical object differs in requirements/CMS, CodeDirectory identity digest, code limit, code-slot digest, and every populated nonzero special-slot digest. It agrees on schema, page size, primitive, members, source mapping and the two null structural slots.

## Literal role and FG02 behavior

**Literal intended role:** yes. The test source directly builds a `VerifiedSignedImageProjectionSource` from values in `_INDEPENDENT_CANONICAL_IDENTITY_JSON` and tests serializer fidelity. This is a manually constructed synthetic serializer fixture. The successor spec's separately pinned illustrative vector reinforces that these sentinel values are not a capture result.

**FG02 required behavior:** prove B, not A. For the valid real fixture, calculate the expected canonical identity independently from the specified deterministic fixture inputs, freeze it as a separate static expectation, and compare it to the real capture → source → projection output. Mutating/incorrectly wiring real capture/projection behavior must fail against that independently owned expectation. Do not require the real fixture to equal the unrelated current serializer literal. Do not generate the expected object at test runtime from `source`, `projected`, or fixture outputs.

The current FG02 misses this relation. Its valid branch only asserts the projection return type, and its invalid branch checks a capture refusal. Hashing the unrelated literal proves only that literal is stable. Thus the mismatch is not an accidental bad capture digest and does not imply the existing literal is wrong; it is an oracle coverage gap: no independent expected identity exists for the real capture fixture.

## Alternatives

| Alternative | Contract correctness | Changes | Oracle / circularity / backward impact | Disposition |
|---|---|---|---|---|
| 1. Real-fixture-specific independent expectation | Correctly tests the real capture-to-projection contract while preserving the separate illustrative serializer vector | `tests/gate0/unit/test_evidence_projection.py`; optionally a named expectation constant in `tests/gate0/unit/evidence_dag_fixtures.py` if ownership is clearer | Adds a meaningful oracle; no circularity if the JSON is derived offline from fixture construction/spec and checked in as a static literal. Runtime derivation from captured values would be circular. Existing literal and its byte/hash oracle remain intact. Backward-compatible with all consumers. | **Preferred** |
| 2. Align capture fixture inputs to existing literal | Incorrectly treats a manually authored serializer vector as the real fixture contract; conflicts with the explicit `cms` preimage and `code_limit=512` layout | Fixture generator plus capture tests; likely broader fixture assumptions and consumers | Would distort fixture semantics or literal fields; weakens the distinction between serializer-only and capture-path evidence. Circular if fixture is reverse-engineered from the expected vector; backward impact likely across capture tests. | Reject |
| 3. Repurpose existing literal as real capture identity | Could test capture only after changing the oracle's ownership and ensuring its values are independently frozen | Test literal and direct-source serializer test; FG02 and any tests consuming same vector | No necessary circularity if recomputed offline and manually reviewed, but it erases the current illustrative vector's role and requires migration of all consumers. Risks weakening serializer-specific coverage and creates a broad semantic change for little benefit. | Reject unless owners explicitly want one shared canonical vector |
| 4. Different false-green oracle | A focused mutation/taint test can prove the verifier does not accept expectation-fed values, but must still assert a behavior outcome independent of the real output | FG02 test, potentially fixture helper | Can complement but cannot replace a real-path independent oracle. A mutation test that checks only rejection of malformed magic is the existing coverage, not expected identity correctness. No circularity if it compares to a separate static sentinel, but weaker than alternative 1 if it never checks the valid projected identity. | Reject as standalone; optional supplement |

## Root cause and Gen3 recommendation

**High-confidence root cause:** Task 11 conflated two independent properties. The serializer literal is manually self-consistent and stable, while the real capture fixture is byte-derived and has different legitimate values. FG02 checks malformed-input rejection and literal stability but never compares valid real projection output to an independently specified expected identity. Gen1's attempted repair added a real capture execution but retained only a type assertion; feature review correctly marked the remaining gap. The fixture/literal mismatch is expected by design and is not itself a defect.

**Recommend Gen3, one bounded repair only:** keep `_INDEPENDENT_CANONICAL_IDENTITY_JSON` unchanged; add a separately named static real-capture expected identity (preferably in the fixture-support module, or locally in the projection test if exclusive ownership is simpler); make the valid `capture_registered` FG02 branch assert full canonical bytes/object equality with it. Determine the literal offline from the exact fixture-construction code and protocol, independently validate its hashes, and do not compute it from runtime capture output. Preserve the negative altered-executable refusal case. Do not alter production code.

### Gen3 efficacy RED design

Use an isolated temporary mutant of the **test-side expectation path** only for efficacy: disconnect the independent real-fixture expectation and replace the asserted expectation with a value read from the runtime projection. Run the single valid-capture FG02 case and require that the intended independence assertion fails or is demonstrably absent under the mutant while the proper static expectation catches a deliberate fixture/projection divergence. Preferably perform this as a disposable test mutant with byte-for-byte restoration and record command, exact mutation, failure assertion, restoration hash, and green run. An alternative strong RED is alter one deterministic fixture preimage while leaving the frozen real-capture expectation unchanged; the new assertion must fail at identity equality. Do not use missing dependencies/collection errors as RED. Do not change production behavior or persist the mutant. Then run the existing named test focused command and confirm the static expectation stays unchanged when runtime fixture bytes vary.

## Boundaries and handoff

- **Recommended write domain:** `.orchestration/remaining-work/runs/H3-A07/fg02-repair/**` for the next repair's receipt/RED evidence; product/test scope only if a separate Gen3 repair authority permits it. This diagnostic itself wrote only `.orchestration/remaining-work/runs/H3-A07/fg02-root-cause-diagnostic/**`.
- **Oracle weakening risk:** low under Alternative 1 if the existing illustrative literal and its test remain unchanged, the new expected JSON is static, full-field equality is asserted on the real path, and the mutation efficacy evidence proves expected-value independence. High under fixture-alignment/repurposing without revalidating every literal consumer.
- **Problems:** `IMPORTANT-FG02-FIXTURE-INDEPENDENCE` remains open until valid real output is bound to an independent expected identity. Exact full real identity static literal was not freshly computed in this diagnostic. Gen2 no-candidate/no-push is based on task-provided state; no durable Gen2 receipt was found.
- **Durable handoff:** this file, on diagnostic branch `diagnostic/h3-a07-fg02-fixture-literal-root-cause-20261005`, based on product commit `e6c77d4`.
- **Unlocks:** none; this diagnosis does not authorize repair or candidate creation.
- **Next action:** under the remaining one-generation repair limit, either authorize exactly Alternative 1 with the efficacy RED boundary above or park the FG02 descendant. Do not spend Gen3 on literal/fixture alignment.

## Verification record

- Read the exact Frozen Core text, successor spec, plan Git blob `5770a349b2b052e201d9c49b78092cb41bb38d39`, amendment Git blob `bb2a6ccb28ce6a09f3e6aa2481f20faa54d63d96`, Task-11 oracle/changed-paths/receipt, projection and boundary tests, fixture helper, capture/projection code, and Gen1 review/root-cause/RED/repair records.
- The isolated worktree did not contain the ignored `.venv-gate0`; the existing environment was used read-only to run the exact named FG02 test from the isolated product worktree with a temporary pytest plugin that printed the real canonical object. Result: `2 passed`. The temporary plugin was removed; no product/test source was edited. An earlier temporary probe attempt failed collection and was removed before this successful run.
- `git diff --check`: PASS. `bash scripts/verify-workspace.sh`: four pre-existing/environmental failures were reported (non-main branch, reference-pack source/map integrity, absent/ignored prototype `.env.local`, and seven Gate-0 Stage-B files classified outside the legacy source-authorization set); its high-confidence tracked-secret scan passed. No verifier/source-policy changes were made.
- Diagnostic branch was created from exact product base SHA/tree. Commit `0a7ae4810d0eae0d9f1788d293484235623b3a6d` (tree `47f2fc4ab14f3837757f4ae39ff0bd5d1a06ded6`) was pushed non-force; fetched remote branch equals the local head. At final observation `origin/main=9f95b25f93cf6e5011b966209d882bc0fb2e60e6`; main and this branch are diverged at merge base `0f5b2c22965870578a4f57bd5fdcf84569c07a89`. No canonical-main change was made.
