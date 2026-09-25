"""Closed versioned Gate-1 artifact registry, canonical serialization, and run-root closure.

The code-shipped registry is the root trust anchor: a run directory can never supply
its own registry, and the exact filesystem walk of a run root must equal the registry's
declared path set, including file/directory/symlink type.
"""

import hashlib
import os
import posixpath
import stat
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any, Literal, Mapping

from .canonical import (
    canonical_json_bytes,
    canonical_json_loads,
    canonical_jsonl_bytes,
    parse_canonical_jsonl,
    sha256_hex,
)
from .errors import ErrorCode, Gate1Error

ArtifactKind = Literal[
    "COMPARISON", "CAPABILITY", "SOURCE_SPLIT", "RANKING", "EVALUATION", "DISPOSITIONS", "RESULT"
]

ARTIFACT_MANIFEST_PATH = "artifact_manifest.json"
REGISTRY_SCHEMA_VERSION = "gate1.registry.v1"
MANIFEST_SCHEMA_VERSION = "gate1.artifact_manifest.v1"
# Closed declaration vocabularies. A caller-supplied registry may only declare these.
_ARTIFACT_KINDS = frozenset({"COMPARISON", "CAPABILITY", "SOURCE_SPLIT", "DISPOSITIONS", "RANKING", "EVALUATION", "RESULT"})
_ARTIFACT_ENCODINGS = frozenset({"json", "jsonl"})
RUN_SHAPE = "synthetic-v1"


def _fail(code: str, detail: str = "") -> None:
    raise Gate1Error(ErrorCode(code), detail)


@dataclass(frozen=True, slots=True)
class ArtifactSpec:
    """One declared artifact: stable identity, schema identity, and its input graph."""

    artifact_id: str
    path: str
    kind: str
    schema_version: str          # artifact schema identifier (registry-level)
    payload_schema_version: str | None   # payload-local schema_version value, if the artifact carries one
    producer: str
    stage: str
    encoding: str
    order: int                   # pipeline order; a parent may never follow its child
    parents: tuple[str, ...] = ()
    required: bool = True

    def to_projection(self) -> dict[str, Any]:
        return {
            "artifact_id": self.artifact_id,
            "path": self.path,
            "kind": self.kind,
            "schema_version": self.schema_version,
            "payload_schema_version": self.payload_schema_version,
            "producer": self.producer,
            "stage": self.stage,
            "encoding": self.encoding,
            "order": self.order,
            "parents": list(self.parents),
            "required": self.required,
        }


