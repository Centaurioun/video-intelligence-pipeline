# T1 — Shared existing-index discovery boundary

## Scope and ownership

Add a thin request/context boundary over retrieve_multi_source. User-controlled input contains only query text and a bounded result count. Index root, manifest, checked runtime, semantic space, query engine, source availability knowledge, occurrence policy and any generation attestation remain internal inputs. Return a path-free result with opaque per-response candidate handles, exact source-native point timing, evidence state, and separate index/source/preview availability.

Root owns the discovery boundary and is the only remote integration writer. A separate worker supplied the schema-aware attestation query selection in an isolated local snapshot, limited to multi_source_retrieval.py and its existing integration test file. The canonical retriever preserves its established occurrence-expansion behavior; the shared public discovery boundary applies the result cap after retrieval.

## Baseline and applicable decisions

- Canonical repository: Centaurioun/video-intelligence-pipeline.
- Base commit: 3b38104ce2de00bedfae6fc4aa0c5dd4ef5c475d; root tree 43f0677bea9689419f2997025a3796cf6d22f57a.
- Governing plan: immutable Phase 1 R1 plan at da538971f82c6c3a74a114de5b2a7857897608cc, Task 1.
- Architect: VIP-P2-ADR-001, VIP-P2-ADR-002; T1 is the critical product path.
- Existing retrieval seam: src/vip_fvs/multi_source_retrieval.py::retrieve_multi_source.
- Existing exact local source baselines and GitHub blob identities are recorded in SOURCE-SNAPSHOT.json.

## Files and contract

- New src/vip_fvs/discovery_service.py: DiscoveryRequest(query, top_k), internal DiscoveryExecutionContext, bounded DiscoveryResult, and path-free DiscoveryCandidate.
- New tests/vip_fvs/unit/test_discovery_service.py: request bounds, trusted input separation, schema-v2 attestation requirement, safe projection and explicit availability.
- Worker-supplied local candidate: src/vip_fvs/multi_source_retrieval.py and tests/vip_fvs/integration/test_multi_source_retrieval.py, with schema-aware attestation path independent of occurrence attribution and deterministic full occurrence expansion.

The adapter delegates to the existing engine; it does not index, decode, probe or embed source media. Candidate scores remain raw retrieval scores. PTS remains an integer locator with its rational timebase; no interval is inferred. The response omits filesystem paths, content/inventory/manifest digests, raw generation/space/revision/occurrence IDs, and thumbnail paths. Those identities receive policy-controlled opaque references; candidate refs resolve only inside a bounded context-local store and are invalidated on context/index/manifest/generation/space/attestation scope changes. Unknown, evicted, cleared, stale, and old in-flight search refs are refused; the response also checks scope for empty results so a concurrent generation change is not mislabeled as NO_MATCH. Query text is bounded at 4,096 characters and top_k at 100. Index failures return typed, sanitized outcomes; source availability defaults to NOT_OBSERVED. No source archive inspection is performed.

## Verification

- RED on a fresh package-empty snapshot: the focused test failed with ModuleNotFoundError because vip_fvs.discovery_service did not yet exist.
- GREEN in the partial snapshot: the focused stdlib unittest now passes 14 tests, including stale-generation and concurrent-scope-change refusals.
- Syntax: py_compile of discovery_service.py, test_discovery_service.py and cli.py passed.
- The package initializer and full VIP test dependency closure are not available in the local snapshot. The namespace-package bootstrap intentionally bypasses the missing initializer; it does not verify package integration or the real retrieval path. An independent review checked stale-reference invalidation and found no issue; a follow-up identified the empty-result race, which was fixed and re-reviewed with no remaining finding.
- Worker’s integration regression is pending; the worker reported collection blocked on its partial dependency closure. No GREEN claim is made for that core behavior until an exact-candidate hosted workflow or a broader local closure executes it.

## Restrictions and status

No source video, protected index, model, media-derived artifact or local protected record was read. No dependency was installed. Local Git remains blocked and was not retried. The R02–R04 candidate is published on the controlled remote branch at ad7de7a; an additional concurrent-scope hardening change is local and awaits publication after review. Exact-head CI passed at ad7de7a, while the newer local change awaits exact-head CI. No merge has occurred. Current disposition: CANDIDATE — FULL REPOSITORY INTEGRATION UNVERIFIED.
