from __future__ import annotations

from argparse import Namespace
from pathlib import Path
from types import SimpleNamespace

import pytest


def test_transport_without_personal_local_authority_disables_capability():
    from vip_fvs.personal_local_search_transport import open_personal_local_search_from_transport_args

    assert open_personal_local_search_from_transport_args(Namespace()) is None


def test_transport_rejects_partial_session_startup_arguments():
    from vip_fvs.personal_local_search_transport import open_personal_local_search_from_transport_args

    with pytest.raises(ValueError, match="STARTUP_ARGUMENTS_INCOMPLETE"):
        open_personal_local_search_from_transport_args(Namespace(
            personal_local_search_session_authorization="/private/session-auth.json",
        ))


def test_transport_reopens_only_existing_session_from_pinned_records(monkeypatch, tmp_path):
    from vip_fvs import personal_local_search_session as session_module
    from vip_fvs import personal_local_video as video_module
    from vip_fvs.personal_local_search_transport import open_personal_local_search_from_transport_args

    authorization_path = tmp_path / "session-auth.json"
    startup_path = tmp_path / "startup.json"
    completion_path = tmp_path / "completion.json"
    authorization_path.write_bytes(b"authorization-record")
    startup_path.write_bytes(b"startup-record")
    completion_path.write_bytes(b"completion-record")

    authorization = SimpleNamespace(
        startup_sha256="a" * 64,
        build_evidence_sha256="b" * 64,
        state_root_path=str(tmp_path / "state"),
        direct_modality_identity_path=str(tmp_path / "identity.json"),
    )
    startup = object()
    sentinel = object()
    monkeypatch.setattr(
        session_module.PersonalLocalSearchSessionAuthorization,
        "from_canonical_bytes",
        classmethod(lambda cls, raw, *, expected_sha256: (
            authorization if raw == b"authorization-record" and expected_sha256 == "c" * 64
            else pytest.fail("authorization bytes or digest changed")
        )),
    )
    monkeypatch.setattr(
        video_module.PersonalLocalStartupConfig,
        "from_canonical_bytes",
        classmethod(lambda cls, raw, *, expected_sha256: (
            startup if raw == b"startup-record" and expected_sha256 == authorization.startup_sha256
            else pytest.fail("startup bytes or digest changed")
        )),
    )
    observed = {}

    def open_existing(**kwargs):
        observed.update(kwargs)
        return sentinel

    monkeypatch.setattr(session_module, "open_existing_authorized_session", open_existing)
    monkeypatch.setattr(
        session_module, "initialize_new_authorized_session",
        lambda **_kwargs: pytest.fail("transport must never initialize authority"),
    )

    result = open_personal_local_search_from_transport_args(Namespace(
        personal_local_search_session_authorization=str(authorization_path),
        expected_personal_local_search_session_authorization_sha256="c" * 64,
        personal_local_search_startup=str(startup_path),
        personal_local_search_completion=str(completion_path),
    ))

    assert result is sentinel
    assert observed == {
        "authorization": authorization,
        "startup": startup,
        "startup_raw": b"startup-record",
        "completion_raw": b"completion-record",
        "state_root": Path(authorization.state_root_path),
        "direct_modality_identity_path": Path(authorization.direct_modality_identity_path),
    }


def test_transport_rejects_symlinked_pinned_input(tmp_path):
    from vip_fvs.personal_local_search_transport import _read_pinned_file

    target = tmp_path / "target.json"
    target.write_bytes(b"fixture")
    link = tmp_path / "linked.json"
    link.symlink_to(target)

    with pytest.raises(ValueError, match="FILE_UNAVAILABLE"):
        _read_pinned_file(str(link), max_bytes=1024, code="SESSION")
