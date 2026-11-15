# VIP Source Selection, Provenance, and Manifest Authority Design

**Status:** proposed for Owner and contract-owner approval; no implementation authority
**Baseline:** canonical `main` at `527f972758b970be0debb1eb4ec429d341445891`
**Scope:** local source selection through eligibility for the existing multi-source index path. No authentic-media access or indexing is authorized by this design.

## 1. Problem and target workflow

Operators need to select a bounded set of local videos, establish the exact permissions for discovery and later processing, produce inventory-backed `SourceBinding` values and a canonical `MultiSourceManifest`, then invoke the existing indexing workflow. A path, filename, directory listing, digest, or manifest membership cannot establish source-use authority.

The intended lifecycle is:

`SELECTED → AWAITING_AUTHORITY → AUTHORIZED_FOR_DISCOVERY → INVENTORIED → MANIFEST_READY → ELIGIBLE_FOR_PROCESSING`

The last state is a checkable eligibility result, not a reusable permission. On each processing attempt, current PROCESS authority must be revalidated against the exact occurrence/revision set, purpose, artifact/model boundary, retention, expiry, revocation, and generation scope.

## 2. Current architecture and evidence

Current main contains `SourceBinding`, `SourceManifestEntry`, `MultiSourceManifest`, `inventory_source()`, `build_multi_source_manifest()`, manifest save/load, `index_multi_source_manifest()`, `retrieve_multi_source()`, `index-multi`, and `query-multi`. The multi-source index and query path are reusable. `build_multi_source_manifest()` validates `SourceBinding` and inventory digests; it does not itself grant PROCESS permission. `index_multi_source_manifest()` requires an explicit source-use callback, and the current CLI product path is synthetic-only.

The Gate-0 policy model distinguishes `DISCOVER` from `PROCESS`; `require_allow()` checks purpose, decision, effectiveness, revision scope, artifact type, provider/model boundary, retention, egress digest, revocation, and expiry. The current D-2 readiness record says there is no Owner-authored intake/loader for discovery authority; Gate-0 runtime records are policy-decision-point outputs. A `PolicyDecision` value is therefore a validated data shape, not proof of who issued it.

### Verified source-read ordering concern

`src/vip_fvs/source_adapter.py::inventory_source()` calls `Path.is_file()` and `Path.read_bytes()` to hash the path before calling `gate0.stages.inventory.inventory()`. `build_inventory()` is where `require_allow()` validates the discovery `PolicyDecision`. Thus the policy check occurs after a source read. The later refusal does not retroactively authorize that read. This is a **verified code-order defect** against `docs/architecture/CANONICAL_CONTRACTS.md` §5/§10, which requires discovery authorization to bind occurrence/locator/custody before first byte access.

The helper also accepts caller-supplied or derived logical IDs, uses a synthetic probe, and emits an inventory/custody-shaped record; those behaviors may be suitable for its synthetic fixture seam but do not establish authentic provenance or custody. Do not use it as a real-source operator path until the policy-order defect and provenance issuer boundary are resolved. The `index-multi` synthetic authorization path is not a real-source grant mechanism.

`retrieve_multi_source()` is verified to call the existing read-only `engine.query()` seam without touching source paths or media tools. Its interface does not accept a live policy decision, however. Thus source-media read absence is verified for that function, while authorization to read governed persisted rows/previews after expiry or revocation is **not observed** for a real-source workflow and remains a required policy boundary before such a workflow is enabled.

## 3. Alternatives and decision

