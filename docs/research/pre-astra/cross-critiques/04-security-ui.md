# Cross-critique wave 4 — security, UI, and egress boundary

**Date:** 2026-09-12
**Scope:** cross-critique of the Google Video Analyzer assessment, the
security/reuse assessment, and the adversarial critic.  This note challenges
the security/reuse boundary, prototype/UI role, privacy and egress assumptions,
and the adversarial first-PoC disposition.  It does not approve production
implementation.

## Reviewed material and evidence rule

This critique reviewed exactly these three memos:

- `docs/research/pre-astra/06-google-video-analyzer.md`
- `docs/research/pre-astra/11-security-reuse.md`
- `docs/research/pre-astra/12-adversarial-critic.md`

The labels below retain the memos' discipline:

- **OBSERVED** — directly stated or statically identified in one of the three
  memos and its cited source path; it is not automatically a runtime result.
- **INFERENCE** — a bounded consequence of an observed condition.
- **NOT_OBSERVED** — not established by the reviewed material.
- **RECOMMENDATION** — a gate or disposition for the Astra review, not an
  implementation authorization.

The repository evidence classes (`MEASURED`, `MATCHED`,
`VISUALLY_OBSERVED`, and `EDITORIAL_INFERENCE`) are a separate vocabulary from
these review labels.  A security finding marked **OBSERVED** is not thereby a
measured production incident, and a provider output marked
`VISUALLY_OBSERVED` is not thereby independently verified.

## Executive disposition

The three memos are directionally consistent: preserve the Google snapshot,
do not deploy its browser-key path, keep the first experiment local and
read-only, and defer a multi-provider/archive-to-Reel system until a bounded
retrieval test produces evidence.  The strongest form of that agreement is
recorded in the snapshot disposition and the adversarial “what not to build”
boundary (`docs/research/pre-astra/06-google-video-analyzer.md:255-317`,
`docs/research/pre-astra/12-adversarial-critic.md:502-541`).

The security boundary is not yet closed, however.  “Local-only,”
“server-side secret,” “consented fixture,” “provider-neutral UI,” and
“visually observed” are currently recommendations or interpretations, not
demonstrated controls.  Before Astra approval, the design must resolve at
least six questions:

1. What authenticated principal can authorize egress, and how is that
   authorization bound to the exact source revision, artifact type, purpose,
   provider, and expiry?
2. Where is the fail-closed decision enforced so that reusing the snapshot or
   calling an adapter cannot bypass it?
3. What does “local” exclude or include when local proxies, embeddings,
   browser object URLs, backups, sync clients, crash artifacts, and model
   downloads are involved?
4. When may a provider response be retained, and how is sensitive raw output
   separated from normalized evidence and ordinary logs?
5. What evidence allows a UI to display a model claim without implying a
   measured interval, a human verification, or a release authorization?
6. Which exact source code, dependencies, notices, and assets—if any—are
   reused rather than independently reimplemented?

Until those questions have evidence-backed answers, the safe status remains
**NOT APPROVED — NEEDS WORK**.  This is stricter than treating a server adapter
or a UI rewrite as sufficient security architecture.

## 1. Evidence-state corrections

### 1.1 Client-key exposure is a configuration risk, not a confirmed live-key leak

**OBSERVED:** the prototype's Vite configuration defines `API_KEY` and
`GEMINI_API_KEY` into the client build, and browser code reads the latter
(`prototypes/google-video-analyzer/vite.config.ts:5-21`, as cited by
`docs/research/pre-astra/06-google-video-analyzer.md:167-183` and
`docs/research/pre-astra/11-security-reuse.md:182-199`).

**INFERENCE:** any real secret supplied to that build path would be exposed to
the browser context; the direct upload/model call would also put media outside
the local-only boundary. This is a serious design flaw.

**NOT_OBSERVED:** a live secret value, a built bundle containing one, a
successful network request, or a provider-side compromise. The reviewed memos
explicitly say `.env.local` was not opened and that no credentialed or
networked run was performed (`docs/research/pre-astra/06-google-video-analyzer.md:193-199`,
`prototypes/google-video-analyzer/PHASE_0_RESEARCH_NOTE.md:106-111`).

The final architecture record should therefore say “client-key exposure
pattern / potential exposure of any configured key,” not “a key was leaked.”
That wording preserves the finding without upgrading a static configuration
finding into an unsupported incident claim.

### 1.2 High sensitivity is a precautionary policy, not an observed property of every file

