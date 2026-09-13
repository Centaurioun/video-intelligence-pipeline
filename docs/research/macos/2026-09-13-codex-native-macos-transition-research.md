# Codex native Apple-Silicon macOS transition research

Date: 2026-09-13 (Europe/Istanbul)  
Run: `run-20260913-macos-native-transition-codex`  
Research branch base: `805e1e555185c3bde97e7a2cfe2b8efd31718465`  
Scope: independent feasibility/research spike; no native-macOS implementation.

## Executive verdict

**NATIVE_MACOS_FEASIBLE_IN_PRINCIPLE — NEEDS_WORK_BEFORE_CONTRACT_PROMOTION.**

Native Apple-Silicon macOS is a credible current development/deployment
direction for this pipeline, but it is not yet a scientifically or
security-validated replacement for the frozen Linux Gate-0 execution
contract. The smallest defensible transition is a profile-based native CLI
adapter around the unchanged scientific/artifact core, with CPU-first execution
and MPS as a separately identified optimization profile. The existing Linux
`bwrap`/Python 3.11.9 line remains dormant future portability work and remains
the only current Gate-0 authority until a separately approved native contract
and evidence package exists.

This report does not authorize implementation, installation, model loading,
inference, protected-media access, VM/container provisioning, Issue #17, or a
change to canonical `main`.

## Authority and scope boundary

The frozen canonical anchor is `main@805e1e555185c3bde97e7a2cfe2b8efd31718465`.
The diverged planning/acquisition anchor is
`planning/superpowers-orchestration-v2@fd72fe2ad4401d64f50457dcb9c6b3ff6a106299`.
The latter carries the SigLIP acquisition evidence used here. The exact
pre-pivot state is preserved by the two preservation sets documented in the
terminal report and by the research branch's lane memos.

Authority precedence for this spike:

1. Explicit current user authorization and scope limits.
2. `AGENTS.md`, `docs/INDEX.md`, and the main-agent/lane protocols.
3. Current architecture contracts and Gate-0 experiment contract.
4. Current implementation specification/erratum and audited planning records.
5. Planning/acquisition evidence at the exact frozen planning SHA.
6. Historical reports and external references only as bounded evidence.

The scientific invariants are platform-independent: source identity and
immutability; typed evidence/time domains; deterministic sampling and ranking;
policy decision/authorization joins; artifact ownership and digests; local-only
Gate-0 scope; repeatability; failure/retention/tombstone semantics; and no
automatic deletion, demotion, or canonicalization of source media.

The following are Linux backend details, not portable scientific truths:
literal `/usr/bin/bwrap`; Linux mount namespaces and bind syntax;
`--unshare-net`; `--clearenv`; literal `/usr/bin/python3.11` reporting 3.11.9;
Linux `/usr`, `/lib`, `/lib64`, and loader-cache mounts; Linux executable and
dynamic-library paths; and the current launcher/mount/attestation digests.
They are nevertheless real security/reproducibility evidence for the frozen
Linux profile and cannot be silently relabeled as macOS evidence.

## Measured local Mac inventory

These facts were collected read-only on the current host and are labelled
**MEASURED**:

| Fact | Observation |
|---|---|
| OS | macOS 26.6.2, build 25G83 |
| Kernel/arch | Darwin 25.6.0, `arm64` |
| Hardware | MacBook Pro `Mac17,9`, Apple M5 Pro |
| Cores | 15 total: 5 performance/Super, 10 efficiency |
| Memory | 24 GB in `system_profiler`; `hw.memsize=25,769,803,776` bytes |
| Developer tools | Xcode path `/Applications/Xcode.app/Contents/Developer`; Apple clang 21.0.0 |
| Git | `/opt/homebrew/bin/git`, version 2.55.0 |
| Python | `/opt/homebrew/bin/python3`, version 3.14.7 |
| Python 3.11 | no `python3.11` executable on PATH |
| FFmpeg/ffprobe | neither executable found on PATH |
| Package manager | Homebrew 6.0.22 present; not changed |

No remembered hardware fact was substituted for a measurement. No claim about
available memory, MPS availability, thermal state, throughput, or decoder
behavior is measured here.

## Cycle 1 — authority and user-intent reconstruction

The current Gate-0 contract asks a scientific retrieval/validity question and
requires reproducible, provenance-bound artifacts. Its current real-run
execution boundary additionally requires Linux `bwrap`, fixed Python 3.11.9,
read-only source/input mounts, output-only writes, cleared environment, an
unshared network namespace, and a child-network sentinel. Those controls are
security and repeatability evidence for that profile, not merely convenience.

The native-Mac requirement changes the deployment target and makes a second
runtime profile necessary; it does not authorize weakening source
immutability, evidence labels, deterministic time/ranking rules, artifact
closure, or no-provider/no-protected-media scope. A native run must report
unsupported Linux properties as `NOT_OBSERVED` until a versioned native
contract establishes and tests replacements.

## Cycle 2 — Linux coupling inventory

