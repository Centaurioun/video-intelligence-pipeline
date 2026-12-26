"""Regression tests for staged-byte custody under same-account filesystem attacks."""
from __future__ import annotations

import errno
import fcntl
import hashlib
import mmap
import os
from pathlib import Path
import sys

import numpy as np
import pytest

import persistent_local_index._snapshot_custody as snapshot_custody
import persistent_local_index.indexer as persistent_indexer
from persistent_local_index.model_space import build_generation_spec
from persistent_local_index.storage import connect_db, open_or_create_generation
from tests.vip_fvs.fixtures.multi_source_indexing import entry as _entry, manifest as _manifest
from tests.vip_fvs.integration.test_multi_source_indexing import _api, _persistent_harness
from vip_fvs._snapshot_staging import read_source_bytes_and_observation
from vip_fvs.semantic_index import VerifiedSourceSnapshot

_BYTES_A = b"authorized-source-bytes-A-012345"
_BYTES_B_SAME_LEN = b"adversarial-bytes-B-replacement!"
_BYTES_B_DIFF_LEN = b"adversarial-bytes-B-different-length-payload"


def _expected_vector(payload: bytes) -> np.ndarray:
    frame_bytes = b"synthetic frame derived from:" + payload
    seed = hashlib.sha256(frame_bytes).digest()
    row = np.zeros(768, dtype=np.float32)
    row[0] = 1.0
    row[1] = seed[0] / 255.0
    row /= np.linalg.norm(row)
    return row


def _mutate_staged_in_place(snapshot_path: Path, replacement: bytes) -> None:
    os.chmod(snapshot_path, 0o600)
    with snapshot_path.open("r+b") as handle:
        handle.seek(0)
        handle.truncate(0)
        handle.write(replacement)
        handle.flush()
        os.fsync(handle.fileno())
    os.chmod(snapshot_path, 0o400)


def _replace_staged_pathname(snapshot_path: Path, replacement: bytes, mode: str) -> None:
    replacement_file = snapshot_path.parent / "evil_replacement.bin"
    replacement_file.write_bytes(replacement)
    if mode == "replace_symlink":
        os.chmod(snapshot_path, 0o600)
        snapshot_path.unlink()
        snapshot_path.symlink_to(replacement_file)
        return
    os.replace(replacement_file, snapshot_path)


def _snapshot_db_state(index_root: Path, space) -> dict[str, object]:
    generation = open_or_create_generation(index_root, build_generation_spec(space))
    conn = connect_db(generation)
    try:
        objects = conn.execute(
            "SELECT source_sha256, state, active, row_start, row_end FROM source_objects ORDER BY source_sha256"
        ).fetchall()
        locations = conn.execute(
            "SELECT path, source_sha256, last_observed_size, last_observed_mtime_ns FROM source_locations ORDER BY path"
        ).fetchall()
        samples = conn.execute(
            "SELECT row_id, source_sha256, active FROM samples ORDER BY row_id"
        ).fetchall()
    finally:
        conn.close()
    vectors = np.fromfile(generation.vectors, dtype=np.float32) if generation.vectors.exists() else np.array([], dtype=np.float32)
    thumbs = sorted(p.name for p in generation.thumbs.glob("*.jpg")) if generation.thumbs.exists() else []
    staging_items = list(generation.staging.iterdir()) if generation.staging.exists() else []
    return {
        "objects": [tuple(row) for row in objects],
        "locations": [tuple(row) for row in locations],
        "samples": [tuple(row) for row in samples],
        "vectors": vectors,
        "thumbs": thumbs,
        "staging_items": staging_items,
        "generation": generation,
    }


def _run_manifest(entries, index_root: Path, harness):
    engine, space, embed, _observed = harness
    return _api()(
        _manifest(entries),
        index_root=index_root,
        engine=engine,
        semantic_space=space,
        image_embedder=embed,
        authorize_source=lambda _entry: True,
    )