**OBSERVED:** the report's example queries include children and students, and
the security memo recommends treating the archive as high sensitivity
(`docs/research/pre-astra/11-security-reuse.md:8-25`, citing
`Video_Intelligence_Pipeline_Raporu_v1.0.md:100-108`).

**INFERENCE / RECOMMENDATION:** fail closed to a high-sensitivity/local-only
policy when the source policy is unknown. This is the correct conservative
default.

**NOT_OBSERVED:** the actual corpus composition, consent or guardian-release
status, retention instructions, ownership, jurisdiction, or whether any
particular file contains an identifiable minor. The security memo correctly
lists these as unknown (`docs/research/pre-astra/11-security-reuse.md:164-179`,
`:420-442`). The adversarial memo's phrase “small, consented, local archive
slice” is therefore a required admission condition, not evidence that such a
slice currently exists (`docs/research/pre-astra/12-adversarial-critic.md:390-412`).

### 1.3 “Provider saw the media” does not establish `VISUALLY_OBSERVED`

The Google assessment recommends preserving object claims as
`VISUALLY_OBSERVED` when the media was shown to a provider
(`docs/research/pre-astra/06-google-video-analyzer.md:147-156`). That condition
is insufficient on its own. It proves, at most, that a provider was supplied
an input and returned a claim. It does not prove that the provider actually
processed the intended bytes, that the claim is correct, or that a human
verified it.

**RECOMMENDATION:** retain raw provider attribution and processing status as
separate provenance fields. Map a claim into a repository evidence class only
under an explicit evidence policy. Until that policy exists, do not let a
provider-generated description silently acquire the same display or export
meaning as a measured fact or a human-confirmed observation. The same rule
applies to captions, object tables, charts, and semantic markers.

## 2. Cross-memo findings

### 2.1 Local-only is a policy gate, not a privacy proof

The security memo proposes `LOCAL_ONLY` as the default and requires a
cloud-egress exception; the Google assessment proposes a browser-to-server
boundary; and the adversarial critic excludes cloud enrichment from the first
PoC (`docs/research/pre-astra/11-security-reuse.md:8-25`, `:73-104`,
`docs/research/pre-astra/06-google-video-analyzer.md:201-249`,
`docs/research/pre-astra/12-adversarial-critic.md:390-472`). These are good
directions, but none is a demonstrated enforcement point.

Gaps that must remain visible:

- The proposed `source_policy` fields (`sensitivity`, `processing_mode`,
  `allowed_providers`, `allowed_artifacts`, `approval_ref`, and retention) do
  not by themselves identify an authorizing principal, approval purpose,
  expiration, revocation status, or exact byte/source revision
  (`docs/research/pre-astra/11-security-reuse.md:84-104`).
- A browser-submitted asset reference can be safe only if the local service
  resolves it against an authoritative manifest and rejects caller-supplied
  paths, provider names, model names, and artifact scopes that are not in the
  policy. The three memos recommend a server boundary but do not show this
  binding as observed behavior.
- A valid provider key must not be sufficient to override `LOCAL_ONLY`.
  Gate A and Gate E say this, but they are acceptance tests still to be run,
  not current controls (`docs/research/pre-astra/11-security-reuse.md:372-418`).
- “No upload in the first PoC” is a strong scope restriction, but it does not
  prove that a later UI, package, adapter, or retry path cannot make an
  upload. Negative egress instrumentation belongs in the first PoC's evidence
  ledger even if the expected count is zero.

The minimum defensible claim is therefore: **local-first is a proposed
default that reduces intended recipients; it is not evidence that media or
derived artifacts remain private.** The security memo itself records host
permissions, backup/sync, OS caches, encryption, and local compromise as
`NOT_OBSERVED` (`docs/research/pre-astra/11-security-reuse.md:164-179`).

### 2.2 The egress model omits sensitive derived artifacts and secondary paths

The security memo correctly says proxies, frames, embeddings, transcripts,
descriptions, and evidence frames remain sensitive or potentially revealing
(`docs/research/pre-astra/11-security-reuse.md:60-82`). The proposed artifact
choices (`RAW_VIDEO`, `SELECTED_FRAMES`, `DERIVED_FEATURES`) are not enough to
close the boundary:

- A transcript or description can expose names, voices, locations, or student
  activities without including a frame.
- An embedding can be a retrieval handle for sensitive content and may be
  difficult to revoke from a remote index.
- A semantic candidate clip can still contain a minor even when it is called
  “candidate-only.”
- A provider response, temporary upload URI, presigned playback URL, browser
  cache, or debug trace can become an additional copy.

