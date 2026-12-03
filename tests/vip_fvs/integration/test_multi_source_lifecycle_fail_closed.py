from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

import pytest

from vip_fvs.multi_source_lifecycle import reconcile_multi_source_manifests


@dataclass(frozen=True)
class Entry:
    source_path: Path
    source_sha256: str


@dataclass(frozen=True)
class Manifest:
    entries: tuple[Entry, ...]
    manifest_digest: str


@pytest.mark.parametrize(
    ("result", "expected"),
    [
        (None, "FAILED:UNKNOWN_INDEX_DISPOSITION"),
        ("UNRECOGNIZED", "FAILED:UNKNOWN_INDEX_DISPOSITION"),
        (SimpleNamespace(disposition="INDEXED", error="hidden failure"), "FAILED:INDEX_RESULT_ERROR"),
    ],
)
def test_unverified_writer_outcome_defers_old_location_removal(tmp_path, result, expected):
    old = Manifest((Entry(tmp_path / "old.mp4", "a" * 64),), "old")
    new = Manifest((Entry(tmp_path / "new.mp4", "a" * 64),), "new")
    removed = []

    outcome = reconcile_multi_source_manifests(
        old,
        new,
        index_entry=lambda _entry: result,
        remove_location=removed.append,
        generation_id="generation",
        space_id="space",
    )

    assert removed == []
    assert outcome.deferred_removals == (str(old.entries[0].source_path),)
    assert next(item.disposition for item in outcome.dispositions if item.kind == "ADDED") == expected
