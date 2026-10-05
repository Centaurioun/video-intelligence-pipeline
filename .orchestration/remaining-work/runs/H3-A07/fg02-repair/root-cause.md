# FG02 Root Cause Confirmation

Task: H3-A07-FG02-FIXTURE-INDEPENDENCE-REPAIR
Base candidate: `90af719c6c7de590331ebe7e62e924d8580b34c8` (tree `9fc7ed5359378a774164a541b6fdf3363c0f3c34`)

## Confirmed mechanism

`tests/gate0/unit/test_evidence_projection.py::test_projection_fixture_does_not_supply_expected_values_to_verifier` obtains the fixture executable via `capture_bundle_bytes()`, copies it into a local `bytearray`, flips byte zero, and checks only that the copied bytes differ. Neither the original nor changed executable is supplied to `capture_signed_image_projection_source`, `_parse_signed_image_projection_source`, or `project_signed_image`. The later checks concern Info.plist and CodeResources fixture values and the separately frozen canonical-identity literal's own length/digest. Therefore the test remains green if capture/projection ignores or never receives the changed executable; the only verified mutation effect is on a local variable.

The existing neighboring `_task5_projection` helper does exercise registered capture followed by `project_signed_image`, and `_INDEPENDENT_CANONICAL_IDENTITY_JSON` is a separately owned literal. The repair can stay in the permitted test file by taking that real captured source, successfully projecting it, and sending a copy with a mutated executable code-region into the real projection verifier, where the frozen independent identity literal remains unchanged.

Confirmed before test edits by reading the fixture helper, the full FG02 test, `_task5_projection`, registered-capture setup, projection capture/parse/project APIs, and neighboring literal-identity and seal tests.

## Implementation-path correction and review disposition

An initial test draft changed the executable inside a post-capture source object and failed because that unsupported object mutation does not traverse capture provenance. The final candidate instead selects the deterministic `wrong_blob_magic_2` executable variant in `capture_registered`; the original executable completes capture plus projection, while the mutated executable is rejected by capture validation before projection. The independent RED efficacy trial disconnected this variant and observed `DID NOT RAISE`, then restored the candidate.

Independent feature review found an Important remaining gap: the valid captured projection is only checked for its return type and is not bound to the frozen identity literal. The repair therefore stops as `REPAIR_NEEDS_WORK`; no follow-on product/test changes were made after that review.
