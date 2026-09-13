# Independent native Apple-Silicon macOS transition research — ChatGPT track

**Date:** 2026-09-13  
**Research branch:** `research/macos-native-transition-chatgpt-20260913`  
**Frozen canonical base:** `805e1e555185c3bde97e7a2cfe2b8efd31718465`  
**Frozen planning/acquisition evidence:** `fd72fe2ad4401d64f50457dcb9c6b3ff6a106299`  
**Mode:** feasibility/research spike only; no implementation or implementation plan  
**Independence rule:** the Codex native-macOS research branch and its research artifacts were not read.

## Research verdict

`NATIVE_MACOS_PRIMARY_FEASIBLE_IN_PRINCIPLE_APP_SANDBOX_BOUNDARY_CPU_FIRST_PENDING_FEASIBILITY_SPIKE`

Native Apple-Silicon macOS appears technically viable as the current Gate-0 deployment target without a Linux VM, x86 emulation, containerized second OS, or separate Linux computer. The strongest current design is to keep the existing Python scientific core, replace the Linux-specific bwrap launcher/attestation layer with a platform-neutral execution-boundary abstraction, and implement the primary macOS backend as a **minimal signed App-Sandboxed runner/helper boundary** with no outgoing/incoming network entitlement. The child Python/FFmpeg stack should inherit that sandbox. Source/model roots should be read-only grants; only the declared output root should be writable. The existing Linux/bwrap launcher should remain preserved as a dormant backend/portability line, not be deleted or rewritten.

The App Sandbox is **not a scientific Gate-0 invariant**. It is the preferred native mechanism because the current approved v1.1 security specification requires a deny-by-default process-and-child network boundary with zero transmitted bytes. A plain native CLI with `HF_HUB_OFFLINE`, `local_files_only`, sanitized environment and static no-provider checks is useful defense-in-depth but does not by itself preserve that enforcement property. If the project later deliberately weakens the security specification from prevention to observation/fail-after-detection, a direct CLI could be sufficient; that would be a versioned security/protocol decision, not a transparent platform port.

First certification should be **CPU-first**. MPS should be a second, separately frozen runtime/device configuration after CPU feasibility and repeatability are established. PyTorch explicitly does not guarantee identical reproducibility across platforms or CPU/GPU devices, and Hugging Face documents remaining unsupported MPS operations/fallback behavior. A scored configuration must not silently mix CPU and MPS kernels.

---

## Preservation verification

State: `PRESERVATION_INDEPENDENTLY_VERIFIED`.

Remote preservation evidence was verified before research:

- Linux/bwrap dormant preservation branch: `archive/linux-bwrap-pre-macos-pivot-20260913@e29af835563bee9a1ca759a2fbeb7d4f1d62f508`.
- Native-macOS pivot baseline branch: `archive/macos-native-pivot-base-20260913@755f5b2776921d02332fce55b2c1562dce982969`.
- Both preservation sets' annotated main-anchor tags dereference to `805e1e555185c3bde97e7a2cfe2b8efd31718465`.
- Both planning-anchor tags dereference to `fd72fe2ad4401d64f50457dcb9c6b3ff6a106299`.
- Linux preservation manifest blob: `7780261426986991ff4295abf3e1e3db14be179d`.
- macOS baseline manifest blob: `dbb4a2e80435c485dab15ca97a49176a7ee18e05`.
- Both state `FROZEN_BY_GOVERNANCE_AND_IMMUTABLE_COMMIT_ID`; neither claims server-enforced immutability.
- The same-disk bundle and its reported SHA-256 were not independently accessed by this ChatGPT track and therefore remain reported local recovery evidence, not independently measured host-loss protection.

Evidence state: **VERIFIED repository fact** for remote refs/tags/manifests; **NOT_OBSERVED** for the local-only bundle itself.

---

# Cycle 1 — Authority and intent reconstruction

## 1.1 Authority map

| Layer | What it actually requires | Platform consequence | Evidence state |
|---|---|---|---|
| Explicit current user direction | Native Apple-Silicon macOS is the current product target; no VM/x86 emulation/separate Linux current path; 24 GB unified memory is a first-class constraint; Linux remains dormant portability work. | Native macOS controls lower-level prior implementation choices. | Explicit current user authorization |
| `docs/project/00_PROJECT_CHARTER.md` | Local-first pipeline; source immutability; evidence discipline; source-native PTS/timebase correctness; human editorial boundary. | No OS or sandbox technology is prescribed. | VERIFIED repository fact |
| `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md` | One locally executed offline image-text semantic arm; local media; immutable source; frozen config/provenance; repeatability; unauthorized processing/egress invalidates protocol; cloud/provider fallback prohibited. | Linux, bwrap and literal Python paths are not named. | VERIFIED repository fact |
| `docs/architecture/CANONICAL_CONTRACTS.md` | Gate-0 decisions are local-only; policy is revalidated; representations bind model/processor/runtime behavior; run manifest binds tool/runtime observations. | Requires attributable local execution, not a specific OS. | VERIFIED repository fact |
| `docs/implementation-spec-v1.1.md` | Adds a deny-by-default network boundary for process and children including DNS/proxy/provider routes; a blocked call transmits zero bytes; secrets fail closed. | Stronger security/evidence requirement, but still no Linux/bwrap mechanism is named. | VERIFIED repository fact |
| `docs/plans/2026-09-12-gate0-implementation.md` | Explicitly labels Python 3.11.9 and Linux `bwrap --unshare-net --die-with-parent`, literal paths/mounts and one launcher shape as **implementation-boundary choices within the approved contract**. | This is where Linux-specific mechanics become frozen for the existing implementation. | VERIFIED repository fact |
| Current T00–T11 implementation/certification | Hard-codes and validates the Linux implementation choice synthetically. | Linux specifics are certified implementation facts, not proof they are scientific invariants. | VERIFIED repository fact; real Linux enforcement remained NOT_OBSERVED |

