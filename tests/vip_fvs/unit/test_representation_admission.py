from __future__ import annotations

from dataclasses import asdict, replace
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from gate0.inventory import ProbeEvidence, SourceOccurrence, build_inventory
from gate0.policy import PolicyDecision
from persistent_local_index.generation_provenance import (GenerationArtifactReceipt,
    artifact_set, write_generation_review_attestation)
from persistent_local_index.model_space import SemanticSpace, build_generation_spec, canonical_json
from persistent_local_index.storage import (PersistedSample, _V2_WRITE_PERMIT,
    append_source_segment, connect_db, open_or_create_generation)
from vip_fvs.representation_admission import (AdmissionDisposition,
    RepresentationEvidence, decide_representation_admission)
from vip_fvs.source_adapter import (MultiSourceManifest, SourceManifestEntry,
    _canonical_manifest_bytes, _manifest_body)


def _evidence(tmp_path: Path, revision="rev-a", occurrence="occ-a",
              payload=b"same", spec=None, *, attest=True, pts=300, entry_occurrence=None):
    source_path = tmp_path / f"{revision}.mp4"
    source_path.write_bytes(payload)
    authorization = PolicyDecision(
        f"policy-{revision}", (revision,), "DISCOVER", "SYNTHETIC",
        ("source_manifest", "discovery_authorization"), "LOCAL_ONLY", "LOCAL",
        "2030-01-01T00:00:00Z", None, "e" * 64, "ALLOW", True)
    inventory = build_inventory((SourceOccurrence(occurrence, revision,
        f"content-{revision}", source_path),), {revision: ProbeEvidence({
            "streams": [{"index": 0, "codec_type": "video"}]}, (1, 30_000))},
        authorization, now="2026-12-01T00:00:00Z")
    source = SourceManifestEntry(revision, f"content-{revision}", source_path,
        hashlib.sha256(payload).hexdigest(), 0, "unique_probe", inventory.inventory_digest,
        authorization.policy_decision_id, "PRESERVED", None, None,
        entry_occurrence or occurrence, "VERIFIED")
    digest = hashlib.sha256(_canonical_manifest_bytes(_manifest_body((source,)))).hexdigest()
    manifest = MultiSourceManifest((source,), digest)
    spec = spec or build_generation_spec(SemanticSpace(
        "fixture-model", "revision-1", "a" * 64, "b" * 64, "c" * 64,
        "text-v1", 4, "float32", "l2"), schema_version=2,
        provenance_contract_version=1)
    index_root = tmp_path / "indexes" / spec.generation_id
    paths = open_or_create_generation(
        index_root, spec,
        _v2_write_permit=_V2_WRITE_PERMIT if spec.schema_version == 2 else None)
    write_permit = _V2_WRITE_PERMIT if spec.schema_version == 2 else None
    conn = connect_db(paths, _v2_write_permit=write_permit)
    try:
        row = conn.execute("SELECT row_id FROM samples WHERE source_sha256=? LIMIT 1",
                           (source.source_sha256,)).fetchone()
        if row is None:
            row_id, _ = append_source_segment(paths, conn,
                source_sha256=source.source_sha256,
                source_metadata={"source_revision": None, "size_bytes": len(payload),
                    "stream_index": 0, "codec": "synthetic", "width": 16,
                    "height": 16, "timebase_num": 1, "timebase_den": 30_000,
                    "duration_seconds": 1.0},
                samples=[PersistedSample(pts, 1, 30_000, pts / 30_000,
                    "00:00:00.010", tmp_path / "not-used.jpg")],
                normalized_vectors=np.asarray([[0.5, 0.5, 0.5, 0.5]], dtype=np.float32),
                expected_dim=4, stream_index=0,
                _v2_write_permit=write_permit)
        else:
            row_id = int(row[0])
    finally:
        conn.close()

    attestation_digest = "d" * 64
    if attest:
        (index_root / "generations" / ".creation.lock").touch(exist_ok=True)
        artifacts, rows, vector_bytes = artifact_set(paths, spec)
        receipt = GenerationArtifactReceipt(
            spec.schema_version, 1, 1, None, None, spec.generation_id, spec.space_id,
            spec.sampling_policy_id, spec.sampling_policy_version,
            spec.sampling_interval_seconds, spec.selected_stream_policy,
            spec.space.model_identity, spec.space.frozen_revision,
            spec.space.weights_sha256, spec.space.processor_digest,
            spec.space.image_preprocessing_digest, "synthetic-fixture-runtime", "cpu",
            "synthetic-test-only-authorization", "a" * 40, "b" * 64,
            (source.source_sha256,), rows, vector_bytes, artifacts)
        payload_bytes = canonical_json(asdict(receipt)).encode()
        attestation_digest = hashlib.sha256(payload_bytes).hexdigest()
        receipt_path = paths.root / "provenance" / "receipts" / f"{attestation_digest}.json"
        receipt_path.parent.mkdir(parents=True, exist_ok=True)
        if not receipt_path.exists():
            receipt_path.write_bytes(payload_bytes)
        attestation_dir = paths.root / "provenance" / "attestations"
        attestation_digest = None
        if attestation_dir.is_dir():
            for candidate in attestation_dir.glob("*.json"):
                record = json.loads(candidate.read_text())
                if record.get("receipt_sha256") == hashlib.sha256(payload_bytes).hexdigest():
                    attestation_digest = candidate.stem
                    break
        if attestation_digest is None:
            attestation_digest = write_generation_review_attestation(paths,
                hashlib.sha256(payload_bytes).hexdigest(), reviewer_identity="synthetic-fixture",
                finding="test artifact integrity")

    return RepresentationEvidence(spec, manifest, source, inventory, paths,
                                  attestation_digest, row_id, pts, 1, 30_000)


