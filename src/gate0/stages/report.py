"""Sole Gate-0 gate-decision publisher."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence
from gate0.identity import digest_bytes
from gate0.canonical_json import canonical_bytes
from gate0.evaluation import EvaluationResult
from gate0.repeat import (
    FROZEN_INPUT_IDENTITY_KEYS,
    REPEAT_IDENTITY_KEYS,
    RepeatObservation,
    compare_replays,
    frozen_input_digest,
    repeat_identity_projection,
    repeat_projection,
)

# The same pinned epoch convention the rest of Gate-0 uses (cli.py, split.py,
# inventory.py, failure.py, contracts/types.py). Gate decisions are rendered
# from this constant by default so the publisher is byte-deterministic; a
# caller that needs a real instant must supply ``decided_at`` explicitly.
PINNED_DECIDED_AT = "1970-01-01T00:00:00Z"

# Machine-readable outcomes for the two-replay comparison. The three states are
# deliberately distinct: a refusal is never reported as equality.
EQUAL = "EQUAL"
DIFFERENT = "DIFFERENT"
COMPARISON_NOT_PERFORMED = "COMPARISON_NOT_PERFORMED"

# The named refusal for a comparison whose two sides are not independently
# produced provenance: the same persisted object, or two observations that
# carry the SAME repeat attempt identity. Copied bytes on another path are not
# independent repeat provenance, so they never reach a measured outcome.
REPEAT_OBSERVATIONS_NOT_INDEPENDENT = "REPEAT_OBSERVATIONS_NOT_INDEPENDENT"

# The reducer's own "no verdict" status (pinned vocabulary of decide_gate).
NOT_RUN = "NOT_RUN"

# Provenance marker carried by ReportResult. ``MEASURED`` means the repeat
# status was derived inside this module from a sealed outcome produced by the
# comparison closure; ``UNPROVEN`` means the legacy pure-reducer string path was
# used and no measured comparison is attested behind the decision.
REPEAT_PROVENANCE_MEASURED = "MEASURED"
REPEAT_PROVENANCE_UNPROVEN = "UNPROVEN"

# Unforgeable-by-literal seal. Only ``_outcome`` (and therefore only the closure
# functions of this module) can mint a measured outcome; a caller literal such
# as ``ReplayComparisonOutcome(state=EQUAL, equal=True, compared=True)`` raises
# RepeatComparisonForgeryError instead of fabricating equality.
_MEASURED_REPEAT_SEAL = object()

_HEX_DIGITS = frozenset("0123456789abcdef")


class RepeatComparisonForgeryError(ValueError):
    """A measured repeat outcome was constructed outside the comparison closure."""


class UnmeasuredRepeatStatusError(ValueError):
    """A bare, unproven repeat status string reached the measured decision boundary.

    A caller *assertion* alone can never establish repeatability: the measured
    boundary (``decide_gate_measured`` / ``repeat_status_from_measured_outcome``)
    requires the sealed outcome of ``measure_repeat_comparison`` or
    ``compare_replay_projections``.
    """


def _is_digest(value: Any) -> bool:
    return isinstance(value, str) and len(value) == 64 and all(char in _HEX_DIGITS for char in value)


def _projection_digest(projection: Any) -> str:
    """Digest the projection that was actually compared (never a caller claim)."""
    return digest_bytes(canonical_bytes(projection))


@dataclass(frozen=True)
class MeasuredRepeatEvidence:
    """The measured identity evidence actually used by a repeat comparison.

    ``expected_input_digest``/``observed_input_digest`` are RE-DERIVED from the
    persisted records by ``gate0.repeat.frozen_input_digest``;
    ``claimed_input_digest`` records the caller's claim *under measurement* and
    is never used as an observed identity. ``difference_kind`` names the locus
    of a measured difference.
    """

    mode: str
    expected_present: bool
    observed_present: bool
    compared: bool
    expected_input_digest: str | None = None
    observed_input_digest: str | None = None
    claimed_input_digest: str | None = None
    expected_projection_digest: str | None = None
    observed_projection_digest: str | None = None
    difference_kind: str = ""
    first_difference: str | None = None
    refusal_reason: str = ""
    # Provenance identities of the two independently identified sides. The
    # predecessor baseline carries a reserved non-attempt identity
    # (``predecessor:<run_id>``); the observed side is the real repeat attempt.
    expected_attempt_id: str = ""
    observed_attempt_id: str = ""
    expected_predecessor_run_id: str = ""
    observed_predecessor_run_id: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "expected_present": self.expected_present,
            "observed_present": self.observed_present,
            "compared": self.compared,
            "expected_input_digest": self.expected_input_digest,
            "observed_input_digest": self.observed_input_digest,
            "claimed_input_digest": self.claimed_input_digest,
            "expected_projection_digest": self.expected_projection_digest,
            "observed_projection_digest": self.observed_projection_digest,
            "difference_kind": self.difference_kind,
            "first_difference": self.first_difference,
            "refusal_reason": self.refusal_reason,
            "expected_attempt_id": self.expected_attempt_id,
            "observed_attempt_id": self.observed_attempt_id,
            "expected_predecessor_run_id": self.expected_predecessor_run_id,
            "observed_predecessor_run_id": self.observed_predecessor_run_id,
        }


@dataclass(frozen=True)
class ReplayComparisonOutcome:
    """Honest outcome of comparing two identity-bearing replay projections.

    ``equal`` is tri-state: ``True`` (measured equal), ``False`` (measured
    different, with ``first_difference``) or ``None`` (the comparison was
    refused, with ``reason``). ``first_difference`` is ``None`` whenever there
    is no differing path (equal, or refused); callers that serialize the CLI
    ``repeat_comparisons`` record render ``None`` as ``""``.

    The outcome is SEALED: it can only be produced by
    ``compare_replay_projections`` / ``measure_repeat_comparison`` in this
    module, it must carry the measured evidence those functions used, and an
    ``EQUAL`` outcome additionally requires both projections to have been
    present mappings that were genuinely compared to identical projection
    digests. Construction by a caller literal raises
    :class:`RepeatComparisonForgeryError`.
    """

    state: str
    equal: bool | None
    first_difference: str | None
    reason: str = ""
    compared: bool = False
    evidence_state: str = "MEASURED"
    evidence: MeasuredRepeatEvidence | None = None
    _seal: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._seal is not _MEASURED_REPEAT_SEAL:
            raise RepeatComparisonForgeryError(
                "a repeat comparison outcome must be produced by "
                "gate0.stages.report.measure_repeat_comparison or compare_replay_projections"
            )
        evidence = self.evidence
        if evidence is None:
            raise RepeatComparisonForgeryError("a measured repeat comparison outcome requires evidence")
        if self.state == EQUAL:
            if self.equal is not True or self.compared is not True or self.first_difference is not None or self.reason:
                raise RepeatComparisonForgeryError(
                    "EQUAL requires equal=True, compared=True, no first difference and no refusal reason"
                )
            if not (evidence.compared and evidence.expected_present and evidence.observed_present):
                raise RepeatComparisonForgeryError("EQUAL requires both projections to be present and compared")
            if not (_is_digest(evidence.expected_projection_digest) and _is_digest(evidence.observed_projection_digest)):
                raise RepeatComparisonForgeryError("EQUAL requires both compared projection digests")
            if evidence.expected_projection_digest != evidence.observed_projection_digest:
                raise RepeatComparisonForgeryError("EQUAL requires identical measured projection digests")
            if evidence.difference_kind:
                raise RepeatComparisonForgeryError("EQUAL cannot carry a difference locus")
            if evidence.claimed_input_digest is not None and evidence.claimed_input_digest != evidence.observed_input_digest:
                raise RepeatComparisonForgeryError("EQUAL cannot carry a claim that was not measured equal")
            if (evidence.expected_input_digest is not None and evidence.observed_input_digest is not None
                    and evidence.expected_input_digest != evidence.observed_input_digest):
                raise RepeatComparisonForgeryError("EQUAL requires the re-derived input identities to be equal")
        elif self.state == DIFFERENT:
            if self.equal is not False or self.compared is not True or not self.first_difference:
                raise RepeatComparisonForgeryError(
                    "DIFFERENT requires equal=False, compared=True and a named first difference"
                )
            if not (evidence.compared and evidence.expected_present and evidence.observed_present):
                raise RepeatComparisonForgeryError("DIFFERENT requires both projections to be present and compared")
            if not (_is_digest(evidence.expected_projection_digest) and _is_digest(evidence.observed_projection_digest)):
                raise RepeatComparisonForgeryError("DIFFERENT requires both compared projection digests")
            if not evidence.difference_kind:
                raise RepeatComparisonForgeryError("DIFFERENT requires a named difference locus")
        elif self.state == COMPARISON_NOT_PERFORMED:
            if self.equal is not None or self.compared is not False or self.first_difference is not None or not self.reason:
                raise RepeatComparisonForgeryError(
                    "COMPARISON_NOT_PERFORMED requires equal=None, compared=False, a named reason and no difference"
                )
            if evidence.compared:
                raise RepeatComparisonForgeryError("COMPARISON_NOT_PERFORMED cannot claim a performed comparison")
        else:
            raise RepeatComparisonForgeryError(f"unknown repeat comparison state {self.state!r}")

    @property
    def measured(self) -> bool:
        """True only for a genuinely performed, sealed comparison."""
        return self.compared and self.evidence is not None and self.evidence.compared


def _outcome(*, state: str, equal: bool | None, first_difference: str | None, reason: str,
             compared: bool, evidence_state: str, evidence: MeasuredRepeatEvidence) -> ReplayComparisonOutcome:
    return ReplayComparisonOutcome(
        state=state, equal=equal, first_difference=first_difference, reason=reason,
        compared=compared, evidence_state=evidence_state, evidence=evidence,
        _seal=_MEASURED_REPEAT_SEAL,
    )


def _refuse(*, mode: str, reason: str, expected_present: bool, observed_present: bool,
            claimed_input_digest: str | None = None,
            expected_input_digest: str | None = None,
            observed_input_digest: str | None = None,
            expected_projection_digest: str | None = None,
            observed_projection_digest: str | None = None,
            expected_attempt_id: str = "", observed_attempt_id: str = "",
            expected_predecessor_run_id: str = "",
            observed_predecessor_run_id: str = "") -> ReplayComparisonOutcome:
    evidence = MeasuredRepeatEvidence(
        mode=mode, expected_present=expected_present, observed_present=observed_present,
        compared=False, claimed_input_digest=claimed_input_digest,
        expected_input_digest=expected_input_digest, observed_input_digest=observed_input_digest,
        expected_projection_digest=expected_projection_digest,
        observed_projection_digest=observed_projection_digest,
        difference_kind="NOT_PERFORMED", refusal_reason=reason,
        expected_attempt_id=expected_attempt_id, observed_attempt_id=observed_attempt_id,
        expected_predecessor_run_id=expected_predecessor_run_id,
        observed_predecessor_run_id=observed_predecessor_run_id,
    )
    return _outcome(state=COMPARISON_NOT_PERFORMED, equal=None, first_difference=None, reason=reason,
                    compared=False, evidence_state="NOT_OBSERVED", evidence=evidence)


def compare_replay_projections(expected: Any, observed: Any, *, mode: str = "unspecified") -> ReplayComparisonOutcome:
    """Compare two identity-bearing replay projections honestly.

    Uses ``gate0.repeat.compare_replays`` (spec section 6 identity-bearing
    comparison) whenever both sides are present mappings. A projection that is
    absent or not a mapping yields the NAMED refusal
    ``COMPARISON_NOT_PERFORMED`` instead of a silent ``equal: True`` or a crash.
    The returned outcome is sealed and carries the projection digests actually
    compared, so ``EQUAL`` is impossible without both mappings and a real
    comparison.
    """
    expected_present = isinstance(expected, Mapping)
    observed_present = isinstance(observed, Mapping)
    if not (expected_present and observed_present):
        side = "expected" if not expected_present else "observed"
        return _refuse(mode=mode, reason=f"{side} replay projection is absent or not a mapping",
                       expected_present=expected_present, observed_present=observed_present)
    left, right = repeat_projection(expected), repeat_projection(observed)
    comparison = compare_replays(left, right)
    evidence = MeasuredRepeatEvidence(
        mode=mode, expected_present=True, observed_present=True, compared=True,
        expected_projection_digest=_projection_digest(left),
        observed_projection_digest=_projection_digest(right),
        difference_kind="" if comparison.equal else "PROJECTION",
        first_difference=comparison.first_difference,
    )
    if comparison.equal:
        return _outcome(state=EQUAL, equal=True, first_difference=None, reason="", compared=True,
                        evidence_state="MEASURED", evidence=evidence)
    return _outcome(state=DIFFERENT, equal=False, first_difference=comparison.first_difference or "$",
                    reason="", compared=True, evidence_state="MEASURED", evidence=evidence)


def _stored_frozen_input_digest(record: Mapping[str, Any], mode: str) -> str | None:
    """The record's own persisted digest claim for ``mode``, if it made one."""
    digests = record.get("frozen_input_digests")
    if isinstance(digests, Mapping):
        value = digests.get(mode)
        if isinstance(value, str):
            return value
    if mode == "frozen-index":
        value = record.get("frozen_input_digest")
        if isinstance(value, str):
            return value
    return None