## 1.2 Direct answers

- **Does Gate 0 itself require Linux?** No. The Gate contract and project charter do not.
- **Does Gate 0 itself require bwrap?** No. bwrap is the chosen Linux backend in the implementation plan.
- **Does Gate 0 itself require `/usr/bin/python3.11`?** No. Exact interpreter/runtime identity and reproducibility are required; the literal path is an implementation binding.
- **Does Gate 0 scientifically require Python 3.11.9?** No. The plan says it was chosen because the repo already used Python and had no competing runtime. Changing it requires a design/plan revision because it changes runtime identity, not because 3.11.9 has scientific meaning.
- **Does Gate 0 require no unauthorized egress?** Yes. At the experiment-contract level, unauthorized egress invalidates protocol. The current v1.1 implementation spec further requires a deny-by-default process/child boundary and zero transmitted bytes for denied attempts.
- **Does that security boundary have to be Linux-namespace enforcement?** No. The security result is normative; the Linux mechanism is not.
- **Does the current project have authority to revisit the mechanism?** Yes: the user explicitly changed the deployment target after preserving the prior Linux line. A native redesign still needs a later versioned spec/design and fresh synthetic certification before real execution.

### Cycle-1 refinement

Initial suspicion that Linux/bwrap was over-constrained is confirmed. A second correction is equally important: replacing bwrap with mere library offline flags would overcorrect and silently weaken v1.1. The redesign should abstract the **enforced execution boundary**, not delete it by inertia in the opposite direction.

---

# Cycle 2 — Exhaustive Linux-specific surface inventory

The live pre-pivot implementation couples Linux at multiple layers. The table below is the migration inventory, not a proposed patch list.

| Surface | Current Linux coupling | Classification | Native-macOS disposition |
|---|---|---|---|
| Gate contract / charter | Local/offline, immutable, provenance/repeatability, unauthorized egress invalid; no Linux tokens. | PLATFORM-NEUTRAL INVARIANT | Keep unchanged except any later clarifying versioned wording approved by user. |
| `docs/implementation-spec-v1.1.md` security semantics | Deny-by-default process/child network boundary, zero transmitted bytes. | PLATFORM-NEUTRAL INVARIANT | Preserve outcome; make execution mechanism platform-neutral in a future spec revision. |
| `scripts/gate0-run.sh` | Requires `/usr/bin/bwrap` and `/usr/bin/python3.11`; Linux launcher only. | LINUX BACKEND DETAIL | Preserve in Linux backend/archive; add native macOS launcher/backend instead of mutating historical meaning. |
| `src/gate0/launcher_attestation.py` | Exact bwrap argv, Linux `/usr`, `/lib`, `/lib64`, `/etc/ld.so.cache`, `/dev`, `/proc`, PATH `/usr/bin:/bin`; exact argv/mount digests. | LINUX BACKEND DETAIL + MUST-BE-REDESIGNED FOR MACOS | Factor conceptual boundary attestation from backend-specific evidence. Preserve Linux implementation as backend-specific code/history. |
| `src/gate0/stages/preflight.py` `SandboxAttestation` | Data model names `bwrap_*`, `net_unshared`; synthetic attestation is Linux-shaped; real observer probes bwrap. | MUST-BE-REDESIGNED FOR MACOS | Replace active generic model with a platform-neutral `ExecutionBoundaryAttestation` (name illustrative), with backend identity and backend-specific evidence. |
| `config/gate0/default.json` runtime | Literal `/usr/bin/python3.11`; exact 3.11.9. | Literal path = LINUX BACKEND DETAIL; exact runtime identity = PLATFORM-NEUTRAL INVARIANT | Retire literal path. For first native feasibility work, retaining 3.11.9 is useful to reduce simultaneous variables because official Python ships a native universal2 build. |
| `config/gate0/default.json` sandbox | bwrap path/version/digest, Linux mount roots, `net_unshared`, exact digests. | LINUX BACKEND DETAIL | Move to backend-specific Linux profile; macOS profile should bind app/runner signature, entitlements, interpreter/tool digests, file grants, environment policy and network-deny evidence. |
| `src/gate0/config.py` | Required `sandbox` fields and enums hard-code bwrap/net_unshared. | MUST-BE-REDESIGNED FOR MACOS | Version config contract to common boundary invariants + backend-specific evidence. |
| `schemas/gate0/config.json` | Requires Linux sandbox keys. | MUST-BE-REDESIGNED FOR MACOS | Version or branch schema. Do not silently reinterpret v1 Linux artifacts. |
| `schemas/gate0/run_manifest.json` | `sandbox` object requires bwrap fields and `net_unshared=true`. | MUST-BE-REDESIGNED FOR MACOS | Prefer a versioned boundary object with `backend_id`, common attestation/provenance fields, and typed backend details. Preserve ability to validate old v1 artifacts. |
| `src/gate0/contracts/validator.py` | Semantic closure expects exact bwrap-shaped sandbox fields. | MUST-BE-REDESIGNED FOR MACOS | Validate common invariant plus selected backend contract. |
| `tests/gate0/integration/test_preflight_egress.py` | Literal bwrap launcher test; Linux synthetic attestation. | LINUX BACKEND DETAIL / TEST TO PRESERVE | Keep as Linux backend regression; add platform-neutral and macOS-boundary tests. |
| `tests/gate0/unit/test_schemas.py`, `test_config.py`, launcher tests | Assert exact bwrap field sets/digests. | LINUX BACKEND DETAIL / MUST-BE-EXTENDED | Old artifact tests remain; new version gets macOS profile tests. |
| semantic-closure fixture `run_manifest.json` and related fixtures | Persist bwrap-shaped sandbox object. | HISTORICAL/SYNTHETIC LINUX EVIDENCE | Preserve byte-identically for Linux v1; create separate macOS-vNext fixtures. |
| `scripts/verify-gate0.py --deny-network` | Static check merely searches launcher text for `--unshare-net`/`--die-with-parent`. | LINUX BACKEND DETAIL | Replace active generic check with backend-aware static attestation. Runtime no-egress still requires observed boundary/sentinel evidence. |
| `src/gate0/egress.py` | No Linux syscalls; typed DENY/BLOCKED event seam. It does **not** intercept sockets. | PLATFORM-NEUTRAL INVARIANT/test seam | Reuse ledger/redaction types; never promote it to the actual macOS network boundary. |
| `docs/gate0/implementation-receipt.md`, Issue12–14 cert memos | Certify Linux-shaped synthetic contract and explicitly retain real host enforcement as NOT_OBSERVED. | HISTORICAL-ONLY for native design, valuable Linux evidence | Preserve; do not rewrite history. |
| `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` frozen pre-pivot | Describes missing Linux host as blocker. | HISTORICAL PRE-PIVOT STATE | Later reconciliation, not this independent spike, should update global state after design reconciliation. |
| Temporal, identity, canonical JSON, inventory, policy semantics, split/labels, PTS sampling, ranking/evaluation, artifact topology, repeat comparison | No inherent Linux coupling found in their scientific behavior. | PLATFORM-NEUTRAL INVARIANT | Reuse. Any call-site dependency on old attestation type is adapter work, not algorithm redesign. |