def test_exact_representation_is_verified_reuse(tmp_path):
    evidence = _evidence(tmp_path)
    assert decide_representation_admission(evidence, evidence).disposition == AdmissionDisposition.VERIFIED_REUSE


def test_same_content_and_timing_distinct_occurrence_preserves_evidence(tmp_path):
    old = _evidence(tmp_path)
    new = _evidence(tmp_path, revision="rev-b", occurrence="occ-b")
    assert decide_representation_admission(old, new).disposition == AdmissionDisposition.EVIDENCE_PRESERVING_ADAPTATION


def test_space_difference_is_incompatible_and_sampling_difference_needs_qualification(tmp_path):
    old = _evidence(tmp_path)
    different_space = _evidence(tmp_path, spec=build_generation_spec(SemanticSpace(
        "other-model", "revision-1", "f" * 64, "b" * 64, "c" * 64,
        "text-v1", 4, "float32", "l2")))
    assert decide_representation_admission(old, different_space).disposition == AdmissionDisposition.INCOMPATIBLE
    changed = build_generation_spec(old.spec.space, sampling_interval_seconds=9.0)
    changed_generation = _evidence(tmp_path, spec=changed)
    assert decide_representation_admission(old, changed_generation).disposition == AdmissionDisposition.SEPARATE_QUALIFICATION


def test_missing_attestation_and_changed_persisted_timing_fail_closed(tmp_path):
    old = _evidence(tmp_path)
    no_attestation = _evidence(tmp_path, attest=False)
    assert decide_representation_admission(old, no_attestation).disposition == AdmissionDisposition.INSUFFICIENT_EVIDENCE
    changed_timing = _evidence(tmp_path, pts=301)
    assert decide_representation_admission(old, changed_timing).disposition == AdmissionDisposition.INSUFFICIENT_EVIDENCE


def test_self_asserted_occurrence_does_not_pass_inventory_recovery(tmp_path):
    evidence = _evidence(tmp_path, occurrence="inventory-occurrence",
                         entry_occurrence="arbitrary-occurrence")
    assert decide_representation_admission(evidence, evidence).disposition == AdmissionDisposition.INSUFFICIENT_EVIDENCE


def test_malformed_generation_spec_fails_closed(tmp_path):
    evidence = _evidence(tmp_path)
    bad_spec = replace(evidence.spec, space=None)
    bad = replace(evidence, spec=bad_spec)
    assert decide_representation_admission(bad, bad).disposition == AdmissionDisposition.INSUFFICIENT_EVIDENCE


