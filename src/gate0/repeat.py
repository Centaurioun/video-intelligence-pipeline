"""Retry identity and immutable-attempt comparison helpers."""
from __future__ import annotations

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
