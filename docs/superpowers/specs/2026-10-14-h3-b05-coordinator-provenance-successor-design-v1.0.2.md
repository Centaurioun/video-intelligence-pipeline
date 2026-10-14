# H3-B05 Changed-Coordinator Provenance Successor Design v1.0.2

**Status:** proposed; design/review only

**Applies to:** Remaining-Work Atlas H3-B05 / local-only single-source index/query

**Design base:** controlled `codex/vipv2-control-plane-integration-20261014` HEAD `5bf57f357653adf3f887ec5d7b81f4b2e6117797`, tree `2ddc6ed0ea1216ccb3f84ac9e8430b3bfe363799`

## Decision

Publish `h3-b05-core-v1.0.2` as a forward-only successor to v1.0.1. Treat historical candidates `31c195f1437815b351a5a555927c9edf7a2fc4f1` / tree `386c3cdd5ad14fa79632ddcb123d64dace3604f4` and `0e3f1763ed6973bfb867934635f56dec6b555342` / tree `6729bd306256ee77f5fd739fc7d1594f9aa16716` as immutable source evidence only; neither is promoted by this design as a current-base candidate. Their attributable source blobs are pinned as reuse inputs: coordinator source revision `b9e81b72142754d253ea845201eab243fbea46a7` / blob `7af1f96758ea11b9ec358c2e5b1ef4d431c3ef8c`; CLI reference blob `835d9c9bd8569d7efe9fc0943f5bfc6cf6d986cc` from 31c (the 0e3 alternate is `f6b090a89c9e66395d0bb561346450f5472df705`); integration-test reference blob `ee150580ead166ec59bd645052eaea38613f2e77` from 31c (0e3 alternate `5690e7ce681741991455e7381ed101e7c40ff1c7`). A newly authorized implementation must create a fresh candidate from a current materialized base, and record the exact new source commit/tree and resulting blobs per path. The verifier accepts changed coordinator bytes only when that new source revision and all path/blob identities are exact, the declared consumed interface fingerprints match, and fresh candidate-bound review and verification pass. This is a narrow changed-provenance route, not a general relaxation of source-revision checks.

Retain the old unchanged-provenance exception exactly as-is and restrict it to byte-identical source blobs under its existing origin/fingerprint/currentness predicates. Never apply it to a changed coordinator blob.

## Governing identities and current failure

- Current frozen core: `.orchestration/remaining-work/prompts/H3-B05/v1.0.1/core.json`, core id `h3-b05-core-v1.0.1`, SHA-256 `2e7f7cd2562118169875aa11563b1026f96deee5e30f73d871de501f4a890a63`; its exact contract fingerprint fields are coordinator `a4ed02c92cb03aa4e56ab600e34f4f1cb4fc416e`, retrieval adapter `348bf9979e5c2e0a77e338e7cb5ff84910db2ad6`, resource policy v5 `4e6f887a5b1e6b9855736adfe63fc6ac93ea5da9`, CLI `821bcd239baa60d5feae77bf55db2aa8489a07c3`, semantic index `e81fd15ee243b59b02bace14131c9d6b39b66701`.

- H3-B05 existing write domain: `src/vip_fvs/cli.py`, `src/vip_fvs/coordinator.py`, `tests/vip_fvs/integration/test_product_index_query.py`, `.orchestration/remaining-work/runs/H3-B05/`.

- Current overlay: `.orchestration/remaining-work/prompts/H3-B05/overlay-successor-002.json`, blob `ec86d4bb382fbcad2d9318f1a55d35fe5742a14c302a931d2e6d59368cef2dc2`, base `d6309b247a4336c65484d00c3c5a530aa7c3fe64`, required B04 `73959e08ce962d9d21d294b29a703afc69e54009`; stale against current controller and does not admit work.

- Problem: `.orchestration/remaining-work/runs/H3-B05/problems/H3-B05-DEP-001.json`, status `OPEN_EXACT_DEPENDENCY_LINEAGE_RECONCILIATION_REQUIRED`.

- Candidate 31c has required B04 ancestry per the prior independently recorded lineage check. Its exact tree is `386c3cdd5ad14fa79632ddcb123d64dace3604f4`; coordinator blob `7af1f96758ea11b9ec358c2e5b1ef4d431c3ef8c`; CLI blob `835d9c9bd8569d7efe9fc0943f5bfc6cf6d986cc`; integration-test blob `ee150580ead166ec59bd645052eaea38613f2e77`. The coordinator blob originates at commit `b9e81b72142754d253ea845201eab243fbea46a7`; CLI and integration-test blobs are introduced by `31c195f…`. Candidate 31c also carries two B05 evidence files: `primary-top-k-repair/feature-review.json` blob `0bd99367f02c314f893d79268814751f8e852a96` and `primary-top-k-repair/receipt.json` blob `df08c431ec5765cd78a9809c384f134e222799e9`. These are historical evidence inputs only; the fresh review and verification required by this design must be new, external receipts bound to the newly materialized v1.0.2 candidate bytes. At `b9e81b7`, B05 also changed its three product paths, three `runs/H3-B05/lanes/*.json` records, and two B05 review/remediation records; `31c195f` changed CLI/test and added the two repair records. Therefore these old commits are not a minimal patch range for a current base.

