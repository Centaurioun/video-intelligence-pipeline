# H3-C02 locator contract transition impact reconciliation

Status: CONTRACT_TRANSITION_DESIGN_AWAITING_OWNER_APPROVAL

Task: H3-C02-LOCATOR-SEMANTICS-CANONICAL-CONTRACT-TRANSITION-IMPACT-RECONCILIATION

This is a proposal, not registry, Atlas, prompt, Frozen Core, product, or canonical-main authority. Only this unique run directory is writable. The specimen is proposed exact source bytes, not an activated contract. No execution plan or implementation is authorized by this document.

## Exact evidence and intent

The objective is to bind approved locator-observation semantics while preserving valid historical launches and avoiding unrelated packet churn. Analysis base: `d888ddbed37eada58bfdf041295f02afdef4d9fd`. Approved amendment branch: `codex/h3-c02-locator-observation-contract-amendment-20261004`; exact head: `a676167720d670dcf1f8c3b6cd890ec0d65cf21f`. Source: `docs/architecture/CANONICAL_CONTRACTS.md` at that head; new blob: `5d1baccec2576cce0a79b3fe3d94eda22f2dc4b6`. Old registry canonical fingerprint: `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`. Root resolved the amendment commit and path/blob with Git; the material canonical diff is one added locator paragraph, not a wholesale interface rewrite.

At turn start local main and origin/main both were `0f5b2c22965870578a4f57bd5fdcf84569c07a89`; the existing user checkout was on an unrelated repair branch with untracked work. It was preserved. Proposal branch is based on the requested controller base, not silently rebased onto canonical main. Inventory is authoritative only at this base, not a claim of live external task status.

## Full canonical consumer inventory

Exactly 23 H3 nodes consume the old canonical fingerprint. `inventory.json` carries exact state, candidate SHA, consumed pins, and current core paths for all H3 nodes. State and semantic impact are separate axes. VERIFY_READY means candidate awaiting verification; it is not proof of a currently running process. No canonical consumer is BUILDING, VERIFYING, REPAIRING, or STALE_IN_FLIGHT at this base.

| Consumer | Base state | Locator-semantic impact | Option A mismatch | Recommended immediate treatment |
|---|---|---|---|---|
| H3-A01 | VERIFIED | No changed locator operation; historical lineage | Yes | Preserve snapshot |
| H3-A02 | VERIFIED | No changed locator operation; parsed projection | Yes | Preserve snapshot |
| H3-A03 | VERIFY_READY | Unaffected signed-image materialization | Yes | Untouched |
| H3-A04 | READY | Unaffected same-flow association | Yes | Untouched |
| H3-A05 | PLANNED | Unaffected seal/capability surface | Yes | Untouched |
| H3-A06 | PLANNED | Unaffected privacy/seal consumption | Yes | Untouched |
| H3-A07 | PLANNED | Unaffected terminal/reference packaging | Yes | Untouched |
| H3-B01 | VERIFIED | Historical persistence/semantic-space baseline | Yes | Preserve snapshot |
| H3-C01 | VERIFIED | Historical source inventory; no retroactive change | Yes | Preserve snapshot; reconcile downstream use |
| H3-C05 | PLANNED | Direct locator projection/retrieval provenance | Yes | Scoped successor |
| H3-D01 | VERIFIED | Unaffected capability/envelope contracts | Yes | Preserve snapshot |
| H3-D02 | PLANNED | Opaque reference/query seams; no byte read | Yes | Untouched |
| H3-D03 | VERIFIED | Unaffected comparison/outcome accounting | Yes | Preserve snapshot |
| H3-D04 | VERIFIED | Unaffected benchmark artifact/control layer | Yes | Preserve snapshot |
| H3-D05 | PLANNED | Synthetic harness; no changed locator rule identified | Yes | Untouched |
| H3-E01 | VERIFY_READY | Direct MEASURED source-byte consumption | Yes | Separate owner-scoped reconciliation required |
| H3-E03 | DIRTY_BY_CONTRACT_DELTA | Carries sealed provenance; no source-byte read | Exempt while dirty | Preserve existing dirty cause |
| H3-F01 | VERIFIED | Unaffected preregistration/measurement-record schemas | Yes | Preserve snapshot |
| H3-F02 | PLANNED | Inherited C04 fixture/recovery effects, not own locator semantics | Yes | Future exact-dependency overlay check |
| H3-F03 | PLANNED | Inherited workload evidence, no locator operation | Yes | Future exact-dependency overlay check |
| H3-G01 | PLANNED | Integration analysis consumes exact downstream heads | Yes | Future matrix records scoped delta |
| H3-G02 | PLANNED | Integration consumes G01 matrix | Yes | Future exact-dependency check |
| H3-G03 | PLANNED | Readiness receipt consumes integration evidence | Yes | Future exact-dependency check |

