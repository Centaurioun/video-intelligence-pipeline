import io

import pytest
from PIL import Image

from vip_fvs.personal_production import ProductionConfig, prepare_png, parse_png, validate_window


def png(size=(512, 512), mode="RGB", fmt="PNG"):
    out = io.BytesIO()
    Image.new(mode, size).save(out, format=fmt)
    return out.getvalue()


def test_explicit_authority(tmp_path):
    for mode in ("PILOT", "", "GENERATED"):
        with pytest.raises(ValueError):
            ProductionConfig(mode, tmp_path)
    assert ProductionConfig("PERSONAL_LOCAL", tmp_path).model_root == tmp_path


def test_proportions_and_order():
    frames = [prepare_png(png(size)) for size in [(1024, 512), (17, 29), (512, 512), (33, 99)]]
    assert [parse_png(p).size for p in validate_window(frames)] == [
        (512, 256), (17, 29), (512, 512), (33, 99)]


def test_reject_invalid():
    for data in (png((513, 1)), png(mode="RGBA"), png(fmt="JPEG"), png()[:-12],
                 png() + b"trailing", b"x" * 1048577, b""):
        with pytest.raises(ValueError):
            parse_png(data)
    for batch in ([], [png()] * 5):
        with pytest.raises(ValueError):
            validate_window(batch)


def test_production_wire_keeps_legacy_limits():
    import base64
    import os
    import uuid
    from vip_fvs.personal_model_ipc import Request, ReleaseIdentity, Operation, encode_frame, FrameError

    out = io.BytesIO()
    Image.frombytes("RGB", (512, 512), os.urandom(512*512*3)).save(out, "PNG")
    frame = base64.b64encode(out.getvalue()).decode()
    def make(name, videos):
        return Request(str(uuid.uuid4()), "test", ReleaseIdentity(name, "revision", "a"*64),
                       Operation.EMBED_VIDEOS, 10**17, cancellation_capability="b"*64,
                       video_payloads=videos)
    with pytest.raises(ValueError):
        make("legacy", ((frame,),))
    name = "personal-rgb-v1-test"
    req = make(name, ((frame,)*4,))
    with pytest.raises(FrameError):
        encode_frame(req.to_wire())
    assert 1048576 < len(encode_frame(req.to_wire(), production=True)) <= 6*1048576
    for invalid in (((frame,), (frame,)), ((frame,)*5,), (("AAAA",),)):
        with pytest.raises(ValueError):
            make(name, invalid)


def test_reject_oversized_production_header_before_body():
    import socket
    import struct
    from vip_fvs.personal_model_ipc import FrameError, read_frame
    left, right = socket.socketpair()
    with left, right:
        left.sendall(struct.pack("!I", 6 * 1024 * 1024 - 3))
        with pytest.raises(FrameError, match="OVERSIZED"):
            read_frame(right, timeout=0.2, production=True)


def test_generated_decode_native_offset_and_staging(tmp_path, monkeypatch):
    import shutil
    import subprocess
    import hashlib
    from vip_fvs import personal_production as prod
    from vip_fvs.personal_library_inventory import InventoryRoot, scan_inventory
    from vip_fvs.eg2_runtime import ordered_video_window_fingerprint
    for tool in ("ffmpeg", "ffprobe"):
        monkeypatch.setenv("VIP_" + tool.upper(), shutil.which(tool))
    source = tmp_path / "source"
    source.mkdir()
    clip = source / "clip.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=128x96:rate=3:duration=5",
                    "-vf", "setpts=PTS+6", "-fps_mode", "passthrough", "-c:v", "mpeg4",
                    "-video_track_timescale", "9000", str(clip)], check=True)
    root = InventoryRoot.create(source, "lib_" + "b"*32)
    entry, = scan_inventory(root).entries
    stage = tmp_path / "stage"
    stage.mkdir(mode=0o700)
    window, = prod.decode_windows(root, entry, stage)
    assert (window.timebase_num, window.timebase_den) == (1, 9000)
    assert [f.pts for f in window.frames] == [18000, 36000, 54000]
    assert window.end_pts_exclusive == 63000
    from vip_fvs.personal_delivery import resolve_playback
    reply = resolve_playback(root, entry.occurrence_id, entry.source_revision_id,
                             dict(relative_path=entry.relative_path, stream_index=0, timebase_num=1, timebase_den=9000, start_pts=36000))
    assert reply["relative_pts"] == 18000 and reply["source_path"] == str(clip)
    with pytest.raises(ValueError):
        resolve_playback(root, entry.occurrence_id, "wrong", {})
    frame = window.frames[0]
    assert hashlib.sha256(frame.payload.read()).hexdigest() == frame.decoded_input_sha256
    frame.payload.path.write_bytes(b"bad")
    with pytest.raises(ValueError):
        frame.payload.read()
    with pytest.raises(InterruptedError):
        prod.decode_windows(root, entry, stage, cancelled=lambda: True)
    clip.write_bytes(b"changed generated fixture")
    with pytest.raises(ValueError, match="REVISION"):
        prod.decode_windows(root, entry, stage)