- Exact B05-owned path/blob inventory at 31c is: `src/vip_fvs/cli.py` `835d9c9bd8569d7efe9fc0943f5bfc6cf6d986cc`; `src/vip_fvs/coordinator.py` `7af1f96758ea11b9ec358c2e5b1ef4d431c3ef8c`; `tests/vip_fvs/integration/test_product_index_query.py` `ee150580ead166ec59bd645052eaea38613f2e77`; `.orchestration/remaining-work/runs/H3-B05/lanes/cli.json` `51d142428be9e381de2e9c16322c49aafd1bb0b6`; `lanes/coordinator.json` `36627168b8270c49eac14481a15685bebf6358a1`; `lanes/integration_tests.json` `a95a46f5b73e5c25264591dac0c3ee2db92b5dda`; `review/feature-authority-review.json` `77f34991279b921b7419ec759b98495a5a4e08d8`; `review/remediation-disposition.json` `091eb30c6ef6daf537e076ff2c27e9104185ea42`; `primary-top-k-repair/feature-review.json` `0bd99367f02c314f893d79268814751f8e852a96`; and `primary-top-k-repair/receipt.json` `df08c431ec5765cd78a9809c384f134e222799e9`. Coordinator and first five run-artifact path versions originate at `b9e81b7…`; CLI, test, and repair records originate at `31c195f…`. All ten paths are within the old B05 source/run scope. They are historical identities only; they are not the complete current-base delta.

- Alternative prior candidate `0e3f1763ed6973bfb867934635f56dec6b555342` also carries B04 ancestry but has different blobs: coordinator `c58826f493edccfdf3c5455509768c1546464954`, CLI `f6b090a89c9e66395d0bb561346450f5472df705`, test `5690e7ce681741991455e7381ed101e7c40ff1c7`. Do not mix either candidate's evidence or blobs with the chosen 31c candidate.

- Previously adopted B05 candidate `7daf80e7acac7ef33ff5958dde753415992e578f`, tree `bbd4bd4373c1d0ed72da39f8a9cc0c4cf986c941`, remains historical accepted evidence. Its coordinator blob is `18ce7f476a6d3e2ce8565645f57724b291a19ac5`; current-main CLI blob `ba08ba9668a7c4183f58eaefa44f896c7621a4fc` already differs from its reviewed CLI blob `6e5bcb6295416c1e8975a7f275807e16480f39d8`. The 31c feature review and reported 27-test verification apply only to 31c bytes; the verifier still rejected adoption because recorded coordinator provenance pointed to the old adopted source revision.

The previous admission failed for two separate reasons: exact current overlay/base/dependency admission is stale or missing; and the verifier's source-revision rule has no authorized changed-coordinator binding. Interface blob equality for B04 adapter/index files is not a substitute for exact hard-dependency ancestry. The old exception is inapplicable because the coordinator reference blob `7af1…` differs from adopted blob `18ce…`. Candidate 31c also predates the current controller base and carries broad upstream history, so it cannot be accepted directly under this successor.

There is a concrete upstream materialization blocker: read-only `git merge-tree --write-tree 5bf57f357653adf3f887ec5d7b81f4b2e6117797 73959e08ce962d9d21d294b29a703afc69e54009` returns conflicts in `experiments/persistent_local_index/indexer.py` and `src/vip_fvs/retrieval_adapter.py`; merge base is `2aa473ce8b7fa73ff686bffa93faa3e8fcd7381b`. `indexer.py` is outside H3-B05 write scope. `retrieval_adapter.py` is an H3-B04 output. The B05 successor cannot decide either conflict. H3-B04/current-controller lineage must first deliver an accepted conflict-free dependency materialization, or the exact B05 materialization overlay must STOP without dispatch.

## Successor core fields and verifier behavior

Core v1.0.2 changes only the B05 provenance/lineage contract fields and current source identities. It preserves v1.0.1 product behavior and exclusions. It pins:

- source reference identities for 31c and 0e3 exactly as listed above; these evidence blobs can inform the new implementation but are not current candidate acceptance inputs

- newly materialized source base equal to the fresh controller base plus exact current B04 commit as second parent, with an immutable path/blob reconciliation record; any merge conflict outside byte-identical B04 interface outputs is STOP pending specific reviewed resolution

- the observed conflicts in `experiments/persistent_local_index/indexer.py` and `src/vip_fvs/retrieval_adapter.py` are an upstream hard blocker; B05 v1.0.2 does not authorize resolving them. B04/controller reconciliation must accept a conflict-free exact dependency materialization first