Historical VERIFIED consumers: A01, A02, B01, C01, D01, D03, D04, F01 (8). Active/ready packet states: A03, E01 (VERIFY_READY), A04 (READY). Dirty: E03 (1). Planned: A05, A06, A07, C05, D02, D05, F02, F03, G01, G02, G03 (11). No historical result is a proof of new locator semantics.

Additional affected noncanonical consumers: C02 VERIFY_READY, C03 DIRTY_BY_CONTRACT_DELTA, C04 PLANNED. Their Atlas consumed lists do not include canonical_contracts. C02 core v1.0.1 nevertheless reads the pinned canonical document and checks path/digest before indexing. C03 lifecycle reconciliation and C04 replay/journal inherit the locator meaning. E04/E05 PLANNED are further direct source-byte users outside this C-chain scope: E04 core lines 21–26 hashes around render, E05 lines 21–24 remeasures named sources. E01 current v1.0.1 lines 21–26 hashes around measurement. The amendment rejects path hashing followed by a mutable-path reopen as MEASURED byte proof. These are contract-impact findings, not runtime defect certification; inspect exact implementation/snapshot flow in separately authorized tasks. E01 candidate metadata names v1.0.0 while the current ref is v1.0.1, another reconciliation check.

## Alternatives and verifier evidence

`probe.py` uses the real base verifier with JSON loads intercepted in memory. It edits no shared file. `probe-results.json` is reproducible with the existing Python runtime and PYTHONPATH=src:.; baseline passes with prompt metadata required.

**A — global canonical transition: reject for this scope.** Advancing both embedded registry and provenance to the full new blob, retaining consumer snapshots, gives exactly 22 `contract fingerprint mismatch` errors: all 23 table entries except already-dirty E03. A provenance-only/embedded-only transition additionally fails registry agreement. Historical VERIFIED consumers have no blanket exemption. `--historical-launch-pack` changes saved packet checking; main() still calls current verify_atlas first. It does not repair the current registry mismatch. The self-transition exemption requires the consumer to produce that same contract at its exact registered candidate blob; these consumers did not produce the canonical amendment. The persistent indexer ledger exception covers only its designated B01/B02 indexer transitions. Keeping every canonical consumer dirty could silence mismatch checks but would falsely invalidate historical work and churn 23 packets, still not bind C02/C03/C04. Rewriting consumed pins/core hashes for historical candidates would falsify launch snapshots. A legitimate global promotion needs separately authorized historical tooling plus reconciliation of every consumer; it is not minimal here.

**B — additive scoped contract: recommend.** Keep the old canonical ID pinned. Add an immutable semantic ID consumed by the exact C-chain. Preserve the approved canonical amendment as authority/provenance for this semantic supplement, not as a secretly advanced global Atlas pin. In-memory additive registry/provenance simulation returns zero errors without changing old consumers. This proves compatibility of the additive registry mechanism, not implementation readiness or actual source-provenance verification. The exact proposed source blob is independently Git-hashed below. Global canonical interpretation cannot silently switch at launch: affected cores must explicitly consume the old baseline plus the approved scoped supplement and cite immutable revisions. The supplement overrides only locator-observation/verified-byte semantics; all other canonical provisions remain as before.

**C — versioned canonical ledger: excessive now.** An ordered ledger is justified if multiple authoritative canonical generations must coexist under one active ID with history-aware integration. The existing ledger is hard-bound to persistent_index_indexer, its fixed path/genesis/history and producers. A second/generalized ledger needs schemas, verifier/preflight support, historical-launch tests, edge authority and rollback validation. It cannot be activated by adding rows to the existing ledger. Consider this only for a future owner-approved global canonical epoch; do not pay that cost to bind one narrow paragraph.

**D — new canonical pin in core without registry transition: reject.** C05 core-only replacement gives `prompt consumed_contracts mismatch for H3-C05`. Core and node replacement with old registry gives `contract fingerprint mismatch for H3-C05: canonical_contracts`. Extended probes use all four exact current cores: core-only changes fail metadata agreement for C02/C03/C04/C05. Updating core and node fails the registry check for C02/C04/C05. C03 core+node can pass while DIRTY because the mismatch is exempt there; changing that simulated C03 to READY produces the expected canonical fingerprint mismatch. This is quarantine tolerance, not an accepted transition. Marking a node dirty is an interim quarantine, not coherent READY state or launch authority. No recommendation permits a core/node/registry disagreement.