def _wrap_embed_recorder(harness):
    engine, space, embed, observed = harness
    embed_payloads: list[bytes] = []

    def recording_embed(paths):
        for path in paths:
            embed_payloads.append(Path(path).read_bytes())
        return embed(paths)

    return (engine, space, recording_embed, observed), embed_payloads


def _assert_empty_generation(state: dict[str, object]) -> None:
    assert state["objects"] == []
    assert state["locations"] == []
    assert state["samples"] == []
    assert state["vectors"].size == 0
    assert state["thumbs"] == []


def _attempt_sealed_write(custody_path: Path) -> bool:
    try:
        custody_path.write_bytes(_BYTES_B_SAME_LEN)
        return False
    except OSError:
        return True


def _apply_staged_attack(staged_path: Path, attack_point: str) -> None:
    if attack_point == "replace_before_probe":
        _replace_staged_pathname(staged_path, _BYTES_B_SAME_LEN, "replace_file")
        return
    _mutate_staged_in_place(staged_path, _BYTES_B_SAME_LEN)


def _install_post_seal_hooks(monkeypatch, attack_point: str, captured_staged: list[Path]) -> list[bool]:
    real_probe = persistent_indexer.probe_stream
    real_sample = persistent_indexer.sample_one_pass
    seal_write_blocked: list[bool] = []

    def hooked_probe(path: Path):
        if attack_point == "replace_before_probe":
            _apply_staged_attack(captured_staged[-1], attack_point)
            seal_write_blocked.append(_attempt_sealed_write(Path(path)))
        return real_probe(path)

    def hooked_sample(path: Path, interval: float, staging_dir: Path):
        if attack_point == "mutate_between_probe_and_sample":
            _apply_staged_attack(captured_staged[-1], attack_point)
            seal_write_blocked.append(_attempt_sealed_write(Path(path)))
        return real_sample(path, interval, staging_dir)

    monkeypatch.setattr(persistent_indexer, "probe_stream", hooked_probe)
    monkeypatch.setattr(persistent_indexer, "sample_one_pass", hooked_sample)
    return seal_write_blocked


def _inject_post_stage_failure(monkeypatch, harness, fail_stage: str):
    if fail_stage == "probe":
        monkeypatch.setattr(persistent_indexer, "probe_stream", lambda _p: (_ for _ in ()).throw(RuntimeError("probe-boom")))
        return harness
    if fail_stage == "sample":
        monkeypatch.setattr(persistent_indexer, "sample_one_pass", lambda *_a: (_ for _ in ()).throw(RuntimeError("sample-boom")))
        return harness
    return (harness[0], harness[1], lambda _p: (_ for _ in ()).throw(RuntimeError("embed-boom")), harness[3])


@pytest.mark.parametrize("case", [
    (_BYTES_B_SAME_LEN, "VERIFIED_SNAPSHOT_DIGEST_MISMATCH"),
    (_BYTES_B_DIFF_LEN, "VERIFIED_SNAPSHOT_SIZE_MISMATCH"),
])
def test_in_place_staged_file_mutation_before_consumption_fails_closed(
    tmp_path: Path, monkeypatch, case: tuple[bytes, str],
):
    replacement, expected_code = case
    source = tmp_path / "source_a.mp4"
    source.write_bytes(_BYTES_A)
    index_root = tmp_path / "index"
    harness, embed_payloads = _wrap_embed_recorder(_persistent_harness(monkeypatch, index_root=index_root))
    original_index_one = persistent_indexer.index_one_source
    seen_snapshots: list[Path] = []

    def mutate_before_consume(*args, **kwargs):
        snap = kwargs["verified_snapshot"]
        seen_snapshots.append(snap.snapshot_path)
        _mutate_staged_in_place(snap.snapshot_path, replacement)
        return original_index_one(*args, **kwargs)

    monkeypatch.setattr(persistent_indexer, "index_one_source", mutate_before_consume)
    result = _run_manifest((_entry(source, "rev-a", _BYTES_A),), index_root, harness)

    assert result.results[0].disposition == "FAILED"
    assert expected_code in (result.results[0].error or "")
    assert harness[3] == []
    assert embed_payloads == []
    assert len(seen_snapshots) == 1 and not seen_snapshots[0].exists()
    _assert_empty_generation(_snapshot_db_state(index_root, harness[1]))


