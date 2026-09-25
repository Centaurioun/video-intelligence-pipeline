"""Target 3: a single observation is not a distribution.

MetricSummary.minimum/maximum/mean must be None unless n >= 2, and a
NOT_OBSERVED row must never contribute a value or a statistic.
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from harness import (  # noqa: E402
    attempt_record, emit, not_observed_row, observed_row, record, seal_valid,
)

from gate2.contracts import Availability, MetricSummary  # noqa: E402
from gate2.measurement import reconcile_attempts  # noqa: E402

ALL = ["attempt-1", "attempt-2", "attempt-3"]


def summary_of(rows, n, minimum, maximum, mean, metric_id="query_latency", unit="ms"):
    return MetricSummary(metric_id, unit, tuple(rows), n, minimum, maximum, mean)


def try_summary(label, expect, rows, n, minimum, maximum, mean, verdict="HOLDS",
                metric_id="query_latency", unit="ms"):
    try:
        value = summary_of(rows, n, minimum, maximum, mean, metric_id=metric_id, unit=unit)
    except BaseException as exc:  # noqa: BLE001
        record(label, expect, f"RAISED {type(exc).__name__}: {exc}", verdict)
        return None
    record(label, expect, f"RETURNED n={value.n} min={value.minimum} max={value.maximum} "
                          f"mean={value.mean}", "REVIEW_accepted" if verdict == "HOLDS" else verdict)
    return value


R1 = observed_row("attempt-1", 5.0)
R2 = observed_row("attempt-2", 7.0)
N1 = not_observed_row("attempt-1", "index unreadable")

# --- n = 0 ---------------------------------------------------------------
try_summary("3a n=0, stats None", "accepted", [], 0, None, None, None, verdict="HOLDS")
try_summary("3b n=0, mean=0.0 (fabricated statistic)", "ValueError", [], 0, None, None, 0.0)
try_summary("3c n=0, mean=None min=0.0", "ValueError", [], 0, 0.0, None, None)

# --- n = 1 ---------------------------------------------------------------
try_summary("3d n=1 OBSERVED, stats None", "accepted", [R1], 1, None, None, None, verdict="HOLDS")
try_summary("3e n=1 OBSERVED, mean=5.0 (mean from ONE row)", "ValueError",
            [R1], 1, 5.0, 5.0, 5.0)
try_summary("3f n=1 OBSERVED, min only", "ValueError", [R1], 1, 5.0, None, None)
try_summary("3g n=1 NOT_OBSERVED, mean=0.0 (unavailable as zero)", "ValueError",
            [N1], 1, 0.0, 0.0, 0.0)

# --- n >= 2, all observed ------------------------------------------------
try_summary("3h n=2 all OBSERVED, correct stats", "accepted", [R1, R2], 2, 5.0, 7.0, 6.0,
            verdict="HOLDS")
try_summary("3i n=2 all OBSERVED, WRONG stats", "ValueError", [R1, R2], 2, 5.0, 7.0, 99.0)
try_summary("3j n=2 all OBSERVED, stats None", "accepted (allowed: stats are optional)",
            [R1, R2], 2, None, None, None, verdict="HOLDS_OBSERVATION")

# --- n >= 2 with a NOT_OBSERVED row mixed in -----------------------------
try_summary("3k n=2 (1 OBSERVED + 1 NOT_OBSERVED), stats from the SINGLE observed row",
            "ValueError (a distribution needs two OBSERVED values)",
            [R1, not_observed_row("attempt-2", "index unreadable")], 2, 5.0, 5.0, 5.0,
            verdict="DEFECT_single_observed_row_statistic")
try_summary("3l n=3 (1 OBSERVED + 2 NOT_OBSERVED), stats from the SINGLE observed row",
            "ValueError (a distribution needs two OBSERVED values)",
            [R1, not_observed_row("attempt-2", "absent"),
             not_observed_row("attempt-3", "absent")], 3, 5.0, 5.0, 5.0,
            verdict="DEFECT_single_observed_row_statistic")
try_summary("3m n=3 (2 OBSERVED + 1 NOT_OBSERVED), DELIBERATELY WRONG stats",
            "ValueError (stats must match the observed subset; the cross-check is skipped)",
            [R1, R2, not_observed_row("attempt-3", "absent")], 3, 1.0, 2.0, 3.0,
            verdict="DEFECT_mixed_summary_stats_unchecked")
try_summary("3n n=3 (2 OBSERVED + 1 NOT_OBSERVED), correct stats for the observed subset",
            "accepted", [R1, R2, not_observed_row("attempt-3", "absent")], 3, 5.0, 7.0, 6.0,
            verdict="HOLDS")
try_summary("3o n=3 (2 OBSERVED + 1 NOT_OBSERVED), mean from all incl. None-equivalent 0.0",
            "ValueError", [R1, R2, not_observed_row("attempt-3", "absent")], 3, 5.0, 7.0, 4.0,
            verdict="DEFECT_mixed_summary_stats_unchecked")

# --- structural invariants ----------------------------------------------
try_summary("3p n != len(raw_observations)", "ValueError", [R1, R2], 3, 5.0, 7.0, 6.0)
try_summary("3q duplicate observation identities", "ValueError", [R1, R1], 2, 5.0, 5.0, 5.0)
try_summary("3r metric_id mismatch", "ValueError", [R1, R2], 2, 5.0, 7.0, 6.0,
            metric_id="other_metric")
try_summary("3s unit mismatch", "ValueError", [R1, R2], 2, 5.0, 7.0, 6.0, unit="seconds")
try_summary("3t NaN as the mean", "ValueError or accepted-NaN",
            [R1, R2], 2, 5.0, 7.0, float("nan"))
try_summary("3u infinity as the max", "ValueError or accepted-inf",
            [R1, R2], 2, 5.0, float("inf"), 6.0)


# --- producer (reconcile) path ------------------------------------------
def reconcile(rows, attempts=None, prereg=None):
    attempts = attempts or [attempt_record(a, "COMPLETED", "VALID") for a in ALL]
    return reconcile_attempts(prereg or seal_valid(), attempts, rows)


def case_mixed_summary():
    acc = reconcile([observed_row("attempt-1", 5.0),
                     not_observed_row("attempt-2", "index unreadable"),
                     observed_row("attempt-3", 7.0)])
    s = acc.metrics["query_latency"].summary
    return {"n": s.n, "min": s.minimum, "max": s.maximum, "mean": s.mean,
            "observed_count": acc.metrics["query_latency"].observed_count,
            "not_observed_count": acc.metrics["query_latency"].not_observed_count}


record("3v producer path: 2 OBSERVED + 1 NOT_OBSERVED",
       "n=3, stats over the 2 observed values only, NOT_OBSERVED never counted as a value",
       json.dumps(case_mixed_summary()), "HOLDS")


def case_single_observed():
    acc = reconcile([observed_row("attempt-1", 5.0),
                     not_observed_row("attempt-2", "index unreadable"),
                     not_observed_row("attempt-3", "index unreadable")],)
    s = acc.metrics["query_latency"].summary
    return {"n": s.n, "min": s.minimum, "max": s.maximum, "mean": s.mean}


record("3w producer path: 1 OBSERVED + 2 NOT_OBSERVED",
       "stats all None (single observation is not a distribution)",
       json.dumps(case_single_observed()), "HOLDS")


def case_string_values():
    acc = reconcile([observed_row("attempt-1", "5"), observed_row("attempt-2", "7"),
                     observed_row("attempt-3", "9")])
    s = acc.metrics["query_latency"].summary
    return {"n": s.n, "min": s.minimum, "max": s.maximum, "mean": s.mean}


try:
    detail = case_string_values()
    record("3x producer path: three STRING values are accepted as observations",
           "MeasurementError/TypeError (schema: number)",
           f"RETURNED {detail}", "DEFECT_non_numeric_value_in_summary")
except BaseException as exc:  # noqa: BLE001
    record("3x producer path: three STRING values",
           "a clean contract error", f"RAISED {type(exc).__name__}: {exc}",
           "HOLDS_fail_closed_but_raw_TypeError")


def case_bool_values():
    acc = reconcile([observed_row("attempt-1", True), observed_row("attempt-2", False),
                     observed_row("attempt-3", True)])
    s = acc.metrics["query_latency"].summary
    return {"n": s.n, "min": s.minimum, "max": s.maximum, "mean": s.mean}


try:
    detail = case_bool_values()
    record("3y producer path: three BOOLEAN values are accepted as observations",
           "MeasurementError/TypeError (schema: number)",
           f"RETURNED {detail}", "DEFECT_boolean_value_in_summary")
except BaseException as exc:  # noqa: BLE001
    record("3y producer path: three BOOLEAN values",
           "a clean contract error", f"RAISED {type(exc).__name__}: {exc}",
           "HOLDS_fail_closed")


def case_single_string():
    acc = reconcile([observed_row("attempt-1", "5"),
                     not_observed_row("attempt-2", "absent"),
                     not_observed_row("attempt-3", "absent")])
    return {"n": acc.metrics["query_latency"].summary.n,
            "rows": [repr(r.value) for r in acc.metrics["query_latency"].rows]}


try:
    detail = case_single_string()
    record("3z producer path: ONE string value survives into the accounting",
           "MeasurementError", f"RETURNED {detail}", "DEFECT_non_numeric_value_in_summary")
except BaseException as exc:  # noqa: BLE001
    record("3z producer path: ONE string value", "MeasurementError",
           f"RAISED {type(exc).__name__}: {exc}", "HOLDS")

sys.exit(emit("p3_summary.py"))
