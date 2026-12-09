from __future__ import annotations

from dataclasses import asdict, replace
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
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
              payload=b"same", spec=None, *, attest=True, pts=300, entry_occurrence=None,
              register_location=False):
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
                normalized_vectors=np.full((1, spec.space.embedding_dim),
                    1 / np.sqrt(spec.space.embedding_dim), dtype=np.float32),
                expected_dim=spec.space.embedding_dim, stream_index=0,
                _v2_write_permit=write_permit)
        else:
            row_id = int(row[0])
    finally:
        conn.close()

    if register_location:
        location_conn = connect_db(paths, _v2_write_permit=write_permit)
        try:
            location_conn.execute(
                "INSERT INTO source_locations (path,source_sha256,last_observed_size,last_observed_mtime_ns,last_observed_at) "
                "VALUES (?,?,?,?,?)",
                (str(source_path), source.source_sha256, source_path.stat().st_size,
                 source_path.stat().st_mtime_ns, "2026-12-01T00:00:00Z"),
            )
            location_conn.commit()
        finally:
            location_conn.close()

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
    trust = lambda value: (value.reviewer_identity == "synthetic-fixture"
                           and value.attestation_sha256 == candidate.expected_attestation_sha256
                           and value.generation_id == candidate.spec.generation_id
                           and value.space_id == candidate.spec.space_id)
    result = evaluate_preindex_request(request, (candidate,), attestation_trust_verifier=trust)
    assert result.action == AdmissionAction.REUSE_EXACT
    assert result.candidate is candidate
    from vip_fvs.representation_lifecycle import execute_preindex_request
    embedder_calls = 0
    def build_candidate(_request):
        nonlocal embedder_calls
        embedder_calls += 1
        return pytest.fail("exact reuse must bypass candidate embedding")
    executed = execute_preindex_request(
        request, (candidate,), build_candidate,
        attestation_trust_verifier=trust)
    assert executed.candidate is candidate
    assert embedder_calls == 0


def test_preindex_adaptation_requires_qualification_and_never_builds(tmp_path):
    from vip_fvs.representation_lifecycle import AdmissionAction, PreIndexRequest, execute_preindex_request
    candidate = _evidence(tmp_path)
    requested = _evidence(tmp_path, revision="rev-b", occurrence="occ-b")
    request = PreIndexRequest(
        requested.spec, requested.manifest, requested.source, requested.inventory_payload,
        requested.sample_pts, requested.timebase_num, requested.timebase_den,
        requested.inventory_payload.policy_decision,
    )
    executed = execute_preindex_request(
        request, (candidate,), lambda _request: pytest.fail("adaptation must not auto-build"),
        attestation_trust_verifier=lambda value: value.reviewer_identity == "synthetic-fixture",
    )
    assert executed.plan.action == AdmissionAction.ADAPTATION_REQUIRES_QUALIFICATION
    assert executed.candidate is None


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
        attestation_trust_verifier=lambda value: value.reviewer_identity == "synthetic-fixture")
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
        attestation_trust_verifier=lambda value: value.reviewer_identity == "synthetic-fixture")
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


def test_preindex_trust_binds_reviewer_to_exact_attestation_bytes(tmp_path):
    import vip_fvs.representation_lifecycle as lifecycle
    evidence = _evidence(tmp_path)
    path = (evidence.generation_paths.root / "provenance" / "attestations"
            / f"{evidence.expected_attestation_sha256}.json")
    forged = json.loads(path.read_text(encoding="utf-8"))
    forged["reviewer_identity"] = "approved-synthetic-fixture"
    path.chmod(0o600)
    path.write_text(canonical_json(forged), encoding="utf-8")

    observed = []
    assert not lifecycle._trusted_candidate(
        evidence, lambda value: observed.append(value) or True)
    assert observed == []


