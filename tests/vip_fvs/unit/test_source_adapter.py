from __future__ import annotations

from dataclasses import replace
import errno
import hashlib
import os
import sys

import pytest

from gate0.policy import PolicyDecision, PolicyDenied
from vip_fvs import source_adapter

SourceBinding = source_adapter.SourceBinding
inventory_source = source_adapter.inventory_source


def _manifest_api(name):
    value = getattr(source_adapter, name, None)
    assert value is not None, f"source_adapter must provide {name}"
    return value


_EXPECTED_EGRESS_DIGEST = "a" * 64


def _policy(revision: str = "rev_synthetic") -> PolicyDecision:
    return PolicyDecision(
        policy_decision_id="policy_fvs_source",
        revision_scope=(revision,),
        purpose="DISCOVER",
        sensitivity_consent="SYNTHETIC",
        allowed_artifact_types=("source_manifest", "discovery_authorization"),
        provider_model_boundary="local_only",
        retention_class="SOURCE_REFERENCE",
        expires_at="2099-01-01T00:00:00Z",
        revocation_ref=None,
        egress_manifest_digest=_EXPECTED_EGRESS_DIGEST,
        decision="ALLOW",
        effective_at_use=True,
    )


def _deny_source_io(monkeypatch, source):
    source_type = type(source)
    original_stat = source_type.stat
    original_read_bytes = source_type.read_bytes

    def guarded_stat(path, *args, **kwargs):
        if path == source:
            raise AssertionError("source metadata accessed before policy validation")
        return original_stat(path, *args, **kwargs)

    def guarded_read_bytes(path):
        if path == source:
            raise AssertionError("source bytes read before policy validation")
        return original_read_bytes(path)

    monkeypatch.setattr(source_type, "stat", guarded_stat)
    monkeypatch.setattr(source_type, "read_bytes", guarded_read_bytes)
    return original_read_bytes


def _guarded_source(tmp_path, monkeypatch):
    source = tmp_path / "synthetic.mp4"
    source.write_bytes(b"synthetic source bytes")
    _deny_source_io(monkeypatch, source)
    return source


def _assert_refused_before_io(tmp_path, monkeypatch, call_kwargs: dict, match: str) -> None:
    source = _guarded_source(tmp_path, monkeypatch)
    with pytest.raises(PolicyDenied, match=match):
        inventory_source(source, tmp_path / "run", **call_kwargs)
    assert not (tmp_path / "run").exists()


def _binding(tmp_path, name: str, revision: str, content: bytes) -> SourceBinding:
    source = tmp_path / name
    source.write_bytes(content)
    return inventory_source(
        source,
        tmp_path / f"run-{revision}",
        _policy(revision),
        expected_egress_manifest_digest=_EXPECTED_EGRESS_DIGEST,
    )


def _build_unsorted_multi_revision_payload(tmp_path):
    from gate0.canonical_json import canonical_bytes
    from gate0.identity import digest_bytes
    from gate0.inventory import ProbeEvidence, SourceOccurrence, build_inventory

    src_z = tmp_path / "z.mp4"
    src_a = tmp_path / "a.mp4"
    src_z.write_bytes(b"z-bytes")
    src_a.write_bytes(b"a-bytes")
    policy = replace(_policy("rev_z"), revision_scope=("rev_z", "rev_a"))
    probe = ProbeEvidence(
        ffprobe_json={"streams": [{"index": 0, "codec_type": "video"}]},
        time_base=(1, 1),
        probe_ref="synthetic_probe",
    )
    payload = build_inventory(
        occurrences=(
            SourceOccurrence("occ_z", "rev_z", "content_z", src_z),
            SourceOccurrence("occ_a", "rev_a", "content_a", src_a),
        ),
        probe_by_revision={"rev_z": probe, "rev_a": probe},
        authorization=policy,
        selected_stream_index=0,
        now="2026-01-01T00:00:00Z",
        expected_egress_manifest_digest=_EXPECTED_EGRESS_DIGEST,
    )
    canonical_digest = digest_bytes(
        canonical_bytes(
            {
                "source_records": list(payload.source_records),
                "discovery_records": list(payload.discovery_records),
                "policy_decision_id": policy.policy_decision_id,
            }
        )
    )
    return src_z, policy, payload, canonical_digest


