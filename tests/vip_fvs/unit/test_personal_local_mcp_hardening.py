"""Hardening tests for MCP config/argument validation and personal library registry."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import sqlite3
from unittest.mock import patch

import pytest

from vip_fvs.mcp_server import _build_server, _valid_arguments
from vip_fvs.personal_library_registry import PersonalLibraryRegistry, RegistryError


class TestMcpArgumentBounds:
    def test_query_within_1024_utf8_bytes_allowed(self) -> None:
        assert _valid_arguments("search", {"query": "a" * 1024}) is True
        # 512 2-byte UTF-8 characters == 1024 bytes
        assert _valid_arguments("search", {"query": "é" * 512}) is True

    def test_oversized_query_rejected(self) -> None:
        assert _valid_arguments("search", {"query": "a" * 1025}) is False
        # 513 2-byte UTF-8 characters == 1026 bytes (> 1024)
        assert _valid_arguments("search", {"query": "é" * 513}) is False

    @pytest.mark.parametrize(
        "tool_name,key,extra",
        [
            ("library_status", "library_id", {}),
            ("library_search", "library_id", {"query": "ok", "top_k": 5}),
            ("candidate_detail", "candidate_ref", {}),
            ("similarity", "candidate_ref", {"mode": "MOMENT"}),
            ("search_by_image", "reference_id", {}),
            ("search_by_video", "reference_id", {}),
        ],
    )
    def test_oversized_id_rejected(self, tool_name: str, key: str, extra: dict) -> None:
        assert _valid_arguments(tool_name, {key: "x" * 256, **extra}) is True
        assert _valid_arguments(tool_name, {key: "x" * 257, **extra}) is False


class TestMcpConfigNofollow:
    @pytest.mark.parametrize(
        "attr_name",
        [
            "video_config_json",
            "hybrid_config_json",
            "visual_rag_config_json",
            "image_reference_config_json",
        ],
    )
    def test_symlinked_config_file_rejected(self, tmp_path: Path, attr_name: str) -> None:
        manifest = tmp_path / "manifest.json"
        manifest.write_text("{}", encoding="utf-8")
        index_root = tmp_path / "index"
        index_root.mkdir()
        target = tmp_path / "real_config.json"
        target.write_text("{}", encoding="utf-8")
        link = tmp_path / "link_config.json"
        link.symlink_to(target)

        ns_kwargs = {
            "manifest": str(manifest),
            "index_root": str(index_root),
            "fake_embedder": True,
            "model_profile_json": None,
            "source_manifest_json": [],
            "video_config_json": None,
            "hybrid_config_json": None,
            "visual_rag_config_json": None,
            "image_reference_config_json": None,
        }
        ns_kwargs[attr_name] = str(link)
        args = argparse.Namespace(**ns_kwargs)

        with patch("vip_fvs.cli._product_runtime") as mock_runtime:
            mock_runtime.return_value = (object(), None)
            with pytest.raises(ValueError):
                _build_server(args)


class TestPersonalLibraryRegistryHardening:
    def test_symlinked_registry_db_rejected(self, tmp_path: Path) -> None:
        real_db = tmp_path / "real.sqlite"
        conn = sqlite3.connect(real_db)
        conn.close()
        os.chmod(real_db, 0o600)
        link_db = tmp_path / "link.sqlite"
        link_db.symlink_to(real_db)

        with pytest.raises(RegistryError):
            PersonalLibraryRegistry(link_db)

    def test_world_readable_registry_db_rejected(self, tmp_path: Path) -> None:
        db_path = tmp_path / "open.sqlite"
        conn = sqlite3.connect(db_path)
        conn.close()
        os.chmod(db_path, 0o644)

        with pytest.raises(RegistryError):
            PersonalLibraryRegistry(db_path)

    def test_private_regular_registry_db_allowed(self, tmp_path: Path) -> None:
        db_path = tmp_path / "private.sqlite"
        reg = PersonalLibraryRegistry(db_path)
        try:
            assert db_path.exists()
        finally:
            reg.close()