### Important verifier finding

`verify-gate0.py --deny-network` is **static/synthetic evidence**: it looks for bwrap flags in launcher source. The verifier itself says static checks cannot claim real runtime behavior. A native redesign must retain that epistemic distinction.

### Important egress seam finding

`EgressGuard.request()` constructs a typed DENY/BLOCKED event with `transmitted_bytes=0`; it is a deterministic policy/test seam, not a socket-level interceptor. The current real enforcement design is bwrap's isolated network namespace. On macOS, App Sandbox or another enforceable platform boundary must supply the actual denial if v1.1 zero-byte semantics are retained.

### Cycle-2 refinement

The native migration is concentrated. The core retrieval science does not need rewriting. The high-change region is launcher/attestation/preflight + configuration/schema/validator + verifier/fixtures/tests + later authority documentation.

---

# Cycle 3 — Native Apple-Silicon runtime feasibility

## 3.1 Runtime/package compatibility

| Component | Native Apple-Silicon evidence | Current conclusion | Evidence state |
|---|---|---|---|
| Python 3.11.9 | Python.org 3.11.9 release publishes a macOS 64-bit universal2 installer; Python macOS docs explain universal2 native execution on Apple Silicon. | Native runtime is feasible. Exact 3.11.9 can be retained initially, but is not scientifically sacred. | OFFICIAL-DOC-SUPPORTED |
| PyTorch CPU | Official PyTorch install docs support macOS and current Python 3.10–3.14 range. | Native CPU path feasible in principle. | OFFICIAL-DOC-SUPPORTED |
| PyTorch MPS | Official PyTorch/Hugging Face docs support Apple M-series via Metal/MPS. | MPS feasible in principle; exact SigLIP operator closure/repeatability remains untested. | OFFICIAL-DOC-SUPPORTED + NOT_OBSERVED |
| Transformers / SigLIP | Official Transformers docs support `SiglipModel`/processor and Apple Silicon; current installation docs support Python 3.10+ and PyTorch. | Native framework/model path feasible in principle. | OFFICIAL-DOC-SUPPORTED |
| Tokenizers | Current PyPI publishes macOS 11+ ARM64 abi3 wheels (`cp310-abi3`) valid for Python 3.10+. | Python 3.11-class native wheel available. | OFFICIAL package metadata supported |
| SentencePiece | Current PyPI publishes CPython 3.11 macOS 11+ ARM64 wheel. | Native wheel available. | OFFICIAL package metadata supported |
| Safetensors | Current PyPI publishes macOS 11+ ARM64 abi3 wheel. | Native wheel available. | OFFICIAL package metadata supported |
| Pillow | Current PyPI publishes CPython 3.11 macOS 11+ ARM64 wheel. | Native wheel available. | OFFICIAL package metadata supported |
| NumPy | Current PyPI publishes Apple-Silicon wheels; contemporary releases support native macOS arm64. | Native package availability clear; exact compatible version must be lock-resolved later. | OFFICIAL package metadata supported |
| FFmpeg/ffprobe | FFmpeg upstream documents Darwin/Xcode build support but primarily distributes source and links to third-party macOS builds. | Native FFmpeg is feasible, but exact binary provenance/path/version is NOT_ESTABLISHED for this project. | OFFICIAL-DOC-SUPPORTED + NOT_ESTABLISHED |