The detailed inventory is in
`docs/agent-runs/run-20260913-macos-native-transition-codex/lanes/linux-inventory.md`.
Its key translation is:

| Coupling | Classification | Native treatment |
|---|---|---|
| Source identity, digests, typed intervals, policy/artifact joins | `PLATFORM_INVARIANT` | Keep unchanged |
| bwrap executable/argv, bind mounts, namespace, clearenv, parent-death | `LINUX_BACKEND_DETAIL` plus security evidence | Preserve in Linux backend; do not emulate silently |
| `/usr/bin/python3.11` and Linux loader paths | `LINUX_BACKEND_DETAIL` | Replace only through explicit runtime profile and attestation |
| FFmpeg/ffprobe resolution and binary digests | `MACOS_REPLACEMENT_REQUIRED` | Resolve absolute native binaries and record version/digest; behavior remains unobserved |
| Shell environment/PYTHONPATH and output-root discipline | invariant intent; Linux syntax detail | Re-express with explicit argv/env/output profile |
| Launcher/mount policy digests and Linux child sentinel | `LINUX_BACKEND_DETAIL` | Keep Linux values; define distinct native capability fields |
| Synthetic fixtures, schemas, ranking/evaluation tests | `PLATFORM_INVARIANT` | Reuse unchanged; add profile tests only later |
| Linux-only handoff/decision language | `HISTORICAL_ONLY` or authority-bound | Clarify profile ownership; do not rewrite historical evidence |

No automatic source deletion, duplicate demotion, scheduler skipping, cloud
fallback, ASR, VDF, vector service, UI, render/export, or full-archive path is
needed for this transition.

## Cycle 3 — native arm64 runtime, SigLIP, and video stack

The acquired identity is
`google/siglip-base-patch16-224@7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`.
The preferred `model.safetensors` is 812,672,320 bytes with SHA-256
`2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`. The
planning receipt says remote code is not required and the duplicate
`pytorch_model.bin` was not acquired. These are acquisition facts, not runtime
validation.

Official documentation makes the stack **plausible**:

- Python 3.11.9 has an official macOS universal2 distribution, but the current
  Gate-0 contract is Linux `/usr/bin/python3.11`; universal2 is not a complete
  dependency closure.
- PyTorch documents CPU and MPS backends; MPS requires a supported macOS/device
  combination and has dtype/operator limits. Official docs state MPS does not
  support float64, while the current deterministic ranking path uses CPU-side
  float64 operations.
- Transformers documents SigLIP, local model directories, and offline controls
  (`HF_HUB_OFFLINE=1`, `local_files_only=True`). These controls do not prove
  complete assets or OS-level no-egress.
- SentencePiece, tokenizers, safetensors, Pillow, and NumPy remain version,
  wheel, ABI, and license closure questions.
- FFmpeg/ffprobe documentation supports machine-readable probing, but no native
  binaries, codecs, architectures, or sandbox behavior were observed.

The exact native lock, arm64 wheels, Python ABI, local-only cache behavior,
processor/tokenizer output, representation dimension, model load, and FFmpeg
behavior are all `NOT_OBSERVED`. No package was installed and the model was not
loaded.

## Cycle 4 — execution boundary and proportional security

Option A, an ordinary native CLI with fixed local assets, scrubbed environment,
read-only inputs, controlled outputs/cache, and explicit egress evidence, is
proportionate for an initial feasibility arm but cannot claim OS-enforced
network denial. App Sandbox is a supported Apple mechanism: a sandboxed app's
child inherits the sandbox, user-selected files can be passed with
security-scoped bookmarks, and entitlements describe resource access. However,
the network-client entitlement controls connection initiation and is not proof
that transmitted bytes are zero; helper signing, dynamic libraries, cache
paths, bookmarks, child lifecycle, and actual egress behavior require tests.

Option B, a signed App-Sandboxed app/helper, is therefore **optional and
unvalidated**, not necessary for the first CLI feasibility experiment. It is a
future product/security architecture if the threat model requires kernel-
enforced capabilities. Deprecated `sandbox-exec` is not a foundation. A VM is
also not a current prerequisite; it remains a possible future Linux portability
mechanism only if explicitly chosen.

The security decision is about properties, not mechanism count: preserve source
read-only behavior, provenance, output-root discipline, deterministic argv/env,
offline model loading, and recorded egress attempts/bytes. Promote a native
profile only after those properties are tested and its non-equivalence to Linux
is explicit.

## Cycle 5 — migration architecture and resource model

### Unchanged core

Keep identity, inventory, temporal sampling, embedding seam, ranking,
evaluation, policy, egress records, failure/lifecycle/repeatability, artifact
schemas, source immutability, and the 13-file artifact contract unchanged.

### Platform adapter

Future implementation work should concentrate platform decisions in a typed
adapter/profile boundary around the existing launcher/preflight/config seams.
The Linux adapter must preserve the literal current behavior. A macOS adapter
must return a distinct runtime identity and explicit capability/equivalence
status, not fabricate Linux attestation.

