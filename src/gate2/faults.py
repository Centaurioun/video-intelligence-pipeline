"""Test-only Gate-2 fault model: register discipline (G2) and confirmed injection (G1).

There is exactly one rule in this module: **a fault is scoreable only if the
harness can prove that its declared injection point executed.**  Two mechanisms
enforce it.

Three-register coverage contract (G2, adjudication ``G2_FAULT_COVERAGE_REGISTER``)
----------------------------------------------------------------------------------
Every declared :class:`FaultClass` is in exactly one of ``HARNESSED`` /
``NOT_YET_HARNESSED`` / ``UNREACHABLE_TODAY``.  The registers are pairwise
disjoint and exhaustive over the declared set.  Every non-``HARNESSED`` class
carries a MANDATORY non-empty reason.  Exercising a class that is not
``HARNESSED`` RAISES (:class:`FaultClassNotHarnessed`), which is what makes
"no unexercised fault may be silently dropped or counted as evidence"
mechanically checkable: a caller cannot obtain any typed fault record for such a
class, so it can never be scored as a pass.

Confirmed injection (G1, adjudication ``G1_CONFIRMED_INJECTION``)
----------------------------------------------------------------
:class:`InjectionRecord` is the typed record that distinguishes ``INJECTED`` /
``CONSTRUCTED_STATE`` / ``HARNESS_FAILED`` / ``NOT_OBSERVED``.
``confirmed`` (surfaced as ``FaultEvent.confirmed`` / ``RecoveryAssessment``
``injection_confirmed``) may only be ``True`` for an ``INJECTED`` record whose
non-empty ``evidence`` states how the declared injection point was proven to
execute.  A constructed on-disk state is never an observed production failure, a
harness failure is protocol invalidity rather than evidence about the substrate,
and ``NOT_OBSERVED`` is an availability/status condition -- never an evidence
class, a zero, or a deficit.

Test-only by construction
-------------------------
Nothing here is imported by Root-C product code.  The actual fault operations
live in the tests: monkeypatched Root-C seams, a test-only SQLite trigger, or a
constructed temporary DB/file state.  No hook, telemetry, or write is added to
Root-C.

Dependency-free validation
--------------------------
``jsonschema`` is not installed in any available environment and this module
adds no dependency.  :func:`validate_fault_document` is a small hand-written
draft-2020-12-subset validator over ``schemas/gate2/fault_recovery.json``.  The
exposed key/enum/register sets (:data:`FAULT_SPEC_FIELDS`,
:data:`INJECTION_POINTS`, :data:`FAULT_REGISTERS`, ...) are the same structure
the schema document declares, and the pinning test asserts that equality.
"""
from __future__ import annotations

from dataclasses import dataclass, fields
from enum import Enum
import json
from pathlib import Path
import re
from typing import Any, Mapping, Optional, Sequence, Tuple

from gate0.identity import opaque_id
from gate2.contracts import FaultEvent, FaultSpec, RecoveryAssessment

__all__ = (
    "AVAILABILITY_VALUES",
    "CONSTRUCTED_STATE",
    "COVERAGE_REGISTER_FIELDS",
    "DeclaredFault",
    "FAULT_CLASSES",
    "FAULT_EVENT_FIELDS",
    "FAULT_REGISTERS",
    "FAULT_SPEC_FIELDS",
    "FaultClass",
    "FaultClassNotHarnessed",
    "FaultClassNotRegistered",
    "FaultClassRegisterEntry",
    "FaultConfirmationError",
    "FaultCoverageRegister",
    "FaultDocumentError",
    "FaultInjectionPointNotDeclared",
    "FaultModelError",
    "HARNESSED",
    "HARNESS_FAILED",
    "HARNESS_FAILED_INJECTION_POINT",
    "INJECTED",
    "INJECTION_KINDS",
    "INJECTION_POINTS",
    "INJECTION_RECORD_FIELDS",
    "InjectionKind",
    "InjectionOutcome",
    "InjectionRecord",
    "NOT_OBSERVED",
    "NOT_YET_HARNESSED",
    "RECORD_ID_KINDS",
    "RECORD_ID_SEED_KEYS",
    "RECORD_KINDS",
    "RECOVERY_ASSESSMENT_FIELDS",
    "UNREACHABLE_TODAY",
    "declare_fault",
    "fault_coverage_register",
    "fault_event_document",
    "fault_record_id",
    "fault_schema",
    "fault_spec_document",
    "inject_declared_fault",
    "injection_record_document",
    "record_constructed_state",
    "record_harness_failure",
    "record_unobserved",
    "require_valid_fault_document",
    "validate_fault_document",
    "validate_fault_rows",
)

# --------------------------------------------------------------------------
# closed vocabularies
# --------------------------------------------------------------------------

HARNESSED = "HARNESSED"
NOT_YET_HARNESSED = "NOT_YET_HARNESSED"
UNREACHABLE_TODAY = "UNREACHABLE_TODAY"

#: The three pairwise-disjoint, exhaustive coverage registers (G2).
FAULT_REGISTERS: tuple[str, ...] = (HARNESSED, NOT_YET_HARNESSED, UNREACHABLE_TODAY)

INJECTED = "INJECTED"
CONSTRUCTED_STATE = "CONSTRUCTED_STATE"
HARNESS_FAILED = "HARNESS_FAILED"
NOT_OBSERVED = "NOT_OBSERVED"

AVAILABILITY_VALUES: tuple[str, ...] = ("OBSERVED", "NOT_OBSERVED")

#: Reserved injection-point value that declares the harness could NOT prove it
#: reached the declared point.  It is part of the closed injection vocabulary so
#: the harness-failure distinction is derivable from the frozen ``FaultEvent``
#: alone, without hidden cross-call state.
HARNESS_FAILED_INJECTION_POINT = "harness.injection_not_proven"

