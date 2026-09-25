"""Gate-0 test bootstrap (GAP-I-008).

Makes ``tests/gate0`` self-contained: the repository ``src/`` directory is put
on ``sys.path`` so the ``gate0`` package imports with no ambient ``PYTHONPATH``
and no install.

The resolved path is derived from ``__file__`` (never from the current working
directory), so the suite behaves identically whether pytest is invoked from the
repository root or from any other directory.

The same directory is also exported through ``PYTHONPATH`` because several
Gate-0 integration tests spawn child interpreters that inherit this process
environment, e.g. ``python -m gate0.cli repeat ...`` and
``python scripts/verify-gate0.py ...``.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC = REPO_ROOT / "src"

if SRC.is_dir() and str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

_env_entries = [p for p in os.environ.get("PYTHONPATH", "").split(os.pathsep) if p]
if str(SRC) not in _env_entries:
    os.environ["PYTHONPATH"] = os.pathsep.join([str(SRC), *_env_entries])
