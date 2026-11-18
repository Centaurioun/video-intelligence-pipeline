# Synthetic Product Rehearsal

**Scope:** generated fixtures only. Neither path below runs the authentic CLI model runtime or establishes authentic alpha acceptance.

## A. Existing synthetic `run` rehearsal

The `vip_fvs` `run` command executes a bounded local/synthetic slice using deterministic fake embeddings. The acceptance test materializes generated CFR and nonuniform-PTS fixtures, starts a fresh Python process with the module entrypoint, and checks one JSON summary line: `all_checks_passed: true`, `export_eligible: false`, and existing artifact paths. The coordinator marks the result `LOCAL_SYNTHETIC_ONLY`; the test also checks that fixture source bytes are unchanged.

The command shape below is exercised by `tests/vip_fvs/integration/test_cli_acceptance.py`. `<generated-fixture-path>` must come from the test fixture materializer (`tests/vip_fvs/fixtures/materialize.py`); `run` does not generate it. Use new disposable local index and run directories.

```sh
PYTHONPATH=src:experiments:. python -m vip_fvs.cli run \
  --source <generated-fixture-path> \
  --query "target phrase" \
  --index-root <new-temporary-index-directory> \
  --fake-embedder \
  --scenario cfr_4s_shape \
  --run-dir <new-temporary-run-directory>
```

This exercises the existing synthetic slice. It does not verify that a persisted SigLIP2-shaped index can be reopened and queried in a separate process.

## B. Generated-media persisted index and fresh-process query test

The separate P03 acceptance test is:

```sh
PYTHONPATH=src:experiments .venv/bin/python -m pytest -q \
  tests/vip_fvs/integration/test_product_index_query.py::test_product_query_reopens_persisted_index_in_fresh_process
```

Run from the repository root with the existing `.venv`. This is a pytest test, **not a product CLI command**. It creates a short generated video with FFmpeg, passes it through the product coordinator and `PersistentLocalSemanticIndexEngine`, then deletes the generated source before querying the persisted generation in a fresh Python process. If `ffmpeg` is unavailable, the test skips with `ffmpeg unavailable for generated synthetic video`.

The test selects the `vip-v2-siglip2-base-224` profile with text contract `vip-v2-siglip2-base-224:text-synthetic:v1`. Its injected test session is explicitly `authentic=False`, and the checked runtime is `fake=True`; embedding vectors are deterministic fixtures. The fresh process reconstructs that same fake session/runtime to query. The assertions bind the returned generation and semantic-space IDs to the indexed result and check the hit's source digest, integer PTS, and positive timebase numerator/denominator. Source removal means this query cannot decode or re-index its source. The test does **not** execute the authentic CLI runtime, load model weights, or establish real-model behavior.

The test's persistent-generation byte comparison excludes transient `index.sqlite-shm` and `index.sqlite-wal` files; their byte identity is not asserted. Other captured files are compared before and after the query.

## Interpretation

- Both paths are synthetic evidence. Path A is an existing local/synthetic slice; Path B is a generated-media, fake-session persistence/reopen/query integration test.
- Neither is authentic one-video/model validation, evidence of real-source usefulness, rights approval, alpha acceptance, Gate status, export eligibility, or production readiness.
- Keep generated inputs, indexes, and outputs disposable. Do not substitute a real/protected source or existing real index.
- The future authentic operation requires the separate Owner decision packet and a new exact authorization. Do not place real paths, model paths, credentials, or private digests in this recipe.
