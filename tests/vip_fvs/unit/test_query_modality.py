from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest


def _query_modality_api():
    from vip_fvs import query_modality

    return query_modality


def test_text_envelope_normalizes_round_trips_and_legacy_text_retrieval_remains_compatible(
    monkeypatch, tmp_path
):
    api = _query_modality_api()
    from vip_fvs import retrieval_adapter as adapter

    envelope = api.QueryEnvelope.from_text("  harbor\n  lights  ")
    assert envelope.modality is api.QueryModality.TEXT
    assert envelope.text == "harbor lights"
    assert envelope.capability is api.CapabilityLevel.EXECUTABLE
    assert envelope.availability is api.ModalityAvailability.AVAILABLE
    assert api.QueryEnvelope.from_dict(envelope.to_dict()) == envelope

    hit = SimpleNamespace(query="harbor lights", rank=0, score=0.75)
    calls = []

    class Engine:
        def build_generation_spec(self, space):
            calls.append(("build", space))
            return SimpleNamespace(generation_id="g", space_id="s")

        def index_source(self, path, root, spec, image_embedder):
            calls.append(("index", Path(path), Path(root)))

        def query(self, root, spec, texts, text_embedder, *, top_k):
            calls.append(("query", tuple(texts), top_k))
            return {text: (hit,) for text in texts}

    binding = {"source_path": tmp_path / "source.mp4", "source_sha256": "a" * 64}
    result = adapter.retrieve(
        binding, envelope, tmp_path / "index", fake_embedder=True, engine=Engine()
    )
    assert result.hits == (hit,)
    assert calls[-1] == ("query", ("harbor lights",), 5)

    legacy = adapter.retrieve(
        binding, "harbor lights", tmp_path / "index", fake_embedder=True, engine=Engine()
    )
    assert legacy.hits == (hit,)


@pytest.mark.parametrize("modality", ["IMAGE_REFERENCE", "VIDEO_REFERENCE"])
def test_reference_envelopes_require_opaque_identity_and_provenance_and_round_trip(modality):
    api = _query_modality_api()
    selected = api.QueryModality[modality]
    reference = api.ReferenceQuery(
        reference_id="asset-ref:clip-17",
        provenance_ref="ingest-run:run-9",
        source_revision_ref="source-revision:rev-2",
        interval=api.CoarseReferenceInterval(1.25, 4.5),
    )
    envelope = api.QueryEnvelope.from_reference(selected, reference)

    assert envelope.reference == reference
    assert envelope.capability is api.CapabilityLevel.DECLARED
    assert envelope.availability is api.ModalityAvailability.NOT_AVAILABLE
    assert api.QueryEnvelope.from_dict(envelope.to_dict()) == envelope

    with pytest.raises((TypeError, ValueError)):
        api.ReferenceQuery(reference_id="/private/media/clip.mp4", provenance_ref="p", source_revision_ref="r")
    with pytest.raises((TypeError, ValueError)):
        api.ReferenceQuery(reference_id="C:clip.mp4", provenance_ref="p", source_revision_ref="r")
    with pytest.raises((TypeError, ValueError)):
        api.ReferenceQuery(reference_id=b"embedded-media", provenance_ref="p", source_revision_ref="r")
    with pytest.raises((TypeError, ValueError)):
        api.ReferenceQuery(reference_id="asset-ref:x", provenance_ref="", source_revision_ref="r")


@pytest.mark.parametrize("modality", ["IMAGE_REFERENCE", "VIDEO_REFERENCE"])
def test_unsupported_reference_execution_fails_before_embed_query_or_index_mutation(
    modality, tmp_path
):
    api = _query_modality_api()
    from vip_fvs import retrieval_adapter as adapter

    envelope = api.QueryEnvelope.from_reference(
        api.QueryModality[modality],
        api.ReferenceQuery("asset-ref:x", "ingest-run:y", "source-revision:z"),
    )
    effects = []

    class Engine:
        def build_generation_spec(self, space):
            effects.append("build_generation_spec")
            return SimpleNamespace(generation_id="g", space_id="s")

        def index_source(self, *args):
            effects.append("index_source")

        def query(self, *args, **kwargs):
            effects.append("query")

    def image_embedder(paths):
        effects.append("image_embed")
        raise AssertionError("unsupported modality must fail before image embedding")

    def text_embedder(texts):
        effects.append("text_embed")
        raise AssertionError("unsupported modality must not fall back to text")

    with pytest.raises(adapter.UnsupportedModalityError):
        adapter.retrieve(
            {"source_path": tmp_path / "source.mp4", "source_sha256": "a" * 64},
            envelope,
            tmp_path / "index",
            image_embedder=image_embedder,
            text_embedder=text_embedder,
            semantic_space=adapter.fake_semantic_space(),
            engine=Engine(),
        )
    assert effects == []
    assert not (tmp_path / "index").exists()