def test_staged_payload_rechecked_at_dispatch(tmp_path):
    import hashlib
    from vip_fvs import personal_library_indexing as indexing
    from vip_fvs.eg2_runtime import OrderedVideoFrame
    from vip_fvs.personal_production import StagedFrame
    path = tmp_path / "asset"
    data = png()
    digest = hashlib.sha256(data).hexdigest()
    path.write_bytes(data)
    frame = OrderedVideoFrame("frame", 1, digest, StagedFrame(path, digest))
    assert indexing.frame_bytes(frame) == data
    path.write_bytes(b"replaced")
    with pytest.raises(indexing.IndexingError, match="FRAME_DIGEST"):
        indexing.frame_bytes(frame)


def test_production_encoder_contract(monkeypatch, tmp_path):
    import base64
    import numpy as np
    from vip_fvs import personal_production as prod

    class Encoder:
        def encode_query(self, texts, **options):
            assert options["prompt_name"] == "Retrieval-query"
            return np.ones((len(texts), 768))

        def encode(self, inputs, **options):
            assert options["processing_kwargs"]["video"]["do_sample_frames"] is False
            assert inputs[0]["video"][0].size == (32, 31)
            return np.ones((1, 768))

    request = dict(protocol_version=1, operation="EMBED_TEXTS", texts=["fixture"])
    for op in (request, dict(protocol_version=1, operation="EMBED_VIDEOS", texts=[],
                            video_payloads=[[base64.b64encode(png((32, 31))).decode()]])):
        vectors = prod.infer(Encoder(), op)
        assert np.linalg.norm(vectors[0]) == pytest.approx(1)
    with pytest.raises(ValueError):
        prod.infer(Encoder(), dict(request, operation="OTHER"))
    monkeypatch.delenv("HF_HUB_OFFLINE", raising=False)
    with pytest.raises(ValueError, match="OFFLINE"):
        prod.open_encoder(ProductionConfig("PERSONAL_LOCAL", tmp_path))


def test_profile_duplicate_occurrences_and_revalidation(tmp_path, monkeypatch):
    import shutil
    for tool in ("ffmpeg", "ffprobe"):
        monkeypatch.setenv("VIP_" + tool.upper(), shutil.which(tool))
    import shutil
    import subprocess
    from dataclasses import replace
    from vip_fvs import personal_production as prod
    from vip_fvs.personal_library_inventory import InventoryRoot, scan_inventory
    from persistent_local_index.video_persistence import build_video_identity
    source = tmp_path / "source"
    source.mkdir()
    clip = source / "a.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=80x64:rate=3:duration=5",
                    "-c:v", "mpeg4", str(clip)], check=True)
    shutil.copyfile(clip, source / "b.mp4")
    root = InventoryRoot.create(source, "lib_" + "c"*32)
    stage = tmp_path / "stage"
    stage.mkdir(mode=0o700)
    spec, units = prod.prepare_library(root, scan_inventory(root), stage)
    identity = build_video_identity(spec)
    prod.validate_identity(identity)
    assert len(units) == 1 and len(units[0].occurrence_bindings) == 2
    assert identity.generation["qualification_mode"] == "PERSONAL_LOCAL"
    with pytest.raises(ValueError):
        prod.validate_identity(replace(identity, policy=dict(identity.policy, preprocessing_id="other")))
    # Temporary test double only. Never install or retain these vectors.
    from vip_fvs.personal_model_controller import PersonalModelController
    from vip_fvs.personal_library_indexing import live_index_execution, execute_video_index_job, finish_video_index_job
    from vip_fvs.personal_library_jobs import JobStore
    from vip_fvs.personal_library_publication import publish, completed_generation, search
    from vip_fvs.personal_model_client import PersonalModelExecutionClient
    from persistent_local_index.video_persistence import video_revision_paths, open_video_revision
    import tempfile
    from pathlib import Path

    class Stub:
        def request(self, request, *, timeout):
            return {"kind": "result", "result": {"vectors": [[1.] + [0.] * 767]}}

    jobs = JobStore(tmp_path / "jobs")
    inventory = scan_inventory(root)
    key = root.library_id
    index = tmp_path / "index"
    release = prod.production_release()
    paths = video_revision_paths(index, identity.video_generation_id, identity.video_revision_id)
    job = jobs.create_job(key, unit_ids=tuple(u.fingerprint for u in units))
    with tempfile.TemporaryDirectory(dir="/tmp") as td:
        socket = Path(td) / "owner"
        controller = PersonalModelController(socket, Stub(), release)
        try:
            with live_index_execution(jobs, job.job_id, socket, release) as live:
                with open_video_revision(paths, identity, create=True) as store:
                    execute_video_index_job(inventory_root=root, inventory=inventory, job_store=jobs,
                        job_id=job.job_id, execution_owner=live, video_store=store, units=units, client=live.client)
                finish_video_index_job(paths, identity, root, inventory, jobs, job.job_id, live)
            publish(index, root, inventory, jobs, job.job_id, identity, expected_current=None)
            client = PersonalModelExecutionClient(socket, release, client_id="query")
            try:
                result = search(index, key, jobs, client, "example", top_k=5)
                assert len({h["occurrence_id"] for h in result["hits"]}) == 2
            finally:
                client.close()
        finally:
            controller.close()
    assert completed_generation(index, key, jobs)[1].video_space_id == identity.video_space_id
    from vip_fvs.personal_library_publication import reuse_current
    pending = jobs.begin_preparation(key)
    assert reuse_current(index, root, inventory, jobs, pending)
    assert jobs.get(pending.job_id).state == "COMPLETE"
    assert jobs.checkpoint_refs(pending.job_id) == jobs.checkpoint_refs(job.job_id)
    pending = jobs.begin_preparation(key)
    (source / "new.mp4").write_bytes(b"changed")
    assert not reuse_current(index, root, scan_inventory(root), jobs, pending)
    assert jobs.get(pending.job_id).state == "PREPARING"
    jobs.close()