SYNTHETIC_V1_SPECS: tuple[ArtifactSpec, ...] = (
    ArtifactSpec("comparison", "comparison.json", "COMPARISON", "comparison.v1", '1.0', "runner", "comparison", "json", 0, ()),
    ArtifactSpec("capability_descriptors", "capability_descriptors.jsonl", "CAPABILITY", "capability_descriptor.v1", None, "runner", "comparison", "jsonl", 0, ("comparison",)),
    ArtifactSpec("source_split", "source_split.json", "SOURCE_SPLIT", "source_split.v1", 'source_split.v1', "runner", "split", "json", 0, ()),
    ArtifactSpec("frozen_population", "frozen_population.json", "DISPOSITIONS", "frozen_population.v1", 'gate1.frozen_population.v1', "runner", "accounting", "json", 0, ()),
    ArtifactSpec("ranking_inputs", "ranking_inputs.jsonl", "RANKING", "ranking_input.v1", None, "runner", "ranking", "jsonl", 1, ("comparison", "capability_descriptors", "source_split")),
    ArtifactSpec("candidate_outputs", "candidate_outputs.jsonl", "RANKING", "candidate_output.v1", None, "runner", "candidate", "jsonl", 2, ("ranking_inputs",)),
    ArtifactSpec("arm_outputs", "arm_outputs.jsonl", "RANKING", "arm_output.v1", None, "runner", "arm_output", "jsonl", 3, ("candidate_outputs",)),
    ArtifactSpec("ranked_outputs", "ranked_outputs.jsonl", "RANKING", "ranking.v1", None, "runner", "ranking", "jsonl", 4, ("arm_outputs",)),
    ArtifactSpec("unit_dispositions", "unit_dispositions.jsonl", "DISPOSITIONS", "unit_disposition.v1", None, "runner", "accounting", "jsonl", 1, ("frozen_population",)),
    ArtifactSpec("frozen_evaluation_inputs", "frozen_evaluation_inputs.json", "EVALUATION", "evaluation_inputs.v1", 'evaluation_inputs.v1', "runner", "evaluation", "json", 1, ("frozen_population",)),
    ArtifactSpec("evaluation_envelope", "evaluation_envelope.json", "EVALUATION", "evaluation_envelope.v1", None, "runner", "evaluation", "json", 5, ("ranked_outputs", "frozen_evaluation_inputs")),
    ArtifactSpec("evaluation_report", "evaluation_report.json", "EVALUATION", "evaluation_report.v1", 'gate1.evaluation_report.v1', "evaluator", "evaluation", "json", 6, ("evaluation_envelope", "frozen_evaluation_inputs", "unit_dispositions")),
    ArtifactSpec("result", "result.json", "RESULT", "result.v1", 'result.v1', "runner", "result", "json", 7, ("evaluation_report", "comparison")),
    ArtifactSpec("artifact_manifest", "artifact_manifest.json", "RESULT", "artifact_manifest.v1", 'gate1.artifact_manifest.v1', "runner", "manifest", "json", 8, ("comparison", "capability_descriptors", "source_split", "frozen_population", "ranking_inputs", "candidate_outputs", "arm_outputs", "ranked_outputs", "unit_dispositions", "frozen_evaluation_inputs", "evaluation_envelope", "evaluation_report", "result")),
)


@dataclass(frozen=True, slots=True)
class ArtifactRegistry:
    run_shape: str
    specs: tuple[ArtifactSpec, ...]

    def __post_init__(self) -> None:
        """Materialize the declaration exactly once, as an immutable typed tuple.

        A registry must be a single stable value. A one-shot iterable (generator,
        iterator, map) or a subclass with custom iteration could otherwise present
        different declarations to the several passes that validate, digest, and write
        it, letting an escaping spec reach `write_run` while validation saw the safe
        set. Materializing here removes that entire class of divergence.
        """
        if not isinstance(self.run_shape, str) or not self.run_shape:
            _fail("INVALID_REGISTRY", "run_shape must be a non-empty string")
        if isinstance(self.specs, tuple) and all(
                isinstance(spec, ArtifactSpec) for spec in self.specs):
            return
        if isinstance(self.specs, (str, bytes, Mapping)) or self.specs is None:
            _fail("INVALID_REGISTRY", f"specs must be an iterable of ArtifactSpec, got {type(self.specs).__name__}")
        try:
            materialized = tuple(self.specs)
        except TypeError:
            _fail("INVALID_REGISTRY", f"specs is not iterable: {type(self.specs).__name__}")
        for spec in materialized:
            if not isinstance(spec, ArtifactSpec):
                _fail("INVALID_REGISTRY", f"specs entries must be ArtifactSpec, got {type(spec).__name__}")
        object.__setattr__(self, "specs", materialized)

    @property
    def expected_paths(self) -> frozenset[str]:
        return frozenset(spec.path for spec in self.specs)

    @property
    def digest(self) -> str:
        return registry_digest(self)

    def spec_for(self, path: str) -> ArtifactSpec:
        for spec in self.specs:
            if spec.path == path:
                return spec
        _fail("ARTIFACT_CLOSURE", f"{path}: path is not declared by the registry")


