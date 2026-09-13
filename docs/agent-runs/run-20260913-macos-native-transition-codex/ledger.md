# Codex native-macOS transition research run ledger

Run: `run-20260913-macos-native-transition-codex`
Frozen research base: `805e1e555185c3bde97e7a2cfe2b8efd31718465`
Research branch: `research/macos-native-transition-codex-20260913`
Scope: independent feasibility/research spike only; no native-macOS implementation.

## Start evidence

- local `main` and `origin/main` were equal at the frozen base before branch creation.
- planning/acquisition anchor was independently verified as
  `fd72fe2ad4401d64f50457dcb9c6b3ff6a106299`.
- preservation completed before this run: exact-anchor tags, manifest branches,
  and verified external bundle.
- pre-existing untracked files remain outside this run's write set:
  `.agents/`, `video-intelligence-pipeline-prompt.md`.

## Lane plan

Review-only lanes use isolated worktrees and may write only their unique lane
memo. All lanes must start at the frozen base and use verified Luna Medium
model routing. The main agent owns this ledger and the final research artifacts.

| Lane | Question | Status |
|---|---|---|
| authority | Gate-0 authority and invariant/platform split | PLANNED |
| linux-inventory | Exhaustive Linux coupling inventory | PLANNED |
| runtime | Native arm64 Python/dependency/SigLIP compatibility | PLANNED |
| apple-security | Apple execution boundaries and sandbox options | PLANNED |
| resource-model | 24 GB unified-memory and CPU/MPS resource model | PLANNED |
| migration | File-level migration architecture and scope | PLANNED |
| adversarial | Independent red-team of likely recommendation | PLANNED |
| official-sources | Primary Apple/PyTorch/Transformers source ledger | PLANNED |

## Lane dispositions

All lanes completed from the frozen base in isolated worktrees. Their memo
commits were verified as memo-only changes and cherry-picked onto this research
branch for durable evidence:

| Lane | Memo commit | Disposition |
|---|---|---|
| authority | `31dd413b7c7e0934180947c6bd16261c4263c8d4` | INTEGRATED |
| linux-inventory | `f525b0abc8a10911a5bcb2c5e29619ada9eb2946` | INTEGRATED |
| runtime | `d1ce80c40eae9b91c7200fdd2b10bebe36d89e6e` | INTEGRATED |
| apple-security | `851cc6f684001e7fa91ace3657b3f3371ab15703` | INTEGRATED |
| resource-model | `6c14373234b4aecb8e65934c95b687cbc4b0a266` | INTEGRATED |
| migration | `3dc0cddd04076ebb7ed41affe018e9db6b509b6e` | INTEGRATED |
| adversarial | `0210093ecf7308468b6b0128604e566e218ca56a` | INTEGRATED |
| official-sources | `e6516cfa33b6b2f91c2b06be8156c6ca266bc523` | INTEGRATED |

## Six-cycle union

1. Authority: scientific/artifact/provenance invariants are portable; literal
   Linux bwrap, `/usr/bin/python3.11`, mount, namespace, and child-sentinel
   behavior are backend details plus security evidence, not silent defaults.
2. Coupling inventory: the Linux launcher/config/verifier/test assumptions are
   enumerated in `lanes/linux-inventory.md`; each is classified and no current
   macOS replacement is treated as equivalent by inference.
3. Runtime: arm64 Python, PyTorch/MPS, Transformers/SigLIP, tokenizer assets,
   safetensors, Pillow/NumPy, and ffprobe are documented as plausible by
   official sources, but the exact native closure and execution are
   `NOT_OBSERVED`.
4. Security: an ordinary native CLI can provide deterministic provenance and
   controlled paths but not OS-enforced no-egress. App Sandbox/helper is
   supported in principle but is not a drop-in bwrap proof; sandbox-exec is
   excluded as deprecated.
5. Migration/resource: a profile-based platform adapter with a native CLI is
   the smallest useful architecture; CPU-first is the baseline and MPS a
   distinct second profile. The M5 Pro/24 GB inventory is measured, but
   footprint, throughput, and safe concurrency are not.
6. Adversarial review: native macOS remains feasible in principle but
   `NEEDS_WORK` for production/contract approval until the bounded experiment
   matrix proves runtime closure, child boundaries, egress evidence, parity,
   repeatability, and resource limits.

## Main-agent measured host facts

Collected read-only on 2026-09-13: macOS 26.6.2 build 25G83; Darwin arm64;
Apple M5 Pro; 15 cores (5 performance, 10 efficiency); 24 GB reported by
system_profiler (25,769,803,776 bytes by `hw.memsize`); Xcode developer path
`/Applications/Xcode.app/Contents/Developer`; Apple clang 21.0.0; Homebrew
present; Python 3.14.7 at `/opt/homebrew/bin/python3`; no `python3.11`,
`ffmpeg`, or `ffprobe` found on PATH. These are MEASURED facts only and no
tool/package was installed or changed.

## Closeout evidence

- Research artifact commit before closeout: `19bc3c319a0c4837550758a0ee490dbad5693028`.
- Remote research branch: `origin/research/macos-native-transition-codex-20260913`
  resolved to the same commit after a normal push.
- Workspace verifier: all substantive checks passed; the only failure was the
  expected `local branch is not main` policy check on this research branch.
- Secret scan: included in the workspace verifier and passed with no tracked
  credential matches.
- Canonical `origin/main` remained
  `805e1e555185c3bde97e7a2cfe2b8efd31718465` throughout closeout.