def test_in_place_staged_mutation_before_reuse_fails_closed_preserving_committed_state(
    tmp_path: Path, monkeypatch,
):
    source1 = tmp_path / "source_a1.mp4"
    source2 = tmp_path / "source_a2.mp4"
    source1.write_bytes(_BYTES_A)
    source2.write_bytes(_BYTES_A)
    index_root = tmp_path / "index"
    harness = _persistent_harness(monkeypatch, index_root=index_root)

    first = _run_manifest((_entry(source1, "rev-a1", _BYTES_A),), index_root, harness)
    assert first.results[0].disposition == "INDEXED"
    before_state = _snapshot_db_state(index_root, harness[1])

    original_index_one = persistent_indexer.index_one_source

    def mutate_before_reuse(*args, **kwargs):
        _mutate_staged_in_place(kwargs["verified_snapshot"].snapshot_path, _BYTES_B_SAME_LEN)
        return original_index_one(*args, **kwargs)

    monkeypatch.setattr(persistent_indexer, "index_one_source", mutate_before_reuse)
    second = _run_manifest((_entry(source2, "rev-a2", _BYTES_A),), index_root, harness)

    assert second.results[0].disposition == "FAILED"
    assert "VERIFIED_SNAPSHOT_DIGEST_MISMATCH" in (second.results[0].error or "")
    after_state = _snapshot_db_state(index_root, harness[1])
    assert after_state["objects"] == before_state["objects"]
    assert after_state["locations"] == before_state["locations"]
    assert after_state["samples"] == before_state["samples"]
    assert np.array_equal(after_state["vectors"], before_state["vectors"])
    assert after_state["thumbs"] == before_state["thumbs"]


@pytest.mark.parametrize("case", [
    ("replace_file", "VERIFIED_SNAPSHOT_DIGEST_MISMATCH"),
    ("replace_symlink", "VERIFIED_SNAPSHOT_SYMLINK_REFUSED"),
])
def test_pathname_replacement_after_handoff_validation_before_custody_open_fails_closed(
    tmp_path: Path, monkeypatch, case: tuple[str, str],
):
    replace_mode, expected_code = case
    source = tmp_path / "source_a.mp4"
    source.write_bytes(_BYTES_A)
    index_root = tmp_path / "index"
    harness, embed_payloads = _wrap_embed_recorder(_persistent_harness(monkeypatch, index_root=index_root))
    original_validate = persistent_indexer.validate_verified_snapshot_for_inputs

    def replace_after_handoff_validation(input_path, verified_snapshot):
        original_validate(input_path, verified_snapshot)
        if verified_snapshot is not None:
            _replace_staged_pathname(verified_snapshot.snapshot_path, _BYTES_B_SAME_LEN, replace_mode)

    monkeypatch.setattr(persistent_indexer, "validate_verified_snapshot_for_inputs", replace_after_handoff_validation)
    result = _run_manifest((_entry(source, "rev-a", _BYTES_A),), index_root, harness)

    assert result.results[0].disposition == "FAILED"
    assert expected_code in (result.results[0].error or "")
    assert harness[3] == []
    assert embed_payloads == []
    _assert_empty_generation(_snapshot_db_state(index_root, harness[1]))


