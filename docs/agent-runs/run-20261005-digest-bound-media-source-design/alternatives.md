# Digest-Bound Media Source Alternatives

**Run:** `run-20261005-digest-bound-media-source-design`
**Lane:** `alternatives-audit` (read-only)
**Base:** `262bbe556ab60fafb8b269a59c65666fccf83df9`
**Status:** `ALTERNATIVES_ASSESSED`

## Recommendation

Use a bounded, chunked private temporary copy whose exact bytes are hashed against the expected SHA-256 before it is handed to ffprobe/ffmpeg. Keep one attempt-owned copy alive across all dependent tool passes, route argv only through its live capability, then rehash and clean it up after every child process completes. Do not use a bare descriptor to the external locator: stable object identity does not prevent in-place mutation.

## Option comparison

| Option | Seek/multi-pass | Subprocess/macOS evidence | Mutation/digest | Cost, cleanup, command evidence | Finding |
|---|---|---|---|---|---|
| Private temp copy + verify | Named regular file gives conventional seek/reopen behavior for ffprobe and ffmpeg, including separate passes. | No descriptor inheritance needed. Temp-file use is portable in design, but this exact target runtime remains `NOT_OBSERVED` pending generated-media integration checks. | Hash the exact bytes copied to the snapshot and compare to expected digest before invocation; tools receive snapshot path only. Restricted directory/read-only mode deter accidental writes but do not protect against same-UID/root mutation. | O(media size) temp disk plus read/write pass; fixed chunk buffer bounds RAM. Normal cleanup can use scoped `finally`; crash may leave an orphan. Store digest/count/attempt and normalized argv recipe; path is ephemeral. | Preferred. |
| Open descriptor to original/private copy | A regular file descriptor can be seekable, but each subprocess must inherit the right descriptor and handle offsets correctly for repeated reads. | Repository has no established fd-passing adapter or inherited-fd setup. Exact ffprobe/ffmpeg invocation and macOS `/dev/fd/N` behavior: `NOT_OBSERVED`. | Descriptor avoids pathname replacement but not in-place write/truncate. A descriptor alone is not byte immutability. | Low additional storage only if using original; explicit inheritance/lifetime and invocation replay are harder. | Not a valid sole source authority; do not select without target tests. |
| Copy, open FD, unlink pathname | Regular descriptor may seek if correctly inherited. | Open-unlink, macOS support, FFmpeg/ffprobe URL spelling and child inheritance are `NOT_OBSERVED`; no repository precedent. | Removes pathname replacement route but still allows inode mutation; does not solve same-UID write access. | O(media size) disk like named copy; cleanup on last close has less transparent path evidence, and exact argv replay is harder. | Reject initial version; more complexity without stronger contract guarantee. |
| Pipe/stdin | Sequential and non-seekable; seeking or repeated passes need buffering/replay. | No repository evidence for target ffprobe/ffmpeg stdin workflow or replay. | Can hash bytes fed, but must prove tool consumption and preserve the exact stream for additional passes. | Low disk, bounded pipe memory, but introduces producer/consumer coordination, backpressure, cancellation, and poor command reproducibility. | Reject for E04/E05. |
| Existing repo mechanisms | C02 indexer private copy is seekable on disk; E01 candidate parses and hashes a single memory buffer. | C02 supplies mechanics precedent; neither establishes a shared media-tool runner. No fd/stdin path found. | C02 digest-verifies copy; E01 hashes the same parser buffer. Current E01 adapter differs from audited candidate and reopens a hashed path. | C02 chunks copy and cleans scope; E01 `read_bytes()` scales memory with the entire file. | Reuse ideas, not an existing public abstraction. |

### Per-option dimension notes

The table above is the comparison summary; these notes make each requested dimension explicit.

**A. Private temporary copy + digest verification**

