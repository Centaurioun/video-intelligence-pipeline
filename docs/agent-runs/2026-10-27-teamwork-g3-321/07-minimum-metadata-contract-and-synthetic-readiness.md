# G3.2.1 Minimum Metadata Contract and Synthetic TDD Readiness

**State:** `PROPOSED_NOT_ADOPTED — SYNTHETIC_DESIGN_READY — REAL_ADMISSION_EVIDENCE_NOT_OBSERVED`
**Gate:** `G3.2.1 = CONTRACT_BLOCKED`
**Proposal base:** `main@e98660b32078ac163b7b74655651bc55ad8315d3`
**Current candidate base:** PR #231 head `7a7f3d7ac60c31035fa0ac3b956d21708bc223d8`, tree `2322b123743d4cb78a7cd100e210b4d482d9bd96`
**Purpose:** Close the remaining metadata design and make a later synthetic-only implementation Goal executable after explicit contract adoption and exact path grants. This file grants no implementation, schema, real-admission, Gate-0, WBS, or promotion authority.

## 1. Recommendation and authority boundary

Keep A-1 through A-9 at the Owner-directed dispositions in `06-owner-direction-and-unblocking-ledger.md`. The recommended technical closure is **A-6 Option R** below, with a versioned reference on the authorization and a separately issuer-authenticated referenced evidence artifact. A-7/A-8 remain reference-only metadata contracts until the Owner supplies accepted real artifacts and a trust anchor. For A-9, prefer a versioned external gold-provenance sidecar and a checked capability required at every evaluation API boundary; this remains a separate Gate-0-owner decision.

The following state names are deliberately distinct:

| State | Meaning | What it does not mean |
|---|---|---|
| `SYNTHETIC_DESIGN_READY` | This proposal has concrete, source-mapped metadata and test contracts. | Not contract adoption, source permission, or proof of real evidence. |
| `SYNTHETIC_BUILD_AUTHORIZED` | The Owner adopts exact versioned contracts and grants exact source/test/schema paths in a later Goal. | Not real admission or Gate-0 A-9 permission. |
| `REAL_ADMISSION_EVIDENCE_READY` | The accepted real run, full memberships, rights/trust records, and complete relation artifact are supplied and independently verified by metadata only. | Not a real-media read, pilot execution, or Gate promotion. |
| `GATE_PROMOTED` | A separate authorized Gate decision has been completed. | Cannot be inferred from this document, synthetic tests, signatures, CI, or a proposal review. |

The nine A-items remain `PROPOSED_NOT_ADOPTED` except A-4's previously accepted fail-closed **policy principle only**. Nothing here changes an Owner disposition. `MultiSourceManifest`, source digests, schema validity, artifact self-digests, and a signed Git commit are not by themselves accepted corpus completeness, media rights, or issuer trust.

## 2. A-6 — authorization reference choice

### Option R — typed reference on the authorization (recommended)

Add a versioned `corpus_separation_ref` field to the pilot authorization. Legacy synthetic-only authorization records may omit it. Once separately adopted, every real G3.2.1 admission must supply it. This keeps one explicit reference at the authorization boundary and allows all candidate routes to bind to the same accepted evidence artifact.

The proposed closed `vip_fvs.corpus_separation_ref.v1` object has exactly these fields:

| Field | Type and constraint | Trust meaning |
|---|---|---|
| `schema_version` | string, constant `vip_fvs.corpus_separation_ref.v1` | Selects this reference grammar only. |
| `artifact_id` | non-empty stable identifier | Names the referenced artifact; not authority by itself. |
| `artifact_schema_version` | non-empty version string | Selects the referenced evidence schema. |
| `canonical_content_sha256` | lowercase 64-hex SHA-256 | Binds exact canonical UTF-8 artifact bytes; integrity only. |
| `authorized_root_id` | non-empty identifier resolved through separately approved local configuration | Identifies the only permitted root; not a user path or trust anchor. |
| `issuer_policy_ref` | non-empty versioned policy identifier | Selects the externally approved issuer/acceptance policy; not self-authenticating. |

Unknown fields, wrong types/versions, duplicate JSON keys, malformed digests, missing references, and incompatible root or policy identifiers refuse. Canonical content uses the repository's deterministic JSON convention (UTF-8, sorted object keys, compact separators, finite numbers only; array order is schema-defined). Verify the reference digest over the exact canonical artifact bytes, then independently verify the issuer-bound acceptance record and revocation state. A self-digest, the authorization's current `record_digest`, or a signed code commit cannot satisfy that issuer check.

Reference resolution must fail closed: resolve only beneath the configured root identified by `authorized_root_id`; reject traversal, symlink components, unresolved aliases, non-regular files, path escape, stale/revoked policy, wrong run, wrong candidate revision/digest, wrong role, or mismatched authorization scope. Open and hash the resolved file without following links, then re-check the binding at consumption. No caller-supplied `purpose` string is authority.

**Avoid a digest cycle.** The current authorization's `record_digest` is an integrity digest over its serialized body. The evidence artifact cannot also include that full digest if the authorization contains a reference to the artifact digest. Define the proposed 28-key `candidate_authorization_digest` as the canonical digest of an explicit authorization-scope projection that excludes `corpus_separation_ref` and `record_digest`, but includes source revision, source digest, authorization ID, policy/scope, and operation roots. The reference remains included in the ordinary authorization record digest. The verifier checks both independently.

