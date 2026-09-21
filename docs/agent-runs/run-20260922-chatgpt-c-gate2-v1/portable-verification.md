# Gate-2 Portable Verification

**Run:** `run-20260922-chatgpt-c-gate2-v1`  
**Result:** `PORTABLE_EXECUTION=NOT_OBSERVED`

## Intended exact identities

Portable execution would need to distinguish at least:

- lane base / canonical main: `12e3b199591511f46c9e885008ad69237f462fb7`;
- current Gate-2 controller: `2ff37268d032af7287fc1f685e0e76f5b7654d2d`;
- certified synthetic implementation: `88bff2e1be00bf3717a48c00a3529cabce3d16b5`.

The Gate-2 synthetic implementation is not present on canonical main, so an exact certified-candidate
snapshot is required before its tests can honestly be rerun.

## Sandbox environment observed

- OS: Linux x86_64, kernel `6.18.44`;
- Python: `3.13.5`;
- Git: `2.47.3`.

These are environment facts only. They are not Gate-2 real-runtime evidence.

## Snapshot acquisition attempt

Direct Git network access from the portable sandbox was tested with:

`git ls-remote https://github.com/Centaurioun/video-intelligence-pipeline.git HEAD`

and failed with:

`Could not resolve host: github.com`

An earlier direct clone attempt failed at the same DNS boundary.

GitHub connector access remained available for repository-static reads and writes, but the available
connector surface did not expose a complete repository archive/tree materialization operation suitable for
constructing an exact runnable snapshot in the sandbox.

## Ruling

An ad-hoc reconstruction from individually fetched source files would not prove execution of the exact
candidate tree and would weaken provenance. It was therefore not used as a substitute.

Consequently:

- Gate-2 Python tests in the Linux sandbox: `NOT_OBSERVED`;
- `scripts/verify-gate2.sh` in the Linux sandbox: `NOT_OBSERVED`;
- schema/verifier runtime execution in the Linux sandbox: `NOT_OBSERVED`;
- deterministic recovery simulation from the exact certified tree: `NOT_OBSERVED`;
- generated-media/FFmpeg Gate-2 work: not applicable to this lane and not run.

This does not negate the existing certified-candidate evidence (233 tests and verifier PASS); it only means
this lane did not independently reproduce that runtime evidence.

## Static verification completed instead

Using exact GitHub refs, this lane verified:

- canonical main still equals the launch base;
- the Gate-2 controller still equals the reconciled controller SHA;
- the certified-candidate measurement/protocol/decision/fault source was inspected by exact SHA;
- the clean-negative branch and `adoption: false` mechanism rows exist in the certified source;
- fault classes preserve `HARNESSED`, `NOT_YET_HARNESSED`, and `UNREACHABLE` distinctions;
- current config is explicitly `synthetic_only: true`;
- current synthetic bounds are marked `SYNTHETIC_PROTOCOL_TEST`;
- current JSON schemas provide envelope carriers but do not replace semantic real-run checks.

These are repository-static observations, not portable runtime PASS claims.

## Follow-up routing

Exact portable rerun can be retried by a later ChatGPT portable lane if it can materialize the exact
certified snapshot. Mac-specific real-workload evidence remains a separate Codex-local responsibility after
dependencies and owner authorization are satisfied.