#: Wire discriminators of the closed fault/recovery record union.
RECORD_KINDS: tuple[str, ...] = (
    "FAULT_SPEC",
    "FAULT_EVENT",
    "INJECTION_RECORD",
    "RECOVERY_ASSESSMENT",
    "FAULT_COVERAGE_REGISTER",
)

#: Opaque-identifier kind of each derivable ``record_id``.
#:
#: ``FAULT_EVENT`` and ``RECOVERY_ASSESSMENT`` are pinned by the Task-8 bundle
#: serializer (``gate2.artifacts.fault_event_document`` /
#: ``recovery_document``) and must stay byte-identical to it.
RECORD_ID_KINDS: Mapping[str, str] = {
    "FAULT_SPEC": "faultspec",
    "FAULT_EVENT": "fault",
    "RECOVERY_ASSESSMENT": "recovery",
    "FAULT_COVERAGE_REGISTER": "register",
}

#: The identity keys each derivable ``record_id`` is seeded from.  Deriving from
#: identity the row already carries is deliberate: a row that already carries an
#: equivalent identity is never duplicated into a second state slot.
RECORD_ID_SEED_KEYS: Mapping[str, tuple[str, ...]] = {
    "FAULT_SPEC": ("fault_id",),
    "FAULT_EVENT": ("run_id", "attempt_id", "event_id"),
    "RECOVERY_ASSESSMENT": ("run_id", "attempt_id", "assessment_id"),
    "FAULT_COVERAGE_REGISTER": ("schema_version", "scope"),
}

#: Exact wire/field names of the frozen fault/recovery documents, including the
#: canonical ``record_id`` row identity every JSONL row must carry.
FAULT_SPEC_FIELDS: tuple[str, ...] = (
    "record_id", "fault_id", "fault_class", "injection_point", "schedule", "restart_boundary", "repetitions",
)
FAULT_EVENT_FIELDS: tuple[str, ...] = (
    "record_id", "event_id", "fault_id", "run_id", "attempt_id", "injection_point", "confirmed",
)
INJECTION_RECORD_FIELDS: tuple[str, ...] = (
    "record_id", "event_id", "fault_id", "fault_class", "injection_point", "kind",
    "confirmed", "evidence", "reason",
)
RECOVERY_ASSESSMENT_FIELDS: tuple[str, ...] = (
    "record_id",
) + tuple(field.name for field in fields(RecoveryAssessment))
COVERAGE_REGISTER_FIELDS: tuple[str, ...] = (
    "record_id", "schema_version", "scope", "harnessed", "not_yet_harnessed", "unreachable_today",
)


class FaultClass(str, Enum):
    """Declared fault classes: the current Root-F design section 8 fault families.

    The historical 13-member ``FaultClass`` list is explicitly NOT inherited
    (adjudication ``REJECTED_PER_F_DESIGN_SECTION_3``); these classes model the
    current design's eight families, split where a family has two independently
    checkable boundaries and extended with the classes the L survey proved
    reachable (``ROW_BYTE_DISAGREEMENT``) or structurally unreachable
    (process death, power loss, hard-kill staging residue).
    """

    # family 1 -- interruption before / after the source is marked IN_PROGRESS
    PRE_IN_PROGRESS_INTERRUPTION = "PRE_IN_PROGRESS_INTERRUPTION"
    POST_IN_PROGRESS_INTERRUPTION = "POST_IN_PROGRESS_INTERRUPTION"
    # family 2 -- partial vector append
    PARTIAL_VECTOR_APPEND = "PARTIAL_VECTOR_APPEND"
    # family 3 -- SQLite transaction abort
    SQLITE_TRANSACTION_ABORT = "SQLITE_TRANSACTION_ABORT"
    # family 4 -- test-only manifest-mirror wrapper failing after the DB commit
    MANIFEST_MIRROR_POST_COMMIT_FAILURE = "MANIFEST_MIRROR_POST_COMMIT_FAILURE"
    # family 5 -- separately tested committed-state corruptions
    MANIFEST_MIRROR_AHEAD_OF_SQLITE = "MANIFEST_MIRROR_AHEAD_OF_SQLITE"
    SHORT_VECTOR_FILE = "SHORT_VECTOR_FILE"
    MISALIGNED_COMMITTED_BYTES = "MISALIGNED_COMMITTED_BYTES"
    ROW_BYTE_DISAGREEMENT = "ROW_BYTE_DISAGREEMENT"
    # family 6 -- thumbnail publication failure after source commit
    THUMBNAIL_PUBLICATION_FAILURE = "THUMBNAIL_PUBLICATION_FAILURE"
    # family 7 -- source read/probe/embed failure with later-source continuation
    SOURCE_READ_OR_EMBED_FAILURE = "SOURCE_READ_OR_EMBED_FAILURE"
    # family 8 -- invocation-level writer-lock contention
    CONCURRENT_WRITER_CONTENTION = "CONCURRENT_WRITER_CONTENTION"
    # structurally unreachable today (recorded, never scored)
    PROCESS_TERMINATION_BETWEEN_FSYNC_AND_COMMIT = "PROCESS_TERMINATION_BETWEEN_FSYNC_AND_COMMIT"
    POWER_LOSS_FSYNC_DURABILITY = "POWER_LOSS_FSYNC_DURABILITY"
    HARD_KILL_STAGING_RESIDUE = "HARD_KILL_STAGING_RESIDUE"


class InjectionKind(str, Enum):
    """Closed kinds of a typed injection record (G1)."""

    INJECTED = INJECTED
    CONSTRUCTED_STATE = CONSTRUCTED_STATE
    HARNESS_FAILED = HARNESS_FAILED
    NOT_OBSERVED = NOT_OBSERVED


