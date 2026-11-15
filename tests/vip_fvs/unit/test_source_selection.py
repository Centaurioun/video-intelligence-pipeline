from __future__ import annotations

import importlib
import builtins
from dataclasses import replace
import glob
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


def _guard_source_inspection(monkeypatch, sources):
    path_type = type(Path("/"))
    roots = {root for root, _ in sources}

    def forbidden(path):
        value = os.fsdecode(os.fspath(path))
        return any(value == root or value.startswith(root.rstrip("/") + "/") for root in roots)

    for name in ("stat", "exists", "is_file", "resolve", "open", "read_bytes", "glob", "rglob"):
        original = getattr(path_type, name)

        def guarded(self, *args, _original=original, _name=name, **kwargs):
            if forbidden(self):
                raise AssertionError(f"source {_name} forbidden for {self}")
            return _original(self, *args, **kwargs)

        monkeypatch.setattr(path_type, name, guarded)
    for module, name in (
        (os, "stat"), (os, "lstat"), (os, "open"), (os, "scandir"), (os, "listdir"),
        (builtins, "open"), (glob, "glob"), (glob, "iglob"),
    ):
        original = getattr(module, name)

        def guarded(path, *args, _original=original, _name=name, **kwargs):
            if forbidden(path):
                raise AssertionError(f"source {_name} forbidden for {path}")
            return _original(path, *args, **kwargs)

        monkeypatch.setattr(module, name, guarded)
    original_realpath = os.path.realpath

    def guarded_realpath(path, *args, **kwargs):
        if forbidden(path):
            raise AssertionError(f"source realpath forbidden for {path}")
        return original_realpath(path, *args, **kwargs)

    monkeypatch.setattr(os.path, "realpath", guarded_realpath)


def test_proposal_is_deterministic_ordered_and_allows_repeated_roots(monkeypatch, tmp_path):
    api = _api()
    root = str(tmp_path / "not-created")
    sources = _sources(root, third_root=str(tmp_path / "also-not-created"))
    _guard_source_inspection(monkeypatch, sources)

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


def test_symlink_sensitive_names_are_preserved_without_target_checks(monkeypatch, tmp_path):
    api = _api()
    sources = ((str(tmp_path / "possible-symlink-root"), "link/to/video.mp4"),)
    _guard_source_inspection(monkeypatch, sources)

    proposal = api.build_selection_proposal(sources)

    assert proposal.entries[0].root == sources[0][0]
    assert proposal.entries[0].relative_locator == sources[0][1]
    assert proposal.to_dict()["source_observation"] == "NOT_OBSERVED"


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


def test_save_refuses_symlinked_output_parent_without_touching_selected_root(monkeypatch, tmp_path):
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
        _guard_source_inspection(scoped, sources)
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
