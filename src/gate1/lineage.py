"""Artifact lineage and stage-level information-flow validation.

The validator treats the registry as the authority for artifact identity and
walks every declared dependency before a pre-evaluation artifact is accepted.
Labels are allowed only behind the downstream evaluation boundary.
"""

import hashlib
import json
import re
from dataclasses import dataclass
from enum import StrEnum
from types import MappingProxyType
from typing import Iterable, Mapping, Protocol

from .errors import ErrorCode, Gate1Error
from .types import ArtifactId

# Artifact lineage within a closed Gate-1 run shape is shallow; the cap turns an
# unbounded chain into a deterministic fail-closed error instead of a RecursionError.
_MAX_LINEAGE_DEPTH = 256


class Stage(StrEnum):
    RANKING = "RANKING"
    CANDIDATE = "CANDIDATE"
    ARM_OUTPUT = "ARM_OUTPUT"
    EVALUATION = "EVALUATION"


@dataclass(frozen=True, slots=True)
class ArtifactRef:
    artifact_id: ArtifactId | str

    def __post_init__(self) -> None:
        if isinstance(self.artifact_id, str):
            object.__setattr__(self, "artifact_id", ArtifactId(self.artifact_id))
        elif not isinstance(self.artifact_id, ArtifactId):
            _fail("INVALID_ARTIFACT_REFERENCE", "expected ArtifactId")


@dataclass(frozen=True, slots=True)
class ArtifactNode:
    artifact_id: ArtifactId | str
    stage: Stage
    input_refs: tuple[ArtifactRef, ...] = ()
    payload: object = None
    identity_material: object = None
    digest_inputs: object = None
    cache_identity: object = None
    sealed_bytes: bytes | None = None
    sealed_digest: str | None = None

    def __post_init__(self) -> None:
        if isinstance(self.artifact_id, str):
            object.__setattr__(self, "artifact_id", ArtifactId(self.artifact_id))
        elif not isinstance(self.artifact_id, ArtifactId):
            _fail("INVALID_ARTIFACT_ID", "expected ArtifactId")
        if not isinstance(self.stage, Stage):
            try:
                object.__setattr__(self, "stage", Stage(self.stage))
            except (ValueError, TypeError):
                _fail("INVALID_ARTIFACT_STAGE", repr(self.stage))
        if not isinstance(self.input_refs, tuple) or any(not isinstance(ref, ArtifactRef) for ref in self.input_refs):
            _fail("INVALID_ARTIFACT_REFERENCE", "input_refs must be ArtifactRef tuple")
        for field_name in ("payload", "identity_material", "digest_inputs", "cache_identity"):
            object.__setattr__(self, field_name, _freeze(getattr(self, field_name)))
        if self.sealed_bytes is not None and not isinstance(self.sealed_bytes, bytes):
            _fail("INVALID_SEALED_ARTIFACT_BYTES", str(self.artifact_id))
        if self.sealed_digest is not None and (
            not isinstance(self.sealed_digest, str)
            or len(self.sealed_digest) != 64
            or any(char not in "0123456789abcdef" for char in self.sealed_digest)
        ):
            _fail("INVALID_SEALED_ARTIFACT_DIGEST", str(self.artifact_id))


class ArtifactRegistryProtocol(Protocol):
    nodes: Mapping[ArtifactId, ArtifactNode]

    def get(self, artifact_id: ArtifactId) -> ArtifactNode | None: ...


class ArtifactRegistry:
    def __init__(self, nodes: Iterable[ArtifactNode] = ()) -> None:
        collected: dict[ArtifactId, ArtifactNode] = {}
        for node in nodes:
            if not isinstance(node, ArtifactNode):
                _fail("INVALID_ARTIFACT_REGISTRY", "entries must be ArtifactNode")
            if node.artifact_id in collected:
                _fail("DUPLICATE_ARTIFACT_ID", str(node.artifact_id))
            collected[node.artifact_id] = node
        self.nodes: Mapping[ArtifactId, ArtifactNode] = MappingProxyType(collected)

    def get(self, artifact_id: ArtifactId) -> ArtifactNode | None:
        return self.nodes.get(artifact_id)


_LABEL_TERMS = re.compile(
    r"(?:^|[_\W])(?:gold[_-]?labels?|labels?|judg(?:e)?ments?|reviewers?|"
    r"adjudications?|metric(?:s)?|reports?|evaluation[_-]?inputs?|label[_-]?version)(?:$|[_\W])",
    re.IGNORECASE,
)
_LABEL_STAGES = frozenset({Stage.EVALUATION})


