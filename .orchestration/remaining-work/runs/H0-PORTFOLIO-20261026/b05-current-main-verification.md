# H3-B05 current-main verification receipt

- Run/lane: `H0-PORTFOLIO-20261026 / H3-B05-CURRENT-MAIN-VERIFY`
- Mode: read-only current-main verification; only this receipt was written.
- Checkout: `/Users/yusuf/.codex/worktrees/4b9f/video-intelligence-pipeline`
- Base/current `HEAD`: `e98660b32078ac163b7b74655651bc55ad8315d3`
- Tree: `d13a71821f6bf0fd116635918c0a26457c5b58df`
- Start synchronization: `git fetch --prune origin`; local `main` and `origin/main` both resolve to `e98660b32078ac163b7b74655651bc55ad8315d3`; worktree was clean before receipt creation.

## Frozen contract and current identities

The frozen v1.0.1 core is unchanged and matches the specified identities:

| Artifact | Path | Identity |
|---|---|---|
| Core Markdown | `.orchestration/remaining-work/prompts/H3-B05/v1.0.1/core.md` | SHA-256 `2e7f7cd2562118169875aa11563b1026f96deee5e30f73d871de501f4a890a63` |
| Core JSON | `.orchestration/remaining-work/prompts/H3-B05/v1.0.1/core.json` | SHA-256 `4552c9d5ae1b9bf7e2c8472f1987cce0fd662f1b040b1c91e604f7a77b1ef7d6` |
| Active overlay | `.orchestration/remaining-work/prompts/H3-B05/overlay-successor-002.json` | SHA-256 `ec86d4bb382fbcad2d9318f1a55d35fe5742a14c302a931d2e6d59368cef2dc2` |

The overlay is based on `d6309b247a4336c65484d00c3c5a530aa7c3fe64`, names dependency H3-B04 head `73959e08ce962d9d21d294b29a703afc69e54009`, reports `contract_deltas: []`, and marks `H3-B04-CD-001` reconciled to the versioned core. These are historical launch bindings, not current-main bindings. In particular, H3-B04 candidate `73959e08ce962d9d21d294b29a703afc69e54009` is not an ancestor of current `HEAD` (`git merge-base --is-ancestor` exit 1).

Current source/test Git blob identities (`git rev-parse HEAD:<path>`):

| Path | Current blob | Frozen/Atlas consumed fingerprint | Finding |
|---|---|---|---|
| `src/vip_fvs/coordinator.py` | `1696b31afc58d83269389f025759b2ef7dba7670` | `a4ed02c92cb03aa4e56ab600e34f4f1cb4fc416e` | CONTRACT_DELTA |
| `src/vip_fvs/retrieval_adapter.py` | `0f0268d83da4ff6c06c45ad54d85070071d6e155` | `348bf9979e5c2e0a77e338e7cb5ff84910db2ad6` | CONTRACT_DELTA |
| `src/vip_fvs/semantic_index.py` | `e81fd15ee243b59b02bace14131c9d6b39b66701` | `e81fd15ee243b59b02bace14131c9d6b39b66701` | MATCH |
| `src/vip_fvs/cli.py` | `c1d0581734ba3bb58248739cd8b8a5524079b507` | Atlas `vip_fvs_cli`: `821bcd239baa60d5feae77bf55db2aa8489a07c3` | CONTRACT_DELTA |
| `tests/vip_fvs/integration/test_product_index_query.py` | `2fa63118647fc733e191e3878f7bdc3c326e2376` | no source fingerprint in Atlas | current test evidence below |
| `tests/vip_fvs/integration/test_cli_acceptance.py` | `4ba377858c70f87861e0fc8fe63e8d4e70ed9dcf` | — | included in current run |
| `tests/vip_fvs/unit/test_coordinator.py` | `1d4cf04cdd7e8cbd9eaf2af354e9e82bb785c812` | — | included in current run |

The exact B04 semantic-index interface is present on current main (`SemanticIndexEngine.build_generation_spec`, `index_source`, and read-only `query`) at the matching `semantic_index.py` blob. The B04 candidate receipt records historical BUILD_GREEN tests (`13 passed`) on the candidate; its candidate is not current-main ancestry evidence. The current B05 focused run exercises the mainline seam. Therefore the B04 prerequisite’s needed seam behavior is SATISFIED_ON_MAIN with current behavior evidence, while the old B04 launch identity itself is not adopted as current-main ancestry.

## Predicate disposition

