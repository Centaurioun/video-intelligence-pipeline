# ChatGPT native-macOS transition — six-cycle research ledger

**Date:** 2026-09-13  
**Branch:** `research/macos-native-transition-chatgpt-20260913`  
**Base:** `main@805e1e555185c3bde97e7a2cfe2b8efd31718465`  
**Mode:** independent feasibility/research spike  
**Codex independence:** `research/macos-native-transition-codex-20260913` was deliberately not read or fetched.

This ledger preserves how the recommendation changed across six cycles. It is intentionally not rewritten as if the final answer had been obvious from the start.

## Preservation precondition

Verdict: `PRESERVATION_INDEPENDENTLY_VERIFIED`.

Verified before research:

- Linux/bwrap archive branch tip `e29af835563bee9a1ca759a2fbeb7d4f1d62f508`.
- macOS pivot-baseline archive branch tip `755f5b2776921d02332fce55b2c1562dce982969`.
- all four annotated anchor tags dereference to exact frozen main/planning SHAs;
- Linux manifest blob `7780261426986991ff4295abf3e1e3db14be179d`;
- macOS baseline manifest blob `dbb4a2e80435c485dab15ca97a49176a7ee18e05`;
- both state `FROZEN_BY_GOVERNANCE_AND_IMMUTABLE_COMMIT_ID` and do not claim server-enforced immutability.

No local recovery bundle was opened.

---

## Cycle 1 — Authority and intent reconstruction

### Examined

- explicit current native-macOS deployment instruction;
- project charter;
- Gate-0 experiment contract;
- canonical contracts;
- v1.1 implementation specification;
- Linux Gate-0 implementation plan;
- pre-pivot current-state handoff.

### Initial hypothesis

Linux/bwrap had probably been elevated from a convenient implementation to a de facto protocol requirement.

### Findings

1. Charter/Gate contract do not name Linux, bwrap or literal Python paths.
2. Gate-0 requires local/offline model use and makes unauthorized processing/egress protocol-invalid.
3. v1.1 specification strengthens security to deny-by-default networking for process and children and zero transmitted bytes on blocked attempts.
4. The implementation plan explicitly labels Python 3.11.9/Linux bwrap decisions as “implementation choices within the approved contract, not new Gate-0 capabilities.”
5. Python 3.11.9 was selected because the repository already used Python, not because of a scientific requirement.

### What changed

The research direction became “abstract mechanism, preserve security outcome,” not “delete sandbox because Gate contract does not say Linux.”

### Rejected simplification

“Just run current Python code on macOS and call it Gate-0-equivalent.” Rejected because current v1.1 security semantics are stronger than mere offline intent.

### Remaining uncertainty

Whether v1.1's strong deny boundary should itself be relaxed for a local archive remained open for Cycle 4.

---

## Cycle 2 — Linux-specific surface inventory

### Examined

- `scripts/gate0-run.sh`;
- `src/gate0/launcher_attestation.py`;
- `src/gate0/stages/preflight.py`;
- `src/gate0/config.py`;
- `src/gate0/egress.py`;
- `src/gate0/contracts/validator.py`;
- `config/gate0/default.json`;
- `schemas/gate0/config.json` and `run_manifest.json`;
- `scripts/verify-gate0.py`;
- launcher/preflight/config/schema tests and semantic-closure fixtures;
- implementation receipt, handoff and historical cert memos.

### Findings

Linux coupling is concentrated but deeper than one shell script:

- literal bwrap/Python paths;
- Linux namespace and mount semantics;
- Linux shared-library roots;
- exact argv/mount digests;
- bwrap-shaped config/schema/run manifest;
- validators/tests/fixtures that require those exact fields;
- verifier that equates deny-network static evidence with presence of bwrap flags.

The scientific core does not materially depend on these Linux mechanics.

The Python `EgressGuard` was initially at risk of being mistaken for network enforcement. Code inspection showed it only creates deterministic DENY/BLOCKED ledger objects; real enforcement was intended to come from bwrap.

### What changed

Migration scope shrank from “port Gate-0” to “replace execution-boundary adapter and its serialized contract, plus tool adapters/runtime, while keeping the scientific core.”

### Rejected alternative

Reusing the current `SandboxAttestation` fields on macOS with dummy bwrap values. Rejected because it would falsify mechanism-specific evidence and make old/new artifacts semantically ambiguous.

