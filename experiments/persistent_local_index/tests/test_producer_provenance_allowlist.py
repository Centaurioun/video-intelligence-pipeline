"""Contract and unit tests for OT-2026-012 producer provenance allowlist and hex validation."""
from __future__ import annotations

import ast
import hashlib
import shutil
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path
from types import SimpleNamespace

import pytest
from persistent_local_index import generation_provenance as provenance_module
from persistent_local_index.model_space import build_generation_spec, canonical_json
from persistent_local_index.storage import (
    _V2_WRITE_PERMIT,
    connect_db,
    open_or_create_generation,
)

from conftest import make_spec

_PACKAGE_ROOT = Path(provenance_module.__file__).resolve().parent


def _sibling_modules_from_import(node: ast.Import) -> set[str]:
    prefix = "persistent_local_index."
    return {
        f"{alias.name.removeprefix(prefix).split('.')[0]}.py"
        for alias in node.names
        if alias.name.startswith(prefix)
    }


def _absolute_sibling_modules(module: str, names: list[ast.alias]) -> set[str]:
    if module == "persistent_local_index":
        return {f"{alias.name}.py" for alias in names}
    if module.startswith("persistent_local_index."):
        return {f"{module.removeprefix('persistent_local_index.').split('.')[0]}.py"}
    return set()


def _sibling_modules_from_import_from(node: ast.ImportFrom) -> set[str]:
    module = node.module or ""
    if node.level == 1:
        return {f"{module.split('.')[0]}.py"} if module else {f"{alias.name}.py" for alias in node.names}
    if node.level == 0:
        return _absolute_sibling_modules(module, node.names)
    return set()


def _sibling_modules_from_node(node: ast.AST) -> set[str]:
    if isinstance(node, ast.Import):
        return _sibling_modules_from_import(node)
    if isinstance(node, ast.ImportFrom):
        return _sibling_modules_from_import_from(node)
    return set()


def _imported_sibling_modules(source_path: Path) -> set[str]:
    tree = ast.parse(source_path.read_text(encoding="utf-8"), filename=str(source_path))
    imported: set[str] = set()
    for node in ast.walk(tree):
        imported.update(_sibling_modules_from_node(node))
    return imported


@pytest.fixture()
def staged_producer_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    staged_dir = tmp_path / "producer_sources"
    staged_dir.mkdir()
    for name in provenance_module.PRODUCER_SOURCE_FILES:
        shutil.copy2(_PACKAGE_ROOT / name, staged_dir / name)
    monkeypatch.setattr(provenance_module, "_PRODUCER_SOURCE_DIR", staged_dir)
    return staged_dir


@pytest.fixture()
def v2_provenance_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    spec = build_generation_spec(
        make_spec().space, schema_version=2, provenance_contract_version=1
    )
    index_root = tmp_path / "v2-index"
    paths = open_or_create_generation(
        index_root, spec, _v2_write_permit=_V2_WRITE_PERMIT
    )
    (index_root / "generations" / ".creation.lock").touch()
    conn = connect_db(paths, _v2_write_permit=_V2_WRITE_PERMIT)
    try:
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchall()
    finally:
        conn.close()

    space = spec.space
    session = SimpleNamespace(
        profile=SimpleNamespace(
            model_id=space.model_identity,
            frozen_revision=space.frozen_revision,
            weights_sha256=space.weights_sha256,
            processor_digest=space.processor_digest,
            image_preprocessing_digest=space.image_preprocessing_digest,
        ),
        runtime_identity="synthetic-provenance-test-runtime/v1",
        device="cpu",
    )
    monkeypatch.setattr(
        provenance_module, "authentic_session_matches_space", lambda s, _sp: s is session
    )
    return paths, spec, session


def _write_receipt_with_tree_sha(paths, spec, session, tree_sha: str) -> str:
    receipt = provenance_module.finalize_generation_receipt(
        paths, spec, session, revision=1, execution_authorization_ref="hex-test-ref",
    )
    payload = asdict(receipt)
    payload["producer_source_tree_sha256"] = tree_sha
    raw = canonical_json(payload).encode()
    digest = hashlib.sha256(raw).hexdigest()
    (paths.root / "provenance" / "receipts" / f"{digest}.json").write_bytes(raw)
    return digest


def _break_missing_file(staged_dir: Path) -> str:
    (staged_dir / "media.py").unlink()
    return "media.py"


def _break_symlink_file(staged_dir: Path) -> str:
    external = staged_dir.parent / "external_local_model.py"
    external.write_text("# external target\n", encoding="utf-8")
    target = staged_dir / "local_model.py"
    target.unlink()
    target.symlink_to(external)
    return "local_model.py"


def _break_directory_file(staged_dir: Path) -> str:
    target = staged_dir / "embedding.py"
    target.unlink()
    target.mkdir()
    return "embedding.py"


