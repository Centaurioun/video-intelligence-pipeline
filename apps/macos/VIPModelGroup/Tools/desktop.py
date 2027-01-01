"""Sandbox desktop entry point for a signed single-library development bundle."""
import ctypes
import json
import os
from concurrent.futures import Future
from pathlib import Path
import sys
import uuid


def main():
    if sys.platform != "darwin" or not sys.flags.isolated or not sys.flags.dont_write_bytecode:
        raise RuntimeError("ISOLATED_PYTHON_REQUIRED")
    if ctypes.CDLL(None).sandbox_check(os.getpid(), None, 0) != 1:
        raise RuntimeError("APP_SANDBOX_REQUIRED")
    os.umask(0o077)
    resources = Path(__file__).resolve().parent
    config = json.loads((resources / "group.json").read_text())
    home = Path.home()
    if home.name != "Data" or home.parent.name != config["bundle_id"]:
        raise RuntimeError("CONTAINER_MISMATCH")
    root = Path(config["source_directory"])
    socket = Path(config["group_directory"]) / "model.sock"
    if not root.is_absolute() or not socket.is_absolute():
        raise RuntimeError("INVALID_CONFIGURATION")
    sys.path[:0] = [str(resources / "application" / p) for p in ("src", "experiments")]
    from vip_fvs import personal_delivery as delivery
    from vip_fvs._personal_delivery_jobs import validate_owner_socket_entry
    from vip_fvs.personal_library_jobs import JobStore
    from vip_fvs.personal_library_registry import PersonalLibraryRegistry
    from vip_fvs.personal_model_client import PersonalModelExecutionClient, PersonalModelExecutionError
    from vip_fvs.personal_model_ipc import Operation

    state = home / "qa"
    (state / "index").mkdir(mode=0o700, parents=True, exist_ok=True)
    startup = Future()
    client = PersonalModelExecutionClient(
        socket, delivery.production_release(), client_id="desktop-" + uuid.uuid4().hex,
    )
    try:
        try:
            validate_owner_socket_entry(socket)
            if socket.stat().st_mode & 0o077:
                raise PermissionError("OWNER_ACCESS_DENIED")
            client._exchange(Operation.HEALTH, (), timeout=5)
        except (OSError, RuntimeError, PersonalModelExecutionError) as error:
            startup.set_exception(error)
        else:
            startup.set_result(None)
        registry = PersonalLibraryRegistry(state / "registry")
        try:
            jobs = JobStore(state / "jobs")
            try:
                service = delivery.DeliveryService(
                    state, registry, jobs, client, allowed=root, owner_startup=startup,
                )
                if startup.exception() is not None:
                    service.enqueue = None
                delivery._run_personal_desktop_surface(state, service)
            finally:
                jobs.close()
        finally:
            registry.close()
    finally:
        client.close()


if __name__ == "__main__":
    main()
