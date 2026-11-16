---
title: Synthetic source policies must match Gate-0 boundary identifiers
author: Centaurioun
date: 2026-11-15
branch: codex/pre-io-discovery-policy-clock-fix-20261115
id: l-6710df0e
scope: repo
status: active
src: agent
touches:
  - src/gate0/inventory.py
  - src/gate0/policy.py
  - src/gate0/stages/inventory.py
  - src/vip_fvs/coordinator.py
  - src/vip_fvs/source_adapter.py
  - tests/gate0/integration/test_inventory_policy.py
  - tests/vip_fvs/unit/test_source_adapter.py
---

## Decided
Before source I/O, validate discovery policy against Gate-0's required local provider and source-reference retention values. Preserve synthetic callers by using their canonical policy identifiers exactly.

## Tried and ruled out
Do not weaken preflight to accept a provider boundary taken from the grant itself; that would stop checking the source adapter's local-only boundary.

## Watch out
`LOCAL_ONLY` and `local_only` are distinct contract values. Existing synthetic orchestration must emit the same identifier that inventory preflight requires.

## In the code
`src/vip_fvs/source_adapter.py::inventory_source()` validates before `Path.is_file()` and `read_bytes()`. `src/vip_fvs/coordinator.py::SyntheticVerticalSliceServices` uses `local_only`.
