"""Ordinary V2 BUILD composition boundary."""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timezone
import hashlib
import json
import os
import resource
import stat
import sys
import time
from pathlib import Path
from types import MappingProxyType
from typing import Sequence

from gate0.canonical_json import canonical_bytes


_EVIDENCE_FIELDS = frozenset({
    "schema_id", "classification", "release_sha256", "source_rights_sha256",
    "source_rights_trust_config_sha256", "source_rights_trust_status_sha256", "source_id", "source_revision",
    "build_trust_config_sha256", "build_trust_status_sha256", "attempt_id",
    "derived_reservation_id", "signed_reservation_id", "reservation_record_sha256",
    "constructor_claim_sha256", "precall_binding_sha256", "workload_sha256",
    "window_fingerprints", "prepared_frame_ids", "pts_timebase_evidence_sha256",
    "application_commit", "application_tree", "implementation_digests", "model_revision",
    "model_inventory_sha256", "weights_sha256", "processor_digest", "runtime_lock_sha256",
    "package_set_sha256", "effective_modality_config_sha256", "point_profile_fingerprint",
    "video_profile_fingerprint", "encoded_input_count", "constructor_count",
    "resource_observations", "resource_ceilings", "terminal_disposition", "output_root",
    "generation_id", "revision_id", "output_inventory_sha256", "seal_raw_sha256",
})
_EVIDENCE_DIGESTS = frozenset(name for name in _EVIDENCE_FIELDS if name.endswith("sha256"))
_EVIDENCE_RESOURCE_OBSERVATIONS = frozenset({"rss_bytes", "mps_driver_bytes", "temp_bytes"})
_EVIDENCE_RESOURCE_CEILINGS = frozenset({
    "max_model_loads", "max_encoded_inputs", "max_wall_clock_seconds", "max_rss_bytes",
    "max_mps_driver_bytes", "max_temp_bytes",
})


class OrdinaryV2BuildDenied(ValueError):
    """An ordinary V2 BUILD failed its closed contract."""


