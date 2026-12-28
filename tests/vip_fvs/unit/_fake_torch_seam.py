"""Test-only numpy-backed fake-torch seam for nonqualifying synthetic harnesses.

Isolated to ``tests/`` so production code never loads a fake ``torch`` module.
Provides only the minimal CPU tensor surface required by
``run_test_only_operational_fake_constructor`` and
``_call_with_model_entry_capture`` when real PyTorch is absent.
"""
from __future__ import annotations

import importlib.util
import sys
from dataclasses import dataclass
from types import SimpleNamespace

import numpy as np


@dataclass(frozen=True)
class _FakeDevice:
    type: str = "cpu"

    def __str__(self) -> str:
        return self.type


@dataclass(frozen=True)
class _FakeDType:
    name: str
    np_dtype: np.dtype

    def __str__(self) -> str:
        return self.name


_FLOAT16 = _FakeDType("torch.float16", np.dtype(np.float16))
_BFLOAT16 = _FakeDType("torch.bfloat16", np.dtype(np.float32))
_FLOAT32 = _FakeDType("torch.float32", np.dtype(np.float32))
_INT64 = _FakeDType("torch.int64", np.dtype(np.int64))
_UINT8 = _FakeDType("torch.uint8", np.dtype(np.uint8))
_BOOL = _FakeDType("torch.bool", np.dtype(np.bool_))

_NP_TO_FAKE_DTYPE = {
    np.dtype(np.float16): _FLOAT16,
    np.dtype(np.float32): _FLOAT32,
    np.dtype(np.int64): _INT64,
    np.dtype(np.uint8): _UINT8,
    np.dtype(np.bool_): _BOOL,
}


def _resolve_dtype(
    dtype: _FakeDType | None,
    fallback: _FakeDType = _FLOAT32,
) -> _FakeDType:
    return fallback if dtype is None else dtype


def _infer_dtype(array: np.ndarray) -> _FakeDType:
    return _NP_TO_FAKE_DTYPE.get(array.dtype, _FLOAT32)


def _normalize_shape(shape: tuple[object, ...]) -> tuple[int, ...]:
    if len(shape) == 1 and isinstance(shape[0], (tuple, list)):
        return tuple(int(dim) for dim in shape[0])
    return tuple(int(dim) for dim in shape)


def _unwrap_array(value: object) -> np.ndarray:
    if isinstance(value, _FakeTensor):
        return value._array
    return np.asarray(value)


class _FakeTensor:
    """Minimal CPU-only tensor double backed by a contiguous NumPy array."""

    device = _FakeDevice("cpu")
    requires_grad = False

    def __init__(self, array: np.ndarray, dtype: _FakeDType) -> None:
        self._array = np.ascontiguousarray(array, dtype=dtype.np_dtype)
        self._dtype = dtype

    @property
    def shape(self) -> tuple[int, ...]:
        return self._array.shape

    @property
    def ndim(self) -> int:
        return self._array.ndim

    @property
    def dtype(self) -> _FakeDType:
        return self._dtype

    def detach(self) -> _FakeTensor:
        return _FakeTensor(self._array.copy(), self._dtype)

    def clone(self) -> _FakeTensor:
        return _FakeTensor(self._array.copy(), self._dtype)

    def contiguous(self) -> _FakeTensor:
        return _FakeTensor(np.ascontiguousarray(self._array), self._dtype)

    def to(
        self,
        device: object = None,
        dtype: _FakeDType | None = None,
    ) -> _FakeTensor:
        if device is not None and str(device) != "cpu":
            raise ValueError(f"Unsupported fake-torch device: {device!r}")
        target_dtype = _resolve_dtype(dtype, self._dtype)
        return _FakeTensor(self._array.astype(target_dtype.np_dtype), target_dtype)

    def reshape(self, *shape: object) -> _FakeTensor:
        return _FakeTensor(
            self._array.reshape(_normalize_shape(shape)),
            self._dtype,
        )

    def view(self, dtype: _FakeDType) -> _FakeTensor:
        raw = np.ascontiguousarray(self._array).view(dtype.np_dtype)
        return _FakeTensor(raw, dtype)

    def numpy(self) -> np.ndarray:
        return self._array.copy()

    def tolist(self) -> object:
        return self._array.tolist()

    def item(self) -> object:
        return self._array.item()

    def is_floating_point(self) -> bool:
        return self._dtype in (_FLOAT16, _BFLOAT16, _FLOAT32)

    def is_complex(self) -> bool:
        return False

    def __getitem__(self, index: object) -> _FakeTensor:
        return _FakeTensor(np.asarray(self._array[index]), self._dtype)