@pytest.mark.parametrize("attack_point", ["replace_before_probe", "mutate_between_probe_and_sample"])
def test_post_seal_pathname_replacement_and_inplace_mutation_cannot_alter_consumed_bytes(
    tmp_path: Path, monkeypatch, attack_point: str,
):
    source = tmp_path / "source_a.mp4"
    source.write_bytes(_BYTES_A)
    index_root = tmp_path / "index"
    harness, embed_payloads = _wrap_embed_recorder(_persistent_harness(monkeypatch, index_root=index_root))
    captured_staged: list[Path] = []
    original_index_one = persistent_indexer.index_one_source

    def capture_staged(*args, **kwargs):
        captured_staged.append(kwargs["verified_snapshot"].snapshot_path)
        return original_index_one(*args, **kwargs)

    monkeypatch.setattr(persistent_indexer, "index_one_source", capture_staged)
    seal_write_blocked = _install_post_seal_hooks(monkeypatch, attack_point, captured_staged)

    result = _run_manifest((_entry(source, "rev-a", _BYTES_A),), index_root, harness)

    assert result.results[0].disposition == "INDEXED"
    assert seal_write_blocked == [True]
    assert [kind for kind, _p, _b in harness[3]] == ["probe", "sample"]
    assert all(payload == _BYTES_A for _kind, _p, payload in harness[3])
    assert embed_payloads == [b"synthetic frame derived from:" + _BYTES_A]

    state = _snapshot_db_state(index_root, harness[1])
    sha_a = hashlib.sha256(_BYTES_A).hexdigest()
    assert state["objects"] == [(sha_a, "COMPLETE", 1, 0, 1)]
    assert len(state["locations"]) == 1 and state["locations"][0][1] == sha_a
    assert np.allclose(state["vectors"], _expected_vector(_BYTES_A))
    assert not np.allclose(state["vectors"], _expected_vector(_BYTES_B_SAME_LEN))
    assert (state["generation"].thumbs / "0.jpg").read_bytes() == b"synthetic frame derived from:" + _BYTES_A


def test_unchanged_source_indexes_and_authorized_reuse_and_skip_work(
    tmp_path: Path, monkeypatch,
):
    source1 = tmp_path / "clip_1.mp4"
    source2 = tmp_path / "clip_2.mp4"
    source1.write_bytes(_BYTES_A)
    source2.write_bytes(_BYTES_A)
    index_root = tmp_path / "index"
    harness = _persistent_harness(monkeypatch, index_root=index_root)

    r1 = _run_manifest((_entry(source1, "rev-1", _BYTES_A),), index_root, harness)
    r2 = _run_manifest((_entry(source1, "rev-1", _BYTES_A),), index_root, harness)
    r3 = _run_manifest((_entry(source2, "rev-2", _BYTES_A),), index_root, harness)

    assert r1.results[0].disposition == "INDEXED"
    assert r2.results[0].disposition == "SKIPPED_UNCHANGED"
    assert r3.results[0].disposition == "REUSED_DUPLICATE"
    state = _snapshot_db_state(index_root, harness[1])
    sha_a = hashlib.sha256(_BYTES_A).hexdigest()
    assert state["objects"] == [(sha_a, "COMPLETE", 1, 0, 1)]
    assert [row[0] for row in state["locations"]] == sorted([str(source1), str(source2)])
    assert np.allclose(state["vectors"], _expected_vector(_BYTES_A))


@pytest.mark.parametrize("fail_stage", ["probe", "sample", "embed"])
def test_failure_after_staging_produces_no_false_binding_and_preserves_prior_state(
    tmp_path: Path, monkeypatch, fail_stage: str,
):
    valid_x = tmp_path / "valid_x.mp4"
    bytes_x = b"previously-committed-valid-source-X"
    valid_x.write_bytes(bytes_x)
    failing_a = tmp_path / "failing_a.mp4"
    failing_a.write_bytes(_BYTES_A)
    index_root = tmp_path / "index"
    harness = _persistent_harness(monkeypatch, index_root=index_root)

    first = _run_manifest((_entry(valid_x, "rev-x", bytes_x),), index_root, harness)
    assert first.results[0].disposition == "INDEXED"
    before_state = _snapshot_db_state(index_root, harness[1])

    harness = _inject_post_stage_failure(monkeypatch, harness, fail_stage)

    second = _run_manifest((_entry(failing_a, "rev-a", _BYTES_A),), index_root, harness)
    assert second.results[0].disposition == "FAILED"
    after_state = _snapshot_db_state(index_root, harness[1])
    sha_x = hashlib.sha256(bytes_x).hexdigest()
    sha_a = hashlib.sha256(_BYTES_A).hexdigest()
    complete_objs = [row for row in after_state["objects"] if row[1] == "COMPLETE"]
    assert complete_objs == [(sha_x, "COMPLETE", 1, 0, 1)]
    assert all(row[0] != str(failing_a) for row in after_state["locations"])
    assert all(row[1] != sha_a for row in after_state["samples"])
    assert np.array_equal(after_state["vectors"], before_state["vectors"])
    assert after_state["thumbs"] == before_state["thumbs"]
    assert after_state["staging_items"] == []