- **ffprobe/ffmpeg seeking and multi-pass:** named regular file; conventional seek and reopening are supported by the file interface. Keep one copy alive across passes. Exact current macOS binary behavior still requires generated-fixture verification.
- **Subprocess inheritance / macOS:** only a pathname is passed; no inherited descriptor contract. No repository runtime proof yet, but this avoids relying on `/dev/fd` or a special URI.
- **Mutation resistance / digest verification:** the exact copied bytes are hashed and compared with the expected SHA-256 before launch; the tool receives only the private path; post-use rehash checks ordinary corruption. Restrictive permissions and process ownership are controls against accidental access only, not same-UID adversaries.
- **Large-file memory / disk overhead:** fixed copy buffer, O(file-size) disk, one complete read/write/hash. Enforce a byte cap and fail on disk/copy errors before launch.
- **Cleanup / crash cleanup:** attempt-scoped `finally` cleanup after all children are reaped; a hard crash may leave an orphan. Do not sweep unknown temp files.
- **Tool command reproducibility / evidence:** normalized argv recipe has a symbolic private-input slot; record actual invocation digest separately. Evidence joins occurrence ID, acquisition/attempt IDs, verified digest/count, tool/config identity and parser output. Temp pathname is not durable identity.

**B. Open verified file descriptor passed to subprocess**

- **Seeking / multi-pass:** seek may work for a regular file, but offsets/open-description sharing and independently launched passes must be controlled. A descriptor to the external source remains mutable in place.
- **Inheritance / macOS:** `pass_fds`-style inheritance, exact ffprobe/ffmpeg syntax and macOS `/dev/fd/N` semantics are `NOT_OBSERVED` in this repository/target evidence.
- **Mutation resistance / digest verification:** descriptor identity resists path replacement only. It does not stop in-place write/truncate; a digest of an earlier read does not prove bytes of later reads.
- **Memory / disk:** no full snapshot disk or full-file RAM cost if it reads the locator directly; if backed by the recommended private copy, it has A's disk cost without a demonstrated compatibility benefit.
- **Cleanup / crash:** descriptor closure can release the handle, but parent/child reference tracking must prove every consumer is done. Crash cleanup and macOS behavior are unverified.
- **Command reproducibility / evidence:** numeric descriptors are process-local and nondurable; argv depends on inheritance order and exact descriptor wiring. Evidence must bind descriptor identity and the verified snapshot, not merely an FD number.

**C. Copy, open descriptor, then unlink pathname**

- **Seeking / multi-pass:** underlying regular file can be seekable, but each consumer must inherit it and manage offsets correctly.
- **Inheritance / macOS:** unlink-open lifetime, FFmpeg/ffprobe support for an unnamed descriptor, and `/dev/fd/N` compatibility are `NOT_OBSERVED`; don't assume them.
- **Mutation resistance / digest verification:** unlinking closes pathname replacement but not writes to the opened inode; digest verification remains vulnerable to in-place mutation by an actor with access.
- **Memory / disk:** fixed-memory copy; disk cost O(file size), same as A.
- **Cleanup / crash:** close-last-reference can remove the unnamed file, but subprocess leaks, crashes, and inherited references make cleanup state less transparent; no repo evidence establishes behavior on target macOS.
- **Command reproducibility / evidence:** command carries an ephemeral descriptor number and cannot be replayed after process teardown; evidence needs the original acquisition ID/digest plus captured descriptor wiring.

**D. Pipe/stdin**

- **Seeking / multi-pass:** sequential input is non-seekable; repeat use requires re-streaming or adding a buffer/temp file, which becomes A.
- **Inheritance / macOS:** ordinary stdin inheritance is available in process APIs, but this repository has no exact ffprobe/ffmpeg seek/multi-pass proof on target macOS.
- **Mutation resistance / digest verification:** hash the bytes at the producer; to claim tool consumption, also prove all bytes were delivered and consumed for that exact invocation. A feeder digest alone is insufficient.
- **Memory / disk:** bounded pipe buffering can keep RAM small and avoid an initial full disk copy, but supports backpressure only; preserving/replaying the same data adds storage or repeated source reads.
- **Cleanup / crash:** closing/canceling pipe ends coordinates termination but creates deadlock/broken-pipe/cancellation cases; no persisted snapshot exists for recovery after crash.
- **Command reproducibility / evidence:** argv is simple (`pipe:0`/stdin) but evidence must bind the feeder attempt and consumed-stream digest; re-running requires reproducing the same source bytes and feeder behavior.

