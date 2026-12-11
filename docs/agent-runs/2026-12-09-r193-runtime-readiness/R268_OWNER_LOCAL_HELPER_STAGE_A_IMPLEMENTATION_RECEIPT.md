# R268 Owner Local Helper Stage A Implementation Receipt

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`
**Campaign:** `VIP07-R268-OWNER-LOCAL-HELPER-STAGE-A`
**Disposition:** `STAGE_A_IMPLEMENTATION_ACCEPTED / REAL_DEPLOYMENT_HELD`
**Scope:** model-free implementation and synthetic tests only

## Candidate and design provenance

The signed approved design and plan are retained at:

- R267 approved design: `docs/superpowers/specs/2026-12-11-vip-r267-owner-local-helper-deployment-design.md`.
- Signed implementation plan: `docs/superpowers/plans/2026-12-11-vip-r268-owner-local-helper-deployment-implementation.md`, commit `e53674be0356dc7c84081fbf86aa1fba2f094a86`, tree `e9d02b5df7c623e2887dadc3cbb5edd2ecdf6cdf`, plan blob `065a3eb100384497050093c5e9e73b867028ab85`.

Accepted substantive candidate:

- Commit: `ed0fe148e692c6f814413f2ba041f72f61667262`
- Tree: `138e9eda2b0cd6945aaf27a771b9f07c617e508a`
- Parent: `f67eba23601a77023b808a801c6257cb48b6edaf`
- Candidate was signed; the Principal Architect independently verified its GitHub signature, repository scope and changed paths.
- The current execution branch was directly observed at this candidate before receipt authoring. The remote execution ref was also directly observed at this SHA; canonical `main` was `8b726fdb38835b808deddf6a654b22575abb3889`.

The cumulative candidate paths are:

1. `src/vip_fvs/pilot_trust_config.py`
2. `src/vip_fvs/local_v2_authority.py`
3. `src/vip_fvs/source_authority/macos_identity.py`
4. `src/vip_fvs/source_authority/macos_runtime.py`
5. `src/vip_fvs/source_authority/macos.py`
6. `tests/vip_fvs/unit/test_pilot_trust_config.py`
7. `tests/vip_fvs/unit/test_local_v2_authority.py`
8. `tests/vip_fvs/unit/test_source_authority_macos_adapter.py`

The R268-A02 successor added only paths 3, 4, 7 and 8. The receipt-only successor does not alter implementation or tests.

## Implementation and review disposition

R268-A01/A02 implemented model-free trust configuration and native helper identity/requirement parsing. The native requirement preserves the Apple Developer ID chain constraints and adds the Apple Development leaf common-name constraint described in Apple TN3127. The Security.framework adapter requests both signing-information and designated-requirement data, validates returned Core Foundation types and rejects malformed, incomplete or contradictory evidence, including nonempty entitlements. Synthetic tests exercise the production adapter interpretation path.

The Principal Architect independently reviewed the immutable candidate and accepted A01/A02 and P01/P02/V01–V04 at the Stage A model-free implementation level. This is technical review, not third-party governance. Yusuf remains the sole human operational signer; the Lead Controller performed execution and preparation.

| Predicate | Disposition |
|---|---|
| P01 — Apple Development identity requirement | Accepted at Stage A: requirement includes the expected Apple Developer leaf identity while preserving chain, fingerprint, team and bundle constraints. |
| P02 — Security.framework signing metadata | Accepted at Stage A: requests and validates signing and requirement metadata and fails closed on invalid adapter results. |
| V01 — Positive synthetic authority path | Accepted: a synthetic ordinary snapshot traverses the pinned v3 loader and captures the helper runtime identity and runner. |
| V02 — Substitution refusal | Accepted: issuer, key, fingerprint, validity and helper path/bundle/team substitutions are refused before helper-verifier construction. |
| V03 — Operational identity seam | Accepted: operational Apple Development mode ignores caller-injected identity/path checkers; historical TEST_ONLY seams remain. This does not establish an OS-enforced Python process boundary. |
| V04 — Native adapter refusal | Accepted: synthetic refusal cases exercise the native adapter interpretation path. This is not a complete malformed-CoreFoundation universe or a real signed-executable test. |

No further Stage A implementation remediation is authorized or needed. The accepted work establishes model-free implementation behavior only.

## Environment and test evidence

Controller-run tests used the already provisioned offline Python 3.13 environment:

```text
VIP_TEST_PYTHON=/Users/yusuf/VIP-Workspace/runtime/environments/vip07-r215-test-py313/bin/python
VIP_TEST_PYTHONPATH=$PWD/src:$PWD/experiments:$PWD/experiments/persistent_local_index/tests:$PWD/tests/vip_fvs/unit:/Users/yusuf/VIP-Workspace/runtime/environments/vip07-r215-test-py313/lib/python3.13/site-packages
```

Common command form:

```sh
PYTHONPATH="$VIP_TEST_PYTHONPATH" uv run --offline --no-project --python "$VIP_TEST_PYTHON" --with-requirements requirements/gate0.lock python -m pytest -q -ra <paths>
```

The offline `uv run` reported that the repository has no uv project; `--no-project` was explicit. No package download or dependency mutation was performed.

| Selection | Result | Exit |
|---|---:|---:|
| Focused trust/config, authority and native adapter: `test_pilot_trust_config.py`, `test_local_v2_authority.py`, `test_source_authority_macos_adapter.py` | 107 passed, 0 skipped | 0 |
| Frozen R264 W5 selection (13 files: `tests/vip_fvs/unit/test_local_v2_authority.py`, `test_source_authority_contracts.py`, `test_local_v2_session.py`, `test_eg2_candidate_identity.py`, `test_representation_admission.py`, `test_trusted_discovery_context.py`, `test_video_serving.py`; `tests/vip_fvs/integration/test_local_v2_product_serving.py`, `test_product_index_query.py`, `test_mcp_server.py`; `tests/vip_fvs/unit/test_bridge.py`; `experiments/persistent_local_index/tests/test_video_persistence.py`, `test_ordinary_v2_admission.py`) | 327 passed, 0 skipped | 0 |
| R264 affected selection (14 files: `tests/vip_fvs/unit/test_source_authority_contracts.py`, `test_ordinary_v2_build_authority.py`, `test_eg2_candidate_identity.py`, `test_eg2_model_loader_ordinary_v2_build.py`, `test_ordinary_v2_build.py`, `test_ordinary_v2_output_evidence.py`, `test_local_v2_authority.py`, `test_local_v2_session.py`, `test_eg2_qualification.py`, `test_pilot_execution.py`, `test_pilot_output_evidence.py`; `experiments/persistent_local_index/tests/test_video_persistence.py`, `test_ordinary_v2_admission.py`; `tests/vip_fvs/integration/test_local_v2_product_serving.py`) | 342 passed, 0 skipped | 0 |
| Supplemental transports (4 files: `tests/vip_fvs/integration/test_video_serving.py`, `test_bridge_discovery.py`, `test_video_reference_bridge.py`, `test_cli_acceptance.py`) | 36 passed, 0 skipped | 0 |
| Pilot selection (`test_pilot_authority.py`, `test_pilot_authorization.py`, `test_pilot_operational_status.py`, `test_pilot_runtime.py`) | 86 passed, 2 failed | 1 |
| Same pilot selection with the two baseline-failing nodes deselected | 86 passed, 2 deselected | 0 |

These selections overlap and their counts must not be added together.

The two full pilot-selection failures were:

```text
tests/vip_fvs/unit/test_pilot_authority.py::test_signed_operational_release_requires_exact_digest_scope_and_active_status
tests/vip_fvs/unit/test_pilot_authority.py::test_verified_test_release_consumes_only_its_durable_attempt_reservation
```

Both failed with `PilotAuthorityError: operational release is not currently valid` during `_validate_operational_release_payload`, because the synthetic fixture's validity ended on 2026-12-10 and verification uses the current wall clock. This is not reported as a passing full suite.

The exact same four-path pilot command was reproduced on archived baseline `e53674be0356dc7c84081fbf86aa1fba2f094a86` (tree `e9d02b5df7c623e2887dadc3cbb5edd2ecdf6cdf`): 86 passed and the same two nodes failed with the same error, exit 1. The baseline archive was kept intact. The filtered 86-pass result is supplementary and does not replace the full failure evidence.

The existing Swift package baseline had 7 passing tests under the selected Xcode/Swift 6.3.3 toolchain. It was not rerun for this Python-only A02 change. Native helper certificate qualification and deployment were not exercised.

`git diff --check` and Python `compileall` passed. The workspace verifier was run against the candidate with `scripts/verify-workspace.sh --feature-worktree --expected-head ed0fe148e692c6f814413f2ba041f72f61667262`; it passed with secret scan clean. One external reference-pack source/map integrity check was skipped and remains `NOT_OBSERVED`. `DEVELOPMENT_SOURCE_AUTH_ENFORCEMENT=DISABLED_BY_OWNER` as configured by the existing Owner decision. Ruff was unavailable (`No module named ruff`) and was not installed.

The test results above are Controller-run evidence. The Principal Architect separately reviewed repository identities, candidate signature, path scope and implementation; the Architect did not run these local tests.

## Stage A limits and remaining holds

Stage A does not prove an eligible real certificate is present, a genuinely signed helper runs, Security.framework behavior on the deployed artifact, hardened-runtime/entitlement/flag compliance, protected deployment, Secure Enclave key enrollment, user-presence behavior, current operational trust, source-rights authorization, BUILD execution, output attestation, SERVE admission or retrieval quality.

Certificate-validation network behavior and offline revocation limitations remain to be established in a future separately authorized stage. A current-validity result must not be interpreted as proof of network isolation or complete revocation knowledge.

No actual enrollment, key generation, operational signing, trust activation, source-media access, model loading/inference, ordinary index creation, admission, serving, external transfer, canonical-main integration or Gate promotion occurred or is authorized by this receipt. No private key, password, token or confidential source evidence was requested or recorded.

Future Owner actions are conditional on a separately authorized next stage: personally establish the eligible helper deployment, enroll/select and verify the protected signing key and trust configuration, personally authorize distinct source-rights and BUILD proofs, independently inspect a future BUILD output before signing its output attestation, and separately authorize SERVE. This receipt grants none of those actions.

## Receipt publication record

This receipt is the sole R268-A03 authorized writable path. Its signed successor commit, tree, parent, receipt blob SHA-1, receipt file SHA-256, direct remote-ref observation, signature verification and post-publication workspace-verifier disposition are recorded in the commit metadata and final Controller report to the Principal Architect.
