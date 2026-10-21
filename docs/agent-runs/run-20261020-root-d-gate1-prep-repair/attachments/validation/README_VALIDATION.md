# Validation reproduction — ROOT D Gate-1 documentation repair

**Purpose:** make every validation claim of the Gate-1 benchmark documentation candidate reproducible with the exact
commands and expected outputs.

**Candidate identity:** reviewed candidate r7 `b3321a3220831c671041442197e97353f117880a` (benchmark-pack tree
`641ed5b10af61c8cdf0c6316ecc5bd575a3b1b79`), on branch `root-d/gate1-repair-candidate-20261020`; run-ledger HEAD at the
time of this revision is `f58fc5295955344938c5a778a425b0a406d1399d` (tree
`ff64f5ac24df50c485e5093d4a6410cb6cc092ee`). Authorized r2 base: `0b312e8e325fa66614a80f64aa7c0a4cf5aa0824`. The
three-arm contract repair reproduces against ledger-close predecessor `338973ff3fd711c1d137c6003d748fb8a1468dc1`.

**Interpreter used:** `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python` — Python 3.14.7,
`jsonschema` 4.26.0, `pytest` 8.3.3 available but **not** used by these scripts. `PyYAML` is **not** installed and is
not required: the YAML template is checked as text, not parsed. No network, model, media or provider access.

These scripts are **read-only evidence tools**. They are not product source and are not imported by the package.
Run them from the repair-candidate worktree root, which must have the git history containing
`0b312e8e325fa66614a80f64aa7c0a4cf5aa0824` and `338973ff3fd711c1d137c6003d748fb8a1468dc1`
(`build_b10_v3.py`, `instance_test.py` (predecessor B11 schema) and `check_candidate_docs.py` read committed blobs through `git show`).

## Commands (from the repair-candidate worktree root)

```bash
PY=/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python
V=docs/agent-runs/run-20261020-root-d-gate1-prep-repair/attachments/validation
$PY $V/build_b10_v3.py          # audits the committed B10 v3 delta against the r2-base v2 schema
$PY $V/instance_test.py         # B10 v3 schema/instance checks + B11 THREE_ARM_FULL RED/GREEN contract check
$PY $V/c14n_check.py            # vip-c14n-v1 canonicalization self-tests
$PY $V/join_check.py            # identity/join synthetic fixture
$PY $V/check_candidate_docs.py  # static structural verification of the repaired document pack
```

All five exit 0 at the candidate HEAD. Expected outputs (reproduced 2026-10-21 at the HEAD above):

`build_b10_v3.py` (exit 0):

```
PASS B10 v3 delta audit: documented delta present, no undocumented drift, schema meta-valid
```

`instance_test.py` (exit 0; exact predicate lines in this order):

```
positive v3 instance valid: True []
negative wrong dim voided: True
negative missing sample_id voided: True
negative bad hit_id alias voided: True
operational null accepted: True
schema_version=2 rejected: True
missing digest_algorithm rejected: True
undocumented float in identity field rejected: True
B11 RED predecessor rejects documented default THREE_ARM_FULL: True
B11 GREEN current schema accepts frozen THREE_ARM_FULL manifest: True []
B11 estimand_plan enum locations: 2 [['THREE_ARM_FULL', 'REDUCED_TWO_ARM'], ['THREE_ARM_FULL', 'REDUCED_TWO_ARM']] | scope-only and consistent: True
B11 template placeholder agrees with enum: True ['REDUCED_TWO_ARM', 'THREE_ARM_FULL']
B11 negative undocumented scope still rejected: True
B11 TEMPLATE-state manifest accepts placeholder estimand: True
```

The first eight predicates are the existing B10 checks. The six `B11` lines are the **R5-M1 reproduction**:

- The script generates a complete `FROZEN` run manifest from the schema and sets
  `benchmark.estimand_plan = THREE_ARM_FULL` (the documented default of `B13:28-30` / `B12:38`; the third-arm pre-declaration rule is `B16` J11).
- `RED`: the schema at predecessor `338973ff3…` is loaded with `git show` and must **reject** that manifest, because
  its `estimand_plan` enum was `{ITT_FROZEN_DENOM, REDUCED_TWO_ARM}`.
- `GREEN`: the current schema must **accept** the manifest, and both enum occurrences (lines ~370 and ~1344) must be
  exactly `{THREE_ARM_FULL, REDUCED_TWO_ARM}` — comparison scope only; `ITT_FROZEN_DENOM` remains the B07:23 primary
  denominator estimand and is not a plan selector.
- The template placeholder must agree with the enum values, and undocumented scopes must still be rejected.

`c14n_check.py` (exit 0; the sample payload and corpus digest are fixed fixtures):

