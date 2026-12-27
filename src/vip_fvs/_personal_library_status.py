"""Private helpers for library_status reply construction."""
from __future__ import annotations

import os

_PRE_UNIT_MASKABLE_STATES = frozenset({"FAILED", "CANCELLED", "INTERRUPTED_UNCERTAIN"})


def _status_total(job, has_declared_units):
    if job.state == "PREPARING":
        return 0
    if job.state in _PRE_UNIT_MASKABLE_STATES and not has_declared_units(job.job_id):
        return 0
    return job.total_units


def status_job_fields(job, has_declared_units):
    if not job:
        return dict(state="IDLE", job_id=None, completed=0, total=0)
    fields = dict(
        state=job.state,
        job_id=job.job_id,
        completed=job.completed_units,
        total=_status_total(job, has_declared_units),
    )
    if job.error_code:
        fields["error_code"] = job.error_code
    return fields


def status_coverage_fields(load_generation, current_pointer):
    try:
        manifest, _ = load_generation()
    except FileNotFoundError:
        coverage = "INVALID" if os.path.lexists(current_pointer) else "UNPUBLISHED"
        return dict(coverage=coverage)
    except (ValueError, OSError, TypeError, KeyError):
        return dict(coverage="INVALID")
    return dict(
        generation=manifest.sha256,
        coverage=manifest.coverage_state,
        included=len(manifest.included_occurrence_ids),
        excluded=len(manifest.excluded_occurrences),
    )