## Recommended contract identity and provenance

Exact stable ID: `locator_source_observation_semantics_v1`. This names the normative surface rather than a controller task or temporary milestone. Do not call it canonical_contracts_v2: that implies global replacement.

- Existing canonical ID: old and retained active fingerprint `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`. New canonical design evidence blob `5d1baccec2576cce0a79b3fe3d94eda22f2dc4b6` remains bound to approved amendment head/path.
- Scoped ID old fingerprint: ABSENT (additive genesis, not a transition from the old canonical blob).
- Scoped ID proposed new fingerprint: `8dcbaaff709457652c9bc46ccf627f3854ae4f66` (Git blob hash of exact `scoped-contract-specimen.md` bytes). The specimen contains a title and the approved locator paragraph verbatim; no new normative behavior is added.
- Proposed authoritative source path after approval: `docs/architecture/LOCATOR_SOURCE_OBSERVATION_SEMANTICS_V1.md`, byte-identical to specimen. The implementation task must first commit it and resolve an immutable source commit. Registry provenance then uses kind GIT_BLOB, source `docs/architecture/LOCATOR_SOURCE_OBSERVATION_SEMANTICS_V1.md@<resolved-source-commit>` and that exact blob. The future commit cannot truthfully be named before it exists. Commit resolution is a mandatory binding step, not permission to use @main or a floating branch.
- Existing specimen source now: this run directory at the proposal commit. It is design evidence only. No new registry entry exists in this task.
- Owner must approve both activation and scoped precedence, including retaining old canonical pin; amendment approval alone does not authorize controller mutation.

## Exact mutation envelope proposed for a later approved controller task

Immediate activation set is exactly C02/C03/C04/C05. Add the scoped pin to each node and successor core, retaining every other consumed contract at its currently valid fingerprint unless an independently recorded implementation delta requires change. C05 retains its old canonical baseline too. Direct semantic risk set additionally includes E01/E04/E05; none may claim conformance to the new semantics without a separate exact-head source-byte review. Request separate owner authority to add the same scoped ID and successors to E01/E04/E05 if that review confirms the contract gap. Do not certify these nodes as unaffected or silently expand this task to rewrite them.

Immediate nodes left byte-identical: every H3 node except C02/C03/C04/C05. Exact list: A01–A07, B01–B05, C01, D01–D05, E01–E05, F01–F03, G01–G03. E01/E04/E05 are deferred affected nodes, not semantically unaffected nodes. E03 retains its original dirty state/cause. F/G nodes do not need new Frozen Cores merely because exact dependency heads change; reconcile launch overlays/matrix later. If concrete semantic wording or consumed-contract deltas are found there, expand only via documented owner authority. All historical candidate records, launch overlays/packs and verification evidence remain immutable.

Frozen Core successors: propose C02 v1.0.2, C03 v1.0.2, C04 v1.0.1, C05 v1.0.3 relative to current refs. At execution time detect version collisions and reserve an unused monotonically advancing version without overwriting any existing bytes. Each successor adds the scoped ID/source/read scope, T_obs projection meaning, later-use fail-closed digest checks, same-consumed-byte requirement where it actually reads media, and meaningful verification hooks. C03/C04 must not make replay or a journal entry proof that bytes currently exist at a path. C05 remains MATCHED/nonbinding/read-only and does not upgrade locator metadata to MEASURED evidence or silently require media opening at query time. Core JSON and Markdown hashes, Atlas consumed lists and prompt index must agree atomically in a reviewed controller commit. This task changes none of them.

### C03 prepared v1.0.1 V3 interaction

Task13 reconciliation already corrected Atlas C03 indexer pin to V3 `8400a3fb52945a539995b041f72f1c1370f64d40`. Prepared v1.0.1 SHA256 is `61aa884a93da76f702043bc3a4d15641e460fbde354d483fea6a58c1d96213f2`. Its core JSON SHA256 is `ed056478c18ba7f53d30b2ebd2b22128a8b53868bee864aed2043dc4dab15bb4`. Node remains DIRTY, candidate null, no launch/readiness claimed. Preserve v1.0.0/v1.0.1 bytes and Task11 indexer ledger. Derive v1.0.2 from prepared v1.0.1, retaining V3 and adding the scoped semantics. The earlier blocked preparation receipt is historical; the subsequent reconciliation closed the metadata mismatch. Do not regress to V1 or treat locator semantics as a reason to redo the indexer ledger. If C02 Milestone2 changes indexer code, require a separate exact produced-blob/registry/ledger reconciliation before C03 can consume that new result; this proposal does not pre-authorize arbitrary V4.

