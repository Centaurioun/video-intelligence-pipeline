#!/usr/bin/env python3
"""Disposable model-free lifecycle probe for VIP-RUL-396 Wave A."""
import fcntl
import json
import os
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

PY = sys.executable
ROOT = Path(__file__).parent
EXT = ROOT / ("nativeblock" + __import__("sysconfig").get_config_var("EXT_SUFFIX"))
LOCK = ROOT / "resource.lock"
READY = ROOT / "worker-ready.json"


def build_native_fixture():
    src = ROOT / "nativeblock.c"
    src.write_text(r'''#include <Python.h>
#include <time.h>
static PyObject *spin_seconds(PyObject *self, PyObject *args) {
    double seconds;
    if (!PyArg_ParseTuple(args, "d", &seconds)) return NULL;
    struct timespec start, now;
    clock_gettime(CLOCK_MONOTONIC, &start);
    volatile unsigned long n = 0;
    do {
        n++;
        clock_gettime(CLOCK_MONOTONIC, &now);
    } while ((now.tv_sec - start.tv_sec) + (now.tv_nsec - start.tv_nsec) / 1e9 < seconds);
    return PyLong_FromUnsignedLong(n);
}
static PyMethodDef methods[] = {{"spin_seconds", spin_seconds, METH_VARARGS, "Hold the GIL in generated native code for a bounded interval."}, {NULL, NULL, 0, NULL}};
static struct PyModuleDef module = {PyModuleDef_HEAD_INIT, "nativeblock", NULL, -1, methods};
PyMODINIT_FUNC PyInit_nativeblock(void) { return PyModule_Create(&module); }
''')
    inc = __import__("sysconfig").get_paths()["include"]
    subprocess.run(["/opt/homebrew/opt/llvm/bin/clang", "-dynamiclib", "-undefined", "dynamic_lookup", f"-I{inc}", str(src), "-o", str(EXT)], check=True)


def worker_main(kind, sock_fd, duration):
    sock = socket.socket(fileno=sock_fd)
    lockf = open(LOCK, "a+")
    fcntl.flock(lockf, fcntl.LOCK_EX)
    Path(READY).write_text(json.dumps({"pid": os.getpid(), "lock_acquired": True, "stage": kind, "time": time.monotonic()}))
    def watchdog():
        try:
            while sock.recv(1):
                pass
        except OSError:
            pass
        os._exit(70)
    threading.Thread(target=watchdog, name="controller-eof-watchdog", daemon=True).start()
    if kind == "native-startup":
        import nativeblock
        nativeblock.spin_seconds(duration)
    elif kind == "native-inference":
        import nativeblock
        nativeblock.spin_seconds(duration)
    elif kind == "cooperative":
        while True:
            time.sleep(0.02)
    elif kind == "python-loop":
        end = time.monotonic() + duration
        x = 0
        while time.monotonic() < end:
            x += 1
    elif kind == "idle":
        while True:
            time.sleep(0.05)
    # The bounded fixture returns; allow the EOF watchdog thread to observe closure.
    time.sleep(0.08)
    os._exit(71)