@pytest.mark.parametrize(
    "case",
    [
        ("purpose", "PROCESS", None, "2026-11-15T12:00:00Z"),
        ("decision", "DENY", None, "2026-11-15T12:00:00Z"),
        ("effective_at_use", False, None, "2026-11-15T12:00:00Z"),
        ("revocation_ref", "revocation_1", None, "2026-11-15T12:00:00Z"),
        ("expires_at", "2000-01-01T00:00:00Z", None, None),
        ("allowed_artifact_types", ("window_sample_manifest",), None, "2026-11-15T12:00:00Z"),
        ("provider_model_boundary", "remote_provider", None, "2026-11-15T12:00:00Z"),
        ("retention_class", "DERIVED_REPLAYABLE", None, "2026-11-15T12:00:00Z"),
        ("revision_scope", ("rev_other",), "rev_synthetic", "2026-11-15T12:00:00Z"),
    ],
)
def test_invalid_discovery_policy_is_refused_before_source_io(tmp_path, monkeypatch, case):
    field, value, revision_id, now = case
    source = tmp_path / "synthetic.mp4"
    source.write_bytes(b"synthetic source bytes")
    original_read_bytes = _deny_source_io(monkeypatch, source)
    policy = replace(_policy(), **{field: value})

    with pytest.raises((PolicyDenied, ValueError)):
        inventory_source(
            source,
            tmp_path / "run",
            policy,
            revision_id=revision_id,
            now=now,
            expected_egress_manifest_digest=_EXPECTED_EGRESS_DIGEST,
        )

    assert not (tmp_path / "run").exists()
    assert original_read_bytes(source) == b"synthetic source bytes"


def test_naive_use_time_is_refused_before_source_io(tmp_path, monkeypatch):
    kwargs = {"policy": _policy(), "now": "2026-11-15T12:00:00", "expected_egress_manifest_digest": _EXPECTED_EGRESS_DIGEST}
    _assert_refused_before_io(tmp_path, monkeypatch, kwargs, "timezone-aware")


def test_egress_digest_mismatch_is_refused_before_source_io(tmp_path, monkeypatch):
    kwargs = {"policy": _policy(), "expected_egress_manifest_digest": "b" * 64}
    _assert_refused_before_io(tmp_path, monkeypatch, kwargs, "egress manifest mismatch")


def test_missing_discovery_policy_is_refused_before_source_io(tmp_path, monkeypatch):
    _assert_refused_before_io(tmp_path, monkeypatch, {"policy": None}, "missing discovery policy")


def test_naive_expiry_is_refused_at_use_before_source_io(tmp_path, monkeypatch):
    policy = replace(_policy(), expires_at="2099-01-01T00:00:00")
    kwargs = {"policy": policy, "expected_egress_manifest_digest": _EXPECTED_EGRESS_DIGEST}
    _assert_refused_before_io(tmp_path, monkeypatch, kwargs, "timezone-aware")


def test_explicit_fixture_time_remains_deterministic_for_synthetic_inventory(tmp_path):
    source = tmp_path / "synthetic.mp4"
    source.write_bytes(b"synthetic source bytes")
    policy = replace(_policy(), expires_at="2026-01-02T00:00:00Z")

    binding = inventory_source(
        source,
        tmp_path / "run",
        policy,
        now="2026-01-01T00:00:00Z",
        expected_egress_manifest_digest=_EXPECTED_EGRESS_DIGEST,
    )

    assert binding.inventory.source_records[0]["payload"]["custody"]["recorded_at"] == "2026-01-01T00:00:00Z"
    assert binding.inventory_envelope.created_at == "2026-01-01T00:00:00Z"