@dataclass(frozen=True, slots=True)
class ValidatedRegistry:
    """The immutable result of validating a registry, and the only thing consumers use.

    A caller-supplied registry may be a subclass that overrides ``expected_paths``,
    ``spec_for``, or ``digest``, so re-reading the caller's object after validation lets
    a declaration that validation never saw reach ``write_run`` or ``load_closed_run``.
    Consumers therefore operate exclusively on this plain snapshot, whose fields are a
    tuple and a frozenset and whose accessors live on a class the caller cannot influence.
    """

    run_shape: str
    specs: tuple[ArtifactSpec, ...]
    expected_paths: frozenset[str]
    digest: str
    _by_path: Mapping[str, ArtifactSpec]

    def spec_for(self, path: str) -> ArtifactSpec:
        spec = self._by_path.get(path)
        if spec is None:
            _fail("ARTIFACT_CLOSURE", f"{path}: path is not declared by the registry")
        return spec


def _require_valid_declaration(spec: ArtifactSpec) -> None:
    """Every declared field of one artifact must be closed and coherent.

    A caller-supplied registry is an accepted seam, so it must be validated before any
    write or load: an unvalidated declaration could name an escaping path, an unknown
    kind or encoding, a negative pipeline order, or an empty producer.
    """
    if type(spec.path) is not str or not spec.path:
        # An exact type test: a str subclass can lie about startswith/split/__contains__
        # so confinement must not delegate to overridable behaviour.
        _fail("INVALID_ARTIFACT_PATH", repr(getattr(spec, "path", None)))
    if "\x00" in spec.path:
        _fail("INVALID_ARTIFACT_PATH", f"{spec.artifact_id}: path contains a null byte")
    if posixpath.isabs(spec.path) or spec.path.startswith("\\") or ":" in spec.path.split("/")[0]:
        _fail("INVALID_ARTIFACT_PATH", f"{spec.artifact_id}: absolute or drive-qualified path {spec.path!r}")
    if "\\" in spec.path:
        _fail("INVALID_ARTIFACT_PATH", f"{spec.artifact_id}: backslash path separator {spec.path!r}")
    parts = spec.path.split("/")
    if any(part in ("", ".", "..") for part in parts):
        _fail("INVALID_ARTIFACT_PATH", f"{spec.artifact_id}: non-confined path {spec.path!r}")
    if posixpath.normpath(spec.path) != spec.path:
        _fail("INVALID_ARTIFACT_PATH", f"{spec.artifact_id}: non-normalized path {spec.path!r}")
    if spec.kind not in _ARTIFACT_KINDS:
        _fail("INVALID_ARTIFACT_KIND", f"{spec.artifact_id}: {spec.kind!r}")
    if spec.encoding not in _ARTIFACT_ENCODINGS:
        _fail("INVALID_ARTIFACT_ENCODING", f"{spec.artifact_id}: {spec.encoding!r}")
    if not isinstance(spec.order, int) or isinstance(spec.order, bool) or spec.order < 0:
        _fail("INVALID_ARTIFACT_STAGE", f"{spec.artifact_id}: order {spec.order!r}")
    if not isinstance(spec.producer, str) or not spec.producer:
        _fail("INVALID_ARTIFACT_ID", f"{spec.artifact_id}: producer must be a non-empty string")
    if not isinstance(spec.stage, str) or not spec.stage:
        _fail("INVALID_ARTIFACT_STAGE", f"{spec.artifact_id}: stage must be a non-empty string")
    if not isinstance(spec.required, bool):
        _fail("INVALID_ARTIFACT_MANIFEST", f"{spec.artifact_id}: required must be a boolean")
    if not isinstance(spec.parents, tuple) or any(not isinstance(parent, str) for parent in spec.parents):
        _fail("INVALID_ARTIFACT_REFERENCE", f"{spec.artifact_id}: parents must be a tuple of identifiers")
    if len(set(spec.parents)) != len(spec.parents):
        _fail("DUPLICATE_ARTIFACT_ID", f"{spec.artifact_id}: duplicate parent declaration")


