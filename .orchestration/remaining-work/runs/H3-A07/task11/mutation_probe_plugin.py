"""Ephemeral pytest hook that applies one weakened implementation per Task-11 test."""
import dataclasses
import importlib
import types

import pytest


@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_runtest_call(item):
    name = item.name.split("[", 1)[0]
    restore = None
    if name == "test_old_frozen_seal_signature_cannot_accept_new_handoff_contract":
        target = item.module.seal
        original = target.seal_n4b
        weakened_code = (lambda *args, **kwargs: None).__code__
        weakened = types.FunctionType(weakened_code, original.__globals__, original.__name__)
        weakened.__annotations__ = original.__annotations__
        target.seal_n4b = weakened
        restore = lambda: setattr(target, "seal_n4b", original)
    elif name == "test_projection_fixture_does_not_supply_expected_values_to_verifier":
        target = importlib.import_module(
            "gate0.feasibility.macos_stage_b_evidence_projection",
        )
        original = target.project_signed_image

        def weakened(*args, **kwargs):
            projection = original(*args, **kwargs)
            return dataclasses.replace(projection, info_plist_bytes=b"mutated projection")

        target.project_signed_image = weakened
        restore = lambda: setattr(target, "project_signed_image", original)
    elif name in {
        "test_manifest_expected_bytes_are_independent_literal",
        "test_missing_member_cannot_be_hidden_by_empty_fixture_default",
    }:
        target = importlib.import_module(
            "gate0.feasibility.macos_stage_b_evidence_projection",
        )
        original = target._serialize_canonical_identity_json
        target._serialize_canonical_identity_json = lambda document: b"{}"
        restore = lambda: setattr(target, "_serialize_canonical_identity_json", original)
    try:
        yield
    finally:
        if restore is not None:
            restore()