These individual package facts do **not** prove an exact mutually compatible, hash-pinned Python 3.11.9 lock. That remains `NOT_ESTABLISHED` until a later bounded resolver/install task.

## 3.2 Local SigLIP loading

Transformers officially documents `HF_HUB_OFFLINE=1` to prevent Hub HTTP calls and `local_files_only=True` to restrict `from_pretrained()` to local files. The acquired bundle is already revision-pinned and hash-verified. A native runtime should use the explicit local bundle path and controlled cache root; runtime must not consult the Hub after freeze.

These controls are **defense in depth**, not the enforcement boundary.

## 3.3 CPU vs MPS and determinism

PyTorch's current reproducibility guidance states that complete reproducibility is not guaranteed across releases/platforms and that CPU and GPU execution may differ even with identical seeds. For a diagnostic retrieval benchmark whose repeatability rule requires identical candidate identities/top-ten order under a frozen configuration, changing CPU ↔ MPS is a configuration change.

Recommendation:

1. certify the first native runtime on CPU, float32 model compute, fixed threading and deterministic settings where supported;
2. observe output dimension, finite/non-zero vectors and exact replay behavior;
3. measure whether CPU meets the Gate-0 ≤4 h index budget on authorized development data later;
4. study MPS only as a second pre-held-out configuration if CPU performance is inadequate or acceleration is desirable;
5. for MPS certification, disable silent `PYTORCH_ENABLE_MPS_FALLBACK=1` behavior; unsupported MPS operations should fail visibly unless mixed-device behavior is explicitly designed, frozen and validated;
6. freeze device, precision, package versions, thread settings and preprocessing into the configuration/space identity before held-out ranking.

## 3.4 24 GB unified-memory analysis

No live memory measurement was performed. The following are bounded arithmetic/inferences, not RSS claims.

- Acquired `model.safetensors`: **812,672,320 bytes ≈ 775 MiB** on disk (`MATCHED` acquisition evidence). A float32 in-memory parameter footprint should be of the same order, but framework copies/metadata/allocator behavior are NOT_OBSERVED.
- One preprocessed `224×224×3` float32 image tensor is about **0.574 MiB**; eight technical samples (one 4-second window at 2 FPS) are about **4.59 MiB** before intermediate activations. This does not estimate model activations.
- A 768-dimensional float64 pooled window vector is 6,144 bytes. For the maximum 120-minute Gate-0 corpus, 1,800 four-second windows would be about **10.5 MiB** if all pooled vectors were held in memory. Retaining all eight float64 frame vectors for all 1,800 windows would be about **84.4 MiB**. Streaming can reduce this further.
- Source decode buffers can be substantially larger than 224-pixel tensors because FFmpeg decodes source-resolution frames before resize. Exact codec/resolution buffering is NOT_ESTABLISHED; bounded decode queues are therefore more important than micro-optimizing embedding storage.
- MPS shares the same 24 GB unified-memory pool with macOS, CPU allocations and other applications; it is not separate VRAM. Hugging Face explicitly notes that the whole MPS model must fit in unified memory and describes MPS graph/device caches. Concurrency therefore needs deliberate bounding.

Design implication: begin with one bounded decoder/embedding worker path and a small fixed batch (the natural eight samples/window is an upper candidate, not a frozen choice) rather than parallel model replicas. Measure RSS, system memory pressure, compressed memory/swap, MPS allocated memory if applicable, and decode queue depth before increasing concurrency.

A Linux VM would add a guest OS and reserved/committed guest memory while also moving away from direct native MPS. It is therefore contrary to the current deployment requirement and offers no scientific advantage that justifies that memory tax for this Gate-0 path.

### Cycle-3 refinement

Native arm64 package feasibility is strong enough to reject “Linux is needed for ML dependencies” as a current premise. Exact dependency closure, FFmpeg provenance, real SigLIP load, CPU timing, and MPS operator/determinism behavior remain NOT_OBSERVED/NOT_ESTABLISHED and belong in a future implementation feasibility spike.

---

# Cycle 4 — Proportionate macOS execution boundary and security

## Option A — direct native CLI with software offline controls

Mechanisms:

- frozen local SigLIP path;
- `local_files_only=True`, `HF_HUB_OFFLINE=1`, controlled cache;
- sanitized environment/proxy variables;
- static provider/network-import checks;
- source opened read-only by convention and before/after source digest checks;
- deterministic EgressGuard ledger and active observation/failure policy.

Advantages: minimal migration, no Xcode/signing wrapper, direct CPU/MPS use, lowest operational friction.

Problem: the Python EgressGuard is not a socket interceptor. Library flags and static scans cannot guarantee that an unexpected child/library bug transmits zero bytes. This option therefore does **not** preserve the current v1.1 deny-by-default process/child zero-byte boundary. It could be scientifically usable only after an explicit versioned decision that observation + invalidation is proportionate enough for policy/privacy. That would be a genuine security-spec relaxation.

Disposition: **not recommended as the scored Gate-0 boundary under unchanged security goals**. Keep it useful for non-scored local development/tests that never consume protected media.

## Option B — minimal signed App-Sandboxed runner/helper (recommended)

