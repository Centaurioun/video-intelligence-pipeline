"""Gate 2 — Reliability / Scale synthetic scaffolding.

Gate-2-local measurement and decision apparatus.  This package never mutates the
frozen shared contract, never calls a Gate-0 stage body, and never adopts a
reliability mechanism.
"""
from __future__ import annotations

SCHEMA_VERSION = "gate2.v1"

# Frozen bindings.  Consumed, never modified.
SHARED_CONTRACT_BLOB = "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b"
SHARED_CONTRACT_SHA256 = "87d3b05e15d68afb2e11377e83c82e57efba408102c3541e7c403c2405d38daa"
GATE0_SURFACE_AGGREGATE_SHA256 = "a814a03853110bec2d5aa0e7400f4676b84aeccbc81953fe3d244b08fb7a40af"
APPROVED_DESIGN_BLOB = "0fee9ae94c1640e665edd98ac11305838fd099ec"
ERRATUM_COMMIT_SHA = "a546e65b76a990e6e40d3f67619a8fa2e63bc855"
GATE_EXECUTION_BASE_SHA = "2d9981c1de62b77df6b095aadbc72439a86356a3"
RESOURCE_POLICY_BLOB = "7ab1a2937bb4bad62e2f8dd1fab2df249e46ca1c"
EXECUTOR_AMENDMENT_BLOB = "24b7e1cf3f75bae8428b420e01bd620a3c353686"

MAX_CONCURRENCY_WITHOUT_NEW_MEASUREMENT = 1

FROZEN_SURFACE_TREES = ("src/gate0", "schemas/gate0", "config/gate0", "tests/gate0")
