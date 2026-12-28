from __future__ import annotations

import importlib
from dataclasses import replace
import json
import os
from pathlib import Path
import stat

import pytest


def _api():
    try:
        return importlib.import_module("vip_fvs.source_selection")
    except ModuleNotFoundError:
        pytest.fail("vip_fvs.source_selection API is not implemented")


def _sources(root: str, *, third_root: str | None = None):
    return (
        (root, "video-a.mp4"),
        (root, "nested/video-b.mp4"),
        (third_root or f"{root}-other", "video-a.mp4"),
    )


def test_proposal_is_deterministic_ordered_and_allows_repeated_roots(
    monkeypatch, tmp_path, guard_selected_source_io,
):
    api = _api()
    root = str(tmp_path / "not-created")
    sources = _sources(root, third_root=str(tmp_path / "also-not-created"))
    guard_selected_source_io(monkeypatch, sources)

    first = api.build_selection_proposal(sources)
    second = api.build_selection_proposal(sources)

    assert first.to_bytes() == second.to_bytes()
    assert first.proposal_id == second.proposal_id
    assert first.proposal_digest == second.proposal_digest
    assert api.build_selection_proposal(tuple(reversed(sources))).proposal_digest != first.proposal_digest
    document = first.to_dict()
    assert document["status"] == "UNVERIFIED_SELECTION_PROPOSAL"
    assert document["source_observation"] == "NOT_OBSERVED"
    assert [entry["ordinal"] for entry in document["entries"]] == [0, 1, 2]
    assert [(entry["root"], entry["relative_locator"]) for entry in document["entries"]] == list(sources)
    assert len({entry["proposal_occurrence_id"] for entry in document["entries"]}) == 3
    assert all(entry["proposal_occurrence_id"].startswith("proposal_occurrence_") for entry in document["entries"])
    assert all(not any(key in entry for key in ("revision_id", "content_id", "source_sha256")) for entry in document["entries"])


@pytest.mark.parametrize(
    "sources",
    [
        (),
        (("/root", "same.mp4"), ("/root", "same.mp4")),
        (("relative-root", "clip.mp4"),),
        (("/", "clip.mp4"),),
        (("/root", "../escape.mp4"),),
        (("/root", "nested/../../escape.mp4"),),
        (("/root", "/absolute/clip.mp4"),),
        (("/root", "C:/clip.mp4"),),
        (("/root", "https://example.test/clip.mp4"),),
        (("/root", "mailto:owner@example.test"),),
        (("/root", "nested//clip.mp4"),),
        (("/root", "nested/./clip.mp4"),),
        (("/root", "nested\\clip.mp4"),),
        (("/root", "bad\x00name.mp4"),),
        (("/root", "bad\nname.mp4"),),
        (("/root", "bad\u0085name.mp4"),),
    ],
)
def test_malformed_or_duplicate_pairs_are_rejected(sources):
    with pytest.raises((TypeError, ValueError)):
        _api().build_selection_proposal(sources)


def test_collection_and_locator_bounds_are_enforced(tmp_path):
    api = _api()
    root = str(tmp_path / "r")
    with pytest.raises(ValueError, match="128"):
        api.build_selection_proposal(tuple((root, f"v{i}.mp4") for i in range(129)))
    with pytest.raises(ValueError, match="4096"):
        api.build_selection_proposal(((root, "x" * 4097),))
    long_root = "/" + "r" * 4095
    with pytest.raises(ValueError, match="serialized proposal"):
        api.build_selection_proposal(
            tuple((long_root, f"{'x' * 4093}{i:03d}") for i in range(128))
        )


def test_symlink_sensitive_names_are_preserved_without_target_checks(
    monkeypatch, tmp_path, guard_selected_source_io,
):
    api = _api()
    sources = ((str(tmp_path / "possible-symlink-root"), "link/to/video.mp4"),)
    guard_selected_source_io(monkeypatch, sources)

    proposal = api.build_selection_proposal(sources)

    assert proposal.entries[0].root == sources[0][0]
    assert proposal.entries[0].relative_locator == sources[0][1]
    assert proposal.to_dict()["source_observation"] == "NOT_OBSERVED"


def test_shared_source_io_guard_rejects_link_and_access_probes(
    monkeypatch, tmp_path, guard_selected_source_io,
):
    root = str(tmp_path / "unobserved-source")
    guard_selected_source_io(monkeypatch, ((root, "clip.mp4"),))
    probes = [
        lambda: Path(root).lstat(),
        lambda: Path(root).is_symlink(),
        lambda: os.readlink(root),
        lambda: os.access(root, os.F_OK),
        lambda: os.path.islink(root),
    ]
    if hasattr(Path, "readlink"):
        probes.append(lambda: Path(root).readlink())

    for probe in probes:
        with pytest.raises(AssertionError, match="source"):
            probe()


