"""Read-only library and operator projections over trusted local state."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any, Mapping

from .collections import CollectionStore


def load_synthetic_recovery_startup(context: object, config_path: str | Path | None) -> dict[str, Any] | None:
    """Load and fully preflight an optional, process-startup-only synthetic recovery grant."""
    if not config_path:
        return None
    try:
        from .cli import _validate_cli_input_file_nofollow
        from .corpus_admission import AdmissionBinding
        from .multi_source_index import _preflight_batch, _preflight_source_bytes
        from .multi_source_lifecycle import plan_multi_source_reconciliation
        from .multi_source_recovery import _canonical
        from .source_adapter import _read_regular_file_bytes, load_multi_source_manifest

        def read_json(path: Path) -> Any:
            _validate_cli_input_file_nofollow(path, "SYNTHETIC_RECOVERY_CONFIG")
            return json.loads(
                _read_regular_file_bytes(path, code_prefix="SYNTHETIC_RECOVERY_CONFIG").decode("utf-8"),
                object_pairs_hook=_unique_json_object,
                parse_constant=lambda token: (_ for _ in ()).throw(ValueError(token)),
            )

        config_file = Path(config_path)
        config = read_json(config_file)
        required = {"previous_manifest", "journal_path", "permitted_output_root", "attestation_paths", "binding_paths"}
        if type(config) is not dict or set(config) != required:
            return None
        index_root = Path(context.index_root).resolve(strict=True)
        output_root = Path(config["permitted_output_root"])
        if not output_root.is_absolute() or output_root.resolve(strict=True) != index_root:
            return None
        journal_path = Path(config["journal_path"])
        if (not journal_path.is_absolute() or ".." in journal_path.parts
                or journal_path.name != "multi-source-recovery.json"
                or journal_path.parent.resolve(strict=True) != index_root):
            return None
        if journal_path.exists() or journal_path.is_symlink():
            _validate_cli_input_file_nofollow(journal_path, "SYNTHETIC_RECOVERY_JOURNAL")
        previous_path = Path(config["previous_manifest"])
        if not previous_path.is_absolute():
            return None
        previous_manifest = load_multi_source_manifest(previous_path)
        current_manifest = context.manifest
        attest_paths = config["attestation_paths"]
        binding_paths = config["binding_paths"]
        if (not isinstance(attest_paths, list) or not attest_paths
                or not isinstance(binding_paths, list) or len(attest_paths) != len(binding_paths)
                or len(binding_paths) != len(current_manifest.entries)):
            return None
        attestations = tuple(read_json(Path(path)) for path in attest_paths)
        bindings = tuple(AdmissionBinding(**read_json(Path(path))) for path in binding_paths)
        expected = tuple((e.revision_id, e.source_sha256, str(e.source_path)) for e in current_manifest.entries)
        actual = tuple((b.revision_id, b.source_sha256, b.locator) for b in bindings)
        if actual != expected or any(not isinstance(a, Mapping) for a in attestations):
            return None
        plan = plan_multi_source_reconciliation(previous_manifest, current_manifest)
        body = [{"locator": op.locator, "kind": op.kind,
                 "old_revision": getattr(op.previous_entry, "revision_id", None),
                 "old_digest": getattr(op.previous_entry, "source_sha256", None),
                 "new_revision": getattr(op.current_entry, "revision_id", None),
                 "new_digest": getattr(op.current_entry, "source_sha256", None)}
                for op in plan.operations]
        plan_digest = hashlib.sha256(_canonical(body)).hexdigest()
        _preflight_batch(
            current_manifest.entries, attestations=attestations,
            authorizations=tuple(binding.authorization for binding in bindings),
            operation="multi-source-reconcile", output_root=index_root,
            manifest_digest=current_manifest.manifest_digest, plan_digest=plan_digest,
            schema_version=getattr(current_manifest, "schema_version", None),
        )
        allowed = frozenset(actual)

        def authorize_source(entry: Any) -> bool:
            return (entry.revision_id, entry.source_sha256, str(entry.source_path)) in allowed

        _preflight_source_bytes(current_manifest.entries, authorize_source)
        return {"previous_manifest": previous_manifest, "journal_path": journal_path,
                "attestations": attestations,
                "authorizations": tuple(binding.authorization for binding in bindings),
                "authorize_source": authorize_source}
    except (OSError, TypeError, ValueError, RuntimeError, KeyError):
        return None


def _unique_json_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value: dict[str, Any] = {}
    for key, item in pairs:
        if key in value:
            raise ValueError("duplicate JSON key")
        value[key] = item
    return value


class DesktopWorkspace:
    def __init__(self, context: object, collections_path: str | Path,
                 recovery_startup: dict[str, Any] | None = None, *,
                 window_reference_verifier: object | None = None) -> None:
        self.context = context
        self.collections = CollectionStore(
            collections_path, window_reference_verifier=window_reference_verifier,
        )
        self.recovery_startup = recovery_startup

    def close(self) -> None:
        self.collections.close()

    def _occurrence_id(self, entry: object) -> str | None:
        if (getattr(entry, "occurrence_id", None) is not None
                and getattr(entry, "occurrence_identity_state", None) == "VERIFIED"):
            return entry.occurrence_id
        from .source_adapter import MULTI_SOURCE_MANIFEST_V1_SCHEMA, MultiSourceManifest, resolve_manifest_occurrence_ids
        manifest = self.context.manifest
        try:
            single = MultiSourceManifest(
                (entry,),
                getattr(manifest, "manifest_digest", ""),
                getattr(manifest, "schema_version", MULTI_SOURCE_MANIFEST_V1_SCHEMA),
            )
            return resolve_manifest_occurrence_ids(
                single,
                inventory_payloads=getattr(self.context, "inventory_payloads", ()),
                source_manifest_paths=getattr(self.context, "source_manifest_paths", ()),
                allowed_root=getattr(self.context, "allowed_inventory_root", None),
            ).get((entry.revision_id, str(entry.source_path)))
        except (OSError, TypeError, ValueError):
            return None

    def _resolved_manifest_occurrences(self) -> tuple[list[str | None], dict[str, int]]:
        resolved: list[str | None] = []
        counts: dict[str, int] = {}
        for entry in self.context.manifest.entries:
            occ_id = self._occurrence_id(entry)
            resolved.append(occ_id)
            if type(occ_id) is str and occ_id:
                counts[occ_id] = counts.get(occ_id, 0) + 1
        return resolved, counts

    def _index_binding(self) -> dict[str, str] | None:
        try:
            from .multi_source_index import _read_manifest_binding
            return _read_manifest_binding(self.context.index_root)
        except (OSError, ValueError):
            return None

    def _index_state(self, entry: object) -> tuple[str, str | None, str | None]:
        binding = self._index_binding()
        if binding is None:
            return "UNVERIFIED", None, None
        if binding.get("manifest_digest") != self.context.manifest.manifest_digest:
            return "STALE", binding.get("generation_id"), binding.get("space_id")
        try:
            spec = self.context.engine.build_generation_spec(self.context.semantic_space)
        except Exception:
            return "UNVERIFIED", binding.get("generation_id"), binding.get("space_id")
        if binding.get("generation_id") != spec.generation_id or binding.get("space_id") != spec.space_id:
            return "INCOMPATIBLE", binding.get("generation_id"), binding.get("space_id")
        return "INDEXED", spec.generation_id, spec.space_id

    @staticmethod
    def _source_available(entry: object) -> bool:
        source_path = getattr(entry, "source_path", None)
        if not isinstance(source_path, (str, Path)):
            return False
        try:
            from .source_adapter import _stream_source_sha256_nofollow
            digest, _ = _stream_source_sha256_nofollow(source_path)
            return digest == entry.source_sha256
        except (OSError, RuntimeError, ValueError, TypeError, AttributeError):
            return False

    def library(self, *, limit: int = 50, offset: int = 0) -> dict[str, Any]:
        if type(limit) is not int or not 1 <= limit <= 100 or type(offset) is not int or offset < 0:
            raise ValueError("COLLECTION_PAGE_INVALID")
        sources = []
        manifest_entries = self.context.manifest.entries
        known_entry_count = len(manifest_entries)
        resolved_all, occurrence_counts = self._resolved_manifest_occurrences()
        entries = manifest_entries[offset:offset + limit]
        resolved_page = resolved_all[offset:offset + limit]
        for entry, resolved_occ in zip(entries, resolved_page):
            state, generation, space = self._index_state(entry)
            available = self._source_available(entry)
            preview_state = "NOT_OBSERVED"
            if self.context.preview_cache_root is not None:
                try:
                    from .preview_catalog import resolve_cached_preview
                    disposition, _, _ = resolve_cached_preview(
                        self.context.preview_cache_root,
                        source_revision_id=entry.revision_id,
                        stream_index=entry.selected_stream_index,
                        kind="CONTACT_SHEET",
                    )
                    preview_state = "AVAILABLE" if disposition.value == "ADMITTED" else "UNAVAILABLE"
                except (OSError, ValueError, TypeError):
                    preview_state = "UNAVAILABLE"
            if type(resolved_occ) is str and resolved_occ:
                occurrence_id = resolved_occ
                occurrence_identity_state = (
                    "AMBIGUOUS" if occurrence_counts.get(resolved_occ, 0) > 1 else "VERIFIED"
                )
            else:
                occurrence_id = entry.occurrence_id
                occurrence_identity_state = entry.occurrence_identity_state
            sources.append({
                "occurrence_id": occurrence_id,
                "occurrence_identity_state": occurrence_identity_state,
                "revision_id": entry.revision_id,
                "source_sha256": entry.source_sha256,
                "stream_index": entry.selected_stream_index,
                "source_availability": "AVAILABLE" if available else "UNAVAILABLE",
                "index_evidence_state": state,
                "generation_id": generation,
                "semantic_space_id": space,
                "preview_availability": preview_state,
                "playback_state": "INSPECTION_ONLY" if available else "UNAVAILABLE",
            })
        return {"status": "OK", "sources": sources, "total": known_entry_count,
                "limit": limit, "offset": offset,
                "scope": {"basis": "CURRENT_MANIFEST", "known_entry_count": known_entry_count,
                          "archive_coverage_state": "NOT_OBSERVED"}}

    def media_source_metadata(self, source_key: object) -> dict[str, Any]:
        """Return current T3 manifest metadata without checking or reading source bytes."""
        from .media_presentation_contracts import SourceKey
        if type(source_key) is not SourceKey:
            raise ValueError("MEDIA_SOURCE_KEY_INVALID")
        resolved_all, occurrence_counts = self._resolved_manifest_occurrences()
        if occurrence_counts.get(source_key.occurrence_id, 0) != 1:
            raise ValueError("MEDIA_SOURCE_METADATA_UNAVAILABLE")
        matches = [
            entry for entry, resolved_occ in zip(self.context.manifest.entries, resolved_all)
            if resolved_occ == source_key.occurrence_id
            and entry.revision_id == source_key.source_revision_id
            and entry.source_sha256 == source_key.source_sha256
            and entry.selected_stream_index == source_key.stream_index
        ]
        if len(matches) != 1:
            raise ValueError("MEDIA_SOURCE_METADATA_UNAVAILABLE")
        entry = matches[0]
        index_state, generation, space = self._index_state(entry)
        return {"source_key": source_key.to_dict(), "occurrence_identity_state": "VERIFIED",
                "index_evidence_state": index_state, "generation_id": generation,
                "semantic_space_id": space, "source_bytes_read": False}

    def _catalog_context(self) -> object:
        """Project v1 manifest occurrence identities cleanly for catalog projection."""
        entries = self.context.manifest.entries
        if all(
            getattr(entry, "occurrence_id", None) is not None
            and getattr(entry, "occurrence_identity_state", None) == "VERIFIED"
            for entry in entries
        ):
            self._active_catalog_context = None
            self._catalog_source_entries = {}
            return self.context

        from dataclasses import is_dataclass, replace
        from types import SimpleNamespace

        projected_entries = []
        source_map: dict[int, object] = {}
        for entry in entries:
            resolved_occ = self._occurrence_id(entry)
            if (getattr(entry, "occurrence_id", None) is None
                    and type(resolved_occ) is str and resolved_occ):
                if is_dataclass(entry):
                    projected = replace(entry, occurrence_id=resolved_occ, occurrence_identity_state="VERIFIED")
                else:
                    projected = SimpleNamespace(
                        **{**vars(entry), "occurrence_id": resolved_occ, "occurrence_identity_state": "VERIFIED"}
                    )
            else:
                projected = entry
            source_map[id(projected)] = entry
            projected_entries.append(projected)

        manifest = self.context.manifest
        if is_dataclass(manifest):
            projected_manifest = replace(manifest, entries=tuple(projected_entries))
        else:
            projected_manifest = SimpleNamespace(**{**vars(manifest), "entries": tuple(projected_entries)})
        if is_dataclass(self.context):
            projected_context = replace(self.context, manifest=projected_manifest)
        else:
            projected_context = SimpleNamespace(**{**vars(self.context), "manifest": projected_manifest})
        self._active_catalog_context = projected_context
        self._catalog_source_entries = source_map
        return projected_context

    def _media_metadata_lookup(self, context: object, entry: object) -> dict[str, Any] | None:
        """Trusted metadata callback for the accepted T3 media catalog projection."""
        active_catalog_ctx = getattr(self, "_active_catalog_context", None)
        if context is self.context:
            orig_entry = entry
        elif active_catalog_ctx is not None and context is active_catalog_ctx:
            orig_entry = getattr(self, "_catalog_source_entries", {}).get(id(entry), entry)
        else:
            return None
        if not any(candidate is orig_entry for candidate in self.context.manifest.entries):
            return None
        occ_id = self._occurrence_id(orig_entry)
        if type(occ_id) is not str or not occ_id:
            return None
        index_state, _generation, _space = self._index_state(orig_entry)
        return {
            "match_state": "MATCHED",
            "occurrence_id": occ_id,
            "revision_id": orig_entry.revision_id,
            "source_sha256": orig_entry.source_sha256,
            "stream_index": orig_entry.selected_stream_index,
            "index_state": index_state,
        }

    @staticmethod
    def _media_preview_summary(_context: object) -> dict[tuple[object, ...], str]:
        # No accepted metadata-only preview catalog is currently exposed here.
        # Do not call resolve_cached_preview: it reads preview artifact bytes.
        return {}

    def media_catalog(self, *, filter: dict[str, Any], limit: int, offset: int) -> dict[str, Any]:
        from .media_catalog_projection import project_media_catalog
        return project_media_catalog(
            self._catalog_context(),
            metadata_lookup=self._media_metadata_lookup,
            preview_summary=self._media_preview_summary,
            filter=filter,
            limit=limit,
            offset=offset,
        )

    def media_catalog_summary(self) -> dict[str, Any]:
        from .media_catalog_projection import summarize_media_catalog
        return summarize_media_catalog(
            self._catalog_context(),
            metadata_lookup=self._media_metadata_lookup,
            preview_summary=self._media_preview_summary,
        )

    def collections_page(self, *, limit: int = 50, offset: int = 0) -> dict[str, Any]:
        return {"status": "OK", "collections": [c.__dict__ for c in self.collections.list_collections(limit=limit, offset=offset)]}

    def collection_detail(self, collection_id: str) -> dict[str, Any]:
        collection = self.collections.get(collection_id)
        saved = self.collections.list_selections(collection_id)
        sources = self.context.manifest.entries
        selections = []
        for item in saved:
            matches = [e for e in sources if self._occurrence_id(e) == item.occurrence_id
                       and e.revision_id == item.revision_id and e.source_sha256 == item.source_sha256
                       and e.selected_stream_index == item.stream_index]
            entry = matches[0] if len(matches) == 1 else None
            selections.append({
                **item.__dict__,
                "source_availability": "AVAILABLE" if entry is not None and self._source_available(entry) else "UNAVAILABLE",
                "current_identity_state": "MATCHED" if entry is not None else "CHANGED_OR_MISSING",
                "index_evidence_state": self._index_state(entry)[0] if entry is not None else "NOT_OBSERVED",
            })
        return {"status": "OK", "collection": collection.__dict__, "selections": selections}

    def collection_seek_request(self, collection_id: str, selection_id: str) -> dict[str, Any]:
        """Resolve one saved point/window to current authorized native seek coordinates."""
        from .discovery_service import _resolve_source_entry_playback

        denied = {"status": "UNAVAILABLE", "error_code": "SOURCE_SEEK_UNAVAILABLE",
                  "source_locator": None}
        try:
            self.collections.get(collection_id)
            points = []
            offset = 0
            while True:
                page = self.collections.list_selections(collection_id, limit=100, offset=offset)
                points.extend(item for item in page if item.selection_id == selection_id)
                if len(page) < 100 or len(points) > 1:
                    break
                offset += len(page)
            windows = []
            offset = 0
            while True:
                page = self.collections.list_window_references(collection_id, limit=100, offset=offset)
                windows.extend(item for item in page if item.selection_id == selection_id)
                if len(page) < 100 or len(windows) > 1:
                    break
                offset += len(page)
            if len(points) + len(windows) != 1:
                return denied

            if points:
                item = points[0]
                kind, occurrence_id = "POINT", item.occurrence_id
                revision_id, digest, stream_index = item.revision_id, item.source_sha256, item.stream_index
                target_pts, end_pts = item.pts, None
                timebase_num, timebase_den = item.timebase_num, item.timebase_den
            else:
                item = windows[0].hit_key
                kind, occurrence_id = "WINDOW", item.occurrence_id
                revision_id, digest, stream_index = (
                    item.source_revision_id, item.source_sha256, item.stream_index,
                )
                target_pts, end_pts = item.start_pts, item.end_pts_exclusive
                timebase_num, timebase_den = item.timebase_num, item.timebase_den

            if (type(target_pts) is not int or type(timebase_num) is not int or timebase_num <= 0
                    or type(timebase_den) is not int or timebase_den <= 0
                    or math.gcd(timebase_num, timebase_den) != 1
                    or (end_pts is not None and (type(end_pts) is not int or end_pts <= target_pts))):
                return denied
            revision_matches = [entry for entry in self.context.manifest.entries
                                if entry.revision_id == revision_id]
            if len(revision_matches) != 1:
                return denied
            occurrence_matches = [entry for entry in self.context.manifest.entries
                                  if self._occurrence_id(entry) == occurrence_id]
            if len(occurrence_matches) != 1:
                return denied
            matches = [entry for entry in occurrence_matches
                       if entry.revision_id == revision_id and entry.source_sha256 == digest
                       and entry.selected_stream_index == stream_index]
            if len(matches) != 1:
                return denied
            entry = matches[0]
            # This existing resolver rechecks playback policy, current bytes and
            # occurrence identity. Its path is deliberately discarded here.
            current_path = _resolve_source_entry_playback(self.context, entry)
            if current_path.resolve(strict=True) != entry.source_path.resolve(strict=True):
                return denied
            seek = {
                "selection_kind": kind, "occurrence_id": occurrence_id,
                "source_revision_id": revision_id, "source_sha256": digest,
                "stream_index": stream_index, "target_pts": target_pts,
                "timebase_num": timebase_num, "timebase_den": timebase_den,
            }
            if end_pts is not None:
                seek["end_pts_exclusive"] = end_pts
            return {"status": "OK", "seek_request": seek,
                    "resolution_state": "AUTHORIZED_AT_RESOLUTION_TIME"}
        except (OSError, RuntimeError, TypeError, ValueError, KeyError):
            return denied

    def add_candidate(self, collection_id: str, candidate_ref: str) -> dict[str, Any]:
        from .discovery_service import _resolve_candidate_reference
        binding = _resolve_candidate_reference(self.context, candidate_ref)
        candidate = binding.candidate
        entry = next((e for e in self.context.manifest.entries
                      if e.revision_id == binding.source_revision_id
                      and self._occurrence_id(e) == binding.source_occurrence_id
                      and e.source_sha256 == getattr(candidate, "source_sha256", None)), None)
        if (entry is None
                or getattr(candidate, "stream_attribution_state", None) != "VERIFIED"
                or getattr(candidate, "selected_stream_index", None) != entry.selected_stream_index):
            raise ValueError("COLLECTION_SELECTION_IDENTITY_INVALID")
        selection = self.collections.add_selection(collection_id, {
            "occurrence_id": binding.source_occurrence_id,
            "revision_id": entry.revision_id,
            "source_sha256": entry.source_sha256,
            "stream_index": entry.selected_stream_index,
            "pts": candidate.source_sample_pts,
            "timebase_num": candidate.source_timebase_num,
            "timebase_den": candidate.source_timebase_den,
            "generation_id": binding.generation_id,
            "semantic_space_id": binding.semantic_space_id,
        })
        return {"status": "OK", "selection": selection.__dict__}

    @staticmethod
    def _window_reference_record(reference: object) -> dict[str, Any]:
        return {
            "selection_id": reference.selection_id,
            "collection_id": reference.collection_id,
            "hit_key": reference.hit_key.to_dict(),
            "original_query": reference.original_query,
            "original_rank": reference.original_rank,
            "score": reference.score,
            "evidence_class": reference.evidence_class,
            "created_at": reference.created_at,
        }

    def add_window_reference(self, collection_id: str, candidate: object) -> dict[str, Any]:
        from .collections import WindowReferenceCandidate
        if type(candidate) is not WindowReferenceCandidate:
            raise ValueError("COLLECTION_WINDOW_REFERENCE_UNVERIFIED")
        saved = self.collections.add_window_reference(collection_id, candidate)
        return {"status": "OK", "reference": self._window_reference_record(saved)}

    def list_window_references(self, collection_id: str, *, limit: int = 50,
                               offset: int = 0) -> dict[str, Any]:
        references = self.collections.list_window_references(
            collection_id, limit=limit, offset=offset)
        return {"status": "OK", "references": [
            self._window_reference_record(reference) for reference in references
        ]}

    def remove_window_reference(self, collection_id: str, selection_id: str) -> dict[str, Any]:
        self.collections.remove_window_reference(collection_id, selection_id)
        return {"status": "OK"}

    def index_manager(self) -> dict[str, Any]:
        from .multi_source_lifecycle import plan_multi_source_reconciliation
        plan = plan_multi_source_reconciliation(self.context.manifest, self.context.manifest)
        summary = self.media_catalog_summary()
        binding = self._index_binding()
        declared_count = summary["declared_count"]
        index_counts = summary["index_counts"]
        all_indexed = (declared_count > 0 and index_counts == {"INDEXED": declared_count})
        binding_current = (binding is not None
                           and binding.get("manifest_digest") == self.context.manifest.manifest_digest)
        return {
            "status": "OK",
            "index_evidence_state": "BOUND" if binding_current and all_indexed else "NOT_VERIFIED",
            "generation_id": binding.get("generation_id") if binding else None,
            "semantic_space_id": binding.get("space_id") if binding else None,
            "source_count": declared_count,
            "reconciliation_preview": [{"kind": op.kind} for op in plan.operations],
            "mutation_capability": ("AUTHORIZED_SYNTHETIC_RECOVERY" if self.recovery_startup
                                    else "UNAVAILABLE_WITHOUT_TRUSTED_SYNTHETIC_AUTHORIZATION"),
            "activation_state": "STATUS_ONLY",
        }

    def reconcile_index(self) -> dict[str, Any]:
        if self.recovery_startup is None:
            return {"status": "UNAVAILABLE", "error_code": "SYNTHETIC_RECOVERY_UNAVAILABLE"}
        from .cli import _validate_cli_dir_nofollow, _validate_cli_input_file_nofollow
        _validate_cli_dir_nofollow(Path(self.context.index_root), "INDEX_ROOT")
        journal_path = self.recovery_startup["journal_path"]
        if journal_path.parent.resolve(strict=True) != Path(self.context.index_root).resolve(strict=True):
            return {"status": "UNAVAILABLE", "error_code": "SYNTHETIC_RECOVERY_UNAVAILABLE"}
        if journal_path.exists() or journal_path.is_symlink():
            _validate_cli_input_file_nofollow(journal_path, "SYNTHETIC_RECOVERY_JOURNAL")
        from .real_source_service import resume_multi_source_reconciliation
        journal = resume_multi_source_reconciliation(
            self.recovery_startup["journal_path"], self.recovery_startup["previous_manifest"],
            self.context.manifest, index_root=self.context.index_root,
            engine=self.context.engine, semantic_space=self.context.semantic_space,
            image_embedder=self.context.runtime.image_embedder,
            authorize_source=self.recovery_startup["authorize_source"],
            synthetic_attestations=self.recovery_startup["attestations"],
            synthetic_authorizations=self.recovery_startup["authorizations"],
        )
        return {"status": "OK", "operation_count": len(journal.operations),
                "complete_count": sum(item.state == "COMPLETE" for item in journal.operations),
                "deferred_count": sum(item.state == "DEFERRED" for item in journal.operations)}
