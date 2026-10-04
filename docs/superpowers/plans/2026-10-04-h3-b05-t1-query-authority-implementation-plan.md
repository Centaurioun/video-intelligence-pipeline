# H3-B05 T1 Query Authority Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Each future milestone is separately authorized; this plan does not grant implementation authority.

**Goal:** Define the minimum controller-mediated authority flow that can authorize real `QUERY_LOCAL` only under the owner-approved T1 threat boundary.

**Architecture:** A trusted controller selects the current authority record, policy/scope snapshot, revocation view, and exact candidate identity, then invokes a private query runtime seam over a controller-authenticated OS process channel. The query caller supplies query/index request data only; it cannot supply or select the authority context. Direct real-mode CLI query remains fail-closed. If the trusted controller cannot establish current state or channel identity, it returns `QUERY_AUTHORIZATION_POLICY_SCOPE_PROVENANCE_UNAVAILABLE` before runtime construction or query dispatch.

**Tech Stack:** Existing Python `vip_fvs` package and pytest suite; standard-library hashing, immutable dataclasses/value objects, and an OS-protected inherited file descriptor or equivalent supervisor-provided process capability. No signing/key dependency is assumed under T1.

**Spec:** [T1 trust-root refinement](../../.orchestration/remaining-work/runs/H3-B05/reconciliations/query-authority-source-design-v1.1/trust-root-refinement.md); governing contract: `.orchestration/remaining-work/prompts/H3-B05/v1.0.2/core.md` (`h3-b05-core-v1.0.2`).

## Global Constraints

- Supported threat boundary is T1 only; the ordinary query caller cannot select the live controller snapshot, authority reference, candidate identity, or impersonate the trusted invocation/channel.
- T2 rollback/replay of a prior internally valid repository/controller snapshot is unsupported. Git object identity, signatures without an independent latest selector, and immutable `revoked=false` fields do not establish currentness.
- Preserve the v1.0.2 requirements: exact authority-source identity; policy/scope provenance; `QUERY_LOCAL`; query digest; exact index root/generation; semantic space/model; run/output boundary; source revision membership where exposed; validity/local-only/revocation; pre-runtime checks; runtime-derived semantic-space comparison; refusal across all six replay/substitution dimensions.
- Direct user real-mode `query-local` must return `QUERY_AUTHORIZATION_POLICY_SCOPE_PROVENANCE_UNAVAILABLE` before runtime construction and engine query. A diagnostic/synthetic CLI mode must be visibly separate and must not produce or consume real authority.
- The trusted controller reloads current owner/controller selection and revocation state after restart from controller-owned durable state outside caller-controlled query inputs and the candidate checkout. If the actual protected state source or OS invocation boundary cannot be demonstrated, leave real query-local fail-closed.
- The trusted controller executes only a controller-owned, caller-inaccessible, read-only materialization of the exact selected candidate commit/tree. Before import or execution, it verifies that the complete materialization matches that Git tree and contains no modified, untracked, ignored, injected, or alternate-import files; the process uses the protected interpreter, fixed working directory and sanitized environment/import path. The checkout remains protected through query completion to prevent check-to-execution mutation. If the host cannot maintain this boundary, fail closed.
- The supervisor also launches the controller/query child inside a controller-owned immutable runtime image. Its identity/digest covers the controller launcher, interpreter executable, standard library, installed packages, native extensions, loader/import configuration, and all code/dependency bytes the query child can import; the image is caller-inaccessible and read-only until exit. The host OS kernel/platform beneath this boundary is part of the explicit T1 trusted-host assumption. The candidate tree alone never stands in for runtime-image identity. If the supervisor cannot verify and protect both identities, fail closed.
- The semantic model/checkpoint and associated tokenizer/configuration bytes used for query embedding are selected from a trusted controller-owned immutable local model artifact and bound by artifact identity/digest to the authorized model revision. They cannot be loaded from a caller-selected cache/path or modified caller file. No model retrieval or download is authorized by this plan; if the already available local artifact cannot be identified and protected, fail closed.
- No product implementation, tests, Frozen Core successor, Atlas, registry, query runtime, or CLI changes occur under the current plan approval. Each future milestone A–E below requires separate explicit owner authorization.
- No T2 trust anchor, signing key, secret, signature protocol, external service, provider call, model download, archive/media execution, or canonical-main integration is introduced by assumption.

