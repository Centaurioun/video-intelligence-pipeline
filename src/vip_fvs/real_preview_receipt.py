"""Digest-sealed receipt for one local REAL non-production preview.

This profile is intentionally separate from :mod:`real_receipt`, which records
preparation/editorial history.  It records only measured technical preview
evidence and never confers export, production, Gate-3, or synthetic authority.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import tempfile
from typing import Any, Mapping

SCHEMA = "vip_fvs.real_preview_receipt.v1"
SCOPE = "LOCAL_REAL_NON_PRODUCTION_PREVIEW"
_FIELDS = {"schema", "receipt_id", "run_id", "attempt_id", "status", "scope", "source", "lifecycle", "authorization", "preview", "verifier", "technical_qc", "tooling", "production_eligible", "export_eligible", "NOT_OBSERVED"}
_DIGEST_FIELDS = ("source_sha256", "review_bundle_digest", "decision_digest", "plan_digest", "placement_digest", "mapping_digest", "authorization_digest", "output_sha256", "source_sha256_before", "source_sha256_after", "preview_digest", "digest", "ffprobe_digest", "ffmpeg_digest", "configuration_digest")
_FORBIDDEN = {"gate3", "gate3_receipt", "m3", "M3", "synthetic", "synthetic_suite", "rendered_output", "production_claim", "visual_claim", "audio_claim", "technical_qc_claim"}


def _canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def receipt_digest(record: Mapping[str, Any]) -> str:
    return _digest({k: record[k] for k in _FIELDS})


def _required_map(value: Any, keys: set[str], name: str) -> None:
    if not isinstance(value, Mapping) or set(value) != keys:
        raise ValueError(f"{name} fields mismatch")


def _sha(value: Any, name: str) -> None:
    if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
        raise ValueError(f"{name} must be a SHA-256 digest")


def _scan(value: Any, path: str = "receipt") -> None:
    if isinstance(value, Mapping):
        if _FORBIDDEN.intersection(value):
            raise ValueError(f"{path} contains non-preview claim")
        for k, v in value.items():
            _scan(v, f"{path}.{k}")
    elif isinstance(value, list):
        for i, v in enumerate(value):
            _scan(v, f"{path}[{i}]")


class RealPreviewReceipt:
    def __init__(self, record: dict[str, Any], record_digest: str):
        self.record, self.record_digest = record, record_digest

    @classmethod
    def create(cls, record: Mapping[str, Any]) -> "RealPreviewReceipt":
        value = dict(record)
        if set(value) != _FIELDS:
            raise ValueError("real preview receipt fields mismatch")
        if value["schema"] != SCHEMA or value["scope"] != SCOPE:
            raise ValueError("unexpected real preview receipt identity")
        for key in ("receipt_id", "run_id", "attempt_id", "status"):
            if not isinstance(value[key], str) or not value[key].strip():
                raise ValueError(f"{key} must be non-empty")
        if value["status"] not in {"SUCCEEDED", "REFUSED", "FAILED"}:
            raise ValueError("invalid preview status")
        if value["production_eligible"] is not False or value["export_eligible"] is not False:
            raise ValueError("preview receipt cannot grant production/export authority")
        _required_map(value["source"], {"source_revision_id", "source_sha256", "source_byte_count", "selected_stream_index", "timebase"}, "source")
        _required_map(value["lifecycle"], {"review_bundle_ref", "review_bundle_digest", "decision_ref", "decision_digest", "plan_ref", "plan_digest", "placement_digest", "mapping_digest"}, "lifecycle")
        _required_map(value["authorization"], {"authorization_id", "authorization_digest", "policy_identity", "scope"}, "authorization")
        _required_map(value["preview"], {"output_ref", "output_sha256", "output_byte_count", "source_sha256_before", "source_sha256_after", "source_byte_count_before", "source_byte_count_after", "source_start_pts", "source_end_pts", "preview_digest"}, "preview")
        _required_map(value["verifier"], {"status", "attempt_id", "digest"}, "verifier")
        _required_map(value["technical_qc"], {"status", "attempt_id", "digest"}, "technical_qc")
        _required_map(value["tooling"], {"ffprobe_digest", "ffmpeg_digest", "configuration_digest"}, "tooling")
        if value["authorization"]["scope"] != "NON_PRODUCTION_PREVIEW":
            raise ValueError("invalid preview authorization scope")
        if not isinstance(value["NOT_OBSERVED"], list) or not value["NOT_OBSERVED"]:
            raise ValueError("NOT_OBSERVED must record unavailable inspection")
        for container_name in ("source", "lifecycle", "authorization", "preview", "verifier", "technical_qc", "tooling"):
            for key, item in value[container_name].items():
                if key in _DIGEST_FIELDS:
                    _sha(item, f"{container_name}.{key}")
        for name in ("source_byte_count", "selected_stream_index", "output_byte_count", "source_byte_count_before", "source_byte_count_after", "source_start_pts", "source_end_pts"):
            container = "source" if name in value["source"] else "preview"
            if not isinstance(value[container][name], int) or isinstance(value[container][name], bool) or value[container][name] < 0:
                raise ValueError(f"{container}.{name} must be a non-negative integer")
        _required_map(value["source"]["timebase"], {"num", "den"}, "source.timebase")
        if value["source"]["timebase"]["num"] < 1 or value["source"]["timebase"]["den"] < 1:
            raise ValueError("timebase must be positive")
        _scan(value)
        return cls(value, receipt_digest(value))

    def to_record(self) -> dict[str, Any]:
        return {**self.record, "record_digest": self.record_digest}


def save_real_preview_receipt(receipt: RealPreviewReceipt, path: str | os.PathLike[str]) -> Path:
    if not isinstance(receipt, RealPreviewReceipt):
        raise TypeError("receipt must be RealPreviewReceipt")
    target = Path(path); target.parent.mkdir(parents=True, exist_ok=True)
    data = _canonical(receipt.to_record()) + b"\n"
    if target.exists():
        if load_real_preview_receipt(target).record_digest != receipt.record_digest:
            raise ValueError("sealed preview receipt differs")
        return target
    fd, temporary = tempfile.mkstemp(prefix=f".{target.name}.", dir=str(target.parent))
    with os.fdopen(fd, "wb") as stream:
        stream.write(data); stream.flush(); os.fsync(stream.fileno())
    try:
        os.link(temporary, target)
    except FileExistsError:
        if load_real_preview_receipt(target).record_digest != receipt.record_digest:
            raise ValueError("sealed preview receipt differs")
    finally:
        try: os.unlink(temporary)
        except FileNotFoundError: pass
    return target


def load_real_preview_receipt(path: str | os.PathLike[str]) -> RealPreviewReceipt:
    raw = Path(path).read_bytes()
    if not raw.endswith(b"\n"):
        raise ValueError("preview receipt is not canonical sealed JSON")
    record = json.loads(raw[:-1].decode("utf-8"))
    supplied = record.pop("record_digest", None)
    receipt = RealPreviewReceipt.create(record)
    if supplied != receipt.record_digest or _canonical({**record, "record_digest": supplied}) + b"\n" != raw:
        raise ValueError("preview receipt digest or canonical encoding mismatch")
    return receipt


__all__ = ["RealPreviewReceipt", "receipt_digest", "save_real_preview_receipt", "load_real_preview_receipt"]