Apple's current App Sandbox documentation states that restricted capabilities require entitlements. `com.apple.security.network.client` grants outgoing connections, including connections to a server on the same machine. Omitting outgoing and incoming network entitlements from a sandboxed scored runner provides an OS-enforced native network boundary. Apple also documents that child processes launched with `Process` or fork/exec inherit the parent's sandbox capabilities.

File policy can use user-selected read-only access and security-scoped bookmarks. Apple explicitly provides a read-only security-scope option. A dedicated output location can be read/write while source/model roots remain read-only. The runner can launch the Python/FFmpeg worker with an explicitly constructed environment instead of inheriting the interactive shell.

Proposed conceptual evidence, not yet implemented:

- backend identity such as `macos_app_sandbox_v1`;
- signed runner executable digest + code-signing identity/CDHash and entitlements digest;
- explicit absence of `network.client` and `network.server` entitlements;
- runtime/interpreter/FFmpeg executable digests;
- input/model read-only scope identities and output writable scope identity/config digest;
- sanitized environment digest;
- child launch descriptor digest;
- active child sentinel results for loopback/remote TCP, UDP/DNS/proxy/provider-shaped attempts with zero successful transmissions;
- OS version/architecture and boundary profile digest.

This is a native replacement for the security **outcome**, not an attempt to mimic Linux namespaces field-for-field.

Important uncertainty: Apple documentation establishes the mechanisms, but the exact integration of project-owned CPython + PyTorch native libraries + FFmpeg + dynamic user-selected archive/model paths under one inherited sandbox is `NOT_OBSERVED`. Apple has specific rules for embedded command-line tools and inheritance; dynamic file rights/bookmark propagation to the child must be proven in the feasibility spike rather than assumed.

Disposition: **recommended** because it preserves strong no-egress/source-write constraints without a VM or system extension.

## Option C — Network Extension/content filter or equivalent system-level filtering

Apple's Network Extension stack can implement content-filter providers that allow/drop flows, but this introduces special entitlements, system-extension lifecycle/permissions, broader system integration and substantially more operational surface than Gate 0 needs.

Disposition: **rejected as disproportionate** unless App Sandbox proves unable to enforce the required child boundary. It is a reconsideration fallback, not the current design.

## `sandbox-exec`

Explicitly rejected as the native foundation. The project should use supported App Sandbox APIs/capabilities rather than build a new dependency on deprecated/historical sandbox tooling.

## Security proportionality conclusion

Scientific validity and containment are distinct:

- retrieval metrics, PTS correctness and repeatability do not intrinsically require a sandbox;
- local privacy/policy does require proving that protected media/frames/vectors do not egress;
- the current implementation spec intentionally upgraded that to fail-closed zero-byte process/child denial;
- App Sandbox is proportionate because it is native OS machinery, adds negligible steady-state memory compared with a VM, and simultaneously constrains network and filesystem reach;
- a Network Extension is disproportionate for this local performing-arts archive unless the simpler App Sandbox mechanism fails feasibility.

### Cycle-4 refinement

App Sandbox is **conditionally necessary for the recommended architecture**, not an immutable Gate scientific requirement. It is the least-complex currently supported native mechanism found that preserves the existing strong no-egress semantics.

---

# Cycle 5 — Migration impact and architecture options

## 5.1 Unchanged scientific core

The following should remain semantically unchanged:

- source occurrence/revision/provenance identities;
- source immutability and policy revalidation;
- 13 Gate-0 result artifact ownership/topology;
- query/label/blinding rules;
- source-disjoint split constraints;
- half-open four-second windows and exact rational target schedule;
- PTS/timebase-first frame selection; never `seconds × nominal FPS` for VFR identity;
- model acquisition identity and hashes;
- frame L2 → mean pool → window L2 representation semantics;
- exact local cosine/ranking/tie rules;
- metrics/decision precedence;
- attempt/retry/invalidation/rollback semantics;
- repeat-comparison principle and explicit NOT_OBSERVED discipline.

## 5.2 Platform-adapter work

High-change surface:

- launcher and execution-boundary attestation;
- preflight's sandbox model/observer;
- config and config schema;
- run-manifest sandbox/boundary schema;
- semantic validator closure;
- static verifier network-boundary checks;
- sandbox/launcher/config/schema fixtures and tests.

Moderate-change surface:

- decoder tool resolution/provenance for native FFmpeg/ffprobe;
- embedding adapter/runtime binding for native Transformers/SigLIP and explicit CPU/MPS device configuration;
- environment/cache/thread-control identity.

Low/no-change core:

- canonical serialization/identity;
- inventory/split/labels;
- temporal math;
- metadata baseline;
- ranking/evaluation;
- artifact publication and repeat comparison except where they consume the boundary record.

## 5.3 Authority/documentation work after design approval

A later task must create a versioned macOS-native execution specification rather than rewriting Linux history. It should distinguish:

1. platform-neutral Gate/security invariants;
2. macOS App-Sandbox backend contract;
3. preserved Linux/bwrap backend contract;
4. schema-version compatibility for old Linux v1 results;
5. device/runtime configuration identity for CPU vs MPS.

Only after user approval should `writing-plans` produce an implementation plan. This research spike does not do that.

## 5.4 Linux work worth preserving

Preserve exactly:

- `scripts/gate0-run.sh` Linux launcher behavior;
- existing `launcher_attestation.py` bwrap argv/mount/digest logic as Linux backend evidence/possible future backend;
- Linux-shaped synthetic fixtures and tests;
- Issue12–14 launcher certification history;
- implementation receipt and rejected/remediated launcher design history;
- Linux config profile semantics;
- preservation tags/manifests and pre-pivot anchors.