### Option E — external authorization-binding envelope, unchanged authorization shape

Leave the serialized pilot authorization unchanged, but require a separately issuer-authenticated, versioned `authorization_evidence_binding.v1` envelope. Its closed binding contains the exact existing authorization `record_digest`, a cycle-free authorization-scope digest, the evidence artifact ID/schema/content digest, candidate revision/source digest, operation roots, issuer/acceptance reference, expiry, and revocation reference. Each API receives a verifier-produced checked capability from that envelope; every CLI, coordinator, direct service, multi-source, report/receipt, and downstream preview entry must verify or re-check the capability against the current authorization and source before content access or side effects. Missing, stale, revoked, or conflicting bindings refuse. This avoids changing the serialized authorization shape, but creates a second persisted artifact plus capability propagation and renewal rules at every API. It is not the minimum reliable change for this repository's multiple direct entry points.

### Recommendation and compatibility condition

Prefer R, subject to an Owner choice and exact later grant. Version the serialized authorization shape and parser/schema together; retain the old shape only for explicitly synthetic legacy use. Real admission must not accept an unversioned record or treat omission as legacy real permission. No pilot-authorization schema currently exists in `schemas/vip_fvs/`; a new schema is a proposal, not a current schema edit. The exact paths for future work are listed in §8. A shared schema, new serialized field, or `PreviewAuthorization` extension is a separate explicit Owner decision.

## 3. A-7 — frozen corpus-universe evidence reference

The smallest acceptable evidence envelope is a set of versioned artifact references plus an independently verifiable acceptance record. It reuses the current run, inventory, split-allocation, policy/rights, and label primitives; it adds no global database or archive crawler.

Each artifact reference is a closed tuple:

`(artifact_id, schema_version, canonical_content_sha256, producer_id, acceptance_ref)`.

The proposed `corpus_universe.v1` envelope binds:

| Reference/claim | Required checks |
|---|---|
| `gate0_run_ref` | One frozen run identity and accepted run-manifest revision; every child artifact names this same run. |
| `inventory_ref` | Accepted inventory artifact/schema/digest and its complete revision universe, including the Owner-approved rule for included/excluded/not-observed rows. |
| `split_allocation_ref` | Accepted frozen split artifact/schema/digest and one allocation per eligible inventory relation component; excluded/not-observed inventory rows are accounted for under the Owner-approved inclusion rule. |
| `evaluation_membership_ref` and `development_membership_ref` | Exact revision-ID sets and counts derived from the same inventory and split; neither set may be inferred from only the candidate manifest. |
| `label_version_refs` | Non-empty typed references to the accepted Gate-0 evaluation label-version artifacts, not caller-entered strings. |
| `policy_rights_refs` | Exact policy/rights decisions, scope, expiry/status, issuer, and source-record references for the same run and memberships. |
| `completeness_claim` | Producer's explicit claim, producer identity, method/version, and declared universe/counts. A claim is not a verification result. |
| verifier result | Recomputed exact ID membership, role, counts, canonical digests, parent-child references, issuer acceptance and current revocation status. `VERIFIED_COMPLETE` is emitted only after every check succeeds. |

Required derivation follows the actual frozen split shape. First, verify the accepted inventory records and apply the Owner-approved eligibility rule, yielding the exact eligible Gate-0 revision-ID universe; explicitly account for excluded/not-observed inventory rows. Second, verify the frozen Gate-0 relation artifact binds that universe and recompute its revision-level connected components with the same component identity convention used by `src/gate0/split.py` (`opaque_id("component", tuple(sorted(component_revision_ids)))`). Third, verify every frozen split-allocation row's record digest, `split_version`, `relation_inventory_digest`, and `leakage_status=VALID`; join each recomputed component ID to exactly one allocation row, then assign every revision in that component the row's `EVALUATION` or `DEVELOPMENT` role. Reject duplicate, missing, unmatched, or extra allocation/component IDs and any component that crosses allocation roles. Finally derive exact role membership ID sets/counts and compare them byte-for-byte/canonically with the accepted evaluation/development membership artifacts. The split rows allocate components, not individual revisions; no direct per-revision allocation field is assumed. A-8's candidate-inclusive relation graph is a separate coverage check and cannot silently rewrite the frozen Gate-0 split.

Each eligible inventory revision must belong to exactly one computed Gate-0 relation component and therefore exactly one split allocation. The allocation-derived evaluation and development sets must be non-empty and disjoint; together they account for every eligible inventory revision, with every explicitly excluded or not-observed inventory row separately accounted for. Each membership artifact's exact IDs and count must reproduce from that derivation; the run, inventory, relation, allocation, rights, and labels all bind to the same frozen run. A well-shaped count, a declaration-only `AuthorizedLocalCorpus`, a digest over a partial list, or a valid `MultiSourceManifest` does not prove those invariants.

**Claimed completeness and verified completeness are separate fields/states.** No input field can set verified completeness. Missing artifacts, unresolved issuer, uncertain included/excluded semantics, count or ID mismatch, stale/revoked acceptance, or inconsistent parent reference yields `UNKNOWN`/refusal `CORPUS_SEPARATION_EVIDENCE_INCOMPLETE`; there is no empty-set success path.