### Options

1. **Profile-based native CLI adapter (recommended):** one scientific pipeline,
   `linux_bwrap` authoritative profile, and `macos_native_dev` capability-limited
   profile. Lowest semantic churn and best auditability.
2. **macOS controller plus local Linux guest:** highest fidelity to current
   Gate-0 but not native macOS execution; guest provisioning and memory cost are
   additional work and not a prerequisite for native feasibility.
3. **Native macOS sandbox as a second authoritative profile:** eventual
   first-class target, but requires a new contract, signing/entitlements,
   egress, decoder, model, repeatability, and verifier evidence package.

Recommend Option 1 for native development, while retaining Option 2 only as a
future route for any real run that still requires the frozen Linux contract.
Option 3 is deferred.

### 24 GB unified memory

The 812.7 MB weight file is a storage lower bound, not a resident-memory
budget. Runtime/framework state, tokenizer/processor, activations, allocator
arenas, frame decode buffers, embeddings, filesystem cache, macOS, compression,
swap, and other applications share the unified pool. No safe concurrency or
“fits in 24 GB” claim is established. Start future experiments with one bounded
decoder/model pipeline and small batches/queues; measure before increasing
concurrency.

CPU-first is recommended as the baseline because it minimizes device/fallback
uncertainty and gives a clear deterministic comparison. MPS-second is an
optional, distinct profile; record unsupported operations, CPU fallbacks,
CPU↔MPS copies, peak unified memory, thermal state, and output parity. Do not
infer MPS success or speed from hardware identity.

## Cycle 6 — independent adversarial review

The red-team found four P1 blockers before native promotion: host-contract
equivalence, signed-child/security behavior, arm64 dependency closure, and
MPS/resource correctness. It also identified two scope guards: the CLI is
sufficient for Gate 0 and a native UI would be scope drift; and security should
be proportional but cannot be simplified by discarding the evidence that made
the Linux boundary meaningful.

The decisive future experiment matrix is:

1. clean arm64 runtime/dependency closure and exact frozen local SigLIP load;
2. signed helper/App Sandbox file, library, bookmark, lifecycle, and output
   boundary checks if that option is pursued;
3. child DNS/proxy/loopback/egress tests with attempted/transmitted byte
   accounting;
4. FFmpeg/ffprobe PTS/VFR fixture parity against existing deterministic oracles;
5. CPU versus MPS embedding and CPU float64 ranking parity with fallback
   detection;
6. fresh-process repeatability, digest invalidation, and artifact closure; and
7. bounded memory/thermal/concurrency measurements with predeclared stop rules.

Until this matrix is separately authorized and produces evidence, native macOS
is a feasibility hypothesis, not a promoted Gate-0 execution authority.

## Linux work worth preserving

Preserve the exact bwrap launcher, Linux runtime assumptions, attestation and
mount/argv digests, child network sentinel, Linux-specific tests/fixtures,
source immutability/policy semantics, and the full acquisition/provenance
record. These remain useful as a compatibility backend, parity oracle, and
recovery reference. Resume or alter the Linux line only on explicit user
authorization.

## Evidence and source ledger

Repository evidence is pinned to the frozen SHAs named above and the integrated
lane memos under `docs/agent-runs/run-20260913-macos-native-transition-codex/lanes/`.
Primary sources accessed 2026-09-13 include:

- Apple [App Sandbox](https://developer.apple.com/documentation/security/app-sandbox),
  [network client entitlement](https://developer.apple.com/documentation/bundleresources/entitlements/com.apple.security.network.client),
  [embedded command-line tools](https://developer.apple.com/documentation/security/protecting-user-data-with-app-sandbox),
  [security-scoped file access](https://developer.apple.com/documentation/security/accessing-files-from-the-macos-app-sandbox),
  and [Foundation Process](https://developer.apple.com/documentation/foundation/process).
- [PyTorch MPS backend](https://docs.pytorch.org/docs/stable/notes/mps.html).
- Hugging Face [Transformers installation/offline controls](https://huggingface.co/docs/transformers/main/installation),
  [model loading](https://huggingface.co/docs/transformers/main/models), and
  [SigLIP documentation](https://huggingface.co/docs/transformers/model_doc/siglip).
- [Python 3.11.9 release files](https://www.python.org/downloads/release/python-3119/),
  [SentencePiece](https://github.com/google/sentencepiece),
  [tokenizers](https://github.com/huggingface/tokenizers),
  [safetensors](https://huggingface.co/docs/safetensors/), and
  [FFmpeg documentation](https://www.ffmpeg.org/documentation.html).

The official-source lane memo records exact claim boundaries and negative
findings. Community sources were not needed for a material conclusion.

## Explicit non-actions

No native-macOS support was implemented. No package, Python, Homebrew, FFmpeg,
VM, container, or signing configuration was installed or changed. SigLIP was
not loaded and no inference was run. No protected media was accessed. Issue #17
was not activated. Canonical `main`, the planning/acquisition branch, and both
preservation sets were not modified.