def test_prepare_transaction(tmp_path):
    from vip_fvs.personal_library_jobs import JobStore, JobError
    jobs = JobStore(tmp_path / "jobs")
    key = "lib_" + "c"*32
    pending = jobs.begin_preparation(key)
    assert pending.state == "PREPARING" and pending.execution_id
    assert not jobs.declared_unit_ids(pending.job_id)
    with pytest.raises(JobError):
        jobs.begin_preparation(key)
    jobs.transition(pending.job_id, "CANCELLED")
    with pytest.raises(JobError):
        jobs.finish_preparation(pending.job_id, pending.execution_id, ("a"*64,))
    active = jobs.begin_preparation(key)
    jobs.close()
    jobs = JobStore(tmp_path / "jobs")
    with pytest.raises(JobError):
        jobs.finish_preparation(active.job_id, "other", ("a"*64,))
    queued = jobs.finish_preparation(active.job_id, active.execution_id, ("a"*64, "b"*64))
    assert queued.state == "QUEUED" and queued.total_units == 2
    assert set(jobs.declared_unit_ids(active.job_id)) == {"a"*64, "b"*64}
    jobs.close()


def test_stage_limits_no_truncation(tmp_path):
    from vip_fvs import personal_production as prod
    assert prod.sample_budget(tmp_path) == 512
    with (tmp_path / "full").open("wb") as stream:
        stream.truncate(1024**3)
    with pytest.raises(ValueError, match="STAGING"):
        prod.sample_budget(tmp_path)
    with pytest.raises(ValueError, match="SAMPLE_LIMIT"):
        prod.check_sample_count(513, 512)
    with pytest.raises(ValueError, match="STAGING"):
        prod.check_sample_count(2, 1)
    with pytest.raises(ValueError, match="TIMING"):
        prod.stream_timing({"time_base": "1/30"})


def test_registered_folder_bound_across_restart(tmp_path):
    from vip_fvs import personal_delivery as delivery
    from vip_fvs.personal_library_registry import PersonalLibraryRegistry
    from vip_fvs.personal_library_jobs import JobStore
    root = tmp_path / "clips"
    root.mkdir()
    state = tmp_path / "private"
    state.mkdir(mode=0o700)
    registry = PersonalLibraryRegistry(tmp_path / "registry")
    jobs = JobStore(tmp_path / "jobs")
    def service():
        return delivery.DeliveryService(state, registry, jobs, None, allowed=root)
    s = service()
    with pytest.raises(ValueError):
        s.desktop("library_create", {"path": str(tmp_path)})
    key = s.desktop("library_create", {"path": str(root)})["library_id"]
    assert service().desktop("library_status", {"library_id": key})["availability"] == "AVAILABLE"
    root.rename(tmp_path / "moved")
    root.mkdir()
    assert service().desktop("library_status", {"library_id": key})["availability"] == "OFFLINE"
    with pytest.raises(ValueError):
        service().desktop("library_index", {"library_id": key})
    assert "library_playback" not in service().mcp_handlers([key])
    jobs.close()
    registry.close()