The trust chain must authenticate the producer/issuer and the authoritative acceptance of the exact artifact bytes. Rights status must be valid for the intended local use and time. The Owner or explicitly designated artifact owner supplies the acceptance source; the verifier does not infer an issuer from a GitHub actor, commit signer, filename, or artifact author field.

## 4. A-8 — relation-coverage reference

The relation artifact is a versioned, provenance-bound assertion over a declared coverage universe, not an untrusted list of edges. It binds the two A-7 membership sets and the candidate identity to:

- a complete declared node universe containing every evaluation revision, every development revision, the candidate revision, and every declared intermediate relation node;
- exact covered-node IDs/count and a canonical digest; the verifier recomputes the Gate-0 set union and confirms the candidate is included;
- relation rows with typed endpoint IDs and relation kind, producer/source ID, method/version, input artifact references/digests, and the authority that attests the source was completely queried under that method;
- an issuer-authenticated coverage acceptance record, including explicit zero-edge coverage where there are no relations; and
- the frozen run, inventory, split, candidate revision, candidate authorization-scope digest, and expiry/revocation binding.

The verifier checks exact membership/coverage first, then computes connected components transitively over the accepted universe plus the declared intermediate nodes. A shared component between candidate and either Gate-0 set refuses with `CORPUS_SEPARATION_GROUP_COLLISION`. Missing nodes, unknown endpoint, omitted coverage, untrusted producer/input, wrong run/candidate, stale split, or unknown result refuses with `CORPUS_SEPARATION_RELATION_COVERAGE_UNVERIFIED`. An empty caller edge list is not evidence of complete zero-edge coverage.

Any changed parent digest, node universe, candidate revision/content digest, producer, method/version, policy or revocation status invalidates the old result. A newly discovered relation requires a fresh artifact and recomputation; never silently reuse a stale component result. If authoritative coverage is unavailable, status is `UNKNOWN` and real admission remains refused. No similarity/perceptual matching, source-media traversal, transformed-copy claim, or relation-source creation is authorized here.

### Producer → verifier → consumer and trust assumptions

| Stage | Artifact/operation | Trust assumption (must be separately verified) |
|---|---|---|
| Gate-0 producer | Emits frozen run, inventory, split, membership, label, rights, and relation records | Producer identity and authority over these records must be established by the acceptance authority; an artifact's author field is not enough. |
| Versioned artifact bundle | Holds canonical metadata bytes and explicit parent/child references | A self-digest binds bytes only; the bundle cannot establish its own completeness or issuer authority. |
| Issuer/acceptance authority | Signed or otherwise Owner-approved acceptance record over canonical artifact digests, policy scope and revocation reference | Issuer identity and acceptance method are externally trusted; artifact self-digest is insufficient. |
| Local resolver/verifier | Resolves Option-R reference under approved root; validates digests, schema, signatures/acceptance, cross-links, counts, exact sets, candidate and graph closure | Code is only a verifier; `VERIFIED` is emitted only when the configured trust anchor verifies. |
| Candidate admission hook | Consumes verifier result before its first content read/snapshot/probe/model/FFmpeg/index/output operation | Hook is mandatory on every supported route and has exact spy-test coverage. |
| Receipt/report consumer | Persists a reference to the verified attestation and exact authorization/candidate scope | A report or receipt cannot manufacture or upgrade a verifier result. |

### Reference-only Owner request when real evidence is absent

No real evidence values are populated in this proposal. To unblock A-7/A-8 without reading media, the Owner must provide references or authorize their creation for: (1) frozen Gate-0 run ID/manifest digest; (2) accepted inventory and split-allocation IDs/schema versions/digests; (3) exact eval/dev membership IDs/counts; (4) label-version IDs/digests; (5) rights/policy artifact references and current status; (6) issuer identity, trust-anchor/acceptance record and revocation source; (7) relation-source artifact ID/digest, complete coverage universe, producer, method/version, acceptance record and completeness criteria; (8) candidate revision and authorized source digest/scope binding; and (9) accountable owner for each artifact and acceptance decision. These are metadata references only; no protected source path or media bytes are requested here.

If any item does not exist, the value is `NOT_OBSERVED`; the Owner must decide whether to authorize a narrowly scoped metadata artifact contract and its producer. Any eventual fixture examples must label every record `SYNTHETIC_ONLY / NOT_REAL_AUTHORITY` and must never be copied into the real-evidence request as actual values.

## 5. A-3 typed candidate reference and the 28-key attestation

The candidate is not identified by locator or a caller exclusion list. Its proposed typed binding consists of:

1. `candidate_revision_id`: the non-empty stable revision identity in the accepted authorization, distinct from a digest;
2. `candidate_source_sha256`: the digest authorized by that same record and re-confirmed only at the later permitted local capture boundary;
3. `corpus_role`: verifier-assigned closed value `GATE3_PILOT_CANDIDATE`; callers cannot choose a weaker role;
4. `candidate_authorization_digest`: the cycle-free authorization-scope projection defined in §2; and
5. `excluded_label_versions`: exact typed references/digests derived from the verified A-7 label artifacts, not strings supplied as declarations.

This binding is valid only when A-6 resolves the reference and A-7/A-8 verify the referenced set and relation evidence. Before permitted capture, use identity and digest claims from the trusted authorization/evidence envelope; do not open candidate content to decide whether it is allowed. After the check, capture may hash bytes and must refuse if the current bytes differ before snapshot acceptance, model use, FFmpeg, or indexing.

