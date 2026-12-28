"""Narrow test helpers shared by Personal Local unit and integration tests."""


def completed_receipt(contracts, preview, consent, reservation, observed):
    from vip_fvs.personal_local_video import PersonalLocalCompletionReceipt

    return contracts._pinned(PersonalLocalCompletionReceipt, {
        "schema_id": "vip.personal-local.completion.v1", "completion_id": "completion-search",
        "consent_sha256": consent.sha256, "attempt_id": reservation.attempt_id,
        "terminal_disposition": "SUCCEEDED", "source_identity": preview.source_identity,
        "source_revision_id": preview.source_revision_id, "source_sha256": preview.source_sha256,
        "workload_manifest_sha256": preview.workload_manifest_sha256,
        "artifact_inventory_sha256": observed.artifact_inventory_sha256, "encoded_input_count": 2,
        "temporal_binding_sha256": preview.temporal_binding_sha256,
        "technical_commitments": preview.technical_commitments,
        "resource_observations": {"rss_bytes": None, "mps_driver_bytes": None,
                                  "temp_bytes": None, "classification": "UNAVAILABLE"},
        "execution_accounting": {"physical_constructor_entries": 1, "build_encoding_attempts": 1,
                                 "build_encoding_successes": 1, "query_encoding_attempts": 1,
                                 "query_encoding_successes": 1, "persisted_window_count": 1,
                                 "elapsed_wall_clock_ms": 1000},
    })
