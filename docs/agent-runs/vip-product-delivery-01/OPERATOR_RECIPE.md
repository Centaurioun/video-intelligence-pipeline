# Synthetic Product Rehearsal (Draft)

**Scope:** generated fixtures only. This is a source-only developer rehearsal; it does not run an authentic SigLIP2 model, inspect a real video, or establish alpha acceptance.

## What this demonstrates

The existing `vip_fvs` `run` command runs a bounded synthetic slice. The checked-in product acceptance test materializes generated CFR and nonuniform-PTS fixtures, invokes the module entrypoint in a fresh Python process with deterministic fake embeddings, and checks that the source bytes remain unchanged. It expects one JSON summary line with `all_checks_passed: true`, `export_eligible: false`, and artifact paths whose files exist. The coordinator labels this scope `LOCAL_SYNTHETIC_ONLY`.

This is an end-to-end synthetic slice, not the authentic index → persisted generation → fresh-process query acceptance described by the Goal. P03 owns that product path; refresh this recipe after P03 is dispositioned.

## Rehearse the currently verified synthetic entrypoint

Use only the generated fixtures made by `tests/vip_fvs/fixtures/materialize.py` (the acceptance test uses `cfr_4s_shape` or `vfr_nonuniform`). Keep the index and run output in a disposable local temporary directory. Do not substitute a real or protected source.

From the repository root, with the project dependencies already available:

```sh
PYTHONPATH=src:experiments:. python -m vip_fvs.cli run \
  --source <generated-fixture-path> \
  --query "target phrase" \
  --index-root <new-temporary-index-directory> \
  --fake-embedder \
  --scenario cfr_4s_shape \
  --run-dir <new-temporary-run-directory>
```

The flags and entrypoint above are exercised by `tests/vip_fvs/integration/test_cli_acceptance.py`. Supply an already-generated fixture path; the CLI does not generate it. The test harness creates its fixture through `materialize_fixture` and uses the same arguments in a fresh subprocess.

## Expected result and limits

- Success is a single JSON summary line; the acceptance test checks `all_checks_passed` is true, `export_eligible` is false, and every listed artifact exists.
- The synthetic slice records source-native PTS/timebase information in its refinement artifacts. PTS are source coordinates; this does not establish exact edit cuts.
- The test checks the generated input bytes are unchanged. Keep outputs disposable and do not point this rehearsal at an existing index.
- A successful synthetic result says nothing about authentic model loading, real-source usefulness, model/source rights, alpha acceptance, Gate status, export, or production readiness.
- Do not add real-mode authorization, local model paths, source paths, or credentials to this recipe. Real operation requires the separate Owner decision packet and fresh exact authorization.

## Refresh after P03

Replace the provisional `run` example only after checking the delivered parser and tests at the exact P03 head. Document the separate-process persistence/reopen/query flow and its actual output shape only if P03 verifies them. Keep generated fixtures and synthetic identity explicit; do not turn this recipe into a real-run command.
