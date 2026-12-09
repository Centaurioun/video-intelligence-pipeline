# R196 Persistent Runtime Adoption Plan

## Goal and scope

Adopt the already provisioned R195 local EG2 resources through a small repository-owned, model-free bootstrap. Preserve the pinned model revision, twelve artifact commitments, lock bytes and operational boundaries. Implement only the nine paths authorized by the Architect's R196 packet. No weights loading, inference, protected media, provider calls, production/Gate action, canonical-main integration or destructive cleanup.

## Exact baseline

- Goal: `VIP07-R193-REAL-WORLD-QUALIFICATION`
- Branch: `codex/vip07-r193-runtime-readiness-20261209`
- Base: `fba5f4e677483a1e2cb6577506f8db0b1ab15f63`; tree `1b20a8751f7ce0db3c619b7c2358fcf790fa5c87`.
- Preserved lock SHA-256: `e9800cde9a91ece783cc2eb3aff57b7fa999167cb923309e5fb7f2363437b000`.
- Existing local bootstrap SHA-256: `b13a07da96d3058771b230a317b13c1c8cb398ee256dffd3b4dde6054e6688b8`.
- Model identity: `google/embeddinggemma-2@f9972ac22e696a105c482202646979e33e4b5a1e`, Safetensors/Sentence Transformers, twelve files; inventory SHA-256 `2769fd6bf11808a068d036c5acc51a7a245a6dd6e77d00d7a0037960cc1f3e50`.

The local runtime registry is discovery evidence only. Its URLs, paths and identity fields cannot widen portable authority. Lock hashes authorize acceptable package distributions and do not establish which particular wheel files were installed.

## Implementation sequence

1. Preserve the exact existing resolved lock bytes at the authorized requirements path and publish the matching direct dependency input. Generate the portable runtime configuration solely from committed P1.3/R195 commitments, never from registry-provided authority.
2. Write the model-free regression suite first. Exercise isolated temporary roots, injected transport and command boundaries, including recovery failure and concurrency; capture RED before implementing behavior.
3. Adapt the existing runtime bootstrap design into a repository-local standard-library entrypoint. Default verify is read-only. It resolves paths from the local discovery registry but checks all identity/compatibility commitments against the tracked config. Verify an existing environment without mutation; explicit recovery provisions a new environment at its final stable path using the exact hash lock and atomically publishes only after checks pass.
4. Add exact missing-file recovery: existing verified local sources, persistent package/model cache where commitment-compatible, then only the pinned official Hugging Face revision for allowlisted files. Verify all files and canonical inventory before atomic registry publication. Fail closed on an existing wrong digest, unknown revision, untrusted registry expansion, path escape, architecture mismatch, or incomplete attempt. Preserve prior published resources and failed staging evidence.
5. Add the fresh-session discovery entry in `AGENTS.md` and a concise architecture/runbook defining authority, readiness states, recovery ordering, locking, immutable publication, offline behavior, and explicit no-inference boundary. Record R196 evidence and receipt under the existing R193 run directory; do not edit accepted R195 evidence.
6. Run focused tests, workspace verifier and secret audit. Inspect exact changed paths and immutable lock digest; independently exercise the repository bootstrap against the persistent local registry in read-only mode. Obtain feature review, publish only a signed fast-forward-safe execution-branch candidate, then report exact candidate evidence for Architect adjudication.

## Acceptance evidence

- Clean read-only verification reuses the exact persistent model/environment and is idempotent without downloads or writes.
- Disposable tests demonstrate missing dependency exact-lock recovery, missing approved artifact recovery, offline cache success/blocking, digest/revision/architecture refusal, preservation on interrupted failure, serialized concurrent recovery, independent worktree source identity, and resistance to mutable registry scope expansion.
- Environment and artifact states remain distinct: model-free environment readiness is not model runtime qualification or retrieval capability.
- No test loads model weights or executes inference.