def _observation_evidence(*, mode: str, expected_observation: RepeatObservation,
                          observed_observation: RepeatObservation,
                          claimed_input_digest: str | None = None,
                          difference_kind: str = "",
                          first_difference: str | None = None) -> MeasuredRepeatEvidence:
    """Evidence for a comparison of two PROVENANCE-BEARING observations.

    The input identities are the observations' own re-derived frozen-input
    digests and the projection digests are the ones ``RepeatObservation``
    re-derived from the canonicalised projections -- never a caller literal.
    """
    return MeasuredRepeatEvidence(
        mode=mode, expected_present=True, observed_present=True, compared=True,
        expected_input_digest=expected_observation.frozen_input_digest,
        observed_input_digest=observed_observation.frozen_input_digest,
        claimed_input_digest=claimed_input_digest,
        expected_projection_digest=expected_observation.projection_digest,
        observed_projection_digest=observed_observation.projection_digest,
        difference_kind=difference_kind, first_difference=first_difference,
        expected_attempt_id=expected_observation.attempt_id,
        observed_attempt_id=observed_observation.attempt_id,
        expected_predecessor_run_id=expected_observation.predecessor_run_id,
        observed_predecessor_run_id=observed_observation.predecessor_run_id,
    )


def _compare_repeat_observations(*, mode: str, expected_observation: RepeatObservation,
                                 observed_observation: RepeatObservation,
                                 claimed_input_digest: str | None) -> ReplayComparisonOutcome:
    """The sealed two-sided measured boundary (production repeat route).

    Semantics are ordered and exact:

    1. the two observations must be distinct provenance identities; the same
       ``attempt_id`` on both sides is the named refusal
       ``REPEAT_OBSERVATIONS_NOT_INDEPENDENT`` (``equal`` is ``None``);
    2. differing predecessor run ids are DIFFERENT at ``$.predecessor_run_id``;
    3. differing mode-bound frozen-input digests are DIFFERENT at
       ``$.frozen_input``;
    4. a caller-supplied ``claimed_input_digest`` that disagrees with the
       observed frozen-input digest is DIFFERENT at ``$.frozen_input_digest``;
    5. only then are the two canonical projections compared, and EQUAL requires
       that comparison to be equal.
    """
    def failed(difference_kind: str, first_difference: str) -> ReplayComparisonOutcome:
        evidence = _observation_evidence(
            mode=mode, expected_observation=expected_observation,
            observed_observation=observed_observation,
            claimed_input_digest=claimed_input_digest,
            difference_kind=difference_kind, first_difference=first_difference)
        return _outcome(state=DIFFERENT, equal=False, first_difference=first_difference,
                        reason="", compared=True, evidence_state="MEASURED", evidence=evidence)

    if expected_observation.attempt_id == observed_observation.attempt_id:
        return _refuse(
            mode=mode, reason=REPEAT_OBSERVATIONS_NOT_INDEPENDENT,
            expected_present=True, observed_present=True,
            claimed_input_digest=claimed_input_digest,
            expected_input_digest=expected_observation.frozen_input_digest,
            observed_input_digest=observed_observation.frozen_input_digest,
            expected_projection_digest=expected_observation.projection_digest,
            observed_projection_digest=observed_observation.projection_digest,
            expected_attempt_id=expected_observation.attempt_id,
            observed_attempt_id=observed_observation.attempt_id,
            expected_predecessor_run_id=expected_observation.predecessor_run_id,
            observed_predecessor_run_id=observed_observation.predecessor_run_id)
    if expected_observation.predecessor_run_id != observed_observation.predecessor_run_id:
        return failed("PREDECESSOR_RUN_ID", "$.predecessor_run_id")
    if expected_observation.frozen_input_digest != observed_observation.frozen_input_digest:
        return failed("INPUT_DIGEST", "$.frozen_input")
    if claimed_input_digest is not None and claimed_input_digest != observed_observation.frozen_input_digest:
        return failed("CLAIMED_DIGEST", "$.frozen_input_digest")

    comparison = compare_replays(expected_observation.projection, observed_observation.projection)
    evidence = _observation_evidence(
        mode=mode, expected_observation=expected_observation,
        observed_observation=observed_observation,
        claimed_input_digest=claimed_input_digest,
        difference_kind="" if comparison.equal else "PROJECTION",
        first_difference=comparison.first_difference)
    if comparison.equal:
        return _outcome(state=EQUAL, equal=True, first_difference=None, reason="", compared=True,
                        evidence_state="MEASURED", evidence=evidence)
    return _outcome(state=DIFFERENT, equal=False, first_difference=comparison.first_difference or "$",
                    reason="", compared=True, evidence_state="MEASURED", evidence=evidence)


