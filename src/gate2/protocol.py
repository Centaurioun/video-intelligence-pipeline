"""Gate-2 preregistration inputs I1-I10, freeze sealing (I10), preconditions P1-P8.

Design reference: approved G2-WP1 design sections 9.2-9.3.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any, Mapping

import re

from gate0.identity import digest_json
from gate2 import MAX_CONCURRENCY_WITHOUT_NEW_MEASUREMENT

I_FIELDS = (
    "workload_identity",
    "configuration_identity",
    "fault_capacity_protocol",
    "metric_definitions",
    "experiment_bounds",
    "classification_rule",
    "evidence_class_declaration",
    "run_attempt_identity",
    "policy_authority",
)

CANONICAL_EVIDENCE_CLASSES = frozenset({
    "MEASURED",
    "MATCHED",
    "VISUALLY_OBSERVED",
    "AUDIO_OBSERVED",
    "EDITORIAL_INFERENCE",
})

_MECHANISM_TOKENS = (
    "redis", "kafka", "qdrant", "lance", "sqlite", "celery", "rabbitmq",
    "zookeeper", "nats", "lease", "durable queue", "durable scheduler",
    "vector service", "drive materializer", "proxy service",
)



class ProtocolError(ValueError):
    """A protocol input, seal or precondition is invalid.  Fail closed."""


# Word-boundary matching: a substring test would reject ordinary words such as
# "release", which contains "lease".
_MECHANISM_PATTERN = re.compile(
    r"(?<![A-Za-z0-9])(?:" + "|".join(re.escape(token) for token in _MECHANISM_TOKENS)
    + r")(?![A-Za-z])",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class ProtocolInputs:
    workload_identity: Mapping[str, Any]
    configuration_identity: Mapping[str, Any]
    fault_capacity_protocol: Mapping[str, Any]
    metric_definitions: Mapping[str, Any]
    experiment_bounds: Mapping[str, Any]
    classification_rule: Mapping[str, Any]
    evidence_class_declaration: Mapping[str, Any]
    run_attempt_identity: Mapping[str, Any]
    policy_authority: Mapping[str, Any]
    bindings: Mapping[str, str]
    upstream_bindings_frozen: bool = True

    def canonical_payload(self) -> dict[str, Any]:
        return {name: dict(getattr(self, name)) for name in I_FIELDS} | {
            "bindings": dict(self.bindings)
        }

    def seal(self) -> "SealedProtocol":
        payload = self.canonical_payload()
        _reject_placeholders(payload)
        _reject_mechanism_preselection(payload)
        _require_evidence_classes(self.evidence_class_declaration)
        return SealedProtocol(inputs=self, freeze_digest=digest_json(payload))


@dataclass(frozen=True)
class SealedProtocol:
    inputs: ProtocolInputs
    freeze_digest: str

    def verify(self, observed: Mapping[str, Any]) -> bool:
        """Recompute the seal over an observed payload.

        ``observed`` supplies a subset of the sealed inputs; unspecified fields
        come from the sealed inputs, so any tampered field is detected.
        """
        payload = self.inputs.canonical_payload()
        if not isinstance(observed, Mapping):
            raise ProtocolError("observed payload must be a mapping")
        for key, value in observed.items():
            if key not in payload:
                raise ProtocolError(f"unknown protocol input: {key}")
            if not isinstance(value, Mapping):
                raise ProtocolError(f"protocol input {key} must be a mapping")
            payload[key] = dict(value)
        if digest_json(payload) != self.freeze_digest:
            raise ProtocolError("freeze digest mismatch")
        return True

    def to_dict(self) -> dict[str, Any]:
        return {"freeze_digest": self.freeze_digest, "inputs": self.inputs.canonical_payload()}


@dataclass(frozen=True)
class PreconditionResult:
    met: tuple[str, ...]
    unmet: tuple[str, ...]

    @property
    def all_met(self) -> bool:
        return not self.unmet


def _reject_placeholders(payload: Mapping[str, Any]) -> None:
    placeholders = {"", "todo", "tbd", "xxx", "placeholder", "changeme", "0" * 64}

    def walk(value: Any, path: str) -> None:
        if isinstance(value, Mapping):
            for key, item in value.items():
                walk(item, f"{path}.{key}")
        elif isinstance(value, (list, tuple)):
            for index, item in enumerate(value):
                walk(item, f"{path}[{index}]")
        elif isinstance(value, str):
            if value.strip().casefold() in placeholders:
                raise ProtocolError(f"placeholder value at {path}")
        elif value is None:
            raise ProtocolError(f"null value at {path}")

    walk(payload, "inputs")


def _reject_mechanism_preselection(payload: Mapping[str, Any]) -> None:
    def walk(value: Any) -> None:
        if isinstance(value, Mapping):
            for item in value.values():
                walk(item)
        elif isinstance(value, (list, tuple)):
            for item in value:
                walk(item)
        elif isinstance(value, str):
            match = _MECHANISM_PATTERN.search(value)
            if match:
                raise ProtocolError(f"mechanism preselection: {match.group(0)}")

    walk(payload)


def _require_evidence_classes(declaration: Mapping[str, Any]) -> None:
    if not declaration:
        raise ProtocolError("evidence class declaration must not be empty")
    for name, value in declaration.items():
        if value not in CANONICAL_EVIDENCE_CLASSES:
            raise ProtocolError(f"invalid evidence class for {name}: {value!r}")


def check_preconditions(sealed: SealedProtocol) -> PreconditionResult:
    """Evaluate P1-P8.  Any unmet precondition yields BR-9 PRECONDITION_UNMET."""
    inputs_ = sealed.inputs
    met: list[str] = []
    unmet: list[str] = []

    def record(ok: bool, name: str) -> None:
        (met if ok else unmet).append(name)

    protocol = inputs_.fault_capacity_protocol
    record(bool(inputs_.workload_identity), "P1")
    record(bool(inputs_.configuration_identity), "P2")
    record(isinstance(protocol.get("seed"), int)
           and int(protocol.get("repetitions", 0)) >= 1, "P3")
    record(bool(inputs_.policy_authority.get("policy_decision_id")), "P4")
    record(_all_numeric(inputs_.experiment_bounds), "P5")
    record(bool(inputs_.upstream_bindings_frozen), "P6")
    record(inputs_.configuration_identity.get("producer",
                                              "deterministic_tool") == "deterministic_tool", "P7")
    record(int(protocol.get("concurrency", 1)) <= MAX_CONCURRENCY_WITHOUT_NEW_MEASUREMENT, "P8")
    return PreconditionResult(tuple(met), tuple(unmet))


def _all_numeric(bounds: Mapping[str, Any]) -> bool:
    return bool(bounds) and all(
        isinstance(value, (int, float)) and not isinstance(value, bool)
        for value in bounds.values()
    )


def with_seed(sealed: SealedProtocol, seed: int) -> SealedProtocol:
    """Return a re-sealed protocol with a different seed (a new generation)."""
    protocol = dict(sealed.inputs.fault_capacity_protocol) | {"seed": seed}
    return replace(sealed.inputs, fault_capacity_protocol=protocol).seal()