## Review Focus

- Caller-supplied authority identity, record path, snapshot selector, or candidate SHA could reach the privileged seam; prove such values are ignored/rejected.
- Caller-writable source files, dirty/untracked files, environment variables, import paths, interpreter selection, working directory, or a check-to-execution race could make different code run under the selected candidate SHA; prove the executed image is the controller-protected exact candidate tree.
- A caller-selected interpreter, standard-library/site-package/native-extension file, loader configuration, or mutable runtime environment could execute bytes outside the candidate tree; bind and protect the complete runtime image used by the controller and query child.
- A caller-selected local model cache/checkpoint, tokenizer, or model configuration could have bytes inconsistent with the authorized model revision; bind the exact already available asset and fail closed if it cannot be selected/protected.
- Caller changes `policy_digest` or `scope_digest` and recomputes an unkeyed digest; the live controller decision must remain the sole provenance source.
- Old but internally valid authorization or revocation state is reused after expiry, revocation, controller restart, or current-state loss; currentness must be selected by the live controller and missing current state must fail closed.
- Runtime construction or engine query occurs before every authorization, channel, freshness, and argument check; observable runtime/engine counters must remain zero on each rejection.
- A real-mode direct CLI invocation is confused with controller-originated query authority; CLI cannot create, select, or forward caller-supplied privileged context.

---

## Planned File Map (for separately authorized future work)

| File | Responsibility | Future milestone |
|---|---|---|
| `.orchestration/remaining-work/prompts/H3-B05/v1.0.3/core.md` and `.json` | Versioned contract successor only after owners approve the exact source/channel/currentness contract. | A |
| `src/vip_fvs/query_authority.py` | Frozen query authorization value object, exact immutable source identity checks, canonical digest binding, validity and fail-closed validation. | B |
| `src/vip_fvs/query_controller.py` | Trusted controller entry point: independently select current snapshot/record/revocation decision and exact candidate; materialize and verify its execution tree in a protected location; launch through the private runtime seam. | B |
| `src/vip_fvs/coordinator.py` | Keep public caller-facing coordinator unprivileged; make authorized query execution reachable only through the controller-created invocation capability/channel. | B/C |
| `src/vip_fvs/cli.py` | Fail closed for direct real query-local; retain only clearly labelled diagnostic/synthetic path without real authority. | C |
| `tests/vip_fvs/unit/test_query_authority.py` | Authority-record identity, binding, digest and interval checks. | B/D |
| `tests/vip_fvs/unit/test_query_controller.py` | Current snapshot/revocation selection, restart reload, missing-state and channel isolation. | B/D |
| `tests/vip_fvs/integration/test_query_controller_process.py` | Host/process boundary acceptance: caller cannot read, duplicate, proxy, or reassign the live controller authority handle; child identity and one-use lifecycle are enforced by the selected OS supervisor. | A/B/D/E |
| `tests/vip_fvs/integration/test_product_index_query.py` | Product flow through controller, rejection-before-runtime, runtime-space comparison, and valid synthetic integration. | C/D |
| `tests/vip_fvs/integration/test_cli_acceptance.py` | Direct CLI fail-closed behavior and diagnostic/synthetic distinction. | C/D |
| `.orchestration/remaining-work/runs/H3-B05/` | Separate receipts, exact candidate SHA, test evidence, Problem disposition, and controller-adoption handoff. | A–E |

The module names above describe intended boundaries, not existing trusted components. Milestone A must verify the actual supervisor/controller and protected-state facilities on the target host and can revise this map in its separately approved contract. If no caller-isolated supervisor channel and caller-inaccessible durable current-state source exist, stop before B and retain fail-closed behavior; do not simulate trust with Python-private naming, JSON, environment variables, Git refs, or self-computable hashes.

## Query Authorization Record Contract

The controller-selected immutable decision must bind all following values. Values come from the current controller decision or exact request/index/runtime observations, never from an authority selector supplied by the ordinary query caller.

