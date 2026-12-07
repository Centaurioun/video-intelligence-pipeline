# Task 085 Five-Condition POINT Acceptance Matrix

| Condition | Status | Source (`src/vip_fvs/reference_admission.py`) | Test Node |
| :--- | :--- | :--- | :--- |
| `1` Canonical `runtime.profile.runtime_identity` used | `IMPLEMENTED_AND_VERIFIED` | `prepare_and_consume_reference_query` (`runtime.profile.runtime_identity`) | `test_point_accepts_canonical_runtime_implementation_identity` |
| `2` Missing/incompatible `GenerationSpec` refused | `IMPLEMENTED_AND_VERIFIED` | `prepare_and_consume_reference_query` (`isinstance(gs, GenerationSpec)`) | `test_point_requires_canonical_generation_spec`, `test_point_rejects_wrong_generation_before_io` |
| `3` Canonical `generation_id_for` recomputation succeeds | `IMPLEMENTED_AND_VERIFIED` | `prepare_and_consume_reference_query` (`generation_id_for(...)`) | `test_point_accepts_actual_canonical_generation_spec` |
| `4` Upstream refusals prevent media reads & encoder calls | `IMPLEMENTED_AND_VERIFIED` | `prepare_and_consume_reference_query` (pre-I/O checks) | `test_point_requires_canonical_generation_spec`, `test_point_rejects_wrong_generation_before_io`, `test_point_refuses_non_test_double_runtime_before_io` |
| `5` Valid synthetic image reaches 1 checked POINT encoder | `IMPLEMENTED_AND_VERIFIED` | `prepare_and_consume_reference_query` (`admit_reference_image` + `runtime.embed_images`) | `test_image_reference_reaches_point_encoder_once` |
