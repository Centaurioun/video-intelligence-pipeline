# VIP-RUL-392 — F02 implementation and CP02 design checkpoint

**Authority:** `VIP-RUL-392`; F02 implementation authorized, CP03 closed, CP02 design authorized.
**Candidate base:** `2a533a089e3d451f9e65ee5b34404be4fe4e83d5` / `c7f3ea62751a1d2585c476a074729375c00c8349`.

## CP02 design decision packet

See the CP02 section in [CP02_CP03_PREPARATION.md](CP02_CP03_PREPARATION.md). It records the actual import roots (`src` and `experiments`, including `persistent_local_index`), current Desktop and MCP launch coupling, comparison of versioned source release / wheel / full standalone, and a recommended versioned user-owned source release that reuses the qualified environment and local models. Desktop and MCP resolve the same release once per process. Release staging uses file hashes and import checks; activation and rollback use atomic pointer replacement; existing processes retain their resolved immutable release. No package boundary was treated as sufficient without checking the `experiments` imports. This is design only; no runtime installation occurred.

## F02 implementation shape

The personal startup branch now supplies a runtime loader that starts `PersonalLocalModelWorker`. The child process reloads the digest-pinned personal config, repeats identity and precall-binding validation, invokes the existing controlled EG2 loader, and stays resident to serve text embedding IPC. The parent retains the admitted-index reader, query parameter checks, resource/result handling, scoring, and provenance serialization. The worker's `multiprocessing.Process` is registered with the existing session before `start()`, through a small handle adapter that maps `join()` to the established `wait()` teardown contract and sends a cooperative close before termination escalation. The existing exclusive MPS file lock remains held by the session until termination is confirmed and active parent execution has unwound. Pilot-mode construction paths were not changed.

The previous parent-created direct-modality profile is reconstructed from the separately digest-pinned identity, and the child independently verifies the loaded runtime profile identity before accepting queries. Returned embeddings still pass `CheckedRealEG2Runtime.embed_texts` shape, dtype and finite checks before retrieval scoring.

## Generated evidence

Command (local Python 3.13.18, existing retained test environments; no package/network activity):

```text
PYTHONPATH=/Users/yusuf/VIP-Workspace/environments/vip-eg2-v2-mcp-py313/lib/python3.13/site-packages:src:experiments:tests/vip_fvs/integration:tests/vip_fvs/unit /Users/yusuf/VIP-Workspace/environments/vip-codex-cp01-py313/bin/python -m pytest -q --import-mode=importlib --tb=short tests/vip_fvs/unit/test_personal_local_model_worker.py tests/vip_fvs/unit/test_personal_local_retrieval_capability.py tests/test_actual_pilot_search_transport.py tests/test_local_policy_authority.py
```

Latest combined candidate selection: **166 passed** (selected CP01, transport, local policy, CP03/MCP/search/semantic regressions plus worker dispatch, blocked-stage, production opener route, crash invalidation, retained MPS lock, idle stop-marker revocation, clean session shutdown, fresh worker, malformed telemetry and embedding validation cases). One preceding combined rerun had a single transient subprocess failure in `test_concurrent_processes_cannot_overspend_final_parent_budget`; the exact node passed alone and subsequent complete combined selections passed. `compileall`, `git diff --check` and `scripts/verify-workspace.sh --feature-worktree` passed; verifier reported one external reference-pack check skipped/NOT_OBSERVED, source authorization enforcement DISABLED_BY_OWNER, and no high-confidence tracked secret matches.

## F02 acceptance coverage status

| ID | Current evidence / disposition |
|---|---|
| F02-A production personal startup selects supervised execution | Production opener test constructs the production personal session with no in-process runtime, invokes its loader using a generated worker double, and verifies the checked embedding adapter; pass |
| F02-B blocked construction terminates | Generated process target blocked before ready; parent registered process is terminated; covered |
| F02-C blocked inference terminates | Generated process target blocks after ready; registered process is terminated; covered |
| F02-D idle resident worker terminates | Generated idle worker plus stop marker; marker watcher terminates it |
| F02-E parent exit leaves no orphan | Generated idle worker is reaped on normal session shutdown; abrupt OS-level parent crash remains NOT_OBSERVED |
| F02-F worker crash invalidates session | Generated crash fails IPC closed, marks session cancelled, releases lock after child exit, and rejects a subsequent query; covered |
| F02-G MPS lock held until confirmed worker termination | Stubborn-worker close test confirms lock descriptor remains held when termination is unconfirmed; normal teardown releases after confirmed exit |
| F02-H multiple queries reuse one worker | Generated worker answers two requests; exactly one registered process; covered |
| F02-I malformed worker response fails closed | Malformed telemetry response fails closed; covered |
| F02-J pilot mode unchanged | Pilot-mode production code path was not modified; transport regression suite passes, but no full pilot integration run after final changes yet |
| F02-K shape, dtype and finite validation | Generated malformed shape, dtype and NaN vectors are rejected by existing parent `CheckedRealEG2Runtime`; covered |
| F02-L stop-marker removal permits fresh session | Idle supervised worker is revoked; after marker removal a fresh generated worker starts; covered |

**Not qualified:** actual EG2 construction/inference, an actual production-opener end-to-end model-free query (the EG2 loader is not replaced by a runtime double at the opener boundary), abrupt parent crash orphan behavior, and full test-suite qualification. Child RSS/MPS telemetry is returned and checked after construction and inference; behavior under live MPS pressure remains NOT_OBSERVED. No model invocation was made. F02 completion still depends on final review of lifecycle and resource bounds.
