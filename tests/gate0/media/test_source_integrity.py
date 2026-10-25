"""Source-integrity tests for generated media (Gate-0 Task 6).

These tests prove that a *declarative* ``media-corpus.json`` cannot by itself
vouch for the bytes it names, and that every declared source read is bound to a
regular, no-follow, quota-bounded file whose identity (device/inode/size/mtime)
and digest are re-checked around the tool run.

Nothing here asserts a full hostile-media parser: the envelope is path/byte/
digest/inode integrity plus quota abuse, not arbitrary codec exploitation.
"""

from __future__ import annotations

import importlib
import json
import os
import shutil
import sys
from dataclasses import replace
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
for _path in (
    str(REPO_ROOT),
    str(REPO_ROOT / "tests/gate0/media"),
    str(REPO_ROOT / "tests/gate0/fixtures/generated-media"),
):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import build_media_corpus  # noqa: E402
from generated_media import tool_available  # noqa: E402
from gate0.media.probe import FfprobeAdapter, ProbeFailure  # noqa: E402
from gate0.media.source_guard import (  # noqa: E402
    DEFAULT_MAX_SOURCE_BYTES,
    SourceGuardError,
    read_path_bytes,
    snapshot_path,
)
from gate0.media_experiment import (  # noqa: E402
    MEDIA_CORPUS_FILE,
    MediaInputError,
    load_media_corpus,
    measure_revision,
)

pytestmark = pytest.mark.skipif(
    not (tool_available("ffprobe") and tool_available("ffmpeg")),
    reason="host ffprobe/ffmpeg are required for real measured-media tests",
)

# The fixture builder writes this sidecar next to the generated MP4s; a corpus
# without it has no digest-bound provenance at all.
FIXTURE_MANIFEST_NAME = ".gate0-generated-fixture-manifest.json"
GENERATED_MEDIA_MODULE = "tests/gate0/media/generated_media.py"


# ---------------------------------------------------------------------------
# fixtures
# ---------------------------------------------------------------------------
@pytest.fixture(scope="module")
def corpus_root(tmp_path_factory: pytest.TempPathFactory) -> Path:
    root = tmp_path_factory.mktemp("media-source-integrity") / "inputs"
    build_media_corpus.build_media_input(root)
    return root


@pytest.fixture
def input_root(corpus_root: Path, tmp_path: Path) -> Path:
    destination = tmp_path / "inputs"
    shutil.copytree(corpus_root, destination)
    return destination


# ---------------------------------------------------------------------------
# helpers (JSON corpus edits, as a hostile-but-plausible operator would do)
# ---------------------------------------------------------------------------
def _corpus_path(input_root: Path) -> Path:
    return input_root / MEDIA_CORPUS_FILE


def _document(input_root: Path) -> dict:
    return json.loads(_corpus_path(input_root).read_text(encoding="utf-8"))