def validate_registry(registry: ArtifactRegistry) -> ValidatedRegistry:
    """Validate a registry and return the immutable snapshot consumers must use.

    Fail closed on duplicate, dangling, stage-inappropriate, escaping, or schema-less
    references. Every declared artifact must name a shipped JSON Schema document for the
    schema identifier it declares, and must declare the payload-local ``schema_version``
    value that document constrains. Without that, a registry entry can describe a
    contract no runtime check can enforce.

    The declaration tuple is read exactly once, from the materialized ``specs`` field,
    and everything afterwards operates on that snapshot rather than on the caller's
    object, so an overriding subclass cannot substitute a different declaration between
    validation and use.
    """
    if not isinstance(registry, ArtifactRegistry):
        _fail("INVALID_REGISTRY", "expected ArtifactRegistry")
    declared = tuple(registry.specs)
    for spec in declared:
        if not isinstance(spec, ArtifactSpec):
            _fail("INVALID_REGISTRY", f"specs entries must be ArtifactSpec, got {type(spec).__name__}")
    known: dict[str, ArtifactSpec] = {}
    paths: set[str] = set()
    for spec in declared:
        if not isinstance(spec.artifact_id, str) or not spec.artifact_id:
            _fail("INVALID_ARTIFACT_ID", repr(spec.artifact_id))
        if spec.artifact_id in known:
            _fail("DUPLICATE_ARTIFACT_ID", spec.artifact_id)
        if spec.path in paths:
            _fail("DUPLICATE_ARTIFACT_PATH", spec.path)
        known[spec.artifact_id] = spec
        paths.add(spec.path)
    for spec in declared:
        _require_valid_declaration(spec)
    for spec in declared:
        for parent in spec.parents:
            if parent not in known:
                _fail("DANGLING_ARTIFACT_REFERENCE", f"{spec.artifact_id} -> {parent}")
            if known[parent].order > spec.order:
                _fail("STAGE_INAPPROPRIATE_REFERENCE", f"{spec.artifact_id} -> {parent}")
    # The order rule alone cannot exclude a cycle among equal-order artifacts.
    done: set[str] = set()
    for spec in declared:
        stack: list[tuple[str, bool]] = [(spec.artifact_id, False)]
        on_path: set[str] = set()
        while stack:
            node, expanded = stack.pop()
            if expanded:
                on_path.discard(node)
                done.add(node)
                continue
            if node in done:
                continue
            if node in on_path:
                _fail("CYCLIC_ARTIFACT_REFERENCE", node)
            on_path.add(node)
            stack.append((node, True))
            for parent in known[node].parents:
                stack.append((parent, False))
    # Schema coherence: a declared schema identifier must resolve to a shipped schema
    # document, and the registry must declare the payload-local schema_version value
    # exactly when that document constrains one. A JSONL artifact's schema describes a
    # row, so it carries no document-level schema_version.
    validators = _schema_module()
    for spec in declared:
        try:
            schema = validators.load_schema(spec.schema_version)
        except Gate1Error:
            _fail("UNSUPPORTED_SCHEMA_VERSION",
                  f"{spec.artifact_id}: no shipped schema for identifier {spec.schema_version!r}")
        constrains_version = "schema_version" in (schema.get("properties") or {})
        declared_version = spec.payload_schema_version is not None
        if constrains_version != declared_version:
            _fail("UNSUPPORTED_SCHEMA_VERSION",
                  f"{spec.artifact_id}: payload schema_version declared={declared_version} "
                  f"but the shipped schema constrains it={constrains_version}")
        if declared_version:
            constraint = schema["properties"]["schema_version"]
            expected = constraint.get("const") if isinstance(constraint, Mapping) else None
            if expected is None or spec.payload_schema_version != expected:
                _fail("UNSUPPORTED_SCHEMA_VERSION",
                      f"{spec.artifact_id}: declared payload schema_version "
                      f"{spec.payload_schema_version!r} does not equal the shipped constraint {expected!r}")
    # Freeze the declaration as plain values. The snapshot previously copied the caller's
    # ArtifactSpec objects, so a subclass whose __getattribute__ or field values lie only
    # for post-validation reads could still smuggle a path that validation never saw.
    frozen: list[ArtifactSpec] = []
    for spec in declared:
        frozen.append(ArtifactSpec(
            artifact_id=str(spec.artifact_id), path=str(spec.path), kind=str(spec.kind),
            schema_version=str(spec.schema_version),
            payload_schema_version=(None if spec.payload_schema_version is None
                                    else str(spec.payload_schema_version)),
            producer=str(spec.producer), stage=str(spec.stage), encoding=str(spec.encoding),
            order=int(spec.order), parents=tuple(str(parent) for parent in spec.parents),
            required=bool(spec.required),
        ))
    frozen_specs = tuple(frozen)
    frozen_paths = frozenset(spec.path for spec in frozen_specs)
    for spec in frozen_specs:
        _require_valid_declaration(spec)
    snapshot = ValidatedRegistry(
        run_shape=str(registry.run_shape),
        specs=frozen_specs,
        expected_paths=frozen_paths,
        digest=registry_digest(ArtifactRegistry(str(registry.run_shape), frozen_specs)),
        _by_path=MappingProxyType({spec.path: spec for spec in frozen_specs}),
    )
    return snapshot


