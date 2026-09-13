# Gate-0 host/model resolution — critical-path lane memo

## Preflight tuple and scope

| Field | Value |
|---|---|
| Run/lane | `run-20260913-gate0-host-model-resolution` / `critical_path` |
| Base SHA | `ab0a1118ca0437bd09ff012f218e61e236f77d14` |
| Worktree | `/tmp/run-20260913-gate0-host-model-resolution-critical_path` |
| Mode | `REVIEW_ONLY`; memo-only write set |
| Effective model | `VERIFIED gpt-5.6-luna` / `medium` |
| Authority boundary | Planning-only prerequisite resolution; no external research, provisioning, installation, download, protected-media access, provider/cloud call, inference, or scored run |

No runtime command, model lookup, package installation, network request,
protected-media read, or inference was performed by this lane. All runtime
observations below remain `NOT_OBSERVED` unless explicitly attributed to the
corrected preflight audit.

## Evidence and current governance state

The corrected audit is the current planning/audit authority:
`docs/audits/2026-09-13-gate0-real-diagnostic-prerequisite-preflight-corrected.md`.
It records the measured planning host as macOS/Darwin arm64 and the absence of
literal `/usr/bin/bwrap`, `/usr/bin/python3.11`, `/usr/bin/ffmpeg`, and
`/usr/bin/ffprobe`; it also records that no Linux environment was created or
probed. Its expected corrected-audit blob is `df2a1a4a1026695fea7ec95002025e8969f7e8bb`
for the user-specified current audit state. The audit's former implementation
blocker is `REMOVED_AS_AUTHORITY_ERROR`: current canonical `main` is the
technical implementation authority, while real host/model behavior is still
unobserved.

Canonical `main` at `4736b2e7ef3fa4646acc4ccfe3f767a0cc823359` contains the
Gate-0 launcher, CLI, stages, schemas, fixtures, verifier, and implementation
receipt. This establishes a synthetic implementation surface only; it does not
establish a usable host or model. Gate-0 therefore remains
`M3_SYNTHETIC_READY`, and Issue #17 remains prepared/inactive.

The current lock is intentionally non-proving (`requirements/gate0.lock`
contains only `pytest==8.3.3`). `docs/implementation-spec-v1.1.md:267-278`
requires missing feasibility to project to `BLOCKED_PREREQUISITE` /
`NOT_RUN` / exit 20 and says the verifier must not pretend to validate runtime
behavior. The frozen experiment contract requires one offline local semantic
arm, but does not nominate a winner (`docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md:72-88`).

## Exact host acceptance contract

The host is accepted only if all of these are observed and attested on the
actual execution environment:

* Linux semantics capable of executing the literal `/usr/bin/bwrap` process
  boundary. The launcher shell fails closed unless `/usr/bin/bwrap` and
  `/usr/bin/python3.11` are executable (`scripts/gate0-run.sh:11-15` on
  canonical `main`). macOS, Homebrew paths, Metal, Docker hypotheses, or an
  alternate Python path are not equivalent.
* `/usr/bin/python3.11`, reporting the frozen exact version `3.11.9`; the
  dependency lock must be present, LF-terminated, and digest-bound. The
  configured FFmpeg and ffprobe values are `ffmpeg` and `ffprobe` (PATH-resolved
  inside the sandbox), while the Python interpreter path is literal.
* Exact launcher argv: `bwrap --die-with-parent --unshare-net --clearenv`,
  read-only repository and input mounts, writable output mount, `/dev` and
  `/proc`, read-only `/usr`, `/lib`, `/lib64`, and `/etc/ld.so.cache`, fixed
  `PATH=/usr/bin:/bin`, `PYTHONNOUSERSITE=1`, controlled `PYTHONPATH`, the
  child-network sentinel, and `/usr/bin/python3.11 -m gate0.cli ...` as the
  child (`src/gate0/launcher_attestation.py:12-35,102-151` on canonical
  `main`). Any argv or mount-policy mismatch is `SANDBOX_ATTESTATION` and
  exit 20.
* `--clearenv` and network namespace denial are protocol invariants, not
  suggestions. The child-network sentinel must attempt DNS, HTTP proxy,
  provider, and loopback destinations and record denied/zero-transmitted-byte
  events; actual denial remains `NOT_OBSERVED` until a permitted host smoke.
* Required filesystem layout is a repository root mounted read-only, an
  owner-authorized input root mounted read-only, and an output/run root mounted
  read-write. `/usr`, `/lib`, `/lib64`, and loader cache are read-only runtime
  support mounts. No additional writable source/media mount is implied.