**E. Existing repository mechanisms**

- **Seeking / multi-pass:** C02's private file snapshot is seekable and supports reopens. E01's parser buffer is read-only in memory but the external tools do not consume that buffer, so it does not solve their seeking contract.
- **Inheritance / macOS:** no existing ffprobe/ffmpeg inherited-FD or `/dev/fd` implementation found.
- **Mutation resistance / digest verification:** C02 hashes the copied bytes and consumes the private snapshot; E01's audited parser hashes the same buffer it parses. The current E01 adapter is not that audited candidate and hashes then reopens a path.
- **Memory / disk:** C02 uses bounded-memory disk snapshot; E01 loads all file bytes in memory.
- **Cleanup / crash:** C02 explicitly cleans a temp directory on ordinary exits; forced-crash orphan behavior is not established as recovered automatically. E01's in-memory bytes vanish with process but are unsuitable for external tool transport.
- **Command reproducibility / evidence:** these mechanisms do not publish a common media-tool command abstraction. C02 evidence belongs to indexing; E01 evidence belongs to its exact audited candidate.

## Repository evidence

- `experiments/persistent_local_index/indexer.py:166-180` copies in chunks and hashes the copied stream; `:497-559` verifies expected digest before later work and cleans a temporary directory.
- `.orchestration/remaining-work/runs/H3-C02/locator-provenance-design-reconciliation-v2.md` states that private verified snapshot bytes are content authority and path/stat checks cannot make a database commit atomic with filesystem state.
- `docs/architecture/LOCATOR_SOURCE_OBSERVATION_SEMANTICS_V1.md` is absent from the design base tree, but Git blob `8dcbaaff709457652c9bc46ccf627f3854ae4f66` is present and says a stable descriptor alone does not prevent in-place mutation.
- E01's read-only audit (`docs/agent-runs/run-20261004-h3-e01-scoped-locator-impact-audit/audit.md`) binds a distinct exact candidate whose parser hashed and parsed one in-memory buffer. This is a byte-measurement precedent only; its adapter differs from current `src/vip_fvs/refinement_adapter.py`.
- Current `src/gate3/container.py:155-156,194` reads the whole media file and hashes its in-memory buffer. That is not a suitable FFmpeg transport for large files.
- No existing repository implementation was found for passing an inherited FD or `/dev/fd/N` to ffprobe/ffmpeg.

## Costs and limits

The named private-copy choice consumes temporary disk proportional to each live source copy and performs a full source read/write/hash pass. Copying in bounded chunks avoids media-size RAM use. Insufficient disk, copy interruption, a byte cap, or digest mismatch must refuse before tools start. Keep snapshots only for the current attempt; do not introduce shared cache or cross-attempt cleanup.

The design assumes trusted media tools and excludes a malicious same-UID process and privileged/root mutation of the private snapshot. Mode `0400`, a private temp directory, descriptors, and before/after hashes are not protection against the owning UID deliberately changing the file. A deployment that includes such actors needs a separate stronger process-isolation design.

## Platform evidence disposition

FFmpeg's official protocol documentation states that its `fd` protocol supports seek when associated with a regular file and distinguishes it from `pipe`; this is not sufficient proof for the repository's pinned binaries, ffprobe command, inheritance behavior, or target macOS. Those runtime facts remain `NOT_OBSERVED`. Do not infer `/dev/fd/N` behavior. The preferred named-path snapshot avoids relying on that unresolved transport; generated-fixture tests must still verify the exact supported E04/E05 tool commands before implementation is accepted.

**Sources:** [FFmpeg Protocols Documentation](https://www.ffmpeg.org/ffmpeg-protocols.html); [FFmpeg documentation](https://www.ffmpeg.org/ffmpeg.html).
