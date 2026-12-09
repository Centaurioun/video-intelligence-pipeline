# R196 Persistent Runtime Adoption Receipt

- Goal: `VIP07-R193-REAL-WORLD-QUALIFICATION`
- Task: `VIP07-R196-PERSISTENT-RUNTIME-ADOPTION`
- Disposition: `READY_FOR_R196_PERSISTENT_RUNTIME_ADOPTION_REVIEW`
- Architect packet: `R196 — PERSISTENT RUNTIME FOUNDATION ADJUDICATION`, `BOUNDED_IMPLEMENTATION_AUTHORIZED`
- Execution branch: `codex/vip07-r193-runtime-readiness-20261209`
- Exact implementation candidate: `a9ef1ff572171d5c6b66f3e55df729eb89703f03`
- Candidate tree: `8eb0009d2c54cbcb0b2e9fbee99fb7f7377f2cf1`
- Authorized base: `fba5f4e677483a1e2cb6577506f8db0b1ab15f63`
- Canonical `main` / `origin/main` observed at R196 start: `8b726fdb38835b808deddf6a654b22575abb3889`
- Exact writable paths: `AGENTS.md`; `config/runtime/eg2-mps-py313-darwin-arm64.json`; `docs/architecture/PERSISTENT_RUNTIME_FOUNDATION.md`; `docs/superpowers/plans/2026-12-09-vip-persistent-runtime-adoption.md`; `requirements/vip-eg2-mps-py313-darwin-arm64.in`; `requirements/vip-eg2-mps-py313-darwin-arm64.lock`; `scripts/vip-runtime-bootstrap.py`; `tests/scripts/test_vip_runtime_bootstrap.py`; and this receipt under the authorized R193 run directory.

## Adopted foundation

- A portable repository profile independently pins EG2 ID/revision, the twelve-file allowlist, P1.3 observed per-file digest/size commitments, the canonical inventory digest, runtime platform/packages, and exact lock path/digest. The mutable machine-local registry supplies discoverable paths only; bootstrap checks model identity, lock identity, root-contained resource paths and active-worktree source binding against the tracked profile.
- `scripts/vip-runtime-bootstrap.py` is model-free and read-only by default. Explicit recovery uses the established serialized `ENV_ADMIN` lock. It prefers exact local/cache bytes, rebuilds only a new immutable environment using the exact lock, and restores only missing allowlisted artifacts from permitted verified local sources or the fixed pinned official Hugging Face revision. It verifies before new-version publication and preserves failed candidates. It never loads weights or runs inference.
- `AGENTS.md` directs fresh Controllers to the governance runbook. Recovery follows R195-C's narrow prospective standing maintenance authority and resource-policy-v5; it does not grant new model/media execution authority.
- The supplied ONNX directory and shared qualified native model/environment were not changed by R196. No online artifact or package recovery was performed in R196.

## Verification evidence

- Test-first chronology: tests were written before the bootstrap. The initial pre-implementation invocation observed `FileNotFoundError` for the not-yet-created script; this was not a behavior-specific RED, so `chronological behavioral RED = NOT_OBSERVED`. The post-implementation focused suite passed **15/15** tests.
- Focused command: `python -m unittest discover -s tests/scripts -p 'test_vip_runtime_bootstrap.py' -v` — **15 passed**. Covers idempotent read-only path, digest/revision/platform/path refusals, offline cache availability/unavailability, exact-lock recovery publication, missing approved model artifact from an injected fixed-revision transport, preservation after failed model/environment recovery, serialized recovery, untrusted-registry scope limits, and distinct worktree source roots. Fixtures use disposable temporary trees; none mutate shared qualified resources.
- Repository bootstrap command `python scripts/vip-runtime-bootstrap.py` was run twice against the actual local registry. Both returned `READY_MODEL_FREE`; native model inventory was `2769fd6bf11808a068d036c5acc51a7a245a6dd6e77d00d7a0037960cc1f3e50`; runtime was CPython `3.13.18` / Darwin arm64 with the expected seven package versions and MPS built/available. Registry SHA-256 before and after both checks remained `480c8a40db7ca3b9b6366bd475a14129230f3af3c7692a41b10c9c6104e5c35a`.
- Independent exact-lock offline environment reconstruction was executed into an isolated scratch root using the existing persistent uv cache. Result: `ENV_READY_MODEL_FREE`; package consistency, imports, MPS availability, and active worktree source import passed. No registry publication occurred. Scratch root retained at `/var/folders/7v/cl6dsv2d5vvb0_jy7b6_nm8m0000gn/T/vip-r196-offline-recovery-7u1jy47v`.
- Independent local-artifact recovery was executed offline in an isolated scratch model tree. One missing approved file, `config_sentence_transformers.json`, was copied from the preserved Owner-supplied ONNX directory after SHA-256/size verification; the other eleven native artifacts were copied from the verified R195 model directory. The scratch candidate passed every per-file commitment and the full canonical inventory, then its scratch-only registry was atomically updated. Result: `MODEL_ARTIFACT_VERIFIED`; no network. Scratch root retained at `/var/folders/7v/cl6dsv2d5vvb0_jy7b6_nm8m0000gn/T/vip-r196-model-recovery-u8ig9qh5`.
- `python -m py_compile scripts/vip-runtime-bootstrap.py` passed.
- `bash scripts/verify-workspace.sh --feature-worktree` passed. It reported one external reference-pack integrity check `SKIPPED / NOT_OBSERVED`; high-confidence staged secret scan was clean; development source authorization correctly reported `DISABLED_BY_OWNER`.
- Exact committed dependency lock SHA-256 remains `e9800cde9a91ece783cc2eb3aff57b7fa999167cb923309e5fb7f2363437b000`, byte-identical to the selected local lock. Lock hashes allow package distributions and do not prove which wheel bytes were installed in the original environment.

## Limits and review request

- `RUNTIME_QUALIFIED`, model loading/inference, bfloat16 execution, real-media indexing/retrieval, Turkish ballet-query quality, and permission-cleared pilot readiness remain `NOT_OBSERVED` under this task. No protected media or providers were accessed. The next actual-model preflight requires its applicable scoped operational authorization and the Architect's directive.
- The required byte-exact preserved uv lock contains its generated comment with the historical local absolute staging path. Bootstrap does not resolve that comment; changing it would violate the packet's exact-lock-byte preservation instruction. This portability blemish is disclosed for Architect adjudication.
- The original installed environment's selected wheel archive hashes were not recorded as distinct observations. The portable lock provides acceptable hash allowlists and exact reconstruction inputs; it does not retroactively prove original wheel selection.
- Test chronology did not produce a behavior-specific pre-implementation RED; no claim of verified chronological RED is made. No code-review ruling has yet been received. Architect independent feature review/disposition is pending.

No canonical-main merge, recovery-engineering-branch integration, Gate promotion, production action, model load or inference occurred.
