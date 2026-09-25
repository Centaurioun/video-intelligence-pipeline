"""Gate 1 framework domain and verification primitives."""

from .canonical import canonical_json_bytes, sha256_hex
from .errors import ErrorCode, Gate1Error

__all__ = ["ErrorCode", "Gate1Error", "canonical_json_bytes", "sha256_hex"]