def _fail(code: str, detail: str = "") -> None:
    raise Gate1Error(ErrorCode(code), detail)


def _freeze(value: object) -> object:
    """Freeze a channel value, projecting envelope-like objects to plain data first.

    A Task-2 envelope (or any object exposing ``to_canonical_projection``) is reduced
    to its canonical mapping, so its fields are actually inspected and the registered
    node never retains a caller-owned mutable reference.
    """
    projection = getattr(value, "to_canonical_projection", None)
    if callable(projection):
        value = projection()
    if isinstance(value, Mapping):
        return MappingProxyType({key: _freeze(child) for key, child in value.items()})
    if isinstance(value, (tuple, list)):
        return tuple(_freeze(child) for child in value)
    if isinstance(value, (set, frozenset)):
        return frozenset(_freeze(child) for child in value)
    return value


def _key_is_label_bearing(key: object) -> bool:
    return isinstance(key, str) and bool(_LABEL_TERMS.search(key))


def _candidate_references(value: object):
    """Yield every text fragment reachable in a channel.

    Discovery is deliberately name-independent: any fragment that resolves to a
    registered artifact becomes a lineage edge, so an alias, nesting, or spelling
    cannot hide a dependency behind an unexpected key.
    """
    if isinstance(value, Mapping):
        for child in value.values():
            yield from _candidate_references(child)
    elif isinstance(value, (tuple, list, set, frozenset)):
        for child in value:
            yield from _candidate_references(child)
    elif isinstance(value, str):
        yield value
    elif isinstance(value, (bytes, bytearray)):
        text = _decode_channel(value, "")
        if text is not None:
            yield text


def _decode_channel(value: bytes | bytearray, path: str) -> str | None:
    try:
        return bytes(value).decode("utf-8")
    except UnicodeDecodeError:
        _fail("INVALID_ARTIFACT_CHANNEL", f"{path or '<bytes>'}: undecodable binary preimage")


def _parsed_json(text: str) -> object | None:
    stripped = text.strip()
    if not stripped or stripped[0] not in "{[":
        return None
    try:
        return json.loads(stripped)
    except (ValueError, TypeError):
        return None


def _find_label_channel(value: object, path: str = "") -> str | None:
    """Find label/metric/report content through nested aliases or textual preimages.

    Keys, textual values, and UTF-8 digest preimages are all inspected, and a JSON
    fragment is re-inspected structurally. Unsupported channel types fail closed.
    """
    if isinstance(value, Mapping):
        for key, child in value.items():
            child_path = f"{path}.{key}" if path else str(key)
            if _key_is_label_bearing(key):
                return child_path
            found = _find_label_channel(child, child_path)
            if found:
                return found
    elif isinstance(value, (tuple, list)):
        for index, child in enumerate(value):
            found = _find_label_channel(child, f"{path}[{index}]")
            if found:
                return found
    elif isinstance(value, (set, frozenset)):
        for index, child in enumerate(sorted(value, key=repr)):
            found = _find_label_channel(child, f"{path}{{{index}}}")
            if found:
                return found
    elif isinstance(value, (bytes, bytearray)):
        text = _decode_channel(value, path)
        if text is not None:
            found = _find_label_channel_in_text(text, path or "<bytes>")
            if found:
                return found
    elif isinstance(value, str):
        found = _find_label_channel_in_text(value, path or "<str>")
        if found:
            return found
    elif value is not None and not isinstance(value, (bool, int, float)):
        _fail("INVALID_ARTIFACT_CHANNEL", f"{path or '<value>'}: {type(value).__name__}")
    return None


def _find_label_channel_in_text(text: str, path: str) -> str | None:
    if _LABEL_TERMS.search(text):
        return path
    parsed = _parsed_json(text)
    if parsed is not None:
        return _find_label_channel(parsed, path)
    return None


def _as_artifact_id(raw: str | ArtifactId) -> ArtifactId:
    if isinstance(raw, ArtifactId):
        return raw
    try:
        return ArtifactId(raw)
    except (TypeError, Gate1Error):
        _fail("INVALID_ARTIFACT_ID", repr(raw))