| Option | Assessment | Decision |
|---|---|---|
| **A — Reuse Gate-0 policy/inventory contracts** | Reuses the right concepts and validation vocabulary. Current schemas/runtime support scope and use-time checks, but there is no proven operator-facing authenticated grant issuer/loader; `inventory_source()` reads first. | Use as the eventual enforcement substrate, after owner decision on authenticated grant issuance and a narrow read-order repair. |
| **B — Non-authoritative selection proposal, then separately issued authority** | Allows deterministic operator selection while storing only locator strings and operator-chosen ordering; proposal creation performs no traversal, `stat`, `resolve`, hash, probe, or media open. A trusted authority then issues discovery permission bound to the proposal's exact occurrence/locator/custody scope. | **Recommended.** It creates a useful preflight handoff without elevating selection into permission. It still requires an Owner-approved issuer/verification contract. |
| **C — New policy/authorization service** | Adds infrastructure beyond the demonstrated gap and is unnecessary if the current Gate-0 policy decision point can be given a bounded trusted intake. | Reject. Reopen only if the Owner-selected issuer cannot be represented/validated locally by the existing policy boundary. |
| **D — Path/hash-only manifest generator** | Cannot establish rights, custody, occurrence identity, or permission. Hashing itself is a protected read and cannot precede discovery authority. | Reject for real sources. A synthetic-only fixture helper remains separate and must not be mistaken for real provenance. |

The minimum architecture is B for candidate selection and A for later enforcement, with no new service. **The authorization issuer and authenticity verification remain an explicit design decision, not an implementation assumption.**

## 4. Authority chain and artifact contract

Every grant binds immutable identifiers and exact scope. Digests detect byte changes; they never identify an occurrence or prove rights. Equal bytes at two locations remain two occurrences with distinct occurrence IDs and custody contexts, may share a content ID after authorized comparison, and must retain separate revision IDs, locators, bindings, and manifest entries.

| Transition | Authority/input | Permitted I/O and validation | Output / refusal |
|---|---|---|---|
| Candidate selection | Operator; explicit bounded locator list, maximum count/size policy, local-only mode. | Selection proposal creation reads no candidate path and performs no traversal or metadata lookup. Normalize ordering of the supplied locator strings only; reject duplicates and malformed/out-of-bound locators. | Immutable proposal: proposal ID, ordered occurrence proposal IDs, exact locator strings, operator/session, creation time, limits, schema version, digest. `SELECTED`; no media identity claim. |
| Authorization for discovery | Owner-designated authority/issuer (identity/authentication method is unresolved); exact proposal plus rights/custody context, purpose, expiry, allowed discovery operations. | Validate grant authenticity, issuer, proposal digest, occurrence/locator/custody scope, local-only boundary, expiry/revocation, and operation set before any path metadata or byte access. Permit only the explicitly scoped `DISCOVER/HASH/PROBE`; no decode, embedding, provider egress, or index write. | Separate immutable grant and issuer evidence. `AUTHORIZED_FOR_DISCOVERY`; reject missing, unauthenticated, broader-than-requested, stale, expired, revoked, or partially mismatched batch grants before touching any source. |
| Inventory/provenance | Valid current discovery grant; proposal; local inventory tool. | Revalidate grant before each source operation and before every first read. Reject symlinks and path substitution; resolve only as explicitly scoped by approved policy, ensure regular file/no-follow semantics, then read/hash and probe locally. Check the grant's exact occurrence/locator/custody scope. Batch admission is all-or-nothing before the first source read. | Source occurrence/revision records, measured digest/byte count, stream/probe evidence, explicit custody reference, grant ID/digest, tool/attempt IDs. Revisions are new immutable records; changed bytes create a new revision. No fabricated custody state. |
| `SourceBinding` construction | Validated inventory records plus exact source revision/occurrence mapping. | Validate record envelopes/digests, unique occurrence/revision identities, exact locator binding, selected stream, custody reference, and grant lineage. Do not derive logical identity from filename or digest. | Binding references occurrence, revision, content ID, locator observation, digest, stream selection, inventory digest, and authority references. Refuse ambiguous or unbound records. |
| Canonical manifest | Exact validated bindings. | Reuse `build_multi_source_manifest()` and its canonical ordering/digest checks. Manifest is a point-in-time snapshot, not permission. Save atomically under the existing local artifact rules. | Immutable canonical manifest and digest; equal-content occurrences remain distinct entries. Refuse tampered/noncanonical entries and stale inventory bindings. |
| Eligibility for PROCESS / indexing | Separately issued effective PROCESS grant plus manifest and the existing synthetic/local index admission boundary. | Revalidate for every new indexing attempt before any media read, probe, decode, embed, or generation mutation. Bind exact manifest digest, occurrence/revision IDs, model/processor/semantic-space boundary, artifact/retention policy, local-only mode, expiry and revocation. One denied entry refuses the entire batch before any source read or index mutation. | Attempt receipt binds grant, manifest, generation, semantic-space identity, and artifacts. Expired/revoked authority blocks new indexing even if the manifest remains valid. No manifest-only or DISCOVER-to-PROCESS escalation. |
| Persistent generation / query | PROCESS-authorized indexing attempt for generation creation/update; query is a separately governed derived-artifact read. | Preserve existing index geometry and semantic-space contracts. Query uses only the persisted generation and manifest binding; it performs no source-media stat/read, hash, probe, decode, or re-embedding. Whether revocation/expiry also denies query/cache projection must follow the canonical policy contract and be enforced at query use time. | Existing generation and read-only ranked POINT results, source occurrence/revision attribution, source-native PTS/timebase, preview reference, and grant/policy references. Query never turns a POINT candidate into an interval/cut. |

