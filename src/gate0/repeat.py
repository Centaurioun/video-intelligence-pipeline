"""Retry identity and read-only repeatability comparison helpers."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from gate0.canonical_json import canonical_bytes
from gate0.failure import AttemptRecord
from gate0.identity import digest_bytes, opaque_id, validate_digest


def idempotency_key(run_id: str, stage: str, input_digest: str, config_digest: str, tool_environment_digest: str) -> str:
    # Length-prefixing makes the joined-byte scope unambiguous while remaining
    # independent of target rows (which are compared separately for retries).
    parts = (run_id, stage, input_digest, config_digest, tool_environment_digest)
    joined = b"".join(len(part.encode("utf-8")).to_bytes(8, "big") + part.encode("utf-8") for part in parts)
    return digest_bytes(joined)


def can_retry(previous: AttemptRecord, candidate: AttemptRecord) -> bool:
    return (previous.sealed and candidate.retry_of == previous.attempt_id and previous.retry_of is None and previous.error_class == "TRANSIENT_IO" and candidate.error_class == previous.error_class and previous.run_id == candidate.run_id and previous.stage == candidate.stage and previous.input_digest == candidate.input_digest and previous.config_digest == candidate.config_digest and previous.tool_environment_digest == candidate.tool_environment_digest and previous.target_set_digest == candidate.target_set_digest)


# Spec section 6: "Runtime/host/RSS/thermal/timing may differ as observations
# and are excluded from identity".  The split below is therefore explicit and
# closed rather than a blanket deletion of the `runtime` subtree:
#
#   * IDENTITY_BEARING_RUNTIME_KEYS are the declared `$defs.runtime` fields of
#     schemas/gate0/run_manifest.json.  Tool/runtime identity is an
#     identity-bearing fact: two replays that differ only in
#     `tool_environment_digest` are DIFFERENT, not equal.
#   * OBSERVATION_ONLY_RUNTIME_KEYS are pure host observations.  They may
#     differ between replays and never contribute to identity.
IDENTITY_BEARING_RUNTIME_KEYS = frozenset({
    "python_version",
    "os_release_digest",
    "runtime_executable_digest",
    "dependency_lock_digest",
    "config_digest",
    "blas_thread_control_digest",
    "tool_environment_digest",
})

OBSERVATION_ONLY_RUNTIME_KEYS = frozenset({
    "host", "rss", "timing", "timing_ms", "thermal", "temperature",
})

# A `runtime` mapping is the declared container of runtime identity; its
# observation-only members are removed but its identity members are retained.
_RUNTIME_IDENTITY_CONTAINERS = frozenset({"runtime"})

# The identity-bearing top-level fields of a persisted run record (spec section
# 6 repeatability projection: source/window/target mapping, representations,
# ranking, complete candidate identity/order, the metrics/config digests, and
# the declared identity-bearing runtime/tool fields).  `runtime` is projected as
# a container: `repeat_projection` strips its observation-only members
# (`timing_ms`/`rss`/`host`/`thermal`/`temperature`) and keeps the declared
# identity members, so a changed `tool_environment_digest` is a measured
# difference while a changed timing is not.
REPEAT_IDENTITY_KEYS: tuple[str, ...] = (
    "config_digest",
    "metrics_digest",
    "ranking_digest",
    "ranked_candidates",
    "representation_digests",
    "runtime",
    "sample_manifest_digest",
    "source_revision_ids",
)

# The frozen-input identity fields `frozen_input_digest` digests (kept in step
# with that function).  Callers compare the declared top-level fields against
# this persisted sub-record; the digest itself is always re-derived.
FROZEN_INPUT_IDENTITY_KEYS: tuple[str, ...] = (
    "source_revision_ids",
    "sample_manifest_digest",
    "representation_digests",
    "ranking_digest",
    "metrics_digest",
    "config_digest",
)


def repeat_projection(value: Any) -> Any:
    """Return an identity-bearing projection, excluding host observations.

    Host observations (``host``/``rss``/``thermal``/``temperature``/``timing``/
    ``timing_ms``) are dropped wherever they appear, on the authority of spec
    section 6.  A ``runtime`` mapping is *not* dropped wholesale: its declared
    identity fields (:data:`IDENTITY_BEARING_RUNTIME_KEYS`) are retained, and it
    collapses away only when nothing identity-bearing is left.
    """
    if isinstance(value, Mapping):
        projected: dict[str, Any] = {}
        for key, item in sorted(value.items(), key=lambda pair: str(pair[0])):
            name = str(key)
            if name in OBSERVATION_ONLY_RUNTIME_KEYS:
                continue
            nested = repeat_projection(item)
            if name in _RUNTIME_IDENTITY_CONTAINERS and isinstance(item, Mapping) and not nested:
                continue
            projected[name] = nested
        return projected
    if isinstance(value, (list, tuple)):
        return [repeat_projection(item) for item in value]
    return value


def repeat_identity_projection(record: Any, keys: Sequence[str] = REPEAT_IDENTITY_KEYS) -> Any:
    """Project the spec section-6 identity fields of a persisted record.

    Returns ``None`` for a value that is not a mapping, so a caller can name the
    absent side of a comparison instead of comparing an empty projection.
    """
    if not isinstance(record, Mapping):
        return None
    return repeat_projection({key: record[key] for key in keys if key in record})


def _first_difference(left: Any, right: Any, path: str = "$") -> str | None:
    if type(left) is not type(right):
        return path
    if isinstance(left, Mapping):
        for key in sorted(set(left) | set(right), key=str):
            if key not in left or key not in right:
                return f"{path}.{key}"
            found = _first_difference(left[key], right[key], f"{path}.{key}")
            if found:
                return found
        return None
    if isinstance(left, list):
        for index, (a, b) in enumerate(zip(left, right)):
            found = _first_difference(a, b, f"{path}[{index}]")
            if found:
                return found
        return None if len(left) == len(right) else f"{path}[{min(len(left), len(right))}]"
    return None if left == right else path


@dataclass(frozen=True)
class RepeatComparison:
    equal: bool
    first_difference: str | None = None
    evidence_state: str = "MEASURED"


def compare_replays(expected: Any, observed: Any) -> RepeatComparison:
    left, right = repeat_projection(expected), repeat_projection(observed)
    difference = _first_difference(left, right)
    return RepeatComparison(difference is None, difference)


# The two modes that a repeat attempt can be bound to. Only these may name a
# repeat observation: an unknown mode is a provenance error, not a new mode.
REPEAT_MODES = frozenset({"frozen-index", "full-pipeline"})


def repeat_observation_id(kind: str, name: str) -> str:
    """The DETERMINISTIC opaque identity of one side of a repeat comparison.

    ``$defs.id`` forbids ``:`` (``^[a-z0-9][a-z0-9_-]{0,127}$``), so the
    historical ``f"predecessor:{run_id}"`` literal could not be persisted as its
    own schema required. Deriving the id from the stable ``name`` instead keeps
    it deterministic for a given predecessor/attempt, which is what mode-scoped
    idempotency is keyed on, while remaining schema-conformant.
    """
    return opaque_id(kind, {"name": name})


@dataclass(frozen=True)
class RepeatObservation:
    """An immutable, independently identified repeat projection observation.

    APPROACH_A requires two DISTINCT provenance identities behind every
    ``MEASURED EQUAL`` repeat: the frozen predecessor authority and the
    independently produced repeat attempt observation. This type carries that
    identity (``attempt_id``/``predecessor_run_id``/``mode``) together with the
    canonical identity projection it observed.

    BOTH digests are SELF-VERIFYING, never trusted inputs:

    * ``projection_digest`` is re-derived by ``__post_init__`` from
      ``projection``: a caller cannot mint a matching digest for a projection
      that was not canonicalised by this module.
    * ``frozen_input_digest`` is re-derived by ``__post_init__`` from the
      observation's OWN ``projection`` via
      :func:`frozen_input_digest` (``REPEAT_IDENTITY_KEYS`` carries every
      frozen-input identity key), so a caller cannot mint a frozen-input
      identity that this module would accept and
      ``gate0.stages.report.measure_repeat_comparison`` would then treat as
      measured input identity. The value is mode-bound: the same projection
      yields a different digest for ``frozen-index`` and ``full-pipeline``.

    What is authenticated is the CONTENT BINDING of both digests to this
    observation's projection and mode -- not the provenance of the caller who
    supplied ``attempt_id``/``predecessor_run_id``. What is NOT authenticated is
    the authenticity of a whole persisted manifest: see
    ``gate0.cli._sealed_comparison`` for that boundary (V-REPEAT-001, which
    requires an owner ruling). :func:`build_repeat_observation` remains the only
    production constructor.
    """

    attempt_id: str
    predecessor_run_id: str
    mode: str
    frozen_input_digest: str
    projection: Mapping[str, Any]
    projection_digest: str

    def __post_init__(self) -> None:
        if not isinstance(self.attempt_id, str) or not self.attempt_id:
            raise ValueError("repeat observation identity is required")
        if not isinstance(self.predecessor_run_id, str) or not self.predecessor_run_id:
            raise ValueError("repeat observation identity is required")
        if self.mode not in REPEAT_MODES:
            raise ValueError("unknown repeat mode")
        # Exact lowercase sha256 hex, not a length-only check.
        validate_digest(self.frozen_input_digest)
        if not isinstance(self.projection, Mapping):
            raise ValueError("repeat observation projection unavailable")
        expected = digest_bytes(canonical_bytes(repeat_projection(self.projection)))
        if self.projection_digest != expected:
            raise ValueError("repeat observation projection digest mismatch")
        # R9 DEFECT 3 / V-REPEAT-003: the frozen-input identity is CONTENT-BOUND.
        # `REPEAT_IDENTITY_KEYS` carries every frozen-input identity key, so the
        # expected mode-bound digest is re-derived from THIS observation's own
        # projection; a caller-authored literal that does not bind to the
        # observation's content is refused instead of being measured.
        try:
            derived = frozen_input_digest(self.mode, self.projection)
        except (TypeError, ValueError) as exc:
            raise ValueError(
                "repeat observation frozen-input identity is not derivable from its projection"
            ) from exc
        if self.frozen_input_digest != derived:
            raise ValueError("repeat observation frozen-input digest mismatch")


def build_repeat_observation(*, attempt_id: str, predecessor_run_id: str, mode: str,
                             produced_record: Mapping[str, Any],
                             frozen_input_digest_value: str | None = None) -> RepeatObservation:
    """Build a repeat observation, always DERIVING its identities.

    The caller supplies provenance and the produced record; BOTH the projection
    digest and the mode-bound frozen-input digest are computed here from
    ``produced_record`` via :func:`frozen_input_digest`. A caller-authored
    digest can therefore never become measured identity, and
    :class:`RepeatObservation` re-derives the frozen-input identity from the
    canonical projection a second time, so the class itself refuses a
    caller-authored value even when the builder is bypassed.

    ``frozen_input_digest_value`` is accepted only for backward compatibility
    with existing call sites. It is NOT authoritative: it must equal the value
    derived from ``produced_record`` and a mismatch raises ``ValueError``, so a
    caller cannot supply an arbitrary shared digest (the R7 DEFECT 3
    falsification: two observations built from one record with one arbitrary
    ``"0" * 64`` digest) and have it become measured input identity.
    """
    projected = repeat_identity_projection(produced_record)
    if not isinstance(projected, Mapping):
        raise ValueError("repeat observation projection unavailable")
    canonical = repeat_projection(projected)
    derived = frozen_input_digest(mode, produced_record)
    if frozen_input_digest_value is not None and frozen_input_digest_value != derived:
        raise ValueError("repeat observation frozen-input digest mismatch")
    return RepeatObservation(
        attempt_id=attempt_id,
        predecessor_run_id=predecessor_run_id,
        mode=mode,
        frozen_input_digest=derived,
        projection=canonical,
        projection_digest=digest_bytes(canonical_bytes(canonical)),
    )


class RepeatExecutor(Protocol):
    """The mode-specific boundary that produces an independent repeat record.

    It is invoked exactly once per measured repeat attempt with the frozen
    predecessor record and the run/config/input locations, and returns the
    independently produced repeat RECORD (a mapping shaped like a persisted run
    record).

    The return value is a RECORD and nothing else: it must NOT return ``equal``,
    a comparison status, or a projection digest. Comparison identity is derived
    from the produced record by :func:`build_repeat_observation` and decided by
    the sealed comparison closure, so a repeat attempt can never assert its own
    equality. A production invocation has no executor (the seam is keyword-only
    and absent from ``main``), so the production CLI fails closed instead of
    replaying predecessor bytes.
    """

    def __call__(self, *, mode: str, predecessor: Mapping[str, Any], run_dir: Path,
                 config_path: Path, input_root: Path) -> Mapping[str, Any]:
        ...


def frozen_input_digest(mode: str, manifest: Mapping[str, Any]) -> str:
    """Digest the exact ordered frozen-input object required by T10."""
    if mode not in {"frozen-index", "full-pipeline"}:
        raise ValueError("mode must be frozen-index or full-pipeline")
    supplied = manifest.get("frozen_input")
    if supplied is not None:
        if not isinstance(supplied, Mapping):
            raise ValueError("frozen input provenance mode mismatch")
        frozen = dict(supplied)
        stored_mode = frozen.pop("mode", None)
        if stored_mode is not None and stored_mode != mode:
            raise ValueError("frozen input provenance mode mismatch")
    else:
        frozen = {"source_revision_ids": manifest.get("source_revision_ids", []), "sample_manifest_digest": manifest.get("sample_manifest_digest", ""), "representation_digests": manifest.get("representation_digests", []), "ranking_digest": manifest.get("ranking_digest", ""), "metrics_digest": manifest.get("metrics_digest", ""), "config_digest": manifest.get("config_digest", "")}
        frozen["mode"] = mode
    required = {"mode", "source_revision_ids", "sample_manifest_digest", "representation_digests", "ranking_digest", "metrics_digest", "config_digest"}
    frozen["mode"] = mode
    if set(frozen) != required:
        raise ValueError("frozen input provenance fields mismatch")
    return digest_bytes(canonical_bytes(frozen))
