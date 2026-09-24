"""Pytest wiring for ``tests/gate2/``.

Two jobs:

1. Make the single shared Task 5 fixture helper
   (``tests/gate2/rootc_fixtures.py``) importable from the nested suites
   (``integration/``, ``adversarial/``).  This directory has no
   ``__init__.py`` and the repository ships no pytest configuration, so under
   pytest's default ``prepend`` import mode only each test file's own directory
   lands on ``sys.path``.
2. Host the one thin ``synthetic_media`` wrapper so the deterministic Root-C
   media seams are available to every suite below this directory without
   duplicating the seam code.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pytest  # noqa: E402

from rootc_fixtures import install_media_seams  # noqa: E402


@pytest.fixture()
def synthetic_media(monkeypatch: pytest.MonkeyPatch) -> list[Path]:
    """Patch ``probe_stream``/``sample_one_pass``/``make_thumbnail`` only."""
    return install_media_seams(monkeypatch)