### Required identity and artifact fields

The proposal may contain locator strings and operator-assigned stable occurrence proposal IDs, but must label them as **unverified proposals**. After authorization, the issuer's record binds the chosen occurrence IDs to exact locator observations and custody context. Inventory assigns/validates distinct logical revision IDs and content IDs under the existing identity contract. The content digest, byte count, selected stream index, probe reference, inventory digest, policy decision ID, grant digest, and manifest digest are separate fields with separate meanings.

Do not put media bytes, thumbnails, frame samples, or full private path inventories into Git or logs. Local artifacts use existing sensitivity/retention policy and are excluded from general telemetry. No network lookup is required.

## 5. Minimal operator interface (proposed, not current CLI)

The smallest safe CLI would have two stages and reuse existing indexing/query commands:

1. `vip-fvs source-select --locator <path> ... --output <selection.json>` writes a non-authoritative proposal from explicit locators. It does not enumerate directories or inspect the paths. It reports `AWAITING_AUTHORITY`.
2. An approved local issuer workflow supplies a discovery grant bound to that proposal. Only after issuer verification may `vip-fvs source-inventory --selection selection.json --discovery-grant grant.json ...` access the authorized files and emit inventory/bindings/manifest. This command is **not ready to implement** until grant issuance/authentication is approved.
3. The operator separately obtains a PROCESS grant bound to the manifest and selected model/space/retention boundary. Existing `index-multi` remains synthetic-only; any real-source indexing command/use must be separately authorized and must not be exposed by this design alone.
4. Once the persisted generation and manifest are available, existing `query-multi` is the query surface. It must remain source-media read-free and generation-read-only.

The displayed names are proposed interfaces, not statements that current CLI entrypoints accept these arguments. Do not add a `--trust-local`, `--authorize`, or always-true callback shortcut.

## 6. Refusal and revalidation rules

Fail closed before any source I/O on: missing/unverifiable grant; wrong issuer; missing/extra occurrence; locator/custody mismatch; expired/revoked authority; DISCOVER used for PROCESS; wrong model/provider/processor/semantic-space or retention boundary; one denied member in a batch; symlink/path escape/substitution; stale proposal/inventory; changed bytes after inventory; malformed, tampered, duplicate, or noncanonical manifest; synthetic/real classification ambiguity; invalid logical IDs; or authorization changed on retry/resume.

If bytes change after inventory, do not rewrite the old revision or silently reuse the old manifest. Refuse the attempted indexing operation and require a newly authorized inventory, new revision/binding, new manifest, and fresh PROCESS decision. A retry after authority changes is a new attempt with current grants. Revocation does not erase immutable provenance but prevents new governed processing and, as required by the policy contract, governed derived reads.

## 7. Exact integration points and implementation boundary

After explicit Owner/contract-owner approval of the trust decision, the narrow implementation should:

1. Add a path-free selection proposal API/serializer and CLI dispatcher adjacent to `src/vip_fvs/cli_multi_source.py` (or the existing CLI module, after current parser/caller review).
2. Define/reuse an approved discovery-grant loader/verifier without treating the JSON schema or digest as issuer authentication. Reuse `PolicyDecision` and `require_allow()` for semantic policy checks.
3. Repair `src/vip_fvs/source_adapter.py::inventory_source()` so it validates policy purpose/effectiveness/scope and the bound occurrence/locator/custody before `is_file`, `stat`, resolve, open, or hashing. The source must then be read once under an explicit no-follow/path-substitution rule; inventory must consume the already-authorized measured bytes/evidence rather than re-reading before validation.
4. Add an all-entry batch preflight before the first protected read in the multi-source inventory path, then construct `SourceBinding` values and canonical manifest through existing functions.
5. Keep indexing behind separately validated PROCESS authority. Do not relax synthetic-only `index-multi` in this work without a new, exact execution authorization.
6. Preserve `query-multi`, SigLIP1 historical space IDs, SigLIP2 Base processor/text contracts, source-native PTS/timebase, preview availability, and POINT-only output.

The first repair test must fail before implementation by monkeypatching file metadata/open operations to raise if reached, then submitting missing, expired, revoked, wrong-purpose, or wrong-scope discovery authority. GREEN must show denial before any metadata/read call. Add a race/path substitution test for a replaced symlink/target under the approved platform contract. This design task did not run or change those tests.

## 8. Acceptance-test matrix (proposed; not executed)

All executable cases use generated fixtures and fake embeddings. They are workflow/contract evidence only, not semantic retrieval-quality evidence.

| Case | Expected acceptance |
|---|---|
| Three generated synthetic sources; explicit selection list | Stable deterministic proposal ordering; no source stat/read/hash during proposal creation. |
| Missing, unauthenticated, expired, revoked, wrong-purpose/scope discovery grant | Refusal before `stat`, resolve, open, read, probe, or media decoder. |
| DISCOVER grant passed to indexing; missing PROCESS grant | Refusal before media read/decode/embed/generation mutation. |
| One denied occurrence among three | Whole batch refused before any source read or partial manifest/index write. |
| Same bytes at two distinct occurrences | Two occurrence/revision bindings and manifest rows; same digest does not collapse identity. |
| Duplicate locator, missing file, symlink, symlink escape, path replacement | Deterministic refusal; no following out-of-scope target; existing source bytes unchanged. |
| Changed source bytes after inventory | Old binding/manifest rejected for new indexing; fresh inventory requires a new revision and grants. |
| Malformed, reordered/noncanonical, digest-tampered manifest or unbound occurrence | Loader/manifest admission refuses before processing. |
| Wrong model/provider/processor/semantic-space/retention scope | Refusal before processing, with SigLIP1 and SigLIP2 identity regression coverage. |
| Three-source fake-embedding index, process exit, fresh process query | Existing generation reopens; expected deterministic global ranking spans distinct sources; output is POINT with source PTS/timebase and preview reference. |
| Query instrumentation | No source media `stat`, open, hash, probe, decode, embed, or mutation during fresh-process query; only persisted index/manifest and query text are accessed. |
| Grant revoke/expire between attempts and between indexing/query | New processing refused; governed query/cache read follows canonical policy and is refused where required. |

An authentic pilot would still be needed to validate the approved issuer in its real operating environment, actual rights/custody source records, media-tool behavior on authorized files, and authentic SigLIP2 retrieval performance. This synthetic design/test set cannot prove those facts.

## 9. Privacy, safety, and performance

Selection performs no media I/O and requires no model/network dependency. Inventory is bounded by an explicit source count and total byte/runtime policy approved with the grant. Process the batch only after all grants are validated; use streaming hashing rather than retaining whole file bytes. Store path-bearing artifacts locally with restrictive permissions and avoid printing full locators. Never copy or mutate source media. Query remains an index-only operation. Preview references must already exist in the persisted generation; query must not generate them by decoding media.

## 10. Unresolved Owner/contract-owner decisions