| Field | Required value and binding |
|---|---|
| `operation` | Literal `QUERY_LOCAL`. |
| `query_digest` | SHA-256 of the exact UTF-8 query bytes passed to the engine; no implicit trimming, case-folding, or alternate normalization. |
| `target_index.index_id` / `index_root` | Exact target index identity and root. |
| `target_index.generation_id` | Exact immutable generation selected by the request and confirmed against the index metadata. |
| `semantic_space.space_id` | Exact semantic-space identifier and dimensionality required by the core. |
| `semantic_space.model_family` / `model_revision` | Exact model family and checkpoint/revision identity. |
| `policy_digest` / `scope_digest` | Digests derived/proven from the controller-selected current policy and scope, not caller values or an unkeyed caller-recomputed envelope digest. |
| `candidate_sha` / `candidate_tree_id` | Exact candidate commit and Git tree selected by the trusted invocation. The executed source must come from a controller-owned read-only materialization verified to contain exactly this tree, with no modified, untracked, ignored, injected, or alternate-import code. |
| `execution_image_id` / `execution_image_digest` | Supervisor-selected immutable runtime image identity, covering the trusted controller/launcher, interpreter, standard library, installed dependencies, native extensions, and import/loader configuration. The caller cannot select it; the supervisor verifies and protects the image through process exit. |
| `semantic_model_artifact_id` / `semantic_model_artifact_digest` | Exact controller-selected local checkpoint and associated tokenizer/configuration bytes for the authorized model revision. The controller verifies runtime-derived model identity against this protected artifact; caller cache/path substitution rejects. This binds already available assets only and authorizes no retrieval/download. |
| `authority_source.source_revision` / `source_blob` | Exact immutable source revision/blob and record identity; arbitrary caller paths or mutable references are rejected. |
| `source_revision_membership` | Exact membership digest when the index contract exposes source-revision membership; otherwise explicit absence is recorded and the corresponding core condition is not silently claimed. |
| `local_only` | Literal `true`; any other or missing value rejects. |
| `valid_after` / `valid_before` | Inclusive validity interval evaluated at use time using the trusted controller clock; expired or not-yet-valid records reject. |
| `run_output_boundary` | Explicit run scope and output constraints where applicable, including bounded result count and allowed output targets. |
| `controller_invocation_id` / `snapshot_generation` | Fresh controller-owned invocation identity and the generation of the selected current snapshot, bound to the private channel; not a value accepted from query arguments. |
| `revocation_decision` | Live controller result for this exact authority identity and invocation. It is not a durable truth inferred from a record's immutable `revoked=false` field. |

The authorization record may retain a historical `revoked` field for audit compatibility, but acceptance requires an affirmative current revocation decision from the controller source at every real query use. Missing, ambiguous, stale, or unavailable current state is an error, never an implicit “not revoked.”

## Trusted Invocation, Currentness, Revocation, and Runtime Channel

