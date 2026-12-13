# R279-S1 Shared Personal Local Search Session Receipt

**Disposition:** `READY_FOR_R279_SHARED_SESSION_FINAL_ADJUDICATION`

**Authority:** Architect-authorized R279-S1 implementation, bounded observation-accounting remediation, verification, review, and execution-branch publication.

## Candidate and assembly

- Repository: `Centaurioun/video-intelligence-pipeline`
- Execution branch: `codex/vip07-r279-product-completion-20261213`
- Accepted P1 candidate: `7cfd37f8f30200046a1fc8ff2c1030e7a6584d31`
- Controller receipt checkpoint: `816887f1dd899f6a5eae9aaf6844fdc9c80cab6e`
- Signed assembly merge: `69315bcb880681d4e0f2f4a63444658871bf2ef7`
- Frozen S1 plan: `R279_S1_SHARED_SESSION_PLAN.md`, committed at `84f3207d40d6b6e420c994e452fe8afd11b9b485`
- Preserved first S1 candidate: `542642d3d9982cfe1a7f1671391eec064b490846`, tree `d2212395e1da548873c711d9002d78055db6257d`
- Final S1 successor: `024b26f12dae96837d42e00dd494d55178308531`
- Final tree: `fd37c325cb678fdd68e6f59f9c5d73f7e2cdd31b`
- Successor parent: `542642d3d9982cfe1a7f1671391eec064b490846`
- Successor signature: verified as a good Git signature.
- Successor changed paths, exactly:
  - `src/vip_fvs/personal_local_search.py`
  - `src/vip_fvs/personal_local_search_session.py`
  - `tests/vip_fvs/unit/test_personal_local_search_session.py`
- The accepted P1 assembly, first S1 candidate, and review history remain intact; the successor is a normal signed descendant.
- The successor was pushed non-force. A fresh fetch confirmed local HEAD and `origin/codex/vip07-r279-product-completion-20261213` both equal `024b26f12dae96837d42e00dd494d55178308531`.
- Canonical `main` and `origin/main` remain unchanged at `8b726fdb38835b808deddf6a654b22575abb3889` as last observed.

## Frozen session interface and behavior

The shared public surface is the trusted local initializer/opener plus one typed session:

- `initialize_new_authorized_session(...)` creates a new session once from trusted local composition.
- `open_existing_authorized_session(...)` opens existing durable state and never initializes replacement state.
- `PersonalLocalSearchSession.search(query: str, *, top_k: int)` performs an authorized query.
- `PersonalLocalSearchSession.close()` releases process-local use and does not restore authority.

The closed parent authorization pins one generation and revision, source and historical build evidence, P1 query and session implementation identities, runtime/model identity, state-root path/device/inode, resource bounds, expiry, `max_top_k`, and cumulative query/constructor budgets. The session derives a unique existing P1 one-shot query authorization per durable debit and delegates to the accepted P1 prepare/consume/search path. It has no independent ranking engine, result DTO, authorization registry, snapshot verifier, or runtime-construction policy.

Each query and its single permitted constructor budget are durably debited under a serialized filesystem lock before eligible execution. Debits remain consumed after failure or process interruption; there is no automatic refund or retry. The ledger is integrity checked and stored in the existing external Personal Local attempt/state area, outside sealed generation artifacts. Actual execution observations are recorded separately from reservations. Unknown observations remain `null`; observed zeroes remain `0`.

The P1 `PersonalLocalSearchPreparation` owns the query attempt/success counters. The existing P1 hooks update those counters, and the same counters feed successful P1 evidence and S1 failure outcomes. Hook ordering and public P1 DTOs are unchanged. The existing P1 success hook fires after embedding validation **and ranking**; therefore its `query_encoding_successes` value denotes success through that existing retrieval boundary, not an encoder-only return when later ranking fails.

## TDD and regression evidence

The five added failure/restart tests failed against preserved candidate `542642d3` before the remediation. They pass on the successor and cover:

1. Failure before the constructor claim, retaining observed zero counts.
2. Failure after the constructor claim, retaining constructor entry and known zero query counts.
3. Failure after the P1 query-attempt hook, retaining attempt `1` and success `0`.
4. Failure after the P1 query-success hook but before session result publication, retaining attempt `1` and success `1`.
5. Reopen after a failed partially observed query, preserving its outcome and debit without replenishment.

The model-free fixture composes the real shared session implementation with the accepted P1 path for two distinct query texts under one parent authorization. The tests verify unique one-shot child identities, parent budget exhaustion, cross-process prevention of overspending the final debit, no-refund behavior, expiry/scope/implementation checks, and unchanged sealed artifact inventory. Both queries preserve the source digest and native PTS/timebase evidence; the synthetic runtime records two query encodings and zero video-window encodings. The tested fixture reports resource observations as `NOT_OBSERVED` rather than fabricating measurements.