def test_preindex_request_reuses_exact_verified_candidate_without_rebuild(tmp_path):
    from vip_fvs.representation_lifecycle import (
        AdmissionAction, PreIndexRequest, evaluate_preindex_request,
    )
    candidate = _evidence(tmp_path)
    request = PreIndexRequest(
        candidate.spec, candidate.manifest, candidate.source,
        candidate.inventory_payload, candidate.sample_pts,
        candidate.timebase_num, candidate.timebase_den,
        candidate.inventory_payload.policy_decision,
    )
    trust = lambda value: value.get("reviewer_identity") == "synthetic-fixture"
    result = evaluate_preindex_request(request, (candidate,), attestation_trust_verifier=trust)
    assert result.action == AdmissionAction.REUSE_EXACT
    assert result.candidate is candidate
    from vip_fvs.representation_lifecycle import execute_preindex_request
    executed = execute_preindex_request(
        request, (candidate,), lambda _request: pytest.fail("reuse must skip embedding build"),
        attestation_trust_verifier=trust)
    assert executed.candidate is candidate


def test_preindex_request_keeps_unattested_legacy_candidate_insufficient(tmp_path):
    from vip_fvs.representation_lifecycle import (
        AdmissionAction, PreIndexRequest, evaluate_preindex_request,
    )
    request_evidence = _evidence(tmp_path)
    request = PreIndexRequest(
        request_evidence.spec, request_evidence.manifest, request_evidence.source,
        request_evidence.inventory_payload, request_evidence.sample_pts,
        request_evidence.timebase_num, request_evidence.timebase_den,
        request_evidence.inventory_payload.policy_decision,
    )
    legacy = _evidence(tmp_path, revision="legacy", occurrence="legacy-occurrence", attest=False)
    result = evaluate_preindex_request(request, (legacy,),
        attestation_trust_verifier=lambda value: value.get("reviewer_identity") == "synthetic-fixture")
    assert result.action == AdmissionAction.INSUFFICIENT_EVIDENCE
    assert result.candidate is None


def test_preindex_build_callback_runs_only_for_admissible_new_candidate(tmp_path):
    from vip_fvs.representation_lifecycle import PreIndexRequest, execute_preindex_request
    candidate = _evidence(tmp_path)
    request = PreIndexRequest(
        candidate.spec, candidate.manifest, candidate.source,
        candidate.inventory_payload, candidate.sample_pts,
        candidate.timebase_num, candidate.timebase_den,
        candidate.inventory_payload.policy_decision,
    )
    calls = []
    result = execute_preindex_request(request, (), lambda req: calls.append(req) or candidate,
        attestation_trust_verifier=lambda value: value.get("reviewer_identity") == "synthetic-fixture")
    assert len(calls) == 1
    assert result.candidate is candidate


def test_preindex_reuse_requires_trusted_attestation_authority(tmp_path):
    from vip_fvs.representation_lifecycle import (
        AdmissionAction, PreIndexRequest, evaluate_preindex_request,
    )
    candidate = _evidence(tmp_path)
    request = PreIndexRequest(candidate.spec, candidate.manifest, candidate.source,
        candidate.inventory_payload, candidate.sample_pts, candidate.timebase_num,
        candidate.timebase_den, candidate.inventory_payload.policy_decision)
    result = evaluate_preindex_request(request, (candidate,),
        attestation_trust_verifier=lambda _attestation: False)
    assert result.action == AdmissionAction.INSUFFICIENT_EVIDENCE
    assert result.candidate is None


def test_activation_catalog_requires_canonical_attestation_and_cas(tmp_path):
    from vip_fvs.activation_catalog import ActivationCatalog
    evidence = _evidence(tmp_path)
    catalog = ActivationCatalog(
        tmp_path / "activation.sqlite", workspace_root=tmp_path,
        workspace_id="synthetic-workspace",
        trusted_reviewer_identities=frozenset({"synthetic-fixture"}),
        attestation_trust_verifier=lambda value: value.reviewer_identity == "synthetic-fixture",
    )
    candidate_ref = catalog.register_candidate("archive", evidence)
    with pytest.raises(ValueError, match="CATALOG_SLOT_MISMATCH"):
        catalog.activate_candidate("other-slot", candidate_ref, expected_epoch=0)
    first = catalog.activate_candidate("archive", candidate_ref, expected_epoch=0)
    assert first.epoch == 1
    assert first.active_candidate_ref == candidate_ref
    with pytest.raises(ValueError, match="STALE_ACTIVATION_EPOCH"):
        catalog.activate_candidate("archive", candidate_ref, expected_epoch=0)