def test_unlinked_fd_fallback_enforces_custody_and_blocks_tamper(
    tmp_path: Path, monkeypatch,
):
    monkeypatch.setattr(snapshot_custody, "_supports_sealed_memfd", lambda: False)
    monkeypatch.setattr(snapshot_custody.sys, "platform", "darwin")
    source = tmp_path / "fallback_a.mp4"
    source.write_bytes(_BYTES_A)
    index_root = tmp_path / "index"
    harness = _persistent_harness(monkeypatch, index_root=index_root)

    ok = _run_manifest((_entry(source, "rev-fb-ok", _BYTES_A),), index_root, harness)
    assert ok.results[0].disposition == "INDEXED"
    assert all(payload == _BYTES_A for _k, _p, payload in harness[3])

    source2 = tmp_path / "fallback_tamper.mp4"
    source2.write_bytes(_BYTES_A)
    original_index_one = persistent_indexer.index_one_source

    def tamper_before_open(*args, **kwargs):
        _mutate_staged_in_place(kwargs["verified_snapshot"].snapshot_path, _BYTES_B_SAME_LEN)
        return original_index_one(*args, **kwargs)

    monkeypatch.setattr(persistent_indexer, "index_one_source", tamper_before_open)
    bad = _run_manifest((_entry(source2, "rev-fb-bad", _BYTES_A),), index_root, harness)
    assert bad.results[0].disposition == "FAILED"
    assert "VERIFIED_SNAPSHOT_DIGEST_MISMATCH" in (bad.results[0].error or "")


def test_media_fd_subprocess_kwargs_and_synthetic_container_custody(tmp_path: Path):
    assert snapshot_custody.fd_subprocess_kwargs(tmp_path / "plain.mp4") == {}
    snap_file = tmp_path / "stage.snapshot"
    snap_file.write_bytes(_BYTES_A)
    source = tmp_path / "clip.mp4"
    snapshot = VerifiedSourceSnapshot(
        snapshot_path=snap_file,
        source_path=source,
        source_sha256=hashlib.sha256(_BYTES_A).hexdigest(),
        last_observed_size=len(_BYTES_A),
        last_observed_mtime_ns=1,
        last_observed_at="2026-01-01T00:00:00+00:00",
    )
    with snapshot_custody.open_verified_snapshot_custody(snapshot) as custody:
        assert custody is not None
        os.lseek(custody.fd, 5, os.SEEK_SET)
        kwargs = snapshot_custody.fd_subprocess_kwargs(custody.path)
        assert kwargs == {"pass_fds": (custody.fd,)}
        assert os.lseek(custody.fd, 0, os.SEEK_CUR) == 0

    data, size, mtime = read_source_bytes_and_observation(source, snapshot)
    assert (data, size, mtime) == (_BYTES_A, len(_BYTES_A), 1)

    _mutate_staged_in_place(snap_file, _BYTES_B_SAME_LEN)
    with pytest.raises(ValueError, match="VERIFIED_SNAPSHOT_DIGEST_MISMATCH"):
        read_source_bytes_and_observation(source, snapshot)

    _replace_staged_pathname(snap_file, _BYTES_A, "replace_symlink")
    with pytest.raises(ValueError, match="VERIFIED_SNAPSHOT_SYMLINK_REFUSED"):
        read_source_bytes_and_observation(source, snapshot)


def _assert_eperm(operation) -> None:
    with pytest.raises(OSError) as exc_info:
        operation()
    assert exc_info.value.errno == errno.EPERM