def measure_repeat_comparison(*, mode: str, expected_record: Any = None, observed_record: Any = None,
                              expected_observation: RepeatObservation | None = None,
                              observed_observation: RepeatObservation | None = None,
                              claimed_input_digest: str | None = None,
                              projection_keys: Sequence[str] = REPEAT_IDENTITY_KEYS) -> ReplayComparisonOutcome:
    """CLOSURE API: measure a repeat comparison from independent provenance.

    Two routes exist and the OBSERVATION route is the production route:

    * ``expected_observation``/``observed_observation`` -- two independently
      identified :class:`gate0.repeat.RepeatObservation` sides. They must be two
      distinct provenance identities and are compared through
      :func:`_compare_repeat_observations`. This is the only route that can
      attest a production ``MEASURED EQUAL`` repeat.
    * ``expected_record``/``observed_record`` -- the legacy persisted-record
      route, kept for backward compatibility with the decision-boundary tests.
      It still re-derives both input identities from the persisted
      ``frozen_input`` bytes, still refuses a caller claim that disagrees with
      the measured bytes, and now ALSO refuses a same-object self-comparison by
      name (``REPEAT_OBSERVATIONS_NOT_INDEPENDENT``) instead of measuring EQUAL.
      Two DISTINCT independently constructed records that genuinely agree still
      measure EQUAL; only passing the same object as both sides is refused,
      because a single object carries a single provenance identity.

    ``EQUAL`` is returned only when every one of those measurements agrees; a
    malformed/absent side is the named refusal ``COMPARISON_NOT_PERFORMED``;
    every other disagreement is ``DIFFERENT`` with a named first difference.
    """
    if expected_observation is not None or observed_observation is not None:
        expected_ok = isinstance(expected_observation, RepeatObservation)
        observed_ok = isinstance(observed_observation, RepeatObservation)
        if not (expected_ok and observed_ok):
            side = "expected" if not expected_ok else "observed"
            return _refuse(
                mode=mode,
                reason=f"{side} repeat observation is absent or not a RepeatObservation",
                expected_present=expected_ok, observed_present=observed_ok,
                claimed_input_digest=claimed_input_digest)
        return _compare_repeat_observations(
            mode=mode, expected_observation=expected_observation,
            observed_observation=observed_observation,
            claimed_input_digest=claimed_input_digest)

    expected_present = isinstance(expected_record, Mapping)
    observed_present = isinstance(observed_record, Mapping)
    if not (expected_present and observed_present):
        side = "expected" if not expected_present else "observed"
        return _refuse(mode=mode, reason=f"{side} persisted replay record is absent or not a mapping",
                       expected_present=expected_present, observed_present=observed_present,
                       claimed_input_digest=claimed_input_digest)
    if claimed_input_digest is not None and not _is_digest(claimed_input_digest):
        return _refuse(mode=mode, reason="claimed frozen-input digest is not a sha256 hex digest",
                       expected_present=True, observed_present=True,
                       claimed_input_digest=claimed_input_digest)

    def failed(difference_kind: str, first_difference: str, *, expected_input_digest: str | None,
               observed_input_digest: str | None, expected_projection_digest: str,
               observed_projection_digest: str) -> ReplayComparisonOutcome:
        evidence = MeasuredRepeatEvidence(
            mode=mode, expected_present=True, observed_present=True, compared=True,
            expected_input_digest=expected_input_digest, observed_input_digest=observed_input_digest,
            claimed_input_digest=claimed_input_digest,
            expected_projection_digest=expected_projection_digest,
            observed_projection_digest=observed_projection_digest,
            difference_kind=difference_kind, first_difference=first_difference,
        )
        return _outcome(state=DIFFERENT, equal=False, first_difference=first_difference, reason="",
                        compared=True, evidence_state="MEASURED", evidence=evidence)

    expected_projection = repeat_identity_projection(expected_record, projection_keys)
    observed_projection = repeat_identity_projection(observed_record, projection_keys)
    expected_projection_digest = _projection_digest(expected_projection)
    observed_projection_digest = _projection_digest(observed_projection)

    try:
        expected_input_digest = frozen_input_digest(mode, expected_record)
        observed_input_digest = frozen_input_digest(mode, observed_record)
    except (TypeError, ValueError) as exc:
        return _refuse(mode=mode, reason=f"persisted frozen-input provenance is unusable for mode {mode!r}: {exc}",
                       expected_present=True, observed_present=True,
                       claimed_input_digest=claimed_input_digest)

    for record, rederived in ((expected_record, expected_input_digest), (observed_record, observed_input_digest)):
        stored = _stored_frozen_input_digest(record, mode)
        if stored is not None and stored != rederived:
            return failed("INPUT_DIGEST", "$.frozen_input_digest",
                          expected_input_digest=expected_input_digest,
                          observed_input_digest=observed_input_digest,
                          expected_projection_digest=expected_projection_digest,
                          observed_projection_digest=observed_projection_digest)
        frozen = record.get("frozen_input")
        if isinstance(frozen, Mapping):
            for key in FROZEN_INPUT_IDENTITY_KEYS:
                if key in frozen and record.get(key) != frozen.get(key):
                    return failed("DECLARED_VS_PERSISTED", f"$.{key}",
                                  expected_input_digest=expected_input_digest,
                                  observed_input_digest=observed_input_digest,
                                  expected_projection_digest=expected_projection_digest,
                                  observed_projection_digest=observed_projection_digest)

    if expected_input_digest != observed_input_digest:
        return failed("INPUT_DIGEST", "$.frozen_input",
                      expected_input_digest=expected_input_digest,
                      observed_input_digest=observed_input_digest,
                      expected_projection_digest=expected_projection_digest,
                      observed_projection_digest=observed_projection_digest)
    if claimed_input_digest is not None and claimed_input_digest != observed_input_digest:
        return failed("CLAIMED_DIGEST", "$.frozen_input_digest",
                      expected_input_digest=expected_input_digest,
                      observed_input_digest=observed_input_digest,
                      expected_projection_digest=expected_projection_digest,
                      observed_projection_digest=observed_projection_digest)

    # Independence: one object is one provenance identity, so it may not be
    # both sides of a measured repeat. Two distinct, independently constructed
    # records remain a valid comparison (their agreement is a real measurement
    # of two identities that happen to agree).
    if expected_record is observed_record:
        return _refuse(mode=mode, reason=REPEAT_OBSERVATIONS_NOT_INDEPENDENT,
                       expected_present=True, observed_present=True,
                       claimed_input_digest=claimed_input_digest,
                       expected_input_digest=expected_input_digest,
                       observed_input_digest=observed_input_digest,
                       expected_projection_digest=expected_projection_digest,
                       observed_projection_digest=observed_projection_digest)

    comparison = compare_replays(expected_projection, observed_projection)
    evidence = MeasuredRepeatEvidence(
        mode=mode, expected_present=True, observed_present=True, compared=True,
        expected_input_digest=expected_input_digest, observed_input_digest=observed_input_digest,
        claimed_input_digest=claimed_input_digest,
        expected_projection_digest=expected_projection_digest,
        observed_projection_digest=observed_projection_digest,
        difference_kind="" if comparison.equal else "PROJECTION",
        first_difference=comparison.first_difference,
    )
    if comparison.equal:
        return _outcome(state=EQUAL, equal=True, first_difference=None, reason="", compared=True,
                        evidence_state="MEASURED", evidence=evidence)
    return _outcome(state=DIFFERENT, equal=False, first_difference=comparison.first_difference or "$",
                    reason="", compared=True, evidence_state="MEASURED", evidence=evidence)


