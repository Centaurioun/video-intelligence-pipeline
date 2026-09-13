# Codex native-macOS transition six-cycle ledger

Run: `run-20260913-macos-native-transition-codex`  
Base: `805e1e555185c3bde97e7a2cfe2b8efd31718465`  
Branch: `research/macos-native-transition-codex-20260913`  
Classification: feasibility/research spike  
Final state: `NATIVE_MACOS_FEASIBLE_IN_PRINCIPLE_NEEDS_WORK`

Evidence labels used here are assertion-level: `MEASURED`, `VERIFIED`,
`OFFICIAL-DOC-SUPPORTED`, `EDITORIAL/ARCHITECTURAL_INFERENCE`,
`NOT_OBSERVED`, `NOT_ESTABLISHED`, and `BLOCKED`.

## Cycle 1 — authority / user-intent reconstruction

| Question | Finding | Evidence |
|---|---|---|
| What Gate-0 scientifically requires | Immutable source identity, typed time/evidence, deterministic sampling/ranking, policy/artifact closure, repeatability, local-only bounded scope | `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`, `docs/architecture/CANONICAL_CONTRACTS.md`, `docs/implementation-spec-v1.1.md` — `VERIFIED` |
| What is Linux implementation detail | bwrap, Linux mounts/namespaces, `/usr/bin/python3.11`, clearenv, Linux loader paths, launcher digests | `config/gate0/default.json`, `scripts/gate0-run.sh`, launcher code — `VERIFIED` |
| What is security hardening | read-only source/input, output-only writes, network boundary, child sentinel, environment/path control | Gate-0 plan/spec and launcher — `VERIFIED` |
| What native Mac changes | Host/runtime profile and execution boundary; not the scientific core | lane `authority.md` — `EDITORIAL/ARCHITECTURAL_INFERENCE` |

Disposition: do not silently relabel Linux evidence as macOS evidence.

## Cycle 2 — exhaustive Linux coupling inventory

The inventory lane searched code, docs, tests, config, fixtures, verifiers,
run manifests, and handoff language. It classified every material coupling as
`PLATFORM_INVARIANT`, `LINUX_BACKEND_DETAIL`, `MACOS_REPLACEMENT_REQUIRED`,
`SAFE_TO_REMOVE`, `HISTORICAL_ONLY`, or `UNCERTAIN`. The complete table is in
`lanes/linux-inventory.md`; no current native replacement is asserted by
inference. Disposition: preserve the Linux backend and create a typed profile
boundary in any later implementation.

## Cycle 3 — native arm64 runtime / SigLIP / video stack

Official docs support candidate mechanisms but not this stack's execution:

- Python universal2 distribution: `OFFICIAL-DOC-SUPPORTED`; exact Linux 3.11.9
  contract remains separate.
- PyTorch CPU/MPS and MPS limitations: `OFFICIAL-DOC-SUPPORTED`; availability,
  operator coverage, fallback, parity, and performance `NOT_OBSERVED`.
- Transformers/SigLIP local/offline controls: `OFFICIAL-DOC-SUPPORTED`;
  complete local closure and model load `NOT_OBSERVED`.
- SentencePiece/tokenizers/safetensors/Pillow/NumPy and FFmpeg: plausible
  dependency roles; exact arm64 wheels, ABI, license, binaries, and behavior
  `NOT_ESTABLISHED`.

Frozen acquisition evidence: SigLIP revision
`7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`; weights SHA-256
`2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`.

## Cycle 4 — execution boundary / security proportionality

| Design | Evidence-based assessment |
|---|---|
| Native CLI | Useful for bounded local feasibility; cannot establish OS-enforced no-egress |
| Signed App Sandbox/helper | Apple-supported in principle; child inheritance, bookmarks, signing, libraries, cache, lifecycle, and egress proof `NOT_OBSERVED` |
| VM/Linux guest | Potential Linux contract fidelity; not a native prerequisite and not investigated operationally |
| `sandbox-exec` | Deprecated/legacy; reject as foundation |

Disposition: App Sandbox is optional for a later threat-model-driven product
boundary, not necessary for the first CPU-first CLI feasibility arm. Any native
promotion requires a new contract and direct evidence of the required
properties, including egress behavior.

## Cycle 5 — migration architecture / impact / resource model

Recommended architecture: profile-based adapter with unchanged scientific core,
authoritative `linux_bwrap` backend, and capability-limited `macos_native_dev`
profile. Likely future seams are launcher/preflight/config/CLI and a new
platform adapter; schemas, stage semantics, and scientific modules remain
unchanged. This is research guidance, not implementation authorization.

Measured host: macOS 26.6.2, arm64, Apple M5 Pro, 15 cores, 24 GB unified
memory, Python 3.14.7, no PATH ffmpeg/ffprobe. Runtime footprint, MPS, decode,
throughput, thermal behavior, safe concurrency, and available headroom are
`NOT_OBSERVED`. CPU-first baseline; MPS-second distinct profile.

## Cycle 6 — independent adversarial review

The adversarial lane identified four P1 blockers: contract equivalence,
App-Sandbox/helper behavior, arm64 dependency closure, and MPS/resource
correctness. It also confirmed CLI sufficiency for Gate-0 and rejected native UI
scope expansion. Required future proof set: clean runtime/model smoke, child
egress tests, signed-helper matrix if selected, FFmpeg parity, CPU/MPS parity,
repeatability/invalidation, and bounded resource/thermal measurements.

## Cross-cycle conclusion

Native macOS is feasible as a separately versioned, profile-based direction;
it is not yet eligible to replace the Linux Gate-0 authority. The current
research recommendation is `NEEDS_WORK`, with implementation and package/model
execution deferred to a later explicit authorization.

## Source and artifact register

- Main authority: `805e1e555185c3bde97e7a2cfe2b8efd31718465`.
- Planning/acquisition evidence: `fd72fe2ad4401d64f50457dcb9c6b3ff6a106299`.
- Integrated lane memos: `docs/agent-runs/run-20260913-macos-native-transition-codex/lanes/`.
- Main report: `docs/research/macos/2026-09-13-codex-native-macos-transition-research.md`.
- Preservation manifests: `docs/preservation/` on their dedicated archive branches.
- Primary URL ledger: `lanes/official-sources.md`.

