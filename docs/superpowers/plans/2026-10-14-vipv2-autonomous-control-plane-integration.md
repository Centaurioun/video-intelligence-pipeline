# VIP V2 Autonomous Control-Plane Integration Plan

## Frozen starting point

- Portfolio: `vip-v2-execution-portfolio-20261009-v1`
- Historical H0: `2026-10-11-vip-v2-product-execution-portfolio-root`
- Canonical main observed at both turn boundaries: `49da45ed22eaa9e033b28a1882f3bf111a4576e0`
- Existing local integration base: `9293ac5180f4918826c4f94a3824cea4002aba54` (tree `02d2e56dc0cb0e72ba11d825f45074d6adba174b`)
- Profile A parent: `cd93a0c558565449f5fa339d828f880f8153814f`
- A2 accepted source ancestor: `d746055efc70f21c4845ef32f225308bc5833396`
- The Profile A/A2 bridge has exact-candidate `ACCEPT_WITH_LIMITS`; focused tests passed 29 bridge + 24 A2 grant tests on 2026-10-14.

The integration base contains the accepted A1/A2/A3/A4/I/F4 and Profile A source lineage. It is local and non-main. No remote push or main integration is authorized.

## Nonoperative contract decisions

1. Profile A signed-envelope verification is the only source of grant-scope verification in this synthetic chain. It must retain `LOCAL_OS_CLOCK_ASSUMED`, `LOCAL_CONSISTENCY_ONLY`, and `WHOLE_STATE_ROLLBACK_NOT_CERTIFIED`.
2. An attempt ID may be matched from the signed grant into `TrustedGrantBinding`; only the new local attempt registry can establish single-use within its retained journal state. Neither the binding nor the bridge alone consumes an attempt.
3. A4 consumes only a bridge result with explicit process-local provenance, not a caller-constructed bare `TrustedGrantBinding`. This provenance is an in-process misuse barrier, not durable authentication.
4. One append-only journal event must atomically carry the consumed-attempt record and resulting complete lease snapshot through the injected expected-head store. A stale head rejects the whole transition. No real Portfolio ref is used.
5. The Git source binder measures local Git/worktree facts using fixed read-only Git commands. Native project/thread assertions remain matched evidence only; no native observer or authenticated owner authority is inferred.
6. F4 GitRefStore does atomic expected-object-ID publication for one ref. Existing limitations around external writers, whole-state rollback, and ABA to an earlier identical OID remain explicit.
7. A4 may return only a nonoperative admission candidate or refusal. I remains nondispatch and cannot produce READY or dispatch authority.

## Work lanes and exclusive path ownership

### A — attempt consumption and lease transition

Own only:

- `scripts/vip_v2_portfolio/attempt_registry.py`
- `tests/scripts/test_vip_v2_attempt_registry.py`
- `scripts/vip_v2_portfolio/profile_a_grant_bridge.py`
- `tests/scripts/test_vip_v2_profile_a_grant_bridge.py`
- `scripts/vip_v2_portfolio/journal.py`
- `tests/scripts/test_vip_v2_journal.py`
- `scripts/vip_v2_portfolio/lease_registry.py`
- `tests/scripts/test_vip_v2_lease_registry.py`

Implement a bridge-result process-local provenance capability with a private identity token set only by successful bridge verification and checked by the attempt registry. Supported public construction of `ProfileAGrantBridgeResult` must not produce a verified result. This is only an accidental-forgery barrier within one process; it is not a defense against hostile code in the same process. The bridge remains explicitly `ATTEMPT_BOUND_BUT_NOT_CONSUMED` until registry success.

Add a journal helper that derives validated entries and expected content head from one `RefSnapshot`; append must build new bytes from that same snapshot rather than a second read. Define the attempt operation around the exact `AdmissionIntent` plus bridge result and caller-supplied expected head. Before writing, compare the full intent and binding: Portfolio, H0, node, source SHA/tree, grant, attempt, contract SHA, named intent contract, complete consumed-contract map, operation, exact paths, command argv, resource and all three Profile A labels. One canonical journal event contains both the consumed-attempt record and complete resulting lease snapshot. Refusal, replay, stale head or publication conflict must not leave either half applied. A successful synthetic record is not a real Portfolio transition.

Tests must use synthetic bindings and task-owned temporary bare repositories; do not touch real Portfolio refs. Preserve F4 GitRefStore limits: no claim against whole-state rollback, external direct-ref writers, or ABA to an earlier OID. Do not edit grant verifier, GitRefStore, A4, I, or Track B files.

### B — measured local Git source/worktree binding

Own only:

- `scripts/vip_v2_portfolio/git_source_binding.py`
- `tests/scripts/test_vip_v2_git_source_binding.py`

Freeze the returned measurement to normalized repository root, git directory/worktree identity, HEAD commit and tree, named symbolic branch and resolved full ref target, cleanliness, and requested source identity. Use fixed explicit read-only Git argv without a shell; caller values must never become arbitrary Git arguments. Refuse dirty/untracked, detached, stale, inconsistent or mismatched source/worktree state. Existing `native_binding.verify_native_binding` can only reconcile caller/native assertions; report those as MATCHED evidence, separately from measured Git facts, and preserve `grant_eligible=False`. Tests use private `tmp_path` repositories only.

### Root integration lane

The coordinator alone owns:

- `scripts/vip_v2_portfolio/admission.py`
- `tests/scripts/test_vip_v2_admission.py`
- `scripts/vip_v2_portfolio/control_entry.py`
- `tests/scripts/test_vip_v2_control_entry.py`

After A/B review, add the narrow nonoperative A4 consumption route and compose measured source evidence with A3/A2 inputs. Do not change B2 or any out-of-scope production module. Never emit operational READY, perform native dispatch, or modify real refs.

## Tests and review

Use `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python` only after checking its version and pytest. Each changed test module gets an individually invoked command with `PYTHONPATH=scripts PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`. Do not install packages or mutate environments. RED must fail for intended behavioral absence, not collection/environment failure.

Reviewers must be independent of the writer and bind disposition to exact commit, tree, parent, path/blob delta and observed tests. The coordinator verifies ancestry, path ownership, source freshness and every handoff before integrating.

## Completion bar

One local non-main candidate must demonstrate: accepted Profile A→A2 binding; exactly one synthetic durable attempt consumption under a single expected-head journal transition; contention/replay refusal; measured local Git/worktree identity refusal cases; A4 nonoperative candidate/refusal composition; I nondispatch behavior; focused negative tests; independent exact-final-candidate review; and a durable ledger. Live owner authentication, trusted time, operational CAS/leases, READY, native dispatch, provider/model/media access and production activation remain explicitly NOT_OBSERVED or prohibited.

## Six refinement checkpoints

1. **Reality:** exact object lineage and candidate reviewed; shared checkout dirty and preserved; integration worktree clean at `9293ac5`.
2. **Scope:** all tasks remain synthetic and local; no operational/remote side effects.
3. **Dependencies:** A and B are disjoint and independent; root A4/I integration waits for their reviewed APIs.
4. **Security:** signed attempt scope is not one-time use; local journal is not a hardware trust root; local Git measurement is not native-host authentication; F4 ABA limits persist.
5. **Execution:** one worker per isolated worktree and path lease; project venv, plugin autoload disabled, lightweight CPU tests.
6. **Adversarial acceptance:** exact final source/tree/path/test/review audit precedes terminal report; any unsupported runtime claim remains NOT_OBSERVED.
