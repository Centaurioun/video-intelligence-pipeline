# R227 — Receipt-First Real Pilot Readiness Design

**Status:** design only; R191 authority blockers remain open.
**Base:** `af8ead1536db9cdb2aba20b4f671fdba624bcf2e` (`ed37af9b7a2261fbb82cced591a37a49f66e5355`).
**Scope:** minimum serving/startup path for an explicitly authorized, corpus-bound exploratory pilot using the already accepted `direct-modality-v2` representation and shared retrieval implementation.

## Decision

Build a receipt-first startup gate around the existing shared runtime. An explicitly trusted pilot authorization must identify the exact corpus scope, model/representation/runtime, query set and index generations before any model invocation. Startup validates that authority and all local immutable identities, then loads exactly one physical model and creates the already-defined POINT and VIDEO_WINDOW wrappers. The real pilot query path uses the VIDEO_WINDOW profile's text encoder and searches only the authorized corpus generations. Exploratory results remain isolated from ordinary admission and production use.

This design does not claim R191 is closed. The authority document can be represented and enforced by software, but whether it is validly issued, whether corpus rights and review are established, and whether the query/pool/schema evidence is acceptable remain external unresolved decisions. No run, media access, load, inference or indexing is authorized by this design.

## Evidence and current seams

- R214 already defines versioned POINT and VIDEO_WINDOW `direct-modality-v2` identities, a canonical pre-call candidate binding, shared one-model/two-wrapper construction, receipt-bound profiles and shared VIDEO_WINDOW text query retrieval. Preserve that contract; do not fork retrieval or reopen the model choice.
- `eg2_candidate_identity.py` has strict candidate pre-call binding loading and validation, including schema and artifact/code commitments. `eg2_model_loader.py` checks the model inventory, processor and tokenizer inventory and validates v2 binding before invoking the controlled loader. That is candidate/qualification identity, not by itself pilot authority.
- `representation_admission.py` provides receipt/profile/binding checks for ordinary representation admission. Keep this boundary distinct: an exploratory pilot grant must not be transformed into an ordinary or production admission disposition.
- `trusted_discovery_context.py` already accepts explicit v2 binding path/digest in startup configuration and includes representation/binding identity in the context/cache key; the receipt-first session bundle validates admission before model load. This should remain the sole trusted startup route.
- `video_serving.py::search_admitted_video` serves an admitted VIDEO_WINDOW runtime. The pilot needs the smallest explicit, separate scope check at its caller/route boundary, while reusing this implementation and its source-native temporal provenance.
- R223 attempt 007 is bounded synthetic qualification evidence only. It proves neither real-video utility nor corpus authority or permission for a pilot.

## Required pre-invocation binding

Before model construction or any encode call, the route must validate one canonical, digest-pinned trusted pilot authorization envelope. It must bind:

1. **Issuer and authority:** stable authorization ID, issuer identity/verification method, issue/expiry times, revocation/status reference, allowed operation (`EXPLORATORY_REAL_PILOT`), and explicit denial of ordinary/production admission, export, training and disclosure beyond named recipients.
2. **Corpus scope:** immutable corpus manifest digest; exact asset/revision/source digests; rights/consent and provenance evidence references; allowed source groups and split; group-disjoint candidate pool; no ambient directory expansion. Access remains denied if any source falls outside the envelope.
3. **Query and judgment scope:** query manifest digest and query-to-primary-source crosswalk digest; ordered per-query judgment commitment and ordered candidate-pool commitment. Runtime requests cannot add, reorder or substitute these values.
4. **Representation pair:** exact direct-modality-v2 POINT and VIDEO_WINDOW profile IDs/fingerprints, encoder/preprocessing/prompt contracts, expected VIDEO_WINDOW capability for text-to-window retrieval, and matching receipt identity. No P1.3/v2 interchange.
5. **Model artifacts:** pinned model name/revision, complete model inventory and weight digests, processor identity/digest, tokenizer identity and complete tokenizer artifact inventory/digest, effective modality configuration digest. Every artifact is re-read and compared before the first model load; missing, substituted or unexpected artifacts fail closed.
6. **Runtime and code:** lock digest, complete resolved package-set digest, Python implementation/version and executable/environment identity, platform/device/dtype policy, relevant loader/processor/encoder/observer source commit/tree and file digests. Mutable labels or ambient environment variables are not identity evidence.
7. **Index identities:** exact ordered POINT/VIDEO_WINDOW generation, revision and space IDs plus schema/projection/formula/prefix compatibility commitments; source membership must be a subset of the authorized corpus. No implicit “latest” or fallback generation.
8. **Run limits and handling:** unique pilot/run ID, allowed query and asset counts, resource/time/storage ceilings, result-retention/deletion date, disclosure recipients, redaction rules and failure-evidence destination.

