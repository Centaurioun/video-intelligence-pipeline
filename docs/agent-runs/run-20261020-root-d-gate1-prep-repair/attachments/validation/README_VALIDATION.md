# Validation reproduction — ROOT D Gate-1 repair candidate

**Purpose:** make every validation claim reproducible.
**Base:** authorized r2 candidate `0b312e8e325fa66614a80f64aa7c0a4cf5aa0824`; repair candidate branch
`root-d/gate1-repair-candidate-20261020`.
**Interpreter used:** `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python`
(Python 3.14.7, `jsonschema` 4.26.0, pytest 8.3.3). No network, no model/media access.

These scripts are **read-only evidence tools**. They are not product source and are not imported by the package.

## Commands (from the repair-candidate worktree root)

```bash
PY=/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python
V=docs/agent-runs/run-20261020-root-d-gate1-prep-repair/attachments/validation
$PY $V/build_b10_v3.py          # audits the committed v3 delta against the r2-base v2 schema
$PY $V/instance_test.py         # schema meta-validity + positive instance + negative controls
$PY $V/c14n_check.py            # vip-c14n-v1 canonicalization self-tests
$PY $V/join_check.py            # identity/join synthetic fixture
```

Expected outputs:

- `PASS B10 v3 delta audit: documented delta present, no undocumented drift, schema meta-valid`
- `positive v3 instance valid: True []` plus `True` for the wrong-dimension, missing-`sample_id`, bad-`hit_id`,
  `schema_version=2`, missing-`digest_algorithm` and float-in-identity controls; `operational null accepted: True`
- `ALL vip-c14n-v1 SELFTESTS PASS`
- `join/identity synthetic fixture: PASS` with zero alias/unresolved/conflict/unjudged counts

## Scripts and inputs

| Script | Inputs | What it proves |
| --- | --- | --- |
| `build_b10_v3.py` | committed `B10` v3 + `B10` v2 from git commit `0b312e8…` | the committed v3 contains exactly the documented delta (no undocumented drift), `schema_version` const 3, identity/join/reporting additions, nullable metrics + `unmeasured_fields`, digest metadata and provisional annotations; schema meta-valid |
| `instance_test.py` | committed `B10` v3 | draft 2020-12 meta-validity; a generated complete v3 instance validates; negative controls for wrong dimension, missing `sample_id`, bad `hit_id` alias, `schema_version=2`, missing `digest_algorithm`, float in an identity field; nullable metric + `unmeasured_fields` accepted |
| `c14n_check.py` | inline fixtures only | insertion-order independence; domain separation; float rejection; non-string-key rejection; fixed 6-decimal string rule; Markdown projection normalization; CSV projection ordering |
| `join_check.py` | inline synthetic B17 plan + B06 judgments | `hit_id == query_id + ":" + sample_id`; every judged sample resolves to exactly one B17 row; no conflicting effective grades; zero unjudged retrieved hits; order-normalized `sample_identity_table_digest` under domain `identity:sample-table`; reproducible `judgment_set_digest`; negative controls rejected |

## Limits

- These scripts validate **document/proposal mechanics only**. They do not validate any real corpus, model, media,
  or benchmark result and they do not authorize execution.
- `instance_test.py` fills required fields synthetically; it proves schema mechanics, not data quality.
- `build_b10_v3.py` is a **delta auditor**, not a generator: it never overwrites the committed schema. Its earlier
  generator form drifted and was replaced during the r2→r3 review correction.
- Fixtures are inline synthetic values and contain no protected identifiers or media.
