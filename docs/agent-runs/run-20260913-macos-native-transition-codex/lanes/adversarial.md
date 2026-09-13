# Adversarial native-macOS transition review

repository_root=/Users/yusuf/Repos/video-intelligence-pipeline
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260913-macos-native-transition-codex/adversarial
branch=agent/run-20260913-macos-native-transition-codex/adversarial
base_sha=805e1e555185c3bde97e7a2cfe2b8efd31718465
head_sha=805e1e555185c3bde97e7a2cfe2b8efd31718465
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260913-macos-native-transition-codex/lanes/adversarial.md

## Review scope and evidence

Task: red-team the likely native-macOS conclusion from Cycle 6, with attention
to accidental Linux inertia, invariant weakening, security complexity,
Python/native friction, MPS claims, 24-GB accounting, App Sandbox child/runtime
feasibility, CLI sufficiency, and required experiments.

Inspected: `docs/INDEX.md`, `docs/project/00_PROJECT_CHARTER.md`,
`docs/project/01_CURRENT_STATE_AND_HANDOFF.md`,
`docs/implementation-spec-v1.1.md`,
`docs/implementation-spec-v1.1.1-erratum.md`,
`docs/plans/2026-09-12-gate0-implementation.md`,
`docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`,
`docs/architecture/CANONICAL_CONTRACTS.md`,
`docs/audits/POST_ASTRA_SIX_CYCLE_REFINEMENT.md`, and the preserved native-macOS
pivot manifest at `docs/preservation/2026-09-13-macos-native-pivot-baseline-manifest.md`
(commit `755f5b2776921d02332fce55b2c1562dce982969`).
The current handoff explicitly says the observed host is macOS/arm64 but the
real Gate-0 boundary is still Linux `/usr/bin/bwrap` plus `/usr/bin/python3.11`
3.11.9, and that no host/runtime/model smoke is observed.

## Findings

### F1 — A native-macOS conclusion cannot be a silent host substitution (P1)

The approved implementation plan binds the launcher and config to literal Linux
paths, `bwrap --die-with-parent --unshare-net --clearenv`, mount semantics,
child-network sentinel, and Python 3.11.9. These are not incidental defaults;
they are the measured-security and reproducibility contract. A conclusion such
as “macOS is the target” is therefore either (a) a research-only host finding,
(b) a new versioned Gate-0 host contract, or (c) a rejection of the native
path. Replacing bwrap with App Sandbox, a shell wrapper, or a process-local
network guard while retaining the same spec/version would weaken the invariant
and invalidate comparability. Required disposition: preserve the Linux
contract as the reference; require an explicit v1.2/native annex and fresh
security/repeatability evidence before changing the execution target.

### F2 — App Sandbox is not a drop-in bwrap equivalent; helper feasibility is an
experiment, not an architecture assertion (P1)

Apple's current App Sandbox documentation says an embedded command-line tool
must inherit the containing app's sandbox configuration and that a child target
has special entitlement rules; it also points to XPC as the preferred privilege
separation mechanism. The docs further distinguish static entitlements from
post-launch PowerBox/file access and require bookmarks or explicit transfer for
child access. This creates concrete failure modes for ffmpeg/ffprobe, the
Python interpreter, dynamic libraries, model cache, temporary output, and the
user-selected corpus: a signed helper may launch but lack the granted path, or
an entitlement combination may cause launch failure. App Sandbox also does not
itself demonstrate network-deny behavior equivalent to a network namespace.
Do not claim “sandboxed child” until a signed minimal app + helper matrix proves
inheritance, file/bookmark propagation, executable/dylib loading, temp/output
write boundaries, signal/parent-death behavior, and blocked network access.

