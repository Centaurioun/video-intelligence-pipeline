#!/usr/bin/env python3
"""Try once to acquire the lock at argv[1]; print ACQUIRED or REFUSED:..."""
import sys
from pathlib import Path

REPO = Path("/Users/yusuf/Repos/video-intelligence-pipeline")
for _p in (REPO / "src", REPO / "experiments"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from persistent_local_index.storage import WriterLock  # noqa: E402

try:
    with WriterLock(Path(sys.argv[1])):
        print("ACQUIRED")
except Exception as exc:  # noqa: BLE001
    print(f"REFUSED:{type(exc).__name__}:{exc}")
