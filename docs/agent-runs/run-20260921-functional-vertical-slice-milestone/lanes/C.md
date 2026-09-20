# Lane C — retrieval adapter

STATUS: COMPLETE
LANE: C
RUN: run-20260921-functional-vertical-slice-milestone
BASE: c3c7420dd14004451ef6d827369ad72176065972
MODEL: gpt-5.6-luna
REASONING: medium
EFFECTIVE_SETTINGS: VERIFIED from task contract; no runtime override available in this lane

Implemented `src/vip_fvs/retrieval_adapter.py` and its focused unit tests. The
adapter uses the pinned persistent-index interfaces (`index_inputs` and
`query_generation`), builds a deterministic synthetic semantic-space identity,
and exposes deterministic 768-D normalized fake text/image embedders. It keeps
raw `SearchHit` fields intact and returns generation/space/invocation provenance
plus an explicit `fake_embedder_used` status. Real mode requires caller-owned
embedding seams and never silently loads a model.

The adapter accepts either a mapping or Task-1 `SourceBinding`-like object with
`source_path`; the Task-1 digest/policy fields remain upstream provenance and
are not rewritten here. The persistent-index package is intentionally not
copied into this lane because Lane B owns that exclusive dependency closure.

TESTS: `python3 -m py_compile src/vip_fvs/retrieval_adapter.py tests/vip_fvs/unit/test_retrieval_adapter.py`; `git diff --check` PASS. Focused pytest is deferred until Lane B's pinned package closure and Lane H's `vip_fvs` package initializer are integrated.
BLOCKERS: none
DEFERRED: focused pytest pending dependency closure integration
