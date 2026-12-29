"""Regression tests for Finding OT-2026-012: package-wide producer source tree hash and hex validation.

Covers deterministic `.py` hashing across `experiments/persistent_local_index/`,
fail-closed traversal and symlink rejection, framing boundary unambiguity,
and strict 64-char lowercase hexadecimal validation in `_verify_generation_receipt`.
"""
from __future__ import annotations

import errno
import hashlib
import os
import shutil
from dataclasses import asdict
from pathlib import Path

import pytest
from persistent_local_index import generation_provenance as provenance_module
from persistent_local_index.model_space import canonical_json
from test_atomic_commit_and_provenance import _make_v2_generation_and_session


def _copy_package_tree(destination: Path) -> Path:
    source_pkg = Path(provenance_module.__file__).resolve().parent
    shutil.copytree(source_pkg, destination)
    return destination


def _finalize_tree_digest(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    pkg_dir: Path,
    label: str,
) -> str:
    paths, spec, session = _make_v2_generation_and_session(
        tmp_path / label, monkeypatch
    )
    monkeypatch.setattr(provenance_module, "_producer_source_root", lambda: pkg_dir)
    receipt = provenance_module.finalize_generation_receipt(
        paths,
        spec,
        session,
        revision=1,
        execution_authorization_ref=f"auth-{label}",
    )
    return receipt.producer_source_tree_sha256


@pytest.mark.parametrize(
    "module_name",
    [
        "media.py",
        "local_model.py",
        "model_profile.py",
        "embedding.py",
        "__init__.py",
    ],
)
def test_producer_source_tree_hash_detects_edits_to_previously_omitted_modules(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, module_name: str
):
    pkg_dir = _copy_package_tree(tmp_path / "pkg")
    baseline = _finalize_tree_digest(tmp_path, monkeypatch, pkg_dir, "base")

    target = pkg_dir / module_name
    target.write_bytes(target.read_bytes() + b"\n# dirty edit\n")
    modified = _finalize_tree_digest(tmp_path, monkeypatch, pkg_dir, "edited")

    assert modified != baseline
    assert len(modified) == 64


