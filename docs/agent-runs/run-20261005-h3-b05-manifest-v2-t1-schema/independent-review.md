# Independent T1 schema review

- **Run/lane:** H3-B05-MANIFEST-V2-T1-SCHEMA-AND-STRUCTURAL-FREEZE / VERIFY-01
- **Reviewed candidate:** `a0d0977cefaa5e027510edc3bdf3dc9a23f871eb`
- **Candidate tree:** `dd1bf61e90ad91c6c374abc328fe40699cec906c`
- **Plan authority:** `734d85b9bbb7e975af231240488907135fbd2856`
- **Design authority:** `2cd4e7393c15b216ce155a7418c955963423d2f3`
- **Disposition:** **NEEDS WORK**
- **Post-completion-only docs influenced review:** No. Review authority was limited to the approved plan and design commit's spec and `field-map.json`, `digest-model.json`, `attack-matrix.json`, `source-release-semantics.md`, and `v1-compatibility.md`.

## Findings

### 🟡 P1 — File-set schema permits a manifest with no runtime weight and permits extra processor-role paths

**Files / JSON pointers:** `schemas/protected-model-release-manifest.v2.json#/properties/source_file_set` and `#/properties/release_file_set`.

Each set requires the six named processor/tokenizer paths, but the `contains` constraints do not prohibit additional records tagged `runtime_processor_tokenizer_asset`. Neither array requires any `runtime_weight` record. Thus the current schema accepts a set containing the six required processor entries plus zero weights, or additional unapproved processor-role paths. This does not encode the design's stated complete explicitly authorized weight set and rule that the processor/tokenizer role contains exactly the six named paths. The schema annotations and tests assert presence of the six paths but do not close these role cardinalities. Add structural constraints for at least one `runtime_weight` and exactly the six permitted processor-role paths in each set; add corresponding negative structural assertions.

Relevant approved design evidence: `field-map.json` says the runtime processor/tokenizer role contains exactly the six listed files and the runtime-weight role contains the complete explicitly authorized set; `source-release-semantics.md` records a nine-file source set with seven runtime inputs and two auxiliary files; attack-matrix A08/A19/A20/A22 require complete closed role-tagged sets and role preservation. The findings concern schema-shape omissions only; no byte or transformation behavior was tested.

## Attack review summary

- **V1 accidental change:** No v1 path appears in candidate changed paths. The requested historical path is absent at both plan base and candidate, so candidate-vs-base byte identity cannot be established from those trees. Historical content is reachable at commit `162436e2`, blob `981977e06e0e3154b770739bf7523c1e477523dc`; it retains the v1 `weights_sha256` field. Candidate does not contain that path. Do not interpret absence as a v1 migration or change.
- **Role enum:** Exactly `runtime_weight`, `runtime_processor_tokenizer_asset`, `auxiliary_evidence`; no widening observed. Finding above is about role/path cardinality, not enum values.
- **Digest separation:** The six required concepts are separate top-level required properties. The projection annotations keep raw file digest, set digest, and existing v1 aggregate distinct; no collapse observed. `space_id` and the processor/image digests also have lowercase full SHA-256 definitions.
- **Source/release sets:** Separate required arrays, both reference the closed role-file record and carry distinct set-kind annotations. The additional role-cardinality gaps are described above.
- **Transformation:** Required, explicit `oneOf` null or closed reference object with manifest and both set digests. Null-only-for-identical-projections is stated in schema annotations and design semantics; JSON Schema cannot compare these two arrays by itself, and T1 expressly freezes shape rather than implementing transformation verification. No ambiguity found in the declared rule.
- **Unknown properties / closure:** Top-level and all declared nested object definitions use `additionalProperties: false`; file records require exactly `relative_path`, `role`, `byte_size`, and `sha256`. No undeclared fallback object observed.
- **Version fallback:** `schema_version` is required and constrained to exact v2 literal; authority's expected schema version has the same const. No fallback observed.
- **Authority-bound digests:** Expected raw weight digest, weight-set digest, processor digest, image preprocessing digest, space ID, schema version, role-assignment digest, source/release set digests, and nullable transformation digest are required in `selection_authority`. They use lowercase full SHA-256 patterns where non-null.
- **Other compatibility/design checks:** Frozen revision uses lowercase 40-hex; all defined SHA-256 fields use lowercase 64-hex. The six processor path names are present in both arrays. V2 structure otherwise follows the approved field map and digest model at the reviewed pointers, subject to the cardinality finding.
- **Scope leakage:** Candidate changed paths are only the assigned schema and structural test module. No post-completion-only document was used as authority.

## Checks

Read-only inspection only; no tests or files outside this unique memo were run or changed. Candidate changed paths observed:

- `schemas/protected-model-release-manifest.v2.json`
- `experiments/persistent_local_index/tests/test_model_release_manifest.py`

## VERIFY-02 repaired-candidate disposition

- **Reviewed candidate:** `59b5c7546ee05306547fa734447db3f6988cdae5`
- **Candidate tree:** `cf8dd703ac83f3086f43820a8d4ca91adef6f753`
- **Disposition:** **PASS** for the T1 structural-freeze scope.
- **Finding resolution:** structural tests were added first and failed on the missing runtime-weight cardinality and unrestricted processor-role paths. The schema now requires at least one runtime weight in both sets, exactly one record for each approved processor path, and limits the processor role to those six paths. The exact repaired-candidate test run passed 14 tests.
- **V1 status:** the v1 schema path is absent from both exact plan base and candidate; no v1 path was changed or introduced. Historical v1 content remains reachable at commit `162436e298fe636b47023bc3db0b0b75ed1563b4`, blob `981977e06e0e3154b770739bf7523c1e477523dc`.
- **Post-completion docs used:** No.
- Full independent VERIFY-02 memo: [`independent-review-v2.md`](independent-review-v2.md).