# The reducer status vocabulary each measured state maps onto. A measured
# DIFFERENT blocks PASS (spec section 6: "Any first differing identity-bearing
# record blocks PASS"); a comparison that could not be made stays NOT_RUN.
_MEASURED_STATE_TO_REPEAT_STATUS = {
    EQUAL: "EQUAL",
    DIFFERENT: "DIFFERENT",
    COMPARISON_NOT_PERFORMED: NOT_RUN,
}


def repeat_status_from_measured_outcome(outcome: Any) -> str:
    """Derive the reducer status from a SEALED measured outcome.

    A bare caller string raises :class:`UnmeasuredRepeatStatusError`: an
    assertion with no measured comparison behind it can never be laundered into
    the reducer vocabulary.
    """
    if not isinstance(outcome, ReplayComparisonOutcome):
        raise UnmeasuredRepeatStatusError(
            "a sealed measured ReplayComparisonOutcome is required; "
            f"got {type(outcome).__name__}; a bare status string asserts repeatability without a comparison"
        )
    if outcome._seal is not _MEASURED_REPEAT_SEAL:
        raise RepeatComparisonForgeryError("repeat comparison outcome was not produced by the comparison closure")
    if outcome.state == EQUAL and not outcome.measured:
        raise UnmeasuredRepeatStatusError("repeat comparison outcome does not attest a performed comparison")
    return _MEASURED_STATE_TO_REPEAT_STATUS[outcome.state]