def test_producer_source_tree_hash_includes_new_module_and_excludes_tests_pycache_hidden(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    pkg_dir = _copy_package_tree(tmp_path / "pkg")
    baseline = _finalize_tree_digest(tmp_path, monkeypatch, pkg_dir, "base")

    (pkg_dir / "tests" / "test_extra_ignored.py").write_text("x = 1\n", encoding="utf-8")
    pycache_dir = pkg_dir / "__pycache__"
    pycache_dir.mkdir(exist_ok=True)
    (pycache_dir / "ignored.py").write_text("x = 2\n", encoding="utf-8")
    (pkg_dir / ".hidden_scratch.py").write_text("x = 3\n", encoding="utf-8")
    hidden_dir = pkg_dir / ".hidden_pkg"
    hidden_dir.mkdir(exist_ok=True)
    (hidden_dir / "ignored_nested.py").write_text("x = 4\n", encoding="utf-8")

    after_excluded = _finalize_tree_digest(tmp_path, monkeypatch, pkg_dir, "excluded")
    assert after_excluded == baseline

    (pkg_dir / "new_runtime_helper.py").write_text("VALUE = 1\n", encoding="utf-8")
    after_added = _finalize_tree_digest(tmp_path, monkeypatch, pkg_dir, "added")
    assert after_added != baseline


def test_producer_source_tree_hash_rejects_symlinks_non_regular_and_empty_dirs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    pkg_dir = _copy_package_tree(tmp_path / "pkg_symlink")
    outside = tmp_path / "outside.py"
    outside.write_text("SECRET = 1\n", encoding="utf-8")
    (pkg_dir / "linked_mod.py").symlink_to(outside)

    with pytest.raises(ValueError, match="PRODUCER_SOURCE_TREE_NON_REGULAR_FILE"):
        _finalize_tree_digest(tmp_path, monkeypatch, pkg_dir, "symlink")

    pkg_dir_nonreg = _copy_package_tree(tmp_path / "pkg_dir_py")
    (pkg_dir_nonreg / "fake_dir.py").mkdir()
    with pytest.raises(ValueError, match="PRODUCER_SOURCE_TREE_NON_REGULAR_FILE"):
        _finalize_tree_digest(tmp_path, monkeypatch, pkg_dir_nonreg, "dir_py")

    empty_dir = tmp_path / "empty_pkg"
    empty_dir.mkdir()
    with pytest.raises(ValueError, match="PRODUCER_SOURCE_TREE_EMPTY"):
        _finalize_tree_digest(tmp_path, monkeypatch, empty_dir, "empty")


def test_producer_source_tree_hash_propagates_nested_scandir_failure_with_readable_sibling(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    pkg_dir = tmp_path / "pkg_unreadable_nested"
    pkg_dir.mkdir()
    (pkg_dir / "readable_sibling.py").write_text("VALUE = 1\n", encoding="utf-8")
    nested_pkg = pkg_dir / "nested_pkg"
    nested_pkg.mkdir()
    (nested_pkg / "hidden_inside.py").write_text("VALUE = 2\n", encoding="utf-8")

    real_scandir = os.scandir

    def failing_scandir(path: os.PathLike[str] | str = "."):
        if Path(path) == nested_pkg:
            raise PermissionError(errno.EACCES, "Permission denied", str(nested_pkg))
        return real_scandir(path)

    monkeypatch.setattr(provenance_module.os, "scandir", failing_scandir)
    with pytest.raises(
        ValueError, match="PRODUCER_SOURCE_TREE_TRAVERSAL_FAILED:nested_pkg"
    ):
        _finalize_tree_digest(tmp_path, monkeypatch, pkg_dir, "unreadable_nested")


def test_producer_source_tree_hash_rejects_non_excluded_symlink_package_dir_without_following(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    pkg_dir = _copy_package_tree(tmp_path / "pkg_symlink_dir")
    outside_pkg = tmp_path / "outside_subpkg"
    outside_pkg.mkdir()
    (outside_pkg / "__init__.py").write_text("SECRET = 1\n", encoding="utf-8")
    linked_subpkg = pkg_dir / "linked_subpkg"
    linked_subpkg.symlink_to(outside_pkg, target_is_directory=True)

    scanned_paths: list[Path] = []
    real_scandir = os.scandir

    def spy_scandir(path: os.PathLike[str] | str = "."):
        scanned_paths.append(Path(path))
        return real_scandir(path)

    monkeypatch.setattr(provenance_module.os, "scandir", spy_scandir)
    with pytest.raises(
        ValueError, match="PRODUCER_SOURCE_TREE_SYMLINK_DIR:linked_subpkg"
    ):
        _finalize_tree_digest(tmp_path, monkeypatch, pkg_dir, "symlink_dir")

    assert linked_subpkg not in scanned_paths
    assert outside_pkg not in scanned_paths


def test_producer_source_tree_hash_framing_prevents_boundary_ambiguity(tmp_path: Path):
    pkg_a = tmp_path / "pkg_a"
    pkg_b = tmp_path / "pkg_b"
    pkg_a.mkdir()
    pkg_b.mkdir()
    (pkg_a / "a.py").write_bytes(b"123")
    (pkg_a / "b.py").write_bytes(b"45")
    (pkg_b / "a.py").write_bytes(b"123\x00b.py\x0045")
    (pkg_b / "b.py").write_bytes(b"")

    assert provenance_module._producer_source_tree_sha256(
        pkg_a
    ) != provenance_module._producer_source_tree_sha256(pkg_b)


def _write_tampered_receipt_tree_sha(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    tree_sha: object,
) -> tuple[object, str]:
    paths, spec, session = _make_v2_generation_and_session(tmp_path, monkeypatch)
    receipt = provenance_module.finalize_generation_receipt(
        paths,
        spec,
        session,
        revision=1,
        execution_authorization_ref="auth-hex-check",
    )
    payload = asdict(receipt)
    payload["producer_source_tree_sha256"] = tree_sha
    raw = canonical_json(payload).encode()
    digest = hashlib.sha256(raw).hexdigest()
    receipt_path = paths.root / "provenance" / "receipts" / f"{digest}.json"
    receipt_path.write_bytes(raw)
    return paths, digest


@pytest.mark.parametrize(
    "bad_tree_sha",
    [
        "Z" * 64,
        "A" * 64,
        "a" * 63,
        "a" * 65,
        "0" * 63 + "F",
        12345,
        None,
    ],
)
def test_verify_receipt_and_attestation_reject_invalid_producer_tree_sha(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, bad_tree_sha: object
):
    paths, receipt_sha = _write_tampered_receipt_tree_sha(
        tmp_path, monkeypatch, bad_tree_sha
    )
    with pytest.raises(ValueError, match="PROVENANCE_ARTIFACT_DIGEST_MISMATCH"):
        provenance_module._verify_generation_receipt(paths, receipt_sha)
    with pytest.raises(ValueError, match="PROVENANCE_ARTIFACT_DIGEST_MISMATCH"):
        provenance_module.write_generation_review_attestation(
            paths,
            receipt_sha,
            reviewer_identity="reviewer-hex",
            finding="should fail closed on malformed tree sha",
        )


def test_verify_receipt_preserves_compatibility_with_valid_lowercase_hex_tree_sha(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    historical_tree_sha = "0123456789abcdef" * 4
    paths, receipt_sha = _write_tampered_receipt_tree_sha(
        tmp_path, monkeypatch, historical_tree_sha
    )
    verified = provenance_module._verify_generation_receipt(paths, receipt_sha)
    assert verified.receipt["producer_source_tree_sha256"] == historical_tree_sha
    att_sha = provenance_module.write_generation_review_attestation(
        paths,
        receipt_sha,
        reviewer_identity="reviewer-compat",
        finding="valid historical lowercase hex tree sha",
    )
    assert len(att_sha) == 64


def test_producer_source_sha_bounds_git_timeout_and_handles_hung_child(
    monkeypatch: pytest.MonkeyPatch,
):
    import subprocess
    import sys
    import time

    seen_timeouts: list[object] = []
    real_run = subprocess.run

    def spy_run(cmd, *args, **kwargs):
        seen_timeouts.append(kwargs.get("timeout"))
        return real_run(cmd, *args, **kwargs)

    monkeypatch.setattr(provenance_module.subprocess, "run", spy_run)
    revision = provenance_module._producer_source_sha()
    assert len(revision) == 40
    assert seen_timeouts == [10.0]

    # Slow valid work within small test budget succeeds
    monkeypatch.setattr(provenance_module, "_GIT_REVISION_TIMEOUT_SECONDS", 0.5)
    monkeypatch.setattr(
        provenance_module.subprocess,
        "run",
        lambda cmd, *a, **k: real_run(
            [sys.executable, "-c", f"import time; time.sleep(0.03); print({'a' * 40!r})"],
            check=True, capture_output=True, text=True, timeout=k.get("timeout"),
        ),
    )
    assert provenance_module._producer_source_sha() == "a" * 40

    # Hung synthetic child fails closed with PRODUCER_SOURCE_REVISION_UNAVAILABLE
    monkeypatch.setattr(provenance_module, "_GIT_REVISION_TIMEOUT_SECONDS", 0.05)
    monkeypatch.setattr(
        provenance_module.subprocess,
        "run",
        lambda cmd, *a, **k: real_run(
            [sys.executable, "-c", "import time; time.sleep(2)"],
            check=True, capture_output=True, text=True, timeout=k.get("timeout"),
        ),
    )
    started = time.monotonic()
    with pytest.raises(ValueError, match="PRODUCER_SOURCE_REVISION_UNAVAILABLE"):
        provenance_module._producer_source_sha()
    assert time.monotonic() - started < 1.5

    # Direct TimeoutExpired mock also fails closed cleanly
    def raise_timeout(cmd, *a, **k):
        raise subprocess.TimeoutExpired(cmd, k.get("timeout", 10.0))

    monkeypatch.setattr(provenance_module.subprocess, "run", raise_timeout)
    with pytest.raises(ValueError, match="PRODUCER_SOURCE_REVISION_UNAVAILABLE"):
        provenance_module._producer_source_sha()