def test_inventory_source_records_digest_and_preserves_bytes(tmp_path):
    source = tmp_path / "synthetic.mp4"
    source.write_bytes(b"synthetic source bytes")
    before = source.read_bytes()

    binding = inventory_source(
        source,
        tmp_path / "run",
        _policy(),
        expected_egress_manifest_digest=_EXPECTED_EGRESS_DIGEST,
    )

    assert isinstance(binding, SourceBinding)
    assert binding.source_path == source
    assert binding.source_sha256 == hashlib.sha256(before).hexdigest()
    assert binding.revision_ref.revision_id
    assert binding.revision_ref.content_id
    assert binding.revision_ref.revision_id != binding.source_sha256
    assert binding.policy_decision_ref == "policy_fvs_source"
    assert binding.custody_state == "PRESERVED"
    assert binding.inventory.revision_refs[0] == binding.revision_ref
    assert binding.inventory.source_records[0]["payload"]["custody"]["state"] == "PRESERVED"
    assert source.read_bytes() == before
    assert (tmp_path / "run" / "source_manifest.json").exists()


def test_digest_is_separate_from_logical_revision(tmp_path):
    source = tmp_path / "clip.bin"
    source.write_bytes(b"same bytes")
    binding = inventory_source(
        source,
        tmp_path / "run",
        _policy(),
        expected_egress_manifest_digest=_EXPECTED_EGRESS_DIGEST,
    )

    record = binding.inventory.source_records[0]["payload"]
    assert record["revision_id"] == binding.revision_ref.revision_id
    assert record["content_digest"] == binding.source_sha256
    assert "source_sha256" not in binding.revision_ref.__dict__


@pytest.mark.parametrize(
    "case",
    [
        pytest.param(({}, None, False, "expected_egress_manifest_digest is required"), id="omitted-egress"),
        pytest.param(({}, "", False, "expected_egress_manifest_digest is required"), id="empty-egress"),
        pytest.param(({}, "   ", False, "expected_egress_manifest_digest is required"), id="blank-egress"),
        pytest.param(
            ({"provider_model_boundary": "cloud_exfil_untrusted"}, _EXPECTED_EGRESS_DIGEST, False, "provider boundary mismatch"),
            id="hostile-provider-boundary",
        ),
        pytest.param(
            ({"retention_class": "UNBOUNDED_EXPORT"}, _EXPECTED_EGRESS_DIGEST, False, "retention class mismatch"),
            id="hostile-retention-class",
        ),
        pytest.param(
            ({"provider_model_boundary": "cloud_exfil_untrusted"}, _EXPECTED_EGRESS_DIGEST, True, "provider boundary mismatch"),
            id="precheck-with-bypassed-gate0-validator",
        ),
    ],
)
def test_discovery_boundary_precheck_refuses_hostile_or_omitted_egress_before_source_io(
    tmp_path, monkeypatch, case
):
    policy_overrides, expected_digest, bypass_validator, expected_match = case
    if bypass_validator:
        monkeypatch.setattr(source_adapter, "validate_inventory_authorization", lambda *a, **kw: None)
    call_kwargs = {
        "policy": replace(_policy(), **policy_overrides),
        "expected_egress_manifest_digest": expected_digest,
    }
    _assert_refused_before_io(tmp_path, monkeypatch, call_kwargs, expected_match)


