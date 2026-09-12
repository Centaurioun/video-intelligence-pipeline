# Pre-ASTRA assessment 06: Google Video Analyzer

## Scope and review context

This is a static, source-level assessment of the preserved Google/Gemini Video
Analyzer snapshot. It does not modify or refactor
`prototypes/google-video-analyzer/`. The source snapshot, its Phase-0 note, and
the governing project documents were inspected locally; no credentials were
read, no dependencies were installed, and no networked or end-to-end run was
performed.

Review context:

- Review `HEAD`: `7ccc7cd4523deea5247db2d2fa97cd4c707e1d95`
  (`docs: record final phase 0 verification`, 2026-09-12).
- The prototype and its research note were imported by
  `d284c500fb4ff5359d993d718e167c57b37fcd28`
  (`feat(prototype): import Google Video Analyzer prototype`, 2026-09-12).
- Canonical snapshot: `prototypes/google-video-analyzer/`.
- The Phase-0 source note is
  `prototypes/google-video-analyzer/PHASE_0_RESEARCH_NOTE.md`; it records the
  former inspected source path as
  `/Users/yusuf/Repos/video-intelligence-pipeline/video-analyzer`, and the
  former root copy is absent in the reviewed tree.
- The working tree also contained an unrelated untracked
  `video-intelligence-pipeline-prompt.md`; this assessment does not modify it.

Evidence labels in this note are deliberate:

- **OBSERVED** — directly visible in a tracked file or command result.
- **INFERENCE** — a bounded architectural interpretation of observed source.
- **NOT_OBSERVED** — deliberately not claimed because runtime or external
  evidence was not collected.
- **RECOMMENDATION** — a proposal for the Astra audit or a later approved
  implementation; it is not an authorization to build.

The project guidance treats the prototype as a snapshot and prohibits turning
it into the future provider architecture during Phase 0 (`AGENTS.md:14-16`).
The Astra brief also makes the UI/provider question an audit topic and forbids
production pipeline, provider adapter, database, search UI, or benchmark-harness
implementation during the audit (`docs/audits/ASTRA_ARCHITECTURE_REVIEW_BRIEF.md:35-61`).

## What the snapshot actually contains

All prototype file references below are rooted at the canonical path
`prototypes/google-video-analyzer/`.

**OBSERVED:** This is a small React + Vite browser application. The package
declares React, Vite, D3, `classnames`, `@google/genai`, and
`@google/generative-ai` (`prototypes/google-video-analyzer/package.json:1-25`).
The runtime source uses `@google/genai` in `api.ts` and `functions.ts`; the
second Google package is present in the dependency/import-map surface but has no
observed application import (`prototypes/google-video-analyzer/api.ts:7-7`,
`functions.ts:19-19`, `index.html:8-20`). This package inventory is source
evidence, not a claim that all declared dependencies are needed or compatible
with a future build.

The Phase-0 note accurately summarizes the current split:

- `App.tsx` owns dropped-file, mode, loading, and result state
  (`prototypes/google-video-analyzer/PHASE_0_RESEARCH_NOTE.md:15-26`).
- `VideoPlayer.tsx` renders a local object URL, a native video element,
  scrubber, markers, captions, and seek behavior
  (`prototypes/google-video-analyzer/VideoPlayer.tsx:29-86`,
  `prototypes/google-video-analyzer/VideoPlayer.tsx:106-191`).
- `Chart.tsx` renders numeric timecode values as an SVG/D3 line chart
  (`prototypes/google-video-analyzer/Chart.tsx:26-119`).
- `api.ts` owns the Gemini client, upload/poll flow, and model call
  (`prototypes/google-video-analyzer/api.ts:7-20`,
  `prototypes/google-video-analyzer/api.ts:45-79`).
- `functions.ts` defines the three structured Gemini function declarations
  (`prototypes/google-video-analyzer/functions.ts:21-105`).
- `modes.ts` supplies prompt/UI affordances rather than a durable result schema
  (`prototypes/google-video-analyzer/modes.ts:20-77`; also
  `prototypes/google-video-analyzer/PHASE_0_RESEARCH_NOTE.md:53-58`).