1. **Exact privileged entry point:** future `src/vip_fvs/query_controller.py::query_local_from_trusted_controller` is the only real-mode entry point that selects authority. It runs only as a child/invocation launched by the trusted orchestration controller. It selects the record, policy/scope values, current revocation view, invocation/snapshot generation, candidate commit/tree, supervisor-selected runtime image, and exact already available local semantic-model artifact. It materializes that exact tree in a controller-owned directory unavailable to the caller, verifies the complete tree including absence of dirty, untracked, ignored, generated, or injected files, and retains OS-enforced read-only protection until the child exits. It launches from a supervisor-verified immutable image whose digest covers the controller/launcher, exact interpreter executable, standard library, site packages, native extensions, and import/loader configuration; this runtime image also remains caller-inaccessible and read-only through process exit. It maps the model checkpoint, tokenizer and configuration from their controller-selected immutable artifact identity/digest, not from a caller cache/path, and protects that artifact through inference. Use a sanitized environment, fixed import path and working directory, with no caller-selected executable/module/model path, before calling the private coordinator runtime seam. This selects existing local assets only; no retrieval/download is part of this plan.
2. **Current state origin:** the live trusted controller reads its current owner-authorized snapshot and revocation state from its own durable, caller-inaccessible state source supplied by the supervisor. The candidate repository can provide immutable bytes to verify, but it cannot select which snapshot is current. “Latest Git commit” and “latest commit visible here” are never currentness rules.
3. **T1 restart behavior:** after controller restart, reload the current snapshot selector and revocation state from that protected durable source and create a new invocation identity. If reload fails, identity/generation is stale or ambiguous, or the supervisor cannot prove which protected source was loaded, return `QUERY_AUTHORIZATION_POLICY_SCOPE_PROVENANCE_UNAVAILABLE` before runtime construction.
4. **Revocation:** every real query checks the selected current revocation view against the exact authority record identity. A positive revoke rejects with the core's revocation error (`PILOT_AUTHORIZATION_REVOKED`); unavailable/currentness-ambiguous revocation state rejects with `QUERY_AUTHORIZATION_POLICY_SCOPE_PROVENANCE_UNAVAILABLE`. Restart reloads current revocation state from the same protected source before issuing any invocation. This is T1 availability/currentness behavior only and does not resist a T2 rollback of that protected source.
5. **Channel:** the trusted supervisor creates an anonymous one-use pipe or socketpair and launches the controller-selected query child with only its read handle passed across the process boundary. It closes the write end after sending one immutable invocation context, closes all unrelated inherited descriptors, binds the handle to the supervisor-launched child identity, and invalidates it after one consumption or child exit. It does not expose an endpoint or handle selector to the query caller. The query's ordinary args, files, environment, JSON fields, Git metadata and record paths cannot choose the descriptor's contents or substitute a different authority. The child validates channel presence, one-use invocation identity, candidate/tree binding, runtime-image identity/digest, semantic-model artifact identity/digest, and snapshot binding before calling the private coordinator seam. The host must prove that the caller cannot read, duplicate, proxy, or reassign the handle or alter the protected source, runtime image or model artifact during use. T1 explicitly assumes the caller cannot obtain/replace the supervisor-held handle or impersonate the invocation. Do not add signing/keys unless later evidence shows this T1 boundary cannot be supplied by the OS/supervisor and the owner separately approves the change.
6. **Direct CLI:** a user's direct real-mode `vip-fvs query-local` invocation always returns `QUERY_AUTHORIZATION_POLICY_SCOPE_PROVENANCE_UNAVAILABLE` before runtime or engine query. Diagnostic/synthetic querying, if retained, has an explicit diagnostic/test mode and test-only injected engine; its result is marked non-authoritative and can never be accepted as real `QUERY_LOCAL` output. A CLI may later request that the trusted controller perform a query, but may not provide authority reference, current snapshot, candidate identity, revocation source, or privileged channel context.
7. **Candidate, executable and model binding:** `candidate_sha` is accepted only as the identity of the actual protected candidate source tree, not merely the caller's current Git HEAD. The controller verifies the clean materialization against `candidate_sha^{tree}` and excludes alternate imports. Separately, the supervisor verifies an `execution_image_digest` for the immutable runtime image that contains the trusted controller/launcher, interpreter, standard library, dependencies and import/loader state, plus a `semantic_model_artifact_digest` for the exact local checkpoint/tokenizer/configuration bytes that implement the authorized model revision. These protected identities remain read-only throughout execution and inference, and caller-controlled executable, import, environment and model-cache settings are discarded. A changed source tree, runtime image, model artifact, added file, environment/import/model substitution, or detected mutation invalidates the invocation before runtime or inference; if the OS cannot prevent mutation after verification, the invocation channel is not trusted and fails closed.
8. **T2 boundary:** an attacker who can replay an older complete controller/repository snapshot could also replay its then-current record and revocation view. This plan does not solve that case. Real query-local must remain unavailable in any deployment whose ordinary query caller can control the supervisor-selected current snapshot or rollback the protected current-state source.

## Future Milestone Sequence and Separate Authorization Gates

### Milestone A — Owner-approved contract successor / Frozen Core

**Entry authorization:** separate explicit owner authorization for the specific successor contract scope. Current T1 approval authorizes this plan only; it does not authorize Frozen Core creation.