def test_save_load_round_trip_is_canonical_and_tampering_is_refused(tmp_path):
    api = _api()
    sources = _sources(str(tmp_path / "never-touch-source"))
    proposal = api.build_selection_proposal(sources)
    output = tmp_path / "proposals" / "selection.json"
    api.save_selection_proposal(proposal, output)

    assert output.read_bytes() == proposal.to_bytes()
    loaded = api.load_selection_proposal(output)
    assert loaded.to_bytes() == proposal.to_bytes()
    assert stat.S_IMODE(output.stat().st_mode) == 0o600

    altered = json.loads(output.read_text())
    altered["entries"][0]["relative_locator"] = "tampered.mp4"
    output.write_text(json.dumps(altered, sort_keys=True, separators=(",", ":")))
    with pytest.raises(ValueError, match="canonical|digest|identity|proposal"):
        api.load_selection_proposal(output)


def test_loader_rejects_duplicate_json_keys(tmp_path):
    output = tmp_path / "duplicate.json"
    output.write_text('{"schema_version":"x","schema_version":"y"}')
    with pytest.raises(ValueError, match="duplicate|canonical|proposal"):
        _api().load_selection_proposal(output)


def test_output_destination_is_exclusive_separate_and_failure_leaves_no_partial_file(monkeypatch, tmp_path):
    api = _api()
    root = str(tmp_path / "source-root")
    proposal = api.build_selection_proposal(((root, "clip.mp4"),))
    with pytest.raises(ValueError, match="source|output|destination"):
        api.save_selection_proposal(proposal, Path(root) / "selection.json")
    with pytest.raises(ValueError, match="absolute"):
        api.save_selection_proposal(proposal, "relative/proposal.json")

    output = tmp_path / "out" / "proposal.json"
    output.parent.mkdir()
    output.write_bytes(b"preexisting")
    with pytest.raises(FileExistsError):
        api.save_selection_proposal(proposal, output)
    assert output.read_bytes() == b"preexisting"

    output.unlink()
    def fail_link(*_args, **_kwargs):
        raise OSError("injected exclusive publish failure")

    monkeypatch.setattr(os, "link", fail_link)
    with pytest.raises(OSError, match="injected"):
        api.save_selection_proposal(proposal, output)
    assert not output.exists()
    assert list(output.parent.iterdir()) == []


def test_save_refuses_a_manually_constructed_invalid_proposal(tmp_path):
    api = _api()
    proposal = api.build_selection_proposal(((str(tmp_path / "source-root"), "clip.mp4"),))
    invalid = replace(proposal, proposal_id="proposal_unverified")
    output = tmp_path / "output" / "proposal.json"

    with pytest.raises(ValueError, match="identity or digest"):
        api.save_selection_proposal(invalid, output)
    assert not output.exists()


def test_save_refuses_symlinked_output_parent_without_touching_selected_root(
    monkeypatch, tmp_path, guard_selected_source_io,
):
    api = _api()
    source_root = tmp_path / "selected-source-root"
    source_root.mkdir()
    sentinel = source_root / "untouched.txt"
    sentinel.write_bytes(b"synthetic source sentinel")
    output_alias = tmp_path / "output-alias"
    output_alias.symlink_to(source_root, target_is_directory=True)
    sources = ((str(source_root), "clip.mp4"),)
    proposal = api.build_selection_proposal(sources)

    with monkeypatch.context() as scoped:
        guard_selected_source_io(scoped, sources)
        with pytest.raises((OSError, ValueError), match="symlink|directory|output"):
            api.save_selection_proposal(proposal, output_alias / "proposal.json")

    assert list(source_root.iterdir()) == [sentinel]
    assert sentinel.read_bytes() == b"synthetic source sentinel"


def test_save_refuses_replaceable_shared_output_parent(tmp_path):
    api = _api()
    proposal = api.build_selection_proposal(((str(tmp_path / "source-root"), "clip.mp4"),))
    output_parent = tmp_path / "shared-output"
    output_parent.mkdir(mode=0o700)
    output_parent.chmod(0o777)
    output = output_parent / "new-child" / "proposal.json"

    with pytest.raises(ValueError, match="owned|writable|sticky"):
        api.save_selection_proposal(proposal, output)
    assert list(output_parent.iterdir()) == []