FAULT_CLASSES: tuple[str, ...] = tuple(member.value for member in FaultClass)
INJECTION_KINDS: tuple[str, ...] = tuple(member.value for member in InjectionKind)


# --------------------------------------------------------------------------
# the declared register assignment (single source of truth)
# --------------------------------------------------------------------------

#: ``(fault_class, injection_points, harnessed_by)`` for every HARNESSED class.
_HARNESSED_DECLARATIONS: tuple[tuple[FaultClass, tuple[str, ...], tuple[str, ...]], ...] = (
    (
        FaultClass.PRE_IN_PROGRESS_INTERRUPTION,
        ("indexer.image_embedder", "indexer.sample_one_pass"),
        ("test_t6_pre_in_progress_abort_residue_only",),
    ),
    (
        FaultClass.PARTIAL_VECTOR_APPEND,
        ("storage.append_source_segment.vector_payload",),
        (
            "test_t6_partial_vector_append_real_write_seam",
            "test_t6_constructed_tail_labeled_not_observed_crash",
            "test_t6_unconfirmed_wrong_point_and_harness_failure_are_distinguished",
        ),
    ),
    (
        FaultClass.SQLITE_TRANSACTION_ABORT,
        ("storage.append_source_segment.sqlite_transaction",),
        (
            "test_t6_sqlite_abort_tail_repaired_on_resume",
            "test_t6_confirmed_fault_scores_observed_recovery_positive_control",
        ),
    ),
    (
        FaultClass.MANIFEST_MIRROR_POST_COMMIT_FAILURE,
        ("storage._write_manifest_mirror_from_paths",),
        ("test_t6_manifest_mirror_post_commit_failure_durable_rows",),
    ),
    (
        FaultClass.MANIFEST_MIRROR_AHEAD_OF_SQLITE,
        ("search.open_generation_for_query", "storage.reconcile_vector_tail"),
        ("test_t6_query_path_unaligned_bytes_refused",),
    ),
    (
        FaultClass.SHORT_VECTOR_FILE,
        ("search.open_generation_for_query", "storage.reconcile_vector_tail"),
        ("test_t6_query_path_unaligned_bytes_refused",),
    ),
    (
        FaultClass.MISALIGNED_COMMITTED_BYTES,
        ("search.open_generation_for_query", "storage.reconcile_vector_tail"),
        ("test_t6_query_path_unaligned_bytes_refused",),
    ),
    (
        FaultClass.ROW_BYTE_DISAGREEMENT,
        ("storage.reconcile_vector_tail",),
        ("test_t6_row_byte_disagreement_writer_reconciliation",),
    ),
    (
        FaultClass.CONCURRENT_WRITER_CONTENTION,
        ("indexer.index_inputs.writer_lock",),
        ("test_t6_lock_paused_first_writer_refuses_second",),
    ),
)

#: ``(fault_class, injection_points, reason)`` -- reachable in principle, no
#: harness in THIS apparatus (blueprint ``do_not_add_duplicates``).
_NOT_YET_HARNESSED_DECLARATIONS: tuple[tuple[FaultClass, tuple[str, ...], str], ...] = (
    (
        FaultClass.POST_IN_PROGRESS_INTERRUPTION,
        ("indexer.append_source_segment",),
        "Reachable in principle at indexer.append_source_segment, but not harnessed here:"
        " the post-IN_PROGRESS abort is already pinned end-to-end by"
        " tests/vip_fvs/adversarial/test_k_resume_determinism.py:257 (which asserts the"
        " IN_PROGRESS residue at :311), and the blueprint's do_not_add_duplicates forbids"
        " re-adding that oracle. It must never be scored as passing from this apparatus.",
    ),
    (
        FaultClass.THUMBNAIL_PUBLICATION_FAILURE,
        ("indexer._publish_thumbnails",),
        "Reachable in principle at indexer._publish_thumbnails, but not harnessed here:"
        " Root-K repaired DELTA-K-5 and the falsification lane already pins the same"
        " oracle at tests/vip_fvs/adversarial/test_k_multisource_falsify.py:940 (and"
        " :914); blueprint do_not_add_duplicates records it as a duplicate node.",
    ),
    (
        FaultClass.SOURCE_READ_OR_EMBED_FAILURE,
        ("indexer.image_embedder", "indexer.probe_stream"),
        "Reachable in principle at indexer.probe_stream / the injected image_embedder, but"
        " not harnessed here: per-source failure isolation and retry are already pinned by"
        " test_k_multisource_falsify.py:188/:823, test_k_cli_falsify.py:310 and"
        " tests/vip_fvs/integration/test_multisource_operational_path.py:119; blueprint"
        " do_not_add_duplicates records it as a duplicate node.",
    ),
)

#: ``(fault_class, reason)`` -- not reachable from any in-process or subprocess
#: test without changing Root-C product code.
_UNREACHABLE_TODAY_DECLARATIONS: tuple[tuple[FaultClass, str], ...] = (
    (
        FaultClass.PROCESS_TERMINATION_BETWEEN_FSYNC_AND_COMMIT,
        "Structurally unreachable today: storage.append_source_segment writes and fsyncs"
        " the vector payload (storage.py:459-463) and then opens the single SQLite"
        " transaction (storage.py:471-519) with no failpoint, counter or callback between"
        " them. An in-process abort leaves the process alive and is therefore not process"
        " death, and obtaining a true SIGKILL boundary would require adding a Root-C hook.",
    ),
    (
        FaultClass.POWER_LOSS_FSYNC_DURABILITY,
        "Structurally unreachable today: fsync durability of directory entries, the SQLite"
        " journal and COMMIT atomicity under power loss require OS-level fault injection,"
        " and the test-only trigger aborts strictly BEFORE the commit point. No durability"
        " claim may be made from this apparatus.",
    ),
    (
        FaultClass.HARD_KILL_STAGING_RESIDUE,
        "Structurally unreachable today: indexer.index_one_source removes its staging"
        " directory in a finally block (indexer.py:240-241), so an in-process abort always"
        " leaves an empty staging tree; only real process death can leave residue, and that"
        " boundary cannot be pinned deterministically without a Root-C hook.",
    ),
)