def test_inventory_source_rejects_multi_scope_without_revision_and_symlink_run_dir(tmp_path):
    source = tmp_path / "clip.mp4"
    source.write_bytes(b"bytes")
    multi_policy = replace(_policy("rev_a"), revision_scope=("rev_a", "rev_b"))

    with pytest.raises(ValueError, match="REVISION_ID_REQUIRED_FOR_MULTI_SCOPE_POLICY"):
        inventory_source(
            source,
            tmp_path / "run",
            multi_policy,
            expected_egress_manifest_digest=_EXPECTED_EGRESS_DIGEST,
        )

    with pytest.raises(ValueError, match="REVISION_OUTSIDE_POLICY_SCOPE"):
        inventory_source(
            source,
            tmp_path / "run",
            multi_policy,
            revision_id="rev_c",
            expected_egress_manifest_digest=_EXPECTED_EGRESS_DIGEST,
        )

    with pytest.raises(ValueError, match="content digest"):
        inventory_source(
            source,
            tmp_path / "run",
            _policy("0" * 64),
            expected_egress_manifest_digest=_EXPECTED_EGRESS_DIGEST,
        )

    real_dir = tmp_path / "real_run"
    real_dir.mkdir()
    link_dir = tmp_path / "link_run"
    link_dir.symlink_to(real_dir)
    with pytest.raises(ValueError, match="RUN_DIR_SYMLINK_REFUSED"):
        inventory_source(
            source,
            link_dir,
            _policy("rev_a"),
            expected_egress_manifest_digest=_EXPECTED_EGRESS_DIGEST,
        )


def test_open_parent_dir_nofollow_handles_sandbox_eperm_ancestor_without_weakening_symlinks(
    tmp_path, monkeypatch
):
    if sys.platform != "darwin":
        pytest.skip("Darwin-specific App Sandbox ancestor EPERM fallback")

    real_dir = tmp_path / "sandboxed_root" / "nested"
    real_dir.mkdir(parents=True)
    clip = real_dir / "clip.mp4"
    clip.write_bytes(b"clip")

    real_open = os.open

    def sandbox_eperm_open(path, flags, *args, dir_fd=None, **kwargs):
        if dir_fd is not None and path == real_dir.parent.name:
            raise PermissionError(errno.EPERM, "Operation not permitted", path)
        return real_open(path, flags, *args, dir_fd=dir_fd, **kwargs) if dir_fd is not None else real_open(
            path, flags, *args, **kwargs
        )

    monkeypatch.setattr(source_adapter.os, "open", sandbox_eperm_open)
    fd, leaf, resolved = source_adapter._open_parent_dir_nofollow(clip, code_prefix="SOURCE")
    try:
        assert leaf == "clip.mp4"
        assert resolved == clip.resolve()
    finally:
        os.close(fd)

    link_ancestor = tmp_path / "link_ancestor"
    link_ancestor.symlink_to(real_dir.parent)
    with pytest.raises(ValueError, match="SOURCE_SYMLINK_REFUSED"):
        source_adapter._open_parent_dir_nofollow(
            link_ancestor / "nested" / "clip.mp4", code_prefix="SOURCE"
        )

    link_parent = tmp_path / "link_parent"
    link_parent.symlink_to(real_dir)
    with pytest.raises(ValueError, match="SOURCE_PARENT_SYMLINK_REFUSED"):
        source_adapter._open_parent_dir_nofollow(link_parent / "clip.mp4", code_prefix="SOURCE")

    real_fcntl = source_adapter.fcntl.fcntl

    def mismatched_getpath(fd_arg, cmd, arg=0):
        if cmd == getattr(source_adapter.fcntl, "F_GETPATH", None):
            return b"/private/tmp/mismatched_target\x00".ljust(1024, b"\x00")
        return real_fcntl(fd_arg, cmd, arg)

    monkeypatch.setattr(source_adapter.fcntl, "fcntl", mismatched_getpath)
    with pytest.raises(ValueError, match="SOURCE_SYMLINK_REFUSED"):
        source_adapter._open_parent_dir_nofollow(clip, code_prefix="SOURCE")
    monkeypatch.setattr(source_adapter.fcntl, "fcntl", real_fcntl)

    def deny_all_open(path, flags, *args, dir_fd=None, **kwargs):
        if dir_fd is not None and path == real_dir.parent.name:
            raise PermissionError(errno.EPERM, "Operation not permitted", path)
        if os.fspath(path) == os.fspath(real_dir.resolve()):
            raise PermissionError(errno.EPERM, "Operation not permitted", path)
        return real_open(path, flags, *args, dir_fd=dir_fd, **kwargs) if dir_fd is not None else real_open(
            path, flags, *args, **kwargs
        )

    monkeypatch.setattr(source_adapter.os, "open", deny_all_open)
    with pytest.raises(ValueError, match="SOURCE_PARENT_UNREADABLE"):
        source_adapter._open_parent_dir_nofollow(clip, code_prefix="SOURCE")


