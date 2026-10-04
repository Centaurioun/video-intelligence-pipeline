# H3-D04 volatile identity normalization falsifier audit

## Disposition

**DEFECT_CONFIRMED. D04 repair is required.** The exact candidate is `568095a1ad3caad120abeacbdd8cf0492f1f9b35` (tree `373a2f35acebb61b4fd8c202af80cd9e100a6b1f`). The proof is a valid synthetic closure that passes the exact D04 verifier with `failure_ledger.occurred_at` set to either `2026-10-04T00:00:00Z` or `2026-10-04T00:00:01Z`. Frozen protocol digest, derived run ID, and benchmark report identity stay the same; the failure-ledger identity digest changes, so the full identity map changes.

The frozen design says wall-clock/resource observations are recorded as observations rather than identity inputs (spec, §13.3, lines 443–452 in frozen source commit `2db80cdc666ef28e00e078db53d107b00a2bd41c`). D04’s `VOLATILE_FIELDS` contains only `wall_time_ms` (`src/gate1/artifacts.py:451-478`), while `identity_digest_map` hashes `failure_ledger.occurred_at` (`src/gate1/artifacts.py:481-495`). The ledger schema permits any nonempty occurrence timestamp (`schemas/gate1/failure_ledger.json:14-24`) and the verifier does not constrain it. The serializer helper’s default `SYNTHETIC_FIXED` (`src/gate1/artifacts.py:151-174`) is helpful for D05 but does not establish the general identity normalization contract because the verifier accepts a different timestamp.

## Identity surfaces

- **Frozen protocol digest:** hashes the full comparison contract, ordered descriptors and policies, source partitions, generated ranking-input declarations, tie/retry/resource controls, and synthetic fault (`src/gate1/artifacts.py:317-335`). It intentionally excludes authority SHA, paths, time, PID, and resource observations in its docstring. `run_id` derives only from this digest (`src/gate1/artifacts.py:347-349`).
- **Artifact identity map:** hashes each present artifact after recursively removing keys in `VOLATILE_FIELDS`; this implementation removes only the key `wall_time_ms` (`src/gate1/artifacts.py:451-495`). It does not remove `occurred_at`, `cpu_time_ms`, `peak_memory_bytes`, or `bytes_read`.
- **Artifact report identity:** the benchmark report digest stayed fixed in both the baseline reconstruction and timestamp falsifier because the report has no runtime timestamp. In the two-baseline reconstruction it was `a5a21859e9d55fb040aefda546991496a54fe221faf250eddc27a487dda36ffa`.
- **Derived run identity:** both baseline and timestamp variants recomputed the same frozen digest `cd8566744be556f93d6f5138a6ad7941d0d7107536575fd86ea2e6c7230998bf` and run ID `syn-cd8566744be556f9`.

## Runtime/resource inventory

The complete field-by-field inventory and mechanism participation is in `field-classification.json`. The time/resource fields represented by the D04 schemas are `envelope.wall_time_ms`, `resource_observations.wall_time_ms`, `resource_observations.cpu_time_ms`, `resource_observations.peak_memory_bytes`, `resource_observations.bytes_read`, and `failure_ledger.occurred_at`. `wall_time_ms` keys are stripped globally. The other resource keys and `occurred_at` remain identity inputs. Current synthetic verification requires envelope wall time to be null and all resource-observation values to be `NOT_OBSERVED` (`src/gate1/verify.py:275-281`); the D01 validator also refuses observed synthetic backend/runtime and resource fields (`src/gate1/contracts/validator.py:234-259`). These restrictions make resource observations unavailable in a valid D05 generated closure, but do not protect the unvalidated `occurred_at` value.

No PID, host, mtime, or filesystem-path fields exist in the ten-artifact Gate-1 schemas. The artifact output root path does not enter the identity map. `attempt_id` is provenance and participates in artifact identity but not frozen scientific identity; D05 must fix its synthetic value for repeated-artifact identity. Comparison controls, ordered descriptors/policies, source partitions, ranking-input declarations, and synthetic fault are identity-relevant frozen inputs. See `field-classification.json` for the complete split between protocol identity and artifact identity.

## Independent two-run reconstruction

The existing checked-in synthetic candidate fixture was constructed twice, verified, written to separate temporary roots, and digested. Both closures passed; all ten identity digests, protocol digest, run ID, and report digest matched. Varying only the valid ledger occurrence timestamp then passed verification twice but changed the failure-ledger identity from `343943aa21bdebf100cbbf7605517ec5d8c3aa33a15e23c867c45fe44cf0defb` to `5c6f12333ca32e1d76a1345283a7edf6805b8c8c0a89fc80ead9e7433dc228cc`. The exact reproduction results and supporting probes are in `reproducer.json`. The only changed per-artifact identity entry was `failure_ledger.json`; `benchmark_report.json` retained the same digest.

## D05 requirement

D05 still must use deterministic generated contract/descriptors/policies/source IDs/ranking-input declarations, attempt IDs, vectors, judgments, fault selection, status, and report-producing values. It must set `wall_time_ms` to null and keep backend/runtime/resource observations `NOT_OBSERVED`; it should use the deterministic `SYNTHETIC_FIXED` ledger occurrence value. Those fixture choices make D05 repeatable, but they cannot repair D04’s generic identity normalization: the verifier accepts varying `occurred_at`, and its identity map gives that volatile observation scientific artifact identity weight.

## Scope and limits

This was read-only against product/test code and used only the exact D04 fixture and local verifier. No provider/model/network/protected-media action occurred. `pytest` is absent from the environment, so the existing test module could not be imported as a module; the fixture function was AST-extracted and the D04 verifier was called directly. The direct reconstruction succeeded with the standard-library Python 3 runtime. No tests or product repairs were run or made.

## Pre-push checks

- Both JSON artifacts parse with `python3 -m json.tool`; staged `git diff --check` is clean.
- The staged high-confidence secret-pattern scan returned no matches.
- `scripts/verify-workspace.sh` was run on the exact-candidate audit branch. It failed because this branch is not `main`, the historical candidate reference pack/prototype-local `.env.local` state differs from the current workspace verifier expectations, and the current source-authorization ledger does not recognize four historical Gate-1 files (`src/gate1/canonical_json.py`, `src/gate1/contracts/__init__.py`, `src/gate1/contracts/types.py`, and `src/gate1/contracts/validator.py`). These are branch-baseline findings; no such files were edited by this audit.
