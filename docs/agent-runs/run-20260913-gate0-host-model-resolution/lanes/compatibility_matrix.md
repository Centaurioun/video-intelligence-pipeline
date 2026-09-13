# Gate-0 host/model compatibility and dependency review

## Lane envelope and preflight tuple

- Run/lane: `run-20260913-gate0-host-model-resolution/compatibility_matrix`
- Base SHA: `ab0a1118ca0437bd09ff012f218e61e236f77d14`
- Requested branch/worktree: `planning/superpowers-orchestration-v2` / isolated lane
- Effective model/reasoning: `gpt-5.6-luna` / `medium` (VERIFIED by repository lane policy)
- Write mode: `REVIEW_ONLY`; this memo is the only writable artifact
- Scope: compatibility/dependency review only; no external research, provisioning,
  installation, downloads, protected-media access, inference, provider/cloud call,
  or scored execution
- Governing observed verdict: `GATE0_REAL_PREFLIGHT_BLOCKED_HOST_AND_MODEL`
- Gate maturity: `M3_SYNTHETIC_READY`; Issue #17 remains inactive

The repository evidence was read from `docs/INDEX.md`, the current Gate-0
contracts/specification/erratum, the implementation plan, `config/gate0/default.json`,
`requirements/gate0.lock`, and the corrected prerequisite audit. Runtime values
not directly observed remain `NOT_OBSERVED`; this memo does not promote any
synthetic evidence to host/model evidence.

## Frozen host acceptance contract

The minimum host is an eligible Linux userspace/kernel environment able to
execute the literal process boundary. The contract is not satisfied by the
current macOS/Darwin arm64 host, Homebrew paths, Metal, an unsandboxed Python
process, or an unverified container/VM hypothesis.

Required identity and launch facts:

1. `/usr/bin/bwrap` must exist and be executable. Its version bytes and SHA-256
   digest must be observed and bound to the validated sandbox configuration.
2. `/usr/bin/python3.11` must exist and report exactly Python `3.11.9`; its
   executable digest and runtime identity must be recorded. The lock identity is
   `requirements/gate0.lock` (currently only `pytest==8.3.3`; completeness for
   a semantic runtime is not established).
3. FFmpeg/ffprobe must be available through the configured `ffmpeg_path` and
   `ffprobe_path` fields (the checked-in config uses the names `ffmpeg` and
   `ffprobe`, unlike the literal Python path). Their actual version/tool
   identity and decoder behavior remain unobserved. They must support the
   source-native selected-stream/PTS probing and sampling contract; no FPS-only
   frame derivation is permitted.
4. The supported launcher must use the exact argv policy: `/usr/bin/bwrap
   --die-with-parent --unshare-net --clearenv --ro-bind REPO_ROOT REPO_ROOT
   --ro-bind INPUT_ROOT INPUT_ROOT --bind OUTPUT_ROOT OUTPUT_ROOT --dev /dev
   --proc /proc --ro-bind /usr /usr --ro-bind /lib /lib --ro-bind /lib64 /lib64
   --ro-bind /etc/ld.so.cache /etc/ld.so.cache --chdir REPO_ROOT --setenv
   PATH /usr/bin:/bin --setenv PYTHONNOUSERSITE 1 -- /usr/bin/python3.11 ...`.
   The concrete run arguments are the frozen CLI stage/run/config/input/output
   bindings. REPO_ROOT and INPUT_ROOT are read-only; only OUTPUT_ROOT is
   writable. No home directory, socket, proxy, DNS configuration, or inherited
   environment is mounted.
5. `--clearenv` and network namespace denial (`--unshare-net`) are mandatory,
   not merely configuration labels. A child-network sentinel must demonstrate
   inherited denial for DNS and HTTP-proxy attempts, with an `EGRESS_BLOCKED`
   ledger event, no payload retention, and transmitted bytes equal to zero.
6. The attestation must bind bwrap path/version/digest, interpreter
   path/version/digest, read-only and writable mount lists, argv digest,
   mount-policy digest, `clearenv=true`, `net_unshared=true`, and the child
   sentinel. Missing or mismatched attestation is a fail-closed exit-20
   prerequisite failure; there is no unsandboxed fallback.
7. The filesystem must permit the required layout: repository mounted read-only,
   owner-authorized input root mounted read-only, output root mounted writable,
   and the runtime paths/libraries above available read-only. Exact run layout
   requires `run_dir == output_root/run_id`; no home/cache/network escape is
   allowed. Artifact publication remains the exact 13-file contract.
8. The OS architecture is not prescribed by the frozen contract. An architecture
   is acceptable only if it can provide the literal paths, Python ABI/runtime,
   bwrap semantics, FFmpeg/ffprobe behavior, chosen model/runtime wheels or
   binaries, and deterministic float64 output contract. CPU versus accelerator
   is not fixed as a host requirement; model/runtime compatibility and measured
   resource behavior decide feasibility.