**Work:** inventory the actual trusted supervisor/controller entry point, OS process identity and inherited-handle protections, protected durable current-state location/owner, restart behavior, trusted clock, protected execution-image mechanism, and already available local model-artifact store. Record exact filesystem owner/mode or equivalent isolation, immutable materialization procedure, complete Git-tree/dirty/untracked/ignored-file verification, immutable runtime-image identity/digest covering controller, interpreter, standard library, installed dependencies, native extensions and import/loader configuration, image ownership/mode and runtime verification, interpreter/environment control, TOCTOU prevention, descriptor ownership/inheritance/one-use lifecycle, model checkpoint/tokenizer/config identity and digest with owner/mode and verification, and evidence that callers cannot cause selection of an attacker-chosen candidate/runtime/model or proxy the authority channel. Include named host/process acceptance tests `test_caller_cannot_read_or_duplicate_live_authority_handle` and `test_controller_rejects_proxied_or_reassigned_authority_handle`, separate from a replay-after-consumption test; prove OS ownership/inheritance and child binding rather than only validating JSON or a one-use counter. Include tests that attempt caller-selected executable/import/model replacement and confirm rejection before runtime. Do not retrieve or download a model. Amend only after documenting those concrete host mechanisms, exact failure behavior, record fields, and unsupported T2 boundary. Create `h3-b05-core-v1.0.3` only if separately authorized; freeze markdown hash and JSON references. Keep `H3-B05-QUERY-AUTHORITY-SOURCE-UNRESOLVED` open pending the later stages.

**Gate:** if the host cannot prevent caller selection/substitution of current state or invocation channel, stop and report the unresolved trust boundary. No product changes.

### Milestone B — Controller authority-source implementation

**Entry authorization:** separate explicit authorization naming exact approved contract/core hash, base SHA, branch, and implementation files.

**TDD tasks:**

1. Add `tests/vip_fvs/unit/test_query_controller.py` cases `test_restart_reloads_current_controller_snapshot_and_revocations`, `test_rejects_context_from_previous_invocation_after_restart`, and `test_rejects_consumed_context_replay`; prove the old context cannot run and observe runtime/engine counters at zero.
2. Add `test_rejects_candidate_worktree_modified_after_candidate_selection`, `test_rejects_untracked_or_dirty_candidate_execution_root`, and `test_controller_launch_ignores_caller_pythonpath_and_cwd`; verify the controller runs only the selected clean protected tree and rejects changes before runtime.
3. Add `test_rejects_caller_selected_interpreter_or_imported_dependency_image`; attempt to redirect the executable and replace/import caller-writable standard-library or dependency bytes while retaining the selected candidate SHA. Verify the immutable supervisor image identity/digest and OS protection reject substitution before runtime. Also exercise the read-only source/runtime image TOCTOU boundary using the host facility selected in milestone A; if it cannot be proven on the target host, keep real mode disabled.
4. Add `test_rejects_caller_model_cache_or_checkpoint_substitution`; redirect a caller-selected model cache/checkpoint or replace tokenizer/configuration bytes while retaining the authorized model revision. Verify the controller-selected local artifact ID/digest and read-only ownership reject before runtime construction, model inference, or engine query. This test uses only a synthetic local fixture and does not load/download model weights.
5. Add unit tests in `tests/vip_fvs/unit/test_query_authority.py` for immutable record source identity, exact candidate/tree and snapshot binding, execution-image and local model-artifact identity/digest, record field validation, exact query digest, inclusive validity bounds, `local_only`, policy/scope provenance, and current revocation decision.
6. In `tests/vip_fvs/integration/test_query_controller_process.py`, add `test_caller_cannot_read_or_duplicate_live_authority_handle` and `test_controller_rejects_proxied_or_reassigned_authority_handle`. Attempt to open/read the live controller-owned channel from the ordinary caller identity, duplicate/forward it, and bind it to another child; verify OS/supervisor controls deny these actions and the substituted child fails before runtime. If this cannot be run or otherwise proven on the target host, keep real mode disabled. This is distinct from testing replay after a legitimately consumed handle.
7. Verify each test's expected failing behavior on the pre-implementation candidate (environment/collection failures do not count as behavioral RED).
8. Implement only the immutable value types and controller selector/channel adapter required by the approved Frozen Core. Do not add cryptography/key management unless specifically included in that approved contract.
9. Rerun focused unit/integration tests and verify invalid context produces zero runtime and engine calls; a valid synthetic controller-issued context reaches only the injected test runtime.

**Gate:** no CLI or product query enablement. Keep real query-local unavailable until B's state-source and channel checks pass and C is separately authorized.

### Milestone C — Product query integration

**Entry authorization:** separate explicit authorization for coordinator and CLI integration against the exact B candidate SHA.

**TDD tasks:**