def _write_document(input_root: Path, document: dict) -> None:
    _corpus_path(input_root).write_text(
        json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def _set_locator(input_root: Path, revision_id: str, locator: str) -> None:
    document = _document(input_root)
    for revision in document["revisions"]:
        if revision["revision_id"] == revision_id:
            revision["locator"] = locator
            break
    else:  # pragma: no cover - defensive
        raise AssertionError(f"unknown revision {revision_id}")
    _write_document(input_root, document)


def _loaded_revision(input_root: Path, revision_id: str):
    return load_media_corpus(_corpus_path(input_root)).revision(revision_id)


# ---------------------------------------------------------------------------
# provenance: a user-writable JSON claim is not generated-on-host evidence
# ---------------------------------------------------------------------------
def test_relabelled_corpus_pointing_at_arbitrary_file_is_refused(input_root: Path) -> None:
    arbitrary = input_root / "media" / "arbitrary.txt"
    arbitrary.write_bytes(b"this is not a generated media fixture\n")
    _set_locator(input_root, "rev_eval_office", "media/arbitrary.txt")
    revision = _loaded_revision(input_root, "rev_eval_office")

    with pytest.raises(MediaInputError) as excinfo:
        measure_revision(revision, input_root=input_root)

    assert excinfo.value.reason in {"MEDIA_PROVENANCE_UNVERIFIED", "SOURCE_DIGEST_MISMATCH"}
    assert "arbitrary.txt" in str(excinfo.value) or excinfo.value.reason == "MEDIA_PROVENANCE_UNVERIFIED"


def test_declarative_generator_block_without_fixture_manifest_is_refused(input_root: Path) -> None:
    (input_root / "media" / FIXTURE_MANIFEST_NAME).unlink(missing_ok=True)
    document = _document(input_root)
    document["generation"] = {
        "generator_module": GENERATED_MEDIA_MODULE,
        "note": "trust me: this corpus was generated on this host",
    }
    _write_document(input_root, document)

    corpus = load_media_corpus(_corpus_path(input_root))
    # A declarative generator block is parsed but never grants trust.
    assert corpus.provenance is not None
    assert corpus.provenance.status == "UNVERIFIED_GENERATED_FIXTURE_PROVENANCE"
    assert corpus.provenance.refusal_reason == "MEDIA_PROVENANCE_UNVERIFIED"
    assert corpus.provenance.generator_module is None

    with pytest.raises(MediaInputError) as excinfo:
        measure_revision(corpus.revision("rev_eval_office"), input_root=input_root)

    assert excinfo.value.reason == "MEDIA_PROVENANCE_UNVERIFIED"


def test_source_digest_not_matching_generated_manifest_is_refused(input_root: Path) -> None:
    source = input_root / "media" / "cfr_25.mp4"
    source.write_bytes(source.read_bytes() + b"\x00")
    revision = _loaded_revision(input_root, "rev_eval_office")

    with pytest.raises(MediaInputError) as excinfo:
        measure_revision(revision, input_root=input_root)

    assert excinfo.value.reason in {"SOURCE_DIGEST_MISMATCH", "MEDIA_PROVENANCE_UNVERIFIED"}


def test_locator_resolving_to_the_accepted_root_is_refused(input_root: Path) -> None:
    _set_locator(input_root, "rev_eval_office", ".")

    with pytest.raises(MediaInputError) as excinfo:
        load_media_corpus(_corpus_path(input_root))

    assert excinfo.value.reason == "MEDIA_CORPUS_INVALID"


# ---------------------------------------------------------------------------
# path containment and link attacks
# ---------------------------------------------------------------------------
def test_out_of_root_locator_is_refused(input_root: Path, tmp_path: Path) -> None:
    outside = tmp_path / "outside.mp4"
    shutil.copy2(input_root / "media" / "cfr_25.mp4", outside)
    revision = replace(_loaded_revision(input_root, "rev_eval_office"), locator="../outside.mp4")

    with pytest.raises(MediaInputError) as excinfo:
        measure_revision(revision, input_root=input_root)

    assert excinfo.value.reason == "MEDIA_CORPUS_INVALID"


def test_in_root_symlink_locator_is_refused(input_root: Path) -> None:
    target = input_root / "media" / "cfr_25.mp4"
    link = input_root / "media" / "office_link.mp4"
    link.symlink_to(target)
    _set_locator(input_root, "rev_eval_office", "media/office_link.mp4")
    revision = _loaded_revision(input_root, "rev_eval_office")

    with pytest.raises(MediaInputError) as excinfo:
        measure_revision(revision, input_root=input_root)

    assert excinfo.value.reason == "SOURCE_SYMLINK"


def test_symlinked_parent_directory_escaping_root_is_refused(
    input_root: Path, tmp_path: Path
) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    shutil.copy2(input_root / "media" / "cfr_25.mp4", outside / "copied.mp4")
    (input_root / "linked").symlink_to(outside, target_is_directory=True)
    _set_locator(input_root, "rev_eval_office", "linked/copied.mp4")
    revision = _loaded_revision(input_root, "rev_eval_office")

    with pytest.raises(MediaInputError) as excinfo:
        measure_revision(revision, input_root=input_root)

    assert excinfo.value.reason in {"SOURCE_SYMLINK", "MEDIA_PROVENANCE_UNVERIFIED"}


def test_symlink_swapped_between_snapshot_and_verification_is_refused(input_root: Path) -> None:
    guard = importlib.import_module("gate0.media.source_guard")
    source = input_root / "media" / "cfr_25.mp4"
    snapshot = guard.snapshot_source(input_root, "media/cfr_25.mp4")

    source.unlink()
    source.symlink_to(input_root / "media" / "bframes.mp4")

    with pytest.raises(guard.SourceGuardError) as excinfo:
        guard.verify_source(input_root, "media/cfr_25.mp4", snapshot)

    assert excinfo.value.reason in {"SOURCE_SYMLINK", "SOURCE_MUTATED"}


def test_hardlinked_source_is_refused(input_root: Path) -> None:
    source = input_root / "media" / "cfr_25.mp4"
    revision = _loaded_revision(input_root, "rev_eval_office")
    os.link(source, input_root / "media" / "hardlink_alias.mp4")

    with pytest.raises(MediaInputError) as excinfo:
        measure_revision(revision, input_root=input_root)

    assert excinfo.value.reason in {"SOURCE_HARDLINK", "MEDIA_PROVENANCE_UNVERIFIED"}


# ---------------------------------------------------------------------------
# byte quota and mutation between digest and probe/decode
# ---------------------------------------------------------------------------
def test_source_exceeding_the_byte_quota_is_refused(input_root: Path) -> None:
    revision = _loaded_revision(input_root, "rev_eval_office")

    with pytest.raises(MediaInputError) as excinfo:
        measure_revision(revision, input_root=input_root, max_source_bytes=1024)

    assert excinfo.value.reason == "SOURCE_QUOTA_EXCEEDED"


def test_byte_identical_replacement_during_probe_is_refused(
    input_root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    probe_module = importlib.import_module("gate0.media.probe")
    source = input_root / "media" / "cfr_25.mp4"
    real_run_bounded = probe_module.run_bounded

    def replace_with_identical_copy(argv, **kwargs):
        result = real_run_bounded(argv, **kwargs)
        replacement = source.with_name("replacement.tmp")
        shutil.copy2(source, replacement)  # same bytes, new inode
        os.replace(replacement, source)
        return result

    monkeypatch.setattr(probe_module, "run_bounded", replace_with_identical_copy)
    adapter = FfprobeAdapter(ffprobe_path="ffprobe", timeout_seconds=20.0)

    with pytest.raises(ProbeFailure) as excinfo:
        adapter.probe(source)

    assert excinfo.value.reason == "SOURCE_MUTATED"


def test_mtime_change_during_probe_is_refused(
    input_root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    probe_module = importlib.import_module("gate0.media.probe")
    source = input_root / "media" / "cfr_25.mp4"
    real_run_bounded = probe_module.run_bounded

    def bump_mtime(argv, **kwargs):
        result = real_run_bounded(argv, **kwargs)
        stat_result = source.stat()
        os.utime(source, ns=(stat_result.st_atime_ns, stat_result.st_mtime_ns + 5_000_000_000))
        return result

    monkeypatch.setattr(probe_module, "run_bounded", bump_mtime)
    adapter = FfprobeAdapter(ffprobe_path="ffprobe", timeout_seconds=20.0)

    with pytest.raises(ProbeFailure) as excinfo:
        adapter.probe(source)

    assert excinfo.value.reason == "SOURCE_MUTATED"


def test_absolute_path_entry_point_refuses_a_leaf_symlink(tmp_path: Path) -> None:
    """F5: ``snapshot_path``/``read_path_bytes`` must no-follow the leaf.

    Resolving the whole path first would follow a leaf symlink and silently read
    the target outside the caller's expected location; the guard must refuse it.
    """
    target = tmp_path / "outside.bin"
    target.write_bytes(b"media-bytes")
    link = tmp_path / "linked.bin"
    link.symlink_to(target)
    for call in (snapshot_path, read_path_bytes):
        with pytest.raises(SourceGuardError):
            call(link, max_bytes=DEFAULT_MAX_SOURCE_BYTES)


def test_absolute_path_entry_point_accepts_regular_parents_without_leaf_resolution(
    tmp_path: Path,
) -> None:
    real = tmp_path / "real.bin"
    real.write_bytes(b"media-bytes")
    assert read_path_bytes(tmp_path / "real.bin") == b"media-bytes"
    snapshot = snapshot_path(real)
    assert snapshot.byte_count == len(b"media-bytes")


def test_locator_with_embedded_nul_byte_is_a_guard_error(input_root: Path) -> None:
    with pytest.raises(SourceGuardError):
        read_path_bytes(str(input_root) + "/bad\x00name", max_bytes=DEFAULT_MAX_SOURCE_BYTES)