def test_activation_catalog_rejects_untrusted_attestation_reviewer(tmp_path):
    from vip_fvs.activation_catalog import ActivationCatalog
    evidence = _evidence(tmp_path)
    catalog = ActivationCatalog(
        tmp_path / "activation.sqlite", workspace_root=tmp_path,
        workspace_id="synthetic-workspace",
        trusted_reviewer_identities=frozenset({"owner-approved-reviewer"}),
        attestation_trust_verifier=lambda value: value.reviewer_identity == "synthetic-fixture",
    )
    with pytest.raises(ValueError, match="ATTESTATION_REVIEWER_UNTRUSTED"):
        catalog.register_candidate("archive", evidence)


def test_activation_catalog_switches_and_rolls_back_across_isolated_roots(tmp_path):
    from vip_fvs.activation_catalog import ActivationCatalog
    first = _evidence(tmp_path)
    second_space = replace(first.spec.space, model_identity="fixture-model-b",
                           weights_sha256="f" * 64)
    second_spec = build_generation_spec(second_space, schema_version=2,
                                       provenance_contract_version=1)
    second = _evidence(tmp_path, revision="rev-b", occurrence="occ-b",
                       payload=b"second", spec=second_spec)
    catalog = ActivationCatalog(
        tmp_path / "activation.sqlite", workspace_root=tmp_path,
        workspace_id="synthetic-workspace",
        trusted_reviewer_identities=frozenset({"synthetic-fixture"}),
        attestation_trust_verifier=lambda value: value.reviewer_identity == "synthetic-fixture",
    )
    first_ref = catalog.register_candidate("archive", first)
    second_ref = catalog.register_candidate("archive", second)
    assert first.generation_paths.root.parent.parent != second.generation_paths.root.parent.parent
    catalog.activate_candidate("archive", first_ref, expected_epoch=0)
    catalog.activate_candidate("archive", second_ref, expected_epoch=1)
    with catalog.locked_active_candidate("archive") as selected:
        assert selected.epoch == 2
        assert selected.active_candidate_ref == second_ref
    restored = catalog.rollback("archive", expected_epoch=2)
    assert restored.epoch == 3
    assert restored.active_candidate_ref == first_ref


def test_activation_catalog_revalidates_artifact_before_activation(tmp_path):
    from vip_fvs.activation_catalog import ActivationCatalog
    evidence = _evidence(tmp_path)
    catalog = ActivationCatalog(
        tmp_path / "activation.sqlite", workspace_root=tmp_path,
        workspace_id="synthetic-workspace",
        trusted_reviewer_identities=frozenset({"synthetic-fixture"}),
        attestation_trust_verifier=lambda value: value.reviewer_identity == "synthetic-fixture",
    )
    candidate_ref = catalog.register_candidate("archive", evidence)
    with evidence.generation_paths.vectors.open("ab") as stream:
        stream.write(b"corruption")
    with pytest.raises(ValueError):
        catalog.activate_candidate("archive", candidate_ref, expected_epoch=0)


def test_activation_catalog_rejected_transaction_keeps_previous_selection(tmp_path):
    import sqlite3
    from vip_fvs.activation_catalog import ActivationCatalog
    first = _evidence(tmp_path)
    second_space = replace(first.spec.space, model_identity="fixture-model-b",
                           weights_sha256="f" * 64)
    second = _evidence(tmp_path, revision="rev-b", occurrence="occ-b", payload=b"b",
        spec=build_generation_spec(second_space, schema_version=2, provenance_contract_version=1))
    db_path = tmp_path / "activation.sqlite"
    catalog = ActivationCatalog(db_path, workspace_root=tmp_path,
        workspace_id="synthetic-workspace",
        trusted_reviewer_identities=frozenset({"synthetic-fixture"}),
        attestation_trust_verifier=lambda value: value.reviewer_identity == "synthetic-fixture")
    first_ref = catalog.register_candidate("archive", first)
    second_ref = catalog.register_candidate("archive", second)
    catalog.activate_candidate("archive", first_ref, expected_epoch=0)
    connection = sqlite3.connect(db_path)
    try:
        connection.execute("CREATE TRIGGER reject_activation BEFORE UPDATE ON slots "
                           "BEGIN SELECT RAISE(ABORT, 'synthetic interruption'); END")
        connection.commit()
    finally:
        connection.close()
    with pytest.raises(sqlite3.IntegrityError):
        catalog.activate_candidate("archive", second_ref, expected_epoch=1)
    with catalog.locked_active_candidate("archive") as selected:
        assert selected.epoch == 1
        assert selected.active_candidate_ref == first_ref