def test_preindex_reuse_holds_generation_lock_across_attestation_trust(tmp_path, monkeypatch):
    from vip_fvs import representation_admission
    from persistent_local_index.storage import WriterLock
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
    verify_original = representation_admission.verify_generation_attestation
    writer_blocked = []
    writer_mutated = []

    def attempt_writer_after_verification(paths, digest):
        verified = verify_original(paths, digest)
        try:
            with WriterLock(paths.lock):
                writer_mutated.append(True)
                with paths.vectors.open("ab") as stream:
                    stream.write(b"concurrent-writer-mutation")
        except RuntimeError as exc:
            assert str(exc) == "CONCURRENT_WRITER"
            writer_blocked.append(True)
        return verified

    monkeypatch.setattr(
        representation_admission,
        "verify_generation_attestation",
        attempt_writer_after_verification,
    )
    result = evaluate_preindex_request(
        request, (candidate,),
        attestation_trust_verifier=lambda value: (
            value.attestation_sha256 == candidate.expected_attestation_sha256
            and value.reviewer_identity == "synthetic-fixture"
            and value.generation_id == candidate.spec.generation_id
            and value.space_id == candidate.spec.space_id
        ),
    )

    assert result.action == AdmissionAction.REUSE_EXACT
    assert writer_blocked == [True]
    assert writer_mutated == []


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


def test_failed_preindex_candidate_build_preserves_active_catalog_selection(tmp_path):
    from vip_fvs.activation_catalog import ActivationCatalog
    from vip_fvs.representation_lifecycle import PreIndexRequest, execute_preindex_request
    first = _evidence(tmp_path)
    second_space = replace(first.spec.space, model_identity="fixture-model-b",
                           weights_sha256="f" * 64)
    second = _evidence(tmp_path, revision="rev-b", occurrence="occ-b", payload=b"b",
        spec=build_generation_spec(second_space, schema_version=2, provenance_contract_version=1))
    catalog = ActivationCatalog(
        tmp_path / "activation.sqlite", workspace_root=tmp_path,
        workspace_id="synthetic-workspace",
        trusted_reviewer_identities=frozenset({"synthetic-fixture"}),
        attestation_trust_verifier=lambda value: value.reviewer_identity == "synthetic-fixture")
    active_ref = catalog.register_candidate("archive", first)
    catalog.activate_candidate("archive", active_ref, expected_epoch=0)
    request = PreIndexRequest(
        second.spec, second.manifest, second.source, second.inventory_payload,
        second.sample_pts, second.timebase_num, second.timebase_den,
        second.inventory_payload.policy_decision)
    with pytest.raises(RuntimeError, match="synthetic candidate build interrupted"):
        execute_preindex_request(
            request, (first,), lambda _request: (_ for _ in ()).throw(
                RuntimeError("synthetic candidate build interrupted")),
            attestation_trust_verifier=lambda value: value.reviewer_identity == "synthetic-fixture")
    with catalog.locked_active_candidate("archive") as selection:
        assert selection.epoch == 1
        assert selection.active_candidate_ref == active_ref


def test_invalid_rollback_candidate_preserves_current_activation(tmp_path):
    from vip_fvs.activation_catalog import ActivationCatalog
    first = _evidence(tmp_path)
    second = _evidence(tmp_path, revision="rev-b", occurrence="occ-b", payload=b"second",
        spec=build_generation_spec(replace(first.spec.space, model_identity="fixture-model-b",
            weights_sha256="f" * 64), schema_version=2, provenance_contract_version=1))
    catalog = ActivationCatalog(
        tmp_path / "activation.sqlite", workspace_root=tmp_path,
        workspace_id="synthetic-workspace",
        trusted_reviewer_identities=frozenset({"synthetic-fixture"}),
        attestation_trust_verifier=lambda value: value.reviewer_identity == "synthetic-fixture",
    )
    first_ref = catalog.register_candidate("archive", first)
    second_ref = catalog.register_candidate("archive", second)
    catalog.activate_candidate("archive", first_ref, expected_epoch=0)
    catalog.activate_candidate("archive", second_ref, expected_epoch=1)
    with first.generation_paths.vectors.open("ab") as stream:
        stream.write(b"tampered before rollback")
    with pytest.raises(ValueError):
        catalog.rollback("archive", expected_epoch=2)
    with catalog.locked_active_candidate("archive") as selection:
        assert selection.epoch == 2
        assert selection.active_candidate_ref == second_ref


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