@dataclass(frozen=True)
class OrdinaryV2BuildCompletionEvidence:
    """Closed canonical BUILD completion record, still non-authorizing by itself."""

    _raw: bytes
    _seal: object

    @classmethod
    def from_mapping(cls, value: object) -> "OrdinaryV2BuildCompletionEvidence":
        if not isinstance(value, dict) or set(value) != _EVIDENCE_FIELDS:
            raise ValueError("ordinary BUILD evidence fields are not closed")
        if value["schema_id"] != "vip07.ordinary-v2-build-evidence.v1":
            raise ValueError("unsupported ordinary BUILD evidence schema")
        if value["classification"] not in {"TEST_ONLY_NONQUALIFYING", "OPERATIONAL"}:
            raise ValueError("ordinary BUILD evidence classification is invalid")
        for name in _EVIDENCE_DIGESTS:
            digest = value[name]
            if (type(digest) is not str or len(digest) != 64
                    or any(char not in "0123456789abcdef" for char in digest)):
                raise ValueError(f"ordinary BUILD evidence digest is invalid: {name}")
        for name in _EVIDENCE_FIELDS - _EVIDENCE_DIGESTS - {
            "implementation_digests", "window_fingerprints", "prepared_frame_ids",
            "resource_observations", "resource_ceilings", "encoded_input_count", "constructor_count",
        }:
            if type(value[name]) is not str or not value[name]:
                raise ValueError(f"ordinary BUILD evidence text is invalid: {name}")
        if value["terminal_disposition"] not in {
            "SUCCEEDED", "FAILED", "INTERRUPTED", "EXPIRED", "CANCELLED", "NOT_REAPED",
        }:
            raise ValueError("ordinary BUILD evidence terminal disposition is invalid")
        if (type(value["encoded_input_count"]) is not int or value["encoded_input_count"] < 0
                or type(value["constructor_count"]) is not int or value["constructor_count"] < 0
                or (value["terminal_disposition"] == "SUCCEEDED" and value["constructor_count"] != 1)):
            raise ValueError("ordinary BUILD evidence execution counts are invalid")
        if (not isinstance(value["window_fingerprints"], list) or not value["window_fingerprints"]
                or not isinstance(value["prepared_frame_ids"], list) or not value["prepared_frame_ids"]
                or any(type(item) is not str or not item for item in value["prepared_frame_ids"])
                or any(type(item) is not str or len(item) != 64
                       or any(c not in "0123456789abcdef" for c in item)
                       for item in value["window_fingerprints"])):
            raise ValueError("ordinary BUILD evidence workload lists are invalid")
        if (type(value["implementation_digests"]) is not dict or not value["implementation_digests"]):
            raise ValueError("ordinary BUILD evidence implementation identity is invalid")
        for path, digest in value["implementation_digests"].items():
            if (type(path) is not str or not path.startswith("src/vip_fvs/")
                    or ".." in Path(path).parts or "\\" in path):
                raise ValueError("ordinary BUILD evidence implementation path is invalid")
            if type(digest) is not str or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
                raise ValueError("ordinary BUILD evidence implementation digest is invalid")
        observations, ceilings = value["resource_observations"], value["resource_ceilings"]
        if (not isinstance(observations, dict) or set(observations) != _EVIDENCE_RESOURCE_OBSERVATIONS
                or any(v is not None and (type(v) is not int or v < 0) for v in observations.values())):
            raise ValueError("ordinary BUILD evidence resource observation is invalid")
        if (not isinstance(ceilings, dict) or set(ceilings) != _EVIDENCE_RESOURCE_CEILINGS
                or any(type(v) is not int or v <= 0 for v in ceilings.values())):
            raise ValueError("ordinary BUILD evidence resource ceilings are invalid")
        output_root = Path(value["output_root"])
        if (not output_root.is_absolute() or str(output_root) != value["output_root"]
                or any(part in {".", ".."} for part in output_root.parts)):
            raise ValueError("ordinary BUILD evidence output root is not canonical")
        raw = canonical_bytes(value)
        return cls(raw, _COMPLETION_EVIDENCE_SEAL)

    def __post_init__(self) -> None:
        if self._seal is not _COMPLETION_EVIDENCE_SEAL or type(self._raw) is not bytes:
            raise TypeError("ordinary BUILD completion evidence is not verifier-issued")

    def to_bytes(self) -> bytes:
        return self._raw

    def to_mapping(self) -> MappingProxyType:
        return MappingProxyType(json.loads(self._raw.decode("utf-8")))

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self._raw).hexdigest()


_COMPLETION_EVIDENCE_SEAL = object()


@dataclass(frozen=True)
class OrdinaryV2BuildReceipt:
    generation_id: str
    revision_id: str
    attempt_id: str
    signed_reservation_id: str
    reservation_record_sha256: str
    workload_sha256: str
    window_fingerprints: tuple[str, ...]
    seal_receipt: dict[str, object]
    build_evidence_sha256: str
    test_only: bool
    admission_state: str = "NOT_ADMITTED"
    semantic_quality: str = "NOT_OBSERVED"