The existing **28-key proposed projection** remains 28 top-level keys; no count expansion is needed. Its keys and trust/data source are:

| # | Key | Proposed source/meaning; not an authority claim by itself |
|---:|---|---|
| 1 | `schema_version` | Closed proposed attestation version. |
| 2 | `corpus_id` | ID from the issuer-accepted Gate-3 candidate corpus envelope. |
| 3 | `corpus_role` | Verifier-assigned `GATE3_PILOT_CANDIDATE`. |
| 4 | `excluded_corpus_ids` | Exact Gate-0 eval/dev corpus IDs derived from accepted A-7 refs. |
| 5 | `excluded_label_versions` | Typed Gate-0 evaluation label artifact references from A-7. |
| 6 | `gate0_eval_manifest_digest` | Canonical digest of the accepted evaluation membership artifact. |
| 7 | `gate0_dev_manifest_digest` | Canonical digest of the accepted development membership artifact. |
| 8 | `gate0_inventory_digest` | Accepted complete inventory artifact digest. |
| 9 | `gate0_split_allocation_digest` | Accepted frozen split-allocation artifact digest. |
| 10 | `gate0_eval_relation_digest` | Accepted relation-coverage input digest for the eval nodes. |
| 11 | `gate0_dev_relation_digest` | Accepted relation-coverage input digest for the dev nodes. |
| 12 | `gate0_label_version_digest` | Accepted label-version binding root digest. |
| 13 | `source_authority_refs` | Typed issuer, rights, policy, acceptance, run and relation references; each must resolve and verify. |
| 14 | `candidate_source_sha256` | Authorized digest claim, later rechecked at the permitted source-capture boundary. |
| 15 | `candidate_revision_id` | Authorization-bound stable revision ID. |
| 16 | `candidate_authorization_digest` | Canonical scope projection excluding ref/self-digest to avoid the cycle described in §2. |
| 17 | `candidate_relation_manifest_digest` | Accepted complete relation artifact digest bound to the candidate. |
| 18 | `candidate_relation_coverage` | Closed object containing the declared universe digest/count, claimed coverage status, method/version reference, and verifier-derived coverage status. Only declared/input fields enter the deterministic-input projection. |
| 19 | `digest_intersection` | Computed exact-byte intersection over verified full membership sets. |
| 20 | `relation_component_intersection` | Computed transitive component intersection over accepted complete graph. |
| 21 | `byte_disjoint_status` | `VERIFIED_DISJOINT` only when exact trusted sets were complete and intersection empty. |
| 22 | `declared_relations_status` | No cross-set component only after accepted graph completeness and closure checks. |
| 23 | `authenticity_status` | `VERIFIED` only after external issuer/acceptance verification; otherwise `NOT_OBSERVED`. |
| 24 | `transform_equivalence_status` | `NOT_OBSERVED` absent a separately adopted, measured method. |
| 25 | `judgment_separation_status` | `NOT_OBSERVED` absent the separate A-9 consumer rule and trusted provenance. |
| 26 | `checked_at` | Runtime observation time; not part of stable input identity. |
| 27 | `deterministic_input_digest` | Canonical digest of input projection: keys 1–17 plus only `candidate_relation_coverage.{declared_universe_digest,declared_node_count,claimed_coverage_status,method_ref}` from key 18; exclude key 18's `verified_coverage_status`, keys 19–25, `checked_at`, and keys 27–28. |
| 28 | `attestation_digest` | Canonical digest of the whole object with this key omitted; integrity, not issuer authenticity. |

The projection and all 36 cases, 11 refusal codes, and 28 keys remain proposed and unimplemented. Preserve the repository evidence classes `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`; `NOT_OBSERVED` is a status. `checked_at` and any verifier-derived coverage/result status change full bytes and `attestation_digest`, while equal fixed input fields keep the deterministic-input projection stable. No timestamp or attestation status upgrades unmeasured transformation equivalence or judgment isolation.

## 6. A-9 — persisted-gold provenance at consumption

### Current path and alternatives

`src/gate0/labels.py::build_gold_events` constructs rows; `_stage_label` persists `gold_events.jsonl`; `src/gate0/execution.py::_stage_evaluate` reloads each row's `payload` and calls `src/gate0/evaluation.py::evaluate(..., gold_events=gold)`. The public `evaluate` API is called directly from `tests/gate0/unit/test_metrics_decision.py` and therefore is an alternate trusted boundary, not safely covered by the CLI choke point alone. The current gold schema's `origin` is a rational time coordinate and carries no producer provenance. No existing consumer-boundary rule authenticates Gate-0 versus Gate-3 origin.

| Alternative | Shape | Tradeoff |
|---|---|---|
| **A. Versioned external sidecar/envelope (recommended)** | Separate `gold_provenance.v1.json` binds SHA-256 of the exact persisted `gold_events.jsonl` bytes, its label-version digest, `dataset_role`, producer/issuer, issuance/acceptance reference and schema version. Gate-0 issuer authenticity is checked against an Owner-approved trust anchor. | Avoids editing frozen `schemas/gate0/gold_events.json`; requires separate sidecar creation and exact file binding. |
| **B. In-record provenance/schema evolution** | Version the persisted gold record or file-level envelope to carry a provenance reference, role and label-version binding, then authenticate at consumption. | More direct serialization but changes the frozen Gate-0 schema/producer/fixtures; separately gated and not the least disruptive option. |