### Remaining uncertainty

Best schema-version strategy: polymorphic backend object versus new run-manifest version remains a later design question; old Linux v1 artifacts must stay valid.

---

## Cycle 3 — Native Apple-Silicon runtime feasibility

### Examined

Official Python, PyTorch, Hugging Face/Transformers, PyPI package metadata and FFmpeg documentation. No packages were installed or executed.

### Findings

- Python 3.11.9 has an official universal2 macOS installer and can run natively on Apple Silicon.
- Current PyTorch supports macOS and a contemporary Python range containing 3.11; CPU path is supported.
- MPS is an official PyTorch/Transformers Apple-Silicon path.
- Current native ARM64 wheels exist for Tokenizers, SentencePiece, Safetensors, Pillow and NumPy in Python-3.11-compatible forms.
- Transformers supports local paths, `local_files_only=True`, `HF_HUB_OFFLINE=1`.
- FFmpeg is buildable on Darwin; exact project binary provenance remains unresolved.
- PyTorch warns reproducibility can differ by platform/device; MPS cannot be assumed bit-identical to CPU.

### Memory refinement

Known weight file is ~775 MiB. Raw resized image tensors and 768-d embedding storage are small relative to model/framework/decode buffers. Source-resolution FFmpeg decode buffering and framework/MPS caches are more important unknowns. With 24 GB unified memory, MPS shares the pool with macOS and CPU allocations. VM reservation would directly compete with this pool.

### What changed

“Native macOS might be viable” became “native ARM64 dependency ecosystem is clearly viable in principle.” CPU-first emerged as the preferred certification order; MPS became a separate candidate configuration rather than an automatic accelerator.

### Rejected alternatives

- VM as package-compatibility insurance: rejected by user requirement and lack of dependency necessity.
- MPS-first: rejected because correctness/repeatability and unsupported-op behavior are not yet observed.
- Abandon Python 3.11.9 immediately: rejected for first spike; keeping it initially reduces simultaneous variables and native support exists. Literal `/usr/bin/python3.11` is still retired.

### Remaining uncertainty

Exact wheel-only lock compatibility, real CPU throughput, real MPS SigLIP operator closure and FFmpeg provenance.

---

## Cycle 4 — Proportionate native execution boundary/security

### Examined

Official Apple App Sandbox entitlements/docs, child-process inheritance, file access/security-scoped bookmarks, and Network Extension alternatives.

### Starting possibilities

A. direct native CLI + offline/library controls + observation;  
B. signed App-Sandboxed runner/helper;  
C. stronger system-level filtering/content filter.

### Findings

- App Sandbox requires the network-client entitlement to initiate outbound connections, including connections to same-machine servers.
- Child processes launched by `Process` or fork/exec inherit the parent sandbox capabilities.
- User-selected read-only file access and read-only security-scoped bookmarks are supported.
- A minimal runner can therefore plausibly replace the *security outcome* of bwrap without a guest OS.
- Network Extension/content filtering is more infrastructure than this Gate needs.
- Direct CLI software flags cannot prove zero-byte prevention if an unexpected library attempts network access.

### What changed

App Sandbox moved from “possibly over-engineered” to “preferred and proportionate if current v1.1 zero-egress semantics are retained.” It is still not a scientific invariant.

### Preserved dissent

A direct CLI is the simpler architecture and may be acceptable if the user later explicitly revises security policy to observation + invalidation. This research does not recommend silently making that revision.

### Rejected alternatives

- `sandbox-exec`: explicitly excluded/deprecated-historical foundation.
- Network Extension/content filter: rejected unless App Sandbox cannot meet the child/runtime boundary.
- VM/network namespace: excluded from current deployment path.

### Remaining uncertainty

Actual DNS/UDP/proxy sentinel behavior under App Sandbox; dynamic file-grant propagation to a real Python/FFmpeg child stack; code-signing/native-library packaging details.

---

## Cycle 5 — Migration impact and architecture options

### Examined

Current module ownership and dependencies, schemas and verifier behavior, plus package/security findings from Cycles 2–4.

### Option comparison

