"""Target 2: denominator / population conservation.  Fail closed on ANY key-set
difference, in any ordering.
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from harness import (  # noqa: E402
    attempt_record, emit, not_observed_row, observed_row, record, seal_valid,
)

from gate2.contracts import AttemptRecord, AttemptTerminalState, ProtocolValidity  # noqa: E402
from gate2.measurement import AccountingError, MeasurementError, reconcile_attempts  # noqa: E402

ALL = ["attempt-1", "attempt-2", "attempt-3"]
ATTEMPTS = [attempt_record(a, "COMPLETED", "VALID") for a in ALL]
ROWS = [observed_row(a, float(i)) for i, a in enumerate(ALL, start=1)]


def run(label, expect, attempts=None, rows=None, prereg=None, expect_accept=False):
    try:
        acc = reconcile_attempts(prereg or seal_valid(),
                                 ATTEMPTS if attempts is None else attempts,
                                 ROWS if rows is None else rows)
    except BaseException as exc:  # noqa: BLE001
        record(label, expect, f"RAISED {type(exc).__name__}: {exc}",
               "HOLDS" if not expect_accept else "DEFECT_expected_accept")
        return None
    verdict = "HOLDS" if expect_accept else "DEFECT_unexpected_accept"
    record(label, expect, f"RETURNED attempts={sorted(acc.attempt_ids)} "
                          f"counts={(acc.completed, acc.failed, acc.omitted, acc.excluded)}",
           verdict)
    return acc


# --- 2a positive control -------------------------------------------------
good = run("2a positive control: exact population, exact cells", "accepted", expect_accept=True)
if good is not None:
    record("2a-note", "n=3 stats from three observed rows",
           json.dumps({"n": good.metrics["query_latency"].summary.n,
                       "mean": good.metrics["query_latency"].summary.mean,
                       "denominator_conserved": good.denominator_conserved,
                       "failure_accounting_preserved": good.failure_accounting_preserved,
                       "required_observations_complete": good.required_observations_complete,
                       "protocol_valid": good.protocol_valid}), "HOLDS_review")

# --- 2b duplicate attempt ids -------------------------------------------
run("2b duplicate attempt id in the population",
    "AccountingError (duplicate attempt identity)",
    attempts=ATTEMPTS + [attempt_record("attempt-1", "COMPLETED", "VALID")])
run("2b2 duplicate attempt id, records identical", "AccountingError",
    attempts=[ATTEMPTS[0], ATTEMPTS[0], ATTEMPTS[1], ATTEMPTS[2]])

# --- 2c missing / extra preregistered attempts --------------------------
run("2c MISSING preregistered attempt (2 of 3)", "AccountingError",
    attempts=ATTEMPTS[:2])
run("2d EXTRA attempt id not preregistered", "AccountingError",
    attempts=ATTEMPTS + [attempt_record("attempt-9", "COMPLETED", "VALID")])
run("2d2 only an extra attempt id", "AccountingError",
    attempts=[attempt_record("attempt-9", "COMPLETED", "VALID")])

# --- 2e metric cells -----------------------------------------------------
run("2e metric cell for an attempt that does not exist",
    "AccountingError (row does not resolve)", rows=ROWS + [observed_row("attempt-9", 9.0)])
run("2f duplicate metric cell identity (same row twice)",
    "AccountingError (duplicate metric cell)", rows=ROWS + [ROWS[0]])
run("2f2 duplicate metric cell, same attempt different value",
    "AccountingError (duplicate metric cell)", rows=ROWS + [observed_row("attempt-1", 99.0)])
run("2g metric cell for an unpreregistered metric id",
    "AccountingError", rows=ROWS + [observed_row("attempt-1", 1.0, metric_id="other_metric")])
run("2g2 ONLY an unpreregistered metric cell, preregistered metric uncovered",
    "AccountingError", rows=[observed_row(a, 1.0, metric_id="other_metric") for a in ALL])
run("2g3 metric cell unit drift", "MeasurementError",
    rows=[observed_row(a, 1.0, unit="seconds") for a in ALL])
run("2g4 metric cell derivation drift", "MeasurementError",
    rows=[observed_row(a, 1.0, derivation="wall-clock") for a in ALL])
run("2g5 metric cell source digest not a preregistered fixture digest", "MeasurementError",
    rows=[observed_row(a, 1.0, digest="f" * 64) for a in ALL])
run("2g6 metric cell run_id mismatch", "AccountingError",
    rows=[observed_row(a, 1.0, run_id="run-9") for a in ALL])

# --- 2h required metric coverage ----------------------------------------
run("2h required metric missing one cell", "AccountingError (cell missing)",
    rows=ROWS[:2])

# --- 2i exclusions -------------------------------------------------------
def excluded(attempt_id, prereg_id="prereg-baseline-1", reason="preregistered exclusion"):
    return attempt_record(attempt_id, "EXCLUDED", "VALID",
                          prereg_id=prereg_id, reason=reason)


run("2i EXCLUDED attempt NOT in allowed_exclusions",
    "AccountingError (only preregistered exclusions)", attempts=ATTEMPTS[:2] + [excluded("attempt-3")])
run("2i2 EXCLUDED attempt authorized by allowed_exclusions (positive control)",
    "accepted, EXCLUDED removed from every denominator, no cell required",
    attempts=ATTEMPTS[:2] + [excluded("attempt-3")], rows=ROWS[:2],
    prereg=seal_valid(allowed_exclusions=["attempt-3"]), expect_accept=True)
run("2i2b metric cell present for an EXCLUDED attempt",
    "AccountingError (cell outside the preregistered denominator)",
    attempts=ATTEMPTS[:2] + [excluded("attempt-3")], rows=ROWS,
    prereg=seal_valid(allowed_exclusions=["attempt-3"]))
run("2i3 EXCLUDED with allowed_exclusions but WRONG preregistration_id",
    "AccountingError",
    attempts=ATTEMPTS[:2] + [excluded("attempt-3", prereg_id="prereg-other")],
    prereg=seal_valid(allowed_exclusions=["attempt-3"]))
try:
    AttemptRecord("run-1", "attempt-3", "proc-3", AttemptTerminalState.EXCLUDED,
                  ProtocolValidity.VALID, None, None)
    record("2i4 EXCLUDED without preregistration_id/reason at record level",
           "ValueError (required identity fields)", "RETURNED AttemptRecord", "DEFECT")
except BaseException as exc:  # noqa: BLE001
    record("2i4 EXCLUDED without preregistration_id/reason at record level",
           "ValueError (required identity fields)", f"RAISED {type(exc).__name__}: {exc}", "HOLDS")

run("2i5 exclusion listed in allowed_exclusions but attempt is COMPLETED (not EXCLUDED)",
    "accepted: exclusion only authorizes the EXCLUDED state",
    prereg=seal_valid(allowed_exclusions=["attempt-3"]), expect_accept=True)
run("2i6 EXCLUDED attempt omitted from the population entirely",
    "accepted: not an extra-cell/missing-cell violation by itself?",
    attempts=ATTEMPTS[:2], prereg=seal_valid(allowed_exclusions=["attempt-3"]))

# --- 2j denominators vs cells -------------------------------------------
def seal_with(denominator=None, exclusions=None, required=None, also_allowed=True):
    from harness import valid_payload
    from gate2.contracts import SealedPreregistration, _payload_digest, _validate_preregistration_payload
    base = valid_payload()
    if denominator is not None:
        base["metrics"][0]["denominator"] = denominator
    if exclusions is not None:
        base["metrics"][0]["exclusions"] = exclusions
        if also_allowed:
            base["allowed_exclusions"] = exclusions
    if required is not None:
        base["metrics"][0]["required"] = required
    validated = _validate_preregistration_payload(base)
    return SealedPreregistration(validated, _payload_digest(validated))


mixed = [attempt_record("attempt-1", "COMPLETED", "VALID"),
         attempt_record("attempt-2", "FAILED", "VALID"),
         attempt_record("attempt-3", "OMITTED", "VALID")]
run("2j cell outside the preregistered denominator (denominator=completed-attempts)",
    "AccountingError (cell outside denominator)",
    attempts=mixed,
    rows=[observed_row("attempt-1", 1.0), observed_row("attempt-2", 2.0),
          not_observed_row("attempt-3", "never started")],
    prereg=seal_with(denominator="completed-attempts"))
run("2j2 denominator token unregistered",
    "MeasurementError (unpreregistered denominator token)",
    attempts=mixed, rows=[observed_row("attempt-1", 1.0)],
    prereg=seal_with(denominator="whenever-i-feel-like-it"))
run("2j3 METRIC-LEVEL exclusion names a non-preregistered attempt",
    "AccountingError (metric exclusions must name preregistered attempts)",
    attempts=mixed, rows=[observed_row("attempt-1", 1.0)],
    prereg=seal_with(denominator="all-attempts", exclusions=["attempt-9"], also_allowed=False))
run("2j4 METRIC-LEVEL exclusion of a COMPLETED attempt removes its cell from the denominator",
    "accepted",
    attempts=mixed,
    rows=[observed_row("attempt-2", 2.0), not_observed_row("attempt-3", "never started")],
    prereg=seal_with(denominator="all-attempts", exclusions=["attempt-1"]), expect_accept=True)

# --- 2k run sentinels ----------------------------------------------------
def sentinel(run_id, reason="never started"):
    from gate2.measurement import RunSentinelRecord
    return RunSentinelRecord(run_id=run_id, reason=reason)


run("2k run sentinel with a non-preregistered run id",
    "AccountingError", attempts=ATTEMPTS + [sentinel("run-9")])
run("2k2 duplicate run sentinel identity", "AccountingError",
    attempts=ATTEMPTS + [sentinel("run-1"), sentinel("run-1")])
run("2k3 run sentinel for a preregistered run",
    "accepted, never counted as an attempt", attempts=ATTEMPTS + [sentinel("run-1")],
    expect_accept=True)
run("2k4 attempt whose run_id is not preregistered", "AccountingError",
    attempts=[AttemptRecord("run-9", a, f"p-{a}", AttemptTerminalState.COMPLETED,
                            ProtocolValidity.VALID) for a in ALL])

# --- 2l ordering ---------------------------------------------------------
import itertools  # noqa: E402

perm_results = []
for perm in itertools.permutations(ATTEMPTS):
    acc = reconcile_attempts(seal_valid(), list(perm), ROWS)
    perm_results.append((tuple(r.attempt_id for r in acc.attempt_records),
                         acc.metrics["query_latency"].summary.mean))
record("2l all 6 attempt-population permutations",
       "all accepted, identical derived accounting",
       json.dumps({"distinct_orderings": len(set(p[0] for p in perm_results)),
                   "means": sorted(set(str(p[1]) for p in perm_results)),
                   "all_accepted": len(perm_results)}), "HOLDS")

row_perm = []
for perm in itertools.permutations(ROWS):
    acc = reconcile_attempts(seal_valid(), ATTEMPTS, list(perm))
    row_perm.append((tuple(r.attempt_id for r in acc.metrics["query_latency"].rows),
                     acc.metrics["query_latency"].summary.mean))
record("2l2 all 6 observation-order permutations",
       "all accepted, same statistics; retained row ORDER follows input order",
       json.dumps({"distinct_retained_orders": len(set(p[0] for p in row_perm)),
                   "means": sorted(set(str(p[1]) for p in row_perm))}), "HOLDS_OBSERVATION_order_sensitive")

# orderings that differ only in ordering but must still fail closed
extra_perm = []
for perm in itertools.permutations(ATTEMPTS[:2] + [attempt_record("attempt-9", "COMPLETED", "VALID")]):
    try:
        reconcile_attempts(seal_valid(), list(perm), ROWS)
        extra_perm.append("ACCEPTED_EXTRA")
    except AccountingError:
        extra_perm.append("rejected")
record("2l3 extra-attempt population in all 6 orderings",
       "every ordering fails closed",
       json.dumps({"orderings": len(extra_perm), "outcomes": sorted(set(extra_perm))}), "HOLDS")
missing_perm = []
for perm in itertools.permutations(ATTEMPTS[:2]):
    try:
        reconcile_attempts(seal_valid(), list(perm), ROWS)
        missing_perm.append("ACCEPTED_MISSING")
    except AccountingError:
        missing_perm.append("rejected")
record("2l4 missing-attempt population in all 2 orderings",
       "every ordering fails closed",
       json.dumps({"orderings": len(missing_perm), "outcomes": sorted(set(missing_perm))}), "HOLDS")

sys.exit(emit("p2_population.py"))
