# Lane host-model — Gate-0 prerequisite correction

Run: `run-20260913-gate0-preflight-correction`  
Lane: `host-model`  
Base inspected: canonical `main` at `4736b2e7ef3fa4646acc4ccfe3f767a0cc823359`  
Planning context: `planning/superpowers-orchestration-v2` at `aba43be1b9462656575c8450ee2b910ace5290df`

## Scope and safety boundary

This lane performed read-only local inspection only. It did not access,
enumerate, crawl, hash, decode, or probe protected/archive media; did not make
network/provider/API calls; did not download/install models, packages, runtimes,
or system tools; did not run inference or a scored Gate-0 experiment; and did
not modify production/runtime behavior.

## Host re-check

Non-invasive commands (`uname`, `arch`, exact path existence checks, and
`command -v`) observed:

| Requirement | Observation | Disposition |
|---|---|---|
| Operating system | `Darwin` | not the frozen Linux host |
| Architecture | `arm64` | macOS/arm64 planning host |
| `/usr/bin/bwrap` | absent | literal sandbox prerequisite not met |
| `/usr/bin/python3.11` | absent | literal interpreter prerequisite not met |
| `/usr/bin/ffmpeg` | absent | required decoder executable not observed |
| `/usr/bin/ffprobe` | absent | required probe executable not observed |
| `bwrap`, `python3.11`, `ffmpeg`, `ffprobe` via `command -v` | no result | no eligible command path observed |

The frozen contract requires the literal Linux bwrap/Python process and network
boundary. macOS sandboxing, Homebrew/alternate Python, Metal, Docker/VM
hypotheses, or other substitutes were not treated as equivalent and were not
created or inspected beyond the bounded command checks above.

**Host result:** `BLOCKED_PREREQUISITE` for real Linux sandbox/process-boundary
execution, network-deny observation, and the exact decoder/interpreter
environment. Actual host enforcement remains `NOT_OBSERVED`.

## Canonical semantic-model/runtime metadata

Object-qualified reads from canonical `main` of `config/gate0/default.json`
and `schemas/gate0/config.json` confirm the real semantic arm remains
placeholder-bound:

- `model.model_identity`: `NOT_OBSERVED`;
- `model.weights_digest`: `null`;
- `model.processor_digest`: all-zero digest;
- `model.space_id`: `NOT_OBSERVED`;
- `model.dimension`: `0`;
- `model.offline_only`: `true` and `provider_model_boundary`: `local_only`;
- runtime contract names `/usr/bin/python3.11`, `ffmpeg`, and `ffprobe`;
- sandbox contract names `/usr/bin/bwrap` and `/usr/bin/python3.11`, with
  `clearenv: true`, `net_unshared: true`, and child network sentinel enabled.

No complete already-local compatible model, processor/weights provenance,
license, embedding space, executable runtime, or feasibility evidence was
established by this bounded inspection. No broader filesystem search was done.

**Model result:** `MODEL_PREREQUISITE_REQUIRES_SEPARATE_AUTHORIZATION`; the
semantic model/runtime rows remain `BLOCKED_PREREQUISITE`. Real model smoke
feasibility/inference remains `NOT_OBSERVED`.

## Corrected interpretation

These host/model observations do not support an implementation-missing claim.
The implementation authority is canonical `main`, not the historical planning
branch code tree. The canonical implementation receipt independently records
synthetic T00–T11 verification while explicitly retaining real host, model,
archive/media, and provider facts as `NOT_OBSERVED`.

Accordingly, the former implementation blocker is **REMOVED_AS_AUTHORITY_ERROR**
(the reconciliation's responsibility; this lane does not edit the audit).
The remaining technical critical path is resolution of an eligible literal
Linux execution host and a separately authorized, already-local or explicitly
acquired compatible semantic model/runtime. User corpus/query/labeler inputs
remain downstream and must not be collected by archive discovery before those
technical prerequisites are resolved.