def _build_prepared_video_revision(
    *, model_root: str | Path, direct_identity: object, profiles: Sequence[object],
    release: object, reservation: object, binding: object, expected_scope: object,
    video_spec: object, windows: Sequence[object], sentence_transformer_cls: object,
    torch_module: object, index_root: Path, test_fixture: bool,
) -> OrdinaryV2BuildReceipt:
    """Shared ordered persistence path; authority classification is fixed by its private caller."""
    from persistent_local_index.video_persistence import (
        VideoBuildSpec, append_video_window, begin_video_finalization,
        build_video_identity, open_video_revision, resume_video_finalization,
        video_revision_paths,
    )
    from .eg2_candidate_identity import _ordinary_v2_build_test_scope, ordinary_v2_build_loader_scope
    from .eg2_model_loader import load_controlled_local_eg2_runtime
    from .eg2_runtime import OrderedVideoWindow, ProcessorReceipt, VideoEmbeddingBatch
    from .local_semantic import CheckedRealEG2Runtime
    from .ordinary_v2_build_authority import (
        OrdinaryV2BuildReservation, VerifiedOrdinaryV2BuildRelease,
        _RELEASE_SEAL, _RESERVATION_SEAL,
    )
    from .source_authority.contracts import OrdinaryV2BuildScope
    import numpy as np

    if (type(release) is not VerifiedOrdinaryV2BuildRelease or release._seal is not _RELEASE_SEAL
            or release.test_only is not test_fixture or type(reservation) is not OrdinaryV2BuildReservation
            or reservation._seal is not _RESERVATION_SEAL or reservation.test_only is not test_fixture
            or type(expected_scope) is not OrdinaryV2BuildScope
            or release.payload.scope != expected_scope):
        raise OrdinaryV2BuildDenied("BUILD_AUTHORITY_CLASSIFICATION_OR_SCOPE_INVALID")
    if type(video_spec) is not VideoBuildSpec or not isinstance(index_root, Path):
        raise OrdinaryV2BuildDenied("FIXTURE_WORKLOAD_OR_ROOT_INVALID")
    windows = tuple(windows)
    if (not windows or any(type(window) is not OrderedVideoWindow for window in windows)
            or len(windows) != len(expected_scope.window_fingerprints)):
        raise OrdinaryV2BuildDenied("FIXTURE_WINDOW_SET_INVALID")
    workload = build_video_identity(video_spec)
    paths = video_revision_paths(index_root, workload.video_generation_id, workload.video_revision_id)
    if (str(index_root) != expected_scope.output_root
            or workload.video_generation_id != expected_scope.generation_id
            or workload.video_revision_id != expected_scope.revision_id
            or tuple(item["window_fingerprint"] for item in workload.expected_coverage)
            != expected_scope.window_fingerprints):
        raise OrdinaryV2BuildDenied("FIXTURE_WORKLOAD_EXPECTATION_MISMATCH")
    from .eg2_runtime import ordered_video_window_fingerprint
    actual_fingerprints = tuple(ordered_video_window_fingerprint(window) for window in windows)
    if actual_fingerprints != expected_scope.window_fingerprints:
        raise OrdinaryV2BuildDenied("FIXTURE_WINDOW_ORDER_OR_IDENTITY_MISMATCH")
    frame_ids = tuple(frame.frame_id for window in windows for frame in window.frames)
    if frame_ids != expected_scope.prepared_frame_ids:
        raise OrdinaryV2BuildDenied("FIXTURE_PREPARED_FRAME_SET_MISMATCH")
    if len(windows) > expected_scope.max_encoded_inputs or expected_scope.max_model_loads != 1:
        raise OrdinaryV2BuildDenied("FIXTURE_SIGNED_BUDGET_INVALID")

    started = time.monotonic()
    observed = {"rss_bytes": 0, "mps_driver_bytes": None, "temp_bytes": 0}

    def sample_budget(paths=None):
        if time.monotonic() - started >= expected_scope.max_wall_clock_seconds:
            raise OrdinaryV2BuildDenied("BUILD_DEADLINE_EXCEEDED")
        rss = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        rss_bytes = rss if sys.platform == "darwin" else rss * 1024
        observed["rss_bytes"] = max(observed["rss_bytes"], rss_bytes)
        if not test_fixture:
            budget_torch = torch_module
            if budget_torch is None:
                import torch as budget_torch
            try:
                mps_bytes = int(budget_torch.mps.driver_allocated_memory())
            except Exception as exc:
                raise OrdinaryV2BuildDenied("BUILD_MPS_RESOURCE_OBSERVATION_UNAVAILABLE") from exc
            if mps_bytes < 0:
                raise OrdinaryV2BuildDenied("BUILD_MPS_RESOURCE_OBSERVATION_INVALID")
            prior = observed["mps_driver_bytes"] or 0
            observed["mps_driver_bytes"] = max(prior, mps_bytes)
        if paths is not None:
            temp_bytes = 0
            for output in paths.root.rglob("*"):
                info = output.lstat()
                if stat.S_ISLNK(info.st_mode):
                    raise OrdinaryV2BuildDenied("BUILD_OUTPUT_SYMLINK_REFUSED")
                if stat.S_ISREG(info.st_mode):
                    temp_bytes += info.st_size
            observed["temp_bytes"] = max(observed["temp_bytes"], temp_bytes)
        if (observed["rss_bytes"] > expected_scope.max_rss_bytes
                or (observed["mps_driver_bytes"] is not None
                    and observed["mps_driver_bytes"] > expected_scope.max_mps_driver_bytes)
                or observed["temp_bytes"] > expected_scope.max_temp_bytes):
            raise OrdinaryV2BuildDenied("BUILD_RESOURCE_CEILING_EXCEEDED")

    processor_observations: list[dict[str, object]] = []
    model_entry_observations: list[dict[str, object]] = []
    scope_factory = _ordinary_v2_build_test_scope if test_fixture else ordinary_v2_build_loader_scope
    with scope_factory(release, reservation):
        _point_runtime, video_runtime = load_controlled_local_eg2_runtime(
            model_root=model_root, model_revision=expected_scope.model_revision,
            weights_sha256=expected_scope.weights_sha256, processor_digest=expected_scope.processor_digest,
            processor_observations_out=processor_observations,
            artifact_inventory_sha256=expected_scope.model_inventory_sha256,
            representation_version="direct-modality-v2", direct_modality_identity=direct_identity,
            expected_profile_fingerprints=(profiles[0].profile_fingerprint, profiles[1].profile_fingerprint),
            precall_binding=binding, expected_binding_digest=binding.sha256,
            expected_binding_values=expected_scope.to_dict(), model_entry_observations_out=model_entry_observations,
            _sentence_transformer_cls=sentence_transformer_cls,
            _torch_module=torch_module,
            _offline_override_for_test=test_fixture,
        )
    sample_budget()
    if type(video_runtime) is not CheckedRealEG2Runtime or video_runtime.profile.representation_kind != "VIDEO_WINDOW":
        raise OrdinaryV2BuildDenied("FIXTURE_VIDEO_RUNTIME_NOT_CONTROLLED")

    if test_fixture:
        # Keep image payloads synthetic while traversing the genuine shared loader.
        def fixture_encoder(values):
            submitted = tuple(values)
            vectors = np.zeros((len(submitted), video_runtime.profile.dimension), dtype=np.float32)
            vectors[:, 0] = 1.0
            return VideoEmbeddingBatch(
                vectors,
                tuple(ProcessorReceipt(
                    ordered_video_window_fingerprint(window), tuple(frame.frame_id for frame in window.frames),
                    tuple(frame.decoded_input_sha256 for frame in window.frames), len(window.frames), None,
                    "preflight", None, None,
                ) for window in submitted),
            )

        video_runtime = replace(video_runtime, video_encoder=fixture_encoder)
    with open_video_revision(paths, workload, create=True) as store:
        for ordinal, window in enumerate(windows):
            sample_budget(paths)
            from .eg2_candidate_identity import (
                _validate_ordinary_v2_build_binding_for_test, validate_ordinary_v2_build_binding,
            )
            validate_binding = (_validate_ordinary_v2_build_binding_for_test if test_fixture
                                else validate_ordinary_v2_build_binding)
            validate_binding(
                binding, expected_digest=binding.sha256, expected_values=expected_scope.to_dict(),
                release=release, reservation=reservation, now_utc=datetime.now(timezone.utc),
            )
            batch = video_runtime.encode_video_windows((window,))
            if len(batch.receipts) != 1 or batch.vectors.shape[0] != 1:
                raise OrdinaryV2BuildDenied("FIXTURE_ENCODER_RETURN_CONTRACT_INVALID")
            expected = workload.expected_coverage[ordinal]
            append_video_window(store, window, batch.receipts[0], expected["occurrence_bindings"], batch.vectors[0])
            sample_budget(paths)
        sample_budget(paths)
        begin_video_finalization(store)
    seal = resume_video_finalization(paths, workload)
    sample_budget(paths)
    inventory = {
        "manifest": hashlib.sha256(paths.manifest.read_bytes()).hexdigest(),
        "database": hashlib.sha256(paths.database.read_bytes()).hexdigest(),
        "vectors": hashlib.sha256(paths.vectors.read_bytes()).hexdigest(),
        "seal": hashlib.sha256(paths.seal_receipt.read_bytes()).hexdigest(),
    }
    output_inventory_sha256 = hashlib.sha256(canonical_bytes(inventory)).hexdigest()
    reservation_raw = Path(reservation.record_path).read_bytes()
    claim_raw = Path(reservation.record_path).with_name(
        reservation.reservation_id + ".constructor-claim.json"
    ).read_bytes()
    sample_budget(paths)
    temp_bytes = observed["temp_bytes"]
    evidence = OrdinaryV2BuildCompletionEvidence.from_mapping({
        "schema_id": "vip07.ordinary-v2-build-evidence.v1",
        "classification": "TEST_ONLY_NONQUALIFYING" if test_fixture else "OPERATIONAL",
        "release_sha256": release.release_sha256,
        "source_rights_sha256": expected_scope.source_rights_grant_sha256,
        "source_rights_trust_config_sha256": release._source_rights.trust_config_sha256,
        "source_rights_trust_status_sha256": release._source_rights.status_sha256,
        "source_id": expected_scope.source_id,
        "source_revision": expected_scope.source_revision,
        "build_trust_config_sha256": release.trust_config_sha256,
        "build_trust_status_sha256": release.status_sha256,
        "attempt_id": expected_scope.attempt_id,
        "derived_reservation_id": reservation.reservation_id,
        "signed_reservation_id": expected_scope.reservation_id,
        "reservation_record_sha256": hashlib.sha256(reservation_raw).hexdigest(),
        "constructor_claim_sha256": hashlib.sha256(claim_raw).hexdigest(),
        "precall_binding_sha256": binding.sha256,
        "workload_sha256": expected_scope.workload_sha256,
        "window_fingerprints": list(actual_fingerprints),
        "prepared_frame_ids": list(frame_ids),
        "pts_timebase_evidence_sha256": expected_scope.pts_timebase_evidence_sha256,
        "application_commit": expected_scope.application_commit,
        "application_tree": expected_scope.application_tree,
        "implementation_digests": dict(expected_scope.implementation_digests),
        "model_revision": expected_scope.model_revision,
        "model_inventory_sha256": expected_scope.model_inventory_sha256,
        "weights_sha256": expected_scope.weights_sha256,
        "processor_digest": expected_scope.processor_digest,
        "runtime_lock_sha256": expected_scope.runtime_lock_sha256,
        "package_set_sha256": expected_scope.package_set_sha256,
        "effective_modality_config_sha256": expected_scope.effective_modality_config_sha256,
        "point_profile_fingerprint": expected_scope.point_profile_fingerprint,
        "video_profile_fingerprint": expected_scope.video_profile_fingerprint,
        "encoded_input_count": len(windows), "constructor_count": 1,
        "resource_observations": {**observed, "temp_bytes": temp_bytes},
        "resource_ceilings": {name: getattr(expected_scope, name) for name in (
            "max_model_loads", "max_encoded_inputs", "max_wall_clock_seconds",
            "max_rss_bytes", "max_mps_driver_bytes", "max_temp_bytes",
        )},
        "terminal_disposition": "SUCCEEDED", "output_root": str(index_root),
        "generation_id": workload.video_generation_id, "revision_id": workload.video_revision_id,
        "output_inventory_sha256": output_inventory_sha256,
        "seal_raw_sha256": inventory["seal"],
    })
    evidence_path = paths.root / "ordinary-build-evidence.json"
    fd = os.open(evidence_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        with os.fdopen(fd, "wb", closefd=False) as handle:
            handle.write(evidence.to_bytes())
            handle.flush()
            os.fsync(handle.fileno())
    finally:
        os.close(fd)
    return OrdinaryV2BuildReceipt(
        workload.video_generation_id, workload.video_revision_id, expected_scope.attempt_id,
        expected_scope.reservation_id, reservation.record_sha256, expected_scope.workload_sha256,
        actual_fingerprints, seal, evidence.sha256, test_fixture,
    )


def _build_prepared_video_revision_for_test(
    *, model_root: str | Path, direct_identity: object, profiles: Sequence[object],
    release: object, reservation: object, binding: object, expected_scope: object,
    video_spec: object, windows: Sequence[object], sentence_transformer_cls: object,
    torch_module: object, index_root: Path,
) -> OrdinaryV2BuildReceipt:
    """Private nonqualifying test seam; it cannot issue or publish admission."""
    return _build_prepared_video_revision(
        model_root=model_root, direct_identity=direct_identity, profiles=profiles,
        release=release, reservation=reservation, binding=binding, expected_scope=expected_scope,
        video_spec=video_spec, windows=windows, sentence_transformer_cls=sentence_transformer_cls,
        torch_module=torch_module, index_root=index_root, test_fixture=True,
    )


def build_ordinary_v2_video_index(
    *, model_root: str | Path, direct_identity: object, profiles: Sequence[object],
    source_rights: object, release: object, reservation: object, binding: object, expected_scope: object,
    video_spec: object, windows: Sequence[object], index_root: Path,
) -> OrdinaryV2BuildReceipt:
    """Build one production-authorized V2 revision and leave it sealed but unadmitted.

    This API requires independently verified production rights, release and one-use
    reservation. It intentionally provides no constructor/runtime injection seam.
    """
    from .ordinary_v2_admission import VerifiedSourceRights, _PROOF_SEAL
    from .ordinary_v2_build_authority import (
        OrdinaryV2BuildAuthorityDenied, require_production_ordinary_v2_build_release,
        OrdinaryV2BuildReservation, _RESERVATION_SEAL, _revalidate_ordinary_v2_source_rights,
    )

    try:
        require_production_ordinary_v2_build_release(release)
        if (type(source_rights) is not VerifiedSourceRights or source_rights._seal is not _PROOF_SEAL
                or source_rights.test_only or source_rights is not release._source_rights
                or source_rights.envelope_sha256 != expected_scope.source_rights_grant_sha256):
            raise OrdinaryV2BuildDenied("PRODUCTION_SOURCE_RIGHTS_PROOF_REQUIRED")
        _revalidate_ordinary_v2_source_rights(source_rights, now_utc=datetime.now(timezone.utc))
    except (OrdinaryV2BuildAuthorityDenied, TypeError, ValueError) as exc:
        raise OrdinaryV2BuildDenied("PRODUCTION_BUILD_AUTHORITY_INVALID") from exc
    if (release.payload.scope != expected_scope or type(reservation) is not OrdinaryV2BuildReservation
            or reservation._seal is not _RESERVATION_SEAL or reservation.test_only):
        raise OrdinaryV2BuildDenied("PRODUCTION_BUILD_SCOPE_OR_RESERVATION_INVALID")
    return _build_prepared_video_revision(
        model_root=model_root, direct_identity=direct_identity, profiles=profiles,
        release=release, reservation=reservation, binding=binding, expected_scope=expected_scope,
        video_spec=video_spec, windows=windows, sentence_transformer_cls=None,
        torch_module=None, index_root=index_root, test_fixture=False,
    )


__all__ = [
    "OrdinaryV2BuildCompletionEvidence", "OrdinaryV2BuildDenied", "OrdinaryV2BuildReceipt",
    "build_ordinary_v2_video_index",
]