Recommend A, conditional on the Gate-0 contract owner. Immediately before metric evaluation, hash the exact bytes of `gold_events.jsonl`, resolve and authenticate the sidecar, verify its label-version digest against the persisted rows and Gate-0 run manifest, require `dataset_role=GATE0_EVALUATION`, and refuse missing, malformed, untrusted, expired/revoked, mismatched, ambiguous or `GATE3_EDITORIAL` provenance. The checked provenance is a typed capability passed to `evaluate`; direct callers must present the same verifier-produced capability. A caller-created shape-only object or structurally valid `gold_event` row is insufficient. No direct `evaluate` call may omit the capability after separate A-9 adoption. This protects against accidental alternate-path bypass within the trusted process; it is not a sandbox against malicious Python code importing private constructors.

Adversarial synthetic coverage must create structurally valid Gate-3 judgments satisfying the current gold row shape, pass those rows through the persisted-gold load/evaluate call sequence, and prove refusal occurs for the provenance role before metrics are emitted. Also test absent sidecar, tampered payload bytes, label-version mismatch, invalid/revoked issuer, Gate-0 accepted sidecar, direct `evaluate` without capability, and alternate API calls. A schema/type mismatch alone is not a passing case. Preserve `origin` as temporal coordinate. The entire A-9 sequence is gated by the Gate-0 contract owner and separate exact path grant; this Goal changes no Gate-0 code, tests, schemas, or fixtures.

## 7. A-1 hook/call-path map and future path effects

The following routes were verified in the current PR worktree source. “Before read” is specifically candidate **content** read; `Path.is_file()`/existence checks are metadata observations. `SourceSnapshotStore.capture` and `_digest_file` are content reads. The check must complete before candidate hashing, snapshot acceptance, probe/decode, model use, FFmpeg, indexing, or writes. A direct caller that has already constructed a runtime or snapshot cannot be credited with a pre-construction or pre-capture guarantee by the callee.

| Entry boundary and evidence | Current ordering/caveat | Future admission and focused spy boundary |
|---|---|---|
| CLI `index-local`: `cli.py::_product_runtime(index_operation=True)` → `SourceSnapshotStore.capture` → `_real_runtime` → `coordinator.index_local_source` (`cli.py` around 603–686, 810–842) | Current CLI checks authorization and captures before model open. Coordinator repeats authorization but receives a prebuilt runtime/snapshot. | Add verifier before capture; assert refusal means zero content read/snapshot/model/FFmpeg/index/write calls. |
| CLI `prepare-real`: `cli.py::_prepare_real` → authorization → capture → `_real_runtime` → `prepare_real_source` (`cli.py` around 709–764) | Current route has an authorization/snapshot boundary before model open. | Add corpus verifier before capture and preserve exact receipt/reference through service; spy each boundary. |
| CLI `run` / `coordinator.run_vertical_slice` (`cli.py` around 887–934; `coordinator.py::run_vertical_slice` around 574–662) | Real-mode authorization runs before snapshot; runtime is built after capture. This is independently callable apart from CLI. | Gate the public coordinator API too. Refusal must precede capture and runtime factory; test both direct API and CLI. |
| Direct `coordinator.index_local_source` (`coordinator.py` around 111–180) | Accepts runtime and optional preverified snapshot; authorization runs before a snapshot it creates, but runtime was supplied by caller. | Require checked admission before capture/index; guarantee only before service processing, not the caller's runtime construction. Preverified snapshot requires matching verifier capability and exact binding; caller-side earlier reads remain outside this guarantee. |
| Direct `real_source_service.prepare_real_source` (`real_source_service.py::prepare_real_source` around 453–535) | Accepts a prebuilt runtime and optional preverified snapshot; checks auth before capture when it owns capture, then probes/indexes/writes. It cannot prove caller did not load runtime or create snapshot first. | Require verifier result bound to auth/source and (for preverified snapshots) a checked capture receipt; refuse mismatches before probe, retrieval, or output/index writes. Do not claim pre-load/pre-caller-read guarantee. |
| Direct multi-source `index_multi_source_manifest` (`multi_source_index.py::index_multi_source_manifest` around 81–170) | Calls `authorize_source` per entry then reads each source and indexes it; failure rows may coexist with successful entries. It has no current cross-Gate admission and is callable without CLI. | Add one batch-wide A-7/A-8 check before any entry content read or index write, then exact per-entry auth/digest checks. Any batch collision/incomplete evidence refuses atomically; no per-entry partial admission. |
| Multi-source reconciliation/recovery (`multi_source_lifecycle.py::reconcile_multi_source_index`; `multi_source_recovery.py` resume path) | Reachable writers call the one-entry `index_multi_source_manifest` seam from a sequence of planned operations. | Gate the entire current manifest before its first index or removal side effect; test no partial current-generation updates on any member refusal. |
| CLI `preview-real` (`cli.py::_preview_real` around 38–89; `local_preview.py::LocalPreviewAdapter.render_preview`; `real_preview_receipt.py`) | This downstream path consumes plan + separate `PreviewAuthorization` and reads/probes/renders source; current type does not inherit `PilotAuthorization.corpus_separation_ref`. A prior receipt chain is not mechanically required at this call boundary. | Before source probe/FFmpeg, require either a typed cross-Gate ref in the preview authorization or an authenticated, plan/source-bound checked admission capability propagated from the preparation receipt. Choosing/copying that shared field is an explicit A-1/A-6 Owner decision. Add exact preview spy tests. |
| Report/receipt creation (`real_receipt.py::build_preparation_receipt`/`save_real_receipt`; `pilot_report.py::build_pilot_report`) | Preparation receipt is written after processing and can carry source/auth references. `build_pilot_report` is explicitly synthetic-only; it is not a real attestation writer. | The verifier is the sole builder of the proposed 28-key attestation. Link its digest/ref into a versioned preparation receipt only after admission; do not treat report serialization as an admission gate. A future receipt schema version is separately granted. |