def test_read_regular_file_bytes_and_stream_sha256_enforce_boundary_guards(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    good = root / "good.json"
    good.write_bytes(b'{"ok":true}')
    assert source_adapter._read_regular_file_bytes(good, allowed_root=root, code_prefix="CFG") == b'{"ok":true}'
    assert source_adapter._read_regular_file_bytes(
        "good.json", allowed_root=root, code_prefix="CFG"
    ) == b'{"ok":true}'

    outside = tmp_path / "outside.json"
    outside.write_bytes(b"{}")
    with pytest.raises(ValueError, match="CFG_PATH_ESCAPE"):
        source_adapter._read_regular_file_bytes(outside, allowed_root=root, code_prefix="CFG")

    symlink_file = root / "link.json"
    symlink_file.symlink_to(good)
    with pytest.raises(ValueError, match="CFG_SYMLINK_REFUSED"):
        source_adapter._read_regular_file_bytes(symlink_file, allowed_root=root, code_prefix="CFG")
    with pytest.raises(ValueError, match="SOURCE_SYMLINK_REFUSED"):
        source_adapter._stream_source_sha256_nofollow(symlink_file)

    hardlink_file = root / "hard.json"
    os.link(good, hardlink_file)
    with pytest.raises(ValueError, match="CFG_HARDLINK_REFUSED"):
        source_adapter._read_regular_file_bytes(hardlink_file, allowed_root=root, code_prefix="CFG")
    with pytest.raises(ValueError, match="SOURCE_HARDLINK_REFUSED"):
        source_adapter._stream_source_sha256_nofollow(hardlink_file)
    hardlink_file.unlink()

    with pytest.raises(ValueError, match="CFG_QUOTA_EXCEEDED"):
        source_adapter._read_regular_file_bytes(good, allowed_root=root, max_bytes=4, code_prefix="CFG")

    with pytest.raises(ValueError, match="CFG_MISSING"):
        source_adapter._read_regular_file_bytes(
            root / "absent.json", allowed_root=root, missing_error="CFG_MISSING", code_prefix="CFG"
        )

    with pytest.raises(ValueError, match="CFG_NOT_REGULAR_FILE"):
        source_adapter._read_regular_file_bytes(root, allowed_root=tmp_path, code_prefix="CFG")

    with pytest.raises(ValueError, match="SOURCE_UNREADABLE"):
        source_adapter._stream_source_sha256_nofollow(root / "absent.bin")


def test_observe_source_availability_nofollow_states(tmp_path):
    clip = tmp_path / "clip.mp4"
    clip.write_bytes(b"clip")
    assert source_adapter._observe_source_availability_nofollow(clip) == "AVAILABLE"
    assert source_adapter._observe_source_availability_nofollow(tmp_path / "missing.mp4") == "UNAVAILABLE"
    assert source_adapter._observe_source_availability_nofollow(tmp_path) == "NOT_OBSERVED"

    symlink = tmp_path / "link.mp4"
    symlink.symlink_to(clip)
    assert source_adapter._observe_source_availability_nofollow(symlink) == "NOT_OBSERVED"

    hardlink = tmp_path / "hard.mp4"
    os.link(clip, hardlink)
    assert source_adapter._observe_source_availability_nofollow(hardlink) == "NOT_OBSERVED"