def test_output_capability_is_checked_when_saving(monkeypatch, tmp_path):
    api = _api()
    proposal = api.build_selection_proposal(((str(tmp_path / "source-root"), "clip.mp4"),))
    monkeypatch.setattr(os, "geteuid", None)

    with pytest.raises(RuntimeError, match="descriptor-relative"):
        api.save_selection_proposal(proposal, tmp_path / "output" / "proposal.json")


def test_temp_stream_failure_closes_descriptor_and_removes_temp(monkeypatch, tmp_path):
    api = _api()
    output = tmp_path / "output" / "proposal.json"
    proposal = api.build_selection_proposal(((str(tmp_path / "source-root"), "clip.mp4"),))
    output.parent.mkdir()
    original_fstat = os.fstat
    temp_descriptors = []

    def fail_fdopen(descriptor, *_args, **_kwargs):
        temp_descriptors.append(descriptor)
        raise OSError("injected fdopen failure")

    monkeypatch.setattr(os, "fdopen", fail_fdopen)
    with pytest.raises(OSError, match="injected fdopen"):
        api.save_selection_proposal(proposal, output)

    assert temp_descriptors
    with pytest.raises(OSError):
        original_fstat(temp_descriptors[0])
    assert list(output.parent.iterdir()) == []


def test_unsafe_output_directory_refusal_closes_all_open_directory_descriptors(monkeypatch, tmp_path):
    api = _api()
    proposal = api.build_selection_proposal(((str(tmp_path / "source-root"), "clip.mp4"),))
    unsafe_parent = tmp_path / "unsafe-output"
    unsafe_parent.mkdir(mode=0o700)
    unsafe_parent.chmod(0o777)
    opened = []
    closed = []
    original_open = os.open
    original_close = os.close

    def track_open(*args, **kwargs):
        descriptor = original_open(*args, **kwargs)
        opened.append(descriptor)
        return descriptor

    def track_close(descriptor):
        closed.append(descriptor)
        original_close(descriptor)

    monkeypatch.setattr(os, "open", track_open)
    monkeypatch.setattr(os, "close", track_close)
    with pytest.raises(ValueError, match="writable|sticky"):
        api.save_selection_proposal(proposal, unsafe_parent / "proposal.json")

    assert len(opened) == len(closed)
    assert list(unsafe_parent.iterdir()) == []


def test_proposal_cannot_load_as_authorized_multi_source_manifest(tmp_path):
    api = _api()
    output = tmp_path / "proposal.json"
    api.save_selection_proposal(
        api.build_selection_proposal(_sources(str(tmp_path / "not-a-source"))), output
    )

    from vip_fvs.source_adapter import MultiSourceManifest, load_multi_source_manifest

    assert not isinstance(api.load_selection_proposal(output), MultiSourceManifest)
    with pytest.raises((TypeError, ValueError)):
        load_multi_source_manifest(output)


def test_save_selection_proposal_handles_sandbox_eperm_and_preserves_security_checks(
    tmp_path, monkeypatch
):
    import errno
    import sys
    import vip_fvs.source_selection as source_selection

    if sys.platform != "darwin":
        pytest.skip("Darwin-specific App Sandbox ancestor EPERM fallback")

    api = _api()
    proposal = api.build_selection_proposal(((str(tmp_path / "source-root"), "clip.mp4"),))
    safe_parent = tmp_path / "safe_out"
    safe_parent.mkdir(mode=0o700)
    output = safe_parent / "nested" / "proposal.json"
    real_open = os.open

    def sandbox_eperm_open(path, flags, *args, **kwargs):
        if os.fspath(path) == "/" and kwargs.get("dir_fd") is None:
            raise PermissionError(errno.EPERM, "Operation not permitted", path)
        return real_open(path, flags, *args, **kwargs)

    monkeypatch.setattr(source_selection.os, "open", sandbox_eperm_open)
    api.save_selection_proposal(proposal, output)
    assert output.is_file()
    assert api.load_selection_proposal(output) == proposal

    symlink_parent = tmp_path / "symlink_out"
    symlink_parent.symlink_to(safe_parent, target_is_directory=True)
    with pytest.raises((OSError, ValueError), match="symlink|directory|output"):
        api.save_selection_proposal(proposal, symlink_parent / "proposal.json")

    unsafe_parent = tmp_path / "unsafe_out"
    unsafe_parent.mkdir(mode=0o700)
    unsafe_parent.chmod(0o777)
    with pytest.raises(ValueError, match="writable|sticky"):
        api.save_selection_proposal(proposal, unsafe_parent / "nested" / "proposal.json")
