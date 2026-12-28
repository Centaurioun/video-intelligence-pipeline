"""Read local CLI paths and validate image reference startup configuration."""

from __future__ import annotations

import json
import os
import re
import stat
from dataclasses import dataclass
from pathlib import Path
from typing import Any


from ._cli_error_contract import StructuredRefusalError


def _cli_path_info(path: Path, code: str) -> os.stat_result | None:
    text = os.fspath(path)
    if "\x00" in text:
        raise StructuredRefusalError(f"{code}_PATH_NUL_REFUSED", details={"target": code})
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise StructuredRefusalError(f"{code}_UNREADABLE", details={"target": code}) from exc
    if stat.S_ISLNK(info.st_mode):
        raise StructuredRefusalError(f"{code}_SYMLINK_REFUSED", details={"target": code})
    return info


def _validate_cli_input_file_nofollow(path: Path, code: str) -> None:
    info = _cli_path_info(path, code)
    if info is None:
        return
    if not stat.S_ISREG(info.st_mode):
        raise StructuredRefusalError(f"{code}_NOT_REGULAR_FILE", details={"target": code})
    if info.st_nlink != 1:
        raise StructuredRefusalError(f"{code}_HARDLINK_REFUSED", details={"target": code})


def _validate_cli_dir_nofollow(path: Path, code: str) -> None:
    info = _cli_path_info(path, code)
    if info is None:
        return
    if not stat.S_ISDIR(info.st_mode):
        raise StructuredRefusalError(f"{code}_NOT_DIRECTORY", details={"target": code})


def _check_startup_file(info: os.stat_result) -> None:
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError("IMAGE_REFERENCE_STARTUP_CONFIG_LINK_OR_TYPE_REFUSED")
    _require_startup_size(info.st_size)


_MAX_STARTUP_BYTES = 1_048_576


def _require_startup_size(size: int) -> None:
    if size > _MAX_STARTUP_BYTES:
        raise ValueError("IMAGE_REFERENCE_STARTUP_CONFIG_TOO_LARGE")