There is no observed application backend, provider adapter, archive index,
persistence layer, canonical source identity, or deterministic frame/PTS
refinement layer (`prototypes/google-video-analyzer/PHASE_0_RESEARCH_NOTE.md:22-26`). The README instructs a
developer to put `GEMINI_API_KEY` in `.env.local` and run Vite locally
(`prototypes/google-video-analyzer/README.md:11-20`). That is a prototype setup
instruction, not a production deployment contract.

## Upload, analysis, and result behavior

**OBSERVED:** A dropped browser file first gets a local preview URL in
`prototypes/google-video-analyzer/App.tsx:99-113`.
`prototypes/google-video-analyzer/api.ts` then converts the browser `File` to a `Blob`, calls
`client.files.upload`, polls `client.files.get` every five seconds while the
file is `PROCESSING`, throws only for `FAILED`, and returns the processed file
object (`prototypes/google-video-analyzer/api.ts:45-76`). The model request sends the caller's text plus the
Gemini file URI/mime type, uses `gemini-2.5-flash`, sets temperature `0.5`, and
enables the supplied function declarations (`prototypes/google-video-analyzer/api.ts:9-40`).

**OBSERVED:** The UI reads only the first returned function call
(`prototypes/google-video-analyzer/App.tsx:84-93`). Its callbacks put the returned `timecodes` into local React
state. The three schemas are:

| Function | Observed payload | UI use |
| --- | --- | --- |
| `set_timecodes` | `time` + `text` strings | captions, paragraph, key moments, haiku, custom list/text |
| `set_timecodes_with_objects` | `time` + `text` + string `objects[]` | table rows |
| `set_timecodes_with_numeric_values` | `time` + numeric `value` | chart points |

The declaration details are in `prototypes/google-video-analyzer/functions.ts:21-105`.
The Phase-0 note correctly warns that these time strings are semantic model
claims, not deterministic edit boundaries
(`prototypes/google-video-analyzer/PHASE_0_RESEARCH_NOTE.md:42-51`).

**INFERENCE:** The prototype's useful data shape is not the function-call
schema itself. The reusable idea is a list of human-readable semantic anchors
that a viewer can inspect and use to seek. A production contract must preserve
the raw provider response separately from a normalized record and must add
source identity, an explicit interval or point interpretation, timing
precision, evidence class, provider/model version, and provenance. A single
`time` string does not express an end boundary and must not silently become an
edit range.

**OBSERVED limitations relevant to reuse:**

- `prototypes/google-video-analyzer/utils.ts:20-26` converts `HH:MM:SS` or `MM:SS` strings to floating-point
  seconds, but has no validation, source-duration check, frame/PTS relation, or
  explicit precision metadata.
- `prototypes/google-video-analyzer/VideoPlayer.tsx:145-167` maps each semantic time to a percentage of the
  browser-reported duration and makes a clickable marker. This is useful for
  exploration, but it does not prove that the marker is a frame-accurate cut.
- `prototypes/google-video-analyzer/App.tsx:110-112` sets `videoError` on upload failure without clearing
  `isLoadingVideo`; `prototypes/google-video-analyzer/App.tsx:67-97` also has no local error/finally path around
  generation. These are additional reasons to treat the component as a UX
  reference rather than production-ready workflow code.
- Upload cancellation, bounded retry/backoff, file deletion/retention, server
  audit, and detailed error reporting are not observed, as recorded in
  `prototypes/google-video-analyzer/PHASE_0_RESEARCH_NOTE.md:28-40`.
- The input surface is drag-and-drop of the first dropped file
  (`prototypes/google-video-analyzer/App.tsx:99-105`), not archive browsing, source selection, or a stable asset
  reference. There is no observed save-to-archive or search integration.

## Reusable UI and timeline concepts

The report proposes preserving the UI while making its backend provider
independent (`Video_Intelligence_Pipeline_Raporu_v1.0.md:138-152`), and later
describes a UI/provider split and semantic-vs-frame-accurate modes
(`Video_Intelligence_Pipeline_Raporu_v1.0.md:1370-1407`). Those are hypotheses
for the Astra review, not settled architecture. The following disposition is
more precise than wholesale reuse:

| Concept | Evidence | Pre-ASTRA disposition |
| --- | --- | --- |
| Local preview beside analysis output | `App.tsx:99-123`, `VideoPlayer.tsx:106-126` | **RECOMMENDATION: REUSE CONCEPT.** Keep the two-pane review relationship, but bind it to a canonical asset reference and server job/result state. |
| Clickable semantic anchors | `VideoPlayer.tsx:145-167`, `App.tsx:263-307` | **RECOMMENDATION: REUSE CONCEPT / SELECTIVE REWRITE.** Keep seekable rows and markers; render evidence class, precision, interval/point semantics, and source identity. |
| Scrubber and keyboard/playback interaction | `VideoPlayer.tsx:50-104`, `VideoPlayer.tsx:128-176` | **RECOMMENDATION: REUSE INTERACTION PATTERN.** Reimplement against measured media metadata and robust lifecycle/error handling. |
| Caption overlay tied to current time | `VideoPlayer.tsx:60-71`, `123-125` | **RECOMMENDATION: REUSE CONCEPT.** Do not present model text as measured captions unless the source/evidence policy says it is transcript or visual observation. |
| Table output for objects | `App.tsx:253-276`, `functions.ts:47-77` | **RECOMMENDATION: REUSE PRESENTATION PATTERN.** Map from a canonical observation list; preserve object claims as `VISUALLY_OBSERVED` only when the media was actually shown to the provider. |
| Numeric timeline chart | `Chart.tsx:26-119`, `modes.ts:58-70` | **RECOMMENDATION: REUSE CONCEPT / REIMPLEMENT DATA BINDING.** Chart editorial estimates separately from measured metrics and label provider/profile/evidence. |
| Mode selector and custom prompt | `modes.ts:20-77`, `App.tsx:125-220` | **RECOMMENDATION: SELECTIVE REUSE ONLY.** Keep the interaction idea; replace free-form prompt modes with approved analysis profiles and provider-independent output contracts. |
| CSS/layout and import-map/Vite setup | `index.css:119-189`, `index.html:8-29`, `vite.config.ts:5-21` | **RECOMMENDATION: INSPIRE, DO NOT COPY WHOLESALE.** The layout can inform a later review client; the build and credential assumptions are not an approved production boundary. |

The strongest candidate for reuse is therefore the interaction grammar:
“select a media item → request an analysis profile → inspect anchored results →
seek the source.” The visual shell can be reimplemented or selectively ported
after the canonical result contract is approved. The Gemini transport, prompt
catalogue, and function declarations should remain confined to a provider/demo
adapter, if retained at all.

## Gemini coupling and credential exposure

**OBSERVED:** Coupling is present at both dependency and behavior levels:

1. `api.ts:7-20` constructs `new GoogleGenAI(...)`, hard-codes
   `gemini-2.5-flash`, and uses Gemini `fileData`/function-declaration request
   fields.
2. `api.ts:45-76` depends on Gemini Files API upload and polling states rather
   than a provider-neutral media job.
3. `functions.ts:19-110` imports Gemini `FunctionDeclaration`/`Type` and binds
   callbacks to Gemini function names.
4. `modes.ts:23-75` prompts explicitly instruct the model to call those
   Gemini-specific functions.
5. `vite.config.ts:5-21` loads environment values during the Vite build and
   defines both `process.env.API_KEY` and `process.env.GEMINI_API_KEY` in the
   client build. `api.ts:12-12` reads the latter in browser-executed code.
6. `README.md:16-20` directs the developer to supply the Gemini key locally;
   `.gitignore:10-14` ignores `*.local`, which protects the file from normal
   tracking but does not make a bundled key safe.

**INFERENCE:** A real key used with this configuration can be recoverable from
the browser bundle or browser execution context. The upload and model request
also happen directly from the client. This is a credential and data-boundary
problem, not merely a provider naming issue. The existing Phase-0 note labels it
as a verified known issue and explicitly says the snapshot must not be deployed
or treated as a production provider implementation
(`prototypes/google-video-analyzer/PHASE_0_RESEARCH_NOTE.md:66-77`).