Do not delete this work just because it is dormant. Do not make it the active macOS schema by forcing fake bwrap fields into macOS results.

## 5.5 Three native architecture options

| Option | Protocol fidelity | Complexity | 24 GB efficiency | CPU/MPS access | Security | Portability | Current-code reuse | Testability | Disposition |
|---|---|---|---|---|---|---|---|---|---|
| 1. Direct native Python CLI + software offline controls | Scientific core high; v1.1 security lower unless spec relaxed | Lowest | Excellent | Excellent | Observation/defense-in-depth, not equivalent prevention | High core portability | Highest | High | Reject for scored run under current security semantics |
| 2. **Minimal App-Sandboxed macOS runner + existing Python core** | **High** | Moderate | **Excellent; no guest OS** | **Direct CPU/MPS** | **Strong native process/child boundary** | High if common boundary interface retains Linux backend | High | High after runner seams are injectable | **Recommended** |
| 3. Native CLI/app + Network Extension/content filter | High security possible | High / system-level | Good but more services | Direct CPU/MPS | Strong | Lower, macOS-specialized | Medium | Higher operational test burden | Reject as security over-engineering unless option 2 fails |

## 5.6 Recommended design direction

Adopt a **platform-neutral Gate-0 execution-boundary interface** and make the current product backend `macos_app_sandbox_v1`.

Conceptual boundary responsibilities:

1. attest platform/OS/architecture;
2. bind launcher/runner code signature and executable digest;
3. bind exact Python/runtime/tool/dependency/config identities;
4. bind source/model read-only and output writable access policy;
5. construct a sanitized environment;
6. enforce no outgoing/incoming network for parent and children;
7. run active denial sentinels and record real outcomes separately from the deterministic policy ledger;
8. launch the unchanged stage CLI/core;
9. preserve fail-closed preflight semantics;
10. serialize backend-neutral evidence plus backend-specific attestation details.

The dormant Linux implementation can implement the same conceptual interface later as `linux_bwrap_v1` without changing its preserved historical artifacts.

---

# Cycle 6 — Adversarial self-review

## Challenge 1: Are we weakening a real Gate invariant by removing Linux?

**Finding:** No. Linux is not in the Gate/charter/canonical contracts; it is explicitly an implementation-plan choice. The recommendation retains local/offline, source immutability, runtime provenance, fail-closed preflight, and strong no-egress semantics.  
**Effect on recommendation:** unchanged.

## Challenge 2: Are we retaining Linux assumptions by inertia?

**Finding:** The initial design almost did: literal Python path, bwrap-shaped run-manifest fields and mount vocabulary are not portable invariants. They should be versioned/backend-specific rather than translated mechanically into fake macOS equivalents.  
**Effect:** reinforces platform-neutral boundary abstraction and versioned schema.

## Challenge 3: Is App Sandbox security theater or over-engineering?

**Finding:** It would be over-engineering if Gate 0 only needed local functional correctness. But v1.1 currently requires process/child deny-by-default with zero transmitted bytes, and protected archive bytes/frames/vectors are governed data. App Sandbox is the native OS mechanism and is substantially lighter than Network Extension or a VM.  
**Dissent preserved:** if a later user-approved protocol revision decides prevention is disproportionate and observation/invalidation is sufficient, direct CLI becomes the simpler winner.  
**Effect:** App Sandbox remains recommended, conditionally tied to preserving current security semantics.

## Challenge 4: Could App Sandbox packaging/signing make Python ML impractical?

**Finding:** Yes, this is the largest architecture risk. Official Apple docs support embedded command-line tools and inherited sandboxing, but the actual project stack includes CPython, PyTorch dylibs, tokenizer native wheels and FFmpeg, plus dynamic user-selected source/model paths. Exact code-signing, runtime library loading and security-scoped access behavior are NOT_OBSERVED.  
**Effect:** recommendation becomes explicitly “pending feasibility spike,” not architecture approval.

## Challenge 5: Are native package conclusions too optimistic?

**Finding:** Individual native ARM64 wheels and framework support are documented, but no exact mutually compatible Gate-0 lock has been resolved on Python 3.11.9.  
**Effect:** exact dependency closure remains NOT_ESTABLISHED; later spike must fail closed on source-build-only dependencies unless separately approved.

## Challenge 6: Are we overclaiming MPS performance/determinism?

**Finding:** Yes if described as drop-in acceleration. PyTorch warns about cross-device reproducibility; Hugging Face says MPS has unsupported operations and optional CPU fallback. No SigLIP MPS execution has occurred here.  
**Effect:** CPU-first. MPS is a distinct candidate runtime profile; no silent fallback; measure before promotion.

## Challenge 7: Does CPU-first risk missing the four-hour budget?

**Finding:** Yes. The 120-minute upper corpus implies up to ~14,400 sampled frame targets before deduplication/coverage failures. No SigLIP CPU throughput has been measured on this Mac.  
**Effect:** CPU is first for correctness/repeatability, not a permanent performance commitment. If it fails the development feasibility/resource budget, MPS may be evaluated before held-out labels under a separately frozen configuration.

## Challenge 8: Are we treating 24 GB unified memory like discrete VRAM?

**Finding:** No. The recommendation explicitly treats macOS, CPU tensors, MPS buffers/caches, decoding and apps as one pool. MPS cannot be budgeted as a separate 24 GB GPU.  
**Effect:** bound concurrency, measure system pressure/swap/compression and device allocations.

