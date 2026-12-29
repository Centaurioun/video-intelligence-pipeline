from __future__ import annotations

import hashlib
import json
import os
from dataclasses import FrozenInstanceError, replace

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


@pytest.mark.parametrize(
    ("field", "value", "revision_id", "now"),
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
def test_invalid_discovery_policy_is_refused_before_source_io(tmp_path, monkeypatch, field, value, revision_id, now):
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


def _binding(tmp_path, name: str, revision: str, content: bytes) -> SourceBinding:
    source = tmp_path / name
    source.write_bytes(content)
    return inventory_source(
        source,
        tmp_path / f"run-{revision}",
        _policy(revision),
        expected_egress_manifest_digest=_EXPECTED_EGRESS_DIGEST,
    )


def test_multi_source_manifest_is_canonically_ordered_and_digest_stable(tmp_path):
    MultiSourceManifest = _manifest_api("MultiSourceManifest")
    build_multi_source_manifest = _manifest_api("build_multi_source_manifest")
    zulu = _binding(tmp_path, "zulu.mp4", "rev_z", b"z bytes")
    alpha = _binding(tmp_path, "alpha.mp4", "rev_a", b"a bytes")

    forward = build_multi_source_manifest((zulu, alpha))
    reverse = build_multi_source_manifest((alpha, zulu))

    assert isinstance(forward, MultiSourceManifest)
    assert tuple(entry.revision_id for entry in forward.entries) == ("rev_a", "rev_z")
    assert forward.entries == reverse.entries
    assert forward.manifest_digest == reverse.manifest_digest
    with pytest.raises(FrozenInstanceError):
        forward.manifest_digest = "0" * 64


def test_multi_source_manifest_allows_same_digest_at_distinct_locators_without_collapsing_revision_identity(tmp_path):
    build_multi_source_manifest = _manifest_api("build_multi_source_manifest")
    first = _binding(tmp_path, "copy-1.mp4", "rev_one", b"identical bytes")
    second = _binding(tmp_path, "copy-2.mp4", "rev_two", b"identical bytes")

    manifest = build_multi_source_manifest((first, second))

    assert len(manifest.entries) == 2
    assert {entry.source_sha256 for entry in manifest.entries} == {first.source_sha256}
    assert {entry.revision_id for entry in manifest.entries} == {"rev_one", "rev_two"}
    assert {entry.source_path for entry in manifest.entries} == {first.source_path, second.source_path}


@pytest.mark.parametrize("duplicate", ["revision", "locator"])
def test_multi_source_manifest_rejects_duplicate_revision_and_duplicate_current_locator(tmp_path, duplicate):
    build_multi_source_manifest = _manifest_api("build_multi_source_manifest")
    first = _binding(tmp_path, "same.mp4", "rev_one", b"same bytes")
    if duplicate == "revision":
        second = _binding(tmp_path, "other.mp4", "rev_one", b"other bytes")
    else:
        second = _binding(tmp_path, "same.mp4", "rev_two", b"same bytes")

    with pytest.raises(ValueError):
        build_multi_source_manifest((first, second))


def test_multi_source_manifest_rejects_empty_snapshot():
    build_multi_source_manifest = _manifest_api("build_multi_source_manifest")
    with pytest.raises(ValueError):
        build_multi_source_manifest(())


def test_manifest_round_trip_preserves_closed_fields_and_rejects_tampered_digest_or_extra_fields(tmp_path):
    SourceManifestEntry = _manifest_api("SourceManifestEntry")
    build_multi_source_manifest = _manifest_api("build_multi_source_manifest")
    load_multi_source_manifest = _manifest_api("load_multi_source_manifest")
    save_multi_source_manifest = _manifest_api("save_multi_source_manifest")
    binding = _binding(tmp_path, "one.mp4", "rev_one", b"source")
    manifest = build_multi_source_manifest((binding,))
    destination = tmp_path / "manifest.json"

    save_multi_source_manifest(manifest, destination)
    raw = destination.read_bytes()
    loaded = load_multi_source_manifest(destination)

    assert raw.decode("utf-8") == json.dumps(
        json.loads(raw.decode("utf-8")), ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    assert loaded == manifest
    assert loaded.entries[0] == SourceManifestEntry(
        revision_id=binding.revision_ref.revision_id,
        content_id=binding.revision_ref.content_id,
        source_path=binding.source_path,
        source_sha256=binding.source_sha256,
        selected_stream_index=binding.revision_ref.selected_stream_index,
        selection_source=binding.revision_ref.selection_source,
        inventory_digest=binding.inventory.inventory_digest,
        policy_decision_ref=binding.policy_decision_ref,
        custody_state=binding.custody_state,
        inventory_artifact_id=binding.inventory_envelope.artifact_id,
        inventory_payload_digest=binding.inventory_envelope.payload_digest,
    )

    document = json.loads(raw.decode("utf-8"))
    tampered = dict(document, manifest_digest="0" * 64)
    destination.write_text(json.dumps(tampered), encoding="utf-8")
    with pytest.raises(ValueError):
        load_multi_source_manifest(destination)

    extra_field = dict(document, unexpected="closed schema")
    destination.write_text(json.dumps(extra_field), encoding="utf-8")
    with pytest.raises(ValueError):
        load_multi_source_manifest(destination)


def test_manifest_load_does_not_open_or_probe_source_paths(tmp_path, monkeypatch):
    build_multi_source_manifest = _manifest_api("build_multi_source_manifest")
    load_multi_source_manifest = _manifest_api("load_multi_source_manifest")
    save_multi_source_manifest = _manifest_api("save_multi_source_manifest")
    binding = _binding(tmp_path, "source.mp4", "rev_one", b"source bytes")
    manifest_path = tmp_path / "manifest.json"
    source_path = binding.source_path

    original_read_bytes = type(source_path).read_bytes
    original_open = type(source_path).open

    def fail_on_source(self):
        if self == source_path:
            raise AssertionError("manifest operation reopened a source path")
        return original_read_bytes(self)

    def fail_open_on_source(self, *args, **kwargs):
        if self == source_path:
            raise AssertionError("manifest operation opened a source path")
        return original_open(self, *args, **kwargs)

    def fail_probe(*args, **kwargs):
        raise AssertionError("manifest operation probed a source")

    monkeypatch.setattr(type(source_path), "read_bytes", fail_on_source)
    monkeypatch.setattr(type(source_path), "open", fail_open_on_source)
    monkeypatch.setattr(source_adapter, "_synthetic_probe", fail_probe)
    monkeypatch.setattr(source_adapter, "probe_real_source", fail_probe)
    manifest = build_multi_source_manifest((binding,))
    save_multi_source_manifest(manifest, manifest_path)
    loaded = load_multi_source_manifest(manifest_path)

    assert loaded.entries[0].source_path == source_path
    assert loaded.entries[0].source_sha256 == binding.source_sha256


def test_manifest_entry_keeps_locator_revision_content_and_digest_semantics_separate(tmp_path):
    SourceManifestEntry = _manifest_api("SourceManifestEntry")
    build_multi_source_manifest = _manifest_api("build_multi_source_manifest")
    first = _binding(tmp_path, "first.mp4", "rev_first", b"shared bytes")
    second = _binding(tmp_path, "second.mp4", "rev_second", b"shared bytes")
    manifest = build_multi_source_manifest((first, second))

    assert all(isinstance(entry, SourceManifestEntry) for entry in manifest.entries)
    assert first.source_sha256 == second.source_sha256
    assert first.revision_ref.content_id != second.revision_ref.content_id
    assert first.revision_ref.revision_id != second.revision_ref.revision_id
    assert first.source_path != second.source_path
    assert manifest.find_entry(first.source_path, first.source_sha256) == manifest.entries[0]
    assert manifest.find_entry(first.source_path, "f" * 64) is None
    assert manifest.find_entry(second.source_path, "f" * 64) is None
    assert manifest.find_entry(tmp_path / "missing.mp4", first.source_sha256) is None


def test_manifest_rejects_binding_whose_byte_digest_disagrees_with_inventory(tmp_path):
    build_multi_source_manifest = _manifest_api("build_multi_source_manifest")
    binding = _binding(tmp_path, "source.mp4", "rev_one", b"source bytes")
    inconsistent = replace(binding, source_sha256="f" * 64)

    with pytest.raises(ValueError):
        build_multi_source_manifest((inconsistent,))


def test_manifest_load_rejects_non_digest_source_sha256_even_with_recomputed_manifest_digest(tmp_path):
    build_multi_source_manifest = _manifest_api("build_multi_source_manifest")
    load_multi_source_manifest = _manifest_api("load_multi_source_manifest")
    save_multi_source_manifest = _manifest_api("save_multi_source_manifest")
    binding = _binding(tmp_path, "source.mp4", "rev_one", b"source bytes")
    manifest_path = tmp_path / "manifest.json"
    save_multi_source_manifest(build_multi_source_manifest((binding,)), manifest_path)
    document = json.loads(manifest_path.read_text(encoding="utf-8"))
    document["entries"][0]["source_sha256"] = "not-a-sha256"
    body = {key: value for key, value in document.items() if key != "manifest_digest"}
    document["manifest_digest"] = hashlib.sha256(
        json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    manifest_path.write_text(
        json.dumps(document, ensure_ascii=False, sort_keys=True, separators=(",", ":")),
        encoding="utf-8",
    )

    with pytest.raises(ValueError):
        load_multi_source_manifest(manifest_path)


def test_manifest_save_refuses_a_source_locator_as_its_destination(tmp_path):
    build_multi_source_manifest = _manifest_api("build_multi_source_manifest")
    save_multi_source_manifest = _manifest_api("save_multi_source_manifest")
    binding = _binding(tmp_path, "source.mp4", "rev_one", b"immutable source bytes")
    manifest = build_multi_source_manifest((binding,))
    before = binding.source_path.read_bytes()

    with pytest.raises(ValueError):
        save_multi_source_manifest(manifest, binding.source_path)

    assert binding.source_path.read_bytes() == before


def test_manifest_save_refuses_a_hardlink_to_a_source_as_its_destination(tmp_path):
    build_multi_source_manifest = _manifest_api("build_multi_source_manifest")
    save_multi_source_manifest = _manifest_api("save_multi_source_manifest")
    binding = _binding(tmp_path, "source.mp4", "rev_one", b"immutable source bytes")
    manifest = build_multi_source_manifest((binding,))
    alias = tmp_path / "source-alias.mp4"
    os.link(binding.source_path, alias)
    before = binding.source_path.read_bytes()

    with pytest.raises(ValueError):
        save_multi_source_manifest(manifest, alias)

    assert binding.source_path.read_bytes() == before


def test_manifest_rejects_inventory_payload_with_stale_inventory_digest(tmp_path):
    build_multi_source_manifest = _manifest_api("build_multi_source_manifest")
    binding = _binding(tmp_path, "source.mp4", "rev_one", b"source bytes")
    inconsistent_inventory = replace(binding.inventory, inventory_digest="f" * 64)
    inconsistent_binding = replace(binding, inventory=inconsistent_inventory)

    with pytest.raises(ValueError):
        build_multi_source_manifest((inconsistent_binding,))


def test_manifest_rejects_mutated_inventory_record_digest(tmp_path):
    build_multi_source_manifest = _manifest_api("build_multi_source_manifest")
    binding = _binding(tmp_path, "source.mp4", "rev_one", b"source bytes")
    binding.inventory.source_records[0]["payload"]["custody"]["authority"] = "changed"

    with pytest.raises(ValueError):
        build_multi_source_manifest((binding,))


def test_open_parent_dir_nofollow_handles_sandbox_eperm_ancestor_without_weakening_symlinks(
    tmp_path, monkeypatch
):
    import errno
    import sys

    if sys.platform != "darwin":
        pytest.skip("Darwin-specific App Sandbox ancestor EPERM fallback")

    real_dir = tmp_path / "sandboxed_root" / "nested"
    real_dir.mkdir(parents=True)
    clip = real_dir / "clip.mp4"
    clip.write_bytes(b"clip")

    real_open = os.open

    def sandbox_eperm_open(path, flags, *args, dir_fd=None, **kwargs):
        # Simulate App Sandbox denying O_RDONLY on intermediate ancestor dir_fd traversal.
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

    # Ancestor symlink must still be refused even under EPERM traversal fallback.
    link_ancestor = tmp_path / "link_ancestor"
    link_ancestor.symlink_to(real_dir.parent)
    with pytest.raises(ValueError, match="SOURCE_SYMLINK_REFUSED"):
        source_adapter._open_parent_dir_nofollow(
            link_ancestor / "nested" / "clip.mp4", code_prefix="SOURCE"
        )

    # Immediate parent symlink must still be refused.
    link_parent = tmp_path / "link_parent"
    link_parent.symlink_to(real_dir)
    with pytest.raises(ValueError, match="SOURCE_PARENT_SYMLINK_REFUSED"):
        source_adapter._open_parent_dir_nofollow(link_parent / "clip.mp4", code_prefix="SOURCE")

    # Even if lstat on an EPERM ancestor fails with EPERM and F_GETPATH returns a mismatched target,
    # fallback MUST refuse with SOURCE_SYMLINK_REFUSED.
    real_fcntl = source_adapter.fcntl.fcntl

    def mismatched_getpath(fd_arg, cmd, arg=0):
        if cmd == getattr(source_adapter.fcntl, "F_GETPATH", None):
            return b"/private/tmp/mismatched_target\x00".ljust(1024, b"\x00")
        return real_fcntl(fd_arg, cmd, arg)

    monkeypatch.setattr(source_adapter.fcntl, "fcntl", mismatched_getpath)
    with pytest.raises(ValueError, match="SOURCE_SYMLINK_REFUSED"):
        source_adapter._open_parent_dir_nofollow(clip, code_prefix="SOURCE")
    monkeypatch.setattr(source_adapter.fcntl, "fcntl", real_fcntl)

    # Ungranted leaf parent (EPERM on leaf-parent direct open) must still fail closed.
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


def test_strict_vs_legacy_multi_revision_inventory_digest_verification(tmp_path):
    build_multi_source_manifest = _manifest_api("build_multi_source_manifest")
    verify_inventory_payload_digest = _manifest_api("verify_inventory_payload_digest")
    src_z, policy, payload, canonical_digest = _build_unsorted_multi_revision_payload(tmp_path)

    # Frozen src/gate0/inventory.py hashes unsorted auth_rows while publishing sorted discovery_records.
    assert payload.inventory_digest != canonical_digest

    with pytest.raises(ValueError, match="inventory digest mismatch"):
        verify_inventory_payload_digest(payload)
    verify_inventory_payload_digest(payload, allow_legacy_unsorted_digest=True)

    record_args = (
        payload.source_records,
        payload.discovery_records,
        policy.policy_decision_id,
        payload.inventory_digest,
    )
    assert not source_adapter._verify_inventory_records_and_digest(*record_args)
    assert source_adapter._verify_inventory_records_and_digest(
        *record_args, allow_legacy_unsorted_digest=True
    )

    binding = SourceBinding(
        revision_ref=payload.revision_refs[0],
        source_path=src_z,
        source_sha256=hashlib.sha256(src_z.read_bytes()).hexdigest(),
        inventory=payload,
        policy_decision_ref=policy.policy_decision_id,
        custody_state="PRESERVED",
        inventory_envelope=None,
    )
    with pytest.raises(ValueError, match="inventory digest mismatch"):
        build_multi_source_manifest((binding,))
    legacy_manifest = build_multi_source_manifest((binding,), allow_legacy_unsorted_digest=True)
    assert len(legacy_manifest.entries) == 1

    canonical_payload = replace(payload, inventory_digest=canonical_digest)
    verify_inventory_payload_digest(canonical_payload)
    strict_manifest = build_multi_source_manifest((replace(binding, inventory=canonical_payload),))
    assert len(strict_manifest.entries) == 1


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


def test_save_and_load_manifest_reject_non_canonical_duplicate_keys_and_unsafe_targets(tmp_path):
    build_multi_source_manifest = _manifest_api("build_multi_source_manifest")
    load_multi_source_manifest = _manifest_api("load_multi_source_manifest")
    save_multi_source_manifest = _manifest_api("save_multi_source_manifest")

    binding = _binding(tmp_path, "clip.mp4", "rev_one", b"bytes")
    manifest = build_multi_source_manifest((binding,))

    out_root = tmp_path / "out"
    out_root.mkdir()
    other_root = tmp_path / "other"
    other_root.mkdir()

    with pytest.raises(ValueError, match="MANIFEST_OUTPUT_ROOT_MISMATCH"):
        save_multi_source_manifest(
            manifest,
            out_root / "manifest.json",
            authorized_output_root=out_root,
            allowed_root=other_root,
        )

    existing_link = out_root / "link.json"
    existing_link.symlink_to(other_root)
    with pytest.raises(ValueError, match="MANIFEST_OUTPUT_SYMLINK_REFUSED"):
        save_multi_source_manifest(manifest, existing_link, allowed_root=out_root)

    dest = out_root / "manifest.json"
    save_multi_source_manifest(manifest, dest, allowed_root=out_root)
    # Overwriting a valid regular destination atomically succeeds.
    save_multi_source_manifest(manifest, dest, allowed_root=out_root)
    assert load_multi_source_manifest(dest, allowed_root=out_root) == manifest

    raw_doc = json.loads(dest.read_text(encoding="utf-8"))
    # Pretty-printed (non-canonical) JSON must be refused even with valid digest.
    dest.write_text(json.dumps(raw_doc, indent=2, sort_keys=True), encoding="utf-8")
    with pytest.raises(ValueError, match="manifest JSON is not canonical"):
        load_multi_source_manifest(dest, allowed_root=out_root)

    # Duplicate keys must be refused.
    dest.write_text('{"entries":[],"entries":[]}', encoding="utf-8")
    with pytest.raises(ValueError, match="invalid manifest JSON"):
        load_multi_source_manifest(dest, allowed_root=out_root)


def test_v1_1_manifest_and_v1_occurrence_recovery_round_trip(tmp_path):
    build_multi_source_manifest = _manifest_api("build_multi_source_manifest")
    load_multi_source_manifest = _manifest_api("load_multi_source_manifest")
    save_multi_source_manifest = _manifest_api("save_multi_source_manifest")
    recover_from_payload = _manifest_api("recover_occurrence_id_from_inventory_payload")
    recover_from_sm = _manifest_api("recover_occurrence_id_from_source_manifest")
    resolve_ids = _manifest_api("resolve_manifest_occurrence_ids")
    v1_1_schema = _manifest_api("MULTI_SOURCE_MANIFEST_V1_1_SCHEMA")

    source = tmp_path / "clip.mp4"
    source.write_bytes(b"v1-v11 bytes")
    run_dir = tmp_path / "run"
    binding = inventory_source(
        source,
        run_dir,
        _policy("rev_occ"),
        occurrence_id="occ_explicit_1",
        expected_egress_manifest_digest=_EXPECTED_EGRESS_DIGEST,
    )

    manifest_v1 = build_multi_source_manifest((binding,))
    assert manifest_v1.entries[0].occurrence_id is None
    assert manifest_v1.entries[0].occurrence_identity_state == "NOT_RECORDED_IN_V1_MANIFEST"

    assert recover_from_payload(manifest_v1.entries[0], binding.inventory) == "occ_explicit_1"
    sm_path = run_dir / "source_manifest.json"
    assert recover_from_sm(manifest_v1.entries[0], sm_path, allowed_root=run_dir) == "occ_explicit_1"
    resolved = resolve_ids(
        manifest_v1,
        inventory_payloads=(binding.inventory,),
        source_manifest_paths=(sm_path,),
        allowed_root=run_dir,
    )
    assert resolved == {("rev_occ", str(source)): "occ_explicit_1"}

    manifest_v1_1 = build_multi_source_manifest((binding,), schema_version=v1_1_schema)
    assert manifest_v1_1.entries[0].occurrence_id == "occ_explicit_1"
    assert manifest_v1_1.entries[0].occurrence_identity_state == "VERIFIED"
    m_path = tmp_path / "manifest_v1_1.json"
    save_multi_source_manifest(manifest_v1_1, m_path)
    assert load_multi_source_manifest(m_path) == manifest_v1_1
    assert resolve_ids(manifest_v1_1) == {("rev_occ", str(source)): "occ_explicit_1"}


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


def test_indexed_manifest_and_entry_state_invariants(tmp_path):
    first = _binding(tmp_path, "first.mp4", "rev_a", b"shared")
    second = _binding(tmp_path, "second.mp4", "rev_b", b"shared")
    manifest = source_adapter.build_multi_source_manifest((second, first))
    indexed = source_adapter.index_multi_source_manifest(manifest)

    assert indexed.find_entry(first.source_path, first.source_sha256) == manifest.entries[0]
    assert indexed.find_entry(first.source_path, "f" * 64) is None
    assert indexed.entries_for_sha256(first.source_sha256) == manifest.entries
    assert indexed.entries_for_sha256("f" * 64) == ()

    with pytest.raises(ValueError, match="not canonically ordered"):
        source_adapter.MultiSourceManifest(
            (manifest.entries[1], manifest.entries[0]),
            manifest.manifest_digest,
        )

    entry = manifest.entries[0]
    with pytest.raises(ValueError, match="must be paired"):
        replace(entry, inventory_artifact_id=None)
    with pytest.raises(ValueError, match="invalid occurrence_identity_state"):
        replace(entry, occurrence_identity_state="BOGUS")
    with pytest.raises(ValueError, match="requires occurrence_id=None"):
        replace(entry, occurrence_id="occ_1", occurrence_identity_state="NOT_RECORDED_IN_V1_MANIFEST")
    with pytest.raises(ValueError, match=source_adapter.OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST):
        replace(entry, occurrence_id=None, occurrence_identity_state="VERIFIED")


def test_source_manifest_recovery_rejects_tampered_records_and_propagates_security_errors(tmp_path):
    source = tmp_path / "clip.mp4"
    source.write_bytes(b"bytes")
    run_dir = tmp_path / "run"
    binding = inventory_source(
        source,
        run_dir,
        _policy("rev_one"),
        occurrence_id="occ_1",
        expected_egress_manifest_digest=_EXPECTED_EGRESS_DIGEST,
    )
    manifest = source_adapter.build_multi_source_manifest((binding,))
    sm_path = run_dir / "source_manifest.json"

    # Malformed non-matching source_manifest JSON is skipped when another valid path matches,
    # whereas a symlink source_manifest path raises a security read error immediately.
    bad_sm = tmp_path / "bad_source_manifest.json"
    bad_sm.write_text("{not-json", encoding="utf-8")
    resolved = source_adapter.resolve_manifest_occurrence_ids(
        manifest,
        source_manifest_paths=(bad_sm, sm_path),
    )
    assert resolved == {("rev_one", str(source)): "occ_1"}

    link_sm = tmp_path / "link_source_manifest.json"
    link_sm.symlink_to(sm_path)
    with pytest.raises(ValueError, match="SOURCE_MANIFEST_SYMLINK_REFUSED"):
        source_adapter.resolve_manifest_occurrence_ids(manifest, source_manifest_paths=(link_sm,))

    # Tampered record_digest in source_manifest.json fails closed.
    sm_doc = json.loads(sm_path.read_text(encoding="utf-8"))
    sm_doc["records"][0]["record_digest"] = "0" * 64
    tampered_sm = tmp_path / "tampered_sm.json"
    tampered_sm.write_text(json.dumps(sm_doc), encoding="utf-8")
    with pytest.raises(ValueError, match=source_adapter.OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST):
        source_adapter.recover_occurrence_id_from_source_manifest(manifest.entries[0], tampered_sm)