def _raw_injection_points() -> tuple[str, ...]:
    points = {HARNESS_FAILED_INJECTION_POINT}
    for _, declared, _ in _HARNESSED_DECLARATIONS:
        points.update(declared)
    for _, declared, _ in _NOT_YET_HARNESSED_DECLARATIONS:
        points.update(declared)
    return tuple(sorted(points))


#: Closed injection-point vocabulary: every declared product boundary a fault may
#: name, plus the reserved harness-failure marker.
INJECTION_POINTS: tuple[str, ...] = _raw_injection_points()


class FaultModelError(ValueError):
    """Invalid use of the test-only fault model."""


class FaultClassNotRegistered(FaultModelError):
    """A fault class that is not in any of the three declared registers."""


class FaultClassNotHarnessed(FaultModelError):
    """A declared class that is NOT in the HARNESSED register: refuse to score it."""


class FaultInjectionPointNotDeclared(FaultModelError):
    """An injection point that is not declared for the fault class (or vocabulary)."""


class FaultConfirmationError(FaultModelError):
    """A record claims a confirmation its evidence does not support."""


class FaultDocumentError(FaultModelError):
    """A fault/recovery wire document violates the closed schema."""


def _require_text(**values: str) -> None:
    for name, value in values.items():
        if not isinstance(value, str) or not value.strip():
            raise FaultModelError(f"{name} must be a nonempty string")


# --------------------------------------------------------------------------
# register entries and the coverage register
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class FaultClassRegisterEntry:
    """One declared fault class bound to exactly one register (G2)."""

    fault_class: str
    register: str
    injection_points: tuple[str, ...] = ()
    harnessed_by: tuple[str, ...] = ()
    reason: Optional[str] = None

    def __post_init__(self) -> None:
        _require_text(fault_class=self.fault_class, register=self.register)
        if self.fault_class not in FAULT_CLASSES:
            raise FaultClassNotRegistered(f"UNDECLARED_FAULT_CLASS:{self.fault_class}")
        if self.register not in FAULT_REGISTERS:
            raise FaultModelError(f"UNDECLARED_REGISTER:{self.register}")
        if not isinstance(self.injection_points, tuple) or any(
            point not in INJECTION_POINTS for point in self.injection_points
        ):
            raise FaultInjectionPointNotDeclared(
                f"UNDECLARED_INJECTION_POINT:{self.fault_class}:{self.injection_points!r}"
            )
        if len(set(self.injection_points)) != len(self.injection_points):
            raise FaultModelError(f"DUPLICATE_INJECTION_POINT:{self.fault_class}")
        if not isinstance(self.harnessed_by, tuple) or any(
            not isinstance(node, str) or not node.strip() for node in self.harnessed_by
        ):
            raise FaultModelError(f"INVALID_HARNESSED_BY:{self.fault_class}")
        if self.register is HARNESSED:
            if self.reason is not None:
                raise FaultModelError(f"HARNESSED_CLASS_CARRIES_NO_REASON:{self.fault_class}")
            if not self.injection_points or not self.harnessed_by:
                raise FaultModelError(
                    f"HARNESSED_CLASS_REQUIRES_POINTS_AND_NODES:{self.fault_class}"
                )
        else:
            if not isinstance(self.reason, str) or not self.reason.strip():
                raise FaultModelError(
                    f"NON_HARNESSED_CLASS_REQUIRES_REASON:{self.fault_class}"
                )
            if self.harnessed_by:
                raise FaultModelError(f"NON_HARNESSED_CLASS_HAS_NO_HARNESS:{self.fault_class}")
            if self.register is UNREACHABLE_TODAY and self.injection_points:
                raise FaultModelError(
                    f"UNREACHABLE_CLASS_DECLARES_NO_POINT:{self.fault_class}"
                )
            if self.register is NOT_YET_HARNESSED and not self.injection_points:
                raise FaultModelError(
                    f"NOT_YET_HARNESSED_CLASS_REQUIRES_A_POINT:{self.fault_class}"
                )


@dataclass(frozen=True)
class FaultCoverageRegister:
    """The closed three-register coverage document (G2)."""

    schema_version: str
    scope: str
    entries: tuple[FaultClassRegisterEntry, ...]

    def __post_init__(self) -> None:
        _require_text(schema_version=self.schema_version)
        if self.scope != "synthetic_local":
            raise FaultModelError("FAULT_REGISTER_SCOPE_MUST_BE_SYNTHETIC_LOCAL")
        if not isinstance(self.entries, tuple) or not self.entries:
            raise FaultModelError("FAULT_REGISTER_REQUIRES_ENTRIES")
        declared = [entry.fault_class for entry in self.entries]
        if len(set(declared)) != len(declared):
            raise FaultModelError("REGISTERS_MUST_BE_PAIRWISE_DISJOINT")
        if set(declared) != set(FAULT_CLASSES):
            missing = sorted(set(FAULT_CLASSES) - set(declared))
            raise FaultModelError(f"REGISTERS_MUST_BE_EXHAUSTIVE:missing={missing}")

    @property
    def registers(self) -> Mapping[str, tuple[str, ...]]:
        return {
            register: tuple(
                entry.fault_class for entry in self.entries if entry.register == register
            )
            for register in FAULT_REGISTERS
        }

    def entries_for(self, register: str) -> tuple[FaultClassRegisterEntry, ...]:
        return tuple(entry for entry in self.entries if entry.register == register)

    def entry(self, fault_class: str) -> FaultClassRegisterEntry:
        for entry in self.entries:
            if entry.fault_class == fault_class:
                return entry
        raise FaultClassNotRegistered(f"UNDECLARED_FAULT_CLASS:{fault_class}")

    def document(self) -> dict:
        """The strict-closed wire form of this register."""
        document: dict[str, Any] = {
            "record_kind": "FAULT_COVERAGE_REGISTER",
            "schema_version": self.schema_version,
            "scope": self.scope,
        }
        for register, key in (
            (HARNESSED, "harnessed"),
            (NOT_YET_HARNESSED, "not_yet_harnessed"),
            (UNREACHABLE_TODAY, "unreachable_today"),
        ):
            document[key] = [
                _register_entry_document(entry) for entry in self.entries_for(register)
            ]
        return _with_record_id(document)


