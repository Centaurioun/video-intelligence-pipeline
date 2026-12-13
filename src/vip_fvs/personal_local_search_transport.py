"""One shared, reopen-only startup contract for Personal Local transports."""
from __future__ import annotations

import os
from pathlib import Path
import stat


_ARGUMENTS = (
    "personal_local_search_session_authorization",
    "expected_personal_local_search_session_authorization_sha256",
    "personal_local_search_startup",
    "personal_local_search_completion",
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
