from __future__ import annotations

import hashlib
from types import SimpleNamespace

import pytest

from gate0.canonical_json import canonical_bytes
from vip_fvs.personal_local_search_transport import (
    open_personal_local_library_search_from_transport_args,
)


def _startup_args(tmp_path, authorization_path, authorization_sha):
    model_root = tmp_path / "generated-model-root"
    model_root.mkdir()
    return SimpleNamespace(
        personal_local_library_search_authorization_record=str(authorization_path),
        expected_personal_local_library_search_authorization_sha256=authorization_sha,
        personal_local_library_model_root=str(model_root),
        personal_local_library_model_revision="generated-revision",
        personal_local_library_weights_sha256="a" * 64,
        personal_local_library_processor_digest="b" * 64,
    )


def _patch_openers(monkeypatch, *, authorization_value, session, executor_factory):
    import vip_fvs.local_semantic as local_semantic
    import vip_fvs.personal_local_library_search as library_search
    import vip_fvs.personal_local_library_session as library_session

    identity_class = type("FakeIdentity", (), {
        "__init__": lambda self, **values: setattr(self, "_values", values),
        "canonical_record": lambda self: self._values,
    })
    monkeypatch.setattr(local_semantic, "DirectModalityEG2Identity", identity_class)

    class Authorization:
        def to_dict(self):
            return authorization_value

    auth = Authorization()
    auth_type = library_session.PersonalLocalLibrarySearchSessionAuthorization
    monkeypatch.setattr(
        auth_type,
        "from_canonical_bytes",
        classmethod(lambda cls, raw, *, expected_sha256: auth),
    )
    monkeypatch.setattr(
        library_session,
        "open_existing_authorized_library_session",
        lambda **kwargs: session,
    )
    monkeypatch.setattr(library_search, "PersonalLocalLibrarySearchExecutor", executor_factory)


def test_opener_reopens_pinned_authority_and_constructs_only_executor(tmp_path, monkeypatch):
    identity_path = tmp_path / "direct-identity.json"
    identity_raw = canonical_bytes({"marker": "generated-test-identity"})
    identity_path.write_bytes(identity_raw)
    state_root = tmp_path / "state"
    state_root.mkdir()
    authorization_value = {
        "direct_modality_identity_path": str(identity_path),
        "direct_modality_identity_sha256": hashlib.sha256(identity_raw).hexdigest(),
        "state_root_path": str(state_root),
    }
    authorization_path = tmp_path / "authorization.json"
    authorization_raw = b"generated authorization record"
    authorization_path.write_bytes(authorization_raw)
    authorization_sha = hashlib.sha256(authorization_raw).hexdigest()
    session = SimpleNamespace(closed=False, close=lambda: None)
    captured = {}

    class ExecutorFactory:
        def __init__(self, *, state_root, loader_request):
            captured["state_root"] = state_root
            captured["loader_request"] = loader_request

    _patch_openers(
        monkeypatch,
        authorization_value=authorization_value,
        session=session,
        executor_factory=ExecutorFactory,
    )
    args = _startup_args(tmp_path, authorization_path, authorization_sha)

    opened_session, executor = open_personal_local_library_search_from_transport_args(args)

    assert opened_session is session
    assert isinstance(executor, ExecutorFactory)
    assert captured["state_root"] == state_root
    assert captured["loader_request"]["model_revision"] == "generated-revision"
    assert captured["loader_request"]["direct_modality_identity"].canonical_record() == {
        "marker": "generated-test-identity",
    }


def test_transport_selects_shared_owner_executor_and_has_no_local_loader_fallback(tmp_path, monkeypatch):
    identity_value = {
        "marker": "generated-test-identity", "model_revision": "generated-revision",
        "weights_sha256": "a" * 64, "processor_digest": "b" * 64,
    }
    identity_path = tmp_path / "direct-identity.json"
    identity_raw = canonical_bytes(identity_value)
    identity_path.write_bytes(identity_raw)
    state_root = tmp_path / "state"
    state_root.mkdir()
    authorization_value = {
        "direct_modality_identity_path": str(identity_path),
        "direct_modality_identity_sha256": hashlib.sha256(identity_raw).hexdigest(),
        "state_root_path": str(state_root),
    }
    authorization_path = tmp_path / "authorization.json"
    authorization_raw = b"generated authorization record"
    authorization_path.write_bytes(authorization_raw)
    auth_sha = hashlib.sha256(authorization_raw).hexdigest()
    captured = {}

    class ExecutorFactory:
        def __init__(self, *, state_root, loader_request, runtime_loader, **kwargs):
            captured.update(state_root=state_root, loader_request=loader_request,
                            runtime_loader=runtime_loader, kwargs=kwargs)

    session = SimpleNamespace(close=lambda: None)
    _patch_openers(monkeypatch, authorization_value=authorization_value,
                   session=session, executor_factory=ExecutorFactory)
    args = _startup_args(tmp_path, authorization_path, auth_sha)
    args.personal_local_model_owner_socket = str(tmp_path / "owner.sock")
    args.personal_local_model_owner_release_json = (
        '{"profile_fingerprint":"' + "c" * 64 +
        '","release_id":"vip07-real-eg2-video-direct-modality-v2","revision":"generated-revision"}'
    )
    args.fake_embedder = True  # Shared-owner configuration takes precedence; it never falls back locally.

    opened, executor = open_personal_local_library_search_from_transport_args(args)

    assert opened is session and isinstance(executor, ExecutorFactory)
    assert captured["state_root"] == state_root
    assert captured["loader_request"]["model_revision"] == "generated-revision"
    assert captured["loader_request"]["direct_modality_identity"].canonical_record() == identity_value
    assert captured["runtime_loader"].__name__ == "load"
    assert captured["runtime_loader"].__closure__


def test_opener_rejects_duplicate_identity_keys_before_reopening(tmp_path, monkeypatch):
    identity_path = tmp_path / "direct-identity.json"
    identity_raw = b'{"marker":"first","marker":"second"}'
    identity_path.write_bytes(identity_raw)
    state_root = tmp_path / "state"
    state_root.mkdir()
    authorization_value = {
        "direct_modality_identity_path": str(identity_path),
        "direct_modality_identity_sha256": hashlib.sha256(identity_raw).hexdigest(),
        "state_root_path": str(state_root),
    }
    authorization_path = tmp_path / "authorization.json"
    authorization_raw = b"generated authorization record"
    authorization_path.write_bytes(authorization_raw)
    authorization_sha = hashlib.sha256(authorization_raw).hexdigest()
    reopened = []

    _patch_openers(
        monkeypatch,
        authorization_value=authorization_value,
        session=SimpleNamespace(close=lambda: None),
        executor_factory=lambda **kwargs: kwargs,
    )
    import vip_fvs.personal_local_library_session as library_session
    monkeypatch.setattr(
        library_session,
        "open_existing_authorized_library_session",
        lambda **kwargs: reopened.append(kwargs),
    )

    with pytest.raises(ValueError, match="PERSONAL_LOCAL_LIBRARY_DIRECT_MODALITY_IDENTITY_INVALID"):
        open_personal_local_library_search_from_transport_args(
            _startup_args(tmp_path, authorization_path, authorization_sha)
        )
    assert reopened == []