def test_declared_capability_is_not_executable_even_with_matching_vector_dimensions():
    api = _query_modality_api()
    reference = api.ReferenceQuery("asset-ref:x", "ingest-run:y", "source-revision:z")
    declared = api.QueryEnvelope.from_reference(api.QueryModality.IMAGE_REFERENCE, reference)

    assert declared.capability is api.CapabilityLevel.DECLARED
    assert declared.availability is api.ModalityAvailability.NOT_AVAILABLE
    # An equal vector dimension is deliberately irrelevant to whether the
    # image-reference seam is executable.
    text_embedding_dim = image_embedding_dim = 768
    assert text_embedding_dim == image_embedding_dim
    with pytest.raises((TypeError, ValueError)):
        api.QueryEnvelope(
            modality=api.QueryModality.IMAGE_REFERENCE,
            reference=reference,
            capability=api.CapabilityLevel.EXECUTABLE,
            availability=api.ModalityAvailability.AVAILABLE,
        )


def test_coarse_reference_interval_is_nonbinding_provenance_not_measured_source_pts_authority():
    api = _query_modality_api()
    interval = api.CoarseReferenceInterval(2.0, 6.0)
    envelope = api.QueryEnvelope.from_reference(
        api.QueryModality.VIDEO_REFERENCE,
        api.ReferenceQuery("asset-ref:x", "ingest-run:y", "source-revision:z", interval),
    )
    payload = envelope.to_dict()["reference"]["interval"]

    assert payload == {"start_seconds": 2.0, "end_seconds": 6.0, "timebase": "seconds"}
    assert not {"evidence_class", "source_pts", "binding_eligible", "edit_boundary"} & set(payload)
    with pytest.raises((TypeError, ValueError)):
        api.CoarseReferenceInterval(-0.1, 1.0)
    with pytest.raises((TypeError, ValueError)):
        api.CoarseReferenceInterval(2.0, 2.0)


def test_phrase_lookup_returns_versioned_alias_suggestion_without_rewriting_query():
    result = _query_modality_api().resolve_terminology("dansçı plie yapıyor")
    assert result.original_query == "dansçı plie yapıyor"
    assert result.canonical_terms == ("plié",)
    assert result.status is _query_modality_api().TerminologyStatus.ALIAS


def test_legacy_develope_alias_and_turkish_dotted_dotless_i_are_preserved():
    api = _query_modality_api()
    assert api.resolve_terminology("develope").canonical_terms == ("développé",)
    assert api.resolve_terminology("ATITUD").canonical_terms == ("attitude",)


def test_broad_legacy_attitude_semantics_remain_distinct_from_specific_pose():
    api = _query_modality_api()
    assert api.resolve_terminology("attitude").canonical_terms == ("attitude",)
    assert api.resolve_terminology("atitüd").canonical_terms == ("attitude",)
    assert api.resolve_terminology("attitude derrière").canonical_terms == ("attitude derrière",)


def test_ambiguity_survives_when_arabesk_occurs_inside_descriptive_text():
    api = _query_modality_api()
    result = api.resolve_terminology("dancer near arabesk on stage")
    assert result.status is api.TerminologyStatus.AMBIGUOUS
    assert result.matches[0].ambiguous is True


