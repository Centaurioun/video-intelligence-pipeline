"""Read-only G02 binding validation for an approved G01 convergence matrix."""

from __future__ import annotations

import json
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType

from scripts.remaining_work_convergence import ConvergenceMatrixError, ROOT_TASK_IDS
from scripts.remaining_work_convergence_pairs import verify_complete_matrix


_BINDING_KEY = "$binding"
_BINDING_FIELDS = frozenset(
    {"matrix_digest", "root_task_ids", "integration_order_constraints", "requested_actions"}
)
_CANDIDATE_FIELDS = frozenset({"candidate_sha", "tree_sha", "candidate_generation"})
_REQUESTED_ACTION_FIELDS = frozenset({"adjudication_id", "subject_task_ids", "action_id"})


@dataclass(frozen=True, slots=True, init=False)
class _FrozenMapping(Mapping[str, object]):
    """Small recursively immutable mapping used for verified JSON records."""

    _items: tuple[tuple[str, object], ...]
    _data: Mapping[str, object]

    def __init__(self, values: Mapping[str, object]) -> None:
        items = tuple((key, _freeze(value)) for key, value in values.items())
        object.__setattr__(self, "_items", items)
        object.__setattr__(self, "_data", MappingProxyType(dict(items)))

    def __getitem__(self, key: str) -> object:
        return self._data[key]

    def __iter__(self) -> Iterator[str]:
        return iter(self._data)

    def __len__(self) -> int:
        return len(self._data)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Mapping) and dict(self.items()) == dict(other.items())


def _freeze(value: object) -> object:
    if isinstance(value, Mapping):
        if not all(isinstance(key, str) for key in value):
            _refuse("REQUEST_BINDING_INVALID", "verified records must have string keys")
        return _FrozenMapping(value)  # type: ignore[arg-type]
    if isinstance(value, (list, tuple)):
        return tuple(_freeze(item) for item in value)
    return value


@dataclass(frozen=True, slots=True)
class CandidateIdentity:
    task_id: str
    candidate_sha: str
    tree_sha: str
    candidate_generation: str


@dataclass(frozen=True, slots=True)
class ValidatedMatrix:
    """Immutable, verified G01 data permitted for G02 consumption."""

    matrix_digest: str
    root_task_ids: tuple[str, ...]
    candidates: tuple[CandidateIdentity, ...]
    allowed_mechanical_actions: tuple[Mapping[str, object], ...]
    integration_order_constraints: tuple[Mapping[str, object], ...]


def _refuse(code: str, message: str) -> None:
    raise ConvergenceMatrixError(code, message)


def _read_and_verify(matrix_path: Path, repo_root: Path) -> Mapping[str, object]:
    try:
        raw_bytes = Path(matrix_path).read_bytes()
    except OSError as exc:
        _refuse("MATRIX_UNAVAILABLE", f"unable to read convergence matrix: {exc}")

    try:
        document = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        _refuse("MATRIX_INVALID", f"convergence matrix is not valid UTF-8 JSON: {exc}")
    if not isinstance(document, Mapping):
        _refuse("MATRIX_INVALID", "convergence matrix top-level value must be an object")

    # Always validate the exact bytes read from disk before comparing a caller binding.
    verify_complete_matrix(document, raw_bytes, Path(repo_root))
    return document


def _validate_request_shape(
    requested_candidates: Mapping[str, Mapping[str, object]],
) -> tuple[Mapping[str, object], tuple[str, ...]]:
    if not isinstance(requested_candidates, Mapping):
        _refuse("REQUEST_BINDING_INVALID", "requested candidate binding must be a mapping")
    binding = requested_candidates.get(_BINDING_KEY)
    if not isinstance(binding, Mapping) or set(binding) != _BINDING_FIELDS:
        _refuse("REQUEST_BINDING_INVALID", "requested binding must contain the exact $binding fields")
    keys = set(requested_candidates)
    expected_keys = set(ROOT_TASK_IDS) | {_BINDING_KEY}
    if keys != expected_keys:
        _refuse("REQUEST_BINDING_INVALID", "requested candidates must contain exactly the six roots and $binding")
    root_order = binding.get("root_task_ids")
    if not isinstance(root_order, (list, tuple)) or tuple(root_order) != ROOT_TASK_IDS:
        _refuse("ROOT_BINDING_MISMATCH", "requested root order must equal the exact frozen six-root vector")
    return binding, tuple(root_order)


def _candidate_bindings(
    requested_candidates: Mapping[str, Mapping[str, object]],
    document: Mapping[str, object],
) -> tuple[CandidateIdentity, ...]:
    rows = document.get("candidates")
    if not isinstance(rows, list) or len(rows) != len(ROOT_TASK_IDS):
        _refuse("CANDIDATE_BINDING_MISMATCH", "verified matrix must contain exactly six candidates")
    identities: list[CandidateIdentity] = []
    for task_id, row in zip(ROOT_TASK_IDS, rows, strict=True):
        requested = requested_candidates.get(task_id)
        if not isinstance(requested, Mapping) or set(requested) != _CANDIDATE_FIELDS:
            _refuse("REQUEST_BINDING_INVALID", f"{task_id} binding must contain the exact candidate identity fields")
        if not isinstance(row, Mapping) or row.get("task_id") != task_id:
            _refuse("CANDIDATE_BINDING_MISMATCH", f"matrix candidate order or task identity differs at {task_id}")
        identity = CandidateIdentity(
            task_id=task_id,
            candidate_sha=str(row.get("candidate_sha", "")),
            tree_sha=str(row.get("tree_sha", "")),
            candidate_generation=str(row.get("candidate_generation", "")),
        )
        for field in ("candidate_sha", "tree_sha", "candidate_generation"):
            if requested.get(field) != getattr(identity, field):
                code = "CANDIDATE_GENERATION_MISMATCH" if field == "candidate_generation" else "CANDIDATE_BINDING_MISMATCH"
                _refuse(code, f"requested {task_id} {field} does not match the verified matrix")
        identities.append(identity)
    return tuple(identities)