**NOT_OBSERVED:** whether any provider retains any of these artifacts, trains
on them, stores them in a region, or honors deletion. The security memo lists
all of those provider terms as open questions (`docs/research/pre-astra/11-security-reuse.md:420-442`).

**RECOMMENDATION:** an egress decision must enumerate the exact byte-bearing
artifact and destination, not just “cloud approved.” If approval is absent,
the system should not invoke a provider; if retention of raw responses is not
approved, it should preserve only the minimum normalized, redacted evidence
and an integrity/provenance reference. This is an architecture requirement,
not a claim that the current snapshot has such a policy.

### 2.3 “Server-side secrets” is necessary but under-specified

Both the Google and security memos correctly reject browser-held provider keys
and recommend a server-side/provider-adapter process
(`docs/research/pre-astra/06-google-video-analyzer.md:223-249`,
`docs/research/pre-astra/11-security-reuse.md:215-249`). That recommendation
does not answer who may invoke the local service or what prevents an
untrusted local client from submitting a different source or policy reference.

The following are **NOT_OBSERVED** and should not be implied by “server-side”:

- local service authentication and authorization;
- binding a job to the source hash/revision and egress policy;
- separation of indexing, review, publish, and export privileges;
- provider/model allowlisting at the adapter boundary;
- key rotation, revocation, and incident response;
- redaction coverage for traces, exceptions, provider responses, and
  correlation metadata.

The security memo explicitly marks multi-user identity, authorization, tenant
isolation, and rotation/revocation as unresolved
(`docs/research/pre-astra/11-security-reuse.md:231-234`). Even for a
single-user local PoC, the trust assumption for the local process and its
listening surface should be recorded. Otherwise “server-side” merely moves
the secret without proving authorization.

### 2.4 The UI disposition needs a sharper admission sequence

There is a useful but potentially confusing three-way split:

- The Google assessment says to preserve the snapshot as an evidence fixture
  and reuse interaction concepts selectively (`docs/research/pre-astra/06-google-video-analyzer.md:255-268`).
- The security assessment permits later UI concept reuse only behind a
  server-side, provider-neutral boundary (`docs/research/pre-astra/11-security-reuse.md:251-268`).
- The adversarial critic rejects full Google Analyzer UI reuse for the first
  PoC and recommends a static ranked artifact or minimal local viewer
  (`docs/research/pre-astra/12-adversarial-critic.md:310-327`, `:345-388`).

These positions are compatible only if “UI reuse” means a later, independent
review client or a static fixture renderer—not execution of the snapshot's
transport, upload lifecycle, or result assumptions. The recommended sequence
should be explicit:

1. Preserve the snapshot unchanged as evidence; do not add providers or
   change its key path.
2. Run the first PoC as a versioned ranked-results artifact with source
   identity, evidence state, and failure state.
3. Admit a minimal local viewer only after the artifact and human-verification
   workflow are shown to be useful. The viewer must have no provider SDK,
   provider key, direct upload, or arbitrary remote URL path.
4. Consider a reimplemented timeline/table/chart client after a canonical
   result contract exists. Treat the prototype as a visual reference, never
   as the contract or benchmark oracle.

This resolves the apparent conflict without converting a compelling shell into
the de facto architecture. The snapshot's direct Gemini upload/polling,
function-call parsing, semantic strings, and weak error/finally paths are
explicitly observed limitations (`docs/research/pre-astra/06-google-video-analyzer.md:84-136`).

### 2.5 A UI can misstate evidence even after credentials are fixed

The prototype maps model time strings to clickable markers, captions, tables,
and charts. The Google assessment correctly says these are useful interaction
concepts but not deterministic cuts (`docs/research/pre-astra/06-google-video-analyzer.md:106-126`).
The adversarial memo separately requires semantic candidates to remain
non-frame-accurate until deterministic PTS refinement
(`docs/research/pre-astra/12-adversarial-critic.md:290-308`, `:432-454`).

The missing UI contract is not merely a field name. Every displayed item needs
an unambiguous status for:

- source identity and analyzed revision;
- point versus interval semantics;
- timing precision and whether it is model, transcript, or measured;
- evidence class and provider/model attribution;
- human verification state;
- egress and retention status where external processing occurred; and
- whether the item is eligible for export or only for review.

Without those states, a polished marker or table can turn an
`EDITORIAL_INFERENCE` or provider claim into an apparent permission, caption,
or cut instruction. “Seekable” is a navigation behavior, not a truth or
authorization property.

### 2.6 Raw provider payload retention conflicts with minimization unless scoped