**NOT_OBSERVED:** The local `.env.local` exists in the reviewed working tree,
but its contents were not opened. The repository secret scan deliberately
excluded that ignored file and reports no matches in intended-to-track files
(`docs/audits/SECRET_SCAN.md:3-15`, `:18-30`). No claim is made about whether a
real key has ever been used, exposed, or revoked. No end-to-end Gemini behavior,
network request, SDK compatibility, retention behavior, or cost was observed
(`prototypes/google-video-analyzer/PHASE_0_RESEARCH_NOTE.md:106-111`).

## Safe future provider separation

The report's provider-independent goal is sound as a direction: core records
should survive a provider change (`Video_Intelligence_Pipeline_Raporu_v1.0.md:178-205`),
and measured, matched, visually observed, and editorial inference values must
remain distinct (`Video_Intelligence_Pipeline_Raporu_v1.0.md:209-250`). The
prototype does not implement that boundary. A future approved design should
make the following separation explicit:

```text
browser review client
        |
        | provider-neutral request/result contract
        v
server-side analysis service
        |
        +-- local adapter
        +-- DeepSeek adapter
        +-- Gemini adapter
        +-- optional future adapter
```

**RECOMMENDATION (architecture-audit input, not implementation approval):**

- The browser should submit an asset reference, analysis profile, optional
  range, and user intent to a server boundary. It should not receive or hold
  provider credentials.
- Provider adapters should own upload/sampling/transport details and return a
  normalized result plus the raw provider payload. Gemini's File API URI,
  function-call names, polling states, and model identifier should not leak
  into the browser contract.
- The normalized result should identify the source asset (stable ID and hash),
  analyzed revision, capture/source path as allowed, provider/model/version,
  request/profile, semantic observations, timing precision, evidence classes,
  and provenance. It should represent a point versus an interval explicitly and
  never infer an end time from a single model time string.
- Semantic windows should remain separate from deterministic refinement. A
  later local FFmpeg/ffprobe stage should establish measured frame/PTS evidence;
  the UI should show the transition rather than silently upgrading a semantic
  marker to a cut boundary. This follows the report's explicit two-layer rule
  (`Video_Intelligence_Pipeline_Raporu_v1.0.md:156-172`).
- Server-side policy must cover authorization, upload consent, retention and
  deletion, size/type limits, bounded retry/backoff, timeout/cancellation,
  cost/rate budgets, idempotency, audit records, and redaction. These controls
  are not present in the snapshot and are not yet specified as approved policy.
- The result renderer should tolerate provider partial failure and preserve
  `NOT_OBSERVED`/uncertain fields rather than fabricating precision. It should
  also distinguish a local preview URL from the canonical analyzed source.

The practical boundary is “reuse the review interaction; rewrite the transport
and data plumbing.” This is safer than trying to make `api.ts` conditionally
call three providers, because its current types, upload lifecycle, and prompts
are Gemini-shaped throughout.

## Reuse, rewrite, and benchmark/demo role

### Reuse versus rewrite decision

**RECOMMENDATION:** Preserve the snapshot unchanged as an evidence fixture and
experimental demo. Reuse its visual and interaction ideas selectively in a
future review client, subject to license/provenance review. Reimplement the
provider boundary, normalized result model, source identity, timing evidence,
error/retention controls, and archive/search integration. Do not convert the
snapshot in place.

This disposition is consistent with the report's broader “wrapper + adapter +
selective rewrite” principle (`Video_Intelligence_Pipeline_Raporu_v1.0.md:2410-2452`),
but the Google snapshot is the UI-shell case, not a ready-made adapter.

### Benchmark surface

**INFERENCE:** The prototype is a useful comparative surface only after an
adapter can feed it the same canonical fixture from Local, DeepSeek, and Gemini.
Its current direct Gemini call cannot by itself establish provider parity. A
bounded benchmark/demo could use a small, consented fixture set and render each
provider's normalized output in the same timeline/table/chart views.