def _schema_module():
    """Import the schema validator lazily to keep the module graph acyclic."""
    from . import schema_validator

    return schema_validator


def registry_digest(registry: ArtifactRegistry) -> str:
    if not isinstance(registry, ArtifactRegistry):
        _fail("INVALID_REGISTRY", "expected ArtifactRegistry")
    return sha256_hex({
        "schema_version": REGISTRY_SCHEMA_VERSION,
        "run_shape": registry.run_shape,
        "artifacts": [spec.to_projection() for spec in sorted(registry.specs, key=lambda item: item.path)],
    })


def synthetic_v1_registry() -> ArtifactRegistry:
    registry = ArtifactRegistry(RUN_SHAPE, SYNTHETIC_V1_SPECS)
    validate_registry(registry)
    return registry


@dataclass(frozen=True, slots=True)
class WalkEntry:
    relative: str
    kind: str  # "file" | "dir" | "symlink"


def walk_run_root(root: Path) -> tuple[WalkEntry, ...]:
    """Walk a run root without following links, reporting each entry's exact type."""
    root = Path(root)
    if not root.is_dir() or root.is_symlink():
        _fail("ARTIFACT_CLOSURE", f"{root}: run root must be a real directory")
    entries: list[WalkEntry] = []
    for current, dirnames, filenames in os.walk(root, followlinks=False):
        current_path = Path(current)
        for name in list(dirnames):
            child = current_path / name
            relative = child.relative_to(root).as_posix()
            if child.is_symlink():
                entries.append(WalkEntry(relative, "symlink"))
                dirnames.remove(name)
            else:
                entries.append(WalkEntry(relative, "dir"))
        for name in filenames:
            child = current_path / name
            relative = child.relative_to(root).as_posix()
            entries.append(WalkEntry(relative, _entry_kind(child)))
    return tuple(sorted(entries, key=lambda entry: entry.relative))


def _entry_kind(child: Path) -> str:
    """Classify one directory entry without ever opening it.

    A FIFO, socket, or device node sitting at a declared artifact path must never be
    treated as a regular artifact: opening one blocks forever or consumes unbounded
    memory, which would turn the trust-anchor walk into a hang instead of a refusal.
    """
    try:
        if child.is_symlink():
            return "symlink"
        mode = child.lstat().st_mode
    except OSError:
        return "other"
    if stat.S_ISREG(mode):
        return "file"
    return "other"


@dataclass(frozen=True, slots=True)
class ArtifactManifest:
    registry_digest: str
    run_shape: str
    entries: tuple[Mapping[str, Any], ...]

    def to_canonical_projection(self) -> dict[str, Any]:
        return {
            "schema_version": MANIFEST_SCHEMA_VERSION,
            "run_shape": self.run_shape,
            "registry_digest": self.registry_digest,
            "entries": [dict(entry) for entry in self.entries],
        }