def test_f69_01_text_remains_executable_and_declared_reference_remains_non_executable():
    api = _query_modality_api()
    text_env = api.QueryEnvelope.from_text("arabesque")
    assert text_env.executable is True
    assert text_env.capability is api.CapabilityLevel.EXECUTABLE

    ref = api.ReferenceQuery(reference_id="ref-1", provenance_ref="prov-1", source_revision_ref="rev-1")
    img_env = api.QueryEnvelope.from_reference(api.QueryModality.IMAGE_REFERENCE, ref)
    assert img_env.executable is False
    assert img_env.capability is api.CapabilityLevel.DECLARED
    assert img_env.availability is api.ModalityAvailability.NOT_AVAILABLE

    # Serialized executable capability injection is refused
    forged = {
        "modality": "IMAGE_REFERENCE",
        "reference": {"reference_id": "ref-1", "provenance_ref": "prov-1", "source_revision_ref": "rev-1", "interval": None},
        "capability": "EXECUTABLE",
        "availability": "AVAILABLE",
    }
    with pytest.raises(ValueError, match="REFERENCE_MODALITY_NOT_EXECUTABLE"):
        api.QueryEnvelope.from_dict(forged)


def test_f69_01_explicit_capability_gate_activates_reference_without_forging_pts():
    api = _query_modality_api()
    interval = api.CoarseReferenceInterval(start_seconds=1.0, end_seconds=2.5, timebase="seconds")
    ref = api.ReferenceQuery(
        reference_id="ref-1", provenance_ref="prov-1", source_revision_ref="rev-1", interval=interval
    )
    gate = api.ReferenceCapabilityGate(
        allow_image_reference=True,
        allow_video_reference=False,
        runtime_identity="a" * 64,
    )
    activated = api.QueryEnvelope.activate_reference(
        api.QueryModality.IMAGE_REFERENCE,
        ref,
        gate=gate,
    )
    assert activated.executable is True
    assert activated.capability is api.CapabilityLevel.EXECUTABLE
    assert activated.availability is api.ModalityAvailability.AVAILABLE
    assert activated.coarse_interval_is_native_pts is False

    # Disabled modality in gate is refused
    with pytest.raises(PermissionError, match="REFERENCE_CAPABILITY_NOT_AUTHORIZED"):
        api.QueryEnvelope.activate_reference(api.QueryModality.VIDEO_REFERENCE, ref, gate=gate)


def test_f70_01_string_modality_bypass_and_gate_validation_refused():
    api = _query_modality_api()
    ref = api.ReferenceQuery(reference_id="ref-1", provenance_ref="prov-1", source_revision_ref="rev-1")
    gate = api.ReferenceCapabilityGate(
        allow_image_reference=False,
        allow_video_reference=False,
        runtime_identity="a" * 64,
    )
    # Plain string modality must be rejected before authorization
    with pytest.raises(ValueError, match="UNSUPPORTED_QUERY_MODALITY"):
        api.QueryEnvelope.activate_reference("IMAGE_REFERENCE", ref, gate=gate)

    # Non-bool gate flags refused
    with pytest.raises(ValueError, match="REFERENCE_CAPABILITY_GATE_INVALID"):
        api.ReferenceCapabilityGate(allow_image_reference=1, allow_video_reference=False, runtime_identity="a" * 64)


def test_activated_descriptor_without_trusted_context_refused():
    api = _query_modality_api()
    ref = api.ReferenceQuery(reference_id="ref-1", provenance_ref="prov-1", source_revision_ref="rev-1")
    desc = api.ActivatedReferenceQuery(
        modality=api.QueryModality.IMAGE_REFERENCE,
        reference=ref,
        runtime_identity="a" * 64,
    )
    with pytest.raises(PermissionError, match="REFERENCE_TRUSTED_CONTEXT_REQUIRED"):
        api.validate_reference_consumption(desc, target_representation="POINT", trusted_context=None)


def test_reference_runtime_profile_mismatch_refused():
    from types import SimpleNamespace
    api = _query_modality_api()
    ref = api.ReferenceQuery(reference_id="ref-1", provenance_ref="prov-1", source_revision_ref="rev-1")
    gate = api.ReferenceCapabilityGate(allow_image_reference=True, allow_video_reference=True, runtime_identity="a" * 64)
    desc = api.QueryEnvelope.activate_reference(api.QueryModality.IMAGE_REFERENCE, ref, gate=gate)
    ctx = api.TrustedReferenceConsumptionContext(
        allow_image_reference=True,
        allow_video_reference=True,
        expected_point_runtime_identity="b" * 64,
        expected_video_profile_fingerprint="c" * 64,
    )
    admitted = SimpleNamespace(reference_id="ref-1", source_revision_id="rev-1", media_sha256="f" * 64)
    with pytest.raises(ValueError, match="REFERENCE_RUNTIME_IDENTITY_MISMATCH"):
        api.validate_reference_consumption(desc, target_representation="POINT", trusted_context=ctx, actual_runtime_identity="b" * 64, admitted_reference=admitted)