The Google assessment recommends that adapters return a normalized result plus
the raw provider payload (`docs/research/pre-astra/06-google-video-analyzer.md:223-236`).
The security assessment simultaneously prohibits raw media, transcript text,
secrets, and sensitive request content from ordinary logs and leaves provider
retention/deletion unresolved (`docs/research/pre-astra/11-security-reuse.md:121-162`,
`:215-249`, `:420-442`). There is no contradiction if “raw payload” is treated
as a sensitive, separately governed derived artifact; there is a contradiction
if it becomes an unbounded default.

**RECOMMENDATION:** before any cloud path is admitted, decide whether the raw
payload is retained at all. If retained, bind it to the source/run/policy,
restrict access, set an explicit retention/deletion class, and record a
redacted integrity reference in the audit trail. If not retained, preserve
only the normalized fields needed for the experiment plus a digest and an
explicit `NOT_OBSERVED`/unavailable marker for omitted provider detail. Never
place raw payloads in ordinary request logs or UI diagnostics.

### 2.7 The license/reuse boundary is sound in principle but ambiguous at the UI seam

The security memo properly distinguishes AGPL VDF, unlicensed references,
partially verified MIT claims, selected permissive snapshots, and the
Apache-2.0-headed Google snapshot (`docs/research/pre-astra/11-security-reuse.md:269-329`).
The Google assessment's “reuse visual and interaction ideas” wording is safe
only if it means independent reimplementation, not copying source, assets,
dependency wiring, prompts, or function schemas
(`docs/research/pre-astra/06-google-video-analyzer.md:259-268`).

**Gaps:**

- The Apache header on a prototype file does not establish that every
  dependency, asset, import-map entry, or generated artifact has compatible
  notices.
- A copied UI component can carry the same insecure upload/key assumptions
  even if its provider name is changed.
- A visual clone can still import provider-shaped schemas and conceal the
  same provenance failure.

The adversarial prohibition on source copying without license/distribution
review is therefore correctly retained (`docs/research/pre-astra/12-adversarial-critic.md:518-523`).
No UI code should move from snapshot to product merely because the interaction
is useful.

## 3. Challenge to the adversarial first-PoC prescription

The adversarial memo is right to narrow the first question to local retrieval
on a frozen corpus and visible baseline, with no cloud, edit plan, or render
(`docs/research/pre-astra/12-adversarial-critic.md:390-430`, `:467-472`).
Its security assumptions still need tightening.

### 3.1 “Consented” must be an evidence gate, not a sentence in the plan

The proposed corpus says “use only media for which analysis and retention are
authorized” (`docs/research/pre-astra/12-adversarial-critic.md:404-408`). That
is correct but not verifiable as written. The security memo says consent,
guardian permissions, deletion requests, and ownership are `NOT_OBSERVED`
(`docs/research/pre-astra/11-security-reuse.md:60-82`, `:420-442`).

**RECOMMENDATION:** either use synthetic/de-identified material whose test
authorization is recorded, or require a source-policy record before the first
byte enters the PoC. A query example mentioning students is not a release;
local processing is not a consent determination.

### 3.2 Retrieval identity gates are necessary but not sufficient security gates

The adversarial objective gates cover source hash/revision, source range,
repeatability, visible failures, and no source mutation
(`docs/research/pre-astra/12-adversarial-critic.md:432-465`). They do not by
themselves demonstrate:

- zero provider calls for a `LOCAL_ONLY` source;
- absence of keys in bundles, environment-derived output, logs, and errors;
- rejection of arbitrary remote URLs;
- policy binding between source identity and derived artifacts;
- tamper detection for the provenance record; or
- correct evidence labeling in the viewer/artifact.

Those tests already appear as recommendations in the security memo's Gate E
(`docs/research/pre-astra/11-security-reuse.md:406-418`). They should be
promoted into the first PoC's recorded test ledger, with **OBSERVED** results,
even when all expected values are negative. Otherwise “local retrieval only”
remains an intention that a later UI or dependency can silently violate.

### 3.3 The proposed thresholds are gates, not observed acceptance facts

Recall@10 `>=0.80`, a `>=0.20` baseline lift, warm-query p95 `<=5 seconds`, and
100% identity resolution are explicitly proposed thresholds
(`docs/research/pre-astra/12-adversarial-critic.md:432-454`). They are useful
for planning, but should not be presented as validated success criteria until
the corpus, labels, target machine, and measurement procedure exist. The same
caution applies to any future UI usefulness or provider-retention threshold;
the Google assessment marks acceptance thresholds, annotation protocol, and
provider versions as not yet frozen (`docs/research/pre-astra/06-google-video-analyzer.md:270-293`).