@dataclass(frozen=True)
class ReportResult:
    gate_decision: str
    benchmark_status: str
    stop_reason: str
    run_id: str
    authority: str
    reviewers: tuple[str, ...]
    metrics_digest: str
    # REPEAT_PROVENANCE_MEASURED when the decision was derived from a sealed
    # measured outcome; REPEAT_PROVENANCE_UNPROVEN on the legacy string path.
    repeat_provenance: str = REPEAT_PROVENANCE_UNPROVEN

REQUIRED_METRICS = {"hit_at_10.metadata", "hit_at_10.semantic", "paired_lift.semantic_minus_metadata"}
REQUIRED_FAMILY_METRICS = {f"family_hit_at_10.semantic.{family.lower()}" for family in ("APPEARANCE", "VISIBLE_ACTION", "INTERACTION", "SCENE_COMPOSITION_CAMERA_MOVEMENT")}

def decide_gate(result: EvaluationResult, *, validity: str, policy_status: str, repeat_status: str | ReplayComparisonOutcome, thresholds: Mapping[str, int] | None = None) -> str:
    # A measured outcome is the provenance-carrying form of `repeat_status`:
    # derive the reducer status from it here, so a caller literal cannot supply
    # it. A bare string keeps the legacy pure-reducer contract that the frozen
    # normative verifier pins; `decide_gate_measured` is the measured boundary
    # that refuses a bare string outright.
    if isinstance(repeat_status, ReplayComparisonOutcome):
        repeat_status = repeat_status_from_measured_outcome(repeat_status)
    elif not isinstance(repeat_status, str):
        raise UnmeasuredRepeatStatusError(
            f"repeat_status must be a measured ReplayComparisonOutcome or a legacy status string, "
            f"not {type(repeat_status).__name__}"
        )
    if not REQUIRED_METRICS.issubset(result.metrics) or not REQUIRED_FAMILY_METRICS.issubset(result.metrics): return "INVALID_PROTOCOL"
    if validity == "INVALID_PROTOCOL": return "INVALID_PROTOCOL"
    if validity == "NOT_RUN" or policy_status in {"BLOCKED", "BLOCKED_PREREQUISITE"}: return "NOT_RUN"
    if repeat_status == NOT_RUN: return NOT_RUN
    if repeat_status not in {"EQUAL", "VALID"}: return "INVALID_PROTOCOL"
    t = thresholds or {"semantic_num": 20, "paired_num": 5, "family_num": 3}
    semantic = result.metrics["hit_at_10.semantic"].numerator >= t["semantic_num"]
    paired = result.metrics["paired_lift.semantic_minus_metadata"].numerator >= t["paired_num"]
    families = all(result.metrics[key].numerator >= t["family_num"] for key in REQUIRED_FAMILY_METRICS)
    return "PASS" if semantic and paired and families else "FAIL"


