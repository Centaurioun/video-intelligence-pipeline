"""Unit tests for RC03 single-pass PNG decode, multi-window IPC, and MPS fallback."""
from __future__ import annotations

import base64
import sys
from types import SimpleNamespace
import uuid
import zlib

import numpy as np
from PIL import Image
import pytest

from vip_fvs import personal_production as prod
from vip_fvs.personal_library_inventory import InventoryRoot, scan_inventory
from vip_fvs.personal_library_jobs import JobStore
from vip_fvs.personal_model_client import PersonalModelExecutionError
from vip_fvs.personal_model_ipc import Operation, Request
from vip_fvs.personal_production import (
    ProductionConfig,
    parse_png,
    prepare_library,
    production_release,
)

from _rc03_test_helpers import (
    JobEnv,
    JobRunOptions,
    ProductionStubGuardian,
    make_png,
    make_synthetic_decoder,
    run_production_job,
)


def _install_png_spies(monkeypatch) -> dict[str, int]:
    counts = {"decomp": 0, "pil_open": 0}
    real_decomp = zlib.decompressobj
    real_open = Image.open

    def spy_decomp(*args, **kwargs):
        counts["decomp"] += 1
        return real_decomp(*args, **kwargs)

    def spy_open(*args, **kwargs):
        counts["pil_open"] += 1
        return real_open(*args, **kwargs)

    monkeypatch.setattr(zlib, "decompressobj", spy_decomp)
    monkeypatch.setattr(Image, "open", spy_open)
    return counts


def test_single_pass_parse_png_and_client_ipc_validation(monkeypatch):
    raw_png = make_png((48, 32), color=(12, 34, 56))
    b64_png = base64.b64encode(raw_png).decode("ascii")
    counts = _install_png_spies(monkeypatch)

    img = parse_png(raw_png)
    try:
        assert img.size == (48, 32)
        assert img.mode == "RGB"
    finally:
        img.close()
    assert counts["decomp"] == 0
    assert counts["pil_open"] == 1

    counts["pil_open"] = 0
    rel = production_release()
    req = Request(
        request_id=str(uuid.uuid4()),
        client_id="idx",
        release=rel,
        operation=Operation.EMBED_VIDEOS,
        deadline_monotonic_ns=10**17,
        cancellation_capability="c" * 64,
        video_payloads=((b64_png,), (b64_png,), (b64_png,), (b64_png,)),
        verified_staged_frames=True,
    )
    assert len(req.video_payloads) == 4
    assert counts["pil_open"] == 0

    req_wire = Request.from_wire(req.to_wire())
    assert len(req_wire.video_payloads) == 4
    assert counts["pil_open"] == 0

    bad_crc = bytearray(raw_png)
    bad_crc[30] ^= 0xFF
    bad_b64 = base64.b64encode(bytes(bad_crc)).decode("ascii")
    with pytest.raises(ValueError, match="INVALID_CHUNK"):
        Request(
            request_id=str(uuid.uuid4()),
            client_id="idx",
            release=rel,
            operation=Operation.EMBED_VIDEOS,
            deadline_monotonic_ns=10**17,
            cancellation_capability="c" * 64,
            video_payloads=((bad_b64,),),
        )


class _MultiEncoder:
    def encode(self, inputs, **options):
        assert options["processing_kwargs"]["video"]["do_sample_frames"] is False
        return np.ones((len(inputs), 768), dtype=np.float32)


class _FakeConn:
    def __init__(self, msgs):
        self._msgs = list(msgs)
        self.sent = []

    def recv(self):
        return self._msgs.pop(0)

    def send(self, payload):
        self.sent.append(payload)


