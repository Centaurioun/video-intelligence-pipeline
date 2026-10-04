"""Task 8 historical-evidence freeze oracle (plan section 4.4; spec R1/R2/R4).

The historical invariant is **not** whole-tree equality -- legitimate new C2
artifacts live under the same trees.  Instead the test enumerates exactly the
seven frozen paths from plan section 4.4 and asserts each path's blob hash *at
its own frozen ref*, then asserts the eight named refs by exact position (not by
``git cat-file -e`` existence).  A ``git`` failure fails the test as an explicit
verification blocker; it is never a silent skip.

Spec R4 (preserved refs are untouched) and R2 (no historical run document is
rewritten) are the properties this file pins.  The corresponding N-row is not
applicable: this is a regression (R) obligation, not a negative oracle.
"""
from __future__ import annotations

from pathlib import Path
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[3]

FROZEN_PATHS = [
    ("docs/gate0/macos-stage-b-app-sandbox-feasibility-receipt.md",
     "95ab12cd3d969a4b192ff6787f870dfe4b260eb8", "57a72c7a4119c48d12e0c0d08c74a8fa213f04a5"),
    ("docs/gate0/macos-stage-b-evidence-closure-receipt.md",
     "95ab12cd3d969a4b192ff6787f870dfe4b260eb8", "a8c49ad0cef8beb5944e9fc5358a8156bee93a91"),
    ("docs/agent-runs/run-20260913-macos-stage-b-evidence-closure/ledger.md",
     "95ab12cd3d969a4b192ff6787f870dfe4b260eb8", "ec5fe297fed90f7cede2c385c0c822d5d64af49d"),
    ("docs/diagnostics/2026-09-13-stage-b-provider-probe-observability.md",
     "865c55c30147eb5320a80b70344f6201f98332f8", "9161544e77851094a1087a9db2fcbe1107cff6cc"),
    ("docs/agent-runs/run-20260913-stage-b-provider-probe-diagnostic/ledger.md",
     "865c55c30147eb5320a80b70344f6201f98332f8", "bc5f32a0d7ff5c3d07e483d3dcaaf371746493db"),
    ("docs/audits/2026-09-13-stage-b-provider-probe-architecture-review.md",
     "220aa11db2fe3eaba5fb8e8b95a2dff5b094403a", "f40850c16ff8f31027b4978b978c76129af77435"),
    ("docs/agent-runs/run-20260913-gate0-stage-b-provider-probe-architecture-review/ledger.md",
     "220aa11db2fe3eaba5fb8e8b95a2dff5b094403a", "cd5309acfbf43b0745aca51e6d71ab1941561992"),
]

FROZEN_REFS = [
    ("refs/heads/implementation/macos-stage-b-evidence-closure-20260913",
     "95ab12cd3d969a4b192ff6787f870dfe4b260eb8"),
    ("refs/heads/implementation/macos-stage-b-app-sandbox-feasibility-20260913",
     "a8e012a67cbe8484d955bdf4bfd921233453f2df"),
    ("refs/heads/implementation/macos-stage-b-signed-continuation-20260913",
     "5920844bcb1a32c774c8d12ae9cc439821c1e80a"),
    ("refs/heads/diagnostic/stage-b-provider-probe-observability-20260913",
     "865c55c30147eb5320a80b70344f6201f98332f8"),
    ("refs/heads/archive/linux-bwrap-pre-macos-pivot-20260913",
     "e29af835563bee9a1ca759a2fbeb7d4f1d62f508"),
    ("refs/heads/archive/macos-native-pivot-base-20260913",
     "755f5b2776921d02332fce55b2c1562dce982969"),
    ("refs/tags/archive/linux-bwrap-pre-macos-pivot-20260913-main-anchor",
     "367860c7876cd1f60ac38a2b8e6e9d1ca0ebcbd5"),
    ("refs/tags/archive/macos-native-pivot-base-20260913-main-anchor",
     "2ddab5992c2c539a96eeba7c1cf65ea29456c710"),
]


def _git(*args: str) -> str:
    result = subprocess.run(("git", *args), cwd=ROOT, text=True, capture_output=True)
    if result.returncode != 0:
        pytest.fail(f"git {' '.join(args)} failed: {result.stderr.strip()} — verification blocker")
    return result.stdout.strip()


@pytest.mark.parametrize("path,frozen_ref,expected_blob", FROZEN_PATHS)
def test_frozen_historical_paths_are_byte_identical(path, frozen_ref, expected_blob):
    assert _git("rev-parse", f"{frozen_ref}:{path}") == expected_blob


@pytest.mark.parametrize("ref,expected_sha", FROZEN_REFS)
def test_frozen_refs_are_positioned_exactly(ref, expected_sha):
    assert _git("rev-parse", ref) == expected_sha


def test_new_v2_artifacts_outside_the_manifest_are_allowed():
    """The manifest is a named allow-list, not a whole-tree check; this asserts the tree has moved on."""
    assert Path("docs/superpowers/plans/2026-09-13-gate0-stage-b-c2-implementation-plan.md").exists()
