# Digest-Bound Media Source Design

**Status:** `DIGEST_BOUND_MEDIA_SOURCE_DESIGN_READY`
**Task:** `GATE3-DIGEST-BOUND-MEDIA-SOURCE-PRIMITIVE-DESIGN`
**Scope:** architecture and design only; no product implementation or tests.

## 1. Purpose and constraints

E04 preview production and E05 independent verification both need local media tools to consume bytes whose identity is established by SHA-256. A mutable external locator is an occurrence reference, not continuing byte authority. A hash of that locator before a tool opens it, followed by another hash afterward, cannot establish which bytes the tool consumed. E04 and E05 should share one narrowly owned source primitive instead of inventing separate snapshots.

The primitive accepts an expected SHA-256, an external source locator plus occurrence identity, and a configured byte limit. It creates a private, seekable, tool-consumable snapshot only after copying and checking the copied bytes against that expected digest. Its lifetime is attempt-scoped. It does not change source contents, metadata, permissions, or archive layout.

This design does not grant production/export authority, change Gate evidence classes, define new timestamp semantics, or claim filesystem/database atomicity. No semantic timestamp becomes an edit boundary.

## 2. Repository evidence and version boundary

The following inputs were checked against Git objects on the design base (`262bbe556ab60fafb8b269a59c65666fccf83df9`):

| Input | Identity / observation |
|---|---|
| E04 successor core | `h3-e04-core-v1.0.1`, SHA-256 `ec283383169bdab1d2d3b7523149efb30d021277449891f72b3e2ee0ac64f339`; matches the core on `codex/h3-e04-scoped-locator-successor-core-v101-20261004`. |
| E05 successor core | `h3-e05-core-v1.0.1`, SHA-256 `4dbe2426d73bfbd82f5f810b0f4c2a0eb2413e5d16cbb496206a727f0178d0a6`; matches the core on `codex/h3-e05-scoped-locator-successor-core-v101-20261004`. |
| Locator contract | `locator_source_observation_semantics_v1`, Git blob `8dcbaaff709457652c9bc46ccf627f3854ae4f66`. Its path is absent from the design base working tree; the blob itself is readable and is the consumed contract identity. |
| E01 verified candidate | E01 audit binds candidate `fe8bb575866522939d93a535ff1dab132bd25c4f`, tree `63688e31fb063509ad23c64551dee519e2997b14`, core v1.0.1 SHA-256 `1e35e72f5854b3d51f74c495f671c925207953c514f9c196fab992986fcc7ecc`, and `src/gate3/refinement.py` blob `78d6c3b26ee877e11cfadc94a4ba0643a4ad8044`. Its ISO BMFF parser hashes and parses one in-memory byte buffer. |
| E01 current-tree caveat | The audited E01 candidate is not the design base's current implementation. Current `src/vip_fvs/refinement_adapter.py` hashes a path and then calls a parser that reopens it; current `src/gate3/container.py:155-156` reads and hashes one buffer, but that parser is not the external-tool input contract designed here. Reconcile the exact accepted candidate before reusing E01 implementation claims. |
| C02 P008 precedent | `.orchestration/remaining-work/runs/H3-C02/locator-provenance-design-reconciliation-v2.md` treats a private verified snapshot as content authority and warns against path/stat or SQLite-commit atomicity claims. C02 is a precedent, not an E04/E05 API to import or broaden. |
| Existing snapshot mechanism | `experiments/persistent_local_index/indexer.py:166-180,497-559` performs chunked copy/hash, expected-digest refusal, reads later stages from the snapshot, and cleans it up. This is a local precedent for mechanics, not a shared media-tool abstraction. |

The design uses the task-supplied E04/E05 successor cores and exact locator-contract blob as requirements. It does not silently substitute the older v1.0.0 core files present at the design base.

## 3. Threat model

### In scope

