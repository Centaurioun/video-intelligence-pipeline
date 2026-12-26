# Source closure review 0001

**Reviewer:** independent read-only reviewer `q06_source_review`  
**Disposition:** bounded source inspection; no source mutation or test execution.  
**Scope:** frozen cumulative candidate `d2f6325fd2c5f3ee973df50303998fc4d138fe7b` (tree `6b1aaabc3eb4c879f50817f356859f95aec7e15b`) against pinned RC03 `24a2211ccfd5e75fc782b35914f704fd3ca90d47` (tree `3f1c7ba818cb37867ff4d153a2f0643fa822a26c`).

## Findings

The RC03 publication module's direct imports include:

- `persistent_local_index.storage`: d2 has a different blob (`37935b295bc17c167ff1e6fd78936c491c06b80a`) from RC03 (`3129b9372065abbd08ec46d702d12d8d2c0dd78a`).
- `gate0.canonical_json`: same blob in both candidates (`8a640ff0e34093c12880a59b713d89cab4b24fd7`).
- `persistent_local_index.video_persistence`: absent from d2 (RC03 blob `24284c679c202aea7b9219bd197e4ea2a169362c`).
- `personal_library_generation`: present at the expected blob `a1774f86c6cbc85b7ec21f0857168953ba7583fe`.
- `personal_library_indexing`: absent from d2 (RC03 blob `c98ed87891ef02152858b3d33b83ee86f612d376`).
- `personal_library_inventory`: d2 has the corrected blob `732570d58324eb5780a662cc0b15f4b0fca5da66`, while RC03 has `c089edb19ecfac76fee9d1351b2fcd38340fa29f`.
- `personal_library_registry`: present at `21f5bae94ffae50d86feb301cfdae0154309246c`.

Publication's function-local imports of `personal_production` (RC03 blob `d754f74eb57fcd151bc553b8b7cecad9835aa6b0`) and `personal_model_client` (blob `592ae6c5bf82ea49821b223445ae6ee390301b45`) are absent from d2. Publication imports indexing at module load; indexing in turn requires absent `personal_model_ipc` (`02fefbefa94f6621297a83684aba7a2cfcacfdfc`), `eg2_runtime` (`0bb2d73752bf819fba8240cd80b41c11723b2d8f`), `personal_library_jobs` (`de4c26350163ce9ee330ff3547a868d22ca42fe6`), video persistence and the model client.

The focused publication test `tests/vip_fvs/unit/test_personal_library_publication_rcs.py` (blob `55385479eea709fee881013642bbf199a1e58d82`) is absent from d2, as are the indexing, jobs and management focused tests. The bounded publication test cannot exercise the unchanged publication module from d2 without resolving the indexing/model/runtime import closure. This is a demonstrated source-closure gap, not a reproduced behavior failure.

Explicit-digest `reopen` consumers are publication itself (line 250) and `tests/vip_fvs/unit/test_personal_library_indexing.py` (blob `25e0e9cba3c35b7a8a5b7e34229b1d786ead980a`, line 263). Default/current `reopen` calls are in `personal_delivery.py` (blob `cb7a461b6dc1e9ef72c5af81625866bd23b85f81`, line 207), `tests/vip_fvs/integration/personal_library_fixture.py` (blob `e13e6428b6e262f7382e3c1d1b23011a4ace3f9e`, line 214), and the indexing test at lines 257, 269, 281, 286, 301, 323 and 350.

These observations do not authorize implementation, establish runtime behavior, or prove current-source agreement. The reviewer inspected Git objects only and ran no tests.