The authorization envelope is supplied through an explicit trusted configuration path and independently pinned expected digest, with trust rooted outside user request fields and environment overrides. Canonical parsing rejects duplicate keys, unknown schema versions, wrong types, expiry, revocation, scope widening, incomplete evidence and digest mismatch. The validated immutable object and digest are carried through startup, cache identity, call, retrieval receipt and audit record. Validate the full envelope, local identities, route and index compatibility before model invocation. Do not use a model load to discover identity.

## Minimum runtime path

1. Resolve an explicit pilot command/profile; ordinary CLI defaults remain unchanged.
2. Load and validate the trusted pilot envelope and its expected digest. Check issue/expiry/revocation and each operational scope.
3. Verify exact candidate binding, model/processor/tokenizer artifacts, source/runtime identity, qualification receipt, v2 profile pair and their profile fingerprints.
4. Validate the accepted synthetic qualification receipt as evidence of execution-path readiness only. Separately validate the pilot authorization; neither receipt substitutes for the other.
5. Verify corpus manifest, query crosswalk, ordered judgments/pool commitments, schemas, source membership, group split and exact generation identities. Refuse missing or unaccepted schema compatibility rather than silently projecting or skipping rows.
6. Construct one shared process-local bundle containing both v2 capability wrappers after all checks pass. Key the cache by the complete binding digest, authorization digest, receipt digest, profile pair and exact generation identities. Expired/revoked authority invalidates reuse.
7. Run only the envelope's fixed queries and authorized corpus scope. Embed query text with the VIDEO_WINDOW profile and reuse `search_admitted_video`; preserve original source IDs, integer PTS/rational timebase, rank and returned hit identities. Do not alter source media.
8. Emit a receipt binding authority, corpus/query/pool commitments, model/runtime/profile/index identity, invocation, returned evidence, limits, failures and retention deadline. Mark internal model consumption `NOT_OBSERVED` unless separately measured.
9. Store results in a pilot-only evidence namespace. There is no code path from this receipt to ordinary `VERIFIED_REUSE`, normal admission, production activation or Gate promotion.

Any missing, substituted, expired, revoked, out-of-scope or internally inconsistent authority/identity must fail before invocation and before any index write. No request parameter can weaken or replace trusted scope.

## Six-cycle refinement record

1. **Reuse vs parallel route:** a second retrieval stack is rejected. Reuse R214's shared runtime, dual profile pair and VIDEO_WINDOW search so identity and behavior stay single-sourced.
2. **Qualification vs pilot authority:** a synthetic qualification receipt cannot authorize corpus access. Require both the already-issued qualification evidence and an independently trusted pilot envelope.
3. **Trust source:** environment variables, CLI query values and request bodies cannot be authority. Require explicit trusted-file input plus pinned digest and issuer/revocation validation outside the request path.
4. **Identity timing:** loader-time artifact checks are useful only if they occur before the model constructor. Bind model, tokenizer, processor, complete runtime, implementation and index identities up front and retain zero-call refusal evidence.
5. **Admission semantics:** ordinary admission would incorrectly promote a bounded exploratory run. Use a pilot-only receipt and storage namespace; refuse conversion to ordinary/production admission.
6. **Scope and stopping:** fixed corpus/query/pool and expiry prevent drift. If rights, crosswalk, schema compatibility, reviewer authority or run limits are absent, stop before invocation and leave the blocker unresolved.

## Rejected choices and reconsideration triggers

- **Use the R223 receipt as pilot permission:** rejected; it is synthetic qualification evidence and names no real corpus authority.
- **Treat CLI flags or environment as trusted scope:** rejected; caller-controlled values are substitution surfaces.
- **Load first and check artifacts or authorization after:** rejected; identity must be fixed before invocation.
- **Reuse ordinary production admission:** rejected; exploratory evidence cannot silently become reusable or production-qualified.
- **Add another model/provider or ranker:** rejected as unrelated and unnecessary to the accepted route.

Reconsider only if source inspection proves an existing shared route cannot enforce a listed pre-call identity/scope check, or if a concrete accepted pilot-authority contract requires a bounded schema change. Any real run still requires the outstanding R191 evidence and separate exact execution authority.

## Explicit non-claims

R191 query crosswalk, ordered judgments and candidate-pool commitments, schema compatibility, exact-source rights/consent and lineage, disjoint holdout, reviewer/adjudication qualification, disclosure/retention/resource limits and separate operational/run authority remain unresolved unless independently evidenced. This design does not resolve or waive any of them.