## Challenge 9: Do Apple docs prove DNS/proxy/loopback sentinel behavior exactly?

**Finding:** They clearly establish that outgoing network initiation requires `network.client`, including same-machine servers, and that children inherit sandbox capabilities. They do not, in the material reviewed, prove every DNS resolver/proxy edge behavior that Gate-0's four-protocol sentinel currently models.  
**Effect:** DNS/UDP/proxy/loopback denial must be actively demonstrated in the future feasibility spike and recorded as MEASURED evidence.

## Challenge 10: Is there a simpler supported native mechanism than App Sandbox?

**Finding:** No equally proportionate supported mechanism was found that both constrains child network initiation and provides per-app file boundaries. Direct CLI is simpler but weaker; Network Extension is stronger but more complex. Deprecated `sandbox-exec` is rejected.  
**Effect:** recommendation unchanged.

---

# Future implementation-feasibility questions (not executed here)

A later separately authorized spike must answer, using synthetic/non-protected assets first:

1. Can a signed App-Sandboxed runner start the intended native Apple-Silicon Python 3.11.9 runtime using `Process`/exec and import an exact locked PyTorch/Transformers/Tokenizers/SentencePiece/Safetensors/Pillow/NumPy stack without unsupported signing/library-loading exceptions?
2. Can native FFmpeg/ffprobe execute as children under the same inherited sandbox and read only a synthetic/user-selected read-only input while writing only to the declared output root?
3. Can the frozen SigLIP bundle be exposed read-only via user-selected/security-scoped access and remain byte-identical after transfer/placement?
4. Do child attempts to remote TCP, same-machine/loopback TCP, UDP/DNS and proxy/provider-shaped destinations fail under the sandbox with no successful connection/transmission? Record OS errors and independent listener/observation evidence rather than trusting the EgressGuard seam.
5. Can source/model roots be demonstrably non-writable by the child while output remains writable? Do dynamic security-scoped grants/bookmarks propagate to or work correctly with the worker process?
6. Can an exact Python 3.11.9 native ARM64 wheel-only dependency lock be resolved with hashes/licenses and no unapproved source builds?
7. Does CPU SigLIP load locally with `HF_HUB_OFFLINE=1` + `local_files_only=True`, observe the expected 768-dimensional finite non-zero image/text vectors, and replay deterministically under frozen thread/runtime settings?
8. What are CPU model-load time, synthetic embedding throughput, peak RSS, system memory pressure/compression/swap and FFmpeg buffer behavior? No 4-hour-corpus claim may be inferred from smoke throughput alone.
9. If CPU later fails the development resource budget, does an MPS profile execute all required SigLIP operations with CPU fallback disabled, and can two frozen repeats produce the required representation/ranking identity? If not, MPS remains unsuitable for scored Gate 0.
10. What platform-neutral attestation schema preserves old Linux v1 artifact validation while allowing a macOS-native vNext backend without pretending their mechanisms are identical?

These are the prerequisites for architecture approval/implementation planning; they are not blockers to the conclusion that native macOS is feasible in principle.

---

# Migration scope by subsystem

| Subsystem | Estimated migration scope | Reason |
|---|---|---|
| Gate scientific protocol / metrics / labels | Low | No platform dependency identified. |
| Identity/canonical JSON/artifact ownership | Low | Platform-neutral. |
| Inventory/policy/retention | Low | Core semantics unchanged; path/tool adapters may differ. |
| Temporal/PTS sampling | Low | Algorithm unchanged; native FFmpeg adapter must be certified. |
| Metadata arm/ranking/evaluation | Low | Pure Python/deterministic logic. |
| Semantic adapter | Medium | Bind real local SigLIP runtime, CPU/MPS device profile and preprocessing provenance. |
| Decoder/tool adapter | Medium | Native FFmpeg/ffprobe identity/path/build and sandbox child behavior. |
| Launcher/execution boundary | High | Linux bwrap backend must be abstracted; macOS runner added. |
| Preflight/attestation | High | Current data model is bwrap-specific. |
| Config + config schema | High | Sandbox fields and literal Python path are Linux-specific. |
| Run-manifest schema/validator | High | Current `sandbox` record is Linux-specific; versioning required. |
| Verifier | Medium–High | Current deny-network check only recognizes bwrap flags. |
| Tests/fixtures | Medium–High | Preserve Linux fixtures; add platform-neutral/macOS boundary fixtures/certification. |
| Authority docs/spec/plan | High but bounded | Requires a versioned design/spec and user approval; preserve historical Linux records. |
| Product UI/orchestration | None for Gate 0 | Not required by this transition. |

---

# Recommended security/no-egress posture

For this local performing-arts archive, the proportionate posture is:

- no VM/container/system-wide packet filter;
- minimal native App Sandbox execution boundary for scored/protected Gate-0 processing;
- no outgoing/incoming network entitlements;
- read-only source and model scopes; dedicated writable output scope;
- explicitly constructed child environment with proxy/provider credentials absent;
- `HF_HUB_OFFLINE=1`, `local_files_only=True`, controlled cache and no remote-code execution as defense in depth;
- static no-provider/secret scans retained;
- active real child network denial sentinel retained and upgraded from a purely typed seam to observed OS-boundary evidence;
- source before/after identity checks retained;
- no Network Extension unless App Sandbox feasibility fails and the user explicitly chooses stronger containment;
- no claim that App Sandbox or library flags alone prove full security; real boundary behavior must be measured in the future spike.