- The external source path may be replaced, truncated, rewritten, or become unavailable before or during snapshot copying.
- The source may change after the snapshot is made.
- The caller may provide the wrong expected digest.
- Snapshot creation may be interrupted, truncated, or fail for disk/resource reasons.
- A caller may try to pass the original locator to a tool instead of the digest-bound input.
- A subprocess may be given an invalid, expired, or wrong input reference.
- Two ordinary E04/E05 attempts may run concurrently.
- Tool output/parser evidence may name a different source digest or tool/configuration.

The authority boundary is the copied snapshot bytes. If the external path mutates during the copy, the copy is still verified as a complete byte sequence: its streamed SHA-256 and byte count must match the expected identity before any media tool starts. A torn or mixed copy that does not match is refused. Pre/post source stat fingerprints may aid diagnosis but are only change guards, not proof of continuous locator identity.

### Explicit exclusions and limit

This primitive is designed for a trusted local process boundary: pinned, non-malicious `ffprobe`/`ffmpeg`, no malicious same-UID process able to discover and mutate the private snapshot, no privileged/root or kernel/filesystem attacker, and no malicious in-process caller that bypasses Python API boundaries. A private directory and read-only mode reduce accidental exposure; ordinary filesystem permissions do not isolate processes running under the same UID, and mode `0400` is not immutable against its owner. Therefore this design makes **no** guarantee against a same-UID adversary mutating the private file during tool execution. If the deployment threat model includes that actor, this proposal is insufficient without a separately designed isolation boundary that protects the snapshot from the tool's surrounding UID; do not claim `MEASURED` under that expanded threat model.

The design does not claim an atomic relationship between filesystem state and any database commit. The snapshot's digest is byte authority; an external locator observation remains historical occurrence evidence.

## 4. Alternatives evaluated