Affected S1/P1 regression selection, using the registered EG2 v2 macOS arm64 CPython 3.13 interpreter and worktree-specific `PYTHONPATH`: **105 passed in 1.63s**. Imported session and P1 modules resolved from this Controller worktree. Runtime bootstrap returned `READY_MODEL_FREE`; model load and inference were `NOT_PERFORMED`.

## Independent review

- First candidate `542642d3`: independent review `NEEDS WORK`, identifying loss of partial actual execution observations when P1 raises before returning its complete evidence DTO.
- Architect-authorized correction: the exact additional writable source path was `src/vip_fvs/personal_local_search.py`, limited to preparation-owned counters updated by the existing hooks; the full remediation scope was the three paths above.
- Successor `024b26f1`: focused independent re-review `APPROVE`; no blocking issues found. The reviewer verified the exact parent/tree/path set, signature, unchanged hook ordering, nullable partial outcomes, zero preservation, 0/1 metric bounds, successes-not-greater-than-attempts, success completeness, and the added failure/restart cases.
- Reviewer interpretation limit: `query_encoding_successes` inherits the accepted P1 hook boundary after ranking, as described above. No hook or ranking behavior was changed to conceal this semantic boundary.

## SQLite descriptor incident

The first full v2 suite run before the accounting correction failed once in `test_concurrent_processes_cannot_overspend_final_parent_budget`. The parent test launched two child processes. One child raised `sqlite3.OperationalError: unable to open database file` while calling `open_existing_authorized_session(...)` during sealed-snapshot verification, before it reached the session debit. The failure was at the already-open SQLite database descriptor boundary:

```text
Traceback (most recent call last):
  File "<string>", line 13, in <module>
    session = open_existing_authorized_session(...)
  ...
  File "experiments/persistent_local_index/video_persistence.py", in _identity_from_persisted
    connection = _open_video_database_snapshot(database_fd)
  File "experiments/persistent_local_index/video_persistence.py", line 1626, in _open_video_database_snapshot
    connection = sqlite3.connect(f"file:/dev/fd/{fd}?mode=ro&immutable=1", uri=True)
sqlite3.OperationalError: unable to open database file
```

The failure arose during concurrent session reopening and immutable snapshot access. Whether concurrency caused the event or exposed a pre-existing `/dev/fd` access limitation is **NOT_ESTABLISHED**. After preserving the failure and boundary, the bounded targeted two-process reopen/debit test passed five consecutive times before the accounting correction and five consecutive times afterward. The isolated case and full affected suites also passed on subsequent runs. No workaround, automatic retry, descriptor weakening, or snapshot-verification change was made.

Disposition: `REPRODUCTION=NOT_REPRODUCED`; `ROOT_CAUSE=NOT_ESTABLISHED`; `REMEDIATION=NOT_REQUIRED_AT_PRESENT`. Reopen only if the failure recurs or material new evidence appears.

## Workspace and secret verification

- `scripts/verify-workspace.sh --mode feature-worktree --expected-head 024b26f12dae96837d42e00dd494d55178308531`: passed; the external reference-pack source/map check was `SKIPPED / NOT_OBSERVED` because those external sources are absent in this isolated worktree.
- Tracked-file high-confidence secret check: no matches.
- Redacted Gitleaks scan of `816887f1dd899f6a5eae9aaf6844fdc9c80cab6e..024b26f12dae96837d42e00dd494d55178308531`: no leaks.
- Development source-authorization enforcement: `DISABLED_BY_OWNER`.
- Canonical main was not modified. No model inference, protected/real-source access, provider activity, production activation, or Gate promotion occurred.

## Next frontier and limits

- P2 MCP adapter remains dependency-blocked until shared-session acceptance; its prepared ownership is `src/vip_fvs/mcp_server.py`, `src/vip_fvs/mcp_tools.py`, and focused MCP unit/integration tests. It must use the common session interface and cannot establish or widen authority.
- P3 desktop discovery adapter remains dependency-blocked until shared-session acceptance. Prepared ownership is `src/vip_fvs/bridge.py`, new isolated Personal Local discovery model/views and tests. Its route insertion into `VIPDesktopApp.swift` is still held until the N2 owner releases that path.
- N2 continues independently and retains its five native presentation paths: `VIPDesktopApp.swift`, `LibraryWorkspaceViews.swift`, `WorkspacePresentation.swift`, `AdaptiveWorkspaceViews.swift`, and `WorkspacePresentationTests.swift`.
- This receipt records model-free synthetic composition and does not establish actual-model delegated qualification, real-content retrieval quality, archive-wide quality, protected-media authority, production readiness, or native playback qualification.

The shared-session candidate is published for final Principal Architect adjudication. P2/P3 product-source implementation remains held until that acceptance.