1. In `tests/vip_fvs/integration/test_product_index_query.py`, use an injected synthetic `SemanticIndexEngine` and controller context; show the direct public coordinator call cannot provide authority and the controller entry point can only use its selected context.
2. In `tests/vip_fvs/integration/test_cli_acceptance.py`, assert direct real-mode CLI attempt returns `QUERY_AUTHORIZATION_POLICY_SCOPE_PROVENANCE_UNAVAILABLE` with runtime and engine counters at zero. Assert diagnostic/synthetic CLI behavior is visibly marked non-authoritative and cannot load a real authority record.
3. Implement coordinator wiring so all request and authority checks precede runtime construction; after runtime creation compare the runtime-derived semantic-space/model identity to the authorized value before the engine query.
4. Preserve existing CLI command behavior and fail-closed query-local behavior when no authenticated controller request is present.
5. Run focused coordinator, product query, CLI acceptance and current query authority tests; inspect output summaries for generation, semantic-space, counts and provenance fields.

**Gate:** real query remains fail-closed until D's full adversarial evidence and E's controller adoption authorization.

### Milestone D — Exact adversarial verification

**Entry authorization:** separate explicit verification authorization bound to exact candidate SHA and approved adversarial test scope. Verification may add tests only to the authorized test files.

Add one named adversarial test per case to `tests/vip_fvs/integration/test_product_index_query.py` or the exact dedicated adversarial test file selected by the verification authorization. Every rejection must assert runtime constructor count `0` and engine query count `0`:

| Attack | Mutation | Expected result |
|---|---|---|
| Caller swaps authority ref | Replace record path/blob/source identity in query args or caller file. | Controller-selected identity remains fixed; substitution rejects before runtime. |
| Caller changes policy/scope and recomputes unkeyed digest | Rewrite both digests and recompute every caller-visible unkeyed envelope hash. | Does not affect controller decision; provenance unavailable/mismatch rejection before runtime. |
| Expired record replay | Supply a once-valid record with `now > valid_before`. | `QUERY_AUTHORIZATION_EXPIRED`, before runtime. |
| Revoked record | Current controller revocation source marks exact record revoked. | `PILOT_AUTHORIZATION_REVOKED`, before runtime. |
| Wrong operation | Bind to `INDEX_LOCAL` or another operation. | `QUERY_AUTHORIZATION_OPERATION_MISMATCH`, before runtime. |
| Wrong query | Change exact UTF-8 query bytes while retaining authorization. | `QUERY_AUTHORIZATION_QUERY_DIGEST_MISMATCH`, before runtime. |
| Wrong generation/index root | Change index root or generation. | `QUERY_AUTHORIZATION_INDEX_MISMATCH`, before runtime. |
| Wrong semantic space/model | Change space id, dimensions, model family or revision. | `QUERY_AUTHORIZATION_SEMANTIC_SPACE_MISMATCH`, before runtime. |
| Wrong candidate | Change candidate commit supplied by query caller or invoke a different candidate. | Candidate binding mismatch; fail closed before runtime. |
| Candidate worktree substitution | Keep the selected commit SHA but modify a tracked source file, add a module, or inject an ignored/untracked import before launch. | Materialization/tree verification rejects; runtime and engine counters remain zero. |
| Candidate TOCTOU / caller import environment | Attempt to mutate the execution root after verification or set caller `PYTHONPATH`, `PYTHONHOME`, executable, module path or working directory to load caller code. | Protected read-only launch boundary or sanitized launch rejects/ignores substitution before runtime. If OS protection cannot be demonstrated, fail closed. |
| Runtime image substitution | Select a caller-controlled interpreter or replace/redirect the standard library, installed dependency, native extension, controller launcher or import-loader configuration while retaining the authorized candidate SHA. | Supervisor verifies the selected immutable runtime-image ID/digest and protects all executable/imported bytes through exit; substitution rejects before runtime. If unavailable, fail closed. |
| Model artifact substitution | Select a caller-controlled model cache/checkpoint or replace tokenizer/configuration bytes while retaining the authorized semantic-space/model revision. | Controller verifies the exact already available local artifact ID/digest and protects its bytes; substitution rejects before runtime construction or inference. No download is permitted. |
| Missing current controller context | Omit controller channel/context. | `QUERY_AUTHORIZATION_POLICY_SCOPE_PROVENANCE_UNAVAILABLE`, before runtime. |
| Stale prior-invocation context | Replay a capability issued before restart or for an earlier snapshot generation. | Context/invocation mismatch; fail closed before runtime. |
| Consumed channel replay | Reuse the same one-use channel context for a second query or child. | Context replay rejects before runtime. |
| Live channel theft/proxy/reassignment | From ordinary caller identity, attempt to read/duplicate/forward the active supervisor handle or bind it to another child. | OS/supervisor denies access or child identity validation rejects before runtime; inability to prove this is a deployment blocker. |
| Restart reload | Restart controller after current snapshot/revocation state changes, then attempt old and current contexts. | Controller reloads protected current state; only the current invocation/context can proceed, old context rejects before runtime. |
| Direct CLI attempt | Invoke real `query-local` without trusted controller launch. | `QUERY_AUTHORIZATION_POLICY_SCOPE_PROVENANCE_UNAVAILABLE`, before runtime. |
| Controller current-state unavailable | Remove/deny the protected current selector or revocation-state read in a fixture. | `QUERY_AUTHORIZATION_POLICY_SCOPE_PROVENANCE_UNAVAILABLE`, before runtime. |