def test_worker_infer_multi_window_and_mps_budget_exceeded_recovery(tmp_path, monkeypatch):
    b64_png = base64.b64encode(make_png((32, 32), color=(5, 10, 15))).decode("ascii")
    vectors = prod.infer(
        _MultiEncoder(),
        {"protocol_version": 1, "operation": "EMBED_VIDEOS", "texts": [],
         "video_payloads": [[b64_png], [b64_png, b64_png], [b64_png]]},
    )
    assert len(vectors) == 3
    assert all(np.linalg.norm(v) == pytest.approx(1.0) for v in vectors)

    with pytest.raises(ValueError, match="INVALID_VIDEO"):
        prod.infer(
            _MultiEncoder(),
            {"protocol_version": 1, "operation": "EMBED_VIDEOS", "texts": [],
             "video_payloads": [[b64_png]] * 5},
        )

    cache_calls = {"count": 0}
    alloc_seq = iter([1 << 30, (6 << 30) + 1, 1 << 30])
    fake_mps = SimpleNamespace(
        recommended_max_memory=lambda: 12 << 30,
        set_per_process_memory_fraction=lambda _f: None,
        current_allocated_memory=lambda: next(alloc_seq),
        driver_allocated_memory=lambda: 2 << 30,
        synchronize=lambda: None,
        empty_cache=lambda: cache_calls.__setitem__("count", cache_calls["count"] + 1),
    )
    monkeypatch.setattr(prod, "open_encoder", lambda _cfg: _MultiEncoder())
    monkeypatch.setitem(sys.modules, "torch", SimpleNamespace(mps=fake_mps))

    conn = _FakeConn([
        {"protocol_version": 1, "seq": 1, "operation": "EMBED_VIDEOS", "texts": [],
         "video_payloads": [[b64_png], [b64_png]]},
        {"protocol_version": 1, "seq": 2, "operation": "EMBED_VIDEOS", "texts": [],
         "video_payloads": [[b64_png]]},
        {"kind": "close"},
    ])
    prod.production_worker(conn, ProductionConfig("PERSONAL_LOCAL", tmp_path))
    assert conn.sent[0] == {"kind": "ready"}
    assert conn.sent[1] == {"kind": "error", "seq": 1, "code": "MPS_BUDGET_EXCEEDED"}
    assert conn.sent[2]["kind"] == "result"
    assert len(conn.sent[2]["result"]["vectors"]) == 1
    assert cache_calls["count"] == 1


def test_execute_video_index_job_mps_fallback_and_batch_size_1_failure(tmp_path, monkeypatch):
    source = tmp_path / "source"
    source.mkdir()
    for i in range(4):
        (source / f"clip_{i}.mp4").write_bytes(f"mps-clip-{i}".encode())
    root = InventoryRoot.create(source, "lib_" + "7" * 32)
    inventory = scan_inventory(root)
    stage1, stage2 = tmp_path / "stage1", tmp_path / "stage2"
    stage1.mkdir(mode=0o700)
    stage2.mkdir(mode=0o700)
    monkeypatch.setattr(prod, "decode_windows", make_synthetic_decoder())

    spec, units = prepare_library(root, inventory, stage1)
    jobs = JobStore(tmp_path / "jobs_ok.sqlite3")
    guardian = ProductionStubGuardian(fail_first_multi_with_mps=True)
    metrics: dict[str, int] = {}
    try:
        run_production_job(
            JobEnv(tmp_path / "index_ok", root, inventory, jobs), (spec, units), guardian,
            JobRunOptions(batch_size=4, metrics=metrics),
        )
        assert guardian.batch_sizes == [4, 1, 1, 1, 1]
        assert metrics["mps_retries"] == 1
        assert metrics["fresh_windows"] == 4
        assert metrics["failed_windows"] == 0
    finally:
        jobs.close()

    spec2, units2 = prepare_library(root, inventory, stage2)
    jobs2 = JobStore(tmp_path / "jobs_fail.sqlite3")
    metrics_fail: dict[str, int] = {}
    try:
        with pytest.raises(PersonalModelExecutionError, match="MPS_BUDGET_EXCEEDED"):
            run_production_job(
                JobEnv(tmp_path / "index_fail", root, inventory, jobs2), (spec2, units2),
                ProductionStubGuardian(always_mps_fail=True),
                JobRunOptions(batch_size=4, metrics=metrics_fail),
            )
        latest = jobs2.latest(root.library_id)
        assert latest.state == "FAILED"
        assert latest.error_code == "MPS_BUDGET_EXCEEDED"
        assert metrics_fail["mps_retries"] == 1
        assert metrics_fail["failed_windows"] == 1
    finally:
        jobs2.close()
