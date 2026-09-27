# Task3 CENSUS-20 return-observation review

- Run/lane: `G0R-20260927-T3-CENSUS20-REVIEW-LANE`
- Candidate SHA: `ea004637bb4ba7040d24a96c0ffa29e81b334086`
- Exact base SHA: `d46ce5244808604813f5e7d7d1b2349b4ca59d0d`
- Requested model/reasoning: `gpt-5.6-luna / medium`
- Review scope: `tests/gate0/unit/evidence_dag_fixtures.py` and the writer memo only

## Verdict

PASS for the functional Task3 CENSUS-20 correction. The candidate changes only
the fixture oracle plus its lane memo. The construction still uses the frozen
`CENSUS-20` row (`build_census_transient_state_fixture`, governing callable
`serialize_native_manifest`, one `PRIMARY` subaction), and the observer now
checks the governing callable's explicit returned bytes. It no longer relies on
the result object's internally populated `native_manifest_bytes` field.

## Evidence

- Focused command:
  `PYTHONPATH=.:src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_runtime.py`
  Result: `48 passed in 0.11s`.
- Collection command reported `48 tests collected`, preserving the frozen
  36-singleton plus parameter-family census.
- Normal `CENSUS-20` execution produced
  `TRANSIENT_NAMESPACE_RAWLINK_PATH_STATE_IN_SERIALIZED_BYTES=0`, with
  `success=True` and comparator `True`.
- A disposable monkeypatch making `serialize_native_manifest` return
  `b"../transient"` produced the violation token, with `success=True` and
  comparator `False`. This confirms the observer is bound to the explicit
  governing return bytes.
- Normal and failure observations for `CENSUS-01`, `CENSUS-12`, `CENSUS-19`
  (all four independent mutations), and `CENSUS-21` compare true. All six
  executor-cheat falsifiers returned `False`.
- The candidate is based directly on the supplied base (`git merge-base`
  equals `d46ce5244808604813f5e7d7d1b2349b4ca59d0d`).

## Review note

`git diff --check` reports one trailing blank line at EOF in the writer memo
`docs/agent-runs/run-20260927-g0r/lanes/task3-census20-return-fix.md`. This is a
documentation hygiene nit and does not affect the fixture or test behavior;
remove it before the candidate is used as a clean checkpoint.

## Handoff

- No product or test edits were made by this review lane.
- No open Problem IDs or behavioral blockers identified.
- Candidate paths under review: `tests/gate0/unit/evidence_dag_fixtures.py`
  and `docs/agent-runs/run-20260927-g0r/lanes/task3-census20-return-fix.md`.
