"""Local-only, explicit playback capability. Never accept a caller's path."""
from dataclasses import dataclass
import fcntl
import json
import math
import os
from pathlib import Path
import selectors
import subprocess
import threading

from ._personal_delivery_jobs import read_private_config_text


def _error(code):
    return {"status": "ERROR", "error_code": code}


@dataclass(frozen=True)
class MomentOpener:
    settings: Path
    helper: Path
    hidden: bool = False
    timeout: float = 20

    def permitted(self):
        try:
            raw = read_private_config_text(self.settings.parent, self.settings.name)
            data = json.loads(raw)
            ids = data.get("playback_library_ids") if isinstance(data, dict) else None
            if type(ids) is list and all(type(x) is str for x in ids):
                return frozenset(ids)
        except (OSError, ValueError):
            pass
        return frozenset()

    def open(self, view, scope, args):
        key = args.get("library_id")
        if key not in scope or key not in self.permitted():
            return _error("PLAYBACK_DENIED")
        try:
            with self.settings.with_suffix(".playback.lock").open("a") as lock:
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    return _error("PLAYBACK_BUSY")
                target = view.resolve_moment(args)
                if key not in self.permitted():
                    return _error("PLAYBACK_DENIED")
                return self._start(target, lock.fileno())
        except ValueError as exc:
            if str(exc) in {"STALE_PLAYBACK_GENERATION", "PLAYBACK_NOT_FOUND",
                            "PLAYBACK_TIMING_MISMATCH", "LIBRARY_OFFLINE",
                            "STALE_PLAYBACK_SOURCE", "PLAYBACK_AMBIGUOUS"}:
                return _error(str(exc))
            return _error("PLAYBACK_UNAVAILABLE")
        except (OSError, KeyError, subprocess.SubprocessError):
            return _error("PLAYBACK_UNAVAILABLE")

    def _start(self, target, lock_fd):
        child = subprocess.Popen(
            [str(self.helper)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, start_new_session=True, pass_fds=(lock_fd,),
        )
        keep = False
        try:
            child.stdin.write(json.dumps(dict(target, hidden=self.hidden)).encode())
            child.stdin.close()
            with selectors.DefaultSelector() as events:
                events.register(child.stdout, selectors.EVENT_READ)
                if not events.select(self.timeout):
                    return _error("PLAYBACK_TIMEOUT")
                raw = os.read(child.stdout.fileno(), 4096)
            if not raw:
                return _error("PLAYBACK_UNVERIFIED")
            try:
                receipt = json.loads(raw)
            except ValueError:
                return _error("PLAYBACK_UNVERIFIED")
            names = ("target_seconds", "actual_seconds", "sample_seconds")
            if not isinstance(receipt, dict) or not all(
                type(receipt.get(k)) in (float, int) and math.isfinite(receipt[k]) for k in names
            ):
                return _error("PLAYBACK_UNVERIFIED")
            unit = target["timebase_num"] / target["timebase_den"]
            start = target["source_pts"] * unit
            if (abs(receipt["target_seconds"] - start) > 0.001
                    or abs(receipt["actual_seconds"] - start) > 0.001
                    or not start - 0.001 <= receipt["sample_seconds"] < target["end_pts_exclusive"] * unit):
                return _error("PLAYBACK_UNVERIFIED")
            keep = not self.hidden
            return dict(status="OK", opened=keep, paused=True,
                        **{k: receipt[k] for k in names})
        finally:
            child.stdin.close()
            child.stdout.close()
            if keep:
                threading.Thread(target=child.wait, daemon=True).start()
            else:
                if child.poll() is None:
                    child.kill()
                child.wait()