def test_catalog_trust_uses_reviewer_from_verified_attestation_bytes(tmp_path, monkeypatch):
    from vip_fvs import activation_catalog
    from vip_fvs.activation_catalog import ActivationCatalog

    evidence = _evidence(tmp_path)
    attestation_path = (
        evidence.generation_paths.root / "provenance" / "attestations"
        / f"{evidence.expected_attestation_sha256}.json"
    )
    verify_original = activation_catalog.verify_generation_attestation

    def replace_after_verification(paths, expected_digest):
        verified = verify_original(paths, expected_digest)
        attestation = json.loads(attestation_path.read_bytes())
        attestation["reviewer_identity"] = "raced-reviewer"
        attestation_path.chmod(0o644)
        attestation_path.write_text(canonical_json(attestation), encoding="utf-8")
        return verified

    monkeypatch.setattr(
        activation_catalog, "verify_generation_attestation", replace_after_verification,
    )
    observed = []
    catalog = ActivationCatalog(
        tmp_path / "activation.sqlite",
        workspace_root=tmp_path,
        workspace_id="synthetic-workspace",
        trusted_reviewer_identities=frozenset({"synthetic-fixture", "raced-reviewer"}),
        attestation_trust_verifier=lambda item: observed.append(item) or True,
    )

    catalog.register_candidate("archive", evidence)

    assert len(observed) == 1
    assert observed[0].attestation_sha256 == evidence.expected_attestation_sha256
    assert observed[0].reviewer_identity == "synthetic-fixture"


