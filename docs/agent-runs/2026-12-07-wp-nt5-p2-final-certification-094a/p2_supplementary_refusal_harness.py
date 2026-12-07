"""Scratch synthetic P2 refusal-order checks against the accepted candidate."""

from __future__ import annotations

from dataclasses import replace
import importlib.util
from pathlib import Path
import tempfile

from vip_fvs.lexical_sidecar import LexicalScope
from vip_fvs.query_modality import QueryModality
from vip_fvs.reference_admission import (
    TrustedServerStartupContext,
    compute_registry_snapshot_sha256,
)
from vip_fvs import reference_admission


def load_acceptance_module():
    path = Path("tests/vip_fvs/unit/test_image_reference_retrieval.py")
    spec = importlib.util.spec_from_file_location("p2_acceptance", path)
    module = importlib.util.module_from_spec(spec)
    assert spec is not None and spec.loader is not None
    spec.loader.exec_module(module)
    return module


def run_case(module, root: Path, name: str, overrides: dict) -> None:
    fx = module._persisted_fixture(root / name)
    reads = []
    original_read = reference_admission._read_from_bound_root

    def count_read(*args, **kwargs):
        reads.append(args[0] if args else kwargs.get("path"))
        return original_read(*args, **kwargs)

    reference_admission._read_from_bound_root = count_read
    try:
        try:
            module._p2_query(fx, **overrides(fx))
        except (ValueError, TypeError, PermissionError):
            pass
        else:
            raise AssertionError(f"{name}: query unexpectedly succeeded")
    finally:
        reference_admission._read_from_bound_root = original_read

    assert reads == [], f"{name}: reference media reads were {reads!r}"
    assert fx["encoder_calls"] == [], f"{name}: encoder calls were {fx['encoder_calls']!r}"
    print(f"PASS {name}: refused before media read and encoder; reads=0 encoder_calls=0")


def main() -> None:
    module = load_acceptance_module()
    with tempfile.TemporaryDirectory(prefix="vip-p2-094a-") as temp:
        root = Path(temp)
        run_case(module, root, "video_reference_modality", lambda fx: {
            "request": replace(fx["request"], modality=QueryModality.VIDEO_REFERENCE),
        })
        run_case(module, root, "wrong_generation_commitment", lambda fx: {"spec": object()})
        run_case(module, root, "wrong_space_commitment", lambda fx: {
            "expected_metadata_scope": LexicalScope(
                generation_id=fx["spec"].generation_id,
                revision_id="candidate-revision-1",
                representation="POINT",
                semantic_space_id="0" * 64,
                runtime_identity=fx["runtime"].profile.runtime_identity,
            ),
        })
        run_case(module, root, "wrong_runtime_commitment", lambda fx: {
            "startup_context": TrustedServerStartupContext(
                operational_domain="SYNTHETIC_ONLY",
                expected_registry_snapshot_sha256=compute_registry_snapshot_sha256(fx["registry"]),
                expected_runtime_implementation_id="other-synthetic-runtime",
                expected_profile_fingerprint=fx["runtime"].profile.profile_fingerprint,
                expected_space_id=fx["spec"].space_id,
                expected_generation_id=fx["spec"].generation_id,
                allow_image_reference=True,
                generation_spec=fx["spec"],
            ),
        })
        run_case(module, root, "wrong_snapshot_commitment", lambda _fx: {
            "expected_metadata_snapshot_sha256": "0" * 64,
        })
        run_case(module, root, "wrong_manifest_commitment", lambda _fx: {
            "expected_manifest_digest": "f" * 64,
        })
        run_case(module, root, "wrong_registry_commitment", lambda fx: {
            "startup_context": TrustedServerStartupContext(
                operational_domain="SYNTHETIC_ONLY",
                expected_registry_snapshot_sha256="0" * 64,
                expected_runtime_implementation_id=fx["runtime"].profile.runtime_identity,
                expected_profile_fingerprint=fx["runtime"].profile.profile_fingerprint,
                expected_space_id=fx["spec"].space_id,
                expected_generation_id=fx["spec"].generation_id,
                allow_image_reference=True,
                generation_spec=fx["spec"],
            ),
        })
    print("7 passed; all cases refused before media read and encoding")


if __name__ == "__main__":
    main()
