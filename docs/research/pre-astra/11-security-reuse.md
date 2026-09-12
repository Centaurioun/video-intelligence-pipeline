# Phase 0.5 — Security, Privacy, Secrets, and Reuse Boundary

**Stream:** K — security/reuse audit before Astra architecture approval
**Status:** architecture evidence and recommendations only; no production implementation approved
**Workspace inspection:** 2026-09-12
**Scope:** child/student footage, local-first processing, secrets, reference-code reuse, AGPL/unlicensed sources, and external-vs-vendored boundaries.

## 1. Executive decision

The archive must be treated as high-sensitivity media because the stated query
set explicitly includes children and students: a teacher correcting a student's
arm, synchronized student movement, and children at a ballet barre
([`Video_Intelligence_Pipeline_Raporu_v1.0.md:100-108`](../../../Video_Intelligence_Pipeline_Raporu_v1.0.md#L100)).
The repository's report already identifies local processing as having a privacy
advantage for child/student footage and distinguishes local, cloud-frame, and
cloud-video exposure ([`Video_Intelligence_Pipeline_Raporu_v1.0.md:931-940`](../../../Video_Intelligence_Pipeline_Raporu_v1.0.md#L931);
[`Video_Intelligence_Pipeline_Raporu_v1.0.md:1955-1969`](../../../Video_Intelligence_Pipeline_Raporu_v1.0.md#L1955)).

The resulting architecture gate is:

> **Local-only is the default policy for raw archive media. Cloud analysis is an explicit, per-source/per-job exception that must be authorized before any frame or video leaves the local trust boundary.**

This is an architecture control, not a conclusion about consent, ownership,
law, or a provider's contractual terms. Those facts are **NOT_OBSERVED** in the
workspace and must not be inferred from “personal use.”

Three additional decisions follow:

1. **No browser-held provider keys.** The Google Video Analyzer snapshot injects
   `GEMINI_API_KEY` into a Vite client build; this is a verified credential
   exposure pattern, not a production boundary
   ([`prototypes/google-video-analyzer/vite.config.ts:5-16`](../../../prototypes/google-video-analyzer/vite.config.ts#L5)).
2. **No source-code reuse from AGPL or unlicensed/reference-only sources by
   default.** VDF remains a pinned external CLI/tool candidate; the unlicensed
   projects remain evidence maps; permissive-license snapshots still require
   attribution and security review.
3. **No destructive cleanup or source mutation.** The project rules preserve
   originals and forbid automatic duplicate deletion
   ([`AGENTS.md:13-19`](../../../AGENTS.md#L13)); reference implementations that
   delete uploads, rename/delete object keys, or clean originals are not
   acceptable ingestion behavior.

## 2. Evidence labels used in this note

- **OBSERVED** — directly stated or statically inspected at a recorded local
  path/revision. It does not imply runtime validation.
- **INFERENCE** — an architecture consequence reasoned from observed evidence;
  it is not a claim about a person's identity, consent, or a provider's legal
  obligations.
- **NOT_OBSERVED** — the repository does not establish the fact. It remains an
  explicit gate, not a silently filled assumption.
- **RECOMMENDATION** — a proposed control for the future approved design.

The repository's general evidence classes (`MEASURED`, `MATCHED`,
`VISUALLY_OBSERVED`, and `EDITORIAL_INFERENCE`) remain separate from these
security-review labels ([`AGENTS.md:9-19`](../../../AGENTS.md#L9)). A semantic
observation such as “three students jump” must not become consent, identity,
authorization, or a frame-accurate edit fact.

## 3. Protected-media threat model

### 3.1 What is in scope

| Asset | Status | Security implication |
|---|---|---|
| Original video and audio | **OBSERVED as required project input** | May contain faces, voices, names, locations, schedules, and identifiable minors. Treat as high sensitivity even when no face/voice classifier has run. |
| Analysis proxy and extracted frames | **OBSERVED design concept** | A “proxy” or frame is still sensitive footage; downscaling does not make it non-sensitive. The report proposes a local cache/proxy before indexing ([`Video_Intelligence_Pipeline_Raporu_v1.0.md:1927-1949`](../../../Video_Intelligence_Pipeline_Raporu_v1.0.md#L1927)). |
| Embeddings, transcripts, descriptions, and evidence frames | **INFERENCE** | Derived artifacts can enable retrieval or reveal content; they require the same source policy and access control as the source unless a later review proves otherwise. |
| Editorial scores, crop suitability, and reel plans | **OBSERVED as report schema** | They are inferences, not permissions. They must not be used to publish or export footage without an approved review boundary ([`Video_Intelligence_Pipeline_Raporu_v1.0.md:1430-1486`](../../../Video_Intelligence_Pipeline_Raporu_v1.0.md#L1430)). |
| API keys, provider tokens, cloud object URLs, cookies | **OBSERVED risk in references** | Secrets must never enter source, browser bundles, request logs, evidence records, or ordinary job metadata. |
| Child/student consent, release status, retention instruction, and ownership | **NOT_OBSERVED** | Do not infer any of these from file location, Drive access, a filename, a model output, or “personal use.” |

### 3.2 Threats and architecture consequences

| Threat | Evidence | Consequence |
|---|---|---|
| A raw video or frame is unintentionally sent to a third-party model | Report's cloud-frame/cloud-video comparison and provider branches ([`Video_Intelligence_Pipeline_Raporu_v1.0.md:1955-1969`](../../../Video_Intelligence_Pipeline_Raporu_v1.0.md#L1955)); Google prototype performs browser-side upload ([`prototypes/google-video-analyzer/PHASE_0_RESEARCH_NOTE.md:28-40`](../../../prototypes/google-video-analyzer/PHASE_0_RESEARCH_NOTE.md#L28)) | Enforce a preflight policy gate before provider invocation. `local_only` must be a hard deny, not a UI hint. Record intended egress and reject if policy is absent. |
| A leaked provider key permits unbounded upload/cost/access | Prototype's Vite client injection ([`prototypes/google-video-analyzer/PHASE_0_RESEARCH_NOTE.md:66-77`](../../../prototypes/google-video-analyzer/PHASE_0_RESEARCH_NOTE.md#L66)) | Keep credentials in a server-side adapter or OS secret store. The browser submits a job identifier, never a provider key. Redact headers, request bodies, exceptions, and provider responses. |
| A source is deleted or renamed during failed/successful processing | Project preservation rule ([`AGENTS.md:13-17`](../../../AGENTS.md#L13)); AWS sample deletes/renames source objects ([`reference-pack/multi_modal_video_search/NOTES.md:73-87`](../../../reference-pack/multi_modal_video_search/NOTES.md#L73)); indexing sample deletes downloaded originals ([`reference-pack/indexing_tooling/NOTES.md:67-76`](../../../reference-pack/indexing_tooling/NOTES.md#L67) | Ingest must be read-only against the master source. Proxies, chunks, and provider uploads receive separate derived IDs and scoped cleanup. Cleanup may remove only derived temporary artifacts after an auditable retention decision. |
| A remote URL is used as an unrestricted fetch/proxy | Crop & Seek's unrestricted caller-supplied image fetch is explicitly flagged ([`reference-pack/crop_seek/NOTES.md:83-101`](../../../reference-pack/crop_seek/NOTES.md#L83)) | Do not fetch arbitrary URLs. If remote input is later allowed, use an allowlist, scheme/host policy, size/time limits, redirect checks, content-type validation, and an egress audit. Local archive paths should not be converted into public URLs. |
| A mutable cache or provider index becomes the only record | Reference integrations omit durable provenance, source revisions, or tenant/audit controls (for example [`reference-pack/creator_discovery/NOTES.md:89-108`](../../../reference-pack/creator_discovery/NOTES.md#L89)) | Canonical local provenance remains authoritative: source hash, analyzed revision, run/profile, provider/model, prompt/schema, egress decision, and result evidence class. Provider indexes are rebuildable derivatives. |
| A model output is mistaken for permission or exact timing | Report separates semantic AI from deterministic PTS/frame refinement ([`Video_Intelligence_Pipeline_Raporu_v1.0.md:156-172`](../../../Video_Intelligence_Pipeline_Raporu_v1.0.md#L156)); prototype timecodes are semantic claims ([`prototypes/google-video-analyzer/PHASE_0_RESEARCH_NOTE.md:42-51`](../../../prototypes/google-video-analyzer/PHASE_0_RESEARCH_NOTE.md#L42) | Keep `VISUALLY_OBSERVED`/`EDITORIAL_INFERENCE` separate from measured PTS/frame evidence and from release/publish authorization. |

### 3.3 Required source-policy fields

**RECOMMENDATION:** every canonical source record should carry a policy object
before analysis can start. The exact schema remains a pre-implementation design
decision, but it must express at least:

```text
source_policy:
  sensitivity: HIGH_CHILD_STUDENT | OTHER | UNKNOWN
  processing_mode: LOCAL_ONLY | CLOUD_APPROVED
  allowed_providers: []
  allowed_artifacts: RAW_VIDEO | SELECTED_FRAMES | DERIVED_FEATURES
  approval_ref: required for CLOUD_APPROVED
  approved_at: timestamp
  retention_class: explicit value, not an implicit default
```

`UNKNOWN` must fail closed to `LOCAL_ONLY`. A filename such as `ballet_final`
cannot downgrade sensitivity. Approval should be bound to the source content
hash and the specific provider/job purpose; copying a file or changing its
revision must require a new policy evaluation.

## 4. Local-first architecture: benefit and limits

### 4.1 Benefits that are actually supported by the evidence

**OBSERVED:** the report proposes Google Drive as the master source, a local
cache and analysis proxy, then local indexing, with final edits returning to the
original ([`Video_Intelligence_Pipeline_Raporu_v1.0.md:1927-1949`](../../../Video_Intelligence_Pipeline_Raporu_v1.0.md#L1927)). It lists no API cost, the archive not leaving the computer, and no vendor lock-in as local-mode advantages, while acknowledging setup and performance costs
([`Video_Intelligence_Pipeline_Raporu_v1.0.md:931-951`](../../../Video_Intelligence_Pipeline_Raporu_v1.0.md#L931)).

**INFERENCE:** local-first reduces the default number of external recipients and
keeps raw-media access within a smaller, inspectable trust boundary. It also
allows source hashing, FFprobe/PTS inspection, dedupe, and evidence storage to
remain under one policy owner. It does **not** make the Mac, Drive mount, local
proxy, model runtime, or vector DB automatically secure.

### 4.2 Recommended trust boundaries

```text
Google Drive master (read-only source)
        |
        v
Local intake + hash/FFprobe + policy gate
        |
        +--> local proxy / frames / embeddings / vector DB
        |
        +--> optional cloud-egress gate (explicit approval only)
        |       |
        |       +--> selected frames or candidate video, never implicit archive upload
        |
        v
Local canonical provenance + audit ledger
        |
        v
Review UI -> deterministic refinement -> export/render
```

**RECOMMENDATION:** make the local canonical database and provenance ledger the
system of record. Cloud provider indexes, cached HLS URLs, model outputs, and
remote vectors are revocable/rebuildable derivatives. The report's canonical
segment/provenance idea is useful, but the listed schema is a proposal, not an
approved implementation ([`Video_Intelligence_Pipeline_Raporu_v1.0.md:1430-1486`](../../../Video_Intelligence_Pipeline_Raporu_v1.0.md#L1430)).

Minimum controls for this boundary:

- read-only master-source access for inventory and analysis; no source deletion,
  move, or rename from an analyzer;
- content hash plus source revision and Drive identity; do not use paths or
  provider IDs as the only identity;
- local derived-artifact directories outside the repository, encrypted or
  access-controlled according to the host environment;
- pseudonymous IDs in logs and UI where a path or filename may identify a
  student, family, school, or location;
- explicit cloud-egress decision and reason recorded before upload;
- provider response and model/prompt/schema revision recorded separately from
  measured and matched evidence;
- no raw frames, transcript text, or secrets in ordinary debug logs;
- separate review/publish/export capability from indexing capability.

### 4.3 What local-first does not prove

The following are **NOT_OBSERVED** and must not be stated as achieved:

- whether Drive permissions or local filesystem permissions are correctly
  restricted;
- whether any provider retains uploaded video/frames or uses them for training;
- whether student/child releases, guardian permissions, or deletion requests
  exist;
- whether local model weights or vector stores are encrypted;
- whether a local compromise, backup, sync client, crash dump, or OS thumbnail
  cache can expose media;
- whether local retrieval quality matches a cloud provider;
- whether the current model/API prices, retention terms, or endpoints remain
  current.

## 5. Secrets architecture

### 5.1 Verified findings

The Google prototype is a direct browser-to-provider application: its API client
uploads the browser file and calls the model, with no backend, durable audit, or
retention layer ([`prototypes/google-video-analyzer/PHASE_0_RESEARCH_NOTE.md:15-40`](../../../prototypes/google-video-analyzer/PHASE_0_RESEARCH_NOTE.md#L15)).
`vite.config.ts` defines both `process.env.API_KEY` and
`process.env.GEMINI_API_KEY` from the build environment
([`prototypes/google-video-analyzer/vite.config.ts:5-16`](../../../prototypes/google-video-analyzer/vite.config.ts#L5)).
The prototype research note correctly classifies this as a verified security
issue and says the snapshot must not be deployed as a production provider
implementation ([`prototypes/google-video-analyzer/PHASE_0_RESEARCH_NOTE.md:66-77`](../../../prototypes/google-video-analyzer/PHASE_0_RESEARCH_NOTE.md#L66)).

Other references show the same class of failure:

- SAGE statically exposes browser `localStorage` key handling and backend raw
  API-key persistence in SQLite; auth sufficiency is not established
  ([`reference-pack/sage/NOTES.md:73-87`](../../../reference-pack/sage/NOTES.md#L73)).
- Video DeepResearch logs a full request JSON before extracting a client-supplied
  key and has no observed durable authz/provenance boundary
  ([`reference-pack/twelve_labs_video_deepresearch/NOTES.md:71-79`](../../../reference-pack/twelve_labs_video_deepresearch/NOTES.md#L71)).
- Brand Integration Assistant has a targeted finding that a GET route returns a
  configured API token, with no observed middleware/auth guard; its reset/delete
  controls are also not reusable ([`reference-pack/brand_integration_assistant/NOTES.md:91-111`](../../../reference-pack/brand_integration_assistant/NOTES.md#L91)).
- Indexing-Tooling keeps an API key in Streamlit session state, and its source
  includes browser-cookie and insecure-TLS approaches that must not transfer
  ([`reference-pack/indexing_tooling/NOTES.md:23-28`](../../../reference-pack/indexing_tooling/NOTES.md#L23);
  [`reference-pack/indexing_tooling/NOTES.md:67-76`](../../../reference-pack/indexing_tooling/NOTES.md#L67)).

The workspace secret scan found no high-confidence literal matches in intended
version-controlled files, but deliberately excluded ignored external checkouts
and the local `.env.local`; its content is **NOT_OBSERVED** and the scan is not a
historical guarantee ([`docs/audits/SECRET_SCAN.md:3-31`](../../../docs/audits/SECRET_SCAN.md#L3)).

### 5.2 Required boundary

**RECOMMENDATION:** provider credentials belong only in a server-side/provider
adapter process or an OS-backed secret store. They must not be:

- compiled into browser JavaScript;
- accepted from a browser request as a provider key;
- written to SQLite, localStorage, job JSON, provenance, embeddings, or
  evidence records;
- included in request-body logs, trace attributes, exception strings, or UI
  diagnostics;
- returned by a “configuration,” health, or GET route;
- used to authorize a different tenant/source than the one bound to the job.

The browser/UI should send an authenticated local job request containing a
canonical source/run identifier and policy reference. The provider adapter
resolves the secret internally, applies an allowlisted provider/model/profile,
and returns only redacted status and normalized results. A future multi-user
deployment additionally needs explicit identity, authorization, tenant
isolation, and rotation/revocation decisions; all are **NOT_OBSERVED** today.

### 5.3 Secret-handling acceptance gates

Before any provider adapter is approved, a test must demonstrate:

1. a bundle scan contains no provider-key value or key-shaped build substitution;
2. a request made without a server-side secret fails closed;
3. an invalid/expired/revoked key does not fall back to another provider or
   local default with broader access;
4. logs and error payloads contain provider name/status, not secret material or
   raw request bodies;
5. key rotation does not require changing source, browser code, or media
   records;
6. cloud-egress policy denies a `LOCAL_ONLY` source even when a valid key is
   configured.

## 6. Security findings from the reference pack

These are static findings at the revisions named in the cited notes. They are
not claims that the upstream projects are currently vulnerable, nor runtime
penetration-test results.

| Reference/revision | **OBSERVED** finding | Architecture disposition |
|---|---|---|
| `videoduplicatefinder`, `657605427548d37f4b49402cd57b152588671c0a` | VDF has delete-capable actions; its partial offsets are rounded/approximate seconds, and its scan/AI caches are not canonical provenance ([`reference-pack/videoduplicatefinder/NOTES.md:23-49`](../../../reference-pack/videoduplicatefinder/NOTES.md#L23)). | Keep as external pinned CLI candidate only. Treat output as `MATCHED`; require human/benchmark gate before canonical mapping; never enable automatic deletion. |
| `multi_modal_video_search`, `9f6dc2edf20e11f40486b31b89aefe83778a633f` | Worker behavior can rename an S3 key and delete the original; other input/proxy paths delete objects ([`reference-pack/multi_modal_video_search/NOTES.md:73-87`](../../../reference-pack/multi_modal_video_search/NOTES.md#L73)). | Do not reuse worker mutation/cleanup. Any future cloud adapter writes to a separate derived namespace and leaves source immutable. |
| `sage`, `fe6facc507fb7b65e806adc45224b971aca3fc1e` | Browser localStorage key handling, raw API keys in SQLite, presigned playback URLs, and provider-shaped routes are visible; production auth is not established ([`reference-pack/sage/NOTES.md:73-87`](../../../reference-pack/sage/NOTES.md#L73)). | Reimplement job-state/coverage concepts only. Do not copy credential handling or assume signed URLs solve authorization/retention. |
| `twelve_labs_content_intelligence`, `21f5fa5f970bb7908a4e8043ca17d244a66d9470` | Literal default Flask secret, debug server mode, session-only state, untracked upload directory risk, and temporary-upload deletion are reported ([`reference-pack/twelve_labs_content_intelligence/NOTES.md:71-87`](../../../reference-pack/twelve_labs_content_intelligence/NOTES.md#L71)). | Structured-analysis UI is conceptual only. No default secrets, debug server, session-only archive state, silent fallback, or automatic source deletion. |
| `twelve_labs_video_deepresearch`, `07efb1f0c267caa050b5470ca49b60aae9eb1f95` | Full request JSON is logged before a client-supplied key is extracted; temporary upload cleanup conflicts with source preservation ([`reference-pack/twelve_labs_video_deepresearch/NOTES.md:71-85`](../../../reference-pack/twelve_labs_video_deepresearch/NOTES.md#L71)). | Optional post-retrieval enrichment only after a redacted, bounded, policy-gated handoff. Never accept user-supplied provider keys. |
| `indexing_tooling`, `9bff310264ebd466c99a569cba9d111c570de003` | Browser-cookie extraction/insecure TLS and deletion of downloaded originals/chunks are reported ([`reference-pack/indexing_tooling/NOTES.md:67-76`](../../../reference-pack/indexing_tooling/NOTES.md#L67)). | Do not use for archive acquisition. Preserve only bounded batch/progress ideas. |
| `crop_seek`, `b57bdbc3e9408f24462dec9f2e9e99fc488bb43d` | Caller-supplied remote-image proxy performs unrestricted fetch; no auth, rate limit, tenant boundary, or durable provenance was observed ([`reference-pack/crop_seek/NOTES.md:83-101`](../../../reference-pack/crop_seek/NOTES.md#L83)). | Reimplement crop-query UX behind validated local inputs or an allowlisted fetch service. Do not expose arbitrary URL fetch. |
| `brand_integration_assistant`, `88431c98c64f0ead7621a316a0faf7c0bedb6888` | Credential-returning route, no observed middleware/auth guard, destructive reset/delete paths, and no tenant/audit/retention controls ([`reference-pack/brand_integration_assistant/NOTES.md:91-111`](../../../reference-pack/brand_integration_assistant/NOTES.md#L91)). | Do not use routes or ranking implementation. Reimplement only normalized candidate metadata and review concepts. |
| Google Video Analyzer snapshot, local Phase-0 copy | Browser direct upload/model call, no cancellation/retention/audit, and semantic function-call timecodes ([`prototypes/google-video-analyzer/PHASE_0_RESEARCH_NOTE.md:22-51`](../../../prototypes/google-video-analyzer/PHASE_0_RESEARCH_NOTE.md#L22)). | Preserve as a snapshot. UI concepts may be reimplemented later behind a server-side provider-neutral boundary; do not refactor the snapshot in Phase 0. |

## 7. Licensing and code-reuse boundary

This section records engineering provenance and release gates, not legal advice.
The report itself says that public GitHub visibility is not unrestricted reuse
and recommends binaries/CLIs, API calls, or reimplementation of patterns over
blind copying ([`Video_Intelligence_Pipeline_Raporu_v1.0.md:2456-2470`](../../../Video_Intelligence_Pipeline_Raporu_v1.0.md#L2456)).

### 7.1 Source classes

| Class | Evidence | Allowed Phase-0 use | Not approved |
|---|---|---|---|
| **AGPL/source-sensitive — VDF** | VDF notes record an AGPLv3 declaration and `copy_source: false`; the targeted external checkout's source headers also identify the GNU Affero GPL. [`reference-pack/videoduplicatefinder/NOTES.md:51-81`](../../../reference-pack/videoduplicatefinder/NOTES.md#L51) | Read-only analysis; record the pinned SHA; later evaluate a separately installed/pinned CLI boundary and obtain explicit licensing approval. | Copying/linking source into `src/`, vendoring raw code, shipping an unreviewed binary, or treating CLI wrapping as automatically obligation-free. |
| **No declared license / permission NOT_OBSERVED** | Video2Reel says no actual license and that its README placeholder is not a grant ([`reference-pack/video2reel/NOTES.md:1-13`](../../../reference-pack/video2reel/NOTES.md#L1)); Content Intelligence, DeepResearch, Indexing-Tooling, and Creator Discovery likewise report no usable/declaratory license ([`reference-pack/twelve_labs_content_intelligence/NOTES.md:1-14`](../../../reference-pack/twelve_labs_content_intelligence/NOTES.md#L1); [`reference-pack/twelve_labs_video_deepresearch/NOTES.md:1-14`](../../../reference-pack/twelve_labs_video_deepresearch/NOTES.md#L1); [`reference-pack/indexing_tooling/NOTES.md:1-14`](../../../reference-pack/indexing_tooling/NOTES.md#L1); [`reference-pack/creator_discovery/NOTES.md:52-60`](../../../reference-pack/creator_discovery/NOTES.md#L52)) | Read the notes/path maps and reimplement general ideas independently, preserving provenance and avoiding copied expression. | Copying source, copying substantial code structure without clearance, shipping dependencies/assets, or inferring permission from public visibility/fork status. |
| **Source-declared MIT but packaging caveat** | SAGE README says MIT but no standalone license was observed, so the note marks this only partially verified ([`reference-pack/sage/NOTES.md:1-13`](../../../reference-pack/sage/NOTES.md#L1)); exact source reuse is still not approved. | Treat as conceptual evidence pending a complete license/notice check. | Copying raw source or credentials because “MIT” appears in README. |
| **Declared MIT snapshots retained** | Twelve Labs Claude plugin, evaluation framework, and Recurser have selected LICENSE files in the pack ([`reference-pack/twelve_labs_claude_plugin/source/LICENSE:1-20`](../../../reference-pack/twelve_labs_claude_plugin/source/LICENSE#L1); [`reference-pack/video_embeddings_evaluation_framework/source/LICENSE:1-20`](../../../reference-pack/video_embeddings_evaluation_framework/source/LICENSE#L1); [`reference-pack/recurser/source/LICENSE.md:1-20`](../../../reference-pack/recurser/source/LICENSE.md#L1)). | Only exact selected files, with attribution/notice preservation and a separate security review; concepts may still be reimplemented. | Assuming MIT makes provider coupling, keys, unsafe cleanup, or omitted files reusable. |
| **Prototype Apache-2.0 headers** | Google snapshot files carry SPDX Apache-2.0 and Google copyright headers, e.g. [`prototypes/google-video-analyzer/api.ts:1-4`](../../../prototypes/google-video-analyzer/api.ts#L1) and [`functions.ts:1-18`](../../../prototypes/google-video-analyzer/functions.ts#L1). | Retain snapshot with its headers; if code is ever reused, preserve notices and perform dependency/license review. | Treating the Apache header as approval to deploy the browser-key architecture or to omit third-party dependency obligations. |

### 7.2 What “reference-only” means here

**OBSERVED:** the curated pack is the default evidence surface; unlicensed or
strong-copyleft sources are represented by immutable source-path maps while raw
source remains in ignored `external/`. The pack explicitly says it is evidence,
not a vendored dependency or endorsement
([`reference-pack/README.md:3-22`](../../../reference-pack/README.md#L3)). The
manifest states that raw snapshots are retained only for declared permissive
licenses and that external checkouts are shallow, sparse, detached, ignored,
and not automatically updated ([`reference-pack/manifest.yaml:5-13`](../../../reference-pack/manifest.yaml#L5)).

**RECOMMENDATION:** “reference-only” must be enforced as a build and review
boundary, not just a note:

- no imports, package dependencies, submodules, or copied source from
  `external/`;
- no automatic copying from a reference pack into `src/`;
- every adapted concept gets a provenance entry with source URL, SHA, capture
  date, original path, and adaptation classification;
- a license inventory and security review precede any distribution or
  deployment path;
- generated assets, media, model weights, caches, vector stores, credentials,
  and raw unapproved source remain excluded;
- map-only records are sufficient for audit traceability; absence of a copied
  source snapshot is intentional, not missing evidence.

### 7.3 AGPL-specific architecture implication

The VDF evidence supports a useful operational seam—headless CLI output over
duplicate/provenance matching—but its source is marked AGPLv3 and raw snapshots
were intentionally not committed ([`reference-pack/videoduplicatefinder/NOTES.md:51-72`](../../../reference-pack/videoduplicatefinder/NOTES.md#L51)).

**INFERENCE:** a separate, pinned process boundary is easier to audit than
embedding VDF code into the application and keeps the project-owned data model
independent. It does **not** establish that a wrapper, binary distribution,
network service, or combined deployment has no license obligations.

**RECOMMENDATION:** before selecting VDF for a shipped product or hosted
service, obtain an explicit license review for the exact deployment model. Until
then, classify VDF as `USE AS EXTERNAL TOOL / WRAP / BENCHMARK ONLY`, store only
normalized output plus run/settings provenance, and never copy its source into
the product.

## 8. External versus vendored policy

### 8.1 Current boundary (keep)

**OBSERVED:** `external/` is an ignored research area; reference checkouts are
shallow/sparse/detached and are not automatically updated
([`reference-pack/manifest.yaml:9-13`](../../../reference-pack/manifest.yaml#L9)).
`reference-pack/<id>/source/` contains only selected snapshots for declared
permissive-license sources; map-only references retain exact paths and rationale
([`reference-pack/README.md:7-18`](../../../reference-pack/README.md#L7);
[`reference-pack/manifest.yaml:5-7`](../../../reference-pack/manifest.yaml#L5)).

**RECOMMENDATION:** preserve this boundary through Phase 0.5 and Astra review.
Do not turn `external/` into a dependency cache or copy a complete checkout to
make implementation convenient. Keep third-party source immutable; use a
wrapper/adaptor only after a decision record names the exact SHA, interface,
license class, security exclusions, and rollback path.

### 8.2 Approval path for a future dependency

An external project may move from evidence to an approved dependency only after
all gates pass:

1. exact upstream identity, commit, and capture date are recorded;
2. license and notices are present and compatible with the intended release
   and deployment model; “public,” “fork,” or “README says MIT” is insufficient;
3. secret history, unsafe endpoints, destructive actions, upload retention, and
   dependency tree are reviewed;
4. the integration is isolated behind a provider/tool adapter with explicit
   input/output schema and timeout/cancellation behavior;
5. source preservation is tested: original media survives success, failure,
   cancellation, and retry;
6. output precision and evidence class are tested; semantic seconds cannot be
   silently promoted to frame/PTS cuts;
7. `scripts/verify-workspace.sh` and the secret audit pass; no keys, media,
   caches, weights, or vectors enter the repository;
8. the decision is recorded as an ADR before implementation.

## 9. Pre-Astra security/reuse gates

These are **RECOMMENDATION** gates for architecture approval, derived from the
observed failures above:

### Gate A — protected-media policy

- A source with unknown policy is local-only and cannot reach a cloud adapter.
- Child/student footage has an explicit high-sensitivity classification.
- Cloud approval is bound to source hash, provider, artifact type, purpose, and
  retention decision.
- A failed policy check blocks the job before file/frame extraction for cloud
  upload.

### Gate B — secrets

- No provider key in browser bundles, source, logs, job records, or evidence.
- Provider adapters resolve server-side secrets only and expose redacted status.
- Rotation/revocation and failure behavior are tested.
- The ignored `.env.local` remains local; its content is not inspected or copied.

### Gate C — preservation and audit

- Master media is read-only to the pipeline.
- Proxy/chunk cleanup is scoped to derived artifacts and is auditable.
- Every provider call records provider/model/profile, source hash, artifact type,
  policy decision, prompt/schema revision, timestamps, and result evidence class.
- No cloud URL, presigned URL, transcript, or frame is treated as permanent
  canonical provenance without a local record.

### Gate D — reference/code reuse

- `external/` remains ignored and immutable; map-only sources are not imported.
- AGPL VDF is external-tool-only pending exact deployment review.
- Unlicensed references are concept/benchmark evidence only.
- Permissive snapshots retain notices and receive the same security review as
  new code.
- No dependency is approved solely because it appears in a public GitHub repo.

### Gate E — security regression tests

At minimum, the eventual PoC must demonstrate:

- a local-only child/student source never creates a provider upload request;
- a deliberately injected browser key is not accepted or propagated;
- a request containing a key is not written to logs;
- provider failure, cancellation, retry, and cleanup preserve the original;
- arbitrary remote URL input is rejected unless explicitly allowlisted;
- tampering with a provenance record is detectable;
- a semantic candidate is visibly labeled as non-frame-accurate until local
  FFmpeg/PTS refinement succeeds;
- the workspace verifier and secret audit remain clean.

## 10. Open questions and explicit non-claims

The following remain **NOT_OBSERVED** and require owner decisions or targeted
verification before production architecture:

- applicable jurisdiction, consent/guardian-release status, data-subject
  rights, contractual restrictions, or institutional policy for the footage;
- Drive and local-host access-control configuration, backup/sync behavior, and
  disk encryption;
- cloud-provider retention, training use, region, deletion guarantees, and
  contractual commitments for any candidate provider;
- current provider/API/model behavior, costs, limits, and security posture;
- whether an exact VDF CLI deployment can be licensed for the eventual release
  model;
- complete transitive license/notice inventories for any future dependency;
- production authentication, authorization, tenant isolation, key rotation,
  revocation, incident response, and audit retention;
- whether the prototype's Apache-2.0 headers are accompanied by all required
  third-party notices in the original distribution.

Until these questions are resolved, the safe architecture posture is:

> **Local-only archive core, explicit egress deny-by-default, server-side secrets, immutable originals, evidence-labeled outputs, map-only/unlicensed references, and no production reuse of observed insecure patterns.**

## 11. Source register

Primary sources inspected for this note:

- [`AGENTS.md`](../../../AGENTS.md) — Phase-0 preservation, secret, external,
  and evidence-class rules.
- [`Video_Intelligence_Pipeline_Raporu_v1.0.md`](../../../Video_Intelligence_Pipeline_Raporu_v1.0.md)
  — stated child/student examples, local/cloud roles, provenance, and license
  discussion.
- [`reference-pack/README.md`](../../../reference-pack/README.md),
  [`reference-pack/manifest.yaml`](../../../reference-pack/manifest.yaml), and
  [`reference-pack/selection-manifest.json`](../../../reference-pack/selection-manifest.json)
  — curation and external/vendored boundaries.
- [`prototypes/google-video-analyzer/PHASE_0_RESEARCH_NOTE.md`](../../../prototypes/google-video-analyzer/PHASE_0_RESEARCH_NOTE.md)
  and [`vite.config.ts`](../../../prototypes/google-video-analyzer/vite.config.ts)
  — direct upload and client-key exposure finding.
- [`docs/audits/SECRET_SCAN.md`](../../../docs/audits/SECRET_SCAN.md) — current
  workspace scan boundary and non-claim.
- VDF, multi-modal search, SAGE, Content Intelligence, Video DeepResearch,
  Indexing-Tooling, Crop & Seek, Brand Integration Assistant, Creator Discovery,
  Video2Reel, Recurser, and Claude plugin notes under
  [`reference-pack/`](../../../reference-pack/) — pinned revisions, security
  findings, license observations, and reuse classifications.
