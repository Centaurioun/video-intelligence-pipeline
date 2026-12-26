"""CP05-I isolated test entry point. No operational fallback or real decoding."""
import asyncio
from contextlib import contextmanager
from dataclasses import replace
import hashlib
import os
from pathlib import Path
import sys
import subprocess
from threading import Thread
import time
import uuid

if sys.flags.isolated:
    from runpy import run_path
    bootstrap = Path(__file__).with_name("generated_runtime_binding.py")
    if bootstrap.is_file():
        run_path(str(bootstrap))["bind"](Path(__file__).resolve())
    else:
        raise RuntimeError("Generated runtime binding required")

from persistent_local_index.video_persistence import build_video_identity, open_video_revision, video_revision_paths
from vip_fvs.personal_library_indexing import (
    VideoWindowUnit, IndexingCancelled, live_index_execution, execute_video_index_job, finish_video_index_job,
)
from vip_fvs.personal_library_inventory import InventoryRoot, scan_inventory
from vip_fvs.personal_library_jobs import JobStore, ExecutionObservation
from vip_fvs.personal_library_management import LibraryManagement
from vip_fvs.personal_library_publication import publish, reopen
from vip_fvs.personal_library_registry import PersonalLibraryRegistry
from vip_fvs.personal_library_reuse import ArtifactKind, build_artifact_plan
from vip_fvs.personal_model_client import PersonalModelExecutionClient
from vip_fvs.personal_model_controller import PersonalModelController
from vip_fvs.personal_model_guardian import WorkerGuardian

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "unit"))
from personal_library_examples import RELEASE, _generated_video_spec

FILES = {"One.mp4": b"generated video one", "Two.mov": b"generated video two", "Note.txt": b"excluded"}


def prepare(parent):
    root = parent.resolve() / ("vip-generated-" + uuid.uuid4().hex[:8])
    root.mkdir(mode=0o700)
    for name in ("Clips", "Other"):
        folder = root / name
        folder.mkdir()
        for fname, data in FILES.items():
            (folder / fname).write_bytes(data)
    (root / "index").mkdir()
    return root


def validate(root):
    if (root.resolve() != root or not root.name.startswith("vip-generated-")
            or not root.is_relative_to(Path("/private/tmp")) or root.stat().st_uid != os.getuid()
            or root.stat().st_mode & 0o077):
        raise ValueError("GENERATED_ROOT_REQUIRED")
    for path in root.iterdir():
        if path.is_symlink():
            raise ValueError("FIXTURE_LINK")
    for name in ("Clips", "Other"):
        folder = root / name
        if {p.name for p in folder.iterdir()} != set(FILES):
            raise ValueError("FIXTURE_CHANGED")
        for fname, data in FILES.items():
            path = folder / fname
            if (path.is_symlink() or not path.is_file() or path.stat().st_nlink != 1
                    or path.stat().st_size > 128 or path.read_bytes() not in (data, data + b" changed")):
                raise ValueError("FIXTURE_CHANGED")


class GeneratedEncoder:
    def __init__(self, root):
        self.root = root
        with (root / "workers").open("a") as stream:
            print(os.getpid(), file=stream)

    def trace(self, event, request):
        with (self.root / "trace").open("a") as stream:
            print(event, request["client_id"], request["operation"], time.monotonic_ns(), file=stream)


def worker(connection, root):
    encoder = GeneratedEncoder(root)
    connection.send({"kind": "ready"})
    while True:
        request = connection.recv()
        if request.get("kind") == "close":
            return
        encoder.trace("begin", request)
        if (root / "cold").exists():
            time.sleep(.1)
        if request["operation"] == "EMBED_VIDEOS":
            with (root / "video-calls").open("a") as stream:
                print("embed", file=stream)
            time.sleep(4 if (root / "gui").exists() else .25)
        encoder.trace("end", request)
        connection.send({"kind": "result", "result": {"vectors": [[0.6, 0.8]]}})


@contextmanager
def fixture_owner(root):
    validate(root)
    guardian = WorkerGuardian(root / "lock", worker, (root,))
    try:
        controller = PersonalModelController(root / "owner.sock", guardian, RELEASE)
        try:
            yield
        finally:
            controller.close()
    finally:
        guardian.close()


def execute(root, job, source, inventory, units, identity, prior):
    jobs = JobStore(root / "jobs")
    paths = video_revision_paths(root / "index", identity.video_generation_id, identity.video_revision_id)
    try:
        if jobs.get(job.job_id).state == "CANCELLED":
            return
        with live_index_execution(jobs, job.job_id, root / "owner.sock", RELEASE) as live:
            try:
                with open_video_revision(paths, identity, create=True) as store:
                    execute_video_index_job(inventory_root=source, inventory=inventory, job_store=jobs,
                        job_id=job.job_id, execution_owner=live, video_store=store, units=units,
                        client=live.client, batch_size=1, prior_generation=prior,
                        cancellation_requested=lambda: jobs.get(job.job_id).state == "CANCELLING")
            except IndexingCancelled:
                # A synchronous request has returned a terminal result or never started.
                # No cancellation ACK, timeout or socket loss can enter this branch.
                if live.client.active_request_id is not None:
                    raise
                class Stopped:
                    def inspect(self, key, execution):
                        return ExecutionObservation((key, execution) == (job.job_id, live.execution_id),
                                                    key, execution, running=False)
                jobs.complete_cancellation(job.job_id, Stopped())
                return
            finish_video_index_job(paths, identity, source, inventory, jobs, job.job_id, live)
        publish(root / "index", source, inventory, jobs, job.job_id, identity, expected_current=prior)
    finally:
        jobs.close()