Also verify runtime-derived semantic-space mismatch is rejected after runtime creation but before engine query, as required by core item 11. Keep this distinct from pre-runtime authority failures.

**Gate:** publish exact test command, candidate SHA, per-case results and counters. A test pass is verification, not authorization to adopt or enable the feature.

### Milestone E — Controller adoption

**Entry authorization:** separate explicit owner authorization for exact controller deployment/adoption target and candidate SHA.

**Work:** configure the actual trusted supervisor to own and protect its durable current-state location, immutable candidate execution root, immutable controller/runtime image, and the exact already available local model artifact. Launch the exact controller entry point using the image whose identity/digest covers its interpreter and every importable dependency; provision/reload the approved current snapshot and revocation view; route supported real query requests only over the protected one-use handle; disable or leave direct real-mode CLI fail-closed. Run `test_caller_cannot_read_or_duplicate_live_authority_handle` and `test_controller_rejects_proxied_or_reassigned_authority_handle` against the deployed OS/supervisor identities, in addition to the distinct consumed-handle replay case. Verify restart reload, handle ownership/inheritance, resistance to caller-selected candidate/context/runtime/model, protected source/runtime/model artifact integrity through child exit and inference, current candidate binding, and failure behavior against the deployed controller. Preserve T2 unsupported status in operator-facing records.

**Gate:** no real query is considered adopted until owner-defined evidence confirms that the deployed supervisor and protected state match the approved T1 assumptions. If not, remain fail-closed. Close the open Problem only in a separately authorized reconciliation after this evidence; this plan does not close it.

## Future Verification Commands

Run only under the matching future implementation/verification authorization and the repository's approved environment:

```bash
PYTHONPATH=experiments:src:. .venv/bin/python -m pytest -q \
  tests/vip_fvs/unit/test_query_authority.py \
  tests/vip_fvs/unit/test_query_controller.py \
  tests/vip_fvs/integration/test_query_controller_process.py \
  tests/vip_fvs/unit/test_coordinator.py \
  tests/vip_fvs/integration/test_product_index_query.py \
  tests/vip_fvs/integration/test_cli_acceptance.py
python -m compileall -q src/vip_fvs
git diff --check
```

Do not run these product tests as part of the current plan-authoring task. The current verification is documentation review, exact changed-path review, JSON parsing for the durable decision record, and Git diff hygiene only.

## Plan Completion Checklist (current task)

- [ ] Owner decision record states T1 approval, T2 exclusion, A1+A2 direction, and no implementation/Frozen Core authorization.
- [ ] Plan defines trusted entry point, exact record fields, current-state origin, restart/revocation behavior, direct CLI policy, and protected runtime channel.
- [ ] Plan lists all twelve required adversarial cases and requires zero runtime/engine calls on pre-runtime rejections.
- [ ] Plan separates A–E and states a separate authorization gate for every milestone.
- [ ] Open Problem remains `H3-B05-QUERY-AUTHORITY-SOURCE-UNRESOLVED`.
- [ ] Independent review challenges caller-controlled selection/substitution of authority context.
- [ ] Changed paths are limited to this plan and H3-B05 reconciliation evidence.