9. No contractual minimum RAM, disk capacity, CPU model, accelerator, or FPS
   throughput is currently specified. These remain `NOT_OBSERVED` and must be
   measured with the selected model/runtime and the declared development smoke.
   Storage must nevertheless accommodate the immutable local inputs, exact
   13 artifacts, runtime/model weights, caches under the declared cache policy,
   and replay evidence without violating retention/policy. This is a capacity
   observation, not an invented numeric minimum.

## Semantic-model acceptance envelope

One semantic arm must be a text-to-image embedding model executable entirely
offline and locally. The exact model is not nominated here. The acceptance
record must freeze, before held-out labels are accessed:

- requested and resolved model identity, immutable revision, license text/source
  and compatibility evidence, immutable weights digest, processor/preprocessor
  identity and digest, and runtime/framework identity;
- text-to-image joint embedding capability with an image encoder and text/query
  encoder compatible with the existing injectable embedding seam;
- representation `space_id` and dimension; output conversion to the frozen
  `float64` row-major identity representation; finite values only;
- image preprocessing (resize/crop/color/channel/order/normalization and any
  model-specific instruction/pooling behavior) and query encoding, all frozen
  in the space/config digest;
- frame-vector L2 normalization, mean aggregation over valid target slots in a
  four-second half-open window, then window-vector L2 normalization; exact local
  cosine ranking and deterministic tie rule;
- completely offline execution: no model/provider/cloud fallback, no runtime
  fetch, no network-dependent tokenizer/config lookup, and no hidden cache
  mutation. All weights/tokenizer/processor/runtime assets must be local and
  digestable;
- exact framework/runtime and platform compatibility with Python 3.11.9 and
  the host architecture. CPU-only execution is protocol-valid if it passes the
  same finite-vector/interface/determinism requirements; accelerator use is
  not itself a protocol change, but any runtime/device/precision behavior that
  changes the representation space or identity must create a distinct frozen
  configuration/space identity;
- media-free smoke criteria: construct a synthetic text/image input without
  protected media, load all local assets offline, emit finite vectors of the
  declared dimension, apply the declared preprocessing/normalization, exercise
  the embedding seam and deterministic repeat, record bounded resource/time
  observations, and pass the host child-network sentinel. This is feasibility
  evidence only, not retrieval quality evidence;
- the model/config/processor/runtime/precision/window/space digests must be
  frozen before held-out labels or gold events are made available to ranking.
  Any change creates a new run/version and cannot be selected using held-out
  quality.

Current evidence is insufficient to nominate a concrete model or establish a
complete local runtime, license, weights/processor provenance, or smoke result.
Therefore the correct status is exactly:

`MODEL_SELECTION_REQUIRES_AUTHORIZED_EXTERNAL_RESEARCH`

This is a planning conclusion, not a model recommendation.

## Host/model compatibility matrix

| Concern | Hard Gate-0 protocol requirement | Implementation requirement | Model-dependent requirement | Empirical/performance question | Governance/authorization |
|---|---|---|---|---|---|
| OS/process boundary | Linux semantics; literal `/usr/bin/bwrap`; `--clearenv`, `--unshare-net`, child denial | Launcher argv/mount/attestation validators and exit-20 fail-closed path | Runtime/model assets must run within boundary | Actual namespace/DNS/proxy behavior, syscall/library compatibility | Host observation must be separately authorized; no cloud boundary |
| Interpreter/lock | `/usr/bin/python3.11`, exactly 3.11.9; lock digest bound | Config/schema and run-manifest runtime identity | Framework/tokenizer wheels must support 3.11.9 and architecture | Import/load time, memory, thread behavior | Installation/bootstrap requires separate authorization |
| Decoder tools | Configured ffmpeg/ffprobe and source-native PTS/time base | Injectable decoder/probe seam; no FPS-only mapping | None directly, but model receives decoded images | Codec/container/VFR behavior and decode throughput | Real/protected-media probing requires later processing authorization |
| Filesystem/mounts | Read-only repo/input; writable output; required `/usr`, libs, `/proc`, `/dev` | Exact launcher and run-dir invariant; atomic 13 artifacts | Model assets/cache must be local and available read-only or explicitly governed | Disk/RAM/cache pressure and replay footprint | Input root and retention/policy decisions are not yet authorized |
| Network | Process and children denied; transmitted bytes 0 | Egress seam, sentinel, redacted ledger | Runtime must not fetch assets/metadata | Sentinel behavior under actual host/runtime | No provider/cloud calls; network authorization remains absent |
| Representation | One frozen compatible text-to-image space; float64 row-major, normalization and cosine rules | Embedding seam, representation/space descriptors, vector failure statuses | Architecture, dimension, processor, pooling, preprocessing, dtype/device | Determinism, finite outputs, resource/time envelope | Model acquisition/license evidence must be retained |
| Determinism | Frozen config/model/runtime/window/space before held-out labels | Digests, total ordering, repeatability checks | Runtime/device precision may affect identity | Repeat output equality and resource variation | Any changed identity is a new authorized run |
| CPU/accelerator | No accelerator mandate in contract | Runtime records identity and precision | Model may require or optionally exploit accelerator | CPU feasibility and any accelerator drift are measured | No GPU rental/provisioning under this task |
| Capacity | No numeric RAM/storage/throughput contract | Ledger records resources and failures | Weight size and activation footprint | Measure on intended host/model before corpus scoring | Do not invent capacity or provision prematurely |