- the new H3-B05 source commit/tree and exact resulting blob for every B05 product output, generated under its newly authorized source revision

- B05-owned output paths restricted to the three source/test files in v1.0.1 plus newly created versioned evidence beneath `.orchestration/remaining-work/runs/H3-B05/`; unrelated ancestor path changes are not carried into this candidate. The verifier checks the candidate's changed-path set relative to the materialized base against this exact B05 write-domain manifest.

- the exact B04 commit/tree and each consumed contract fingerprint listed above, verified against current controller state

- the five consumed fingerprints listed above, with reviewer confirmation that 31c source conforms to those interfaces; if any interface semantics changed, v1.0.2 is rejected and the affected interface contract must be separately versioned before implementation

- exact B04 hard dependency commit and tree from a newly current overlay; the candidate must descend from that exact commit

- immutable independent review and verification receipt identities after fresh exact-candidate review/verification; historical receipts may be referenced but cannot satisfy these fresh predicates

Add a fail-closed `candidate_source_bindings` entry to the verifier registry keyed by `(task_id, core_version, candidate_sha)`. The admission record carries the exact core fingerprint, candidate tree, current controller base, materialization commit/tree and ordered parent SHAs, exact merge conflict/path result manifest, B05 changed-path manifest, consumed contract fingerprint map, B04 commit/tree, per-path source revision/tree/blob map, and fresh review and verification receipt paths+SHA-256. The validator recomputes parent ancestry, materialization lineage, all candidate blobs and receipt digests. It accepts only when controller and B04 are both ancestors through the exact recorded materialization commit, no unexpected merge conflict exists, the candidate descends from the materialized base, the candidate delta is entirely within the B05 write domain, all path/blob/revision bindings match, fingerprints match, fresh review and verification bind the same candidate SHA/tree and v1.0.2 contract, and no blocking Problem remains. It does not accept inherited unrelated path changes merely because they occur in candidate ancestry.

Reject missing or extra paths, unknown revisions, blob drift, source-tree mismatch, stale or mismatched receipts, changed fingerprints, non-ancestor B04, caller-supplied acceptance booleans, and any attempt to fall back to the unchanged-source exception. No registry edit or frozen-contract mutation may be used to make an unreviewed candidate pass.

## Positive and adversarial verification

Positive fixtures must show that (a) a new candidate on the exact materialized current-controller+B04 base, with only the permitted B05 write-domain delta, fresh exact source-revision/blob bindings, matching fresh receipts, and the v1.0.2 core passes; and (b) the old byte-identical provenance exception still passes for its pre-existing valid fixture without broadening. The consumed fingerprints remain the v1.0.1 values only if review confirms interface conformance; they identify accepted interfaces, not source blobs. A semantic change to a consumed interface requires that interface's separately versioned fingerprint and owner decision before this design can be accepted for implementation.

Negative fixtures must independently reject: coordinator blob changed by one byte; same blob but unknown source revision; right source revision but wrong tree; stale v1.0.1 or wrong v1.0.2 core digest; each consumed fingerprint changed or absent; either candidate 0e3 blob substituted into a reviewed 31c source binding; missing/extra B05-owned path; candidate carrying an unmanifested upstream path; a dependency path falsely classified as B05 output or vice versa; wrong materialization parent/order/tree; unresolved merge conflict; review for another SHA/tree; verification for another SHA/tree; missing or digest-mismatched receipt; B04 blob equality without commit ancestry; B04 wrong commit/tree; stale current overlay/base; unknown source origin; and any caller-asserted `accepted=true` without recomputed evidence.

## Exact implementation authorization still required

The current B05 grant authorizes only its existing source/test/run paths and does not authorize core/registry/verifier or materialized-base control-plane edits. Owner must approve core v1.0.2 and issue an explicit bounded control-plane grant naming: `.orchestration/remaining-work/prompts/H3-B05/v1.0.2/`, its metadata/index binding, the verifier registry/validation implementation, focused verifier tests, and versioned B05 materialization/admission receipts. The existing A03 profile design is not automatically applicable to B05; its use requires explicit cross-task approval or a B05-specific profile implementation in this grant. Separately, the exact B04/current-controller conflict must be resolved under B04 authority. Design approval alone does not issue a grant, regenerate/adopt an overlay, close the Problem, or dispatch work. After those approvals, issue a current task grant and resource lease, regenerate the overlay from current controller state, establish exact B04 ancestry without unresolved conflicts, and conduct fresh TDD, exact candidate-bound review, verification, and adoption preflight. The v1.0.2 design does not authorize source implementation itself.

No new provider/model/media/production/Gate authority, canonical-main integration, remote push, or general provenance exception is included. C05 remains blocked until B05 is actually accepted under these predicates and its independent dependency checks pass.

**Proposed owner decision: APPROVE** this single-candidate provenance successor design and the specified bounded control-plane grant; source implementation remains a separate later admission.
