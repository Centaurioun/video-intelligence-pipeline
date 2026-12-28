"""Exercise the read-only SQLite descriptor retry boundary."""

import sqlite3
from unittest.mock import Mock

import pytest

from persistent_local_index import video_persistence as video


def _open_error(code):
    error = sqlite3.OperationalError("cannot open")
    error.sqlite_errorcode = code
    return error


def test_transient_open_reuses_same_descriptor_uri(monkeypatch):
    connection = Mock()
    connect = Mock(side_effect=[_open_error(sqlite3.SQLITE_CANTOPEN), connection])
    monkeypatch.setattr(sqlite3, "connect", connect)
    assert video._connect_snapshot_fd(42) is connection
    assert connect.call_count == 2
    for call in connect.call_args_list:
        assert call.args == ("file:/dev/fd/42?mode=ro&immutable=1",)
        assert call.kwargs == {"uri": True}


@pytest.mark.parametrize("code, attempts", [
    (sqlite3.SQLITE_CANTOPEN, 3),
    (sqlite3.SQLITE_AUTH, 1),
    (sqlite3.SQLITE_CORRUPT, 1),
])
def test_snapshot_open_failure_is_bounded(monkeypatch, code, attempts):
    error = _open_error(code)
    connect = Mock(side_effect=error)
    monkeypatch.setattr(sqlite3, "connect", connect)
    with pytest.raises(sqlite3.OperationalError) as caught:
        video._connect_snapshot_fd(42)
    assert caught.value is error
    assert connect.call_count == attempts
