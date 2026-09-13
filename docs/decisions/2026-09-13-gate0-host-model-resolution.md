# Gate-0 host/model prerequisite decision record

**Date:** 2026-09-13  
**Branch:** `planning/superpowers-orchestration-v2`  
**Scope:** planning-only prerequisite resolution; not Issue #17 activation  
**Authority:** canonical `main@4736b2e7ef3fa4646acc4ccfe3f767a0cc823359`,
current contracts/specification/implementation, and corrected audit blob
`df2a1a4a1026695fea7ec95002025e8969f7e8bb`.

## Decision-packet verdict

`GATE0_REAL_PREFLIGHT_BLOCKED_HOST_AND_MODEL`

The former implementation blocker is `REMOVED_AS_AUTHORITY_ERROR`. The
canonical main implementation is present and the synthetic surface remains
`M3_SYNTHETIC_READY`; real host behavior and a usable semantic model/runtime
remain unresolved. The technically valid choice is a coupled host+model path
(option D), with a research-only authorization as the smallest next useful
action. No host should be provisioned before the model/runtime envelope is
understood. Issue #17 remains inactive.

## Exact host acceptance contract

The accepted execution environment must provide all of the following on the
same Linux userspace/kernel environment used for the smoke/run:

1. Linux semantics capable of executing literal executable `/usr/bin/bwrap`.
   The launcher fails closed if this path is absent or not executable. Its
   observed version and SHA-256 digest are attested.
2. Literal executable `/usr/bin/python3.11` reporting exactly Python `3.11.9`.
   Its executable digest, runtime identity, config digest, and dependency-lock
   digest are recorded. `requirements/gate0.lock` must be present, LF
   terminated, and bound; its current `pytest==8.3.3` content is not a
   complete semantic runtime.
3. FFmpeg and ffprobe resolved through the configured `ffmpeg_path` and
   `ffprobe_path` values (`ffmpeg` and `ffprobe` in the checked-in config),
   inside the sandbox `PATH=/usr/bin:/bin`. Their versions/digests and actual
   source-native stream/PTS behavior remain to be observed. The config fields
   are path-configurable, unlike the literal bwrap/Python paths; the measured
   host must demonstrate resolution inside the exact boundary.
4. The exact launcher policy: `--die-with-parent --unshare-net --clearenv`;
   read-only `REPO_ROOT` and owner-authorized `INPUT_ROOT`; writable
   `OUTPUT_ROOT`; `/dev` and `/proc`; read-only `/usr`, `/lib`, `/lib64`, and
   `/etc/ld.so.cache`; `--chdir REPO_ROOT`; fixed `PATH`, `PYTHONNOUSERSITE=1`,
   controlled `PYTHONPATH`, child-network sentinel, and child
   `/usr/bin/python3.11 -m gate0.cli ...`. The exact argv and mount-policy
   digests must equal config-bound values; mismatch is fail-closed exit 20.
5. `--clearenv` and network namespace denial are actual process properties,
   not labels. The child sentinel must exercise DNS, HTTP proxy, provider, and
   loopback destinations and record denied/zero-transmitted-byte events. No
   unsandboxed fallback is valid.
6. Filesystem layout must keep repository and input read-only, output/run
   writable only at the declared output root (`run_dir=output_root/run_id`),
   and runtime support mounts read-only. No home directory, socket, proxy,
   inherited environment, or extra writable source/media mount is implied.
7. Repository/environment bindings must expose the checked-out source,
   `config/gate0/default.json`, the lock, and the literal interpreter. Config,
   lock, tool, interpreter, bwrap, argv, and mount-policy digests are retained
   in attestation/run provenance.
8. No distro, kernel release, CPU model, architecture, accelerator, RAM
   minimum, storage minimum, or package version beyond the frozen requirements
   is contractual. Architecture is admissible only if it supports the literal
   paths, Python ABI, bwrap semantics, decoder, and eventual model/runtime.
   Provisional empirical gates are indexing <=4 hours, warm query p95 <=5 s,
   and peak RSS <=80% of installed RAM; these are measurements, not sizing
   promises.

The following stay `NOT_OBSERVED` until an authorized host/model smoke:
actual kernel/userspace behavior, namespace denial, sentinel outcomes,
executable/tool digests, decoder behavior, filesystem isolation, resource and
thermal behavior, and model workload performance.

### Environment classes

An already-existing physical/local Linux host is admissible in principle if it
already satisfies the literal contract and can be separately authorized for
any missing runtime assets. An already-existing local Linux VM is also
protocol-compatible in principle, but only if the guest itself exposes the
literal paths, exact argv/mount policy, clearenv, denied network namespace,
sentinel, decoder resolution, and eventual model/runtime. VM performance,
accelerator access, isolation, and source-media handling remain empirical.
A newly provisioned VM or separately acquired physical machine is technically
possible only after a later, model-informed authorization. Cloud/provider
execution is outside Gate 0.

## Exact semantic-model acceptance envelope

The candidate must be a single completely local/offline text-to-image
embedding model with compatible image and unchanged-text query encoders. It
must satisfy all of these before held-out labels are accessible:

- immutable model identity/revision; local weights and SHA-256 weights digest;
  retained license evidence covering model, weights, processor, and runtime;
- immutable processor/preprocessor/tokenizer identity and digest, plus a
  separate preprocessing digest for the full image/query recipe;