def test_reference_representation_mismatch_refused():
    from types import SimpleNamespace
    api = _query_modality_api()
    ref = api.ReferenceQuery(reference_id="ref-1", provenance_ref="prov-1", source_revision_ref="rev-1")
    gate = api.ReferenceCapabilityGate(allow_image_reference=True, allow_video_reference=True, runtime_identity="a" * 64)
    desc = api.QueryEnvelope.activate_reference(api.QueryModality.IMAGE_REFERENCE, ref, gate=gate)
    ctx = api.TrustedReferenceConsumptionContext(
        allow_image_reference=True,
        allow_video_reference=True,
        expected_point_runtime_identity="a" * 64,
        expected_video_profile_fingerprint="a" * 64,
    )
    admitted = SimpleNamespace(reference_id="ref-1", source_revision_id="rev-1", media_sha256="f" * 64)
    with pytest.raises(ValueError, match="REFERENCE_REPRESENTATION_MISMATCH"):
        api.validate_reference_consumption(desc, target_representation="VIDEO_WINDOW", trusted_context=ctx, actual_runtime_identity="a" * 64, admitted_reference=admitted)


def test_reference_consumption_valid_trusted_context():
    from types import SimpleNamespace
    api = _query_modality_api()
    ref = api.ReferenceQuery(reference_id="ref-1", provenance_ref="prov-1", source_revision_ref="rev-1")
    gate = api.ReferenceCapabilityGate(allow_image_reference=True, allow_video_reference=False, runtime_identity="a" * 64)
    desc = api.QueryEnvelope.activate_reference(api.QueryModality.IMAGE_REFERENCE, ref, gate=gate)
    ctx = api.TrustedReferenceConsumptionContext(
        allow_image_reference=True,
        allow_video_reference=False,
        expected_point_runtime_identity="a" * 64,
        expected_video_profile_fingerprint=None,
    )
    admitted = SimpleNamespace(reference_id="ref-1", source_revision_id="rev-1", media_sha256="f" * 64)
    api.validate_reference_consumption(desc, target_representation="POINT", trusted_context=ctx, actual_runtime_identity="a" * 64, admitted_reference=admitted)


def test_reference_consumption_rejects_unadmitted_reference():
    api = _query_modality_api()
    ref = api.ReferenceQuery(reference_id="ref-1", provenance_ref="prov-1", source_revision_ref="rev-1")
    gate = api.ReferenceCapabilityGate(allow_image_reference=True, allow_video_reference=False, runtime_identity="a" * 64)
    desc = api.QueryEnvelope.activate_reference(api.QueryModality.IMAGE_REFERENCE, ref, gate=gate)
    ctx = api.TrustedReferenceConsumptionContext(
        allow_image_reference=True,
        allow_video_reference=False,
        expected_point_runtime_identity="a" * 64,
        expected_video_profile_fingerprint=None,
    )
    with pytest.raises(ValueError, match="REFERENCE_ADMISSION_REQUIRED"):
        api.validate_reference_consumption(
            desc,
            target_representation="POINT",
            trusted_context=ctx,
            actual_runtime_identity="a" * 64,
            admitted_reference=None,
        )


def test_reference_consumption_rejects_different_admitted_reference():
    from types import SimpleNamespace
    api = _query_modality_api()
    ref = api.ReferenceQuery(reference_id="ref-1", provenance_ref="prov-1", source_revision_ref="rev-1")
    gate = api.ReferenceCapabilityGate(allow_image_reference=True, allow_video_reference=False, runtime_identity="a" * 64)
    desc = api.QueryEnvelope.activate_reference(api.QueryModality.IMAGE_REFERENCE, ref, gate=gate)
    ctx = api.TrustedReferenceConsumptionContext(
        allow_image_reference=True,
        allow_video_reference=False,
        expected_point_runtime_identity="a" * 64,
        expected_video_profile_fingerprint=None,
    )
    other_admitted = SimpleNamespace(reference_id="ref-OTHER", source_revision_id="rev-1", media_sha256="f" * 64)
    with pytest.raises(ValueError, match="REFERENCE_ADMISSION_MISMATCH"):
        api.validate_reference_consumption(
            desc,
            target_representation="POINT",
            trusted_context=ctx,
            actual_runtime_identity="a" * 64,
            admitted_reference=other_admitted,
        )