def _assert_retained_memfd_mutations_refused(rfd: int) -> None:
    _assert_eperm(lambda: os.pwrite(rfd, _BYTES_B_SAME_LEN, 0))
    _assert_eperm(lambda: os.ftruncate(rfd, 4))
    _assert_eperm(lambda: os.ftruncate(rfd, len(_BYTES_A) + 16))
    _assert_eperm(lambda: fcntl.fcntl(rfd, fcntl.F_ADD_SEALS, fcntl.F_SEAL_WRITE))


def _close_fds(fds: list[int]) -> None:
    for fd in fds:
        try:
            os.close(fd)
        except OSError:
            pass


def _assert_all_retained_refused(retained_fds: list[int]) -> None:
    for rfd in retained_fds:
        _assert_retained_memfd_mutations_refused(rfd)


def _hook_memfd_capture(monkeypatch, retained_fds: list[int]) -> None:
    real_create = snapshot_custody.os.memfd_create

    def capture_memfd(name: str, flags: int = 0) -> int:
        fd = real_create(name, flags)
        retained_fds.append(os.dup(fd))
        retained_fds.append(os.open(f"/proc/self/fd/{fd}", os.O_RDWR | os.O_CLOEXEC))
        return fd

    monkeypatch.setattr(snapshot_custody.os, "memfd_create", capture_memfd)


def _hook_probe_seal_attack(monkeypatch, retained_fds: list[int]) -> list[int]:
    real_probe = persistent_indexer.probe_stream
    observed_seals: list[int] = []

    def probe_attack(path: Path):
        observed_seals.append(fcntl.fcntl(int(Path(path).name), fcntl.F_GET_SEALS))
        _assert_all_retained_refused(retained_fds)
        return real_probe(path)

    monkeypatch.setattr(persistent_indexer, "probe_stream", probe_attack)
    return observed_seals


def _hook_sample_seal_attack(monkeypatch, retained_fds: list[int]) -> None:
    real_sample = persistent_indexer.sample_one_pass

    def sample_attack(path: Path, interval: float, staging_dir: Path):
        _assert_all_retained_refused(retained_fds)
        return real_sample(path, interval, staging_dir)

    monkeypatch.setattr(persistent_indexer, "sample_one_pass", sample_attack)


