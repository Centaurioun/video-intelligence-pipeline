# A6 offline/no-egress guard

## Handoff

- status: `HANDOFF_READY`
- run/lane: `run-20260921-local-semantic-real-pilot` / `A6-offline-guard`
- branch: `agent/run-20260921-local-semantic-real-pilot/A6-offline-guard`
- base SHA: `c74a5206bb234b4168a4058d081a7d7bc6d827cf`
- model/reasoning: `gpt-5.6-luna` / `medium` (assigned; effective runtime metadata not exposed in this shell)
- write mode: lane memo only
- verdict: `PASS` for static offline/no-egress guard review; real-model and process-boundary feasibility remain `NOT_OBSERVED`
- blockers: no Hugging Face/Transformers offline flags or model-loading surface exists in this Gate-0 implementation; required Linux bwrap/Python 3.11 runtime is absent on this host

## Scope and safety boundary

Inspected the Gate-0 semantic adapter, semantic arm, canonical config, dependency lock, launcher, and no-egress verifier. No model, media, provider, cloud, or external-network request was made. The only network-shaped runtime probe below targeted `127.0.0.1:9` under a temporary local sandbox profile; it did not contact an external destination and the port was closed.

## Static findings

- `src/gate0/adapters/embedding.py:1-4` explicitly describes the adapter as offline and having no provider, network, or model-loading path. The only implementation is `FakeEmbeddingAdapter`; it increments a provider-call counter but does not import or invoke a model runtime.
- `src/gate0/arms/semantic.py:51-112` accepts an injected `EmbeddingAdapter` and performs deterministic local normalization/pooling. It contains no `transformers`, `huggingface_hub`, Torch, OpenCLIP, download, or provider path.
- A targeted repository search found no `HF_HUB_OFFLINE`, `TRANSFORMERS_OFFLINE`, `local_files_only`, or `trust_remote_code` setting in `src`, `scripts`, `config`, `pyproject.toml`, or lockfiles. This is not a failure for the current synthetic seam, but means a future real local model runner must add an explicit fail-closed offline/cache-only contract before pilot execution.
- `config/gate0/default.json:6-8` marks the semantic model `offline_only: true`, `provider_model_boundary: local_only`, and policy `local_only: true`; model identity is `NOT_OBSERVED`, weights are `null`, processor digest/space/dimension remain placeholders, and runtime feasibility is therefore not established.
- `requirements/gate0.lock:1-2` contains only `pytest==8.3.3`; it does not provide a model runtime or model package. No dependency change was made.
- `scripts/gate0-run.sh:11-17` fails closed when `/usr/bin/bwrap` or `/usr/bin/python3.11` is unavailable and delegates to the attestation launcher. Its intended contract includes `--unshare-net` and `--clearenv` (documented at lines 13-15); it has no host-network fallback.
- A static verifier run on the repository returned `synthetic_only=PASS`, `deny_network=PASS`, `no_provider=PASS` (exit 0).

## Host probes

Observed on this macOS 25.6.0 arm64 host:

- `/usr/bin/sandbox-exec` exists. Its manual page identifies it as deprecated. A harmless `/bin/echo` execution under `(version 1) (allow default) (deny network*)` returned exit 0, demonstrating that a temporary profile can launch a local process.
- A local-only `curl` attempt to `http://127.0.0.1:9` under the same profile returned curl exit 7 (`Couldn't connect to server`). Because the port was closed, this result does **not** prove a kernel-level network denial; it is recorded only as feasibility evidence for constructing a future denial probe.
- `bwrap` is absent (`/usr/bin/bwrap` absent) and `/usr/bin/python3.11` is absent. Therefore the repository launcher cannot run here and real process-boundary/network-denial enforcement is `NOT_OBSERVED`, not PASS.
- `sandbox-exec -p '(version 1) (deny network*)' /usr/bin/true` returned exit 71 (`Operation not permitted`) because the restrictive profile also prevented the executable launch. This is not upgraded to network-denial evidence.

## Conclusion

The existing Gate-0 implementation is statically provider-neutral and synthetic-only, and its verifier recognizes the no-network/no-provider contract. The real local semantic pilot must remain blocked until an already-local, licensed model/runtime package and an offline-only loader contract are separately established. Do not infer model feasibility, host sandbox enforcement, or network denial from these probes. No implementation/configuration changes were required or authorized in this lane.

## Compact handoff

STATUS: COMPLETE
RUN/LANE: run-20260921-local-semantic-real-pilot/A6-offline-guard
BRANCH: agent/run-20260921-local-semantic-real-pilot/A6-offline-guard
BASE_SHA: c74a5206bb234b4168a4058d081a7d7bc6d827cf
MEMO: docs/agent-runs/run-20260921-local-semantic-real-pilot/lanes/A6-offline-guard.md
CHANGED_PATHS: docs/agent-runs/run-20260921-local-semantic-real-pilot/lanes/A6-offline-guard.md
VERDICT: PASS static offline/no-egress guard review; real model/runtime and process-boundary behavior NOT_OBSERVED
BLOCKERS: absent bwrap/python3.11 runtime; no explicit HF/Transformers cache-only loader surface; model identity/weights/runtime feasibility NOT_OBSERVED
DETAILS_PERSISTED: YES
