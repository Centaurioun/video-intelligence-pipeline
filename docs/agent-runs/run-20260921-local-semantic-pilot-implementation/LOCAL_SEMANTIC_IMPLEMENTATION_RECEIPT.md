# Local Semantic Pilot Implementation Receipt

- Branch: `integration/local-semantic-pilot-v1`
- Head at receipt creation: `9e9bf62e21a16298bb1f64bc26e238a1fa7966e9`
- Base: `48d8889e2bc36f808128250bc67e794ff49b43f3`
- Implementation units: 7/7 complete; historical adapter, persistent embedding/CLI, local model/offline contract, FVS seam, authorization boundary, provenance identity, synthetic acceptance, and report contract integrated.
- Local model inventory: `VERIFIED_PRESENT_MATCHING`; frozen SigLIP weights digest `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`.
- Runtime inventory: `READY`; Python 3.14.7, torch 2.14.0, transformers 5.17.0, MPS built/available.
- FVS tests: 83 passed.
- Persistent-index focused tests: 179 passed, 10 skipped.
- Gate-0 regression: 179 passed.
- Gate-3 synthetic regression: 1 passed.
- Local semantic synthetic/CLI acceptance: 4 passed; focused semantic/authorization/report/model/CLI tests: 61 passed.
- No-egress/model-download/real-media observations: no provider or network inference, no model download, no real-media decode/embed/index, no protected/archive media, and no production export performed.
- Authorization boundary: exact single-file artifact parsing and fail-before-processing checks are implemented; missing/mismatched authorization stops before runtime/model/decode/index work.
- Review disposition: PASS; implementation, bounded identity/boundary remediations, CLI/runtime integration, VFR module-health remediation, and three independent recertification lanes integrated. Recertifiers report no load-bearing blocker for the authorized local/synthetic scope.
- Deferred hardening: OS-level egress denial/cache observation, C2 naming/readback hardening, C3 real-mode CLI scope, and a future separately authorized developer-local real-media pilot remain deferred; no Gate-1/Gate-2 claims are made.
