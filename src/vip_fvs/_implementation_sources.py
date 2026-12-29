"""Closed source inventories shared by build, consent and read-time verification."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

INVENTORY = "src/vip_fvs/_implementation_sources.py"

QUALIFICATION = (
    "src/vip_fvs/_eg2_qualification_artifacts.py",
    "src/vip_fvs/_eg2_qualification_persistence.py",
    "src/vip_fvs/_eg2_qualification_probes.py",
    "src/vip_fvs/_eg2_qualification_release.py",
    "src/vip_fvs/_eg2_qualification_runner.py",
    "src/vip_fvs/_eg2_qualification_types.py",
)

EVIDENCE = (
    "src/vip_fvs/_ordinary_v2_evidence_build_reconcile.py",
    "src/vip_fvs/_ordinary_v2_evidence_personal_local.py",
    "src/vip_fvs/_ordinary_v2_evidence_snapshots.py",
    "src/vip_fvs/_ordinary_v2_evidence_stable_read.py",
    "src/vip_fvs/_ordinary_v2_evidence_types.py",
)

PERSISTENCE = (
    "experiments/persistent_local_index/_video_persistence_admission.py",
    "experiments/persistent_local_index/_video_persistence_admission_receipts.py",
    "experiments/persistent_local_index/_video_persistence_constants.py",
    "experiments/persistent_local_index/_video_persistence_db.py",
    "experiments/persistent_local_index/_video_persistence_evidence.py",
    "experiments/persistent_local_index/_video_persistence_identity.py",
    "experiments/persistent_local_index/_video_persistence_pilot_reconcile.py",
    "experiments/persistent_local_index/_video_persistence_publish.py",
    "experiments/persistent_local_index/_video_persistence_seals.py",
    "experiments/persistent_local_index/_video_persistence_snapshots.py",
    "experiments/persistent_local_index/_video_persistence_types.py",
    "experiments/persistent_local_index/_video_persistence_validation.py",
    "experiments/persistent_local_index/_video_persistence_writes.py",
)

READ_MODULES = (INVENTORY, *EVIDENCE, *PERSISTENCE)
BUILD_MODULES = (*READ_MODULES, *QUALIFICATION)


def qualification_digest(root: Path) -> str:
    """Bind the existing qualification slot to its complete implementation."""
    rows = []
    for name in ("src/vip_fvs/eg2_qualification.py", INVENTORY, *QUALIFICATION):
        path = root / name
        if path.is_symlink() or not path.is_file():
            raise OSError("qualification source unavailable")
        rows.append((name, hashlib.sha256(path.read_bytes()).hexdigest()))
    payload = json.dumps(rows, separators=(",", ":")).encode("ascii")
    return hashlib.sha256(b"vip:eg2-qualification:v2\0" + payload).hexdigest()
