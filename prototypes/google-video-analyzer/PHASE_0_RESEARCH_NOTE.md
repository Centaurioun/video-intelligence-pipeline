# Google Video Analyzer — Phase-0 Research Note

## Source identity

**VERIFIED by direct local inspection.** This snapshot was inspected at the
authoritative Phase-0 source path
`/Users/yusuf/Repos/video-intelligence-pipeline/video-analyzer` and then
relocated, without source edits, to this canonical prototype path. The old root
copy no longer exists, preventing duplicate tracked copies.

`.env.local` was observed as present but was not opened or copied into the
repository index. It remains locally ignored. Prototype runtime behavior was
not exercised in Phase 0; this note records source-level evidence only.

## Current architecture

The snapshot is a React + Vite browser application. `App.tsx` owns dropped-file,
mode, loading, and timecode-result state; `VideoPlayer.tsx` renders the local
object URL, markers, captions, and seek behavior; `Chart.tsx` visualizes
numeric timecode responses.

`api.ts` constructs an `@google/genai` client, uploads a browser `File` to the
Gemini Files API, invokes Gemini with tool/function declarations, and returns
the first function call for the UI to render. No application backend, provider
adapter, persistence layer, archive index, or deterministic frame-refinement
layer is present.

## Video upload flow

1. A drag-and-dropped browser file receives a local `URL.createObjectURL`
   preview in `App.tsx`.
2. `uploadFile` converts the file to a `Blob` and calls `client.files.upload`.
3. The browser polls `client.files.get` every five seconds while the source
   reports `PROCESSING`; `FAILED` throws an error.
4. `generateContent` sends text plus Gemini file URI/mime type to the model.
5. The first returned function call populates interactive timecoded UI output.

The source has no observed upload cancellation, bounded retry/backoff policy,
file deletion/retention control, server-side audit trail, or error detail beyond
the UI's generic upload error state.

## Structured function-call schema

`functions.ts` defines three Gemini function declarations:

- `set_timecodes`: `time` and `text` string pairs.
- `set_timecodes_with_objects`: time/text plus an object-string list.
- `set_timecodes_with_numeric_values`: time plus a numeric `value`.

These are useful UI-output concepts, but their time strings are semantic model
claims rather than deterministic edit boundaries unless corroborated elsewhere.

## Current analysis modes

`modes.ts` exposes **A/V captions**, **Paragraph**, **Key moments**, **Table**,
**Haiku**, **Chart** (Excitement, Importance, Number of people, or custom), and
**Custom**. The modes are prompt/UI affordances, not a durable analysis schema
or archive-retrieval contract.

## Model setting

**VERIFIED by source inspection:** `api.ts` requests `gemini-2.5-flash`.
Phase 0 preserves that literal model setting. Future provider/model selection is
**NOT YET FROZEN** and belongs to the architecture audit.

## Security and browser/backend limitations

**KNOWN SECURITY/ARCHITECTURE ISSUE — VERIFIED by source inspection.**
`vite.config.ts` injects `GEMINI_API_KEY` into `process.env.GEMINI_API_KEY` (and
`process.env.API_KEY`) through Vite's client build configuration. Therefore a
real key used by the prototype can be exposed to a browser bundle. The client
also performs the File API upload and model call directly.

Phase 0 preserves this snapshot as evidence and does not perform a production
security refactor. It must not be deployed or treated as a production provider
implementation. A future approved architecture needs a server-side credential
boundary, provider-neutral policy, cost/retention controls, and auditability.

## Reusable UI concepts

Potentially reusable concepts, subject to later audit, are: drag/drop local
preview, interactive timecode markers, seekable result rows, structured table
output, numeric timeline charting, analysis-mode selection, and compact visual
feedback while a video is processing. These are concepts, not approval to reuse
code wholesale.

## Provider-specific coupling

The snapshot is coupled to `@google/genai`, Gemini Files API upload/polling,
Gemini function-declaration semantics, a hard-coded Gemini model, and Vite
client-side environment injection. It has no observed local/DeepSeek/Gemini
provider abstraction and no common result/provenance contract.

## Questions for the Astra architecture audit

1. Which UI affordances can be retained behind a safe server-side boundary?
2. What provider-independent request/result/evidence contract should replace
   direct Gemini function calls?
3. How should semantic model timecodes be reconciled with deterministic
   FFmpeg/ffprobe frame or PTS refinement?
4. What upload, retention, consent, cost, and retry controls are mandatory for
   archive media before any provider is selected?
5. Should this UI remain a standalone experimentation surface or become a later
   archive-review client?

## Verification state

- Source structure and listed behavior: **VERIFIED** by static inspection.
- `.env.local` content: **NOT_OBSERVED** by deliberate security boundary.
- End-to-end Gemini upload/analysis behavior: **NOT_OBSERVED**; no credentials
  were read and no dependency installation or networked prototype run occurred.