def _register_entry_document(entry: FaultClassRegisterEntry) -> dict:
    document: dict[str, Any] = {
        "fault_class": entry.fault_class,
        "register": entry.register,
    }
    if entry.register is HARNESSED:
        document["injection_points"] = list(entry.injection_points)
        document["harnessed_by"] = list(entry.harnessed_by)
    elif entry.register is NOT_YET_HARNESSED:
        document["injection_points"] = list(entry.injection_points)
        document["reason"] = entry.reason
    else:
        document["reason"] = entry.reason
    return document


def _build_coverage_register() -> FaultCoverageRegister:
    entries: list[FaultClassRegisterEntry] = []
    for fault_class, injection_points, harnessed_by in _HARNESSED_DECLARATIONS:
        entries.append(
            FaultClassRegisterEntry(
                fault_class=fault_class.value,
                register=HARNESSED,
                injection_points=tuple(injection_points),
                harnessed_by=tuple(harnessed_by),
            )
        )
    for fault_class, injection_points, reason in _NOT_YET_HARNESSED_DECLARATIONS:
        entries.append(
            FaultClassRegisterEntry(
                fault_class=fault_class.value,
                register=NOT_YET_HARNESSED,
                injection_points=tuple(injection_points),
                reason=reason,
            )
        )
    for fault_class, reason in _UNREACHABLE_TODAY_DECLARATIONS:
        entries.append(
            FaultClassRegisterEntry(
                fault_class=fault_class.value,
                register=UNREACHABLE_TODAY,
                reason=reason,
            )
        )
    return FaultCoverageRegister(
        schema_version="1.0", scope="synthetic_local", entries=tuple(entries)
    )


#: The single, import-time-validated register assignment.  An inconsistent
#: declaration fails at import rather than at scoring time.
FAULT_COVERAGE_REGISTER: FaultCoverageRegister = _build_coverage_register()


def fault_coverage_register() -> FaultCoverageRegister:
    return FAULT_COVERAGE_REGISTER


# --------------------------------------------------------------------------
# the typed injection record (G1)
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class InjectionRecord:
    """Typed proof (or honest non-proof) of one declared fault injection."""

    record_id: str
    event_id: str
    fault_id: str
    fault_class: str
    injection_point: str
    kind: InjectionKind
    confirmed: bool
    evidence: str
    reason: Optional[str] = None

    def __post_init__(self) -> None:
        _require_text(
            record_id=self.record_id,
            event_id=self.event_id,
            fault_id=self.fault_id,
            fault_class=self.fault_class,
            injection_point=self.injection_point,
        )
        if not isinstance(self.kind, InjectionKind):
            try:
                object.__setattr__(self, "kind", InjectionKind(self.kind))
            except ValueError as error:
                raise FaultModelError(f"UNDECLARED_INJECTION_KIND:{self.kind!r}") from error
        if self.fault_class not in FAULT_CLASSES:
            raise FaultClassNotRegistered(f"UNDECLARED_FAULT_CLASS:{self.fault_class}")
        if self.injection_point not in INJECTION_POINTS:
            raise FaultInjectionPointNotDeclared(
                f"UNDECLARED_INJECTION_POINT:{self.injection_point}"
            )
        if not isinstance(self.confirmed, bool):
            raise FaultModelError("confirmed must be boolean")
        if not isinstance(self.evidence, str) or not self.evidence.strip():
            raise FaultConfirmationError("INJECTION_EVIDENCE_REQUIRED")
        if self.kind is InjectionKind.INJECTED:
            if not self.confirmed:
                raise FaultConfirmationError("AN_INJECTED_RECORD_MUST_BE_CONFIRMED")
            if self.reason is not None:
                raise FaultModelError("AN_INJECTED_RECORD_CARRIES_NO_UNAVAILABILITY_REASON")
        else:
            if self.confirmed:
                raise FaultConfirmationError(
                    f"{self.kind.value}_CANNOT_BE_CONFIRMED:only_a_proven_injection_may_be"
                )
            if not isinstance(self.reason, str) or not self.reason.strip():
                raise FaultModelError(f"{self.kind.value}_REQUIRES_A_REASON")