---

# Source ledger

## Repository authority (frozen main unless noted)

- `docs/project/00_PROJECT_CHARTER.md` — mission/core invariants.
- `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md` — Gate-0 scientific contract/local-offline scope.
- `docs/architecture/CANONICAL_CONTRACTS.md` — identity, policy, local-only and representation contracts.
- `docs/implementation-spec-v1.1.md` — deny-by-default process/child network boundary and zero-byte denied egress.
- `docs/plans/2026-09-12-gate0-implementation.md` — explicitly identifies Python/Linux/bwrap decisions as implementation-boundary choices.
- `scripts/gate0-run.sh`; `src/gate0/launcher_attestation.py`; `src/gate0/stages/preflight.py`; `src/gate0/config.py`; `src/gate0/egress.py`; `src/gate0/contracts/validator.py`; `scripts/verify-gate0.py` — current implementation mechanics.
- `config/gate0/default.json`; `schemas/gate0/config.json`; `schemas/gate0/run_manifest.json`; relevant tests/fixtures — Linux coupling.
- planning/acquisition `fd72fe2...` acquisition receipt/manifest — frozen SigLIP asset identity.

## Official external sources consulted 2026-09-13

- Apple App Sandbox: <https://developer.apple.com/documentation/security/app-sandbox>
- Apple configuring App Sandbox: <https://developer.apple.com/documentation/xcode/configuring-the-macos-app-sandbox>
- Apple `com.apple.security.network.client`: <https://developer.apple.com/documentation/bundleresources/entitlements/com.apple.security.network.client>
- Apple `Process` / sandbox child inheritance: <https://developer.apple.com/documentation/foundation/process>
- Apple diagnosing sandbox violations: <https://developer.apple.com/documentation/security/discovering-and-diagnosing-app-sandbox-violations>
- Apple accessing files from App Sandbox: <https://developer.apple.com/documentation/security/accessing-files-from-the-macos-app-sandbox>
- Apple security-scoped bookmarks/read-only option: <https://developer.apple.com/documentation/corefoundation/bookmark-data-creation-options>
- Python 3.11.9 release: <https://www.python.org/downloads/release/python-3119/>
- Python using macOS: <https://docs.python.org/3/using/mac.html>
- PyTorch local install: <https://pytorch.org/get-started/locally/>
- PyTorch MPS backend: <https://docs.pytorch.org/docs/stable/notes/mps.html>
- PyTorch reproducibility: <https://docs.pytorch.org/docs/stable/notes/randomness.html>
- Hugging Face Transformers installation/offline mode: <https://huggingface.co/docs/transformers/main/installation>
- Hugging Face Apple Silicon/MPS: <https://huggingface.co/docs/transformers/perf_train_special>
- Hugging Face SigLIP docs/model: <https://huggingface.co/docs/transformers/model_doc/siglip> and frozen acquired repository `google/siglip-base-patch16-224`.
- PyPI project metadata for `tokenizers`, `sentencepiece`, `safetensors`, `Pillow`, `numpy` — native macOS ARM64 wheel evidence.
- FFmpeg platform-specific information/download: <https://ffmpeg.org/platform.html> and <https://ffmpeg.org/download.html>.

No Reddit/community source was needed to reach the recommendation. No community anecdote was used as normative support.

---

# Remaining evidence states

### VERIFIED repository facts

- Linux/bwrap is encoded extensively in current launcher/attestation/schema/tests.
- The implementation plan calls these implementation choices.
- Gate/charter contracts do not require Linux.
- v1.1 requires deny-by-default process/child networking with denied transmission at zero bytes.
- EgressGuard is a deterministic event seam, not network enforcement.
- SigLIP is durably acquired at the frozen revision/digest on the planning history.

### MATCHED

- SigLIP primary weights identity/digest and 812,672,320-byte artifact from acquisition evidence.
- preservation manifest/tag identities.

### OFFICIAL-DOC-SUPPORTED

- native Apple-Silicon Python/PyTorch and current native wheel ecosystem;
- MPS/unified-memory support and caveats;
- HF offline/local loading controls;
- App Sandbox network/file entitlements and child inheritance.

### NOT_OBSERVED / NOT_ESTABLISHED

- exact project dependency lock on macOS ARM64;
- real Python/PyTorch/Transformers import/load under App Sandbox;
- FFmpeg/ffprobe runtime under App Sandbox;
- App Sandbox child DNS/proxy/loopback sentinel outcomes;
- security-scoped source/model/output access working end-to-end with child processes;
- CPU or MPS SigLIP throughput/RSS/repeatability on this Mac;
- MPS SigLIP operator closure with fallback disabled;
- real protected-media behavior;
- Gate-0 retrieval result on macOS.

---

## Final synthesis

Native macOS is the appropriate current product direction and is feasible in principle. The project should not pay a VM or second-host tax to preserve bwrap. It also should not throw away the useful security property bwrap was chosen to provide.

The clean transition is therefore **mechanism substitution with invariant preservation**:

`Linux bwrap-specific execution contract`
→ `platform-neutral execution-boundary contract`
→ primary `macos_app_sandbox_v1` backend
→ dormant preserved `linux_bwrap_v1` backend

with the scientific Gate-0 core unchanged.

Architecture approval should wait for the bounded native feasibility spike listed above. No implementation plan is warranted before those questions are measured.