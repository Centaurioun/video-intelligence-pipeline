"""Private helpers for DeliveryService.process cancellation and failure handling."""
from __future__ import annotations

import logging

from persistent_local_index.video_persistence import open_video_revision
from .personal_library_indexing import (
    IndexingCancelled,
    MAX_INDEX_WINDOWS_PER_BATCH,
    execute_video_index_job,
)
from .personal_library_jobs import ExecutionObservation
from .personal_model_client import PersonalModelExecutionError

_PREPARATION_ERROR_CODES = frozenset({
    "STAGING_EXHAUSTED", "SAMPLE_LIMIT_EXCEEDED", "UNSUPPORTED_STREAM_TIMING",
    "SOURCE_REVISION_CHANGED", "CONCURRENT_WRITER", "DECODE_FAILED",
    "DECODE_TIMEOUT", "INVALID_SOURCE_INVENTORY", "UNVERIFIED_NATIVE_TIMING",
})


def complete_live_cancellation(jobs, key: str, execution_id: str) -> None:
    class Terminal:
        def inspect(self, job_id, eid):
            return ExecutionObservation((job_id, eid) == (key, execution_id),
                                        job_id, eid, running=False)

    jobs.complete_cancellation(key, Terminal())


def is_cancelled_execution_error(exc: Exception, jobs, key: str) -> bool:
    if not isinstance(exc, PersonalModelExecutionError):
        return False
    if getattr(exc, "code", str(exc)) not in {"CANCELED", "WORKER_REQUEST_CANCELED"}:
        return False
    return jobs.get_header(key).state == "CANCELLING"


def execute_store_job(jobs, live, plan: dict) -> None:
    key = plan["key"]
    with open_video_revision(plan["paths"], plan["identity"], create=True) as store:
        execute_video_index_job(
            inventory_root=plan["source"], inventory=plan["inventory"], job_store=jobs,
            job_id=key, execution_owner=live, video_store=store, units=plan["units"],
            client=live.client, batch_size=MAX_INDEX_WINDOWS_PER_BATCH,
            prior_generation=plan["prior"],
            cancellation_requested=lambda: jobs.get_header(key).state == "CANCELLING",
        )


def handle_live_exception(exc: Exception, jobs, live) -> bool:
    key = live.job_id
    if isinstance(exc, IndexingCancelled):
        if live.client.active_request_id is not None:
            return False
        complete_live_cancellation(jobs, key, live.execution_id)
        return True
    if is_cancelled_execution_error(exc, jobs, key):
        complete_live_cancellation(jobs, key, live.execution_id)
        return True
    return False


def handle_process_failure(jobs, key: str, exc: Exception) -> None:
    state = jobs.get_header(key).state
    if state != "PREPARING":
        logging.error("Library operation ended in %s (%s)", state, type(exc).__name__)
        return
    code = str(exc)
    if code not in _PREPARATION_ERROR_CODES:
        code = "PREPARATION_FAILED"
    jobs.transition(key, "FAILED", error_code=code)