The current `query-local`/`query-multi` commands consume existing indexes and do not ingest a new candidate source; `query-multi`'s manifest is a retrieval binding, not new source-use permission. `resume-real` consumes a sealed bundle/decision and does not introduce a new candidate capture; if a future resume path re-reads source media, it must be separately added to this table before implementation. This map is not permission to bypass any authorization route.

### Output-root and order contract

Bind `source_snapshot_root`, `index_root`, `run_dir`, `output_root`, and any real receipt/attestation destination to the accepted authorization and policy. Resolve roots before writes; reject symlink/path traversal or alias escape; refuse a destination equal to or inside protected Gate-0 corpus, label, relation, policy or acceptance-artifact roots. Check the entire multi-source batch before any write. Do not create directories, open candidate bytes, or emit a pass-shaped attestation until the gate succeeds. Post-gate candidate capture rehashes exact bytes and compares the authorization digest before accepting the snapshot. Existing checks are source evidence only; these proposed cross-Gate checks are not implemented.

## 8. Proposed test-to-task and path manifest (not an approved plan)

### Proposed 36-case assignment

The existing 36 numbers and 11 refusal codes are retained. The only necessary matrix clarification is expanding cases 26–28 to the newly verified multi-source and preview routes; this does not add, remove, or count a case as executed.

| Cases | Future component / test target | Notes |
|---|---|---|
| 1–23, 29–36 | Pure metadata/parser/coverage/graph/attestation tests in `tests/vip_fvs/unit/test_corpus_separation.py`; authorization reference parsing in `tests/vip_fvs/unit/test_pilot_authorization.py` | 22–23 pin deterministic projection versus runtime timestamp. 29–32 verify exact A-7 chain and trust. 33–35 verify A-8 coverage/staleness. 36 verifies digest tampering then distinct issuer verification. |
| 24 | Separately authorized Gate-0 provenance tests; proposed new `tests/gate0/unit/test_gold_provenance.py` plus exact grants for any changed existing consumer tests | A-9 only; not runnable under Goal 5 or the G3-only synthetic grant. |
| 25 | Pure root resolver/path tests in `test_corpus_separation.py`, plus authorized hook writer tests | Assert path/alias refusal before directory creation or output. |
| 26 | Spy refusal ordering across every entry in §7 | All counters for source content, snapshot, probe, model, FFmpeg, index, report/attestation and writes remain zero. |
| 27 | CLI/coordinator/direct-service/multi-source/reconcile/recovery/preview route integration tests | CLI prepare and index; direct `run_vertical_slice`, `index_local_source`, `prepare_real_source`; batch `index_multi_source_manifest`; `reconcile_multi_source_index`/recovery; `preview-real` with bound plan/source evidence. Prebuilt runtime/caller-created snapshot makes no earlier caller guarantee. |
| 28 | Post-authorization digest-change tests in source snapshot, direct multi-source, and preview boundaries | Changed bytes refuse before accepted snapshot/index/render; no stale pass-shaped receipt. |

**Coverage gap and consequence:** the original 36-case matrix named the CLI and direct service/coordinator seams but omitted direct multi-source indexing/reconciliation/recovery and did not prove downstream `preview-real` consumed a separation reference. Cases 26–28 now cover those existing routes without changing the count. If a route cannot be given the exact future exclusive paths or a ref carried end-to-end, real admission remains blocked. No synthetic test result is claimed.

### Proposed exact exclusive path ownership

All paths below are **future proposals**. None is writable in Goal 5. Every schema/serialized shared-surface change and Gate-0 path requires its own explicit Owner decision/grant.