def decide_gate_measured(result: EvaluationResult, *, validity: str, policy_status: str,
                         repeat_comparison: ReplayComparisonOutcome,
                         thresholds: Mapping[str, int] | None = None) -> str:
    """Provenance-carrying decision boundary: PASS requires a MEASURED EQUAL.

    Accepts only the sealed outcome produced by ``measure_repeat_comparison`` /
    ``compare_replay_projections`` and derives the repeat status inside. A bare
    caller-supplied string (e.g. ``"EQUAL"`` or ``"PASS"``) raises
    :class:`UnmeasuredRepeatStatusError`, so no assertion alone can reach PASS.
    """
    status = repeat_status_from_measured_outcome(repeat_comparison)
    return decide_gate(result, validity=validity, policy_status=policy_status, repeat_status=status, thresholds=thresholds)

def report(result: EvaluationResult, *, run_id: str, authority: str, reviewers: Sequence[str], validity: str, policy_status: str, repeat_status: str | ReplayComparisonOutcome, gate_owner_id: str | None = None, run_manifest: Mapping[str, Any] | None = None, policy_decision_id: str | None = None, expected_policy_decision_id: str | None = None, required_metric_ids: Sequence[str] = tuple(REQUIRED_METRICS)) -> ReportResult:
    if gate_owner_id is not None and gate_owner_id != authority: raise ValueError("gate owner mismatch")
    if run_manifest is not None and (run_manifest.get("run_id") != run_id or run_manifest.get("gate_owner_id") != authority): raise ValueError("run manifest binding mismatch")
    if policy_status != "ALLOW":
        # A blocked prerequisite is projected by precedence; any other policy
        # state is an invalid protocol rather than a quality miss.
        if policy_status not in {"BLOCKED", "BLOCKED_PREREQUISITE"}: raise ValueError("policy binding mismatch")
    if expected_policy_decision_id is not None and policy_decision_id != expected_policy_decision_id: raise ValueError("policy decision binding mismatch")
    if not set(required_metric_ids).issubset(result.metrics): raise ValueError("required metric missing")
    if isinstance(repeat_status, ReplayComparisonOutcome):
        decision = decide_gate_measured(result, validity=validity, policy_status=policy_status, repeat_comparison=repeat_status)
        repeat_provenance = REPEAT_PROVENANCE_MEASURED
    else:
        decision = decide_gate(result, validity=validity, policy_status=policy_status, repeat_status=repeat_status)
        repeat_provenance = REPEAT_PROVENANCE_UNPROVEN
    benchmark = "VALID" if decision in {"PASS", "FAIL"} else ("INVALID_PROTOCOL" if decision == "INVALID_PROTOCOL" else "NOT_RUN")
    metrics_digest = digest_bytes(canonical_bytes({key: value.to_dict() for key, value in sorted(result.metrics.items())}))
    if run_manifest is not None and run_manifest.get("metrics_digest") not in (None, metrics_digest):
        raise ValueError("metrics digest binding mismatch")
    return ReportResult(decision, benchmark, "NONE" if decision in {"PASS", "FAIL"} else decision, run_id, authority, tuple(reviewers), metrics_digest, repeat_provenance)

def render_gate_decision(result: EvaluationResult, *, run_id: str, authority: str,
                         reviewers: Sequence[str], validity: str, policy_status: str,
                         repeat_status: str | ReplayComparisonOutcome, threshold_digest: str,
                         gate_owner_id: str | None = None,
                         decided_at: str | None = None) -> tuple[ReportResult, bytes, str]:
    """Return the closed markdown payload, its digest, and report projection."""
    projection = report(result, run_id=run_id, authority=authority, reviewers=reviewers,
                        validity=validity, policy_status=policy_status,
                        repeat_status=repeat_status, gate_owner_id=gate_owner_id)
    when = decided_at or PINNED_DECIDED_AT
    lines = [f"run_id: {run_id}", f"benchmark_status: {projection.benchmark_status}",
             f"gate_decision: {projection.gate_decision}", f"stop_reason: {projection.stop_reason}",
             f"metrics_digest: {projection.metrics_digest}", f"threshold_digest: {threshold_digest}",
             f"authority: {authority}", f"reviewers: {','.join(reviewers)}", f"decided_at: {when}"]
    payload = ("\n".join(lines) + "\n").encode("utf-8")
    return projection, payload, digest_bytes(payload)