def validate_lineage(
    registry: ArtifactRegistryProtocol,
    root_ids: Iterable[str | ArtifactId],
    stage: Stage,
) -> tuple[str, ...]:
    """Validate graph closure and the label firewall for the requested stage.

    Ranking, candidate-production, and arm-output traversals fail on any
    evaluation-only node or content/identity reference. Evaluation traversal
    allows those inputs but still requires complete, acyclic, sealed references.
    The returned stable traversal order is parents-first with registry identity
    retained for diagnostics and deterministic callers.
    """
    if not isinstance(stage, Stage):
        try:
            stage = Stage(stage)
        except (ValueError, TypeError):
            _fail("INVALID_ARTIFACT_STAGE", repr(stage))
    if stage not in set(Stage):
        _fail("INVALID_ARTIFACT_STAGE", str(stage))
    ordered: list[str] = []
    visiting: set[ArtifactId] = set()
    visited: set[ArtifactId] = set()
    sealed_reached = False

    def resolve(raw_id: str | ArtifactId) -> ArtifactNode:
        artifact_id = _as_artifact_id(raw_id)
        node = registry.get(artifact_id)
        if node is None:
            _fail("DANGLING_ARTIFACT_REFERENCE", str(artifact_id))
        if node.artifact_id != artifact_id:
            _fail("ARTIFACT_REGISTRY_ID_MISMATCH", str(artifact_id))
        return node

    def walk(raw_id: str | ArtifactId, depth: int = 0) -> None:
        nonlocal sealed_reached
        if depth > _MAX_LINEAGE_DEPTH:
            _fail("ARTIFACT_LINEAGE_DEPTH_EXCEEDED", str(raw_id))
        node = resolve(raw_id)
        artifact_id = node.artifact_id
        if node.sealed_bytes is not None or node.sealed_digest is not None:
            sealed_reached = True
        if artifact_id in visiting:
            _fail("ARTIFACT_LINEAGE_CYCLE", str(artifact_id))
        if artifact_id in visited:
            return
        if stage is not Stage.EVALUATION and node.stage in _LABEL_STAGES:
            _fail("LABEL_FIREWALL_VIOLATION", f"evaluation artifact {artifact_id} in {stage.value} lineage")
        fields = (node.payload, node.identity_material, node.digest_inputs, node.cache_identity)
        if stage is not Stage.EVALUATION:
            for value in fields:
                path = _find_label_channel(value)
                if path:
                    _fail("LABEL_FIREWALL_VIOLATION", f"{artifact_id}:{path}")
            # The sealed preimage is an output of this stage too: label material hidden in
            # it must fail just as it does in the other channels.
            if node.sealed_bytes is not None:
                sealed_path = _find_label_channel(node.sealed_bytes, "sealed_bytes")
                if sealed_path:
                    _fail("LABEL_FIREWALL_VIOLATION", f"{artifact_id}:{sealed_path}")
        if node.sealed_bytes is not None:
            actual_digest = hashlib.sha256(node.sealed_bytes).hexdigest()
            if node.sealed_digest != actual_digest:
                _fail("SEALED_ARTIFACT_DIGEST_MISMATCH", str(artifact_id))
        elif node.sealed_digest is not None:
            _fail("SEALED_ARTIFACT_BYTES_MISSING", str(artifact_id))
        visiting.add(artifact_id)
        refs: list[str | ArtifactId] = [ref.artifact_id for ref in node.input_refs]
        reference_channels = fields + ((node.sealed_bytes,) if node.sealed_bytes is not None else ())
        for value in reference_channels:
            for candidate in _candidate_references(value):
                try:
                    candidate_id = ArtifactId(candidate)
                except (TypeError, Gate1Error):
                    continue
                if registry.get(candidate_id) is not None:
                    refs.append(candidate_id)
        # Preserve first occurrence order while avoiding a redundant traversal.
        unique_refs: list[str | ArtifactId] = []
        ref_seen: set[ArtifactId] = set()
        for ref in refs:
            ref_id = _as_artifact_id(ref)
            if ref_id not in ref_seen:
                ref_seen.add(ref_id)
                unique_refs.append(ref_id)
        for ref_id in unique_refs:
            walk(ref_id, depth + 1)
        visiting.remove(artifact_id)
        visited.add(artifact_id)
        ordered.append(str(artifact_id))

    root_list = tuple(root_ids)
    if not root_list:
        _fail("EMPTY_ARTIFACT_ROOTS")
    for root_id in root_list:
        root_node = resolve(root_id)
        if root_node.stage is not stage:
            _fail("ARTIFACT_STAGE_MISMATCH", f"expected {stage.value}, found {root_node.stage.value}")
        walk(root_id)
    if stage is Stage.EVALUATION and not sealed_reached:
        _fail("UNSEALED_EVALUATION_LINEAGE", "evaluation lineage does not reach a sealed artifact")
    return tuple(ordered)
