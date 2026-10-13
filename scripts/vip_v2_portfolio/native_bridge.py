from __future__ import annotations

from typing import Protocol

from .native_binding import (
    BindingVerdict,
    NativeExpectation,
    NativeObservation,
    verify_native_binding,
)


class NativeHostCapability(Protocol):
    """Injected read-only capability for observing an existing native thread."""

    def observe_thread(self, target: dict[str, object]) -> object: ...


def _project_target(expected: NativeExpectation) -> dict[str, object]:
    return {
        "type": "project",
        "projectId": expected.project_id,
        "environment": {
            "type": "worktree",
            "cwd": expected.cwd,
            "worktreeIdentity": expected.worktree_identity,
            "branchName": expected.named_branch,
            "baseSha": expected.base_sha,
        },
    }


class NativeHostProbe:
    """Bind an injected host observation to a C1 expectation; never creates threads."""

    def __init__(self, capability: NativeHostCapability | None):
        self._capability = capability

    def probe(
        self,
        expected: NativeExpectation,
        *,
        target: object | None = None,
    ) -> BindingVerdict:
        if type(expected) is not NativeExpectation:
            return BindingVerdict("REFUSED_WORKTREE_BINDING")

        required_target = _project_target(expected)
        supplied_target = required_target if target is None else target
        if type(supplied_target) is not dict or supplied_target != required_target:
            return BindingVerdict("REFUSED_WORKTREE_BINDING")

        capability = self._capability
        observe = getattr(capability, "observe_thread", None)
        if not callable(observe):
            return BindingVerdict("REFUSED_WORKTREE_BINDING")

        try:
            observed = observe(required_target.copy())
        except Exception:
            return BindingVerdict("REFUSED_WORKTREE_BINDING")
        if type(observed) is not NativeObservation:
            return BindingVerdict("REFUSED_WORKTREE_BINDING")
        return verify_native_binding(expected, observed)
