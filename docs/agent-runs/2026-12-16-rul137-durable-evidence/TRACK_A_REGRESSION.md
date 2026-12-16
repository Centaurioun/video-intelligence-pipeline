# RUL-137 Track A — Dependency Regression Evidence

## Candidate and environment identity

- Product candidate: `626c18648c9c066a4aa131735ca743707a378843`
- Product tree: `1d54be47b914ab9af2c0491bb5e3a43cb2d96578`
- Published candidate tip used for the regression lane: `f610ff19fc40feb028e4af141be3bab09352507f`
- Isolated execution lane started clean at the candidate tip. No product source or test files were changed by the lane.
- Interpreter: Python 3.14.9, arm64; isolated virtual environment with system-site packages disabled and user-site packages disabled.
- Package retrieval used the official PyPI index only and compatible wheels only (`--only-binary=:all:`); installation used the downloaded wheel files offline. No source builds occurred.
- Exactly six authorized packages were acquired and installed. `pip` was venv bootstrap tooling and was not acquired from PyPI as part of the six-package set.

## Wheel and installed package identities

| Distribution | Installed version | Wheel filename | SHA-256 |
|---|---:|---|---|
| iniconfig | 2.3.1 | `iniconfig-2.3.1-py3-none-any.whl` | `9121e2c1fdb355232495be3194c8dfe87ccc2d5dee45947b78e68f499790d7a7` |
| numpy | 2.5.5 | `numpy-2.5.5-cp314-cp314-macosx_14_0_arm64.whl` | `229743571f901a082f031f511dc4f926b4b4a714075d98b1ff2af62d836365ac` |
| packaging | 26.4 | `packaging-26.4-py3-none-any.whl` | `81383611a09c1bc0b08b76e0fd5829d7c6824c65b27a6aee339da133f4233ea2` |
| pillow | 12.3.0 | `pillow-12.3.0-cp314-cp314-macosx_11_0_arm64.whl` | `e158cb00350dc278f3b91551101aa7d12415a66ebf2c91d8d5ac14e56ddd3ad0` |
| pluggy | 1.7.0 | `pluggy-1.7.0-py3-none-any.whl` | `7dd7b0d8832ba3cb632c306926ded123429211b83641b35dc5c41ad2d34f9bec` |
| pytest | 8.3.3 | `pytest-8.3.3-py3-none-any.whl` | `a6853c7375b2663155079443d2e45de913a911a11d669df02a50814944db57b2` |

`pip check` returned `No broken requirements found.` The original local receipt contains the full isolated-environment path; it is not repeated here because RUL-138 prohibits publishing sensitive local paths.

## Regression commands and results

Each command used `PYTHONPATH=src:experiments:scripts` and the authorized isolated Python executable. The absolute executable path is redacted in this durable record; it remains in the preserved local execution receipt. Commands were invoked separately with `-m pytest -q -rA` and the exact repository-relative test path below.

| Repository-relative suite | Exit | Collected | Passed | Failed | Skipped |
|---|---:|---:|---:|---:|---:|
| `tests/vip_fvs/unit/test_retrieval_adapter.py` | 0 | 4 | 4 | 0 | 0 |
| `tests/vip_fvs/unit/test_pilot_retrieval.py` | 0 | 7 | 7 | 0 | 0 |
| `tests/vip_fvs/unit/test_source_snapshot_provenance_hardening.py` | 0 | 8 | 8 | 0 | 0 |
| `tests/vip_fvs/unit/test_temporal_handles.py` | 0 | 19 | 19 | 0 | 0 |
| **Total** | **0** | **38** | **38** | **0** | **0** |

The independent reviewer reran all four paths together with `38 passed, 0 failed, 0 skipped`. No test failure evidence was produced. No media, model inference, provider, app, or Bridge activity occurred.

## Classification

This is dependency regression evidence for the exact reviewed candidate. It is not real-media retrieval evidence, model/runtime qualification, engineering integration, product acceptance, or Gate certification.