def _read_startup_bytes(startup_path: Path) -> bytes:
    try:
        fd = os.open(startup_path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(fd, "rb") as handle:
            _check_startup_file(os.fstat(handle.fileno()))
            raw_config = handle.read(_MAX_STARTUP_BYTES + 1)
            _require_startup_size(len(raw_config))
    except OSError as exc:
        raise ValueError("IMAGE_REFERENCE_STARTUP_CONFIG_UNAVAILABLE") from exc
    return raw_config


def _startup_schema(config: object) -> tuple[set[str], set[str]]:
    base_fields = {"schema_id", "enabled", "operational_domain"}
    required = base_fields | {
        "manifest_path", "index_root", "expected_attestation_sha256",
        "hybrid_config_path", "image_reference_config_path", "model_profile_path",
    }
    if type(config) is not dict:
        raise ValueError("IMAGE_REFERENCE_STARTUP_CONFIG_INVALID")
    identity = (config.get("schema_id"), config.get("operational_domain"), type(config.get("enabled")))
    if identity != ("vip07.image-reference-cli-startup.v1", "SYNTHETIC_ONLY", bool):
        raise ValueError("IMAGE_REFERENCE_STARTUP_CONFIG_INVALID")
    return base_fields, required


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("IMAGE_REFERENCE_STARTUP_CONFIG_DUPLICATE_KEY")
        result[key] = value
    return result


def _image_config_path() -> Path:
    config_path = os.environ.get("VIP_FVS_IMAGE_REFERENCE_STARTUP_JSON")
    if not config_path:
        raise ValueError("IMAGE_REFERENCE_DISABLED")
    startup_path = Path(config_path)
    _validate_cli_input_file_nofollow(startup_path, "IMAGE_REFERENCE_STARTUP_CONFIG")
    return startup_path


@dataclass(frozen=True)
class ImageStartup:
    manifest: Path
    index_root: Path
    hybrid_config: Path
    reference_config: Path
    attestation: str

    def check_paths(self) -> None:
        _validate_cli_input_file_nofollow(self.manifest, "MANIFEST")
        _validate_cli_dir_nofollow(self.index_root, "INDEX_ROOT")
        _validate_cli_input_file_nofollow(self.hybrid_config, "HYBRID_CONFIG")
        _validate_cli_input_file_nofollow(self.reference_config, "IMAGE_REFERENCE_CONFIG")


def load_image_startup() -> ImageStartup:
    startup_path = _image_config_path()
    raw_config = _read_startup_bytes(startup_path)

    config = _validate_image_startup(json.loads(raw_config, object_pairs_hook=_unique_object))
    startup = ImageStartup(
        manifest=Path(config["manifest_path"]),
        index_root=Path(config["index_root"]),
        hybrid_config=Path(config["hybrid_config_path"]),
        reference_config=Path(config["image_reference_config_path"]),
        attestation=config["expected_attestation_sha256"],
    )
    startup.check_paths()
    if config["model_profile_path"] is not None:
        _validate_cli_input_file_nofollow(Path(config["model_profile_path"]), "MODEL_PROFILE")
        raise ValueError("IMAGE_REFERENCE_PROFILE_OVERRIDE_UNSUPPORTED")
    return startup


def _validate_image_startup(config: dict) -> dict:
    base_fields, required = _startup_schema(config)
    if not config["enabled"]:
        if set(config) != base_fields:
            raise ValueError("IMAGE_REFERENCE_STARTUP_CONFIG_INVALID")
        raise ValueError("IMAGE_REFERENCE_DISABLED")
    if set(config) != required:
        raise ValueError("IMAGE_REFERENCE_STARTUP_CONFIG_INVALID")
    _validate_startup_fields(config, required - base_fields)
    return config


def _validate_startup_fields(config: dict, fields: set[str]) -> None:
    if config["model_profile_path"] is None:
        fields = fields - {"model_profile_path"}
    for key in fields:
        if type(config[key]) is not str or not config[key]:
            raise ValueError("IMAGE_REFERENCE_STARTUP_CONFIG_INVALID")
    _validate_attestation_digest(config["expected_attestation_sha256"])


def _validate_attestation_digest(value: str) -> None:
    if re.fullmatch(r"[0-9a-f]{64}", value) is None:
        raise ValueError("IMAGE_REFERENCE_STARTUP_CONFIG_INVALID")


def _cli_metadata_filter(args: Any):
    from persistent_local_index.search import MetadataFilter

    active_filter = MetadataFilter(
        codec=args.codec, min_width=args.min_width, max_width=args.max_width,
        min_height=args.min_height, max_height=args.max_height,
        stream_index=args.stream_index,
    )
    return active_filter if any(value is not None for value in vars(active_filter).values()) else None


def load_visual_candidates(args: Any):
    from .visual_rag_contracts import read_regular_file_bounded_nofollow
    from .visual_rag_evidence import parse_candidate_lookup_requests

    cands_path = Path(args.candidates_json)
    raw_cands, _ = read_regular_file_bounded_nofollow(
        cands_path,
        allowed_root=cands_path.parent,
        max_bytes=128 * 1024,
    )
    cands = parse_candidate_lookup_requests(json.loads(raw_cands.decode("utf-8")))
    return cands


def _load_preview_authorization(path: Path, *, output_root: Path):
    """Load the exact, digest-bound preview authorization envelope."""
    from .local_preview import PreviewAuthorization
    return PreviewAuthorization.from_json_file(path, expected_output_root=output_root)


def use_discovery(args: Any) -> bool:
    if getattr(args, "response_version", "legacy") == "discovery-v1" or args.command == "similar-multi":
        return True
    if getattr(args, "expand_terminology", False) or getattr(args, "hybrid", False):
        return True
    return bool(os.environ.get("VIP_FVS_ACTIVATION_SLOT"))


def eg2_startup(args: Any, version: str):
    from .trusted_discovery_context import (
        validate_real_eg2_startup_flags,
    )
    return validate_real_eg2_startup_flags(
        model_root=getattr(args, "real_eg2_model_root", None),
        receipt_path=getattr(args, "real_eg2_receipt_json", None),
        expected_receipt_sha256=getattr(args, "expected_real_eg2_receipt_sha256", None),
        representation_version=version,
        precall_binding_path=getattr(args, "real_eg2_precall_binding_json", None),
        expected_precall_binding_sha256=getattr(args, "expected_real_eg2_precall_binding_sha256", None),
    )


def single_preview_binding(synthetic_preflight, admission_bindings):
    from .corpus_admission import CorpusAdmissionError

    if synthetic_preflight is None or admission_bindings is None:
        raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")
    if len(admission_bindings) != 1:
        raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")
    return admission_bindings[0]