def controller_main(kind, duration):
    parent, child = socket.socketpair()
    env = dict(os.environ, PYTHONPATH=str(ROOT))
    worker = subprocess.Popen([PY, str(Path(__file__).resolve()), "worker", kind, str(child.fileno()), str(duration)], pass_fds=(child.fileno(),), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    child.close()
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline and not READY.exists():
        time.sleep(0.01)
    if not READY.exists():
        worker.kill(); worker.wait(); raise RuntimeError("worker readiness timeout")
    # Controller does not own the worker lock and cannot release it.
    test = open(LOCK, "a+")
    try:
        fcntl.flock(test, fcntl.LOCK_EX | fcntl.LOCK_NB)
        lock_held_elsewhere = False
        fcntl.flock(test, fcntl.LOCK_UN)
    except BlockingIOError:
        lock_held_elsewhere = True
    test.close()
    info = json.loads(READY.read_text())
    print(json.dumps({"event": "READY", "controller_pid": os.getpid(), "worker_pid": worker.pid, "lock_held_by_worker": lock_held_elsewhere, "stage": kind, "ready_at": time.monotonic()}), flush=True)
    def orderly(signum, frame):
        started = time.monotonic()
        worker.terminate()
        try:
            worker.wait(timeout=2)
            outcome = {"worker_exit": worker.returncode, "confirmed_exit": True}
        except subprocess.TimeoutExpired:
            worker.kill(); worker.wait(timeout=2)
            outcome = {"worker_exit": worker.returncode, "confirmed_exit": True, "escalated": True}
        print(json.dumps({"event": "STOPPED", "elapsed": time.monotonic()-started, **outcome}), flush=True)
        os._exit(0)
    signal.signal(signal.SIGTERM, orderly)
    for line in sys.stdin:
        if line.strip() == "STOP":
            orderly(signal.SIGTERM, None)
    # Parent input closure requests shutdown, same authoritative path.
    orderly(signal.SIGTERM, None)


def free_lock():
    f = open(LOCK, "a+")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        fcntl.flock(f, fcntl.LOCK_UN)
        return True
    except BlockingIOError:
        return False
    finally:
        f.close()


def run_abrupt(kind, duration):
    READY.unlink(missing_ok=True)
    p = subprocess.Popen([PY, str(Path(__file__).resolve()), "controller", kind, str(duration)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=dict(os.environ, PYTHONPATH=str(ROOT)))
    line = p.stdout.readline()
    ready = json.loads(line)
    t_kill = time.monotonic()
    p.kill(); p.wait()
    lock_was_held_immediate = not free_lock()
    try:
        os.kill(ready["worker_pid"], 0); worker_present_immediate = True
    except ProcessLookupError:
        worker_present_immediate = False
    deadline = time.monotonic() + duration + 3
    while time.monotonic() < deadline:
        try:
            os.kill(ready["worker_pid"], 0); alive = True
        except ProcessLookupError:
            alive = False
        if not alive and free_lock():
            break
        time.sleep(0.01)
    try:
        os.kill(ready["worker_pid"], 0); worker_present_final = True
    except ProcessLookupError:
        worker_present_final = False
    return {"kind": kind, "controller_pid": ready["controller_pid"], "worker_pid": ready["worker_pid"], "lock_held_by_worker_at_ready": ready["lock_held_by_worker"], "controller_kill_to_observation_s": round(time.monotonic()-t_kill, 4), "lock_held_immediately_after_controller_death": lock_was_held_immediate, "worker_present_immediately": worker_present_immediate, "worker_present_final": worker_present_final, "lock_free_final": free_lock(), "native_block_s": duration if kind.startswith("native") else None}


def run_orderly():
    READY.unlink(missing_ok=True)
    p = subprocess.Popen([PY, str(Path(__file__).resolve()), "controller", "cooperative", "0"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=dict(os.environ, PYTHONPATH=str(ROOT)))
    ready = json.loads(p.stdout.readline())
    t = time.monotonic(); p.stdin.write("STOP\n"); p.stdin.flush()
    stopped = json.loads(p.stdout.readline()); p.wait(timeout=3)
    return {"controller_pid": ready["controller_pid"], "worker_pid": ready["worker_pid"], "lock_held_by_worker_at_ready": ready["lock_held_by_worker"], "shutdown": stopped, "lock_free_after_confirmed_exit": free_lock(), "controller_exit": p.returncode}


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "worker":
        worker_main(sys.argv[2], int(sys.argv[3]), float(sys.argv[4])); return
    if len(sys.argv) > 1 and sys.argv[1] == "controller":
        controller_main(sys.argv[2], float(sys.argv[3])); return
    build_native_fixture()
    results = {"python": sys.version, "executable": sys.executable, "machine": __import__("platform").machine(), "native_fixture": str(EXT), "wave_A": []}
    for kind, dur in [("cooperative", .2), ("python-loop", .5), ("native-startup", 2.0), ("native-inference", 2.0)]:
        results["wave_A"].append(run_abrupt(kind, dur))
    results["orderly_P18"] = run_orderly()
    print(json.dumps(results, indent=2))

if __name__ == "__main__":
    main()