## Shared writer sequence and milestone sequencing

This sequence is proposed, not executed:

1. Owner approves Option B activation set, exact source bytes, precedence, immutable history and separate E boundary. Fetch/compare controller head with analysis base; inventory any changed nodes, cores or registry and stop on contradictory authority.
2. One controller holds serialized shared-write ownership. Reserve only C02–C05 packet mutation domain; record current in-flight launch identities. Keep unrelated BUILD/VERIFY running where ownership permits. Already running affected packets become STALE_IN_FLIGHT and their later success non-integrable; nonrunning affected packets become DIRTY_BY_CONTRACT_DELTA. At this base C02 VERIFY_READY -> DIRTY; C03 stays DIRTY with another reason; C04/C05 PLANNED -> DIRTY. Do not rewrite C02 historical candidate's consumed snapshot. Preserve/quarantine it under the existing transition/generation record conventions and require a new candidate bound to the successor core.
3. Commit scoped source bytes on an authorized execution branch; resolve exact source commit/path/blob. Validate byte identity against approved specimen and amendment paragraph. This staging/source-only commit is not launchable activation.
4. In one coherent controller commit add scoped registry and provenance entries, bind C02–C05 consumed metadata and successor core hashes/index, persist dirty/stale dispositions and preserve historical generation records. Validate registry agreement, prompt metadata, candidate snapshot transitions, authority and preflight. No transient inconsistent state is dispatchable.
5. Generate exact reconciled overlays only after these gates pass. Roll forward each node to READY only when its existing DAG dependencies, authority, ownership, Problems and lease checks are satisfied; semantic activation alone is not READY.
6. C02 Milestone2 reconciles ingestion observation/duplicate-byte reuse/private verified snapshot consumption with exact engine dependencies, synthetic adversarial coverage and feature review. Prior C02 success cannot certify the new contract. C03 Milestone2 follows exact C02 HARD_BUILD plus B02/V3, observes lifecycle add/change/remove as last-location projections, and preserves occurrences/source media. C04 Milestone2 follows exact C03 plan for restart/replay with fresh later-byte verification wherever byte use occurs. C05 Milestone2 follows exact C04 and B05 for provenance-rich MATCHED nonbinding query results. Asynchronous VERIFY proceeds independently unless a real HARD_VERIFY edge requires it; do not impose a whole-portfolio barrier or override existing hard edges.
7. Record shared path changes (notably real_source_service/indexer/storage) and exact produced source contracts before descendants integrate. Reconcile F02/F03 and G01/G02/G03 dependency generations at launch/convergence, not via global canonical invalidation. Separately authorize and resolve E01/E04/E05 same-byte review before a cross-system amended-semantics readiness claim.
8. Checkpoint only authorized controller work after fresh verifier/secret checks and non-force execution-branch push. Canonical main integration remains a separate owner action.

## Rollback and reconsideration

Before dispatch, failed source identity, core/node/registry disagreement or unreviewed affected-path overlap prevents activation; retain historical source/core generations and restore last coherent controller generation through a reviewed forward commit, never reset/force-push or edit history. Once a scoped generation has launched, do not delete its ID or redefine its blob; quarantine stale work, retain recorded launch fingerprints, and introduce an explicitly approved immutable successor if semantics change. Partial registry/core updates are never a rollback strategy.

Reconsider if the owner demands global canonical promotion; more direct byte-consuming nodes are found; E reconciliation contradicts the scoped surface; amendment paragraph differs from the approved blob; C02 changes indexer beyond the current V3 ledger; current controller head/ownership/version differs materially; verifier/preflight cannot retain historical candidates coherently; or a bounded remediation family fails three confirmed generations. Park only affected descendants. Protected/archive/provider/production/Gate authority remains separate.

## Review and verification requirements

An independent GPT-6 Luna medium reviewer must challenge unnecessary global invalidation, omitted affected E consumers, frozen-history rewriting, invalid core/registry pins and premature C03 readiness. Root must resolve important findings before pushing this proposal. Reproducible probes establish verifier behavior; they are not product tests or runtime same-byte proof. Final receipt records actual checks and remote branch equality. Owner decision remains required to activate the proposed architecture.

Independent design review at `644486a949e133e6852d9262e1ffef6fb5055cc8`: APPROVE WITH MEDIUM EVIDENCE QUALIFIER. Root resolved the qualifier by extending D probes to all four cores, including C03 DIRTY-versus-READY behavior. See review.md and probe-results.json. No blocking design defect reported.
