# Lane E — refinement adapter

Run/lane: `run-20260921-functional-vertical-slice-milestone` / `E`

## Envelope

STATUS=COMPLETE
LANE=E
MODEL=gpt-5.6-luna
REASONING=medium
BASE=c3c7420dd14004451ef6d827369ad72176065972

## Scope and result

Implemented `src/vip_fvs/refinement_adapter.py` and its focused unit tests. The
adapter projects a retrieval hit into the Gate-3 A.1 ingress shape, keeps rank
and score in invocation provenance, requires `binding_eligible=False` at
semantic ingress, rehashes the named source before and after refinement, and
calls Gate-3 with measured integer `source_pts` and `source-pts` precision. It
does not convert seconds through nominal FPS. A digest mismatch, missing path,
non-integer requested endpoint, or source mutation is fail-closed.

The returned `RefinementResult` preserves candidate, measured refinement,
binding status, and both source digests. `refine_candidate` is a thin alias for
the coordinator-facing `refine_retrieval_candidate` entry point.

## Verification

- `PYTHONPATH=src:. uv run --with pytest pytest tests/vip_fvs/unit/test_refinement_adapter.py -q` — **3 passed**.
- `python3 -m py_compile src/vip_fvs/refinement_adapter.py tests/vip_fvs/unit/test_refinement_adapter.py` — **passed**.
- `git diff --check` — **passed**.

Tests use narrow Gate-3 module stubs to isolate the adapter boundary. The
integrated branch must additionally run the pinned Gate-3 ingress/refinement,
VFR, and source-authority regression subsets after Lane D's dependency closure
lands.

## Dependencies / assumptions

- Lane D supplies the accepted `gate3` closure, including
  `container.parse_iso_bmff_timing`, `ingress.validate_candidate`,
  `pts.PtsTable`, `rational.TimeBase`, and `refinement.refine` /
  `is_binding_eligible` with their pinned signatures.
- Retrieval hits expose `source_path`, `source_sha256` (or
  `source_content_digest`), integer `pts`, optional time-base/rank/score, and
  optional provenance fields. Mapping and attribute-style hits are supported.
- `requested_pts` is a source-native integer-tick pair selected by the fixture
  or coordinator; this adapter intentionally does not derive it from semantic
  seconds or nominal frame rate.

CHANGED_PATHS=src/vip_fvs/refinement_adapter.py; tests/vip_fvs/unit/test_refinement_adapter.py; docs/agent-runs/run-20260921-functional-vertical-slice-milestone/lanes/E.md
TESTS=3 focused adapter tests passed; py_compile and diff-check passed
BLOCKERS=none
DEFERRED=integrated Gate-3 regression subset pending Lane D closure

