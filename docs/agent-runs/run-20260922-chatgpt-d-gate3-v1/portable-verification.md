# Portable verification

## Requested scope

Safe intended commands, if an exact current-main snapshot is executable:

- `tests/gate3`;
- `tests/vip_fvs`;
- verifier/QC/receipt tests;
- schema/parser tests;
- generated-media tests that do not touch real/protected media.

## Exact snapshot acquisition result

Canonical main was independently verified through GitHub as:

`12e3b199591511f46c9e885008ad69237f462fb7`.

The GitHub connector can read exact ref-bound text blobs, trees, commits and refs, but it does not expose a repository-checkout/archive materialization primitive.

A sandbox checkout was attempted without broadening network authority:

```text
git ls-remote https://github.com/Centaurioun/video-intelligence-pipeline.git refs/heads/main
fatal: unable to access ... Could not resolve host: github.com
```

The exact GitHub archive could likewise not be materialized into the sandbox. Therefore there is no executable exact repository snapshot in this ChatGPT runtime.

**Lane-D portable test execution state: `NOT_OBSERVED`.**

No prior test result is relabeled as a fresh Lane-D test.

## Available sandbox environment

```text
Python 3.13.5
Linux x86_64 (kernel 6.18.44)
ffmpeg 7.1.5
pytest 9.0.2
```

This also differs from the Gate-3 target-Mac runtime plan (macOS, Python 3.14.7 target compatibility, local FFmpeg/ffprobe 9.0.1 where required).

## Fresh static/exact-ref checks completed

Although runtime tests were unavailable, the lane did perform fresh repository checks against exact refs:

1. `main` ref = `12e3b199591511f46c9e885008ad69237f462fb7`.
2. Gate-3 controller ref = `af60ab8d42c481dbbd2ecb141f3d130ab16accc1`.
3. Planning ref = `c79452810718f114e3b21beed01756c602e41f27`.
4. Lane branch was created from exact current main.
5. Current-main FVS implementation/evidence paths were read directly from exact main.
6. Gate-3 design, execution contract, plans and controller state were read from the controller ref.
7. Historical acceptance reconciliation was read from the exact acceptance-audit SHA.
8. F-1–F-5 affected source blobs were compared at `1eddef9e...` and current main and were byte-identical.
9. Mainline FVS tree contains 45 `tests/vip_fvs/**` files and one small `tests/gate3/test_fvs_synthetic.py`; this is not the historical full Gate-3 certification package.

## Prior repository execution evidence — not fresh Lane-D execution

Canonical-main evidence records prior independent execution, including:

- FVS-focused suite: approximately 263–266 passes depending exact certifier command/surface;
- Gate-0/Gate-3 suite in the integration candidate: 180 passed;
- persistent-index suite: recorded pass/skip sets with unavailable optional model dependencies;
- generated-media LocalPreviewAdapter real-tool lifecycle test: PASS;
- strict adversarial preview/verifier/receipt tests: PASS;
- workspace verifier: only documented legacy/baseline qualifications.

Those results support the current-main milestone because they are durable repository evidence. They do **not** change Lane-D's fresh portable state from `NOT_OBSERVED`.

## Consequence

Lack of fresh portable execution is not a Gate-3 FAIL. It is an evidence-availability limitation for this ChatGPT lane. The crosswalk relies on exact repository evidence and does not assert new runtime behavior.

Any future executor that can materialize `12e3b199591511f46c9e885008ad69237f462fb7` may run the safe portable suites without protected media. Target-Mac certification remains separately classified in `codex-residual.md`.
