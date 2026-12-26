"""Model-free NDJSON BridgeServer harness for cross-language RC03 receipt tests."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace

import numpy as np

from vip_fvs import personal_library_publication as pub
from vip_fvs import personal_production as prod
from vip_fvs.bridge import BridgeServer
from vip_fvs.collections import CollectionStore
from vip_fvs.personal_delivery import (
    DeliveryService,
    DeliveryWindowReferenceVerifier,
    PersonalCollectionWorkspace,
)
from vip_fvs.personal_library_jobs import JobStore
from vip_fvs.personal_library_registry import PersonalLibraryRegistry
from vip_fvs.video_retrieval import VideoSpaceBinding, derive_video_space_id


def _harness_binding() -> tuple[dict[str, object], VideoSpaceBinding]:
    space = VideoSpaceBinding(
        runtime_identity="runtime_harness",
        video_space_id="placeholder",
        model_identity="synthetic-harness-model",
        processor_identity="synthetic-harness-processor",
        encoder_contract_id="synthetic-harness-encoder",
        dimension=2,
    ).canonical_space()
    space_id = derive_video_space_id(space)
    binding = VideoSpaceBinding(
        runtime_identity="runtime_harness",
        video_space_id=space_id,
        model_identity="synthetic-harness-model",
        processor_identity="synthetic-harness-processor",
        encoder_contract_id="synthetic-harness-encoder",
        dimension=2,
    )
    return space, binding


_HARNESS_SPACE, _HARNESS_BINDING = _harness_binding()


class _StubTextClient:
    video_space_binding = _HARNESS_BINDING

    def embed_texts(self, texts, timeout=10):
        return [[1.0, 0.0] for _ in texts]


def _make_window(ordinal: int, occurrence_id: str, source_revision_id: str, fp_char: str) -> dict:
    start_pts = ordinal * 9000
    return {
        "window_fingerprint": fp_char * 64,
        "expected_ordinal": ordinal,
        "stream_index": 0,
        "start_pts": start_pts,
        "end_pts_exclusive": start_pts + 9000,
        "timebase_num": 1,
        "timebase_den": 9000,
        "occurrence_bindings": (
            {"occurrence_id": occurrence_id, "source_revision_id": source_revision_id},
        ),
    }


def _make_generation(tag: str, windows: tuple[dict, ...], rows: list[list[float]]) -> dict:
    manifest_sha = hashlib.sha256(f"manifest:{tag}".encode("utf-8")).hexdigest()
    gen_id = hashlib.sha256(f"gen:{tag}".encode("utf-8")).hexdigest()
    source_sha = hashlib.sha256(f"source:{tag}".encode("utf-8")).hexdigest()
    occ_ids = tuple(w["occurrence_bindings"][0]["occurrence_id"] for w in windows)
    declared = tuple(
        {
            "occurrence_id": w["occurrence_bindings"][0]["occurrence_id"],
            "source_revision_id": w["occurrence_bindings"][0]["source_revision_id"],
            "relative_path": f"{tag}_{idx}.mp4",
            "source_sha256": source_sha,
        }
        for idx, w in enumerate(windows)
    )
    entries = tuple(
        SimpleNamespace(
            occurrence_id=item["occurrence_id"],
            source_revision_id=item["source_revision_id"],
            relative_path=item["relative_path"],
            sha256=source_sha,
        )
        for item in declared
    )
    manifest = SimpleNamespace(
        sha256=manifest_sha,
        coverage_state="COMPLETE",
        excluded_occurrences=(),
        included_occurrence_ids=occ_ids,
    )
    identity = SimpleNamespace(
        generation={"qualification_mode": "SYNTHETIC"},
        video_generation_id=gen_id,
        video_revision_id=f"rev_{tag}",
        video_space_id=_HARNESS_BINDING.video_space_id,
        video_policy_id=f"policy_{tag}",
        runtime_identity=_HARNESS_BINDING.runtime_identity,
        space=_HARNESS_SPACE,
        declared_inventory=declared,
        expected_coverage=windows,
    )
    matrix = np.array(rows, dtype="<f4")
    matrix.setflags(write=False)
    return {
        "manifest": manifest,
        "identity": identity,
        "snapshot": SimpleNamespace(entries=entries),
        "matrix": matrix,
    }


def _build_generations() -> tuple[dict, dict]:
    win_a1 = _make_window(0, "occ_a_1", "srev_a_1", "b")
    win_a2 = _make_window(1, "occ_a_2", "srev_a_2", "d")
    gen_a = _make_generation("lib_a", (win_a1, win_a2), [[1.0, 0.0], [0.8, 0.6]])
    win_b1 = _make_window(0, "occ_b_1", "srev_b_1", "e")
    gen_b = _make_generation("lib_b", (win_b1,), [[1.0, 0.0]])
    return gen_a, gen_b


def _install_generation_hooks(by_library: dict[str, dict]) -> None:
    pub.completed_generation = lambda _i, lib_id, _j: (
        by_library[lib_id]["manifest"],
        by_library[lib_id]["identity"],
    )
    pub.completed_generation_with_inventory = lambda _i, lib_id, _j: (
        by_library[lib_id]["manifest"],
        by_library[lib_id]["identity"],
        by_library[lib_id]["snapshot"],
    )
    by_manifest = {g["manifest"].sha256: g["matrix"] for g in by_library.values()}
    pub._matrix = lambda _i, manifest, _id: by_manifest[manifest.sha256]
    prod.validate_identity = lambda _id: None


def _open_harness(root: Path) -> tuple[BridgeServer, dict, JobStore, PersonalLibraryRegistry]:
    state = root / "state"
    state.mkdir(mode=0o700)
    (state / "index").mkdir(mode=0o700)
    dir_a = (root / "library_a").resolve()
    dir_b = (root / "library_b").resolve()
    dir_a.mkdir(mode=0o700)
    dir_b.mkdir(mode=0o700)

    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    service = DeliveryService(state, registry, jobs, client=_StubTextClient(), allowed=None, desktop=True)
    lib_a = service.desktop("library_create", {"path": str(dir_a)})["library_id"]
    lib_b = service.desktop("library_create", {"path": str(dir_b)})["library_id"]

    gen_a, gen_b = _build_generations()
    _install_generation_hooks({lib_a: gen_a, lib_b: gen_b})

    verifier = DeliveryWindowReferenceVerifier(service)
    store = CollectionStore(state / "collections.sqlite3", window_reference_verifier=verifier)
    workspace = PersonalCollectionWorkspace(store, service, verifier)
    server = BridgeServer(object(), library_management=service, personal_workspace=workspace)
    meta = {
        "library_a": lib_a,
        "library_b": lib_b,
        "generation_a": gen_a["manifest"].sha256,
        "generation_b": gen_b["manifest"].sha256,
        "generation_id_a": gen_a["identity"].video_generation_id,
        "compatibility_sha256_a": pub.compatibility_digest(gen_a["identity"]),
    }
    return server, meta, jobs, registry


def main() -> int:
    root = Path(tempfile.mkdtemp(prefix="vip-rc03-receipt-harness-"))
    server, meta, jobs, registry = _open_harness(root)
    try:
        sys.stdout.write(json.dumps(meta, separators=(",", ":")) + "\n")
        sys.stdout.flush()
        for raw_line in sys.stdin:
            if not raw_line.strip():
                continue
            response = server.handle_line(raw_line.encode("utf-8")).decode("utf-8").rstrip("\r\n")
            sys.stdout.write(response + "\n")
            sys.stdout.flush()
    finally:
        server.close()
        jobs.close()
        registry.close()
        shutil.rmtree(root, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