Official references consulted: [Apple App Sandbox inheritance](https://developer.apple.com/library/archive/documentation/Miscellaneous/Reference/EntitlementKeyReference/Chapters/EnablingAppSandbox.html),
[Apple embedded command-line tool guidance](https://developer.apple.com/documentation/security/protecting-user-data-with-app-sandbox),
and [Apple file access/bookmarks](https://developer.apple.com/documentation/security/accessing-files-from-the-macos-app-sandbox).

### F3 — “Overbuilt security” is plausible, but simplifying it loses the reason
for the Linux boundary (P1/P2)

The current design has both launcher-level isolation and defense-in-depth
egress checks. On macOS it is tempting to remove the strict launcher because
App Sandbox, code signing, or a local-only workflow feels sufficient. That is
not an equivalent simplification: App Sandbox controls resource capabilities,
while bwrap's network namespace, clear environment, read-only bind mounts,
parent death, and exact executable resolution provide independently testable
properties. Conversely, layering App Sandbox, XPC, helper entitlements,
security-scoped bookmarks, and a Python/ffmpeg subprocess may be more security
machinery than Gate 0 needs. The decision must state the threat model and the
minimum properties to preserve, then test those properties directly; it must
not count mechanisms. If no macOS mechanism can prove zero-egress plus the
required child lifecycle, the Linux target remains the honest choice.

### F4 — Python/native dependency closure is a first-class blocker (P1)

`requirements/gate0.lock` currently contains only the test pin; the planned
runtime text names Python, PyTorch/Transformers, tokenizer/SentencePiece,
Pillow, safetensors, FFmpeg/ffprobe, and native libraries, but no resolved
platform-specific wheel set. A macOS arm64 environment can differ in Python
build, wheel tags, Accelerate/Metal libraries, dynamic-loader paths, and
FFmpeg packaging. A lock that passes on Linux or under Rosetta is not evidence
for a native arm64 process. The native plan must freeze interpreter provenance,
architecture (`arm64`, not translated x86_64), every wheel/hash and native
library, loader search paths, tool digests, and offline install behavior. It
must also test a clean machine/container-like prefix rather than the developer's
already-populated environment.

### F5 — MPS availability is not MPS correctness or performance (P1)

The PyTorch MPS documentation supports checking `is_available()` and moving a
model to MPS, but current documentation explicitly notes that MPS does not
support `torch.float64`; operations requiring double precision must run on CPU.
The Gate-0 plan uses float64 row-major numeric operations for deterministic
ranking/aggregation. A native implementation therefore needs an explicit device
split: model/processor precision and device, vector transfer, CPU float64
normalization/cosine, and deterministic thread controls. It must not infer that
MPS acceleration makes the whole pipeline GPU-backed, or silently enable CPU
fallback for missing ops. A measured MPS run must record OS, PyTorch revision,
MPS availability, unsupported-op/fallback events, peak unified memory, thermal
state, and exact output parity against CPU. If the model cannot run correctly
without untracked fallback, mark MPS `NOT_OBSERVED` and use CPU as the baseline.

Official reference: [PyTorch MPS backend](https://docs.pytorch.org/docs/stable/notes/mps.html).

### F6 — “24 GB” is an accounting input, not a capacity claim (P1/P2)

The experiment contract requires peak RSS to be recorded and bounds it relative
to installed RAM (the current text says ≤80%); it does not establish that a
24-GB Apple-Silicon machine has 24 GB available to this job. Unified memory is
shared with macOS, the GUI, filesystem cache, decoder buffers, Python/native
allocators, model weights, activations, and temporary artifacts. macOS memory
pressure/compressor/swap makes RSS alone insufficient. The native resource
annex must define installed versus available memory, process RSS and footprint,
compressed/swap bytes, GPU/unified allocations where observable, decoder and
artifact peaks, concurrency, and thermal/power state. It must test worst-case
window/query batches and repeated fresh processes. No “fits in 24 GB” claim is
valid without those measurements and a conservative margin.

### F7 — CLI is sufficient for Gate 0; a native UI would be scope drift (P2)

The existing stage-ordered CLI is sufficient to exercise the declared Gate-0
question, publish 13 artifacts, preserve provenance, and support repeatability.
A macOS app or XPC UI is not needed to establish retrieval feasibility and
would introduce signing, entitlements, bookmarks, packaging, and lifecycle
variables. The native conclusion should therefore mean “CLI-first local arm on
macOS,” if experiments support it—not “build a desktop product.” Conversely,
the CLI contract must remain OS-neutral at the semantic/artifact layer while a
platform-specific launcher owns process/resource attestation. GUI-only behavior
must never become required for authorization, labels, evaluation, or recovery.

### F8 — The minimum decisive experiment set is missing from a native claim (P1)

Before native promotion, require a bounded, media-free then tiny-fixture matrix:

1. arm64 interpreter and dependency closure from a clean prefix; exact model
   load/processor/tokenizer offline, with all digests;
2. signed App Sandbox parent + child helper: executable/dylib resolution,
   security-scoped corpus bookmark, read-only source, writable run directory,
   temporary-file cleanup, parent-death, and exit/status propagation;
3. network tests from the actual child and every native library/tool path,
   including DNS/proxy/loopback attempts, with byte-counted egress evidence;
4. ffprobe/ffmpeg PTS/VFR fixture parity against the existing reference oracle;
5. CPU versus MPS embedding and float64 ranking parity over deterministic
   synthetic inputs, with explicit fallback detection;
6. clean-process repeatability, changed-digest invalidation, and artifact
   closure; and
7. resource/thermal measurements at 8/16/24-GB-class machines or a justified
   single-host bound, including failure behavior under memory pressure.

Every result must be versioned as a host/runtime experiment, not used to
retroactively rewrite the frozen Gate-0 spec. Until this matrix passes, native
macOS is a hypothesis and the current state remains `BLOCKED_PREREQUISITE`.

## Disposition

No canonical files changed. The native-macOS direction is viable as a bounded
research branch or a later versioned host adapter, but the present evidence
supports neither a production native conclusion nor weakening the Linux
contract. Severity summary: 4 P1 blockers (host-contract equivalence,
child/security boundary, runtime closure, MPS/resource validation), 2 P2 scope
guards (CLI sufficiency and security complexity), and one required experiment
matrix. Verdict: **NEEDS_WORK — native macOS remains unproven; preserve Linux
contract and authorize only explicit, local, media-free feasibility work.**

## Checks

- `git status --short --branch` at preflight: clean lane branch at expected SHA.
- `git diff --check`: to be run after this memo is complete.
- No implementation, installation, model/media execution, provider request, or
  external repository ingestion performed.
