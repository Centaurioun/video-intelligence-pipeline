# VIP-RUL-392 — F02 implementation and CP02 design checkpoint

**Authority:** `VIP-RUL-392`; F02 implementation authorized, CP03 closed, CP02 design authorized.
**Candidate:** `17437d00760f03a8c98f02ebc4e7acbb0fbff48c` / tree `a0f391fc9b4cfe849d42bcc167bbbe3af3597f97`, descended from the RUL-392 design candidate `2a533a089e3d451f9e65ee5b34404be4fe4e83d5` / tree `c7f3ea62751a1d2585c476a074729375c00c8349`. Local `HEAD` and `origin/codex/vip-personal-product-completion-20261219` agree at `17437d0`.

## CP02 design decision packet

See the CP02 section in [CP02_CP03_PREPARATION.md](CP02_CP03_PREPARATION.md). It records the actual import roots (`src` and `experiments`, including `persistent_local_index`), current Desktop and MCP launch coupling, comparison of versioned source release / wheel / full standalone, and a recommended versioned user-owned source release that reuses the qualified environment and local models. Desktop and MCP resolve the same release once per process. Release staging uses file hashes and import checks; activation and rollback use atomic pointer replacement; existing processes retain their resolved immutable release. No package boundary was treated as sufficient without checking the `experiments` imports. This is design only; no runtime installation occurred.

## F02 implementation shape

The personal startup branch now supplies a runtime loader that starts `PersonalLocalModelWorker`. The child process reloads the digest-pinned personal config, repeats identity and precall-binding validation, invokes the existing controlled EG2 loader, and stays resident to serve text embedding IPC. The parent retains the admitted-index reader, query parameter checks, resource/result handling, scoring, and provenance serialization. The worker's `multiprocessing.Process` is registered with the existing session before `start()`, through a small handle adapter that maps `join()` to the established `wait()` teardown contract and sends a cooperative close before termination escalation. The existing exclusive MPS file lock remains held by the session until termination is confirmed and active parent execution has unwound. Pilot-mode construction paths were not changed.

The previous parent-created direct-modality profile is reconstructed from the separately digest-pinned identity, and the child independently verifies the loaded runtime profile identity before accepting queries. Returned embeddings still pass `CheckedRealEG2Runtime.embed_texts` shape, dtype and finite checks before retrieval scoring.

## Generated evidence

Command (local Python 3.13.18, existing retained test environments; no package/network activity):

```text
PYTHONPATH=src:experiments:tests/vip_fvs/unit:/Users/yusuf/VIP-Workspace/environments/vip-eg2-v2-mcp-py313/lib/python3.13/site-packages /Users/yusuf/VIP-Workspace/environments/vip-codex-cp01-py313/bin/python -m pytest -q --import-mode=importlib tests/vip_fvs/unit/test_personal_local_model_worker.py tests/vip_fvs/unit/test_personal_local_search_session.py tests/vip_fvs/unit/test_personal_local_retrieval_capability.py
```

Focused rerun on the current checkout passed **65 tests** across the worker, personal search-session and personal retrieval-capability suites. The worker file alone passed **7 tests**. Generated subprocess cases cover blocked construction/inference, worker reuse and malformed replies. The retrieval-capability cases cover the production opener's real process adapter, crash invalidation/no retry, an idle stop-marker revocation, normal parent/session shutdown, stop-marker removal followed by a fresh worker, a stubborn worker that retains the MPS lock, and bounded termination. The production-opener test confirms lock release occurs only after its registered child is dead. No EG2 model was loaded. This local rerun does not independently reproduce the Architect-reported combined 166-test selection.

## F02 acceptance coverage status

| ID | Current evidence / disposition |
|---|---|
| F02-A production personal startup selects supervised execution | Production opener test invokes its loader with a generated worker factory backed by the actual `PersonalLocalModelWorker` process adapter; one process is registered and its embedding is validated; PASS (model-free) |
| F02-B blocked construction terminates | Generated process blocks before readiness; registered process is terminated; PASS (model-free) |
| F02-C blocked inference terminates | Generated process blocks after readiness during inference; registered process is terminated; PASS (model-free) |
| F02-D idle resident worker terminates | Idle marker watcher revokes the registered worker; child exit is confirmed; PASS (model-free). |
| F02-E parent/session shutdown leaves no surviving worker | Generated idle worker is reaped on normal session shutdown; child is dead after close returns; PASS for orderly shutdown. Abrupt OS-level parent crash is outside this case. |
| F02-F worker crash invalidates the session | Generated worker crash cancels the session; a subsequent query is refused and no automatic retry occurs; PASS. |
| F02-G MPS lock held until confirmed worker termination | Production-opener test proves release follows confirmed worker exit; separate stubborn-worker test proves unconfirmed termination retains the lock; PASS. |
| F02-H multiple queries reuse one worker | Generated worker answers multiple requests; one registered process; PASS. |
| F02-I malformed worker response fails closed | Malformed telemetry response fails closed; PASS. |
| F02-J pilot mode unchanged | F02 diff adds the personal worker branch; pilot-mode change disposition requires broader transport regression evidence; not independently rerun in this turn. |
| F02-K embedding shape, dtype and finite validation | Wrong dimensions, non-float32 dtype, and NaN vectors are rejected by `CheckedRealEG2Runtime`; PASS. |
| F02-L stop-marker removal permits a fresh session | Generated idle worker is revoked; after marker removal a fresh supervised worker starts; PASS (model-free). |

**Not qualified:** actual EG2 construction/inference, abrupt OS-level parent crash behavior, pilot-mode regression rerun in this turn, continuous RSS/MPS pressure enforcement, and full test-suite qualification. Child RSS/MPS telemetry is returned and checked after construction and inference; behavior under live MPS pressure remains NOT_OBSERVED. No model invocation was made. F02 engineering acceptance remains subject to Architect review; live qualification of the new worker architecture remains separate.

## CP02 implementation boundary

VIP-RUL-392 authorizes the bounded CP02 architecture design only. Production installation, resolver, packaging, launcher, or activation changes remain pending design review and a separate implementation release. The packet in `CP02_CP03_PREPARATION.md` is the submitted design basis, not implementation authority. No change to canonical `main`, RC01, or user installation was made.