def test_producer_source_files_lists_all_twelve_modules_sorted():
    expected = (
        "__init__.py",
        "cli.py",
        "embedding.py",
        "generation_provenance.py",
        "indexer.py",
        "local_model.py",
        "media.py",
        "model_profile.py",
        "model_space.py",
        "search.py",
        "siglip2_native.py",
        "storage.py",
    )
    assert provenance_module.PRODUCER_SOURCE_FILES == expected
    assert provenance_module.PRODUCER_SOURCE_FILES == tuple(
        sorted(provenance_module.PRODUCER_SOURCE_FILES)
    )
    disk_modules = tuple(sorted(path.name for path in _PACKAGE_ROOT.glob("*.py")))
    assert provenance_module.PRODUCER_SOURCE_FILES == disk_modules


def test_producer_source_files_ast_import_completeness():
    allowlist = set(provenance_module.PRODUCER_SOURCE_FILES)
    missing: list[tuple[str, str]] = []
    for filename in provenance_module.PRODUCER_SOURCE_FILES:
        imported = _imported_sibling_modules(_PACKAGE_ROOT / filename)
        missing.extend((filename, dep) for dep in sorted(imported - allowlist))
    assert missing == [], f"Imported sibling modules missing from PRODUCER_SOURCE_FILES: {missing}"


def test_ast_import_collector_detects_absolute_relative_and_lazy_imports(tmp_path: Path):
    sample = tmp_path / "sample_module.py"
    sample.write_text(
        "import persistent_local_index.media\n"
        "from persistent_local_index import storage\n"
        "from persistent_local_index.embedding import embed_images\n"
        "from . import model_space\n"
        "def lazy() -> None:\n"
        "    from .local_model import open_local_model\n",
        encoding="utf-8",
    )
    assert _imported_sibling_modules(sample) == {
        "media.py",
        "storage.py",
        "embedding.py",
        "model_space.py",
        "local_model.py",
    }


@pytest.mark.parametrize(
    "module_name",
    ["media.py", "local_model.py", "model_profile.py", "embedding.py"],
)
def test_finalize_receipt_detects_edits_to_previously_omitted_modules(
    staged_producer_dir: Path, v2_provenance_env, module_name: str,
):
    paths, spec, session = v2_provenance_env

    before = provenance_module.finalize_generation_receipt(
        paths, spec, session, revision=1, execution_authorization_ref="edit-before",
    )
    target = staged_producer_dir / module_name
    target.write_bytes(target.read_bytes() + b"\n# provenance edit test\n")
    after = provenance_module.finalize_generation_receipt(
        paths, spec, session, revision=2, execution_authorization_ref="edit-after",
    )

    assert before.producer_source_tree_sha256 != after.producer_source_tree_sha256
    assert provenance_module._is_lowercase_hex(after.producer_source_tree_sha256)


@pytest.mark.parametrize(
    ("case_name", "mutator"),
    [
        ("missing-file", _break_missing_file),
        ("symlink-file", _break_symlink_file),
        ("non-regular-file", _break_directory_file),
    ],
)
def test_finalize_receipt_fails_closed_on_invalid_producer_file(
    staged_producer_dir: Path,
    v2_provenance_env,
    case_name: str,
    mutator: Callable[[Path], str],
):
    broken_name = mutator(staged_producer_dir)
    paths, spec, session = v2_provenance_env

    with pytest.raises(ValueError, match=f"PRODUCER_SOURCE_FILE_INVALID:{broken_name}"):
        provenance_module.finalize_generation_receipt(
            paths, spec, session, revision=1, execution_authorization_ref=case_name,
        )


@pytest.mark.parametrize(
    "bad_tree_sha",
    ["Z" * 64, "A" * 64, "a" * 63, "a" * 65, "g" * 64, ""],
)
def test_verify_and_attest_reject_invalid_producer_source_tree_sha256(
    v2_provenance_env, bad_tree_sha: str,
):
    paths, spec, session = v2_provenance_env
    forged_digest = _write_receipt_with_tree_sha(paths, spec, session, bad_tree_sha)

    with pytest.raises(ValueError, match="PROVENANCE_ARTIFACT_DIGEST_MISMATCH"):
        provenance_module._verify_generation_receipt(paths, forged_digest)

    with pytest.raises(ValueError, match="PROVENANCE_ARTIFACT_DIGEST_MISMATCH"):
        provenance_module.write_generation_review_attestation(
            paths, forged_digest, reviewer_identity="reviewer-hex", finding="should fail",
        )


def test_verify_accepts_existing_valid_lowercase_hex_producer_source_tree_sha256(
    v2_provenance_env,
):
    paths, spec, session = v2_provenance_env
    legacy_tree_sha = "0123456789abcdef" * 4
    receipt_digest = _write_receipt_with_tree_sha(paths, spec, session, legacy_tree_sha)

    verified = provenance_module._verify_generation_receipt(paths, receipt_digest)
    assert verified.receipt["producer_source_tree_sha256"] == legacy_tree_sha

    att_sha = provenance_module.write_generation_review_attestation(
        paths, receipt_digest, reviewer_identity="reviewer-hex", finding="legacy valid hex",
    )
    assert provenance_module._is_lowercase_hex(att_sha)
