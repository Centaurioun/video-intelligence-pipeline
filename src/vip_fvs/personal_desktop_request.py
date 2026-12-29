"""Bounded management requests to the desktop owner."""
import json
import os

from .personal_folder_access import error


def desktop_call(state, operation, args):
    """One private request. The installed desktop bridge owns and joins index workers."""
    import selectors
    import subprocess
    import threading
    import uuid

    root = state.parent
    launcher = root / "runtime/current/launchers/vip-runtime.sh"
    request_id = uuid.uuid4().hex
    data = dict(protocol_version=1, request_id=request_id, operation=operation, arguments=args)
    proc = subprocess.Popen(["/bin/sh", str(launcher), "personal-desktop"],
                            env=dict(os.environ, VIP_WORKSPACE=str(root)), start_new_session=True,
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        proc.stdin.write((json.dumps(data) + "\n").encode())
        proc.stdin.close()
        with selectors.DefaultSelector() as selector:
            selector.register(proc.stdout, selectors.EVENT_READ)
            if not selector.select(30):
                return error("BRIDGE_STATUS_UNKNOWN")
            raw = os.read(proc.stdout.fileno(), 16384)
        if not raw:
            return error("BRIDGE_UNAVAILABLE")
        reply = json.loads(raw)
        if reply.get("request_id") != request_id or reply.get("protocol_version") != 1:
            return error("BRIDGE_RESPONSE_INVALID")
        result = reply.get("result", {})
        if reply.get("status") != "OK" or result.get("status") != "OK":
            return error("LIBRARY_OPERATION_REFUSED")
        return {k: result[k] for k in ("status", "library_id", "job_id", "state") if k in result}
    finally:
        proc.stdin.close()
        proc.stdout.close()
        threading.Thread(target=proc.wait, daemon=True).start()