def test_reference_consumption_rejects_actual_runtime_profile_mismatch():
    from types import SimpleNamespace
    api = _query_modality_api()
    ref = api.ReferenceQuery(reference_id="ref-1", provenance_ref="prov-1", source_revision_ref="rev-1")
    gate = api.ReferenceCapabilityGate(allow_image_reference=True, allow_video_reference=False, runtime_identity="a" * 64)
    desc = api.QueryEnvelope.activate_reference(api.QueryModality.IMAGE_REFERENCE, ref, gate=gate)
    ctx = api.TrustedReferenceConsumptionContext(
        allow_image_reference=True,
        allow_video_reference=False,
        expected_point_runtime_identity="a" * 64,
        expected_video_profile_fingerprint=None,
    )
    admitted = SimpleNamespace(reference_id="ref-1", source_revision_id="rev-1", media_sha256="f" * 64)
    with pytest.raises(ValueError, match="REFERENCE_RUNTIME_IDENTITY_MISMATCH"):
        api.validate_reference_consumption(
            desc,
            target_representation="POINT",
            trusted_context=ctx,
            actual_runtime_identity="b" * 64,
            admitted_reference=admitted,
        )


def test_reference_consumption_rejects_invalid_context_flags():
    api = _query_modality_api()
    with pytest.raises(ValueError, match="REFERENCE_TRUSTED_CONTEXT_INVALID"):
        api.TrustedReferenceConsumptionContext(
            allow_image_reference=1,
            allow_video_reference=False,
            expected_point_runtime_identity="a" * 64,
        )


def test_reference_consumption_accepts_bound_synthetic_point_context():
    from types import SimpleNamespace
    api = _query_modality_api()
    ref = api.ReferenceQuery(reference_id="ref-1", provenance_ref="prov-1", source_revision_ref="rev-1")
    gate = api.ReferenceCapabilityGate(allow_image_reference=True, allow_video_reference=False, runtime_identity="a" * 64)
    desc = api.QueryEnvelope.activate_reference(api.QueryModality.IMAGE_REFERENCE, ref, gate=gate)
    ctx = api.TrustedReferenceConsumptionContext(
        allow_image_reference=True,
        allow_video_reference=False,
        expected_point_runtime_identity="a" * 64,
        expected_video_profile_fingerprint=None,
    )
    admitted = SimpleNamespace(reference_id="ref-1", source_revision_id="rev-1", media_sha256="f" * 64)
    api.validate_reference_consumption(
        desc,
        target_representation="POINT",
        trusted_context=ctx,
        actual_runtime_identity="a" * 64,
        admitted_reference=admitted,
    )


def test_reference_consumption_accepts_bound_synthetic_video_context():
    from types import SimpleNamespace
    api = _query_modality_api()
    ref = api.ReferenceQuery(reference_id="ref-v1", provenance_ref="prov-1", source_revision_ref="rev-1")
    gate = api.ReferenceCapabilityGate(allow_image_reference=False, allow_video_reference=True, runtime_identity="c" * 64)
    desc = api.QueryEnvelope.activate_reference(api.QueryModality.VIDEO_REFERENCE, ref, gate=gate)
    ctx = api.TrustedReferenceConsumptionContext(
        allow_image_reference=False,
        allow_video_reference=True,
        expected_point_runtime_identity=None,
        expected_video_profile_fingerprint="c" * 64,
    )
    admitted = SimpleNamespace(reference_id="ref-v1", source_revision_id="rev-1", media_sha256="e" * 64)
    api.validate_reference_consumption(
        desc,
        target_representation="VIDEO_WINDOW",
        trusted_context=ctx,
        actual_profile_fingerprint="c" * 64,
        admitted_reference=admitted,
    )
