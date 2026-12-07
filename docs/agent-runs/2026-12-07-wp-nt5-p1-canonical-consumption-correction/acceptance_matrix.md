# Task 084 Requirement-Level Acceptance Matrix

| Condition | Status | Source (`src/vip_fvs/reference_admission.py`) | Test Node |
| :--- | :--- | :--- | :--- |
| `F84-01` Runtime authorization (`is_controlled_real_runtime` + `is_test_double is True`) | `IMPLEMENTED_AND_VERIFIED` | `prepare_and_consume_reference_query` | `test_point_refuses_non_test_double_runtime_before_io` |
| `F84-02` Canonical runtime identity | `IMPLEMENTED_AND_VERIFIED` | `prepare_and_consume_reference_query` (`runtime.profile.profile_id`) | `test_image_reference_reaches_point_encoder_once`, `test_video_reference_reaches_video_encoder_once` |
| `F84-03` Canonical target compatibility (`GenerationSpec` / `VideoBuildSpec`) | `IMPLEMENTED_AND_VERIFIED` | `TrustedServerStartupContext`, `prepare_and_consume_reference_query` | `test_image_reference_reaches_point_encoder_once`, `test_video_reference_reaches_video_encoder_once` |
| `F84-04` Decoded RGB video payload & `admitted_vid.media_sha256` + full provenance | `IMPLEMENTED_AND_VERIFIED` | `prepare_and_consume_reference_query` | `test_video_reference_media_identity_is_not_source_identity`, `test_video_reference_reaches_video_encoder_once` |
| `F84-05` Preflight-only receipt & unit normalization | `IMPLEMENTED_AND_VERIFIED` | `_validate_singleton_embedding`, `prepare_and_consume_reference_query` | `test_malformed_encoder_output_rejected`, `test_video_reference_reaches_video_encoder_once` |
| `F84-06` Full P1/runtime & P6 compatibility regressions | `IMPLEMENTED_AND_VERIFIED` | 12 P1/runtime modules + 8 P6 compat modules | `132 passed in 0.32s` + `194 passed in 0.15s` |