**RECOMMENDATION:** Before freezing a provider, benchmark at least:

- structured-result validity and field completeness;
- semantic event recall/precision against a human-annotated fixture;
- deviation of semantic anchors from measured reference windows, reported as
  uncertainty rather than frame-accuracy unless deterministic evidence exists;
- latency, upload/poll failure rate, cancellation/retry behavior, and partial
  result handling;
- measured cost and retention/deletion behavior for cloud paths; and
- reviewer usefulness of the seekable timeline, table, and chart views.

Acceptance thresholds, dataset size, annotation protocol, and provider/model
versions are **NOT_OBSERVED / NOT_YET_FROZEN** and belong to the Astra audit and
later implementation specification. The report itself lists Gemini FPS
benchmarks, costs, and UI wireframes as future work rather than measured facts
(`Video_Intelligence_Pipeline_Raporu_v1.0.md:2751-2772`).

### Demo surface and prior test claim

The prompt and v1.0 report describe a short, approximately eight-second ballet
video that produced visually plausible, timecoded descriptions
(`video-intelligence-pipeline-prompt.md:1072-1098`,
`Video_Intelligence_Pipeline_Raporu_v1.0.md:138-152`). The claim is useful
context for why this prototype merits preservation, but it is **NOT_OBSERVED in
the current repository run**: the Phase-0 note records no credentialed runtime
exercise, dependency installation, or networked analysis
(`prototypes/google-video-analyzer/PHASE_0_RESEARCH_NOTE.md:106-111`). It should be presented as historical
demo context, not as a current acceptance result.

The safest near-term role is consequently:

1. **Evidence fixture:** preserve the source and note so the audit can inspect
   what was actually imported.
2. **UI/demo surface:** demonstrate semantic anchors, seekable review, tables,
   and numeric timelines with clearly labeled provider/evidence status.
3. **Benchmark harness input:** later, place it behind a provider-neutral test
   adapter and compare outputs on fixed fixtures; do not make the prototype the
   benchmark oracle.
4. **Not production:** do not deploy the client-key path, use it as the archive
   index, or treat its timestamps as frame-accurate editing instructions.

## Decision summary for Astra

| Question | Assessment | Evidence state |
| --- | --- | --- |
| Is the snapshot a legitimate local Google/Gemini prototype? | Yes, at the canonical path and import commit; static source identity is verified. | **OBSERVED** (`prototypes/google-video-analyzer/PHASE_0_RESEARCH_NOTE.md:3-13`, `d284c500`) |
| Is its UI worth preserving? | Interaction concepts are valuable; preserve selectively, not by in-place refactor. | **INFERENCE + RECOMMENDATION** |
| Is its current API boundary provider-independent? | No. Upload, model call, function schema, prompts, and model are Gemini-specific. | **OBSERVED** (`prototypes/google-video-analyzer/api.ts`, `prototypes/google-video-analyzer/functions.ts`, `prototypes/google-video-analyzer/modes.ts`) |
| Is the current client-key arrangement safe for production? | No; Vite defines the key into the client build. | **OBSERVED issue + INFERENCE risk** (`prototypes/google-video-analyzer/vite.config.ts:5-21`) |
| Are runtime quality, costs, SDK compatibility, or timestamp accuracy proven here? | No. They were intentionally not exercised. | **NOT_OBSERVED** |
| Should this snapshot be rewritten now? | No. Keep it unchanged; design a server boundary and canonical contract first. | **RECOMMENDATION** |
| Is it useful for a later demo/benchmark? | Yes, as a UI/demo fixture and comparative surface after normalization; not as an oracle or production path. | **RECOMMENDATION** |

### Explicit “do not build yet” boundary

Do not refactor this snapshot, add Local/DeepSeek branches to its client,
introduce a production archive/database contract inside it, expose a new key,
declare model/provider choice final, or claim frame-accurate cuts from its
semantic markers. The next legitimate step is the Astra architecture audit:
approve the evidence-aware provider-neutral contract, benchmark fixtures and
acceptance gates, and only then write the pending implementation specification
(`docs/implementation-spec-v1.1.md:1-24`).
