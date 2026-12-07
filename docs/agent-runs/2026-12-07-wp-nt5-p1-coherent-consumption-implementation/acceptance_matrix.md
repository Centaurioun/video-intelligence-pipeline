# Task 083 Requirement-Level Acceptance Matrix

| Amendment / Group | Status | Source | Test Node |
| :--- | :--- | :--- | :--- |
| `A83-01` Checked-runtime interface (`CheckedRealEG2Runtime` / `CheckedSyntheticEG2Runtime`) | `IMPLEMENTED_AND_VERIFIED` | `reference_admission.py` (`prepare_and_consume_reference_query`) | `test_image_reference_reaches_point_encoder_once`, `test_video_reference_reaches_video_encoder_once` |
| `A83-02` Server-owned `TrustedServerStartupContext` | `IMPLEMENTED_AND_VERIFIED` | `reference_admission.py` (`TrustedServerStartupContext`) | `test_wrong_registry_commitment_and_disabled_modality_refused_zero_calls` |
| `A83-03` Exact immutable input & output provenance | `IMPLEMENTED_AND_VERIFIED` | `reference_admission.py` (`PreparedReferenceEmbeddingResult`, `_validate_singleton_embedding`) | `test_file_mutated_before_and_after_admission`, `test_malformed_encoder_output_rejected` |
| `A83-04` Canonical target compatibility | `IMPLEMENTED_AND_VERIFIED` | `reference_admission.py` (`semantic_space_id(semantic_space_for_real_eg2_profile(...))`) | `test_image_reference_reaches_point_encoder_once` |
| `A83-05` Retire detached `validate_reference_consumption` | `IMPLEMENTED_AND_VERIFIED` | `query_modality.py` (`validate_reference_consumption`) | `test_detached_validate_reference_consumption_is_retired_and_refuses_simplenamespace` |
| `A83-06` Complete regression selection | `IMPLEMENTED_AND_VERIFIED` | 12 P1/runtime modules + 8 P6 compat modules | `130 passed in 0.32s` + `194 passed in 0.14s` |