1. Direct Python CLI: simplest/high reuse, but weaker than v1.1 network boundary.
2. Minimal App-Sandboxed macOS runner + unchanged Python scientific core: moderate adapter work, full native CPU/MPS, no VM, strong boundary, high reuse.
3. Native runtime plus Network Extension/content filter: strong but disproportionate system/security surface.

### Preferred direction

Option 2.

Introduce a platform-neutral execution-boundary abstraction with a macOS backend first and preserve Linux bwrap as dormant backend/history. Do not translate Linux-specific fields literally. The common contract should bind outcome/provenance: launcher/runtime identities, environment, read/write roots, no-egress state, child sentinel and backend-profile digest. Backend-specific evidence records how those outcomes are implemented.

### What changed

Recommendation became concrete enough for a future feasibility implementation spike, but not enough for architecture approval or `writing-plans` because key mechanisms remain NOT_OBSERVED.

### Rejected migration styles

- rewrite scientific core: unnecessary;
- delete Linux code/tests: violates preservation purpose;
- make macOS pretend to be Linux schema: bad provenance;
- make App Sandbox a full GUI/product project: unnecessary; runner should remain minimal and Gate-0-focused.

### Remaining uncertainty

Whether project-owned external Python/FFmpeg or an embedded packaged runtime is the least-complex sandbox-compatible worker arrangement.

---

## Cycle 6 — Adversarial self-review

### Attack: Linux might actually encode a hidden scientific invariant

No evidence found. The real invariant is attributable local execution plus policy/security/repeatability evidence. **Recommendation survives.**

### Attack: App Sandbox is security theater for a local video index

Counterpoint: scientific ranking does not need it, but protected archive policy and v1.1 explicitly require zero-byte process/child denial. App Sandbox is lighter than a VM/system extension. **Recommendation survives conditionally.**

### Attack: App Sandbox may make Python ML packaging impractical

Strong criticism. Official Apple docs establish the mechanism, not this exact stack. This becomes the primary future feasibility question. **Recommendation is downgraded from “architecture choice” to “preferred direction pending spike.”**

### Attack: package availability is not dependency closure

Correct. Individual wheels do not prove one compatible lock. **Exact runtime remains NOT_ESTABLISHED.**

### Attack: MPS will be faster, so CPU-first wastes time

Unsupported. CPU-first is about reproducibility/mechanism isolation. CPU may fail resource budget, at which point MPS can be studied before held-out freeze. **MPS-first remains rejected.**

### Attack: CPU and MPS share memory on Apple Silicon anyway; memory difference is irrelevant

Incorrect framing. Both share unified memory with the OS; MPS additionally has device/graph cache behavior. The critical design is bounded concurrency and real measurement, not assuming separate VRAM. **Memory conclusion survives.**

### Attack: App Sandbox guarantees every DNS/proxy/loopback denial we need

Not yet proven. Apple docs cover outgoing connection entitlement and inheritance, but the exact sentinel matrix is **NOT_OBSERVED**. **Future spike must measure it.**

### Attack: Direct CLI plus disconnecting Wi-Fi is simpler

Operationally fragile, does not cover Ethernet/local interfaces/process policy robustly, and produces weaker reproducible evidence. **Rejected as scored-run architecture.**

### Attack: user could avoid signing/Xcode complexity by using a VM

Contradicts explicit current deployment requirement, wastes unified memory, and package evidence does not require Linux. **Rejected.**

## Final cycle-6 disposition

`NATIVE_MACOS_PRIMARY_FEASIBLE_IN_PRINCIPLE_APP_SANDBOX_BOUNDARY_CPU_FIRST_PENDING_FEASIBILITY_SPIKE`

No criticism discovered a reason to return to Linux as current critical path. The strongest unresolved risk is whether the supported App Sandbox mechanism integrates cleanly with the exact native Python/PyTorch/FFmpeg stack and dynamic read-only source/model scopes. That must be measured before architecture approval.

---

## Research non-actions

- No Codex macOS research branch/report/ledger/memo was read.
- No canonical or planning branch was modified.
- No preservation ref/tag/manifest was modified.
- No Gate specification/contract was modified.
- No implementation plan was created.
- No code was implemented.
- No package/tool/model was installed or provisioned.
- SigLIP was not loaded or executed.
- No inference/smoke/scored Gate-0 run occurred.
- No protected/archive media was inspected or processed.
- Issue #17 remained inactive.