def _mechanical_actions(document: Mapping[str, object]) -> tuple[Mapping[str, object], ...]:
    result: list[Mapping[str, object]] = []
    candidates = document.get("candidates")
    adjudications = document.get("adjudications")
    if not isinstance(candidates, list) or not isinstance(adjudications, list):
        _refuse("MATRIX_INVALID", "matrix candidate and adjudication records are required")
    for candidate in candidates:
        if not isinstance(candidate, Mapping):
            _refuse("MATRIX_INVALID", "candidate records must be objects")
        action = candidate.get("allowed_mechanical_action")
        if action != "NONE":
            result.append(_freeze({"scope": "candidate", "task_id": candidate["task_id"], "action": action}))  # type: ignore[arg-type]
    for adjudication in adjudications:
        if not isinstance(adjudication, Mapping):
            _refuse("MATRIX_INVALID", "adjudication records must be objects")
        action = adjudication.get("allowed_mechanical_action")
        if action != "NONE":
            result.append(
                _freeze(
                    {
                        "scope": "adjudication",
                        "adjudication_id": adjudication["adjudication_id"],
                        "subject_task_ids": adjudication["subject_task_ids"],
                        "action": action,
                    }
                )  # type: ignore[arg-type]
            )
    return tuple(result)


def _validate_requested_actions(binding: Mapping[str, object], document: Mapping[str, object]) -> None:
    requested = binding.get("requested_actions")
    adjudications = document.get("adjudications")
    if not isinstance(requested, (list, tuple)) or not isinstance(adjudications, list):
        _refuse("REQUEST_ACTION_INVALID", "requested actions and verified adjudications must be arrays")
    by_id = {
        item.get("adjudication_id"): item
        for item in adjudications
        if isinstance(item, Mapping)
    }
    seen: set[str] = set()
    for item in requested:
        if not isinstance(item, Mapping) or set(item) != _REQUESTED_ACTION_FIELDS:
            _refuse("REQUEST_ACTION_INVALID", "each requested action must have the exact adjudication-scoped fields")
        adjudication_id = item.get("adjudication_id")
        adjudication = by_id.get(adjudication_id)
        if not isinstance(adjudication, Mapping):
            _refuse("REQUEST_ACTION_SCOPE_INVALID", "requested action does not name a verified adjudication")
        subject_task_ids = adjudication.get("subject_task_ids")
        if item.get("subject_task_ids") != subject_task_ids:
            _refuse("REQUEST_ACTION_SCOPE_INVALID", "requested action task scope must equal its adjudication scope")
        action = adjudication.get("allowed_mechanical_action")
        if not isinstance(action, Mapping) or item.get("action_id") != action.get("action_id"):
            _refuse("REQUEST_ACTION_UNLICENSED", "requested action is not licensed by its verified adjudication")
        if adjudication_id in seen:
            _refuse("REQUEST_ACTION_INVALID", "an adjudication action may be requested only once")
        seen.add(str(adjudication_id))


def validate_g02_candidate_binding(
    matrix_path: Path,
    requested_candidates: Mapping[str, Mapping[str, object]],
    repo_root: Path,
) -> ValidatedMatrix:
    """Verify a complete matrix, then bind G02 to its exact immutable generations.

    ``requested_candidates`` is a mapping with the six frozen task IDs plus a
    reserved ``$binding`` record. The record supplies the caller's expected
    digest, ordered root vector, integration constraints, and requested actions.
    Each task entry supplies its exact candidate SHA, tree SHA, and generation.
    """

    document = _read_and_verify(Path(matrix_path), Path(repo_root))
    binding, root_order = _validate_request_shape(requested_candidates)

    digest = binding.get("matrix_digest")
    if not isinstance(digest, str) or digest != document.get("matrix_digest"):
        _refuse("MATRIX_DIGEST_MISMATCH", "requested matrix digest does not match the verified artifact")
    if root_order != tuple(document.get("root_task_ids", ())):
        _refuse("ROOT_BINDING_MISMATCH", "requested root vector does not match the verified matrix order")

    identities = _candidate_bindings(requested_candidates, document)
    integration_order = document.get("integration_order")
    constraints = integration_order.get("constraints") if isinstance(integration_order, Mapping) else None
    if not isinstance(constraints, list) or binding.get("integration_order_constraints") != constraints:
        _refuse("INTEGRATION_ORDER_MISMATCH", "requested integration-order constraints differ from the verified matrix")
    _validate_requested_actions(binding, document)

    return ValidatedMatrix(
        matrix_digest=digest,
        root_task_ids=root_order,
        candidates=identities,
        allowed_mechanical_actions=_mechanical_actions(document),
        integration_order_constraints=tuple(_freeze(item) for item in constraints),  # type: ignore[arg-type]
    )


__all__ = ["CandidateIdentity", "ValidatedMatrix", "validate_g02_candidate_binding"]