def _zeros(
    shape: tuple[int, ...],
    *,
    dtype: _FakeDType | None = None,
) -> _FakeTensor:
    resolved = _resolve_dtype(dtype, _FLOAT32)
    return _FakeTensor(np.zeros(shape, dtype=resolved.np_dtype), resolved)


def _ones(
    shape: tuple[int, ...],
    *,
    dtype: _FakeDType | None = None,
) -> _FakeTensor:
    resolved = _resolve_dtype(dtype, _FLOAT32)
    return _FakeTensor(np.ones(shape, dtype=resolved.np_dtype), resolved)


def _as_tensor(
    data: object,
    *,
    dtype: _FakeDType | None = None,
) -> _FakeTensor:
    array = _unwrap_array(data)
    resolved = _resolve_dtype(dtype, _infer_dtype(array))
    return _FakeTensor(array.astype(resolved.np_dtype, copy=True), resolved)


def _stack(
    tensors: tuple[_FakeTensor, ...] | list[_FakeTensor],
    dim: int = 0,
) -> _FakeTensor:
    stacked = np.stack([_unwrap_array(item) for item in tensors], axis=dim)
    first_dtype = tensors[0].dtype if tensors else _FLOAT32
    return _FakeTensor(stacked, first_dtype)


def _arange(
    *args: int,
    dtype: _FakeDType | None = None,
) -> _FakeTensor:
    resolved = _resolve_dtype(dtype, _INT64)
    return _FakeTensor(np.arange(*args, dtype=resolved.np_dtype), resolved)


def _equal(left: object, right: object) -> bool:
    if not isinstance(left, _FakeTensor) or not isinstance(right, _FakeTensor):
        return False
    if left.dtype != right.dtype or left.shape != right.shape:
        return False
    return bool(np.array_equal(left._array, right._array))


def build_fake_torch_module() -> SimpleNamespace:
    """Return a minimal ``SimpleNamespace`` standing in for ``torch``."""
    return SimpleNamespace(
        Tensor=_FakeTensor,
        float16=_FLOAT16,
        bfloat16=_BFLOAT16,
        float32=_FLOAT32,
        int64=_INT64,
        uint8=_UINT8,
        bool=_BOOL,
        zeros=_zeros,
        ones=_ones,
        as_tensor=_as_tensor,
        tensor=_as_tensor,
        stack=_stack,
        arange=_arange,
        equal=_equal,
    )


def ensure_torch_or_fake_seam(monkeypatch: object) -> None:
    """Inject the test-only fake ``torch`` module only when real ``torch`` is absent."""
    if "torch" in sys.modules or importlib.util.find_spec("torch") is not None:
        return
    monkeypatch.setitem(sys.modules, "torch", build_fake_torch_module())


def build_dummy_frame_payloads() -> tuple[object, object]:
    """Build two 3x2x2 dummy frame payloads using torch if available, else NumPy."""
    try:
        import torch
    except ModuleNotFoundError:
        return (
            np.zeros((3, 2, 2), dtype=np.float32),
            np.ones((3, 2, 2), dtype=np.float32),
        )
    return torch.zeros((3, 2, 2)), torch.ones((3, 2, 2))