* The repository/environment binding must expose the checked-out canonical
  source tree, `config/gate0/default.json`, `requirements/gate0.lock`, and
  `/usr/bin/python3.11`; `INPUT_ROOT`, `OUTPUT_ROOT`, and `RUN_ID` are required
  launcher inputs. Config, lock, tool, interpreter, bwrap, argv, and mount
  policy digests must be retained in the run attestation/manifest.
* Architecture must be compatible with the Linux userspace and executable
  binaries. The contract does not mandate x86_64, ARM64, a GPU, a particular
  distro, a kernel release, a CPU model, RAM quantity, or storage quantity.
  Those are admissibility/operability measurements, not invented minimums.
* The experiment contract's provisional resource gates are empirical: indexing
  at most four hours, warm query p95 at most five seconds, and peak RSS at most
  80% of installed RAM, with hardware/OS/accelerator/RAM/storage growth
  recorded. They are not host-provisioning specifications.

Must remain `NOT_OBSERVED` until an authorized host smoke: actual kernel and
userspace behavior, bwrap namespace denial, sentinel outcomes, executable
versions/digests, FFmpeg/ffprobe decoder behavior, filesystem isolation,
resource use, thermal behavior, and model workload performance.

## Exact semantic-model acceptance envelope

The semantic arm must satisfy every row below before held-out labels are
accessed. The implementation seam accepts local pixel bytes and returns a
finite vector; it normalizes each frame vector, averages target-slot vectors,
then normalizes the pooled vector (`src/gate0/adapters/embedding.py` and
`src/gate0/arms/semantic.py` on canonical `main`). The acceptance envelope is:

* genuine text-to-image embedding capability with both image/pixel and text
  query encoders exposed through one local adapter; no video-native or cloud
  fallback is implied;
* completely offline/local execution, with no provider/network path and no
  fallback if the arm fails;
* license compatibility documented by retained local evidence, including the
  model, weights, processor, and runtime components actually used;
* immutable model identity/revision, immutable weights SHA-256, and processor /
  preprocessor identity plus digest;
* fixed representation dimension, `float64` row-major output at the Gate-0
  seam, finite nonzero vectors, L2 frame normalization, mean target-slot
  pooling, L2 pooled normalization, exact local cosine, and the declared
  `float64_le_row_major` vector digest/encoding;
* frozen image preprocessing (resize/crop/color/channel/order/normalization),
  text query encoding/tokenization/instructions, pooling, and all precision or
  quantization behavior, each represented in the preprocessing/config digest;
* deterministic configuration: BLAS thread count 1, cleared caches between
  replays, frozen model/weights/processor/runtime precision, preprocessing,
  window profile, space ID, tie rule, and config/lock digests before test labels;
* framework/runtime and platform compatibility proven on the accepted Linux
  host, with no package or weight acquisition assumed by this audit;
* CPU-only execution is protocol-valid in principle. An accelerator is not
  required by the frozen contract; if used, its identity/driver/runtime and
  resulting precision/configuration become part of the frozen runtime identity
  and must not silently change across replays;
* media-free smoke criteria: load the exact local revision and processor,
  encode a synthetic in-memory image and a fixed text query, return finite
  nonzero vectors of one stable dimension, pass normalization/cosine and
  digest checks, make no network calls, and emit complete model/runtime /
  provenance evidence. No protected media or held-out labels are needed;
* before held-out access, freeze the model/config/runtime/processor/weights
  evidence and all relevant digests. A smoke pass is feasibility evidence, not
  retrieval quality evidence.

The checked-in config deliberately has `model_identity=NOT_OBSERVED`, null
weights digest, zero processor digest, `space_id=NOT_OBSERVED`, and dimension
zero (`config/gate0/default.json:6` on canonical `main`). No complete compatible
local model/runtime is established by repository evidence. Therefore the exact
required statement is:

`MODEL_SELECTION_REQUIRES_AUTHORIZED_EXTERNAL_RESEARCH`

This lane does not nominate a concrete model.

## Host/model compatibility matrix