| Predicate | Disposition | Evidence / limitation |
|---|---|---|
| Core identity remains frozen | SATISFIED_ON_MAIN | Markdown and JSON hashes above match the specified frozen v1.0.1 hashes. |
| Coordinator API separates index from query | SATISFIED_ON_MAIN | Current `coordinator.py` exports `index_local_source` and `query_local_index`; focused tests exercise indexing, repeat querying and query without a source argument. |
| CLI exposes `index-local` and `query-local` while retaining prior command paths | SATISFIED_ON_MAIN | Current parser and dispatch implement both; CLI acceptance/product tests pass. |
| Explicit runtime/authorization behavior; query does not need a source path; index does not run editorial/refinement/render/QC | SATISFIED_ON_MAIN | Current coordinator code checks runtime and explicit real authorization/snapshot requirements; product integration tests cover source-path omission and operation separation. This is synthetic-only evidence, not a real-mode execution. |
| Stable B04 `SemanticIndexEngine` seam available on main | SATISFIED_ON_MAIN | `semantic_index.py` current blob exactly matches `e81fd15...`; current tests pass against it. B04 candidate SHA is not an ancestor of main. |
| Frozen consumed coordinator fingerprint | CONTRACT_DELTA | `a4ed02c...` differs from current `1696b31...`; current coordinator contains additive local index/query APIs and later authorization behavior. |
| Frozen consumed retrieval-adapter fingerprint | CONTRACT_DELTA | `348bf997...` differs from current `0f0268d...`; behavior/interface updates postdate the frozen core. |
| Frozen consumed CLI fingerprint | CONTRACT_DELTA | Atlas `821bcd...` differs from current `c1d058...`; current CLI has later command/dispatch surfaces. |
| Overlay reconciliation completeness | MISSING_WITH_BEHAVIORAL_EVIDENCE | Overlay records no deltas despite the current blob mismatches above. Source behavior exists, but no current exact successor contract/receipt reconciles these identities. |
| Current Atlas status is authoritative readiness | UNOBSERVED | Atlas says H3-B05 `READY` and C05 `PLANNED`, but Atlas fingerprints/overlay binding are stale against current main; do not treat READY as fresh reconciliation. |
| B05 current-main accepted completion receipt | MISSING_WITH_BEHAVIORAL_EVIDENCE | Historical convergence receipt says `VERIFIED_ALREADY_PRESENT_EXACT_NOOP` for then-current B05 blobs (`6e5bcb...`, `18ce7f...`, `d96c60...`) with combined B05/C05 regressions pending. Those are not today’s blobs and do not close today’s contract delta. No B05 receipt bound to current main was found. |
| Real media/model/provider execution | NOT_APPLICABLE | Not authorized or needed for this synthetic current-main verification. |

## Current verification

Command:

```text
PYTHONPATH=experiments:src:. /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest -q tests/vip_fvs/unit/test_coordinator.py tests/vip_fvs/integration/test_cli_acceptance.py tests/vip_fvs/integration/test_product_index_query.py
```

Result: `35 passed in 0.94s` against current worktree `HEAD` and the test/source blobs listed above. This is newly run synthetic test evidence. It is distinct from the historical B04 candidate receipt and B05 convergence receipt.

## C05 dependency closure decision

**No: B05 cannot currently supply accepted current-main dependency closure for C05.** Mainline behavior for B05’s product-facing operations is present and tested, but B05’s consumed coordinator/adapter/CLI contracts differ from the frozen Atlas/Core identities, its active overlay incorrectly records no delta, the Atlas state is stale, and there is no current-main B05 receipt reconciling those exact facts. C05 must not inherit closure from the stale `READY` label or historical exact-no-op receipt.

## Smallest next step

Create a governing current-main B05 reconciliation/receipt that preserves the frozen core, records the exact coordinator/adapter/CLI blob deltas and their behavior dispositions, verifies the `HARD_BUILD_DEPENDENCY` seam on main without replaying B04 adoption, and then refreshes the Atlas/overlay dependency binding. Until that exists, keep C05 dependency closure unresolved.

## Boundaries and final synchronization

- No product source/tests, Atlas, progress/controller/WBS/prompt, candidate adoption, commits, pushes, or PRs were changed.
- No B04 candidate adoption or B04 test replay was performed.
- Before receipt creation, `git fetch --prune origin` confirmed `main == origin/main == e98660b32078ac163b7b74655651bc55ad8315d3`. The assigned checkout was detached at this exact base. Receipt creation is the only intended worktree change.
