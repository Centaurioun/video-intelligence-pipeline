"""One shared, reopen-only startup contract for Personal Local transports."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
import hashlib
import json
import os
from pathlib import Path
import stat
import uuid


_ARGUMENTS = (
    "personal_local_search_session_authorization",
    "expected_personal_local_search_session_authorization_sha256",
    "personal_local_search_startup",
    "personal_local_search_completion",
)

_LIBRARY_SEARCH_ARGUMENTS = (
    "personal_local_library_search_authorization_record",
    "expected_personal_local_library_search_authorization_sha256",
    "personal_local_library_model_root",
    "personal_local_library_model_revision",
    "personal_local_library_weights_sha256",
    "personal_local_library_processor_digest",
)


def add_personal_local_search_startup_arguments(parser: object) -> None:
    """Add identical pinned-record startup arguments to MCP and bridge transports."""
    parser.add_argument("--personal-local-search-session-authorization", default=None)
    parser.add_argument("--expected-personal-local-search-session-authorization-sha256", default=None)
    parser.add_argument("--personal-local-search-startup", default=None)
    parser.add_argument("--personal-local-search-completion", default=None)


def _read_pinned_file(path: object, *, max_bytes: int, code: str) -> bytes:
    if type(path) is not str or not path or "\x00" in path:
        raise ValueError(f"{code}_PATH_INVALID")
    file_path = Path(path)
    if not file_path.is_absolute() or ".." in file_path.parts:
        raise ValueError(f"{code}_PATH_INVALID")
    fd = -1
    try:
        fd = os.open(file_path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > max_bytes:
            raise ValueError(f"{code}_FILE_INVALID")
        with os.fdopen(fd, "rb", closefd=True) as stream:
            fd = -1
            raw = stream.read(max_bytes + 1)
        if len(raw) > max_bytes:
            raise ValueError(f"{code}_FILE_TOO_LARGE")
        return raw
    except ValueError:
        raise
    except OSError as exc:
        raise ValueError(f"{code}_FILE_UNAVAILABLE") from exc
    finally:
        if fd >= 0:
            os.close(fd)


def open_personal_local_search_from_transport_args(args: object):
    """Reopen existing pinned search authority; transports never initialize it."""
    values = tuple(getattr(args, name, None) for name in _ARGUMENTS)
    if all(value is None for value in values):
        return None
    if any(type(value) is not str or not value for value in values):
        raise ValueError("PERSONAL_LOCAL_SEARCH_STARTUP_ARGUMENTS_INCOMPLETE")

    (authorization_path, authorization_sha256, startup_path, completion_path) = values
    from .personal_local_search_session import (
        PersonalLocalSearchSessionAuthorization,
        open_existing_authorized_session,
    )
    from .personal_local_video import PersonalLocalStartupConfig

    authorization_raw = _read_pinned_file(
        authorization_path, max_bytes=65536, code="PERSONAL_LOCAL_SEARCH_AUTHORIZATION",
    )
    authorization = PersonalLocalSearchSessionAuthorization.from_canonical_bytes(
        authorization_raw, expected_sha256=authorization_sha256,
    )
    startup_raw = _read_pinned_file(
        startup_path, max_bytes=4 * 1024 * 1024, code="PERSONAL_LOCAL_SEARCH_STARTUP",
    )
    completion_raw = _read_pinned_file(
        completion_path, max_bytes=4 * 1024 * 1024, code="PERSONAL_LOCAL_SEARCH_COMPLETION",
    )
    startup = PersonalLocalStartupConfig.from_canonical_bytes(
        startup_raw, expected_sha256=authorization.startup_sha256,
    )
    return open_existing_authorized_session(
        authorization=authorization,
        startup=startup,
        startup_raw=startup_raw,
        completion_raw=completion_raw,
        state_root=Path(authorization.state_root_path),
        direct_modality_identity_path=Path(authorization.direct_modality_identity_path),
    )


def add_personal_local_library_search_startup_arguments(parser: object) -> None:
    """Add the pinned, reopen-only aggregate library-search startup arguments."""
    parser.add_argument("--personal-local-library-search-authorization-record", default=None)
    parser.add_argument("--expected-personal-local-library-search-authorization-sha256", default=None)
    parser.add_argument("--personal-local-library-model-root", default=None)
    parser.add_argument("--personal-local-library-model-revision", default=None)
    parser.add_argument("--personal-local-library-weights-sha256", default=None)
    parser.add_argument("--personal-local-library-processor-digest", default=None)
    parser.add_argument("--personal-local-model-owner-socket", default=None,
                        help="AF_UNIX endpoint for the shared local model owner")
    parser.add_argument("--personal-local-model-owner-release-json", default=None,
                        help="canonical pinned release identity used by the shared owner")


def _unique_json_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    value: dict[str, object] = {}
    for key, item in pairs:
        if key in value:
            raise ValueError("PERSONAL_LOCAL_LIBRARY_JSON_DUPLICATE_FIELD")
        value[key] = item
    return value


def _refuse_fake_library_video_encoding(_windows: object) -> object:
    raise ValueError("FAKE_LIBRARY_SEARCH_VIDEO_ENCODING_UNSUPPORTED")


def _deterministic_fake_library_text_vectors(texts: Sequence[str], *, dimension: int) -> object:
    import numpy as np

    if not texts or any(type(text) is not str or not text.strip() for text in texts):
        raise ValueError("EG2_QUERY_TEXT_INVALID")
    rows: list[np.ndarray] = []
    for text in texts:
        chunks = bytearray()
        counter = 0
        while len(chunks) < dimension * 4:
            chunks.extend(
                hashlib.sha256(
                    f"vip-fvs-fake:personal-local-library:{text}:{counter}".encode("utf-8")
                ).digest()
            )
            counter += 1
        raw = np.frombuffer(bytes(chunks[: dimension * 4]), dtype="<u4").astype(np.float64)
        values = (raw / float(2**32 - 1)) * 2.0 - 1.0
        norm = float(np.linalg.norm(values))
        if norm == 0.0:
            values[0] = 1.0
            norm = 1.0
        rows.append(np.ascontiguousarray((values / norm).astype(np.float32), dtype=np.float32))
    return np.stack(rows, axis=0).astype(np.float32)


def _fake_personal_local_library_runtime_loader(**request: object) -> tuple[None, object]:
    from .eg2_model_loader import _build_direct_modality_eg2_profiles
    from .local_semantic import DirectModalityEG2Identity, resolve_real_eg2_runtime
    from .personal_local_library_search import (
        current_personal_local_library_implementation_sha256,
        current_personal_local_library_search_implementation_sha256,
    )
    from .personal_local_library_session import PersonalLocalLibrarySearchConstructionGate

    gate = request.get("personal_local_library_search_gate")
    if type(gate) is not PersonalLocalLibrarySearchConstructionGate:
        raise ValueError("LIBRARY_SEARCH_GATE_INVALID")
    if request.get("representation_version") != "direct-modality-v2":
        raise ValueError("LIBRARY_SEARCH_REQUIRES_DIRECT_MODALITY_V2")
    identity = request.get("direct_modality_identity")
    if type(identity) is not DirectModalityEG2Identity:
        raise ValueError("EG2_DIRECT_MODALITY_IDENTITY_REQUIRED")
    profiles = _build_direct_modality_eg2_profiles(identity)
    expected_profiles = request.get("expected_profile_fingerprints")
    if expected_profiles is not None and tuple(expected_profiles) != tuple(
        profile.profile_fingerprint for profile in profiles
    ):
        raise ValueError("EG2_DIRECT_MODALITY_PROFILE_BINDING_MISMATCH")
    artifact_inventory = request.get("artifact_inventory_sha256")
    if artifact_inventory is not None and artifact_inventory != identity.model_inventory_sha256:
        raise ValueError("LIBRARY_MODEL_INVENTORY_COMMITMENT_MISMATCH")
    if gate.runtime_identity != identity.runtime_identity:
        raise ValueError("EG2_LIBRARY_SEARCH_RUNTIME_BINDING_MISMATCH")
    if (
        gate.query_implementation_sha256 != current_personal_local_library_search_implementation_sha256()
        or gate.library_implementation_sha256 != current_personal_local_library_implementation_sha256()
    ):
        raise ValueError("EG2_LIBRARY_SEARCH_IMPLEMENTATION_MISMATCH")

    gate.claim_constructor()
    gate.record_constructor_completion()

    video_profile = profiles[1]
    video_runtime = resolve_real_eg2_runtime(
        profile=video_profile,
        text_encoder=lambda texts: _deterministic_fake_library_text_vectors(
            texts, dimension=video_profile.dimension,
        ),
        video_encoder=_refuse_fake_library_video_encoding,
        is_test_double=True,
    )
    return None, video_runtime


def open_personal_local_library_search_from_transport_args(
    args: object,
) -> tuple[object | None, object | None]:
    """Reopen an existing authorized library-search session for a transport.

    This function does not issue authorization or initialize a search session.
    All six arguments must be absent (disabled) or present and valid.
    """
    fake_embedder = bool(getattr(args, "fake_embedder", False))
    if fake_embedder and any(
        getattr(args, name, None) is not None
        for name in (
            "real_eg2_model_root",
            "real_eg2_receipt_json",
            "expected_real_eg2_receipt_sha256",
        )
    ):
        raise ValueError("FAKE_AND_REAL_EG2_MODE_AMBIGUOUS")

    values = tuple(getattr(args, name, None) for name in _LIBRARY_SEARCH_ARGUMENTS)
    owner_values = (getattr(args, "personal_local_model_owner_socket", None),
                    getattr(args, "personal_local_model_owner_release_json", None))
    if all(value is None for value in values) and all(value is None for value in owner_values):
        return None, None
    if any(type(value) is not str or not value for value in values[:2]):
        raise ValueError("PERSONAL_LOCAL_LIBRARY_STARTUP_ARGUMENTS_INCOMPLETE")
    if any(value is not None for value in owner_values) and any(
        type(value) is not str or not value for value in owner_values
    ):
        raise ValueError("PERSONAL_LOCAL_MODEL_OWNER_CONFIGURATION_INCOMPLETE")
    shared_owner = all(type(value) is str and value for value in owner_values)
    if not shared_owner and any(type(value) is not str or not value for value in values[2:]):
        raise ValueError("PERSONAL_LOCAL_LIBRARY_STARTUP_ARGUMENTS_INCOMPLETE")

    (authorization_path, authorization_sha256, model_root, model_revision,
     weights_sha256, processor_digest) = values
    authorization_raw = _read_pinned_file(
        authorization_path, max_bytes=1_048_576,
        code="PERSONAL_LOCAL_LIBRARY_AUTHORIZATION",
    )
    from .personal_local_library_session import (
        PersonalLocalLibrarySearchSessionAuthorization,
        open_existing_authorized_library_session,
    )
    authorization = PersonalLocalLibrarySearchSessionAuthorization.from_canonical_bytes(
        authorization_raw, expected_sha256=authorization_sha256,
    )
    authorization_value = authorization.to_dict()
    identity_raw = _read_pinned_file(
        authorization_value["direct_modality_identity_path"],
        max_bytes=1_048_576,
        code="PERSONAL_LOCAL_LIBRARY_DIRECT_MODALITY_IDENTITY",
    )
    if hashlib.sha256(identity_raw).hexdigest() != authorization_value["direct_modality_identity_sha256"]:
        raise ValueError("PERSONAL_LOCAL_LIBRARY_DIRECT_MODALITY_IDENTITY_MISMATCH")

    from gate0.canonical_json import canonical_bytes
    from .local_semantic import DirectModalityEG2Identity
    try:
        identity_value = json.loads(
            identity_raw.decode("utf-8"), object_pairs_hook=_unique_json_object,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise ValueError("PERSONAL_LOCAL_LIBRARY_DIRECT_MODALITY_IDENTITY_INVALID") from exc
    if type(identity_value) is not dict:
        raise ValueError("PERSONAL_LOCAL_LIBRARY_DIRECT_MODALITY_IDENTITY_INVALID")
    try:
        identity = DirectModalityEG2Identity(**identity_value)
    except (TypeError, ValueError) as exc:
        raise ValueError("PERSONAL_LOCAL_LIBRARY_DIRECT_MODALITY_IDENTITY_INVALID") from exc
    if canonical_bytes(identity.canonical_record()) != identity_raw:
        raise ValueError("EG2_DIRECT_MODALITY_IDENTITY_NONCANONICAL")

    shared_client = None
    if shared_owner:
        from .personal_model_client import PersonalModelExecutionClient
        from .personal_model_ipc import ReleaseIdentity
        try:
            release_value = json.loads(owner_values[1], object_pairs_hook=_unique_json_object)
            release = ReleaseIdentity.from_wire(release_value)
            if canonical_bytes(release.to_wire()) != owner_values[1].encode("utf-8"):
                raise ValueError("PERSONAL_MODEL_RELEASE_IDENTITY_NONCANONICAL")
        except (UnicodeDecodeError, json.JSONDecodeError, TypeError, ValueError) as exc:
            raise ValueError("PERSONAL_MODEL_RELEASE_IDENTITY_INVALID") from exc
        shared_client = PersonalModelExecutionClient(
            owner_values[0], release, client_id=f"vip-client-{uuid.uuid4().hex}",
        )

    session = open_existing_authorized_library_session(
        stable_authorization_record=authorization_raw,
        expected_authorization_sha256=authorization_sha256,
    )
    try:
        from .personal_local_library_search import (
            PersonalLocalLibrarySearchExecutor,
            _sample_process_resources,
        )
        loader_request = {
            "model_root": Path(model_root) if model_root else Path("/"),
            "model_revision": model_revision or identity.model_revision,
            "weights_sha256": weights_sha256 or identity.weights_sha256,
            "processor_digest": processor_digest or identity.processor_digest,
            "direct_modality_identity": identity,
        }
        if shared_client is not None:
            from .personal_model_client import controller_backed_library_runtime_loader
            executor = PersonalLocalLibrarySearchExecutor(
                state_root=Path(authorization_value["state_root_path"]),
                loader_request=loader_request,
                runtime_loader=controller_backed_library_runtime_loader(shared_client),
                resource_sampler=_sample_process_resources,
            )
        elif fake_embedder:
            executor = PersonalLocalLibrarySearchExecutor(
                state_root=Path(authorization_value["state_root_path"]),
                loader_request=loader_request,
                runtime_loader=_fake_personal_local_library_runtime_loader,
                resource_sampler=_sample_process_resources,
            )
        else:
            executor = PersonalLocalLibrarySearchExecutor(
                state_root=Path(authorization_value["state_root_path"]),
                loader_request=loader_request,
            )
        return session, executor
    except BaseException:
        try:
            session.close()
        except BaseException:
            pass
        raise


def execute_personal_local_library_search(
    session: object,
    executor: object,
    *,
    query: str,
    top_k: int = 5,
) -> object:
    """Execute one exact query under an already-open authorized session.

    The typed result is shared by clients with distinct response schemas.
    This function creates no authorization and preserves typed failures.
    """
    from .personal_local_library_search import PersonalLocalLibrarySearchResult
    from .personal_local_library_session import PersonalLocalLibrarySearchSession

    if type(session) is not PersonalLocalLibrarySearchSession:
        raise TypeError("LIBRARY_SEARCH_SESSION_REQUIRED")
    if not callable(getattr(executor, "execute", None)):
        raise TypeError("LIBRARY_SEARCH_EXECUTOR_REQUIRED")
    if type(query) is not str:
        raise ValueError("LIBRARY_QUERY_INVALID")
    if type(top_k) is not int or top_k < 1:
        raise ValueError("LIBRARY_TOP_K_INVALID")

    class SubmittedLeaseExecutor:
        lease = None

        def execute(self, lease: object) -> object:
            self.lease = lease
            return executor.execute(lease)

    submitted = SubmittedLeaseExecutor()
    result = session.execute_authorized_query(query, top_k=top_k, executor=submitted)
    lease = submitted.lease
    authorization = session.authorization.to_dict()
    query_sha256 = hashlib.sha256(query.encode("utf-8")).hexdigest()
    if (
        type(result) is not PersonalLocalLibrarySearchResult
        or lease is None
        or result.query_id != lease.query_id
        or result.snapshot_sha256 != authorization["snapshot_sha256"]
        or result.compatibility_sha256 != authorization["compatibility_sha256"]
        or result.query_sha256 != query_sha256
        or len(result.hits) > top_k
    ):
        raise ValueError("LIBRARY_SEARCH_RESULT_BINDING_INVALID")
    return result


def _thaw_json_value(value: object) -> object:
    if isinstance(value, Mapping):
        return {key: _thaw_json_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_thaw_json_value(item) for item in value]
    return value


_APPROVED_EVIDENCE_CLASSES = frozenset({
    "MEASURED",
    "MATCHED",
    "VISUALLY_OBSERVED",
    "AUDIO_OBSERVED",
    "EDITORIAL_INFERENCE",
})


def serialize_personal_local_library_search_b22(result: object) -> dict[str, object]:
    """Serialize the exact B22 VIDEO_WINDOW result payload.

    Client-specific availability and transport status belong to their existing
    separate response schemas and are deliberately absent here.
    """
    from .personal_local_library_search import PersonalLocalLibrarySearchResult

    if type(result) is not PersonalLocalLibrarySearchResult:
        raise TypeError("LIBRARY_SEARCH_RESULT_INVALID")
    for hit in result.hits:
        if type(hit.evidence_class) is not str or hit.evidence_class not in _APPROVED_EVIDENCE_CLASSES:
            raise ValueError("INVALID_EVIDENCE_CLASS")
    hits = [
        {
            "rank": hit.rank,
            "score": float(hit.score),
            "generation_id": hit.generation_id,
            "revision_id": hit.revision_id,
            "row_id": hit.row_id,
            "expected_ordinal": hit.expected_ordinal,
            "window_fingerprint": hit.window_fingerprint,
            "occurrence_id": hit.occurrence_id,
            "source_revision_id": hit.source_revision_id,
            "source_sha256": hit.source_sha256,
            "stream_index": hit.stream_index,
            "start_pts": hit.start_pts,
            "end_pts_exclusive": hit.end_pts_exclusive,
            "timebase_num": hit.timebase_num,
            "timebase_den": hit.timebase_den,
            "processor_receipt": _thaw_json_value(hit.processor_receipt),
            "policy": _thaw_json_value(hit.policy),
            "evidence_class": hit.evidence_class,
            "binding_eligible": hit.binding_eligible,
        }
        for hit in result.hits
    ]
    return {
        "query_id": result.query_id,
        "snapshot_sha256": result.snapshot_sha256,
        "query_sha256": result.query_sha256,
        "compatibility_sha256": result.compatibility_sha256,
        "hits": hits,
    }


def search_personal_local_library_b22(
    session: object,
    executor: object,
    *,
    query: str,
    top_k: int = 5,
) -> dict[str, object]:
    """Run one authorized search and serialize the exact B22 payload."""
    result = execute_personal_local_library_search(
        session, executor, query=query, top_k=top_k,
    )
    return serialize_personal_local_library_search_b22(result)
