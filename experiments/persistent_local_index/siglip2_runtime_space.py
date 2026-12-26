"""CLI helper for deriving explicit SigLIP2 V2 runtime space fields."""
from __future__ import annotations

from typing import Any

_SIGLIP2_DEVICE_BACKEND = {
    "cpu": "pytorch-cpu",
    "mps": "pytorch-mps",
}


def _arg_or_default(args: Any, name: str, default: Any) -> Any:
    value = getattr(args, name, None)
    return value if value else default


def siglip2_runtime_space_fields(
    is_siglip2: bool, args: Any
) -> tuple[str | None, str | None, int | None]:
    """Return explicit V2 runtime fields for SigLIP2 CLI invocations."""
    if not is_siglip2:
        return None, None, None
    device = _arg_or_default(args, "device", "cpu")
    device_backend = _SIGLIP2_DEVICE_BACKEND.get(device)
    if device_backend is None:
        raise ValueError(f"UNSUPPORTED_DEVICE:{device!r}")
    policy_id = _arg_or_default(
        args, "precision_policy_id", "siglip2-fp32-compute-fp32-output"
    )
    policy_version = _arg_or_default(args, "precision_policy_version", 1)
    return device_backend, policy_id, policy_version