def _encode(spec: ArtifactSpec, payload: object, path: str) -> bytes:
    try:
        if spec.encoding == "json":
            return canonical_json_bytes(payload)
        return canonical_jsonl_bytes(payload)
    except Gate1Error as exc:
        _fail("NON_CANONICAL_ARTIFACT_BYTES", f"{path}: {exc}")
    except (TypeError, ValueError) as exc:
        _fail("INVALID_ARTIFACT_PAYLOAD", f"{path}: {exc}")


def _decode(spec: ArtifactSpec, raw: bytes, path: str) -> Any:
    try:
        if spec.encoding == "json":
            return canonical_json_loads(raw)
        return parse_canonical_jsonl(raw)
    except Gate1Error as exc:
        _fail("NON_CANONICAL_ARTIFACT_BYTES", f"{path}: {exc}")


def write_run(
    payloads: Mapping[str, object],
    destination: Path,
    registry: ArtifactRegistry | None = None,
) -> ArtifactManifest:
    """Serialize exactly the declared artifact set into a fresh synthetic run root."""
    registry = validate_registry(registry or synthetic_v1_registry())
    if not isinstance(payloads, Mapping):
        _fail("INVALID_ARTIFACT_PAYLOAD", "expected a mapping of artifact path to payload")
    expected = registry.expected_paths - {ARTIFACT_MANIFEST_PATH}
    if set(payloads) != expected:
        _fail(
            "ARTIFACT_CLOSURE",
            f"missing={sorted(expected - set(payloads))}, extra={sorted(set(payloads) - expected)}",
        )
    destination = Path(destination)
    try:
        occupied = destination.exists() and any(destination.iterdir())
    except OSError as exc:
        _fail("ARTIFACT_CLOSURE", f"{destination}: destination is not a usable directory ({exc})")
    if occupied:
        _fail("ARTIFACT_CLOSURE", f"{destination}: destination must not already contain artifacts")
    # Encode and validate every payload BEFORE writing anything, so a bad payload cannot
    # leave a partially written run root behind (Task-9 review finding T9-3).
    encoded: dict[str, bytes] = {}
    for path in sorted(expected):
        encoded[path] = _encode(registry.spec_for(path), payloads[path], path)
    entries: list[Mapping[str, Any]] = []
    for path in sorted(expected):
        spec = registry.spec_for(path)
        entries.append({
            "path": path,
            "kind": spec.kind,
            "schema_version": spec.schema_version,
            "producer": spec.producer,
            "digest": hashlib.sha256(encoded[path]).hexdigest(),
        })
    manifest = ArtifactManifest(registry.digest, registry.run_shape, tuple(entries))
    manifest_bytes = canonical_json_bytes(manifest.to_canonical_projection())
    # Build the whole run root in a staging directory and move it into place only once it
    # is complete, so a filesystem failure mid-write cannot leave a partial run root that
    # looks like an artifact of a benchmark. Any OS-level failure is a typed refusal.
    staging = destination.parent / (destination.name + ".staging")
    if staging.exists():
        _fail("ARTIFACT_CLOSURE", f"{staging}: stale staging directory must be removed first")
    try:
        staging.mkdir(parents=True)
        for path in sorted(expected):
            (staging / path).write_bytes(encoded[path])
        (staging / ARTIFACT_MANIFEST_PATH).write_bytes(manifest_bytes)
        if destination.exists():
            destination.rmdir()
        staging.rename(destination)
    except (OSError, ValueError, UnicodeError) as exc:
        try:
            if staging.is_dir():
                for child in sorted(staging.rglob("*"), reverse=True):
                    child.rmdir() if child.is_dir() else child.unlink()
                staging.rmdir()
        except OSError:
            pass
        _fail("ARTIFACT_CLOSURE", f"{destination}: could not write the run root ({exc})")
    return manifest