1. **Authority issuer and authentication:** Which existing accountable actor/system issues discovery and PROCESS grants, and how does the local CLI authenticate that issuer (signature/key custody, trusted local service, or another adopted mechanism)? A self-digest is integrity only, not authenticity.
2. **Required discovery scope:** May authority be issued against exact operator-supplied locators before occurrence IDs are established, or must an authority owner supply stable occurrence and custody references in the proposal? Canonical contracts require occurrence/locator/custody binding before first read.
3. **PROCESS grant binding:** Confirm exact model/processor/space, artifact, retention, generation and output scopes and whether grants are single-attempt or time-bounded reusable grants.
4. **Query/cache revocation:** Confirm the implementation behavior expected by the canonical governed-derived-artifact read rule for local persistent index rows, previews, and query results after grant expiry/revocation.
5. **Batch atomicity and limits:** Confirm bounded count/bytes/duration and whether any discovery failure refuses the full batch (recommended yes) versus recording denied entries without touching them (never process eligible siblings in a partially denied batch).

No implementation plan should be approved until these contract decisions are recorded. The immediate smallest decision is #1, with #2 and #4 required before finalizing the artifact and query-read contracts.

## 11. Six-cycle refinement record

| Cycle | Initial assumption | Repository evidence | Adversarial challenge | Revised decision | Residual risk |
|---|---|---|---|---|---|
| 1 — Existing authority | Existing policy and manifest APIs may already be enough. | Data types, `require_allow`, inventory binding, multi-source index/query exist; D-2 readiness says no Owner-authored discovery grant intake. | A valid-shaped object does not authenticate its issuer. | Reuse runtime contracts, but stop before claiming operator-ready authorization. | Issuer/authentication decision absent. |
| 2 — Minimal architecture | A direct Gate-0 wrapper could turn selected paths into bindings. | Canonical contract requires permission before first byte; `inventory_source()` reads first; selection/manifest are not permission. | Directory traversal/hash-first workflows already access protected source state. | Choose B: path-free selection proposal, separately issued discovery grant, then existing A inventory/manifest contracts. Reject C and D. | Proposal does not itself prove locator existence or custody. |
| 3 — Provenance | Revision and digest likely bind enough for the manifest. | Canonical contracts distinguish occurrence, revision, and content; same bytes may exist in different custody contexts. | Aliases, renamed paths, changed bytes, duplicate content and stream changes can conflate identities. | Keep occurrence/revision/content IDs distinct; bind locator/custody and stream/inventory/grant/manifest digests. | How issuer assigns occurrence/custody IDs remains open. |
| 4 — Authorization adversary | Rechecking at indexing may contain earlier weaknesses. | Current discovery policy check is after read; processing authorization is separate; query is read-only by source path. | Expiry/revocation, one denied member, symlink swap, stale digest/manifest, model-scope mismatch, retries. | Require pre-I/O checks, all-batch preflight, no-follow path rules, fresh PROCESS grant per attempt and policy-governed query reads. | Filesystem race guarantees are platform-dependent and need tests. |
| 5 — Operator workflow | A one-command manifest generator is simplest. | Current `index-multi` requires admission artifacts and is synthetic-only; no trusted real grant intake exists. | One command would hide selection, discovery permission and PROCESS authority transitions. | Use two explicit stages: path-free selection proposal; authorized inventory/manifest; existing indexing/query only when separately permitted. | Current synthetic command remains the only indexing CLI path. |
| 6 — Design readiness | Existing code can be exposed with a thin CLI wrapper. | A genuine read-order defect and missing issuer trust root make that unsafe. | A self-issued policy JSON or path/hash generator would manufacture authority. | Publish this proposal for contract approval; no implementation plan or real-source operator command yet. | Authentic issuer validation and real-media pilot remain unobserved/unapproved. |

## 12. Readiness disposition

**`DESIGN_READY_FOR_OWNER_APPROVAL` — proposal only.** Existing indexing and query capabilities are reusable, but the trusted source-selection-to-manifest workflow is not complete. The verified pre-read ordering defect and unresolved authority-issuer contract must be settled before implementation planning. No authentic media was read, hashed, probed, decoded, indexed, or queried for this design.
