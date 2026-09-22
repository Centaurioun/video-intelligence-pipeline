# NW-G0 Static Lint Fix — Slice B

Scope: local static correction and verification of `SPL1-IF-03` only.

The full static lint was **not** rerun. `SPL1-GR-02` and `SPL1-IF-02` were neither
corrected nor re-evaluated. Authority/safety lint and Six-Cycle were not run. No implementation/source/test
file and no review-correction matrix file was modified.

STARTING_BRANCH_HEAD=15b012811f0aa667f8c8e57cc747c1d0050dec6a
PREVIOUS_PLAN_BLOB=e60a6ddc65d86e3edca1ff5e027716e5feeb0e59

PLAN_CORRECTION_COMMITS=
- 0ddae599509dc9f0b7531092ce52ac844b6aa8b7
- 7ade7abef9e252ec345b09cc03b0d63aa58ab6e4
- 65b6cc6d5b1ce42ad5e353c271d8093b5ff7d7ff

PLAN_CORRECTION_HEAD=65b6cc6d5b1ce42ad5e353c271d8093b5ff7d7ff
NEW_PLAN_BLOB=de45e6c4129b18f8ebff3bba7a3022e920fe6b49

## Exact closed-schema Git-OID inventory

The inventory is semantic, not name/shape inferred. `generation_identity`, B1/content SHA-256 values,
anchored digests, special-slot digests, and S11/S12 result digests remain non-Git identities even where
their textual representation is hexadecimal.

The current closed schemas contain **22 semantic Git-OID path patterns**, expanding to **30 concrete scalar
Git-OID fields** in the current generation shape:

| Artifact/path pattern | Kind | P20 treatment |
|---|---|---|
| `S9.parent_commit` | `commit_oid` | Mode A |
| `S9.authority_tuple.base_controller_commit` | `commit_oid` | Mode A |
| `S9.authority_tuple.applicable_spec_blob` | `blob_oid` | Mode A |
| `S9.authority_tuple.applicable_plan_blob` | `blob_oid` | Mode A |
| `S9.authority_tuple.design_record_blob` | `blob_oid` | Mode A |
| `S9.elided_blob_digests.*.seal_parent` | `commit_oid` | Mode A; two concrete measurement records |
| `S10.s0_commit` | `commit_oid` | Mode A |
| `S10.anchor_commit` | `commit_oid` | Mode A |
| `S10.seal_commit` | `commit_oid` | Mode A |
| `S10.seal_tree` | `tree_oid` | Mode A |
| `S10.member_blob_ids.*` | `blob_oid` | Mode A; eight concrete sealed member blob ids |
| `S10.authority_tuple.base_controller_commit` | `commit_oid` | Mode A |
| `S10.authority_tuple.applicable_spec_blob` | `blob_oid` | Mode A |
| `S10.authority_tuple.applicable_plan_blob` | `blob_oid` | Mode A |
| `S10.authority_tuple.design_record_blob` | `blob_oid` | Mode A |
| `S10.design_record.digest` | `blob_oid` | explicit Revision-7 §9.5 design-record exemption |
| `S11.measurement_subject_commit` | `commit_oid` | Mode A |
| `S11.authority_tuple.base_controller_commit` | `commit_oid` | Mode A |
| `S11.authority_tuple.applicable_spec_blob` | `blob_oid` | Mode A |
| `S11.authority_tuple.applicable_plan_blob` | `blob_oid` | Mode A |
| `S11.authority_tuple.design_record_blob` | `blob_oid` | Mode A |
| `S11.design_record.digest` | `blob_oid` | explicit Revision-7 §9.5 design-record exemption |

S12's closed reproducibility-attestation schema has no Git OID field.

Thus:
- semantic patterns inventoried = 22;
- explicit design-record-digest exemption patterns = 2;
- non-exempt P20 Git-OID patterns = 20;
- concrete Git-OID scalar fields in the current schema = 30;
- concrete non-exempt P20 Git-OID scalar fields = 28.

## Registry correction

Task 11 now separates two independently represented surfaces:

1. `CLOSED_SCHEMA_GIT_OID_FIELDS` — the schema-semantic inventory;
2. `P20_GIT_OID_FIELD_REGISTRY` — an explicit, independently written P20 registration table.

The P20 registration table is not generated from the schema inventory. `assert_git_oid_registry_complete()`
compares them after removing only the two certified design-record-digest exemptions and fails if:

- a schema-declared Git-OID path is missing from P20 registration;
- a P20 Git-OID registration no longer exists in the schema inventory;
- the registered kind differs from the schema semantic kind;
- an OID registration ceases to be one of `commit_oid`, `tree_oid`, or `blob_oid`.

`EXACT_TYPED_FIELDS` and `WILDCARD_TYPED_FIELDS` then carry those registrations into the collector.
`collect_recorded_values()` invokes the registry self-check before enumerating values.

`classify_recorded_scalar()` does not inspect the scalar's syntax. A 40-hex
`S9.bundle_identifier` test value remains `retained_structured_value`, proving that OID typing comes from
field semantics rather than shape.

## Mode-A object validation

- `commit_oid` and `tree_oid` continue through `store.object_reachable_from_ref(...)`, which validates
  the requested object type plus durable-ref reachability.
- `blob_oid` now has an explicit `retained_blob_reference` contract that first requires
  `store.object_type(oid) == "blob"` and then requires the blob to occur in a tree reachable through an
  ancestor of the generation's durable package ref.
- The durable ref is forwarded explicitly from `_mode_a` to the blob checker.

The two `design_record.digest` blob OIDs are still inventoried semantically but remain outside the
pre-image-resolution requirement exactly as Revision-7 §9.5 specifies.

## Bounded falsifiers

The existing Task-11 test count remains nine; existing tests were strengthened rather than adding a new
test function.

The revised `test_commit_tree_and_blob_ids_require_type_and_package_ref_reachability` preserves the
existing S10 `seal_commit` / `seal_tree` checks and additionally proves:

1. replacing S9 `parent_commit` with an orphan commit makes Mode A fail;
2. replacing S10 `anchor_commit` or `s0_commit` with an orphan commit makes Mode A fail;
3. nested S11 authority `base_controller_commit` is classified as `commit_oid` and an orphan replacement
   fails reachability;
4. nested S11 authority `applicable_spec_blob` is classified as `blob_oid` and an unreferenced blob
   replacement fails reachability/type retention.

The collector test additionally proves:
- all 28 concrete non-exempt Git-OID scalar values have the schema-declared Git-OID kind;
- none resolves to `retained_structured_value`;
- an ordinary hex-looking structured string is not reclassified as a Git OID.

## Local verification result

Static inspection of the corrected Task-11 text confirmed:

- `CLOSED_SCHEMA_GIT_OID_FIELDS`: 22 semantic patterns;
- `P20_GIT_OID_FIELD_REGISTRY`: 20 non-exempt patterns;
- exemptions: exactly S10/S11 `design_record.digest`;
- representative formerly omitted paths are present;
- S12 is explicitly OID-free;
- schema/registry self-check is load-bearing in `collect_recorded_values`;
- commit/tree/blob Mode-A paths all include object-type/reachability enforcement;
- the blob checker receives the derived durable ref;
- bounded falsifiers cover S9 parent, S10 anchor/S0, nested authority commit/blob, and hex-looking
  non-OID structured data.

SPL1_IF_03_LOCAL_RESULT=PASS
UNCLASSIFIED_GIT_OID_FIELDS=0

PLAN_FREEZE_CREATED=NO
AUTHORITY_SAFETY_LINT_RUN=NO
SIX_CYCLE_RUN=NO