def test_catalog_discovery_invalidates_reference_after_switch_away_and_back(tmp_path):
    from unittest.mock import patch
    from vip_fvs.activation_catalog import ActivationCatalog
    from vip_fvs.discovery_service import (
        DiscoveryExecutionContext, DiscoveryRequest, SimilarityMode,
        SimilarityRequest, discover, discover_similar,
    )
    first = _evidence(tmp_path)
    second_space = replace(first.spec.space, model_identity="fixture-model-b",
                           weights_sha256="f" * 64)
    second_spec = build_generation_spec(second_space, schema_version=2,
                                       provenance_contract_version=1)
    second = _evidence(tmp_path, spec=second_spec)
    catalog = ActivationCatalog(
        tmp_path / "activation.sqlite", workspace_root=tmp_path,
        workspace_id="synthetic-workspace",
        trusted_reviewer_identities=frozenset({"synthetic-fixture"}),
        attestation_trust_verifier=lambda value: value.reviewer_identity == "synthetic-fixture",
    )
    first_ref = catalog.register_candidate("archive", first)
    second_ref = catalog.register_candidate("archive", second)
    catalog.activate_candidate("archive", first_ref, expected_epoch=0)
    store = __import__("vip_fvs.discovery_service", fromlist=["DiscoveryReferenceStore"]).DiscoveryReferenceStore()
    context = DiscoveryExecutionContext(
        index_root=tmp_path / "wrong-root", manifest=first.manifest,
        runtime=SimpleNamespace(semantic_space=first.spec.space),
        semantic_space=first.spec.space,
        engine=SimpleNamespace(build_generation_spec=lambda _space: first.spec),
        activation_catalog=catalog, activation_slot_id="archive", reference_store=store,
        activation_runtime_resolver=lambda space: SimpleNamespace(semantic_space=space),
    )
    internal = SimpleNamespace(
        query="dance", rank=1, score=0.9, candidate_type="POINT", evidence_class="MATCHED",
        binding_eligible=True, source_sample_pts=first.sample_pts,
        source_timebase_num=first.timebase_num, source_timebase_den=first.timebase_den,
        selected_stream_index=first.source.selected_stream_index,
        stream_attribution_state="VERIFIED", occurrence_identity_state="VERIFIED",
        revision_id=first.source.revision_id, occurrence_id=first.source.occurrence_id,
        generation_id=first.spec.generation_id, space_id=first.spec.space_id,
        thumbnail_status="MISSING", source_path=str(first.source.source_path),
        source_sha256=first.source.source_sha256, thumbnail_path=None,
        inventory_digest=first.source.inventory_digest,
    )
    with patch("vip_fvs.discovery_service._retrieve_multi_source",
               return_value=SimpleNamespace(candidates=(internal,))):
        result = discover(DiscoveryRequest("dance"), context=context)
    assert result.status == "OK"
    stale_ref = result.candidates[0].candidate_ref
    remapped_source = replace(first.source, revision_id="other-revision",
                              occurrence_id="other-occurrence")
    remapped_entries = (remapped_source,)
    remapped_manifest = MultiSourceManifest(
        remapped_entries,
        hashlib.sha256(_canonical_manifest_bytes(_manifest_body(remapped_entries))).hexdigest(),
    )
    remapped = discover(DiscoveryRequest("dance"), context=replace(context, manifest=remapped_manifest))
    assert remapped.status == "ERROR"
    assert remapped.error_code == "ACTIVATION_SOURCE_MANIFEST_MISMATCH"
    catalog.activate_candidate("archive", second_ref, expected_epoch=1)
    catalog.activate_candidate("archive", first_ref, expected_epoch=2)
    similarity = discover_similar(
        SimilarityRequest(stale_ref, SimilarityMode.MOMENT), context=context)
    assert similarity.status == "ERROR"
    assert similarity.error_code == "DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED"