- positive observed shared representation dimension; `space_id` binding model,
  processor, preprocessing, pooling, dtype, normalization, metric, runtime,
  and config;
- frozen float64 output at the Gate-0 seam (`float64_le_row_major`), finite
  nonzero vectors, L2 frame normalization, mean target-slot pooling per
  four-second half-open window, L2 window normalization, exact local cosine,
  and deterministic tie ordering;
- fully specified image preprocessing (resize/crop/pad, channels, range,
  interpolation, resolution, order) and unchanged query encoding (tokenizer,
  template/instruction, truncation, Unicode, batching), with no labels,
  transcript, generated title, or metadata-floor leakage;
- complete frozen framework/native runtime and lock compatible with Python
  3.11.9 and host architecture; no network, registry, telemetry, remote cache,
  implicit download, or cloud/provider fallback;
- deterministic model/processor/runtime/precision/thread/cache settings;
  `blas_thread_count=1` and cleared replay caches; any accelerator/device or
  precision change becomes a distinct frozen identity/configuration and may
  not silently change the float64 representation contract;
- interface evidence in the existing invocation/representation seam: requested
  and resolved model, processor/runtime digests, representation fields,
  vector digest/encoding/length, attempt, status, and failure rows.

Media-free smoke, under separate authorization, must load exact local assets,
run a synthetic in-memory image and fixed text query, pass the literal Linux
sandbox and child sentinel, produce equal finite vectors of one declared
dimension with declared preprocessing/normalization/cosine, emit complete
provenance/digests, and repeat deterministically. It proves feasibility only;
it does not prove retrieval quality, real decoding, capacity for protected
media, or Gate-0 thresholds.

Current repository evidence leaves identity, license, weights, processor,
dimension, runtime completeness, and smoke unobserved. Therefore:

`MODEL_SELECTION_REQUIRES_AUTHORIZED_EXTERNAL_RESEARCH`

No concrete model is named or recommended here.

## Host/model compatibility matrix

| Area | Hard protocol | Implementation | Model-dependent | Empirical | Governance |
|---|---|---|---|---|---|
| Process/OS | Linux, literal bwrap, clearenv, net denial, sentinel | exact launcher/attestation, exit 20 | runtime must run inside boundary | namespace and syscall behavior | host observation separately authorized |
| Python/lock | `/usr/bin/python3.11`, exactly 3.11.9 | config/schema/runtime digests | framework/tokenizer wheels | import/load/memory/thread behavior | installation requires separate authority |
| Decoder | configured ffmpeg/ffprobe in sandbox PATH | injectable source-native seam | none directly | codecs, VFR, PTS, throughput | protected-media probing later |
| Mounts/filesystem | repo/input RO, output RW, support mounts RO | run-dir and atomic 13-artifact rules | local assets/cache placement | isolation, disk/RAM pressure | input/retention policy later |
| Network | process/children denied; zero bytes | egress ledger/sentinel | no network-dependent assets | actual denial | no provider/cloud |
| Representation | one frozen text/image space, float64/L2/cosine | embedding and representation records | architecture, dimension, preprocessing | finite outputs, determinism | license/acquisition evidence |
| Capacity | no numeric RAM/storage minimum | resource/failure ledger | weight/activation footprint | timing, RSS, storage | no premature provisioning |

Decidable now: literal host boundary, local-only policy, seam/output rules,
smoke evidence, and separate authorizations. Not decidable before a concrete
model: framework/runtime package set, weights footprint, processor/dimension,
CPU-vs-accelerator feasibility, and resource sizing.

## Critical path and authorizations

The dependency-safe sequence is:

1. Authorize **public-web/model-license research only** to compare candidate
   offline text/image models, exact revisions and licenses, processor/runtime
   support, Python/architecture fit, dimensions/preprocessing, and footprint.
2. Select a candidate and compatible host class as a coupled pair. Prefer an
   already-existing eligible Linux host; do not provision one in this task.
3. If assets are not already local, separately authorize **model acquisition
   only** for the named revision and evidence.
4. Separately authorize **runtime/package installation** and lock creation.
5. Separately authorize **media-free smoke execution** under the exact boundary.
6. Only after smoke passes consider corpus/policy/label/query decisions and a
   future Issue #17 activation request.

These four authorizations are distinct. This task grants none of them.

## User decision packet

The smallest next authorization that materially advances the project is:

> **Research-only authorization:** public-web/model-license and compatibility
> comparison for offline local text-to-image embedding candidates. No model
> download, package installation, host/VM/container provisioning, media access,
> provider/cloud call, or inference.

If the user already has a complete local model/runtime evidence bundle, a
narrow read-only evidence-inspection authorization can substitute. Otherwise
provisioning-only is premature. Corpus root, labelers, adjudicator, and
held-out queries are intentionally deferred because they do not resolve this
critical path.

## Genuine remaining ambiguity

Only deliberately unobserved external prerequisites remain: a concrete model
and license/runtime evidence, eligible host availability, literal sandbox and
decoder behavior, and measured capacity. The repository does not authorize or
support inventing a distro, accelerator, RAM/storage target, or model name.

## Safety/closure

No host/VM/container was provisioned; no package/model was installed or
downloaded; no model was loaded or run; no protected media was accessed; no
provider/cloud/external research call occurred; and no scored experiment ran.
Issue #17 remained inactive and the historical audits were preserved.