def test_trusted_catalog_searches_persistent_generation_and_resolves_candidate(tmp_path, monkeypatch, capsys):
    from vip_fvs.discovery_service import DiscoveryRequest, SimilarityMode, discover
    from vip_fvs.mcp_tools import build_candidate_detail_tool, build_similarity_tool
    from vip_fvs.cli import _fake_runtime, main as cli_main
    from vip_fvs.local_semantic import CheckedLocalSemanticRuntime
    from vip_fvs.multi_source_index import _bind_completed_manifest
    from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine
    from vip_fvs.trusted_discovery_context import build_trusted_discovery_context

    base_runtime = _fake_runtime()
    evidence = _evidence(tmp_path,
        spec=build_generation_spec(base_runtime.semantic_space, schema_version=2,
                                  provenance_contract_version=1),
        register_location=True)
    second_space = replace(evidence.spec.space, model_identity="synthetic-model-b",
                           weights_sha256="f" * 64)
    second = _evidence(tmp_path, spec=build_generation_spec(
        second_space, schema_version=2, provenance_contract_version=1), register_location=True)
    assert evidence.manifest.manifest_digest == second.manifest.manifest_digest
    assert evidence.generation_paths.root != second.generation_paths.root
    class SyntheticEngine(PersistentLocalSemanticIndexEngine):
        def build_generation_spec(self, _space):
            return evidence.spec

    _bind_completed_manifest(evidence.manifest,
                             evidence.generation_paths.root.parent.parent,
                             evidence.spec.generation_id, evidence.spec.space_id)
    from vip_fvs.multi_source_index import _read_manifest_binding, _manifest_binding
    assert _read_manifest_binding(evidence.generation_paths.root.parent.parent) == _manifest_binding(
        evidence.manifest, evidence.spec.generation_id, evidence.spec.space_id)
    trust_path = tmp_path / "trust.json"
    trust_path.write_text(json.dumps({
        "schema_version": 1, "scope": "SYNTHETIC_ONLY", "workspace_id": "synthetic-workspace",
        "approved_attestations": [{
            "attestation_sha256": item.expected_attestation_sha256,
            "reviewer_identity": "synthetic-fixture",
            "generation_id": item.spec.generation_id, "space_id": item.spec.space_id,
        } for item in (evidence, second)],
    }), encoding="utf-8")
    trust_path.chmod(0o600)
    monkeypatch.setenv("VIP_FVS_TRUST_CONFIG", str(trust_path))
    monkeypatch.setenv("VIP_FVS_ACTIVATION_SLOT", "archive")
    from vip_fvs.activation_catalog import ActivationCatalog
    from vip_fvs.attestation_trust import load_trusted_local_config
    trusted = load_trusted_local_config(trust_path)
    administrative_catalog = ActivationCatalog(
        tmp_path / ".vip-fvs-activation-catalog.sqlite3",
        workspace_root=tmp_path, workspace_id=trusted.workspace_id,
        trusted_reviewer_identities=frozenset({"synthetic-fixture"}),
        attestation_trust_verifier=trusted.trusts)
    runtime = CheckedLocalSemanticRuntime(
        image_embedder=base_runtime.image_embedder,
        text_embedder=base_runtime.text_embedder,
        semantic_space=evidence.spec.space, fake=True,
    )
    catalog_context = build_trusted_discovery_context(
        index_root=tmp_path / "unused-root", manifest=evidence.manifest,
        runtime=runtime, semantic_space=evidence.spec.space,
        engine=SyntheticEngine(),
        activation_runtime_resolver=lambda space: CheckedLocalSemanticRuntime(
            image_embedder=base_runtime.image_embedder,
            text_embedder=base_runtime.text_embedder,
            semantic_space=space, fake=True,
        ),
    )
    candidate_ref = administrative_catalog.register_candidate("archive", evidence)
    second_ref = administrative_catalog.register_candidate("archive", second)
    administrative_catalog.activate_candidate("archive", candidate_ref, expected_epoch=0)
    with pytest.raises(ValueError, match="STALE_ACTIVATION_EPOCH"):
        administrative_catalog.activate_candidate("archive", second_ref, expected_epoch=0)

    result = discover(DiscoveryRequest("synthetic sample", top_k=5), context=catalog_context)
    assert result.status == "OK", result.error_code
    assert result.candidates
    ref = result.candidates[0].candidate_ref
    detail = build_candidate_detail_tool(catalog_context)(ref)
    assert detail["status"] == "OK", detail["error_code"]
    administrative_catalog.activate_candidate("archive", second_ref, expected_epoch=1)
    stale = build_candidate_detail_tool(catalog_context)(ref)
    assert stale["status"] == "ERROR"
    assert stale["error_code"] == "DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED"
    restored = administrative_catalog.rollback("archive", expected_epoch=2)
    assert restored.epoch == 3 and restored.active_candidate_ref == candidate_ref
    stale_again = build_candidate_detail_tool(catalog_context)(ref)
    assert stale_again["status"] == "ERROR"
    assert stale_again["error_code"] == "DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED"
    result = discover(DiscoveryRequest("synthetic sample", top_k=5), context=catalog_context)
    assert result.status == "OK"
    ref = result.candidates[0].candidate_ref
    assert build_candidate_detail_tool(catalog_context)(ref)["status"] == "OK"
    similar = build_similarity_tool(catalog_context)(ref, SimilarityMode.MOMENT.value, 3)
    assert similar["status"] in {"OK", "NO_MATCH"}
    assert similar["operation"] == "SIMILARITY"

    from vip_fvs.source_adapter import save_multi_source_manifest
    manifest_path = tmp_path / "manifest.json"
    save_multi_source_manifest(evidence.manifest, manifest_path)
    from vip_fvs.source_adapter import load_multi_source_manifest
    cli_manifest = load_multi_source_manifest(manifest_path)
    assert cli_manifest.manifest_digest == evidence.manifest.manifest_digest
    index_root = evidence.generation_paths.root.parent.parent
    cli_context = build_trusted_discovery_context(
        index_root=index_root,
        manifest=cli_manifest, runtime=runtime, semantic_space=runtime.semantic_space,
        engine=PersistentLocalSemanticIndexEngine(),
    )
    cli_context_result = discover(DiscoveryRequest("synthetic sample"), context=cli_context)
    assert cli_context_result.status == "OK", cli_context_result.error_code
    assert cli_main([
        "query-multi", "--manifest", str(manifest_path), "--index-root", str(index_root),
        "--query", "synthetic sample", "--fake-embedder", "--response-version", "discovery-v1",
    ]) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "OK"
    repo_root = Path(__file__).resolve().parents[3]
    cli_env = os.environ.copy()
    cli_env["PYTHONPATH"] = os.pathsep.join((
        str(repo_root / "src"), str(repo_root / "experiments"),
        str(repo_root / "src/gate0"), str(repo_root / "src/gate1"),
        str(repo_root / "src/gate2"), str(repo_root / "src/gate3"),
    ))
    cli_env["VIP_FVS_TRUST_CONFIG"] = str(trust_path)
    cli_env["VIP_FVS_ACTIVATION_SLOT"] = "archive"
    cli_process = subprocess.run(
        [sys.executable, "-m", "vip_fvs.cli", "query-multi",
         "--manifest", str(manifest_path), "--index-root", str(index_root),
         "--query", "synthetic sample", "--fake-embedder",
         "--response-version", "discovery-v1"],
        cwd=repo_root, env=cli_env, capture_output=True, text=True, timeout=30,
    )
    assert cli_process.returncode == 0, cli_process.stderr
    cli_payload = json.loads(cli_process.stdout)
    assert cli_payload["operation"] == "query-multi"
    assert cli_payload["status"] == "OK", cli_payload
    assert cli_payload["candidates"]
    from vip_fvs.bridge import _build_server
    bridge = _build_server(SimpleNamespace(
        manifest=str(manifest_path), index_root=str(index_root), source_manifest_json=[],
        allowed_inventory_root=None, source_playback_policy=None,
        expected_attestation_sha256="0" * 64, attribute_verified_occurrences=False,
        preview_cache_root=None, model_profile_json=None,
        collections_db=str(index_root / "bridge-direct-collections.sqlite3"),
        synthetic_recovery_config=None,
    ))
    def bridge_request(request_id, operation, arguments):
        return json.loads(bridge.handle_line(json.dumps({
            "protocol_version": 1, "request_id": request_id,
            "operation": operation, "arguments": arguments,
        }).encode()))
    bridge_search = bridge_request("catalog-search", "search", {"query": "synthetic sample"})
    assert bridge_search["status"] == "OK"
    bridge_ref = bridge_search["result"]["candidates"][0]["candidate_ref"]
    assert bridge_request("catalog-detail", "candidate_detail", {"candidate_ref": bridge_ref})["status"] == "OK"
    bridge_similarity = bridge_request("catalog-similar", "similarity", {
        "candidate_ref": bridge_ref, "mode": "moment", "top_k": 3,
    })
    assert bridge_similarity["status"] in {"OK", "NO_MATCH"}
    assert bridge_similarity["result"]["operation"] == "SIMILARITY"

    bridge_env = os.environ.copy()
    repo_root = Path(__file__).resolve().parents[3]
    bridge_env["PYTHONPATH"] = os.pathsep.join((str(repo_root / "src"), str(repo_root / "experiments"),
                                               str(repo_root / "src/gate0"), str(repo_root / "src/gate1"),
                                               str(repo_root / "src/gate2"), str(repo_root / "src/gate3")))
    bridge_env["VIP_FVS_TRUST_CONFIG"] = str(trust_path)
    bridge_env["VIP_FVS_ACTIVATION_SLOT"] = "archive"
    process = subprocess.Popen(
        [sys.executable, "-m", "vip_fvs.bridge", "--manifest", str(manifest_path),
         "--index-root", str(index_root), "--fake-embedder", "--collections-db",
         str(index_root / "bridge-process-collections.sqlite3")],
        cwd=repo_root, env=bridge_env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE)
    def process_request(request_id, operation, arguments):
        assert process.stdin is not None and process.stdout is not None
        process.stdin.write(json.dumps({"protocol_version": 1, "request_id": request_id,
                                        "operation": operation, "arguments": arguments}).encode() + b"\n")
        process.stdin.flush()
        line = process.stdout.readline()
        assert line.endswith(b"\n"), process.stderr.read() if process.stderr else b"bridge exited"
        return json.loads(line)
    try:
        process_search = process_request("process-search", "search", {"query": "synthetic sample"})
        assert process_search["status"] == "OK", process_search
        process_ref = process_search["result"]["candidates"][0]["candidate_ref"]
        assert process_request("process-detail", "candidate_detail",
                               {"candidate_ref": process_ref})["status"] == "OK"
        process_similarity = process_request("process-similarity", "similarity", {
            "candidate_ref": process_ref, "mode": "moment", "top_k": 3})
        assert process_similarity["result"]["operation"] == "SIMILARITY"
    finally:
        if process.stdin and not process.stdin.closed:
            process.stdin.close()
        try:
            process.wait(timeout=20)
        except subprocess.TimeoutExpired:
            process.terminate()
            process.wait(timeout=20)
    assert process.returncode == 0, process.stderr.read() if process.stderr else b"bridge failed"

    trust_path.write_text(trust_path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    restarted = build_trusted_discovery_context(
        index_root=index_root, manifest=evidence.manifest, runtime=runtime,
        semantic_space=evidence.spec.space, engine=SyntheticEngine(),
    )
    restarted_detail = build_candidate_detail_tool(restarted)(bridge_ref)
    assert restarted_detail["status"] == "ERROR"
    assert restarted_detail["error_code"] == "DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED"


def test_real_eg2_representation_admission_rejects_test_doubles_and_admits_verified_receipt():
    from vip_fvs.local_semantic import RealEG2Profile
    from vip_fvs.representation_admission import (
        AdmissionDisposition,
        RealEG2RepresentationEvidence,
        decide_real_eg2_representation_admission,
    )

    profile = RealEG2Profile(
        profile_id="vip07-real-eg2-v1",
        model_identity="google/embeddinggemma-2",
        model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
        weights_sha256="1" * 64,
        processor_digest="2" * 64,
        processor_identity="EmbeddingGemma2Processor",
        encoder_contract_id="vip07-real-eg2-contract-v1",
        preprocessing_id="vip07-real-eg2-preproc-v1",
        prompt_name="Retrieval-query",
        representation_kind="VIDEO_WINDOW",
        dimension=768,
    )

    bad_double = RealEG2RepresentationEvidence(
        profile=profile,
        expected_profile_fingerprint=profile.profile_fingerprint,
        qualification_receipt={"is_qualified_real_eg2": True, "is_test_double": True},
        is_test_double=True,
    )
    assert decide_real_eg2_representation_admission(bad_double).disposition == AdmissionDisposition.INCOMPATIBLE

    unqualified = RealEG2RepresentationEvidence(
        profile=profile,
        expected_profile_fingerprint=profile.profile_fingerprint,
        qualification_receipt={"is_qualified_real_eg2": False, "is_test_double": False},
        is_test_double=False,
    )
    assert decide_real_eg2_representation_admission(unqualified).disposition == AdmissionDisposition.INSUFFICIENT_EVIDENCE

    good = RealEG2RepresentationEvidence(
        profile=profile,
        expected_profile_fingerprint=profile.profile_fingerprint,
        expected_campaign_id="camp-1",
        expected_receipt_sha256="a" * 64,
        qualification_receipt={
            "schema_id": "vip07.real-eg2-qualification-receipt.v1",
            "campaign_id": "camp-1",
            "is_qualified_real_eg2": True,
            "is_test_double": False,
            "profile_fingerprint": profile.profile_fingerprint,
            "qualification_mode": "REAL_EG2",
        },
        is_test_double=False,
    )
    # P13-R02 & P13-R09: self-asserted minimal receipt with mismatched/unverified digest refuses!
    assert decide_real_eg2_representation_admission(good).disposition != AdmissionDisposition.VERIFIED_REUSE

    # F-T05: complete receipt with false incompatibility-refusal predicate refuses admission
    bad_refusal_receipt = {
        "schema_id": "vip07.real-eg2-qualification-receipt.v1",
        "campaign_id": "camp-1",
        "disposition": "QUALIFIED_REAL_EG2",
        "qualification_mode": "REAL_EG2",
        "is_qualified_real_eg2": True,
        "is_test_double": False,
        "profile_fingerprint": profile.profile_fingerprint,
        "profiles": {"point_profile_fingerprint": "a" * 64, "video_profile_fingerprint": profile.profile_fingerprint},
        "model_loads": 1,
        "model_loaded": True,
        "encoded_inputs": 6,
        "artifact_inventory": [{"path": "model.safetensors", "observed_sha256": "1" * 64}],
        "processor_observations": [{"modality": "video", "evidence_scope": "preflight"}],
        "persistence_evidence": {"point_generation_id": "g1", "video_generation_id": "g2"},
        "retrieval_evidence": {
            "point_hit_count": 1,
            "video_hit_count": 1,
            "incompatible_synthetic_read_refused": False,
            "incompatible_profile_read_refused": True,
        },
        "resource_snapshots": [{"elapsed_seconds": 1.0, "peak_rss_bytes": 100, "mps_allocated_bytes": 100, "mps_driver_bytes": 100, "temp_bytes": 100}],
        "input_ledger": [
            {"operation": "text", "status": "EXECUTED"},
            {"operation": "image", "status": "EXECUTED"},
            {"operation": "video", "status": "EXECUTED"},
        ],
    }
    bad_digest = hashlib.sha256(canonical_json(bad_refusal_receipt).encode("utf-8")).hexdigest()
    bad_ev = RealEG2RepresentationEvidence(
        profile=profile,
        expected_profile_fingerprint=profile.profile_fingerprint,
        expected_campaign_id="camp-1",
        expected_receipt_sha256=bad_digest,
        qualification_receipt=bad_refusal_receipt,
        is_test_double=False,
    )
    assert decide_real_eg2_representation_admission(bad_ev).disposition == AdmissionDisposition.INCOMPATIBLE


def test_real_eg2_representation_admission_admits_both_point_and_video_from_trusted_receipt():
    from vip_fvs.local_semantic import RealEG2Profile
    from vip_fvs.representation_admission import (
        AdmissionDisposition,
        RealEG2RepresentationEvidence,
        decide_real_eg2_representation_admission,
    )

    receipt_path = (
        Path(__file__).resolve().parents[3]
        / "docs/agent-runs/2026-12-06-p13-real-eg2-qualification/eg2_qualification_receipt.json"
    )
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    expected_receipt_sha256 = "bac1bfbbe40fe9706d4db079414d1e5773fa2155a6ac08e94e0302d4df199d7b"
    expected_inventory_sha256 = "2769fd6bf11808a068d036c5acc51a7a245a6dd6e77d00d7a0037960cc1f3e50"
    weights_sha256 = "197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79"
    processor_digest = "168f6a08522f3ce5dea596d94d003af2fd691742d4f41fe1f9d8cce76bfbf69c"
    campaign_id = str(receipt["campaign_id"])

    point_profile = RealEG2Profile(
        profile_id="vip07-real-eg2-point-v1",
        model_identity="google/embeddinggemma-2",
        model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
        weights_sha256=weights_sha256,
        processor_digest=processor_digest,
        processor_identity="EmbeddingGemma2Processor",
        encoder_contract_id="vip07-real-eg2-point-contract-v1",
        preprocessing_id="vip07-real-eg2-image-224-v1",
        prompt_name="Retrieval-query",
        artifact_inventory_sha256=expected_inventory_sha256,
        representation_kind="POINT",
    )
    video_profile = RealEG2Profile(
        profile_id="vip07-real-eg2-video-v1",
        model_identity="google/embeddinggemma-2",
        model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
        weights_sha256=weights_sha256,
        processor_digest=processor_digest,
        processor_identity="EmbeddingGemma2Processor",
        encoder_contract_id="vip07-real-eg2-video-contract-v1",
        preprocessing_id="vip07-real-eg2-video-140t-v1",
        prompt_name="Retrieval-query",
        artifact_inventory_sha256=expected_inventory_sha256,
        representation_kind="VIDEO_WINDOW",
    )

    point_decision = decide_real_eg2_representation_admission(
        RealEG2RepresentationEvidence(
            profile=point_profile,
            expected_profile_fingerprint=point_profile.profile_fingerprint,
            expected_campaign_id=campaign_id,
            expected_receipt_sha256=expected_receipt_sha256,
            qualification_receipt=receipt,
            is_test_double=False,
        )
    )
    assert point_decision.disposition == AdmissionDisposition.VERIFIED_REUSE

    video_decision = decide_real_eg2_representation_admission(
        RealEG2RepresentationEvidence(
            profile=video_profile,
            expected_profile_fingerprint=video_profile.profile_fingerprint,
            expected_campaign_id=campaign_id,
            expected_receipt_sha256=expected_receipt_sha256,
            qualification_receipt=receipt,
            is_test_double=False,
        )
    )
    assert video_decision.disposition == AdmissionDisposition.VERIFIED_REUSE

    # Wrong representation: supplying POINT fingerprint for VIDEO_WINDOW profile must refuse.
    wrong_rep = decide_real_eg2_representation_admission(
        RealEG2RepresentationEvidence(
            profile=video_profile,
            expected_profile_fingerprint=point_profile.profile_fingerprint,
            expected_campaign_id=campaign_id,
            expected_receipt_sha256=expected_receipt_sha256,
            qualification_receipt=receipt,
            is_test_double=False,
        )
    )
    assert wrong_rep.disposition == AdmissionDisposition.INCOMPATIBLE

    # Tampered artifact inventory digest in profile must refuse even with valid receipt.
    tampered_inventory_profile = replace(video_profile, artifact_inventory_sha256="f" * 64)
    tampered_decision = decide_real_eg2_representation_admission(
        RealEG2RepresentationEvidence(
            profile=tampered_inventory_profile,
            expected_profile_fingerprint=tampered_inventory_profile.profile_fingerprint,
            expected_campaign_id=campaign_id,
            expected_receipt_sha256=expected_receipt_sha256,
            qualification_receipt=receipt,
            is_test_double=False,
        )
    )
    assert tampered_decision.disposition == AdmissionDisposition.INCOMPATIBLE

    # IC-06: missing artifact_inventory_sha256=None cannot bypass inventory binding
    missing_inv_profile = replace(video_profile, artifact_inventory_sha256=None)
    missing_inv_decision = decide_real_eg2_representation_admission(
        RealEG2RepresentationEvidence(
            profile=missing_inv_profile,
            expected_profile_fingerprint=missing_inv_profile.profile_fingerprint,
            expected_campaign_id=campaign_id,
            expected_receipt_sha256=expected_receipt_sha256,
            qualification_receipt=receipt,
            is_test_double=False,
        )
    )
    assert missing_inv_decision.disposition == AdmissionDisposition.INCOMPATIBLE


def test_direct_modality_synthetic_receipt_cannot_authorize_real_media_admission():
    import hashlib
    from vip_fvs.eg2_model_loader import _build_direct_modality_eg2_profiles
    from vip_fvs.local_semantic import DirectModalityEG2Identity
    from vip_fvs.representation_admission import (
        AdmissionDisposition, RealEG2RepresentationEvidence,
        decide_real_eg2_representation_admission,
    )
    from persistent_local_index.model_space import canonical_json

    digest = lambda value: hashlib.sha256(value.encode()).hexdigest()
    identity = DirectModalityEG2Identity(
        "vip07-real-eg2-point-direct-modality-v2", 2,
        "f9972ac22e696a105c482202646979e33e4b5a1e", digest("inventory"), digest("weights"),
        "EmbeddingGemma2Processor", digest("processor"), digest("tokenizer"), digest("modality"),
        digest("lock"), "runtime", digest("packages"), digest("interpreter"),
        "contract", digest("implementation"), "Retrieval-query", "search result", "prompt",
        "route", "preprocess", "POINT",
    )
    point, video = _build_direct_modality_eg2_profiles(identity)
    binding_sha = digest("trusted-binding")
    persistence = {
        "point_generation_id": "p" * 64,
        "video_generation_id": "v" * 64,
        "video_revision_id": "123e4567-e89b-42d3-a456-426614174000",
    }
    receipt = {
        "schema_id": "vip07.real-eg2-direct-modality-qualification-receipt.v2",
        "campaign_id": "vip07-r215-eg2-shared-retrieval-005",
        "candidate_binding_sha256": binding_sha,
        "operational_scope": "SYNTHETIC_ONLY",
        "profiles": {
            "point_profile_fingerprint": point.profile_fingerprint,
            "video_profile_fingerprint": video.profile_fingerprint,
        },
        "profile_fingerprint": point.profile_fingerprint,
        "expected_index_identities": dict(persistence),
        "persistence_evidence": dict(persistence),
    }
    evidence = RealEG2RepresentationEvidence(
        profile=point,
        expected_profile_fingerprint=point.profile_fingerprint,
        expected_campaign_id="vip07-r215-eg2-shared-retrieval-005",
        expected_receipt_sha256=hashlib.sha256(canonical_json(receipt).encode()).hexdigest(),
        qualification_receipt=receipt,
        expected_candidate_binding_sha256=binding_sha,
    )

    decision = decide_real_eg2_representation_admission(evidence)
    assert decision.disposition == AdmissionDisposition.INSUFFICIENT_EVIDENCE
    assert decision.reason == "SYNTHETIC_ONLY_NOT_REAL_MEDIA_AUTHORITY"