def wait_until(condition, seconds=8):
    deadline = time.monotonic() + seconds
    while not condition():
        if time.monotonic() >= deadline:
            raise TimeoutError("FIXTURE_DEADLINE")
        time.sleep(.02)


def cold_start(root, mode, client):
    from persistent_local_index.storage import WriterLock
    from vip_fvs.personal_model_ipc import Operation

    (root / (mode + "-start")).touch()
    wait_until(lambda: all((root / (name + "-start")).exists() for name in ("desktop", "mcp")))
    def ensure_started():
        try:
            with WriterLock(root / "startup.lock"):
                if not os.path.lexists(root / "owner.sock"):
                    with (root / "diagnostics").open("ab") as log:
                        process = subprocess.Popen([sys.executable, __file__, "owner", str(root)],
                            stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True)
                    wait_until(lambda: process.poll() is not None or (root / "owner.sock").exists())
                    if process.poll() is not None:
                        raise ValueError("FIXTURE_OWNER_EXITED")
                client._exchange(Operation.HEALTH, (), timeout=2)
                return True
        except RuntimeError as exc:
            if str(exc) != "CONCURRENT_WRITER":
                raise
            return False
    wait_until(ensure_started)
    # A correlated forward result is required beyond the static health response.
    if client.embed_texts(["generated startup"], timeout=3) != [[0.6, 0.8]]:
        raise ValueError("FIXTURE_PROBE_FAILED")
    (root / (mode + "-ready")).touch()


def serve(root, mode, scope):
    validate(root)
    registry = PersonalLibraryRegistry(root / "registry")
    jobs = JobStore(root / "jobs")
    client = PersonalModelExecutionClient(root / "owner.sock", RELEASE, client_id=mode + uuid.uuid4().hex)
    from persistent_local_index.video_persistence import VideoBuildSpec
    fixture_identity = build_video_identity(VideoBuildSpec.synthetic_fixture())
    client.runtime_identity = fixture_identity.runtime_identity
    client.video_space_id = fixture_identity.video_space_id
    client.space = dict(fixture_identity.space)
    if (root / "cold").exists():
        cold_start(root, mode, client)

    def enqueue(library):
        validate(root)
        source = InventoryRoot.create(library.root_path, library.library_id)
        snapshot = scan_inventory(source)
        units, members, windows = [], [], []
        for ordinal, entry in enumerate(snapshot.entries):
            plan = build_artifact_plan(ArtifactKind.TEMPORAL_SAMPLES, dict(
                source_revision_id=entry.source_revision_id, source_sha256=entry.sha256,
                temporal_profile_sha256=hashlib.sha256(b"fixture-sampling-v1").hexdigest()))
            spec, window, bindings = _generated_video_spec(entry, plan.compatibility_key.encode())
            units.append(VideoWindowUnit(entry, window, bindings))
            members.append(dict(spec.declared_inventory[0], inventory_ordinal=ordinal))
            windows.append(dict(spec.expected_coverage[0], expected_ordinal=ordinal))
        spec = replace(spec, declared_inventory=tuple(members), expected_coverage=tuple(windows))
        previous = jobs.latest(library.library_id)
        resume = None
        if previous and previous.state == "CANCELLED" and previous.completed_units:
            candidate = build_video_identity(replace(spec, revision_id=str(uuid.UUID(previous.job_id[4:]))))
            refs = jobs.checkpoint_refs(previous.job_id)
            if refs and all(ref.startswith(candidate.immutable_manifest_sha256 + ":")
                            for ref in refs.values()):
                resume = candidate
        pointer = root / "index" / library.library_id / "current"
        prior = reopen(root / "index", library.library_id).sha256 if pointer.exists() else None
        job = jobs.create_job(library.library_id, unit_ids=tuple(u.fingerprint for u in units))
        identity = resume or build_video_identity(replace(spec, revision_id=str(uuid.UUID(job.job_id[4:]))))
        Thread(target=execute, args=(root, job, source, snapshot, units, identity, prior)).start()
        return job

    service = LibraryManagement(registry, jobs, root / "index", (root / "Clips", root / "Other"),
                                client=client, enqueue=enqueue if mode == "desktop" else None)
    try:
        if mode == "desktop":
            from vip_fvs.bridge import BridgeServer, run_stdio
            server = BridgeServer(object(), library_management=service)
            try:
                run_stdio(server)
            finally:
                server.close()
        elif mode == "mcp":
            from vip_fvs.mcp_server import _make_server, _serve
            asyncio.run(_serve(_make_server(service.mcp_handlers(scope))))
    finally:
        client.close()
        jobs.close()
        registry.close()


if __name__ == "__main__":
    if sys.argv[1:] == ["gui-owner"]:
        root = prepare(Path("/private/tmp"))
        (root / "gui").touch()
        with fixture_owner(root):
            print(root, flush=True)
            input()
    elif sys.argv[1] == "owner":
        root = Path(sys.argv[2])
        validate(root)
        with fixture_owner(root):
            with (root / "controllers").open("a") as log:
                print(os.getpid(), file=log)
            wait_until(lambda: (root / "stop").exists(), 30)
        (root / "stopped").touch()
    else:
        serve(Path(sys.argv[2]), sys.argv[1], sys.argv[3:])