| Future owner | Proposed exclusive paths | Surface and tests |
|---|---|---|
| Corpus contract owner / one serialized writer | New `schemas/vip_fvs/corpus_separation_ref.v1.json`; new `schemas/vip_fvs/corpus_separation_evidence.v1.json`; new `src/vip_fvs/corpus_separation.py`; new `tests/vip_fvs/unit/test_corpus_separation.py` | Pure typed metadata parser, root resolver, provenance verifier, exact set/graph calculation, and attestation builder. Artifact schema paths are proposals, not current files. |
| Authorization owner / same writer as auth serialization | `src/vip_fvs/pilot_authorization.py`; `tests/vip_fvs/unit/test_pilot_authorization.py`; new `schemas/vip_fvs/pilot_authorization.v2.json` if JSON schema is approved | Versioned Option-R field, legacy synthetic parsing, real-mode mandatory rule. No current pilot-authorization schema exists. |
| One shared Gate-3 admission integration writer | `src/vip_fvs/cli.py`; `src/vip_fvs/coordinator.py`; `src/vip_fvs/real_source_service.py`; `src/vip_fvs/multi_source_index.py`; `src/vip_fvs/multi_source_lifecycle.py`; `src/vip_fvs/multi_source_recovery.py`; `src/vip_fvs/local_preview.py` | All supported entry hooks, batch atomic preflight, and preview capability/ref propagation; overlapping hooks require one writer. |
| Gate-3 hook test owner (may parallelize only non-overlapping files after contracts are fixed) | Existing: `tests/vip_fvs/integration/test_cli_acceptance.py`, `test_real_source_prepare.py`, `test_real_preview_cli.py`, `test_product_index_query.py`, `test_multi_source_indexing.py`, `test_multi_source_lifecycle.py`, `test_multi_source_recovery.py`, `tests/vip_fvs/adversarial/test_real_cli_isolation.py`; existing `tests/vip_fvs/unit/test_coordinator.py`, `test_real_source_service.py` | Each exact path gets one owner; shared contract changes remain single-writer. Add focused functions only under explicit grant. The CLI-isolation file is owned here for all cross-route admission and preview spy cases. |
| Receipt/attestation writer | `src/vip_fvs/real_receipt.py`; `tests/vip_fvs/unit/test_real_receipt.py`; proposed new `schemas/vip_fvs/real_receipt.v3.json`; `src/vip_fvs/pilot_report.py`; `tests/vip_fvs/unit/test_pilot_report.py` | Persist only verifier-produced reference/digest; never claim the current synthetic-only report is a real gate. A schema version change needs separate Owner approval. |
| Preview receipt/link owner (if receipt path chosen) | `src/vip_fvs/real_preview_receipt.py`; `tests/vip_fvs/unit/test_real_preview_receipt.py`; proposed new `schemas/vip_fvs/real_preview_receipt.v2.json` | Only if Owner selects a preparation-receipt chain instead of an authorization-bound ref on preview. This alternative expands shared serialized scope; any CLI-isolation assertions stay with the Gate-3 hook test owner above. |
| Gate-0 contract owner — separate A-9 lane only | `src/gate0/labels.py`; `src/gate0/execution.py`; `src/gate0/evaluation.py`; new `schemas/gate0/gold_provenance.v1.json` (sidecar, subject to owner approval); new `tests/gate0/unit/test_gold_provenance.py`; existing `tests/gate0/unit/test_metrics_decision.py`; exact additional consumer tests named by that owner | Sidecar creation, verifier/capability, persisted load and all direct evaluation APIs. Do not change `schemas/gate0/gold_events.json` under this proposal. |

No two workers may own `cli.py`, coordinator/service hooks, the same schema, or the same test file concurrently. Gate-0 A-9 must not share an active writer with Gate-3 A-1/A-6 changes. Read-only reviewers may inspect a frozen candidate only.

## 9. Conditional dependency/authority sequence

This is a **PROPOSED / NOT AUTHORIZED** task outline, not a Superpowers-approved implementation plan. It becomes eligible only after the Owner approves the contracts and grants exact exclusive paths.

| Phase | Preconditions and TDD scope | Stop condition |
|---|---|---|
| **P0 — contract/grant closure** | Owner selects A-6 Option R or E; approves A-3 fields and exact A-7/A-8 reference/coverage vocabulary; approves the new versioned schemas (or explicitly excludes schema writes); confirms A-1 route set including multi-source and preview; issues exact path grants and one-writer owners. | Any unresolved shared surface means no source/test/schema writing. A-9 is separately gated. |
| **P1 — pure synthetic parser/verifier** | TDD new metadata types and parser against unmistakably synthetic fixtures, canonical bytes, accepted/untrusted issuer doubles, exact membership, relation closure, deterministic projection and refusal table. No file-backed candidate media, network, model, or provider. | `SYNTHETIC_BUILD_AUTHORIZED` only if the Owner's P0 grant covers these exact paths and tests pass; this alone says nothing about real evidence. |
| **P2 — A-1 admission wiring** | TDD every granted CLI/coordinator/direct-service/multi-source/preview hook. Spy that refusal precedes any candidate bytes, snapshots, model/FFmpeg, indexes, reports/attestations or output writes; verify batch-wide atomic rejection and alias handling. | If a route cannot carry/refetch a checked reference, keep that route disabled for real G3.2.1. No prebuilt runtime or external snapshot pre-construction claim. |
| **P3 — optional A-9 Gate-0 provenance** | Only after Gate-0 contract owner separately decides sidecar versus in-record shape and grants its exact Gate-0 paths. Test structurally valid Gate-3 judgments at persisted-gold loading and direct `evaluate`. | No Gate-0 source/schema/test change before that separate grant. No A-9 test included in P1/P2 acceptance. |
| **P4 — independent review and controlled integration** | Review exact immutable candidate, run only authorized focused checks, verify verifier/secret audit, push non-force to the existing execution branch, inspect new-head checks. Keep PR #231 draft. | No merge, WBS update, Gate promotion, or real-media execution. |

Later behavior changes must use Superpowers TDD: for each behavior, establish the pre-implementation failure on authorized synthetic code, implement the minimum, and prove focused green. Environment/import/collection failures are not behavioral RED and must not be misreported. The verification set is not the historical 92-test receipt and no full product suite is required for this documentation-only Goal.