def load_closed_run(root: Path, registry: ArtifactRegistry | None = None) -> dict[str, Any]:
    """Validate exact run-root closure and return the canonical artifact payloads."""
    registry = validate_registry(registry or synthetic_v1_registry())
    root = Path(root)
    expected = registry.expected_paths
    walk = walk_run_root(root)
    # A closed run root is flat: only declared regular files, no directory or symlink.
    for entry in walk:
        if entry.kind != "file":
            _fail("ARTIFACT_CLOSURE", f"{entry.relative}: only declared regular files are allowed ({entry.kind})")
    actual = frozenset(entry.relative for entry in walk)
    if actual != expected:
        _fail(
            "ARTIFACT_CLOSURE",
            f"missing={sorted(expected - actual)}, unexpected={sorted(actual - expected)}",
        )

    manifest_path = root / ARTIFACT_MANIFEST_PATH
    manifest = _decode(registry.spec_for(ARTIFACT_MANIFEST_PATH), manifest_path.read_bytes(), ARTIFACT_MANIFEST_PATH)
    # The manifest is a schema-closed document too: validate it against its own shipped
    # schema, so an undeclared top-level key cannot ride into a verified run result.
    _schema_module().validate_document(
        manifest, registry.spec_for(ARTIFACT_MANIFEST_PATH).schema_version, ARTIFACT_MANIFEST_PATH)
    if not isinstance(manifest, Mapping) or manifest.get("schema_version") != MANIFEST_SCHEMA_VERSION:
        _fail("UNSUPPORTED_SCHEMA_VERSION", f"{ARTIFACT_MANIFEST_PATH}: manifest version")
    if manifest.get("run_shape") != registry.run_shape:
        _fail("UNSUPPORTED_RUN_SHAPE", str(manifest.get("run_shape")))
    if manifest.get("registry_digest") != registry.digest:
        _fail("UNSUPPORTED_SCHEMA_VERSION", "manifest does not reference the shipped registry")

    entries = manifest.get("entries")
    if not isinstance(entries, list) or any(not isinstance(entry, Mapping) for entry in entries):
        _fail("INVALID_ARTIFACT_MANIFEST", "entries must be a list of objects")
    paths = [entry.get("path") for entry in entries]
    if any(not isinstance(path, str) or not path for path in paths):
        _fail("INVALID_ARTIFACT_MANIFEST", "every entry needs a path")
    if len(set(paths)) != len(paths):
        _fail("DUPLICATE_ARTIFACT_ENTRY", "the manifest declares the same artifact path twice")
    expected_others = expected - {ARTIFACT_MANIFEST_PATH}
    if set(paths) != expected_others:
        _fail(
            "ARTIFACT_CLOSURE",
            f"manifest missing={sorted(expected_others - set(paths))}, "
            f"dangling={sorted(set(paths) - expected_others)}",
        )

    loaded: dict[str, Any] = {}
    entry_keys = {"path", "kind", "schema_version", "producer", "digest"}
    for entry in entries:
        path = entry["path"]
        spec = registry.spec_for(path)
        # The manifest entry is a closed record: no missing or extra keys, and the
        # declared producer must be the one the registry assigns (Task-9 finding T9-4).
        if set(entry) != entry_keys:
            _fail("INVALID_ARTIFACT_MANIFEST", f"{path}: entry keys {sorted(set(entry) ^ entry_keys)}")
        if entry.get("producer") != spec.producer:
            _fail("INVALID_ARTIFACT_MANIFEST", f"{path}: producer {entry.get('producer')!r}")
        if entry.get("schema_version") != spec.schema_version:
            _fail("UNSUPPORTED_SCHEMA_VERSION", f"{path}: {entry.get('schema_version')!r}")
        if entry.get("kind") != spec.kind:
            _fail("INVALID_ARTIFACT_KIND", f"{path}: {entry.get('kind')!r}")
        raw = (root / path).read_bytes()
        payload = _decode(spec, raw, path)
        if entry.get("digest") != hashlib.sha256(raw).hexdigest():
            _fail("ARTIFACT_DIGEST_MISMATCH", path)
        loaded[path] = payload
    return loaded
