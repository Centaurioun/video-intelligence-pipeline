"""Retry identity and read-only repeatability comparison helpers."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from gate0.canonical_json import canonical_bytes
from gate0.failure import AttemptRecord
from gate0.identity import digest_bytes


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
# ranking, complete candidate identity/order, and the metrics/config digests).
REPEAT_IDENTITY_KEYS: tuple[str, ...] = (
    "config_digest",
    "metrics_digest",
    "ranking_digest",
    "ranked_candidates",
    "representation_digests",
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