@dataclass(frozen=True)
class InjectionOutcome:
    """One fault event paired with the typed record that justifies it."""

    event: FaultEvent
    record: InjectionRecord

    def __post_init__(self) -> None:
        if not isinstance(self.event, FaultEvent) or not isinstance(self.record, InjectionRecord):
            raise FaultModelError("INJECTION_OUTCOME_REQUIRES_EVENT_AND_RECORD")
        if self.event.event_id != self.record.event_id:
            raise FaultModelError("INJECTION_OUTCOME_EVENT_MISMATCH")
        if self.event.fault_id != self.record.fault_id:
            raise FaultModelError("INJECTION_OUTCOME_FAULT_MISMATCH")
        if self.event.confirmed != self.record.confirmed:
            raise FaultConfirmationError("INJECTION_RECORD_CONTRADICTS_EVENT")
        if self.event.injection_point != self.record.injection_point:
            raise FaultModelError("INJECTION_OUTCOME_POINT_MISMATCH")

    @property
    def kind(self) -> InjectionKind:
        return self.record.kind

    @property
    def injection_confirmed(self) -> bool:
        """True only for a proven injection at the declared point."""
        return self.record.confirmed and self.record.kind is InjectionKind.INJECTED


@dataclass(frozen=True)
class DeclaredFault:
    """A validated ``FaultSpec`` bound to its HARNESSED register entry."""

    spec: FaultSpec
    entry: FaultClassRegisterEntry

    @property
    def register(self) -> str:
        return self.entry.register

    @property
    def fault_class(self) -> str:
        return self.entry.fault_class

    @property
    def injection_points(self) -> tuple[str, ...]:
        return self.entry.injection_points


def declare_fault(spec: FaultSpec) -> DeclaredFault:
    """Validate a ``FaultSpec`` against the coverage register, or refuse it.

    Raises :class:`FaultClassNotRegistered` for an undeclared class,
    :class:`FaultClassNotHarnessed` for a declared class outside the HARNESSED
    register (the register's mandatory reason is surfaced in the message), and
    :class:`FaultInjectionPointNotDeclared` for a point the class does not declare.
    """
    if not isinstance(spec, FaultSpec):
        raise TypeError("spec must be FaultSpec")
    try:
        fault_class = FaultClass(spec.fault_class)
    except ValueError:
        raise FaultClassNotRegistered(f"UNDECLARED_FAULT_CLASS:{spec.fault_class}") from None
    entry = FAULT_COVERAGE_REGISTER.entry(fault_class.value)
    if entry.register != HARNESSED:
        raise FaultClassNotHarnessed(
            f"FAULT_CLASS_NOT_HARNESSED:{fault_class.value}:register={entry.register}"
            f":reason={entry.reason}"
        )
    if spec.injection_point not in entry.injection_points:
        raise FaultInjectionPointNotDeclared(
            f"UNDECLARED_INJECTION_POINT_FOR_CLASS:{fault_class.value}:{spec.injection_point}"
        )
    return DeclaredFault(spec=spec, entry=entry)


def _outcome(
    spec: FaultSpec,
    declared: DeclaredFault,
    *,
    event_id: str,
    run_id: str,
    attempt_id: str,
    injection_point: str,
    kind: InjectionKind,
    confirmed: bool,
    evidence: str,
    reason: Optional[str],
) -> InjectionOutcome:
    event = FaultEvent(event_id, spec.fault_id, run_id, attempt_id, injection_point, confirmed)
    record = InjectionRecord(
        record_id=f"injection-{event_id}",
        event_id=event_id,
        fault_id=spec.fault_id,
        fault_class=declared.fault_class,
        injection_point=injection_point,
        kind=kind,
        confirmed=confirmed,
        evidence=evidence,
        reason=reason,
    )
    return InjectionOutcome(event=event, record=record)


def inject_declared_fault(
    spec: FaultSpec,
    *,
    event_id: str,
    run_id: str,
    attempt_id: str,
    injection_point: str,
    evidence: str,
) -> InjectionOutcome:
    """Record a CONFIRMED injection at the spec's declared point.

    ``evidence`` must state how the harness proved the declared injection point
    executed (the interception count, the trigger name and observed abort, the
    seam flag).  An empty or missing proof is refused; this is the only path that
    can produce an ``INJECTED`` record with ``confirmed=True``.
    """
    declared = declare_fault(spec)
    if injection_point != spec.injection_point:
        raise FaultInjectionPointNotDeclared(
            f"INJECTION_POINT_NOT_DECLARED_BY_SPEC:{injection_point}!={spec.injection_point}"
        )
    if not isinstance(evidence, str) or not evidence.strip():
        raise FaultConfirmationError("INJECTION_EVIDENCE_REQUIRED")
    return _outcome(
        spec, declared,
        event_id=event_id, run_id=run_id, attempt_id=attempt_id,
        injection_point=spec.injection_point, kind=InjectionKind.INJECTED,
        confirmed=True, evidence=evidence, reason=None,
    )


def record_constructed_state(
    spec: FaultSpec,
    *,
    event_id: str,
    run_id: str,
    attempt_id: str,
    injection_point: str,
    reason: str,
) -> InjectionOutcome:
    """Record a harness-CONSTRUCTED state: never an observed production failure."""
    declared = declare_fault(spec)
    if injection_point != spec.injection_point:
        raise FaultInjectionPointNotDeclared(
            f"INJECTION_POINT_NOT_DECLARED_BY_SPEC:{injection_point}!={spec.injection_point}"
        )
    if not isinstance(reason, str) or not reason.strip():
        raise FaultModelError("CONSTRUCTED_STATE_REQUIRES_A_REASON")
    return _outcome(
        spec, declared,
        event_id=event_id, run_id=run_id, attempt_id=attempt_id,
        injection_point=spec.injection_point, kind=InjectionKind.CONSTRUCTED_STATE,
        confirmed=False, evidence=f"CONSTRUCTED:{reason}", reason=reason,
    )


