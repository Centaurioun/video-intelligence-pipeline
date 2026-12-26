"""Shared helpers for RC03 streaming, checkpoint, and IPC unit tests."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import io
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from PIL import Image

from persistent_local_index.video_persistence import (
    build_video_identity,
    open_video_revision,
    video_revision_paths,
)
from vip_fvs import personal_production as prod
from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow
from vip_fvs.personal_library_indexing import (
    MAX_INDEX_WINDOWS_PER_BATCH,
    execute_video_index_job,
    finish_video_index_job,
    live_index_execution,
)
from vip_fvs.personal_library_inventory import InventoryRoot
from vip_fvs.personal_library_jobs import JobStore
from vip_fvs.personal_library_publication import publish
from vip_fvs.personal_model_controller import PersonalModelController
from vip_fvs.personal_production import StagedFrame, production_release


def make_png(size=(64, 48), color=(10, 20, 30), *, random_pixels: bool = False) -> bytes:
    if random_pixels:
        img = Image.frombytes("RGB", size, os.urandom(size[0] * size[1] * 3))
    else:
        img = Image.new("RGB", size, color)
    out = io.BytesIO()
    img.save(out, format="PNG", compress_level=6)
    return out.getvalue()


def make_mp4(dest: Path, *, duration: int = 3, color: str = "blue") -> None:
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-f", "lavfi",
            "-i", f"color=c={color}:s=64x48:r=3:d={duration}",
            "-c:v", "mpeg4", str(dest),
        ],
        check=True,
    )


def bind_ffmpeg(monkeypatch) -> None:
    for tool in ("ffmpeg", "ffprobe"):
        monkeypatch.setenv("VIP_" + tool.upper(), shutil.which(tool))


class ProductionStubGuardian:
    lifecycle = "READY"

    def __init__(self, *, fail_first_multi_with_mps: bool = False, always_mps_fail: bool = False):
        self.fail_first_multi_with_mps = fail_first_multi_with_mps
        self.always_mps_fail = always_mps_fail
        self.batch_sizes: list[int] = []
        self._mps_tripped = False

    def _should_fail_mps(self, count: int) -> bool:
        if self.always_mps_fail:
            return True
        if self.fail_first_multi_with_mps and count > 1:
            return not self._mps_tripped
        return False

    def request(self, request, *, timeout):
        from vip_fvs.personal_model_guardian import GuardianError

        if request.get("operation") != "EMBED_VIDEOS":
            return {"kind": "result", "result": {"vectors": [[1.0] + [0.0] * 767]}}
        count = len(request["video_payloads"])
        self.batch_sizes.append(count)
        if self._should_fail_mps(count):
            self._mps_tripped = True
            raise GuardianError("MPS_BUDGET_EXCEEDED")
        return {"kind": "result", "result": {"vectors": [[1.0] + [0.0] * 767 for _ in range(count)]}}


@dataclass(frozen=True)
class JobEnv:
    index: Path
    root: InventoryRoot
    inventory: object
    jobs: JobStore


@dataclass(frozen=True)
class JobRunOptions:
    prior: str | None = None
    batch_size: int = MAX_INDEX_WINDOWS_PER_BATCH
    metrics: dict[str, int] | None = None


def _execute_in_live_session(env: JobEnv, session: tuple[str, Path],
                             paths_identity_units: tuple, opts: JobRunOptions) -> None:
    job_id, sock = session
    paths, identity, units = paths_identity_units
    with live_index_execution(env.jobs, job_id, sock, production_release()) as live:
        with open_video_revision(paths, identity, create=True) as store:
            execute_video_index_job(
                inventory_root=env.root, inventory=env.inventory, job_store=env.jobs,
                job_id=job_id, execution_owner=live, video_store=store,
                units=units, client=live.client, batch_size=opts.batch_size,
                prior_generation=opts.prior, metrics=opts.metrics,
            )
        finish_video_index_job(paths, identity, env.root, env.inventory, env.jobs, job_id, live)


def run_production_job(env: JobEnv, spec_units: tuple, guardian,
                       options: JobRunOptions | None = None):
    opts = options or JobRunOptions()
    spec, units = spec_units
    identity = build_video_identity(spec)
    paths = video_revision_paths(env.index, identity.video_generation_id, identity.video_revision_id)
    job = env.jobs.create_job(env.root.library_id, unit_ids=tuple(u.fingerprint for u in units))
    with tempfile.TemporaryDirectory(dir="/tmp") as td:
        sock = Path(td) / "owner"
        controller = PersonalModelController(sock, guardian, production_release())
        try:
            _execute_in_live_session(env, (job.job_id, sock), (paths, identity, units), opts)
            manifest = publish(
                env.index, env.root, env.inventory, env.jobs, job.job_id, identity,
                expected_current=opts.prior,
            )
            return manifest, identity, job.job_id
        finally:
            controller.close()


def make_synthetic_decoder(green: int = 20, blue: int = 30):
    def fake_decode(_root, entry, target_stage: Path, cancelled=lambda: False):
        raw = make_png((32, 32), color=(int(entry.sha256[:2], 16), green, blue))
        digest = hashlib.sha256(raw).hexdigest()
        fp = target_stage / digest
        if not fp.exists():
            fp.write_bytes(raw)
        frame = OrderedVideoFrame("0-0", 0, digest, StagedFrame(fp, digest))
        return (
            OrderedVideoWindow(
                entry.sha256, 0, 0, 2000, 1, 1000,
                prod.CONSTRUCTION, prod.SAMPLING, 1, (frame,),
            ),
        )

    return fake_decode
