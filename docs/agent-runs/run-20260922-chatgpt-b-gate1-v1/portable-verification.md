# Gate-1 Portable Verification

## Target and result

- requested base: `main@12e3b199591511f46c9e885008ad69237f462fb7`
- environment label: `CHATGPT_LINUX_SANDBOX`
- observed environment: Linux x86_64, Python 3.13.5
- result: `PORTABLE_EXECUTION=NOT_OBSERVED`

## Snapshot acquisition

Exact-ref repository content was readable through the authorized GitHub connector, but a full runnable exact snapshot could not be materialized into the Linux execution sandbox.

Observed attempts:
- direct GitHub archive acquisition: container transport rejected;
- direct `git clone`: transport error;
- codeload materialization: unavailable.

These are environment/materialization limitations, not Gate-1 test failures. Per the launch manifest, runtime coverage remains `NOT_OBSERVED`, not PASS.

## Static verification completed

Under `REPO_STATIC_REVIEW`:

1. current canonical main was independently observed at exactly `12e3b199591511f46c9e885008ad69237f462fb7`;
2. planning design/plan/manifest were read from exact `c79452810718f114e3b21beed01756c602e41f27`;
3. Gate-1 controller state and readiness receipt were read at `fdb39ea358cbf8690321df2790696669818d91d6`;
4. certified Gate-1 schemas/evaluator/validator were read at `2db80cdc666ef28e00e078db53d107b00a2bd41c`;
5. controller/main comparison showed Gate-1 implementation is divergent and not current-main content;
6. current mainline FVS handoff and terminal v4 evidence lineage were cross-checked;
7. no model/provider call, model download, real benchmark, protected-media execution, or production/export occurred.

## Prior certification evidence — not rerun here

The Gate-local readiness receipt records at the frozen candidate:
- 247 Gate-1 tests passed;
- 80 integration tests passed;
- `scripts/verify-gate1.py --schemas --synthetic-only --m2` returned `GATE1_VERIFY_OK`;
- compile/artifact/security checks passed.

Those are prior Gate-local/Mac repository evidence, not ChatGPT Linux measurements from this run.

## Topology consequence

Current canonical `main` does not contain the divergent Gate-1 synthetic implementation paths. Thus even successful `BASE_MAIN` materialization would not itself be a runnable snapshot of the certified Gate-1 candidate.

A future portable rerun must explicitly target either:
- frozen certified candidate `2db80cdc666ef28e00e078db53d107b00a2bd41c` as a read-only verification target; or
- a separately reviewed integration bringing accepted Gate-1 assets onto a current base.

This lane performs neither.

## Future exact-candidate commands — NOT EXECUTED HERE

```bash
PYTHONPATH=src python -m pytest tests/gate1 -q
python scripts/verify-gate1.py --schemas --synthetic-only --m2
python -m compileall -q src/gate1 tests/gate1 scripts/verify-gate1.py
```

No portable PASS is claimed.