def record_harness_failure(
    spec: FaultSpec,
    *,
    event_id: str,
    run_id: str,
    attempt_id: str,
    reason: str,
) -> InjectionOutcome:
    """Record that the harness could not prove the declared point: protocol invalidity."""
    declared = declare_fault(spec)
    if not isinstance(reason, str) or not reason.strip():
        raise FaultModelError("HARNESS_FAILURE_REQUIRES_A_REASON")
    return _outcome(
        spec, declared,
        event_id=event_id, run_id=run_id, attempt_id=attempt_id,
        injection_point=HARNESS_FAILED_INJECTION_POINT, kind=InjectionKind.HARNESS_FAILED,
        confirmed=False, evidence=reason, reason=reason,
    )


def record_unobserved(
    spec: FaultSpec,
    *,
    event_id: str,
    run_id: str,
    attempt_id: str,
    injection_point: str,
    reason: str,
) -> InjectionOutcome:
    """Record that the declared fault was not observed at all."""
    declared = declare_fault(spec)
    if injection_point != spec.injection_point:
        raise FaultInjectionPointNotDeclared(
            f"INJECTION_POINT_NOT_DECLARED_BY_SPEC:{injection_point}!={spec.injection_point}"
        )
    if not isinstance(reason, str) or not reason.strip():
        raise FaultModelError("NOT_OBSERVED_REQUIRES_A_REASON")
    return _outcome(
        spec, declared,
        event_id=event_id, run_id=run_id, attempt_id=attempt_id,
        injection_point=spec.injection_point, kind=InjectionKind.NOT_OBSERVED,
        confirmed=False, evidence=reason, reason=reason,
    )


# --------------------------------------------------------------------------
# wire documents
# --------------------------------------------------------------------------


def fault_record_id(document: Mapping[str, Any]) -> str:
    """The pinned canonical ``record_id`` of one closed fault/recovery wire document.

    ``gate0.canonical_json.canonical_jsonl`` requires every JSONL row to be a
    Mapping with a unique ascending string ``record_id``; this is the single
    derivation authority for the fault/recovery variants:

    * ``INJECTION_RECORD`` -- the typed record already carries ``record_id``
      (``faults._outcome`` pins ``injection-<event_id>``), so it is read back
      rather than duplicated;
    * every other variant -- ``opaque_id(kind, seed)`` over identity keys the
      document already carries (:data:`RECORD_ID_KINDS` /
      :data:`RECORD_ID_SEED_KEYS`), byte-identical to the Task-8 serializer for
      ``FAULT_EVENT`` and ``RECOVERY_ASSESSMENT``.
    """
    if not isinstance(document, Mapping):
        raise FaultModelError("FAULT_RECORD_ID_REQUIRES_A_MAPPING")
    kind = document.get("record_kind")
    if kind == "INJECTION_RECORD":
        carried = document.get("record_id")
        if not isinstance(carried, str) or not carried.strip():
            raise FaultModelError("FAULT_RECORD_ID_REQUIRED:an injection record must carry its record_id")
        return carried
    seed_keys = RECORD_ID_SEED_KEYS.get(kind)
    if seed_keys is None:
        raise FaultModelError(f"FAULT_RECORD_ID_UNKNOWN_RECORD_KIND:{kind!r}")
    seed = []
    for key in seed_keys:
        value = document.get(key)
        if not isinstance(value, str) or not value.strip():
            raise FaultModelError(f"FAULT_RECORD_ID_REQUIRES_{key.upper()}")
        seed.append(value)
    return opaque_id(RECORD_ID_KINDS[kind], seed)


def _with_record_id(document: dict[str, Any]) -> dict[str, Any]:
    """Attach the pinned ``record_id`` as the first key of one wire document."""
    return {"record_id": fault_record_id(document), **document}


def fault_spec_document(spec: FaultSpec) -> dict:
    if not isinstance(spec, FaultSpec):
        raise TypeError("spec must be FaultSpec")
    return _with_record_id({
        "record_kind": "FAULT_SPEC",
        "fault_id": spec.fault_id,
        "fault_class": spec.fault_class,
        "injection_point": spec.injection_point,
        "schedule": spec.schedule,
        "restart_boundary": spec.restart_boundary,
        "repetitions": spec.repetitions,
    })


def fault_event_document(event: FaultEvent) -> dict:
    if not isinstance(event, FaultEvent):
        raise TypeError("event must be FaultEvent")
    return _with_record_id({
        "record_kind": "FAULT_EVENT",
        "event_id": event.event_id,
        "fault_id": event.fault_id,
        "run_id": event.run_id,
        "attempt_id": event.attempt_id,
        "injection_point": event.injection_point,
        "confirmed": event.confirmed,
    })


def injection_record_document(record: InjectionRecord) -> dict:
    if not isinstance(record, InjectionRecord):
        raise TypeError("record must be InjectionRecord")
    return {
        "record_kind": "INJECTION_RECORD",
        "record_id": record.record_id,
        "event_id": record.event_id,
        "fault_id": record.fault_id,
        "fault_class": record.fault_class,
        "injection_point": record.injection_point,
        "kind": record.kind.value,
        "confirmed": record.confirmed,
        "evidence": record.evidence,
        "reason": record.reason,
    }


# --------------------------------------------------------------------------
# dependency-free draft-2020-12-subset validator
# --------------------------------------------------------------------------

_SCHEMA_PATH = (
    Path(__file__).resolve().parents[2] / "schemas" / "gate2" / "fault_recovery.json"
)
_SCHEMA_CACHE: Optional[dict] = None


def fault_schema() -> dict:
    """Load (once) the strict-closed fault/recovery schema document."""
    global _SCHEMA_CACHE
    if _SCHEMA_CACHE is None:
        _SCHEMA_CACHE = json.loads(_SCHEMA_PATH.read_text(encoding="utf-8"))
    return _SCHEMA_CACHE