def _install_retained_memfd_hooks(monkeypatch, retained_fds: list[int]) -> list[int]:
    _hook_memfd_capture(monkeypatch, retained_fds)
    _hook_sample_seal_attack(monkeypatch, retained_fds)
    return _hook_probe_seal_attack(monkeypatch, retained_fds)


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="Linux memfd sealing qualification")
def test_linux_memfd_seals_block_retained_writable_descriptors(tmp_path: Path, monkeypatch):
    source = tmp_path / "linux_sealed_a.mp4"
    source.write_bytes(_BYTES_A)
    index_root = tmp_path / "index"
    harness, embed_payloads = _wrap_embed_recorder(_persistent_harness(monkeypatch, index_root=index_root))
    retained_fds: list[int] = []
    observed_seals = _install_retained_memfd_hooks(monkeypatch, retained_fds)
    required = fcntl.F_SEAL_SEAL | fcntl.F_SEAL_SHRINK | fcntl.F_SEAL_GROW | fcntl.F_SEAL_WRITE
    try:
        result = _run_manifest((_entry(source, "rev-linux-seal", _BYTES_A),), index_root, harness)
    finally:
        _close_fds(retained_fds)

    assert result.results[0].disposition == "INDEXED"
    assert len(retained_fds) == 2
    assert len(observed_seals) == 1 and (observed_seals[0] & required) == required
    assert [kind for kind, _p, _b in harness[3]] == ["probe", "sample"]
    assert all(payload == _BYTES_A for _k, _p, payload in harness[3])
    assert embed_payloads == [b"synthetic frame derived from:" + _BYTES_A]
    state = _snapshot_db_state(index_root, harness[1])
    sha_a = hashlib.sha256(_BYTES_A).hexdigest()
    assert state["objects"] == [(sha_a, "COMPLETE", 1, 0, 1)]
    assert np.allclose(state["vectors"], _expected_vector(_BYTES_A))


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="Linux memfd sealing qualification")
def test_linux_memfd_sealing_refuses_active_writable_shared_mapping_without_fallback(
    tmp_path: Path, monkeypatch,
):
    source = tmp_path / "linux_mmap_a.mp4"
    source.write_bytes(_BYTES_A)
    index_root = tmp_path / "index"
    harness, embed_payloads = _wrap_embed_recorder(_persistent_harness(monkeypatch, index_root=index_root))
    fallback_called: list[bool] = []
    active_maps: list[mmap.mmap] = []
    real_lock = snapshot_custody._lock_custody_fd

    def map_before_seal(dst_fd: int, use_memfd: bool):
        active_maps.append(mmap.mmap(dst_fd, len(_BYTES_A), mmap.MAP_SHARED, mmap.PROT_READ | mmap.PROT_WRITE))
        return real_lock(dst_fd, use_memfd)

    monkeypatch.setattr(snapshot_custody, "_lock_custody_fd", map_before_seal)
    monkeypatch.setattr(snapshot_custody, "_allocate_unlinked_fd", lambda: fallback_called.append(True))
    try:
        result = _run_manifest((_entry(source, "rev-linux-mmap", _BYTES_A),), index_root, harness)
    finally:
        for mapping in active_maps:
            mapping.close()

    assert result.results[0].disposition == "FAILED"
    assert "VERIFIED_SNAPSHOT_SEAL_FAILED" in (result.results[0].error or "")
    assert fallback_called == []
    assert harness[3] == []
    assert embed_payloads == []
    _assert_empty_generation(_snapshot_db_state(index_root, harness[1]))


def _inject_linux_seal_failure(monkeypatch, mode: str) -> None:
    if mode == "unavailable":
        monkeypatch.setattr(snapshot_custody, "_supports_sealed_memfd", lambda: False)
        return
    if mode == "add_seals_oserror":
        monkeypatch.setattr(
            snapshot_custody.fcntl, "fcntl", lambda *_a: (_ for _ in ()).throw(OSError(errno.EINVAL, "seal-err"))
        )
        return
    real_fcntl = snapshot_custody.fcntl.fcntl

    def partial_seals(fd, op, arg=0):
        if op == snapshot_custody._F_GET_SEALS:
            return fcntl.F_SEAL_WRITE
        return real_fcntl(fd, op, arg)

    monkeypatch.setattr(snapshot_custody.fcntl, "fcntl", partial_seals)


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="Linux memfd sealing qualification")
@pytest.mark.parametrize("case", [
    ("unavailable", "VERIFIED_SNAPSHOT_SEAL_UNAVAILABLE"),
    ("add_seals_oserror", "VERIFIED_SNAPSHOT_SEAL_FAILED"),
    ("incomplete_seals", "VERIFIED_SNAPSHOT_SEAL_BROKEN"),
])
def test_linux_seal_establishment_failure_never_falls_back(
    tmp_path: Path, monkeypatch, case: tuple[str, str],
):
    mode, expected_code = case
    source = tmp_path / f"linux_fail_{mode}.mp4"
    source.write_bytes(_BYTES_A)
    index_root = tmp_path / "index"
    harness, embed_payloads = _wrap_embed_recorder(_persistent_harness(monkeypatch, index_root=index_root))
    fallback_called: list[bool] = []
    monkeypatch.setattr(snapshot_custody, "_allocate_unlinked_fd", lambda: fallback_called.append(True))
    _inject_linux_seal_failure(monkeypatch, mode)

    result = _run_manifest((_entry(source, f"rev-{mode}", _BYTES_A),), index_root, harness)

    assert result.results[0].disposition == "FAILED"
    assert expected_code in (result.results[0].error or "")
    assert fallback_called == []
    assert harness[3] == []
    assert embed_payloads == []
    _assert_empty_generation(_snapshot_db_state(index_root, harness[1]))