Decisions possible before a concrete model: literal launcher/OS contract,
filesystem and policy shape, no-network requirements, Python/lock target,
artifact and attestation identity, and the fact that host selection must be
compatible with a future local text/image runtime. Decisions impossible before
model selection: actual RAM/storage/CPU/accelerator sizing, framework/runtime
packages, weight footprint, processor behavior, dimension/space identity,
CPU-vs-accelerator feasibility, and smoke performance.

## Environment classes and dependency order

An already-existing physical/local Linux host is the lowest-governance-risk
candidate if it already has (or can be separately authorized to install) the
literal bwrap/Python/FFmpeg stack, supports the eventual model/runtime
architecture, and can isolate owner-authorized local inputs. An already-existing
local Linux VM can satisfy the frozen contract in principle: the guest must
itself expose literal `/usr/bin/bwrap` and `/usr/bin/python3.11`, execute the
exact launcher, provide the required mounts/libraries/tools, deny child network,
and keep input read-only/output scoped. VM performance, accelerator access,
filesystem isolation, and source-media handling remain empirical and cannot be
assumed. A newly provisioned VM or separately acquired machine is technically
possible only after a later authorization and a model/runtime compatibility
check; neither is authorized here. Cloud/provider execution is outside Gate 0.

The correct critical path is a narrower coupled sequence (option D, with C as
the governing decision rule):

1. Extract the frozen host and semantic acceptance envelopes (this memo).
2. Under a separate **public-web/model-license research-only** authorization,
   compare candidate local text-to-image models against Python/architecture,
   offline-runtime, processor, dimension, license, and weight/runtime envelope.
   Do not provision a host while this is unresolved.
3. Select a candidate plus compatible host class as a coupled pair. Prefer an
   eligible already-existing Linux host if one is available; otherwise request
   a distinct provisioning authorization naming the chosen model/runtime
   envelope and required measurements. This is not authorization to provision
   in the present task.
4. If no complete local assets exist, obtain a separate **model-acquisition
   only** authorization. Keep acquisition distinct from runtime/package
   installation and from smoke execution.
5. Under a separate **runtime/package-installation** authorization, establish
   the locked environment, then under a separate **media-free smoke-execution**
   authorization run only the synthetic model/host smoke and attestations.
6. Only after host/model smoke passes should later corpus, policy, labels, and
   held-out query decisions be collected for any activation request.

The four authorizations must remain distinct: (1) public-web/license research;
(2) model download/acquisition; (3) runtime/package installation; (4)
media-free smoke execution. None is granted by this planning task.

## Decision packet / handoff

Decision: do not choose A (host first) or provision now. The minimum next useful
authorization is **research-only**, narrowly limited to public model/license
and compatibility comparison. It should answer: which offline text-to-image
models have a compatible local image/text interface; exact revision/weights and
processor provenance; license terms; dimensions/dtype/pooling/preprocessing;
Python 3.11.9/framework/platform support; CPU and optional accelerator paths;
offline asset completeness; and package/runtime footprint. It must not download,
install, access media, call providers, or execute inference.

If the user already has an identified complete local model and evidence bundle,
the smallest alternative authorization is a bounded evidence inspection rather
than research; current repository evidence does not establish that fact.

No genuine contract ambiguity was found. Remaining unknowns are deliberately
external prerequisites/observations: candidate model and license, complete
runtime, eligible host availability, actual sandbox/network attestation, and
measured capacity. Corpus root, labelers, adjudicator, and held-out queries are
deferred because they do not materially resolve this host/model critical path.

## Closure

- No host/VM/container was provisioned.
- No package or model was installed/downloaded; no model was loaded or run.
- No protected media, provider, cloud, or external network was accessed.
- No scored experiment was executed; Issue #17 remained inactive.
- No canonical contract or historical audit was modified by this lane.

