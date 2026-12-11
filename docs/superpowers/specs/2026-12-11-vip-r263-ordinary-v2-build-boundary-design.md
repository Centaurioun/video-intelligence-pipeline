# R263 — Ordinary V2 Build Boundary Design

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`
**Task:** `VIP07-R263-ORDINARY-V2-BUILD-BOUNDARY-DESIGN`
**Disposition:** `OPTION_B_DESIGN_FOR_FINAL_ARCHITECT_ADJUDICATION`
**Implementation authority:** `HELD`

## 1. Decision and boundaries

This design selects a thin, purpose-specific ordinary V2 BUILD boundary that
composes the existing signed source-authority framework, qualified direct-
modality V2 loader, video persistence primitives, finalization, independent
output attestation, ordinary admission, and R261 serving session. It does not
turn the R261 serving loader into an index builder and does not reuse pilot
authority or pilot admission.

The boundary is a proposed design, not an executable grant. Final design
approval, implementation authorization, source-use rights, trust deployment,
independent issuer/attester approval, and separately scoped operational
releases remain prerequisites. No model, media, trust, index, admission,
network, GUI, production, canonical-main, or Gate operation is authorized here.

The bounded first workload remains one privately identified source (R246-S07),
three already prepared ordered `VIDEO_WINDOW`s (eight retained frames each),
one BUILD attempt, one sealed immutable revision, independent output
attestation, one ordinary admission, and one subsequent serving session for
the exact query “Bale barında egzersiz yapan dansçıyı bul.” Source locators,
frame pixels, source-native PTS/timebase manifest, private rights evidence, and
operational credentials remain outside Git.

## 2. Existing interface trace and gap

| Existing surface | Reusable responsibility | Why it cannot authorize ordinary BUILD by itself |
|---|---|---|
| `src/vip_fvs/source_authority/contracts.py:ProcessScope` | Closed signed process scope with manifest/revision/attempt/generation/model/processor/semantic-space/output commitments | It lacks a complete ordinary V2 constructor contract, rights binding, six BUILD resource ceilings, namespace/reservation, and lifecycle/status constraints. Do not reinterpret it. |
| `LocalV2ServingScope` and `local_v2_authority.py` | Signed serving authority, trust status, durable construction reservation and serving-query accounting | Its purpose is `LOCAL_V2_SERVING`; it requires an already admitted ordinary snapshot and is downstream of BUILD. It must remain serving-only. |
| `OrdinaryV2SourceRightsScope` | Rights for source access, persistent indexing, and local video search under its closed permitted operations | Rights are necessary but are not a one-attempt constructor release or a resource reservation. |
| `ordinary_v2_admission.py` | Production proof verification for `ORDINARY_V2_SOURCE_RIGHTS` and `ORDINARY_V2_OUTPUT_ATTESTATION`; rejects test-only proofs | It verifies/publishes completed output; it does not construct the index or grant model execution. |
| `eg2_model_loader.py:load_controlled_local_eg2_runtime()` | Qualified low-level direct-modality V2 physical loader, including pre-construction identity/binding checks | Existing accepted pre-call bindings are qualification/serving oriented; ordinary BUILD needs a narrowly typed purpose-specific pre-call binding and reservation. |
| `load_controlled_local_eg2_v2_runtime()` | R261 shared supervised serving startup | It requires ordinary admitted snapshot and serving authority, so it cannot precede BUILD/admission. |
| `video_persistence.py` | `VideoBuildSpec`, `build_video_identity()`, `open_video_revision()`, `append_video_window()`, finalizers, ordinary admission publisher and reader | These are persistence/admission primitives, not an authority-aware source-to-sealed-output orchestrator. |
| `pilot_index.py` | Existing pilot build flows reuse persistence and loader components | Both high-level paths are pilot-only; one requires actual-pilot authority and one creates synthetic pilot admission. Neither may be repurposed. |

The minimum missing concept is therefore one closed `ORDINARY_V2_BUILD`
purpose and a thin orchestration boundary around existing components. Reuse
the existing signed-envelope, trust snapshot, fixed verifier and durable
reservation mechanisms. Add no general-purpose PKI, alternate trust root,
signing service, registry, or caller-selected verifier path.

## 3. Proposed authority and exact BUILD flow

The BUILD release is distinct from source-rights proof and serving release.
It is signed by the independently approved operational issuer under the
existing trust-verification infrastructure. The signed closed scope should
bind at minimum:

- purpose/schema version `ORDINARY_V2_BUILD`;
- exact source identifier and digest commitment, the independently verified
  `ORDINARY_V2_SOURCE_RIGHTS` proof identity, and prepared workload digest;
- exact app source commit/tree and implementation digests, runtime/model,
  processor, `VIDEO_WINDOW` profile/config and semantic-space commitments;
- one attempt ID, one durable construction reservation ID, one fresh output
  namespace and one intended immutable revision;
- `not_before`, expiry, current status/revocation snapshot and one-use state;
- separate BUILD ceilings: `max_model_loads=1`,
  `max_encoded_inputs=3`, `max_wall_clock_seconds=120`,
  `max_rss_bytes=4,294,967,296`, `max_mps_driver_bytes=8,589,934,592`,
  `max_temp_bytes=268,435,456`.

These six figures are conservative proposed defaults from R262 planning; they
are not observed BUILD requirements or an operational grant. They must be
reviewed by the Architect and independent issuer before a real release. The
three BUILD inputs are the three already prepared windows; their 24 retained
frames are not 24 separate encoder calls. The subsequent SERVE authority has
its own single-load, one-query/one-encoded-input and independent resource
ceilings; do not merge BUILD and SERVE budgets.

Proposed orchestrator behavior:

1. Verify the production-class source-rights proof, BUILD signed release,
   trust snapshot freshness/revocation, exact app/runtime/model/profile,
   workload digest, source permission, namespace and all ceilings. Require
   non-TEST_ONLY production trust. Reject a duplicate, stale, revoked, expired,
   mismatched, or already consumed attempt.
2. Atomically reserve the signed one-use BUILD reservation in the existing
   durable reservation store. Recheck status and binding immediately before
   constructor entry. A failure after consumption never refunds the token.
3. Open exactly the authorized prepared source/workload. Do not inspect or
   decode new media. Load one qualified direct-modality `VIDEO_WINDOW`
   runtime through the existing low-level controlled loader, with a new
   immutable ordinary-build precall binding that carries the verified scope
   and reservation. Keep the serving high-level loader unchanged.
4. Encode and append the three authorized windows using the existing
   `VideoBuildSpec`, `build_video_identity()`, `open_video_revision()`, and
   `append_video_window()` path. Enforce query-free BUILD, exact input count,
   deadline, memory, MPS and temporary-storage ceilings at the existing
   supervised/resource boundary. Fail closed on any overrun or incomplete
   workload.
5. Finalize exactly one revision using the existing video finalizers. Seal
   and close the immutable output. The process that built it does not issue
   its own output attestation or publish its own ordinary admission.
6. Hand the sealed inventory and signed BUILD commitment to an independently
   authorized output attester. After independent verification and a signed
   production `ORDINARY_V2_OUTPUT_ATTESTATION`, use the existing ordinary
   admission publisher. The normal reader then independently verifies the
   production source-rights/output proofs and exact artifacts before returning
   the authenticated snapshot and reader-issued capability to the unchanged
   R261 serving session.

Every step is a proposed implementation contract. No step is currently
authorized to run against real source or a loaded model.

## 4. Sealed-output verification and assurance limits

The independent attester should receive only the exact sealed artifact
inventory, signed source/workload/build commitments, and verifier identities
needed for review. It should independently:

1. Resolve the single expected source/workload/revision and prove that the
   output's manifest, SQLite database, vector artifact and seal all belong to
   that namespace and build attempt.
2. Recompute cryptographic digests from persisted bytes; validate schema,
   manifest-to-database/vector row correspondence, expected three-window
   coverage, identity/profile/config commitments, occurrence bindings, and
   seal consistency using the ordinary V2 reader/validator primitives.
3. Confirm the BUILD reservation and source-rights proof identities, exact
   application/runtime/model identities, no extra sources/windows, and all
   required evidence commitments; refuse missing, extra or ambiguous output.
4. Sign `ORDINARY_V2_OUTPUT_ATTESTATION` only for the exact verified inventory
   and one intended revision. Do not mint a serving capability or bypass the
   ordinary admission verifier.

This deterministic procedure establishes byte integrity, schema consistency,
and correspondence to the authorized build contract. It does **not** establish
that the model semantically represented the dance exercise correctly, that
the retrieval is useful, or that it is superior to another candidate. Those
claims require separately authorized empirical evidence. R256 remains
`OWNER_UNBLINDED_EDITORIAL`: all three groups were judged relevant, which is
nondiscriminating and is not blinded ground truth.

## 5. Exact serving-query binding

R261 currently bounds query count and encoded inputs, but a transport-supplied
query string is not itself an authority commitment. The first serving session
must refuse every query other than the authorized query **before** query
encoding or query-budget consumption.

Compare two options:

| Option | Enforcement | Cost / limitation |
|---|---|---|
| A. Add a versioned closed `query_commitment` field to the existing signed `LOCAL_V2_SERVING` scope | The trusted session compares `SHA-256(domain || exact UTF-8 query bytes)` with the signed digest before normalization, encoder call, or accounting; a schema ID and algorithm are fixed in the scope. | Smallest surface: one versioned field, one verifier/schema update, and a pre-encode comparison. The exact query is not disclosed in the trust record, only its digest. |
| B. Issue a separate signed query manifest and bind its digest into serving authority | Session verifies the manifest signature/identity and checks the request against its contents before encode. | Adds another signed artifact, signer/purpose or verifier contract, freshness/lifecycle rules, and cross-binding without improving the single-query first release. |

**Recommendation: Option A.** Add one required, schema-versioned signed
`query_commitment` inside `LOCAL_V2_SERVING`; define a domain-separated digest
over the exact UTF-8 bytes of the one frozen query, with no Unicode
normalization or whitespace rewriting. Pin the commitment independently when
the serving authority is issued and verify it before encoder invocation,
resource use and query-count consumption. A missing/unknown schema, digest
mismatch, malformed UTF-8, or wrong query refuses with zero encoded inputs
and zero query budget consumed. The transport argument and receipt alone are
not authority. This is a proposed schema change for later implementation
authorization, not an edit to current serving code.

## 6. Alternatives considered

- **A — Composer-only reuse of `READ_FOR_INDEX` and existing one-query
  accounting:** rejected. Rights to read/index and one query counter do not
  authorize model construction, bind exact windows/resources, or restrict the
  text query before encoding.
- **B — Thin ordinary V2 BUILD boundary:** selected for design refinement.
  It adds the smallest closed purpose-specific construction authority while
  composing the already-qualified loader, persistence, finalization, proof,
  admission and serving components.
- **C — Translate or reuse pilot authority:** rejected. Pilot authority has
  pilot scope, evidence and admission semantics; translation would alter those
  contracts and weaken purpose separation.
- **D — General PKI or new signing subsystem:** rejected as unnecessary scope.
  Use the existing signed-envelope and fixed trust-verification foundations,
  subject to independently approved configuration and issuer provenance.

## 7. Acceptance predicates for a later implementation packet

An implementation candidate is not ready for operational use unless an
independent model-free verifier/test suite demonstrates all of the following:

1. A production ordinary BUILD proof is required at the public ordinary build
   boundary; TEST_ONLY trust/proofs and runtime doubles are refused by every
   production constructor, attester, admission publisher/reader and serving
   entrypoint.
2. The exact signed source, workload, app/runtime/model/profile, attempt,
   namespace, reservation, validity/status and six ceilings are checked before
   any physical constructor. Mismatch, expiry, revocation, replay and
   cross-purpose substitution refuse before construction.
3. Durable single-use reservation remains race-safe across processes; a
   consumed reservation is never restored after failure. One authorized call
   reaches the actual shared direct-modality loader once; duplicated calls
   cannot construct a second runtime.
4. Exactly three prepared inputs may be encoded and persisted; no query is
   accepted on the BUILD route. Every budget, timeout, incomplete-workload,
   partial-store and shutdown path fails closed and cannot publish admission.
5. Finalization produces one immutable sealed revision. Independent
   verification detects altered, missing, extra, cross-namespace or
   mismatched artifacts and refuses to attest them; integrity success is
   clearly distinguished from semantic quality.
6. Ordinary publication and subsequent authenticated read require separate
   production source-rights and output-attestation proofs; TEST_ONLY artifacts
   never become ordinary admission or issue a serving capability.
7. The serving authority independently pins one exact query commitment; wrong
   query refuses before encoder/budget use; the one allowed query is accounted
   exactly once and uses the unchanged supervised R261 lifecycle.
8. Tests prove persistent source immutability, source-native PTS/timebase
   provenance, no nominal-FPS inference, exact output namespace, and no
   external provider/network dependency.

These are design predicates only. This document does not authorize those
tests to execute model code; all qualification fixtures must be explicitly
model-free and nonqualifying unless a later Architect grant says otherwise.

## 8. Authorization dependencies and open decisions

| Dependency | Decision/authority owner | State |
|---|---|---|
| Final approval of this design and exact closed BUILD/query scope | Principal Architect | Pending adjudication |
| Ordinary V2 implementation paths and test/doc paths | Principal Architect via a new path-bounded grant | Not authorized by R263 |
| Ordinary persistent indexing and local use of R246-S07; third-party consent, rights and lineage | Yusuf/rightsholder or documented authorized representative | Not established in repository; must not be inferred |
| Local-only recipients, privacy, and retention period for source-derived index/results | Project Owner | R262 proposal only; decision not evidenced here |
| Independent source-rights signer and evidence reference | Rightsholder/custodian | Unresolved |
| Independent output attester, separation from builder/Controller, and attestation procedure | Principal Architect + Owner-approved reviewer | Unresolved |
| Independent operational issuer/key custodian, authority provenance and status/revocation responsibility | Project Owner/independent issuer | Unresolved; Controller must not generate/hold private keys |
| Exact trust config digest, fixed verifier/helper identity, protected freshness and anti-rollback state | Owner + independent approval channel | Not deployed/verified; do not activate |
| Final BUILD and SERVE ceilings, source schedule, stop and retention policy | Architect + independent issuer, with Owner rights/data decision | Proposed only; not operational ceilings |
| Exact serving-query commitment | Architect design approval, then signed by independent serving issuer | Option A recommended; no authority issued |

Owner source-use or data-handling decisions do not themselves create signed
operational trust, issuer authority, output approval, or a model-execution
release. Conversely, an issuer signature cannot establish source rights. The
system remains fail-closed until each independent predicate is evidenced.

## 9. Immediate next checkpoint

Submit this one design artifact for final Architect adjudication. If accepted,
the next permissible transition is an explicit path-bounded implementation
planning/engineering directive that names the additional source-authority,
loader-binding, serving-query schema, orchestrator, tests and receipt paths.
Operational grants remain separate. If design changes are requested, revise
only this document under Architect direction and preserve the existing R261
candidate, worktree, writer lease, dirty `.build/` directory, and operational
holds.