Ratings concern this repository and the stated macOS target; `NOT_OBSERVED` means repository or target-platform runtime evidence was not found. FFmpeg documents that its `fd` protocol can seek when backed by a regular file, while the `pipe` protocol is distinct; that documentation does not establish this repository's exact binary, ffprobe invocation, descriptor inheritance setup, or macOS behavior. See [FFmpeg Protocols](https://www.ffmpeg.org/ffmpeg-protocols.html). FFmpeg's `-ss` input-seeking behavior is described separately and is format-dependent; a regular seekable input is the least surprising input form for these workflows. See [FFmpeg documentation](https://www.ffmpeg.org/ffmpeg.html).

| Alternative | Seeking / multi-pass | Inheritance and macOS | Mutation and digest binding | Memory, disk, cleanup, reproducibility | Decision |
|---|---|---|---|---|---|
| **A. Private temporary copy + digest verification** | Named regular file supports ordinary seek/reopen by both tools and repeated E04/E05 passes. | Standard path input avoids descriptor inheritance. macOS private temp paths are compatible in principle; repository tests/current target runtime for this exact primitive are `NOT_OBSERVED`. | Hash the copied bytes while streaming and require equality with expected digest before launch. Tool argv must name only that private copy. Random per-attempt directory, restrictive permissions, no writable FD retained, and before/after snapshot rehash reduce accidental mutation. Not protection from same-UID/root mutation. | Fixed-size copy buffer; O(file size) temporary disk and one full read/write. Context-managed normal/error cleanup; crash can leave an orphan. Persist digest/count/provenance, not temp path as durable identity; record an argv template and actual invocation digest. | **Recommended**, conditional on stated threat model and capacity limit. |
| **B. Open verified file descriptor passed to child (`/dev/fd/N` or tool protocol)** | A regular-file FD can be seekable; multi-pass requires reliable per-child inheritance and offset/open-description handling. | `pass_fds`/descriptor inheritance, FFprobe/FFmpeg URI handling, and macOS `/dev/fd/N` compatibility are `NOT_OBSERVED` in this repository. FFmpeg docs describe an `fd` protocol option but explicitly do not establish the repository's macOS command form or `ffprobe` behavior. | A descriptor pins an opened object against path replacement but does not prevent in-place writes/truncation. Verifying once through the FD does not bind later reads if another writer can mutate it. | Low extra disk if source FD is used, but not acceptable because it would still expose mutable external bytes; descriptor lifetime/offset state complicates reproducibility and concurrent consumers. | **Rejected as sole mechanism.** A descriptor to a private snapshot could be reconsidered only after platform-specific compatibility proof; no need for it for the named-file design. |
| **C. Private copy, open FD, unlink path, inherit descriptor** | Underlying regular file may seek, but each subprocess must inherit and consume the descriptor correctly. | Unlink-open semantics, `pass_fds`, FFmpeg/ffprobe input spelling, and macOS support are `NOT_OBSERVED`; do not infer `/dev/fd/N` behavior. | Avoids pathname replacement after unlink, but the descriptor does not prevent in-place mutation. It does not close the same-UID mutation gap. | Same O(file size) disk and copy cost as A; pathless cleanup occurs on last close/crash process teardown but can leave lifecycle ambiguity; weaker exact command reproduction and observability. | **Rejected for initial primitive**; more compatibility/lifecycle risk without stronger byte immutability under the threat model. |
| **D. Pipe/stdin** | Sequential, non-seekable stream; seeking within a pass and independent/multiple passes require buffering or replay. FFmpeg docs state `pipe` is not the seek-capable `fd`-regular-file case. | Child stdin inheritance is straightforward, but per-tool/protocol handling and repeat readers are not established in repository evidence. | Hashing the feeder stream can bind what was sent only if the tool consumes it completely and the evidence proves the exact stream. It cannot support seek/reopen directly. | Bounded pipe buffers keep RAM low and avoid a full temp copy, but a producer must stream concurrently, deal with backpressure/cancellation, and replay/store bytes for each pass. Harder reproduction. | **Rejected** for E04/E05 seeking and multi-pass needs. |
| **E. Existing repository mechanisms** | C02 local indexer uses chunked private snapshots, and E01's verified candidate parses/hashes one in-memory buffer. Neither is currently a shared ffprobe/ffmpeg input abstraction. | No existing descriptor-passing /dev/fd / ffprobe-stdin adapter was found. | C02 snapshot is nearest implementation precedent; E01 same-buffer parser is a valid byte measurement precedent but not a large-media external-tool transport. | C02 uses bounded-memory streaming with disk-backed snapshot. E01 parser's `read_bytes()` consumes memory proportional to full media size. | Reuse the mechanics and contract ideas; do not reuse the indexing package or generalize a platform-wide abstraction. |

The run artifact [`alternatives.md`](../../agent-runs/run-20261005-digest-bound-media-source-design/alternatives.md) gives the per-alternative assessment across all requested dimensions, including cleanup after a crash, actual tool-command evidence, and the precise `NOT_OBSERVED` platform gaps.

### 4.1 Why private-copy verification does not hash the wrong object

Hashing only the original path and then reopening it would preserve the E04/E05 defect. Alternative A instead streams the original into a newly created attempt-private file and hashes the exact bytes written to that file. The private file's digest and byte count must match the supplied expected values, then the tool runner consumes that private-file reference. The external source locator never appears as a tool input. A mismatch means no tool invocation. After all tool processes finish, the private file is rehashed before the evidence result can be sealed. This binds normal, non-adversarial tool execution to the verified copy under the stated threat model; post-run rehash alone is not claimed to defeat an adversarial same-UID mutate-and-restore attack.

## 5. Recommended primitive and ownership

Implement one internal, attempt-scoped primitive initially under **`src/vip_fvs/`**. The narrowest shared consumer domain is E04 preview production and E05 independent preview verification. Do not put this first version in `src/gate3/`, whose parser/evidence logic is a lower reusable Gate-3 contract, and do not create a lower local-media utility package until another accepted consumer demonstrates a stable shared contract. E01 can inform byte measurement but is not a reason to broaden this API.

The primitive has two conceptual opaque values:

- **Verified source acquisition**: caller's expected SHA-256, bounded source occurrence/locator, and an attempt identity are presented to an acquisition factory. The result can only be returned after a private snapshot is completely copied, hashed, byte-counted, and verified.
- **Digest-bound tool input**: a live capability to the private seekable file, its verified digest and byte count, source occurrence, acquisition/attempt identity, and lifetime token. Only the source module's factory can create it. It exposes a tool-input reference to the runner, not a constructor that accepts caller-provided digest strings.

Use repository naming conventions during later implementation; these are role descriptions, not settled exported class names.

| Conceptual value | Required fields / roles | Trust status |
|---|---|---|
| Acquisition request (not a verified value) | Source occurrence identity, external source locator, expected SHA-256, maximum bytes, attempt/run identity. | Untrusted inputs; possession conveys no byte authority. |
| Live digest-bound tool input | Source occurrence identity, expected SHA-256, verified SHA-256, copied byte count, private tool-input reference, acquisition ID, attempt/run ID, lifetime token. | Minted only by the source module after copy and private-file verification; valid only while the owning lease is live. |
| Durable invocation/evidence record | Source occurrence identity, expected/verified digest, byte count, acquisition and attempt IDs, symbolic input slot, executable identity/digest, actual invocation digest and normalized config/argv recipe, parser evidence reference. | Descriptive evidence; cannot be loaded or used to recreate the live capability. |

### Ownership / construction boundary

Public E04/E05 callers may request acquisition using untrusted locator data and the expected digest. They cannot instantiate a verified value from fields or load one from a JSON record. The source module owns creation, close, cleanup, and capability validation. Constructors should be non-public and require an unexported module token/creator path; serialized evidence is descriptive provenance and can never recreate a live capability. The subprocess launcher accepts only a live digest-bound tool-input capability for input slots and rejects bare source-path strings. Arbitrary malicious Python reflection or same-process code execution is outside the threat model.

## 6. Acquisition, tool invocation, and proof

### Acquisition

1. Validate the expected digest as the repository's lowercase SHA-256 form, a nonnegative attempt identity, and a finite configured maximum byte count.
2. Open the external locator read-only; reject non-regular files and symlink-following according to existing source-open conventions. Any source `stat` fingerprint is diagnostic only. Do not change source bytes or metadata.
3. Create the attempt directory atomically beneath the configured temp root with owner-only access (`0700`) before writing any media bytes; do not depend on ambient umask. Create the snapshot file exclusively with no-follow semantics (`O_CREAT|O_EXCL|O_NOFOLLOW` where supported), owner read/write only (`0600`), then validate its descriptor is a regular file in the new attempt directory. Use a fixed-size streaming buffer. Enforce the bound during the copy, count bytes, and hash precisely the bytes written to the private file. Fail on short writes, read errors, size-limit overflow, or disk exhaustion.
4. Flush and close the only writable handle. Require copied count and SHA-256 to match the expected count when one is supplied and the mandatory expected digest. Reopen the private file read-only, confirm it is the same private object and rehash it before publishing the capability. Set restrictive permissions; do not describe permissions as immutable storage.
5. Return an opaque live capability only after all checks succeed. On failure, return no capability and attempt cleanup of only the directory/file created by this acquisition.

### Tool invocation

- E04's ffprobe/ffmpeg and E05's independent ffprobe must receive the private snapshot path from the capability, never the original locator. Argument construction is in a non-shell runner that accepts a capability, tool identity, and closed operation/config; it cannot fall back to a source locator.
- Keep the snapshot and its live lifetime token until every child that references it has terminated and been waited on, and all parsers/readers have completed. A capability used after closure is refused.
- Bind the final tool executable identity/digest, version where available, normalized argv/configuration, input role, source occurrence ID, expected and verified source SHA-256, byte count, attempt/run ID, and snapshot acquisition ID into the invocation/evidence record. Raw temp paths may be present only in bounded local diagnostics; they are ephemeral locators, not durable content identity.
- An argv replay recipe substitutes a symbolic private-input slot. It records the actual invocation digest separately; reproduction means rebuilding a fresh verified snapshot of the same digest and replaying the same tool/config recipe, not reusing an expired path.
- For multiple passes within one attempt, retain the same verified snapshot until the final dependent pass ends. Independent E04/E05 attempts acquire their own snapshots; E05 must not trust an E04 temporary pathname that may already have been removed.

### Byte-binding proof for a measured result

These conditions are **necessary input-provenance checks, not sufficient criteria by themselves** for `MEASURED`. The consumer must also satisfy every existing E01/E04/E05 and canonical-contract predicate governing method, tool identity/configuration, parser output, and evidence status. This design adds no shortcut or replacement predicate.

1. The tool-runner accepted a live capability minted only after the private-copy bytes matched `expected_sha256`.
2. The observed final argv references the private snapshot capability's tool-input slot and contains no external source locator as that media input.
3. The exact tool binary identity/digest and closed configuration/argv digest are recorded.
4. The parser/report evidence binds the same acquisition ID, input slot, `verified_sha256`, byte count, and tool invocation identity.
5. All subprocesses completed before capability expiry; post-use snapshot digest/byte-count validation still matches.

If any binding is missing, ambiguous, stale, or mismatched, no MEASURED claim is emitted. Existing E01/E04/E05 evidence-class semantics are unchanged. A `MEASURED` technical result does not imply VISUALLY_OBSERVED, AUDIO_OBSERVED, EDITORIAL_INFERENCE, production eligibility, or an exact edit boundary.

## 7. Lifetime, cleanup, and concurrency

The capability is lexical/attempt scoped, preferably a context-managed lease. It remains valid through probe, render/decode, and independent check processes that consume the same snapshot. The runner supervises each subprocess and its descendants under the attempt identity. On handled timeout, cancellation, or owner failure it terminates the process group, waits/reaps all children, and only then releases the lease. No public caller can extend the lifetime by retaining a stale path string.

Normal and handled-error cleanup closes the read descriptor, then removes only the exact private file and directory created by that lease in `finally`/context exit, after the supervisor confirms all child processes have exited. Cleanup failure is reported as a cleanup problem and cannot retroactively convert failed verification into success. On abrupt owner-process death, a child could outlive the owner on some execution paths: its output must be attempt-private staging only, it has no authority to publish final output or seal evidence, and the attempt is never resumable as success. Preserve the input until the child is known exited; if that state cannot be established, leave the attempt-owned files orphaned rather than delete a possibly live input. The initial primitive does not sweep unknown files or claim crash-atomic cleanup. Any later orphan reclamation must verify owner/attempt identity and that no matching child remains, and must be separately specified; OS-managed temp cleanup behavior is `NOT_OBSERVED` here.

Each concurrent E04/E05 attempt uses a unique private directory and lifetime token. There is no shared mutable current-snapshot pointer and no cross-attempt cleanup. One attempt's cleanup cannot delete another attempt's input. Duplicate content is not globally cached in v1; a later same-attempt dedup optimization requires explicit lifetime/refcount semantics and is not needed for E04/E05 correctness.

Disk admission is bounded by the configured source byte limit and available temporary storage. A source larger than the bound, insufficient disk, interruption, or snapshot digest mismatch fails before launching a media tool. Copying is chunked; RAM use is independent of full media size. Disk cost is approximately one full copy per live distinct source occurrence per attempt.

## 8. Integration boundaries

### E04

For each preview source, E04 acquires one digest-bound capability from the authorized expected source digest and source occurrence. The renderer and any producer-side source probe take only this capability. Source hash-before/hash-after may remain diagnostic/change guards but do not satisfy tool-input byte authority. The preview artifact records the private snapshot digest/count, acquisition and attempt identities, actual tool identity/configuration, and parser evidence binding the same input. It does not persist a reusable capability.

### E05

The independent verifier independently validates upstream artifacts and reacquires a new private verified snapshot for each source needed by its own ffprobe measurement. It does not reuse E04's expired private path. Its verification record binds its own tool invocation and snapshot acquisition to the same expected source digest set and upstream preview lineage. Technical QC/receipt may consume that independent verification; they may not upgrade evidence if any tool-input binding is absent.

### Other consumers

No B05/indexing/API consumer is added. C02's chunked snapshot implementation is a design/mechanics precedent only; do not import its index-specific semantics or establish a global platform abstraction without an independently accepted shared contract.

## 9. Adversarial matrix

| Case | Required behavior / evidence oracle |
|---|---|
| Source changes before snapshot | Snapshot copy is compared to expected digest; mismatch/unreadable source fails before tool launch. A matching byte sequence still verifies even if locator metadata changed; metadata is not content identity. |
| Source changes during snapshot | Hash the exact bytes copied. If resulting bytes differ from expected digest, refuse. Pre/post stat difference may add a diagnostic but does not replace digest verification or imply an atomic observation. |
| Source replaced after snapshot | Tool still receives private snapshot reference. No reopen of external locator; replacement cannot change tool input. |
| Source mutate-then-restore | External-path mutation is irrelevant after snapshot; the tool never reads that locator. Snapshot mutation by same-UID adversary is explicitly outside the threat model and cannot be ruled out by path rehashes. |
| Tool invoked on original locator by mistake | Runner has no bare-path input API; argv/input-role validator rejects locator path. No success/MEASURED output may be published. |
| Snapshot bytes corrupted | Rehash before capability publication and after all tool use; any mismatch, size change, read failure, or stale identity refuses success. In-flight same-UID malicious mutate-and-restore remains excluded. |
| Expected digest wrong | Acquisition digest mismatch; no tool start, no capability, no measured evidence. |
| Snapshot truncated | Copy count/digest mismatch or configured bound/copy error; refuse. If truncation follows publication, post-use digest/count mismatch refuses. |
| Subprocess opens wrong input | Captured final argv and input-slot mapping must match the live capability. A mismatch or absent input binding invalidates tool output. |
| Input reference reused after lifetime | Expired capability/token is rejected before spawn; a raw stale path is never accepted by the public runner. |
| Cleanup before tool completion | Supervisor waits for or terminates/reaps children; early close invalidates launch/claim. Test a blocked child and assert cleanup does not occur until it exits. |
| Two concurrent preview/verifier users | Unique per-attempt roots/capabilities; independent tools/cleanup. Verify one lease's release cannot unlink the other's input. |
| Tool output references wrong source digest | Parser output must bind same acquisition ID and digest as invocation; disagreement blocks MEASURED and E05 receipt success. |
| Symlink, non-regular source, read/copy error, or byte-limit overflow | Fail closed without source writes; remove only the incomplete attempt-owned snapshot. |
| Crash or forced process termination | Success publication/evidence sealing belongs to the owner after child completion. A surviving child can write only private staging; preserve its source snapshot until exit is known. No stale attempt becomes successful on restart. Orphans remain without broad cleanup until an owner-scoped reaper can prove the attempt and child are inactive. |
| Same-UID / privileged mutation | Documented excluded adversary; never represent mode bits, descriptor stability, or before/after hashing as protection against this actor. If included, this design must not be approved without stronger process isolation. |

## 10. Non-goals and acceptance boundary

- No product implementation, schema migration, or test addition is authorized by this design task.
- No shared Gate3 or repository-wide media abstraction is proposed.
- No external locator lock, watcher, or source lease is provided.
- No filesystem+database atomic transaction is claimed.
- No API supports caller-fabricated verified values or post-lifetime capability reuse.
- No descriptor/`/dev/fd`/pipe route is selected without target-binary and macOS compatibility evidence.
- No timeline coordinate conversion or editing-boundary policy changes.

Implementation may begin only after owner approval of this design and its implementation plan. Implementation verification must exercise E04 and E05 with generated/synthetic fixtures only and preserve their authority boundaries.