def test_owner_lease_prevents_idle_shutdown_during_attachment(tmp_path):
    from vip_fvs import personal_delivery as delivery
    with delivery.attached(tmp_path):
        with delivery.attached(tmp_path):
            assert not delivery.close_if_idle(tmp_path, lambda: pytest.fail("closed"))
        assert not delivery.close_if_idle(tmp_path, lambda: pytest.fail("closed"))
    calls = []
    assert delivery.close_if_idle(tmp_path, lambda: calls.append("close"))
    assert calls == ["close"]


def test_shared_start_serialized(tmp_path, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from contextlib import nullcontext
    import os
    from pathlib import Path
    import socket
    import stat
    import tempfile
    from threading import Barrier, Lock
    from vip_fvs import personal_delivery as delivery

    if len(str(tmp_path / "owner.sock").encode("utf-8")) <= 95:
        ctx = nullcontext(str(tmp_path))
    else:
        base = Path("/private/tmp") if Path("/private/tmp").is_dir() else Path(tempfile.gettempdir())
        ctx = tempfile.TemporaryDirectory(dir=str(base), prefix="vip-sock-")

    starts = []
    starts_lock = Lock()
    servers = []
    with ctx as sock_dir_str:
        state_dir = Path(sock_dir_str)
        os.chmod(state_dir, 0o700)
        info = state_dir.lstat()
        assert stat.S_ISDIR(info.st_mode) and not stat.S_ISLNK(info.st_mode)
        assert info.st_uid == os.getuid()

        def spawn():
            with starts_lock:
                starts.append(True)
                first = len(starts) == 1
            if first:
                srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                srv.bind(str(state_dir / "owner.sock"))
                srv.listen(4)
                servers.append(srv)

        real_blocking_exclusive = delivery.WriterLock.blocking_exclusive
        lock_entry = Barrier(2)
        synchronized_calls = 0
        calls_lock = Lock()

        def synchronize_startup_lock(cls, lock_path):
            nonlocal synchronized_calls
            with calls_lock:
                synchronize = (lock_path == state_dir / "startup.lock" and synchronized_calls < 2)
                if synchronize:
                    synchronized_calls += 1
            if synchronize:
                lock_entry.wait()
            return real_blocking_exclusive(lock_path)

        monkeypatch.setattr(
            delivery.WriterLock,
            "blocking_exclusive",
            classmethod(synchronize_startup_lock),
        )
        try:
            with ThreadPoolExecutor(2) as pool:
                futures = [
                    pool.submit(delivery.ensure_owner, state_dir, spawn, lambda: True)
                    for _ in range(2)
                ]
                results = [future.result() for future in futures]
            assert results == [None, None]
            assert len(starts) == 1
            with pytest.raises(RuntimeError, match="OWNER_UNAVAILABLE"):
                delivery.ensure_owner(state_dir, spawn, lambda: False)
            assert len(starts) == 1
        finally:
            for srv in servers:
                srv.close()


def test_launcher_routes_only_installed_personal_surface(tmp_path, monkeypatch):
    import importlib.util
    import sys
    from pathlib import Path
    from types import SimpleNamespace
    launch = Path(__file__).resolve().parents[3] / "scripts/vip_runtime/launch.py"
    monkeypatch.syspath_prepend(str(launch.parent))
    spec = importlib.util.spec_from_file_location("launcher_test", launch)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    import hashlib
    import json
    monkeypatch.setenv("VIP_WORKSPACE", str(tmp_path))
    monkeypatch.setenv("PYTORCH_ENABLE_MPS_FALLBACK", "1")
    tool = tmp_path / "tool"
    tool.write_bytes(b"original")
    paths = {"python": Path(sys.executable), "ffmpeg": tool, "ffprobe": tool,
             "manifest": launch.parent.parent.parent / "release-manifest.json"}
    pins = {k: hashlib.sha256(v.read_bytes()).hexdigest() for k, v in paths.items() if k != "manifest"}
    pins["manifest"] = "a"*64
    config_dir = tmp_path / "config"
    config_dir.mkdir(mode=0o700)
    config_dir.chmod(0o700)
    runtime_config = config_dir / "runtime.json"
    runtime_config.write_text(json.dumps({"delivery_pins": pins}))
    runtime_config.chmod(0o600)
    monkeypatch.setattr(module, "manifest_digest", lambda path: "a"*64, raising=False)
    monkeypatch.setattr(module, "resolve_release", lambda *a, **kw:
                        SimpleNamespace(python_executable=Path(sys.executable), ffmpeg_path=tool, ffprobe_path=tool, child_environment=dict(PYTORCH_ENABLE_MPS_FALLBACK="1")))
    calls = []
    monkeypatch.setattr(module.os, "execve", lambda *args: calls.append(args))
    module.main(["personal-desktop"])
    assert calls[0][1][-2:] == ["vip_fvs.personal_delivery", "desktop"]
    assert calls[0][2]["HF_HUB_OFFLINE"] == "1"
    assert "PYTORCH_ENABLE_MPS_FALLBACK" not in calls[0][2]
    assert calls[0][0] == "/usr/bin/sandbox-exec"
    assert "deny network-outbound" in calls[0][1][2]
    tool.write_bytes(b"changed")
    with pytest.raises(SystemExit):
        module.main(["personal-mcp"])
    with pytest.raises(SystemExit):
        module.main(["--generated-qualification", "personal-mcp", "--help"])
    assert len(calls) == 1


def test_launcher_requires_kernel_sandbox_check_and_rejects_spoofed_env(tmp_path, monkeypatch):
    import hashlib
    import importlib.util
    import json
    import sys
    from pathlib import Path
    from types import SimpleNamespace

    launch = Path(__file__).resolve().parents[3] / "scripts/vip_runtime/launch.py"
    monkeypatch.syspath_prepend(str(launch.parent))
    spec = importlib.util.spec_from_file_location("launcher_sandbox_test", launch)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    monkeypatch.setenv("VIP_WORKSPACE", str(tmp_path))
    monkeypatch.setenv("APP_SANDBOX_CONTAINER_ID", "org.centaurioun.vip.spoofed")
    tool = tmp_path / "tool"
    tool.write_bytes(b"original")
    paths = {"python": Path(sys.executable), "ffmpeg": tool, "ffprobe": tool}
    pins = {k: hashlib.sha256(v.read_bytes()).hexdigest() for k, v in paths.items()}
    pins["manifest"] = "a" * 64
    config_dir = tmp_path / "config"
    config_dir.mkdir(mode=0o700)
    config_dir.chmod(0o700)
    runtime_config = config_dir / "runtime.json"
    runtime_config.write_text(json.dumps({"delivery_pins": pins}))
    runtime_config.chmod(0o600)
    monkeypatch.setattr(module, "manifest_digest", lambda _path: "a" * 64, raising=False)
    monkeypatch.setattr(
        module,
        "resolve_release",
        lambda *a, **kw: SimpleNamespace(
            python_executable=Path(sys.executable),
            ffmpeg_path=tool,
            ffprobe_path=tool,
            child_environment={},
        ),
    )

    calls = []
    monkeypatch.setattr(module.os, "execve", lambda *args: calls.append(args))

    # 1. Even with APP_SANDBOX_CONTAINER_ID set, unsandboxed kernel (sandbox_check != 1) MUST use sandbox-exec.
    assert hasattr(module, "_is_kernel_sandboxed")
    monkeypatch.setattr(module.sys, "platform", "darwin")
    monkeypatch.setattr(
        module.ctypes,
        "CDLL",
        lambda _path: SimpleNamespace(sandbox_check=lambda _pid, _op, _flags: 0),
    )
    module.main(["personal-desktop"])
    assert calls[-1][0] == "/usr/bin/sandbox-exec"
    assert "deny network-outbound" in calls[-1][1][2]

    # 2. When kernel sandbox_check == 1, skip nested sandbox-exec and exec Python directly.
    monkeypatch.setattr(
        module.ctypes,
        "CDLL",
        lambda _path: SimpleNamespace(sandbox_check=lambda _pid, _op, _flags: 1),
    )
    module.main(["personal-desktop"])
    assert calls[-1][0] == str(Path(sys.executable))
    assert calls[-1][1] == [
        str(Path(sys.executable)),
        "-P",
        "-B",
        "-m",
        "vip_fvs.personal_delivery",
        "desktop",
    ]
    assert calls[-1][2]["HF_HUB_OFFLINE"] == "1"


def test_worker_uses_global_owner_lock(tmp_path, monkeypatch):
    from vip_fvs import personal_delivery as service, personal_model_guardian as guardian
    from vip_fvs.actual_pilot_search_transport import resolve_trusted_global_mps_lock_path
    observed = []
    def intercept(path, *args, **kwargs):
        observed.append(path)
        raise RuntimeError("probe")
    monkeypatch.setattr(guardian, "WorkerGuardian", intercept)
    with pytest.raises(RuntimeError, match="probe"):
        service.run_owner(tmp_path, ProductionConfig("PERSONAL_LOCAL", tmp_path))
    assert observed == [resolve_trusted_global_mps_lock_path()]


def test_mps_guard_and_memory_observation():
    from vip_fvs import personal_production as prod
    from types import SimpleNamespace
    fractions = []
    mps = SimpleNamespace(recommended_max_memory=lambda:12<<30, set_per_process_memory_fraction=fractions.append,
                          current_allocated_memory=lambda:1<<30, driver_allocated_memory=lambda:2<<30)
    prod.guard_mps(mps, initialize=True)
    assert fractions == [0.5]
    mps.current_allocated_memory = lambda: (6<<30)+1
    with pytest.raises(MemoryError):
        prod.guard_mps(mps)


def test_revision_reads_only_one_file_and_rejects_swaps(tmp_path, monkeypatch):
    import os
    from vip_fvs import personal_library_inventory as inv
    folder = tmp_path / "clips"
    folder.mkdir()
    clip = folder / "a.mp4"
    clip.write_bytes(b"first")
    (tmp_path / "z.mp4").write_bytes(b"other")
    root = inv.InventoryRoot.create(tmp_path, "lib_" + "a"*32)
    entry = inv.scan_inventory(root).entries[0]
    reads = []
    original = inv._stable_file_digest

    def track(fd, name, st):
        reads.append(name)
        return original(fd, name, st)

    monkeypatch.setattr(inv, "_stable_file_digest", track)
    assert inv.verify_source_revision(root, entry) == entry
    assert reads == ["a.mp4"]
    prior = clip.stat()
    clip.write_bytes(b"other")
    os.utime(clip, ns=(prior.st_atime_ns, prior.st_mtime_ns))
    with pytest.raises(inv.InventoryError):
        inv.verify_source_revision(root, entry)
    folder.rename(tmp_path / "moved")
    folder.symlink_to(tmp_path / "moved")
    with pytest.raises(inv.InventoryError):
        inv.verify_source_revision(root, entry)


def test_infer_and_worker_keep_alive_on_oversized_turkish_utf8_query(tmp_path, monkeypatch):
    import sys
    from types import SimpleNamespace
    import numpy as np
    from vip_fvs import personal_production as prod

    class Encoder:
        def encode_query(self, texts, **options):
            return np.ones((len(texts), 768), dtype=np.float32)

    class FakeConnection:
        def __init__(self, messages):
            self._messages = list(messages)
            self.sent = []

        def recv(self):
            return self._messages.pop(0)

        def send(self, payload):
            self.sent.append(payload)

    turkish_1200b = "ğ" * 600
    assert len(turkish_1200b.encode("utf-8")) == 1200

    with pytest.raises(ValueError, match="PERSONAL_MODEL_TEXT_TOO_LONG"):
        prod.infer(Encoder(), {"protocol_version": 1, "operation": "EMBED_TEXTS", "texts": [turkish_1200b]})

    fake_mps = SimpleNamespace(
        recommended_max_memory=lambda: 12 << 30,
        set_per_process_memory_fraction=lambda _f: None,
        current_allocated_memory=lambda: 1 << 30,
        driver_allocated_memory=lambda: 2 << 30,
        synchronize=lambda: None,
    )
    monkeypatch.setattr(prod, "open_encoder", lambda _config: Encoder())
    monkeypatch.setitem(sys.modules, "torch", SimpleNamespace(mps=fake_mps))

    conn = FakeConnection([
        {"protocol_version": 1, "seq": 7, "operation": "EMBED_TEXTS", "texts": [turkish_1200b]},
        {"protocol_version": 1, "seq": 8, "operation": "EMBED_TEXTS", "texts": ["ok"]},
        {"kind": "close"},
    ])
    prod.production_worker(conn, ProductionConfig("PERSONAL_LOCAL", tmp_path))
    assert conn.sent[0] == {"kind": "ready"}
    assert conn.sent[1] == {"kind": "error", "seq": 7, "code": "PERSONAL_MODEL_TEXT_TOO_LONG"}
    assert conn.sent[2]["kind"] == "result"
    assert len(conn.sent[2]["result"]["vectors"]) == 1


def test_descriptor_pinned_decode_faststart_tail_moov_and_fallback_cleanup(tmp_path, monkeypatch):
    import os
    import shutil
    import subprocess
    from vip_fvs import personal_production as prod
    from vip_fvs.personal_library_inventory import InventoryRoot, scan_inventory

    for tool in ("ffmpeg", "ffprobe"):
        monkeypatch.setenv("VIP_" + tool.upper(), shutil.which(tool))

    source = tmp_path / "source"
    source.mkdir()
    faststart = source / "faststart.mp4"
    tail_moov = source / "tail_moov.mp4"
    subprocess.run([
        "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=64x48:rate=3:duration=3",
        "-c:v", "mpeg4", "-movflags", "+faststart", str(faststart),
    ], check=True)
    subprocess.run([
        "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=64x48:rate=3:duration=3",
        "-c:v", "mpeg4", str(tail_moov),
    ], check=True)

    # Hardlink to confirm user source media does not require st_nlink == 1.
    os.link(faststart, tmp_path / "hardlink.mp4")

    root = InventoryRoot.create(source, "lib_" + "d" * 32)
    entries = {entry.relative_path: entry for entry in scan_inventory(root).entries}
    stage = tmp_path / "stage"
    stage.mkdir(mode=0o700)

    for name in ("faststart.mp4", "tail_moov.mp4"):
        windows = prod.decode_windows(root, entries[name], stage)
        assert len(windows) == 1
        assert len(windows[0].frames) >= 1
        assert not [p for p in stage.iterdir() if p.is_dir()]

    real_run = subprocess.run
    failed_once = {"done": False}

    def fail_dev_fd_once(cmd, *args, **kwargs):
        if not failed_once["done"] and any(str(part).startswith("/dev/fd/") for part in cmd):
            failed_once["done"] = True
            raise subprocess.CalledProcessError(1, cmd, stderr=b"simulated seek failure")
        return real_run(cmd, *args, **kwargs)

    monkeypatch.setattr(subprocess, "run", fail_dev_fd_once)
    windows = prod.decode_windows(root, entries["tail_moov.mp4"], stage)
    assert failed_once["done"] is True
    assert len(windows) == 1
    assert not [p for p in stage.iterdir() if p.is_dir()]


def test_stream_timing_rejects_bool_float_and_non_integer_values():
    from fractions import Fraction
    from vip_fvs import personal_production as prod

    assert prod.stream_timing({"time_base": "1/9000", "start_pts": 18000, "duration_ts": 45000}) == (
        Fraction(1, 9000), 18000, 63000,
    )
    assert prod.stream_timing({"time_base": "1/9000", "start_pts": "18000", "duration_ts": "45000"}) == (
        Fraction(1, 9000), 18000, 63000,
    )

    invalid_streams = [
        {"time_base": "1/30", "start_pts": True, "duration_ts": 100},
        {"time_base": "1/30", "start_pts": False, "duration_ts": 100},
        {"time_base": "1/30", "start_pts": 0, "duration_ts": True},
        {"time_base": "1/30", "start_pts": 0, "duration_ts": False},
        {"time_base": "1/30", "start_pts": 0, "duration_ts": 81920.5},
        {"time_base": "1/30", "start_pts": 1.5, "duration_ts": 100},
        {"time_base": "1/30", "start_pts": 0.0, "duration_ts": 100},
        {"time_base": "1/30", "start_pts": 0, "duration_ts": "1.5"},
        {"time_base": "1/30", "start_pts": "True", "duration_ts": 100},
        {"time_base": "1/30", "start_pts": 0, "duration_ts": "1_000"},
        {"time_base": "1/30", "start_pts": "", "duration_ts": 100},
        {"time_base": 0.5, "start_pts": 0, "duration_ts": 100},
        {"time_base": True, "start_pts": 0, "duration_ts": 100},
        {"time_base": "0.5", "start_pts": 0, "duration_ts": 100},
        {"time_base": "0/30", "start_pts": 0, "duration_ts": 100},
        {"time_base": "1/0", "start_pts": 0, "duration_ts": 100},
        {"time_base": "-1/30", "start_pts": 0, "duration_ts": 100},
    ]
    for bad in invalid_streams:
        with pytest.raises(ValueError, match="^UNSUPPORTED_STREAM_TIMING$"):
            prod.stream_timing(bad)


def test_b11_synthetic_runtime_manifest_attribution_and_fail_closed_controls(tmp_path):
    """B11: Verify synthetic runtime manifest attribution (interpreter, profile, warning/policy, issuer, egress, scratch)."""
    import hashlib
    import json
    from pathlib import Path
    from vip_fvs.eg2_candidate_identity import (
        B12SyntheticQualificationPrecallBinding,
        B12_SYNTHETIC_QUALIFICATION_BINDING_SCHEMA,
        _B12_SYNTHETIC_QUALIFICATION_WORKLOAD_ID,
    )
    from vip_fvs.eg2_model_loader import _build_direct_modality_eg2_profiles
    from vip_fvs.local_semantic import DirectModalityEG2Identity

    manifest_path = Path(__file__).resolve().parents[3] / "config" / "runtime" / "eg2-mps-py313-darwin-arm64-v2.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["authorization"]["model_load_or_inference"] is False
    assert manifest["runtime"]["python_version"] == "3.13.18"
    assert manifest["runtime"]["architecture"] == "arm64"
    assert manifest["runtime"]["backend"] == "mps"
    assert manifest["runtime"]["id"].endswith(manifest["runtime"]["lock_sha256"])
    assert manifest["model"]["id"] == "google/embeddinggemma-2"
    assert len(manifest["model"]["canonical_inventory_sha256"]) == 64

    identity = DirectModalityEG2Identity(
        representation_id="vip07-real-eg2-point-direct-modality-v2",
        representation_version=2,
        model_revision=manifest["model"]["revision"],
        model_inventory_sha256=manifest["model"]["canonical_inventory_sha256"],
        weights_sha256="197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79",
        processor_identity="EG2Processor",
        processor_digest="168f6a08522f3ce5dea596d94d003af2fd691742d4f41fe1f9d8cce76bfbf69c",
        tokenizer_inventory_sha256="2" * 64,
        effective_modality_config_sha256="6" * 64,
        runtime_lock_sha256=manifest["runtime"]["lock_sha256"],
        runtime_identity=manifest["runtime"]["id"],
        package_set_sha256="84e2c0f6bc42133e2b567925e989ba1771f17541f4636871a2a89fb9b220885b",
        lexical_interpreter_sha256="747ca8797fea0949368e9e39d0f75b1eeadbae6c24edadda792ae22299e47a01",
        encoder_contract_id="eg2-direct-v2",
        encoder_implementation_sha256="3" * 64,
        prompt_name="Retrieval-query",
        prompt_task="search result",
        prompt_text="task: search result | query: ",
        route_contract_id="route-v2",
        preprocessing_policy_id="preprocess-v2",
        capability_kind="POINT",
    )
    point_profile, video_profile = _build_direct_modality_eg2_profiles(identity)
    assert point_profile.representation_kind == "POINT"
    assert video_profile.representation_kind == "VIDEO_WINDOW"

    marker = tmp_path / "b11-attempt.marker"
    base_kwargs = dict(
        schema_id=B12_SYNTHETIC_QUALIFICATION_BINDING_SCHEMA,
        release_id="b11-synthetic-release-v1",
        attempt_id="b11-attempt-001",
        authority_binding_sha256="a" * 64,
        harness_sha256="b" * 64,
        model_revision=identity.model_revision,
        weights_sha256=identity.weights_sha256,
        processor_digest=identity.processor_digest,
        model_inventory_sha256=identity.model_inventory_sha256,
        representation_version="direct-modality-v2",
        point_profile_fingerprint=point_profile.profile_fingerprint,
        video_profile_fingerprint=video_profile.profile_fingerprint,
        workload_id=_B12_SYNTHETIC_QUALIFICATION_WORKLOAD_ID,
        real_media=False,
        persistent_index=False,
        network_egress=False,
        containment_profile_sha256="c" * 64,
        max_rss_bytes=6 * 1024**3,
        max_mps_bytes=8 * 1024**3,
        max_scratch_bytes=64 * 1024**2,
        deadline_seconds=60,
        attempt_marker_path=str(marker),
    )
    binding = B12SyntheticQualificationPrecallBinding(**base_kwargs)
    record = binding.canonical_record()
    assert record["network_egress"] is False
    assert record["max_scratch_bytes"] == 64 * 1024**2
    assert record["deadline_seconds"] == 60
    assert len(binding.sha256) == 64

    # Egress, scratch, and warning/representation policy tampering must fail closed.
    with pytest.raises(ValueError, match="NETWORK_EGRESS_FORBIDDEN"):
        B12SyntheticQualificationPrecallBinding(**{**base_kwargs, "network_egress": True})
    with pytest.raises(ValueError, match="MAX_SCRATCH_BYTES"):
        B12SyntheticQualificationPrecallBinding(**{**base_kwargs, "max_scratch_bytes": 0})
    with pytest.raises(ValueError, match="REPRESENTATION_VERSION"):
        B12SyntheticQualificationPrecallBinding(**{**base_kwargs, "representation_version": "legacy-v1"})