## 4. Minimum security/UI decisions before the Astra gate

| Decision | Evidence required | Current state |
|---|---|---|
| Local-only source policy | Source hash/revision-bound policy; adapter preflight that denies egress; recorded zero-upload test | **RECOMMENDATION only** in `docs/research/pre-astra/11-security-reuse.md:84-104`, `:372-418` |
| Cloud exception | Named authorization principal, purpose, artifact scope, provider, expiry/revocation, retention, and audit reference | Approval fields are proposed; authorization semantics are **NOT_OBSERVED** (`docs/research/pre-astra/11-security-reuse.md:84-104`, `:420-442`) |
| Secret boundary | No browser substitution; server/local-process trust boundary; rotation/revocation and redacted failure tests | Client injection is **OBSERVED**; safe replacement is **RECOMMENDATION** (`docs/research/pre-astra/06-google-video-analyzer.md:167-199`) |
| First-PoC data | Synthetic/de-identified or source-policy evidence before processing; no cloud path | “Consented local slice” is a plan condition, not current evidence (`docs/research/pre-astra/12-adversarial-critic.md:404-412`) |
| UI admission | Static artifact first; later viewer has no provider SDK/key/direct upload and displays provenance/evidence states | Full UI reuse is rejected for the first PoC; selective later reuse is **RECOMMENDATION** (`docs/research/pre-astra/06-google-video-analyzer.md:255-317`, `docs/research/pre-astra/12-adversarial-critic.md:310-327`) |
| Evidence mapping | Explicit rule separating provider claims, human verification, semantic timing, and measured PTS/frame facts | Provider-seeing-media is not enough; mapping is **NOT_OBSERVED** |
| Raw provider payload | Retention class, access control, TTL/deletion, redaction, and digest if retained | Provider retention/deletion is **NOT_OBSERVED** (`docs/research/pre-astra/11-security-reuse.md:420-442`) |
| Code reuse | Exact copied files/assets/dependencies, license/notice review, security review, provenance, rollback | Snapshot preservation is **OBSERVED**; product reuse remains **RECOMMENDATION** (`docs/research/pre-astra/11-security-reuse.md:269-367`) |

## 5. Safe cross-memo disposition

For the Astra review, the bounded disposition should be:

1. **Preserve the Google snapshot unchanged.** Treat it as source evidence and
   a visual/interaction reference. Do not add providers, archive integration,
   or a new key path to it (`docs/research/pre-astra/06-google-video-analyzer.md:259-268`,
   `:319-339`).
2. **Run the first experiment as local retrieval plus a versioned ranked
   artifact.** Include source identity, policy status, evidence state, failure
   state, and negative-egress/security-test results. Do not use the full UI as
   the experiment's architecture.
3. **If a viewer is later justified, reimplement only the review interaction
   against the approved result contract.** A marker seeks a source; it does
   not certify a cut, identity, consent, or publish permission.
4. **Keep all cloud paths outside the first gate.** A later cloud experiment
   requires source- and artifact-specific authorization, server-side secrets,
   retention/deletion evidence, and an explicit provider comparison on the
   same frozen fixture. The Google assessment's benchmark suggestion is not a
   current quality or privacy result (`docs/research/pre-astra/06-google-video-analyzer.md:270-305`).
5. **Keep reference code reference-only until the exact reuse decision is
   recorded.** “Wrapper,” “adapter,” and “visual inspiration” are not blanket
   licenses or security approvals (`docs/research/pre-astra/11-security-reuse.md:286-329`).

## Final decision

**Status: NOT APPROVED — SECURITY/UI BOUNDARY INCOMPLETE.**

The three reviewed memos support a narrow, local, provenance-preserving
retrieval experiment and preservation of the Google prototype as an evidence
fixture. They do not support deploying the prototype, treating its semantic
markers as measured cuts, claiming a live credential leak, claiming that local
processing proves privacy or consent, or assuming that a provider response is
`VISUALLY_OBSERVED` merely because media was sent to a model.

The next gate is evidence, not more UI polish: source-policy authorization,
negative-egress tests, secret-boundary tests, provenance tamper checks,
evidence-class mapping, and a minimal result contract that a later viewer can
render without inheriting Gemini transport or credential assumptions. Until
those artifacts exist, the UI remains a snapshot/reference surface and the
cloud/security claims remain **INFERENCE**, **NOT_OBSERVED**, or
**RECOMMENDATION** as marked above.