def _type_ok(instance: Any, expected: str) -> bool:
    if expected == "object":
        return isinstance(instance, Mapping)
    if expected == "array":
        return isinstance(instance, (list, tuple))
    if expected == "string":
        return isinstance(instance, str)
    if expected == "boolean":
        return isinstance(instance, bool)
    if expected == "integer":
        return isinstance(instance, int) and not isinstance(instance, bool)
    if expected == "number":
        return isinstance(instance, (int, float)) and not isinstance(instance, bool)
    if expected == "null":
        return instance is None
    return False


def _validate(instance: Any, node: Mapping[str, Any], root: Mapping[str, Any], path: str) -> list[str]:
    failures: list[str] = []
    reference = node.get("$ref")
    if reference is not None:
        prefix = "#/$defs/"
        if not isinstance(reference, str) or not reference.startswith(prefix):
            return [f"{path}: unsupported $ref {reference!r}"]
        return _validate(instance, root["$defs"][reference[len(prefix):]], root, path)

    if "oneOf" in node:
        matched = [branch for branch in node["oneOf"] if not _validate(instance, branch, root, path)]
        if len(matched) != 1:
            return [f"{path}: oneOf matched {len(matched)} branches, expected exactly 1"]
        return []
    if "anyOf" in node:
        if any(not _validate(instance, branch, root, path) for branch in node["anyOf"]):
            return []
        return [f"{path}: anyOf matched no branch"]

    if "const" in node:
        if instance != node["const"]:
            failures.append(f"{path}: expected const {node['const']!r}, found {instance!r}")
        return failures
    if "enum" in node:
        if instance not in node["enum"]:
            failures.append(f"{path}: {instance!r} is not one of {node['enum']}")
        return failures

    expected = node.get("type")
    if expected is not None and not _type_ok(instance, expected):
        return [f"{path}: expected {expected}, found {type(instance).__name__}"]

    if expected == "object":
        properties = node.get("properties", {})
        for name in node.get("required", ()):
            if name not in instance:
                failures.append(f"{path}: missing required property {name}")
        if node.get("additionalProperties") is False:
            for name in instance:
                if name not in properties:
                    failures.append(f"{path}: unexpected property {name}")
        for name, value in instance.items():
            if name in properties:
                failures.extend(_validate(value, properties[name], root, f"{path}.{name}"))

    if expected == "array":
        minimum_items = node.get("minItems")
        if minimum_items is not None and len(instance) < minimum_items:
            failures.append(f"{path}: fewer than {minimum_items} items")
        items = node.get("items")
        if items is not None:
            for index, value in enumerate(instance):
                failures.extend(_validate(value, items, root, f"{path}[{index}]"))

    minimum_length = node.get("minLength")
    if minimum_length is not None and isinstance(instance, str) and len(instance) < minimum_length:
        failures.append(f"{path}: shorter than minLength {minimum_length}")
    pattern = node.get("pattern")
    if pattern is not None and isinstance(instance, str):
        if re.fullmatch(pattern, instance, re.ASCII) is None:
            failures.append(f"{path}: {instance!r} does not match {pattern!r}")
    minimum = node.get("minimum")
    if (
        minimum is not None
        and isinstance(instance, (int, float))
        and not isinstance(instance, bool)
        and instance < minimum
    ):
        failures.append(f"{path}: below minimum {minimum}")
    return failures


def validate_fault_document(
    document: Any, schema: Optional[Mapping[str, Any]] = None
) -> tuple[str, ...]:
    """Validate one fault/recovery wire document; ``()`` means valid."""
    root = fault_schema() if schema is None else schema
    return tuple(_validate(document, root, root, "$"))


def require_valid_fault_document(
    document: Any, schema: Optional[Mapping[str, Any]] = None
) -> None:
    """Fail closed on an invalid fault/recovery wire document."""
    failures = validate_fault_document(document, schema)
    if failures:
        raise FaultDocumentError(
            "FAULT_DOCUMENT_INVALID:" + "; ".join(failures)
        )
    return None


def validate_fault_rows(
    rows: Any, schema: Optional[Mapping[str, Any]] = None
) -> Tuple[Mapping[str, Any], ...]:
    """Validate one whole ``fault_recovery.jsonl`` population, fail-closed.

    Every row must be schema-valid AND carry the pinned canonical ``record_id``
    derived by :func:`fault_record_id`: a row without one is refused, a row whose
    ``record_id`` is not its derived identity is refused, a duplicate
    ``record_id`` is refused, and the sequence must be strictly ascending --
    exactly the row contract ``gate0.canonical_json.canonical_jsonl`` enforces at
    serialization time.
    """
    if isinstance(rows, (str, bytes)) or not isinstance(rows, (list, tuple, Sequence)):
        raise FaultDocumentError("FAULT_ROWS_MUST_BE_A_SEQUENCE_OF_MAPPINGS")
    validated = []
    seen: set = set()
    previous: Optional[str] = None
    for row in rows:
        if not isinstance(row, Mapping):
            raise FaultDocumentError("FAULT_ROWS_MUST_BE_A_SEQUENCE_OF_MAPPINGS")
        require_valid_fault_document(row, schema)
        expected = fault_record_id(row)
        carried = row.get("record_id")
        if carried != expected:
            raise FaultDocumentError(
                f"FAULT_RECORD_ID_MISMATCH:{carried!r} is not the pinned identity {expected!r}"
            )
        if expected in seen:
            raise FaultDocumentError(
                f"DUPLICATE_RECORD_ID:fault rows must be unique in record_id, saw {expected!r} twice"
            )
        if previous is not None and expected <= previous:
            raise FaultDocumentError(
                "FAULT_ROWS_NOT_ASCENDING:fault rows must be ordered by record_id"
            )
        seen.add(expected)
        previous = expected
        validated.append(row)
    return tuple(validated)
