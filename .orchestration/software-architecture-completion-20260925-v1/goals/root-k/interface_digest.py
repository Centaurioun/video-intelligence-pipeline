#!/usr/bin/env python3
"""Deterministic K public-interface digest for the Root-L dependency contract.

Root L must be able to detect a stale or mismatched K operational substrate.
This tool derives a reproducible digest from the *interface surface* of the K
operational subsystem rather than from file bytes, so that comment-only or
formatting-only churn cannot silently invalidate L's binding, while any real
change to a public symbol, signature, enum value, or persisted schema does.

Usage (from the repository root):

    PYTHONPATH=src:experiments .venv/bin/python \
        .orchestration/software-architecture-completion-20260925-v1/goals/root-k/interface_digest.py

Emit `--json` to write the canonical JSON next to this file.
"""
from __future__ import annotations

import dataclasses
import enum
import hashlib
import importlib
import inspect
import json
import sys
from pathlib import Path

# (module, exported_public_names) -- the exact K operational interface surface.
K_INTERFACE_SURFACE: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "persistent_local_index.storage",
        ("SCHEMA_SQL", "GenerationPaths", "generation_paths", "connect_db", "WriterLock",
         "append_source_segment"),
    ),
    (
        "persistent_local_index.indexer",
        ("GenerationSpec", "IndexSummary", "SourceIndexResult", "index_one_source", "index_inputs"),
    ),
    (
        "persistent_local_index.search",
        ("SampleMeta", "SearchHit", "exact_top_k", "exact_top_k_indexed", "query_generation", "pts_instant"),
    ),
    (
        "vip_fvs.retrieval_adapter",
        ("IndexResult", "SearchResult", "RetrievalResult", "index_source", "search_index", "retrieve",
         "fake_image_embedder", "fake_text_embedder", "fake_semantic_space"),
    ),
    (
        "vip_fvs.local_semantic",
        ("CheckedLocalSemanticRuntime", "LocalSemanticIndexResult", "LocalSemanticSearchResult",
         "LocalSemanticResult", "LocalSemanticRuntimeError", "checked_runtime", "build_local_semantic_runtime",
         "fake_runtime", "index_local_semantic", "search_local_semantic", "retrieve_local_semantic",
         "run_local_semantic"),
    ),
    (
        "vip_fvs.source_adapter",
        ("SourceBinding", "inventory_source", "order_source_bindings", "source_binding_order_key",
         "recheck_source_policy"),
    ),
    (
        "vip_fvs.coordinator",
        ("MultiSourceRequest", "MultiSourceSourceResult", "MultiSourceHit", "MultiSourceResult",
         "run_multi_source"),
    ),
)

# Persisted/emitted wire contracts L depends on.
K_WIRE_SCHEMAS: tuple[tuple[str, str], ...] = (
    ("multisource_result.schema", "vip_fvs.multisource_result.v1"),
    ("source_locations.revision_column", "source_revision_id"),
    ("hit.semantic_timestamp_status", "CANDIDATE_ONLY"),
    ("multisource_result.semantic_timestamps", "CANDIDATE_ONLY"),
)


def _annotation_text(annotation: object) -> str:
    if annotation is inspect.Parameter.empty:
        return ""
    if isinstance(annotation, str):
        return annotation
    return getattr(annotation, "__name__", None) or str(annotation)


def _signature_text(obj: object) -> str:
    try:
        sig = inspect.signature(obj)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return ""
    parts = []
    for name, param in sig.parameters.items():
        kind = param.kind.name
        ann = _annotation_text(param.annotation)
        default = "" if param.default is inspect.Parameter.empty else f"={param.default!r}"
        parts.append(f"{name}:{kind}:{ann}{default}")
    ret = _annotation_text(sig.return_annotation)
    return "(" + ",".join(parts) + f")->{ret}"


def _dataclass_fields(obj: object) -> list[str] | None:
    if not (inspect.isclass(obj) and dataclasses.is_dataclass(obj)):
        return None
    fields = []
    for field in dataclasses.fields(obj):  # type: ignore[arg-type]
        default = "" if field.default is dataclasses.MISSING else f"={field.default!r}"
        fields.append(f"{field.name}:{_annotation_text(field.type)}{default}")
    return fields


def _symbol_descriptor(obj: object) -> dict[str, object]:
    descriptor: dict[str, object] = {"kind": type(obj).__name__}
    if isinstance(obj, type) and issubclass(obj, enum.Enum):
        descriptor["kind"] = "Enum"
        descriptor["members"] = sorted(member.name for member in obj)
        return descriptor
    if inspect.isclass(obj):
        descriptor["kind"] = "Enum" if issubclass(obj, enum.Enum) else "class"
        fields = _dataclass_fields(obj)
        if fields is not None:
            descriptor["dataclass_fields"] = fields
        descriptor["public_methods"] = sorted(
            name for name, _ in inspect.getmembers(obj, predicate=inspect.isfunction)
            if not name.startswith("_")
        )
        return descriptor
    if callable(obj):
        descriptor["kind"] = "callable"
        descriptor["signature"] = _signature_text(obj)
        return descriptor
    if isinstance(obj, str):
        descriptor["kind"] = "str"
        descriptor["digest"] = hashlib.sha256(obj.encode("utf-8")).hexdigest()
        descriptor["length"] = len(obj)
        return descriptor
    descriptor["kind"] = type(obj).__name__
    descriptor["repr_digest"] = hashlib.sha256(repr(obj).encode("utf-8")).hexdigest()
    return descriptor


def build_digest() -> dict[str, object]:
    modules: dict[str, object] = {}
    for module_name, names in K_INTERFACE_SURFACE:
        module = importlib.import_module(module_name)
        entries: dict[str, object] = {}
        for name in names:
            if name == "SCHEMA_SQL":
                schema = getattr(module, name)
                entries[name] = {
                    "kind": "str",
                    "digest": hashlib.sha256(schema.encode("utf-8")).hexdigest(),
                    "length": len(schema),
                }
                continue
            if not hasattr(module, name):
                entries[name] = {"kind": "MISSING"}
                continue
            entries[name] = _symbol_descriptor(getattr(module, name))
        modules[module_name] = entries

    payload = {
        "schema": "root-k.public-interface-digest.v1",
        "root_id": "root-k-semantic-multisource-operational-closure",
        "program_id": "software-architecture-completion-20260925-v1",
        "python": f"{sys.version_info.major}.{sys.version_info.minor}",
        "modules": modules,
        "wire_schemas": dict(K_WIRE_SCHEMAS),
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    payload["digest_algorithm"] = "sha256(canonical-json of everything except this field)"
    payload["K_PUBLIC_INTERFACE_DIGEST"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return payload


def main() -> int:
    payload = build_digest()
    missing = sorted(
        f"{module}.{name}"
        for module, entries in payload["modules"].items()  # type: ignore[union-attr]
        for name, descriptor in entries.items()  # type: ignore[union-attr]
        if descriptor.get("kind") == "MISSING"
    )
    if "--json" in sys.argv:
        target = Path(__file__).with_name("interface_digest.json")
        target.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(f"wrote {target}")
    print(f"K_PUBLIC_INTERFACE_DIGEST={payload['K_PUBLIC_INTERFACE_DIGEST']}")
    if missing:
        print("MISSING_SYMBOLS=" + ",".join(missing))
        return 1
    print("MISSING_SYMBOLS=none")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