| Concern | Hard protocol requirement | Model/implementation dependence | Empirical / governance status |
|---|---|---|---|
| OS/process boundary | Linux + literal `/usr/bin/bwrap` | bwrap/kernel/userspace compatibility | Must be observed; no distro invented |
| Interpreter | `/usr/bin/python3.11`, exact `3.11.9` | framework packages in frozen lock/runtime | Host prerequisite; lock completeness unresolved |
| Decoder | `ffmpeg`/`ffprobe` available in sandbox PATH | actual codec/PTS behavior | `NOT_OBSERVED`; no protected media |
| Mounts/env/network | exact argv, ro inputs/repo, rw output, `--clearenv`, `--unshare-net`, sentinel | launcher implementation already fixed | Static shape exists; boundary behavior unobserved |
| Model capability | local text-to-image image+text embeddings | concrete architecture/processor/runtime | No candidate established; research/acquisition boundary needed |
| Representation | fixed dimension; finite vectors; float64/L2/mean/L2/cosine | model native dtype converted at seam; preprocessing/tokenizer | Must be frozen and smoke-tested |
| Reproducibility | config/lock/tool/model/processor/weights digests | accelerator/BLAS/framework may affect output | Must be measured across replay |
| CPU/GPU | CPU is valid in principle; no accelerator mandate | performance and numerical identity | Performance remains empirical |
| Resources | no contractual RAM/storage minimum | 4h index, p95 5s, RSS <=80% RAM | Measure only after coupled selection |
| Licensing/provenance | retained compatible license and immutable provenance | model/runtime/weights terms | Requires evidence; not inferred |
| Authorization | no cloud/provider/egress; separate research/acquire/install/smoke boundaries | host/model choice controls later scope | User authorization required at each expansion |

Decisions that can be made now: the literal host contract, local-only policy,
the adapter/output invariants, smoke evidence schema, and four distinct future
authorization boundaries. Decisions that cannot be made without a concrete
candidate: model identity, license acceptance, processor/preprocessing details,
dimension, runtime package set, weights digest, architecture fit, and resource
budget. Consequently host-only provisioning before model comparison is not
technically justified.

## Critical-path decision and authorization boundaries

The correct choice is **D: a coupled host+model sequence**, not A or B in
isolation:

1. First, without provisioning or protected-media access, inventory any
   already-existing eligible Linux host and any already-local complete model
   evidence. Reject anything that cannot satisfy the literal path/argv/mount
   contract.
2. If local model evidence is absent, obtain a separate **public-web/model-
   license research-only** authorization. That task may answer candidate
   capability, license, revision/weights/processor provenance, runtime support,
   and CPU/platform compatibility; it must not download weights or install
   packages.
3. Select a host and model/runtime envelope together, with the selected model
   constraining framework, architecture, memory/storage, and CPU/accelerator
   requirements. No host or model is provisioned/selected as production-ready
   by this memo.
4. Obtain a separate **model-acquisition-only** authorization for the exact
   named revision and license evidence, then a separate **runtime/package-
   installation** authorization. Neither authorizes protected media or scoring.
5. Obtain a separate **media-free smoke-execution** authorization to validate
   bwrap, sentinel, model load, synthetic image/text vectors, digests, and
   deterministic replay. Only after that should corpus discovery/processing
   and Issue #17 activation be considered under their own authorizations.

The smallest next authorization that materially advances the project is
**research-only** (public web/model-license comparison) unless the owner can
provide a complete already-local model/runtime evidence packet. It does not
authorize provisioning, acquisition, installation, media, or inference. If
the owner supplies local evidence instead, the next authorization remains a
narrow coupled host/model feasibility review, not host provisioning by default.

## Genuine ambiguities / unresolved state

* No concrete model can be nominated from current local repository evidence;
  external research is explicitly prohibited in this lane.
* The contract does not set a distro, kernel, architecture, RAM, storage,
  accelerator, or package set beyond literal paths and frozen Python version;
  these must be resolved by candidate-specific compatibility evidence and
  measurement, not guessed.
* FFmpeg/ffprobe are configured as PATH names while Python/bwrap are literal;
  the accepted Linux image must demonstrate the configured PATH resolves the
  required binaries inside the exact sandbox.
* Actual bwrap behavior, sentinel denial, decoder behavior, model resource use,
  and replay identity are all `NOT_OBSERVED`.
* Corpus root, labels, adjudicator, and held-out queries are intentionally
  deferred; they do not materially advance host/model resolution and remain
  separate user decisions before activation.

## Verdict and handoff

`CRITICAL_PATH_COUPLED_HOST_MODEL__RESEARCH_ONLY_NEXT`

Compact handoff: `status=COMPLETE`; `lane=critical_path`;
`base=ab0a1118ca0437bd09ff012f218e61e236f77d14`;
`memo=docs/agent-runs/run-20260913-gate0-host-model-resolution/lanes/critical_path.md`;
`changed_paths=1 memo`; `verdict=CRITICAL_PATH_COUPLED_HOST_MODEL__RESEARCH_ONLY_NEXT`;
`blockers=concrete model/runtime absent; host boundary absent/unobserved`.

