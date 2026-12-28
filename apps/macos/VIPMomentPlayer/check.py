"""Headless checks on the existing generated timing fixtures."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

for name, pts, base in (("EDIT_LIST", 2560, 12288), ("NONZERO_STREAM", 102400, 16384), ("VFR", 16384, 16384)):
    source = Path(os.environ["VIP_RC03_" + name + "_FIXTURE_PATH"])
    info = source.stat()
    request = dict(file_identity=[info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns],
                   source_path=str(source), source_pts=pts, timebase_num=1, timebase_den=base,
                   end_pts_exclusive=pts + base, hidden=True)
    result = subprocess.run([sys.argv[1]], input=json.dumps(request), text=True,
                            capture_output=True, timeout=20, check=True)
    reply = json.loads(result.stdout)
    print(name, hashlib.sha256(source.read_bytes()).hexdigest(), reply, flush=True)
    for field in ("target_seconds", "actual_seconds", "sample_seconds"):
        assert abs(reply[field] - pts / base) <= .001
    request["file_identity"][1] += 1
    stale = subprocess.run([sys.argv[1]], input=json.dumps(request), text=True,
                           capture_output=True, timeout=20)
    assert stale.returncode == 3 and not stale.stdout
