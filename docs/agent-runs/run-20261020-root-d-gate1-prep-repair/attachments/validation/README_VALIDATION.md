# Validation reproduction — ROOT D Gate-1 prep-repair packet

**Purpose:** make every validation claim in the register reproducible.
**Base:** canonical `main` `bae340ae6588ee4a873aab6c61c90033cfc5f811`; run branch
`root-d/gate1-representation-benchmark-20261020`.
**Interpreter used:** `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python`
(Python 3.14.7, `jsonschema` 4.26.0, pytest 8.3.3). No network, no model/media access.

These scripts are **read-only evidence tools**: they read the proposal/benchmark files and print PASS/FAIL.
They are not product source, are not imported by the package, and are not a deliverable of the repair.

## Commands (from the repository worktree root)

```bash
PY=/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python
$PY docs/agent-runs/run-20261020-root-d-gate1-prep-repair/attachments/validation/instance_test.py
$PY docs/agent-runs/run-20261020-root-d-gate1-prep-repair/attachments/validation/c14n_check.py
$PY docs/agent-runs/run-20261020-root-d-gate1-prep-repair/attachments/validation/join_check.py
```

Expected output: `positive v3 instance valid: True`, four negative controls voided/True,
`ALL vip-c14n-v1 SELFTESTS PASS`, `join/identity synthetic fixture: PASS`.

`build_b10_v3.py` regenerates `../B10_result-schema.v3.proposal.json` deterministically from
`docs/benchmarks/siglip-three-way/B10_result-schema.json` (run from the worktree root). It is included for
transparency; re-running it overwrites the attachment with identical content.

## Fixtures and inputs

| Script | Inputs | What it proves |
| --- | --- | --- |
| `instance_test.py` | the v3 proposal schema; generated minimal instance | draft 2020-12 meta-validity; positive instance validates; `schema_version` const 3 rejects v2; wrong dimension, missing `sample_id`, bad `hit_id` alias rejected; nullable metric + `unmeasured_fields` accepted |
| `c14n_check.py` | inline fixtures only | insertion-order independence; domain separation; float rejection; non-string-key rejection; 6-decimal string rule; Markdown projection normalization; CSV projection ordering |
| `join_check.py` | inline synthetic B17 sample plan + B06 judgments | `hit_id` alias rule; every judged sample resolves to exactly one B17 row; no conflicting effective grades; zero unjudged retrieved hits; order-normalized identity-table digest; reproducible judgment-set digest; negative alias/float controls rejected |

## Limits

- The scripts validate **proposal mechanics only**. They do not validate any real corpus, model, media, or
  benchmark result, and they do not authorize execution.
- `instance_test.py` fills required fields synthetically; it proves schema mechanics, not data quality.
- The fixture in `join_check.py` is synthetic and inline; it contains no protected identifiers or media.