## 10. Minimal Owner decision request

No A-1–A-9 decision is being asked again. The remaining new choices are:

1. **A-6/A-3 reference shape:** adopt Option R's closed `corpus_separation_ref.v1` and typed candidate/scope projection (recommended), or select Option E; decide whether the proposed versioned authorization and evidence JSON schemas may be created in a later Goal.
2. **A-7/A-8 artifact contract:** adopt the reference-only frozen-run/set/rights/label and complete-relation coverage envelope as the proposal for synthetic parser tests, or name the replacement fields/trust mechanism. This does not assert that real artifacts exist.
3. **A-1 route and preview binding:** approve the listed current entry paths for later exact path grants, especially `index_multi_source_manifest`/lifecycle/recovery and `preview-real`; for preview, choose a ref in `PreviewAuthorization` or a previously verified plan/source-bound preparation receipt. If neither path is approved, that route remains disabled for real G3.2.1.
4. **A-9 (Gate-0 owner separately):** choose external sidecar (recommended) or separately versioned in-record schema, approve the issuer/capability rule and exact future Gate-0 tests/paths. This decision is not needed to start P1/P2 G3 synthetic parser/hook work and cannot be inferred from this Goal.

### A-7/A-8 evidence still `NOT_OBSERVED`

No current permitted tracked record supplies an accepted frozen real run with exact eval+dev memberships and rights/label issuer trust, or an issuer-authenticated complete relation-coverage artifact spanning both sets and the candidate. The tracked semantic-closure fixtures are explicitly synthetic. Required reference-only Owner inputs are enumerated in §4. No protected archive, media bytes, or non-repository source was inspected to fill this gap.

## 11. Six-cycle refinement and review receipt

| Cycle | Review question | Final proposal disposition |
|---:|---|---|
| 1 — evidence/authority | Are all facts tied to current source behavior and are historical/synthetic/Owner records separated? | Yes for cited code/schema paths; real A-7/A-8 membership and trust remain `NOT_OBSERVED`; no Owner disposition is upgraded. |
| 2 — minimal interface/alternatives | Is there one small versioned reference shape and a real comparison of alternatives? | Option R recommended over E for A-6; sidecar A recommended over in-record evolution for A-9; rejected tradeoffs and conditions are stated. |
| 3 — safety/fail closed | Does missing, stale, incomplete, untrusted, mismatched or revoked evidence refuse? | Yes by proposed semantics; no self-digest or empty edge list proves authority or completeness. |
| 4 — call path/shared ownership | Are every reachable media/index/preview route and prebuilt-runtime limit visible? | CLI index/prepare/run, direct coordinator/service, multi-source lifecycle/recovery, preview-real, and receipt/report path mapped; shared hook writer and preview A-6 choice called out. |
| 5 — synthetic coverage/dependencies | Do 36/11/28 remain coherent and is A-9 isolated? | Counts retained; cases 26–28 gain only path scope; case 24 remains separately Gate-0 authorized. Proposed test-to-task/path manifest and P0–P4 order supplied. |
| 6 — reviewer correction/publication/Owner handoff | Does the final exact tree receive independent review and publication evidence? | The final Goal 5 proposal candidate tree `be56cae187ac28b21fb134a9ceffdfa6cd408153` received `PASS` from the read-only native reviewer in thread `01a17db7-e2b7-7c93-a0ca-39b45fec9a38`; its signed publication commit is `547ba860fd3c47b87133e4aee992db7e70dd4f5e`. The subsequent status-language correction received `PASS` on exact tree `c7956e73c629f29bfecba23ed15efc2bb0f1e64a` and was published as SSH-signed commit `afd115fe105d5c3c18ace8cc57f6b888fd49ffaf`; GitHub verified the signature and all eight Actions checks plus GitGuardian succeeded on that exact head. The PR description records those publication details. The older Goal 4 PASS on tree `2322b123…` is separate historical evidence. |

This six-cycle table records one refinement pass over the proposal, not six repeated review reports. The most important rejected shortcut is treating a self-digest/partial caller manifest or empty relation edge list as complete trusted evidence. Reconsider a shorter chain only if an Owner-accepted frozen artifact is found that independently binds both exact corpus sets, their rights/labels, complete relation coverage, issuer, and candidate scope.

## 12. Publication status

The prior native reviewer `PASS` and 9/9 GitHub checks on commit `7a7f3d7ac60c31035fa0ac3b956d21708bc223d8`, tree `2322b123743d4cb78a7cd100e210b4d482d9bd96`, apply only to that earlier generation. Goal 5's proposal candidate was independently reviewed `PASS` on exact tree `be56cae187ac28b21fb134a9ceffdfa6cd408153` and published as signed commit `547ba860fd3c47b87133e4aee992db7e70dd4f5e`; GitHub verified its signature and all eight Actions checks plus GitGuardian succeeded on that head. The reviewer ran no tests. The narrowly scoped status-language correction received `PASS` on exact tree `c7956e73c629f29bfecba23ed15efc2bb0f1e64a` and was published as SSH-signed commit `afd115fe105d5c3c18ace8cc57f6b888fd49ffaf`; GitHub verified its signature, all eight Actions checks, and GitGuardian on that exact head. The PR description records the review and publication handoff. PR #231 remains open and draft; no merge or canonical-main mutation is authorized.
