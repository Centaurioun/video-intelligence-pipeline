# Gate-1 synthetic fixtures

Test-only input and oracles. Nothing here is a runtime result artifact, real
media, a model weight, or provider access. No file in this tree was produced by
running the implementation under test.

## Layout

```text
positive/input/      hand-authored frozen comparison inputs
positive/expected/   hand-authored ten-artifact output oracle
positive/produced/   pinned ten-artifact artifact root (verification fixture)
```

`input/` holds six files: the comparison contract, capability descriptors,
policy decisions, the run manifest controls, the deterministic vector table, and
the judgments. The judgments are physically present in `input/` so that the
runner's firewall is testable: `run_synthetic_fixture` must complete all
embedding and ranking work before it opens that file.

`produced/` is a complete ten-artifact root emitted by `run_synthetic_fixture`.
It exists so that `scripts/verify-gate1.py --m2` verifies a concrete artifact
set rather than only the schema namespace. It is a *verification fixture*, not
an oracle: the hand-authored `expected/` tree remains the independent oracle, and
a test asserts `produced/` is byte-identical to a fresh run so it cannot drift
silently.

## Oracle conventions

Values that are hand-computable (contract fields, descriptor rows, ranking
order, scores, ranks, tie keys, coverage, report values, receipt boundary
fields) are asserted exactly against `expected/`.

Fields whose value is a SHA-256-derived artefact are recorded as `null` in the
oracle and asserted by independent recomputation instead:

- `run_manifest.json`: `run_id`, `contract_digest`, `descriptor_digest`,
  `policy_digest`, `frozen_protocol_digest`
- `embedding_results.jsonl`: `envelope.run_id`
- `failure_ledger.json`: `run_id`

A hand-copied digest literal cannot function as an oracle, because producing it
would require running the very implementation under test. The verifier
recomputes those values from the artifact content, which is a stronger check
than comparing two copies of the same bytes.

## Fixture semantics

The positive fixture is the owner-approved plan Section 4 comparison: a
same-operation `embedding` comparison with `space_id` as the single changed
axis, two queries, two candidates, and one relevant judgment per query. Arm A
scores `0.5`, Arm B scores `1.0`, and the delta is `+0.5`.

That result is **test-fixture evidence only**. It is not a real model result, a
provider result, a Gate-1 winner, an archive-performance measurement, or a
production metric default.
