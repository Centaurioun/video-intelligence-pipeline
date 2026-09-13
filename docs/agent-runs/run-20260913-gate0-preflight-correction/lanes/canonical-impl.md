# Lane memo: canonical implementation authority

Run: `run-20260913-gate0-preflight-correction`
Lane: `canonical-impl`
Inspection base: `main@4736b2e7ef3fa4646acc4ccfe3f767a0cc823359`
Mode: read-only canonical-main inspection; no protected media, model/runtime installation, provider call, or scored run.

## Finding

The former implementation-missing conclusion is an authority error and must be
removed: `REMOVED_AS_AUTHORITY_ERROR`. The canonical main tree contains the
bounded T00--T11 executable/synthetic runtime surface. The planning branch's
older code tree is not authoritative for current implementation state.

## Canonical evidence

- `scripts/gate0-run.sh` is present and executable in the canonical tree. It
  requires literal `/usr/bin/bwrap` and `/usr/bin/python3.11`, exports the
  repository source path, and dispatches through `gate0.launcher_attestation`.
- `src/gate0/cli.py` is present with the ordered command boundary for
  `prepare`, `inventory`, `split`, `label`, `preflight`, `extract`, `embed`,
  `rank`, `evaluate`, `report`, and `repeat`. Stage ordering is enforced by
  `gate0.run_state`; repeatability and preflight artifact binding are implemented.
- `src/gate0/launcher_attestation.py` materializes and validates the exact
  bwrap argv/mount policy, config-bound argv and mount digests, attestation
  transport, and child network-sentinel ledger events. `src/gate0/stages/preflight.py`
  provides synthetic attestation plus fail-closed observation when the literal
  binaries are unavailable.
- Stage/runtime modules are present: inventory/authorization and policy
  (`inventory.py`, `stages/inventory.py`, `policy.py`), relation split and labels
  (`split.py`, `labels.py`), temporal/extraction (`temporal.py`,
  `adapters/decoder.py`, `stages/extract.py`), representation arms and embedding
  seam (`arms/metadata.py`, `arms/semantic.py`, `stages/embed.py`), ranking,
  evaluation/report, lifecycle/rollback, and repeatability.
- Source-native temporal logic is implemented in `src/gate0/temporal.py`: exact
  rational PTS normalization, half-open four-second windows, target-slot
  conservation, presentation-order decoder input, mixed-time-base and missing
  tie/PTS failure states, and duplicate-source-frame provenance. Extraction uses
  the injected decoder seam in `src/gate0/stages/extract.py`; no real decoder or
  media was invoked here.
- `scripts/verify-gate0.py` is present and verifies config/digests, exact 13-file
  result inventory, schemas/foreign keys, synthetic-only, deny-network launcher
  shape, provider absence, secret/redaction and prohibited-artifact checks, and
  repeatability/closure projections.
- `config/gate0/default.json` and `schemas/gate0/` are present. The config keeps
  the real semantic arm intentionally placeholder-bound (`model_identity` and
  `space_id` `NOT_OBSERVED`, null weights digest, zero processor digest, and
  dimension `0`; offline/local-only boundary).
- `tests/gate0/` contains synthetic acceptance, CLI/verifier, policy, launcher,
  temporal/PTS/window, representation, ranking, lifecycle, schema, and repeat
  tests. The checked-in temporal catalog has seven fixtures: CFR, VFR/non-unit
  time base, nonzero origin, duplicate PTS, missing PTS, tie oracle, and boundary.

`docs/gate0/implementation-receipt.md` is present (blob
`06f98329545f8560310cc9907b00bc9456e37259`). It records local synthetic T00--T11
acceptance, exact 13-artifact/schema and verifier evidence, and explicitly keeps
real host process-boundary execution, model/provider feasibility, decoder/media
behavior, archive execution, and scored retrieval `NOT_OBSERVED`. Its reported
historical test receipts are evidence of synthetic verification; they are not
real-host or real-media observations.

## Corrected state classification

| Surface | State |
|---|---|
| T00--T11 executable implementation on canonical main | `READY` (synthetic implementation level) |
| CLI, artifact contracts, schemas, verifier, synthetic fixtures/tests | `READY` (synthetic implementation/evidence level) |
| Source-native temporal/extraction implementation | implemented and synthetically verified; real decoder/media observation `NOT_OBSERVED` |
| Literal Linux bwrap/Python child boundary | `NOT_OBSERVED` here; host prerequisite remains blocked where binaries are absent |
| Real network-deny enforcement, resource behavior, artifact production | `NOT_OBSERVED` |
| Real semantic model/runtime/inference/retrieval | `NOT_OBSERVED`; config remains placeholder-bound and prerequisite remains blocked |

No implementation blocker should remain solely because the planning branch
predates these canonical implementation commits.

