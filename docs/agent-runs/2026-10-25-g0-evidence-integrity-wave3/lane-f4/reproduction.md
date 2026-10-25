# F4 — verifier dispatch correctness: reproduction (before / after)

- Lane: `lane/g0-f4-verifier-dispatch` (worktree `.g0-wave3-worktrees/lane-f4`)
- BASE: `5439bfcc0624d3cb0ceba81bd54e923f0fe95075`
- Python: `/Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python` (3.11.9)
- Machine: macOS, no bwrap; CLI invoked directly as `scripts/verify-gate0.py`
  (`scripts/gate0-run.sh` was not used).

## Defect (D8 independent review F4)

`scripts/verify-gate0.py` gated the semantic-artifact branch with

```python
if not (args.schemas or args.foreign_keys or args.artifact_count is not None or args.schema_payloads):
    return 0
```

while the branch body nevertheless contained a `manifest_closure` block. A bare
`--manifest-closure` therefore returned rc 0 and printed nothing: the requested
validation never executed. Separately, `--manifest-closure` reused
`validate_artifact_set` (the same function as `--foreign-keys`), so it had no
independent algorithm, and `--schema-payloads` (JSON Schema only) was the only
remaining layer — the two layers were not documented/tested as distinct.

## Reproduction commands

Candidate root for the pre-fix run was a clone of
`tests/gate0/fixtures/semantic-closure/` (a complete 13-artifact root that
passes the semantic FK closure but has hand-made, non-schema payloads). The
post-fix run uses a fresh **real** deterministic synthetic pipeline run
(`python -m gate0.cli` stages `prepare … report`, report rc 20 = expected
"refuse Gate-0 PASS" synthetic behavior).

### BEFORE (pre-fix; captured at BASE 5439bfcc; log: `repro-before.log`, raw `/tmp/f4-repro-before.log`)

```
$ scripts/verify-gate0.py --manifest-closure
rc=0
[stdout]
[stderr]

$ scripts/verify-gate0.py --manifest-closure --candidate-root <candidate>
rc=0
[stdout]
[stderr]

$ scripts/verify-gate0.py --foreign-keys --candidate-root <candidate>
rc=0
[stdout] foreign_keys=PASS
[stderr]

$ scripts/verify-gate0.py --artifact-count 13
rc=0
[stdout] artifact_count=13
[stderr]

$ scripts/verify-gate0.py --schema-payloads --candidate-root <candidate>
rc=30
[stdout]
  source_manifest.json=FAIL … ranked_candidates.jsonl=PASS … gate_decision.md=PASS
  schema_payloads=FAIL:source_manifest.json
[stderr]
```

The first two lines are the defect: rc 0, no validation, no output.

### AFTER (post-fix; log: `repro-after.log`, raw `/tmp/f4-after.log`)

```
$ scripts/verify-gate0.py --manifest-closure --candidate-root <real-run>
rc=0
[stdout] manifest_closure=PASS

$ scripts/verify-gate0.py --manifest-closure
rc=30
[stderr] T01_INVALID: --candidate-root is required for manifest closure validation

$ scripts/verify-gate0.py --foreign-keys --candidate-root <real-run>
rc=0  [stdout] foreign_keys=PASS

$ scripts/verify-gate0.py --manifest-closure --foreign-keys --candidate-root <real-run>
rc=0  [stdout] foreign_keys=PASS
               manifest_closure=PASS

$ scripts/verify-gate0.py --manifest-closure --artifact-count 13 --candidate-root <real-run>
rc=0  [stdout] artifact_count=13
               manifest_closure=PASS

$ scripts/verify-gate0.py --artifact-count 13
rc=0  [stdout] artifact_count=13

$ scripts/verify-gate0.py --schemas
rc=0  [stdout] schemas=PASS

$ scripts/verify-gate0.py --schema-payloads --candidate-root <real-run>
rc=0  [stdout] 13 × <artifact>=PASS, then schema_payloads=PASS

$ scripts/verify-gate0.py --manifest-closure --synthetic-only
rc=30  [stdout] synthetic_only=PASS
       [stderr] T01_INVALID: --candidate-root is required for manifest closure validation
```

### negative: corrupted manifest dependency digest

```

$ scripts/verify-gate0.py --manifest-closure --candidate-root <corrupt>
rc=30  [stderr] T01_INVALID: unresolved or wrong-digest artifact reference in ranked_candidates.jsonl
$ scripts/verify-gate0.py --foreign-keys --candidate-root <corrupt>
rc=30  [stderr] T01_INVALID: unresolved or wrong-digest artifact reference

```

### boundary: schema-valid semantic-FK corruption

```
$ scripts/verify-gate0.py --schema-payloads --candidate-root <corrupt>
rc=0   [stdout] 13 × PASS, schema_payloads=PASS   (no foreign_keys=/manifest_closure= lines)
$ scripts/verify-gate0.py --foreign-keys --candidate-root <corrupt>
rc=30  [stderr] T01_INVALID: unresolved or wrong-digest artifact reference

### negative: invalid JSON-Schema payload (metrics schema_version tampered)
$ scripts/verify-gate0.py --schema-payloads --candidate-root <corrupt>
rc=30  [stdout] metrics.json=FAIL
                schema_payloads=FAIL:metrics.json
```

## Root cause and fix

1. Guard omission: `manifest_closure` was not part of the branch predicate, so
   the branch `return 0` fired before the (already written) closure block.
   Fix: one `semantic_requested` predicate including `manifest_closure`, used
   both to decide whether to fall through to the semantic branch and to enter
   it. Ordering of the requested validations is unchanged
   (`artifact_count → foreign_keys → manifest_closure → schemas → schema_payloads`),
   so existing stdout contracts (`schema_payloads=PASS` as final line, 13
   per-artifact lines, `foreign_keys=PASS`, `manifest_closure=PASS`) hold.
2. No independent algorithm: the old block called `validate_artifact_set`, i.e.
   `--manifest-closure` was a duplicate of `--foreign-keys`. Added
   `validate_manifest_closure(candidate)` inside `scripts/verify-gate0.py`:
   exactly one envelope per owner (13), unique valid artifact ids, SHA-256
   payload digests, every `producer_attempt_id` resolving to `run_manifest.attempts`,
   every typed `{artifact_id,payload_digest,artifact_type}` reference resolving
   by id+type+digest, no self-reference, and an acyclic dependency graph.
   Producer resolvability and acyclicity are checks the semantic validator does
   not perform, so this layer is additive, not a renamed copy. The verifier never
   imports the validator's private semantic-closure helper.
3. Fail-closed root requirement: `--manifest-closure` without
   `--candidate-root` now raises the existing `ValueError` convention → stderr
   `T01_INVALID: …` and rc 30 (previously silent rc 0).
4. Layer boundary: `--schema-payloads` still calls only
   `validate_schema_payloads` (per-artifact JSON Schema) and never
   `validate_artifact_set`; it prints no `foreign_keys=`/`manifest_closure=`
   lines. No path was weakened or widened.