```
c14n sample payload: {"a":[3,2,1],"b":1,"c":{"x":null,"y":"é"},"d":"0.123456"}
digest(corpus-manifest): fe0f9d72b3a317d626f1e214b00a6fa28e3d18ff87bdf80bfc6c8ff695507cd4
ALL vip-c14n-v1 SELFTESTS PASS
```

`join_check.py` (exit 0; digest prefixes are fixed synthetic fixtures):

```
join/identity synthetic fixture: PASS
  alias_errors=0 unresolved=0 conflicts=0 unjudged=0
  sample_identity_table_digest(order-normalized)= 23ff668ebf70373631b53080 …
  judgment_set_digest= fcbcbf6b1d1e5ecc231a1220 …
  negative alias control rejected: True
  negative float control rejected: True
```

`check_candidate_docs.py` (exit 0; it tolerates a dirty tree and rejects only uncommitted benchmark paths outside the six repairable files):

```
PASS candidate docs: artifacts present, predicate IDs unique/complete, provisional labels present, schema pins v3, cross-references present, B04/B17 unchanged, B16 decision blocked
```

## Scripts and inputs

| Script | Inputs | What it proves |
| --- | --- | --- |
| `build_b10_v3.py` | committed `B10` v3 + `B10` v2 at `0b312e8…` | the committed v3 contains exactly the documented delta (no undocumented drift), `schema_version` const 3, identity/join/reporting additions, nullable metrics + `unmeasured_fields`, digest metadata and provisional annotations; schema meta-valid |
| `instance_test.py` | committed `B10` v3 and `B11` schema + template at predecessor `338973ff3…` and HEAD | draft 2020-12 meta-validity; a generated complete v3 instance validates; negative controls for wrong dimension, missing `sample_id`, bad `hit_id` alias, `schema_version=2`, missing `digest_algorithm`, float in an identity field; nullable metric + `unmeasured_fields` accepted; and the `THREE_ARM_FULL` RED/GREEN `estimand_plan` contract check |
| `c14n_check.py` | inline fixtures only | insertion-order independence; domain separation; float rejection; non-string-key rejection; fixed 6-decimal string rule; Markdown projection normalization; CSV projection ordering |
| `join_check.py` | inline synthetic B17 plan + B06 judgments | `hit_id == query_id + ":" + sample_id`; every judged sample resolves to exactly one B17 row; no conflicting effective grades; zero unjudged retrieved hits; order-normalized `sample_identity_table_digest` under domain `identity:sample-table`; reproducible `judgment_set_digest`; negative controls rejected |
| `check_candidate_docs.py` | the committed document pack + git blobs at `0b312e8…` (r2 base) and `338973ff3…` (predecessor) | artifacts present; duplicate predicate IDs (B16); provisional labels on the 15 pending decisions; `B10` pins schema v3; cross-references resolve; `B04`/`B17` blobs unchanged versus the r2 base and `B07`/`B10`/`B16` blobs unchanged versus the predecessor; `B16` decision is `BLOCKED_DO_NOT_RUN`; the six repair documents keep scope-only `estimand_plan`, canonical `frame_extraction_manifest_digest`, `judgment_join_status` vocabulary, B13 secondary-metric vocabulary and B15 receipt mirror fields |

Note: `check_candidate_docs.py` does **not** diff a commit to assert the exact changed set. That clause is verified
separately by git: `git diff --name-status 338973ff3… f58fc5295…` lists the 14 reviewed candidate paths (six benchmark
documents and two validation scripts modified, five run-ledger files modified, one evidence file added); the exact
commit ranges are recorded in `R6_REVIEW_EVIDENCE.md` §2, and the script-coverage clarification is recorded in
`REPAIR_RECEIPT.md` §7.

## Limits

- These checks are **synthetic document/schema validation only**. They do not validate any real corpus, relevance
  judgment, model, media or benchmark result, do not exercise any three-arm execution, do not select or predict a
  winner, and do not authorize execution. `B16` remains `BLOCKED_DO_NOT_RUN`.
- The 15 Owner-provisional design decisions remain `PROVISIONAL_DESIGN`/`OWNER_DECISION_PENDING`; no threshold, band,
  sample size or estimand default is fixed by these scripts.
- `instance_test.py` fills required fields synthetically; it proves schema mechanics, not data quality.
- `build_b10_v3.py` is a **delta auditor**, not a generator: it never overwrites the committed schema. Its earlier
  generator form drifted and was replaced during the r2→r3 review correction.
- Fixtures are inline synthetic values and contain no protected identifiers or media.
- This revision changes only this file; the benchmark-pack tree remains `641ed5b10af61c8cdf0c6316ecc5bd575a3b1b79`.
