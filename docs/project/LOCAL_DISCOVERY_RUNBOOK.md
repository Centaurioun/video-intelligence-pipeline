# VIP Local Discovery Operator Runbook

**Scope:** Local operator build, launch, sample-library lifecycle, independent stdio MCP operation, custody boundaries, and current authority gates for the VIP local discovery product (`VIPDesktop.app`, `vip_fvs.bridge`, `vip_fvs.mcp_server`, and `vip_fvs.cli_personal_local_library`).  
**Honest-scope notice:** Generated `--fake-embedder` workflows AND bounded real EmbeddingGemma 2 (`EG2`) MPS physical synthetic qualification (`B12`, `b12-rul363-operational-06`, `VIP-RUL-370` -> `VIP-RUL-371` `B12_RECEIPT_ACCEPTED`) are **CLOSED / PASSED** on this branch, and root-owned Operational Trust is **INSTALLED & VERIFIED** (`VIP-RUL-372` `TRUST_VERIFICATION_RECEIPT_ACCEPTED`); real `/Users/yusuf/Movies/ballet-samples` indexing/retrieval (`A22`/`B23`/`D24`/`E21`/`F22`) remain gated on `VIP-RUL-372` compatibility/Batch-1/serving-seam design review -> A22 operational release -> Owner Batch 1 Secure Enclave signing (see [Section 6](#6-current-authority-gates-honest-scope)).

---

## 1. Prerequisites & Environments

| Component | Exact Path / Version | Role & Constraints |
|---|---|---|
| Shared engineering Python | `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python` (CPython 3.13.18, arm64) | Runs tests and generated `--fake-embedder` workflows (`pytest 8.3.3`, `numpy 2.5.5`, `pillow 13.0.0`, `mcp 2.3.0`, `torch 2.15.0`). **Read-only** for operators/workers; mutations require `ENV_ADMIN`. Has no `transformers` or `sentence-transformers`. |
| Protected EG2 runtime Python | `/Users/yusuf/VIP-Workspace/runtime/environments/eg2-mps-py313-macos-arm64-v2-f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b-recovered-1796841074342524000/bin/python` (CPython 3.13.18, arm64) | Unmodified protected runtime (`torch 2.15.0`, `torchvision 0.29.2`, `transformers 5.27.0`, `sentence-transformers 6.3.0`, `safetensors 0.8.0`, `numpy 2.5.5`, `pillow 13.0.0`; no `pip`, no `mcp`). Used only for authorized `A22`/`B23`/`D24` `vip_fvs.bridge` or `ordinary_v2_build` runs. Never modify or inject cross-env `site-packages`. |
| Xcode / Swift | Xcode `27.3` (`27C47`), macOS SDK `27.3`, `/usr/bin/swift` (`Apple Swift 6.4.4`, target `arm64-apple-macosx27.0.0`) | **PATH shadowing hazard:** `/Users/yusuf/.swiftly/bin/swift` shadows `/usr/bin/swift` in interactive shells. Always invoke `xcrun swift` or `/usr/bin/swift` explicitly so builds use the Xcode toolchain rather than the `swiftly` shim. |
| Video tools | `/opt/homebrew/bin/ffmpeg` and `/opt/homebrew/bin/ffprobe` (`9.0.2`, arm64) | Frame/media inspection and synthetic test fixture generation (`libx264`, VideoToolbox HEVC, ProRes). |
| Local EG2 model weights | `/Users/yusuf/VIP-Workspace/runtime/models/embeddinggemma-2/f9972ac22e696a105c482202646979e33e4b5a1e/safetensors/` | Offline Safetensors weights (`model.safetensors`, `processor_config.json`, tokenizer/config assets). |

### Mandatory Empty Isolated `TMPDIR` for `load_controlled_local_eg2_runtime`

`load_controlled_local_eg2_runtime` (`src/vip_fvs/eg2_model_loader.py`) samples `Path(tempfile.gettempdir())` via `sample_local_mps_resources` and enforces `temp_bytes <= max_temp_bytes` before constructing `SentenceTransformer`. Running against a shared `/tmp` or populated `TMPDIR` counts unrelated files toward `temp_bytes` and fails closed with `EG2_INITIAL_RESOURCE_LIMIT_EXCEEDED` (or `LIBRARY_RESOURCE_LIMIT_EXCEEDED` in `PersonalLocalLibrarySearchExecutor`).

Always provide a fresh, empty per-invocation directory as `TMPDIR` before running any real-EG2 loader or Personal Local Library query:

```sh
isolated_tmp="$(mktemp -d "${TMPDIR:-/tmp}/vip-isolated-tmp.XXXXXX")"
export TMPDIR="$isolated_tmp"
```

Verify the engineering interpreter before running generated commands:

```sh
/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -c \
  'import sys, platform, pytest, numpy, PIL, mcp; print(sys.executable, platform.machine(), pytest.__version__, numpy.__version__, PIL.__version__)'
```

---

## 2. Clean Build & Launch (`VIPDesktop.app`)

Do **not** build into `apps/macos/VIPDesktop/.build` inside a clean worktree. Build out-of-tree using `--scratch-path` and assemble the `.app` bundle outside the repository.

### 2.1 Out-of-Tree Release Build & Bundle Assembly

```sh
repo_root="/path/to/video-intelligence-pipeline"
scratch_dir="/tmp/vip-desktop-build"
bundle_root="/tmp/vip-desktop-bundle"
app_bundle="$bundle_root/VIPDesktop.app"

mkdir -p "$scratch_dir" "$app_bundle/Contents/MacOS" "$app_bundle/Contents/Resources"

xcrun swift build \
  --configuration release \
  --package-path "$repo_root/apps/macos/VIPDesktop" \
  --scratch-path "$scratch_dir"

bin_dir="$(xcrun swift build \
  --show-bin-path \
  --configuration release \
  --package-path "$repo_root/apps/macos/VIPDesktop" \
  --scratch-path "$scratch_dir")"

cp "$bin_dir/VIPDesktop" "$app_bundle/Contents/MacOS/VIPDesktop"
cp "$repo_root/apps/macos/VIPDesktop/Resources/Info.plist" "$app_bundle/Contents/Info.plist"
printf 'APPL????' > "$app_bundle/Contents/PkgInfo"
```

`Info.plist` sets `CFBundleIdentifier` to `org.centaurioun.vip.local-discovery` and `LSMinimumSystemVersion` to `14.0`.

### 2.2 Isolated Launch Flags

`VIPDesktop` parses startup flags in `DiscoveryModel.init` (`apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift`):

- **Core bridge (`CoreBridgeStartupConfiguration.parse`):**
  - `--python-path <interpreter>`
  - `--project-root <repo_root>`
  - `--manifest-path <multi_source_manifest.json>`
  - `--index-root <index_root>`
  - `--source-manifest-json <path>` (repeatable)
  - `--allowed-inventory-root <dir>`
  - `--expected-attestation-sha256 <64-hex>`
  - Optional: `--model-profile-json <path>`, `--hybrid-config-json <path>`, `--video-config-json <path>`
- **Media presentation (`MediaPresentationStartupConfiguration.parse`, optional pair):**
  - `--media-presentation-config <path>`
  - `--expected-media-presentation-config-sha256 <64-hex>`
- **Personal Local Library (`PersonalLocalLibrarySearchStartupConfiguration.parse`, all 6 required together when enabled):**
  - `--personal-local-library-search-authorization-record <path>`
  - `--expected-personal-local-library-search-authorization-sha256 <64-hex>`
  - `--personal-local-library-model-root <dir>`
  - `--personal-local-library-model-revision <rev>`
  - `--personal-local-library-weights-sha256 <64-hex>`
  - `--personal-local-library-processor-digest <digest>`

When launching the child bridge, `makeBridgeLaunchConfiguration` invokes `<pythonPath> -m vip_fvs.bridge` with `--manifest`, `--index-root`, `--collections-db <index_root>/collections.sqlite3`, `--source-playback-policy <index_root>/source-playback-policy.json`, `--preview-cache-root <index_root>/preview-cache`, `--attribute-verified-occurrences`, and `--fake-embedder` (unless `BridgeStartupSettings` specifies `--real-eg2-*` fields).

Pass `-ApplePersistenceIgnoreState YES` so AppKit window-restoration state is not carried across isolated runs:

```sh
"$app_bundle/Contents/MacOS/VIPDesktop" \
  -ApplePersistenceIgnoreState YES \
  --python-path /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python \
  --project-root "$repo_root" \
  --manifest-path "$index_work/manifest.json" \
  --index-root "$index_work/index" \
  --source-manifest-json "$index_work/source-manifest.json" \
  --allowed-inventory-root "$allowed_root" \
  --expected-attestation-sha256 "$attestation_sha256" \
  --personal-local-library-search-authorization-record "$lib_state/auth.json" \
  --expected-personal-local-library-search-authorization-sha256 "$auth_sha256" \
  --personal-local-library-model-root "$model_root" \
  --personal-local-library-model-revision "$model_rev" \
  --personal-local-library-weights-sha256 "$weights_sha256" \
  --personal-local-library-processor-digest "$processor_digest"
```

---

## 3. Sample Library Lifecycle & Reopen

1. **A22 Admission & Build (`ordinary_v2_build` / `cli_personal_local_library.py`):**
   - Prepared, digest-pinned member inputs are built into `<state_root>` via `ordinary_v2_build` or `python -m vip_fvs.cli_personal_local_library`:
     - `batch-consent --proposal-record <proposal.json> --proposal-sha256 <64-hex> --output <grant.json>` records one-time explicit operator confirmation (`vip.personal-local.batch-proposal.v1` -> `PersonalLocalBatchGrant`).
     - `batch-run --grant-record <grant.json> --grant-sha256 <64-hex> --members-manifest <members.json> --members-sha256 <64-hex>` (or `publish --state-root <state_root> --members-manifest <inputs.json>`) validates member `startup.json`, `completion.json`, `reservation.json`, and `vectors.f32` artifacts and writes one immutable, write-once library snapshot (`snapshot_sha256` and `compatibility_sha256`).
2. **Fresh-Process `inspect` / `preview` (read-only verification):**
   ```sh
   PYTHONDONTWRITEBYTECODE=1 \
   PYTHONPATH="$repo_root/src:$repo_root/experiments" \
   "$python_bin" -m vip_fvs.cli_personal_local_library inspect \
     --state-root "$state_root" \
     --snapshot-sha256 "$snapshot_sha256"
   ```
   Verifies the published snapshot and exact member digests in a clean process without opening or mutating a search session. (`preview` emits the same public membership and retention view prior to authorization consumption.)
3. **One-Time Session Initialization vs. Fresh-Process Reopen (`query` without `--initialize`):**
   - Run `query ... --initialize` **once** to consume a new stable `PersonalLocalLibrarySearchSessionAuthorization` and create `<state_root>/library-search-sessions-v1/<session_id>/` (`authorization.json`, `ledger.jsonl`, `session.lock`).
   - On every subsequent CLI query, `VIPDesktop` launch, or `vip_fvs.mcp_server` startup, omit `--initialize` so `open_existing_authorized_library_session` reopens the existing session and published snapshot:
     ```sh
     TMPDIR="$isolated_tmp" \
     PYTHONDONTWRITEBYTECODE=1 \
     HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONNOUSERSITE=1 \
     PYTHONPATH="$repo_root/src:$repo_root/experiments" \
     "$python_bin" -m vip_fvs.cli_personal_local_library query \
       --state-root "$state_root" \
       --snapshot-sha256 "$snapshot_sha256" \
       --authorization-record "$auth_json" \
       --authorization-sha256 "$auth_sha256" \
       --query "sahnenin ortasında piruet" \
       --top-k 10 \
       --model-root "$model_root" \
       --direct-modality-identity "$identity_json" \
       --processor-digest "$processor_digest" \
       --model-revision "$model_rev" \
       --weights-sha256 "$weights_sha256"
     ```
   - **Zero rebuilds on reopen:** Reopening reads only the already-published snapshot and `vectors.f32` member shards; source videos are never re-encoded on reopen or query.
   - **One query-encoder entry per query execution:** Each authorized query execution claims `constructor_entries=1` (ledger `CONSTRUCTOR_CLAIMED` -> `CONSTRUCTOR_COMPLETED` -> `OUTCOME`) inside `PersonalLocalLibrarySearchExecutor.execute` to encode the text query and score against persisted vectors.

---

## 4. Independent Local Stdio MCP Operation

`vip_fvs.mcp_server` runs directly over single-peer stdio with `VIPDesktop.app` closed; it shares the same core handlers (`build_product_handlers`) and reopen-only library transport (`open_personal_local_library_search_from_transport_args`) as `vip_fvs.bridge`.

### 4.1 Generated Smoke Launch (`--fake-embedder`)

```sh
PYTHONDONTWRITEBYTECODE=1 \
PYTHONNOUSERSITE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
PYTHONPATH="$repo_root/src:$repo_root/experiments" \
/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m vip_fvs.mcp_server \
  --manifest "$index_work/manifest.json" \
  --index-root "$index_work/index" \
  --fake-embedder \
  --personal-local-library-search-authorization-record "$lib_state/auth.json" \
  --expected-personal-local-library-search-authorization-sha256 "$auth_sha256" \
  --personal-local-library-model-root "$model_root" \
  --personal-local-library-model-revision "$model_rev" \
  --personal-local-library-weights-sha256 "$weights_sha256" \
  --personal-local-library-processor-digest "$processor_digest"
```

- **Mutually exclusive runtime modes:** `--fake-embedder` and `--real-eg2-model-root` / `--real-eg2-receipt-json` / `--expected-real-eg2-receipt-sha256` cannot be combined (`FAKE_AND_REAL_EG2_MODE_AMBIGUOUS`), and `--real-eg2-*` cannot be combined with `--model-profile-json` or `--local-v2-selected`.
- **Cross-environment note (real EG2 over MCP — `VIP-RUL-363-ENV-01` COMPLETE & VERIFIED):** The shared `.venv` has `mcp==2.3.0` but no `transformers`/`sentence-transformers`, and the protected EG2 runtime venv has `transformers`/`sentence-transformers` but no `mcp`. Under `VIP-RUL-363-ENV-01`, serialized `ENV_ADMIN` built and verified the isolated offline environment `/Users/yusuf/VIP-Workspace/environments/vip-eg2-v2-mcp-py313` (CPython `3.13.18` `arm64`, offline `0` network bytes, `65` packages = `49` EG2 v2 + `16` MCP-only; `uv pip check` **PASS**; model-free MCP stdio smoke **PASS**; existing `.venv` and protected EG2 runtime unchanged; manifest `fce1fe2e...`, lock `1615810a...`). Real-EG2 `E21` serving uses this environment once `VIP-RUL-372` serving-seam design review and TW3 (`A22`/`B23`) sample generation complete.

### 4.2 Registered Tools & Direct Local Fallback

Core tools registered on startup (`src/vip_fvs/mcp_server.py`, `src/vip_fvs/mcp_tools.py`):

| Tool | Availability | Purpose |
|---|---|---|
| `search` | Always | Direct local semantic search (`metadata_filter` supported). |
| `search_intelligence` | Always | Bounded deterministic terminology expansion + RRF over local index (`discover_with_terminology`). |
| `similarity` | Always | `MOMENT` or `VIDEO` similarity from a session `candidate_ref`. |
| `candidate_detail` | Always | Resolve session `candidate_ref` metadata/provenance. |
| `search_hybrid` | Always (returns `HYBRID_SEARCH_UNCONFIGURED` unless point snapshot configured) | Hybrid dense + FTS5 lexical POINT search. |
| `search_personal_local_library` | Registered when all 6 `--personal-local-library-*` flags are supplied | Reopen-only search across the authorized Personal Local library snapshot. |

Additional tools registered only when their startup flags are supplied: `search_personal_local`, `search_video`, `search_video_v2`, `search_by_image`, `search_by_video` (single-peer stdio only), and `inspect_visual_evidence`.

**Local direct fallback:** `search`, `search_intelligence`, and `search_personal_local_library` operate completely locally with `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`. When external AI query rewriting or network assistance is unavailable, direct local search and deterministic terminology expansion remain operational.

### 4.3 Clean EOF Shutdown

Closing the client's write pipe (sending EOF on stdin) terminates `stdio_server()`, runs the server `lifespan` cleanup and `main()` `finally:` block, closes `local_v2_session`, `personal_local_search_session`, and `personal_local_library_search_session`, and exits with status `0` (startup configuration failures write `MCP_SERVER_STARTUP_FAILED` to stderr and exit `2`).

---

## 5. Custody, Offline Boundary, & Safe Rollback

- **Immutable originals:** `/Users/yusuf/Movies/ballet-samples` (currently 8 `.mp4` files on disk) is strictly read-only. Never modify, rename, move, transcode in place, or delete original media files.
- **Isolated state & output roots:** Keep `index_root`, `state_root`, `collections.sqlite3`, `source-playback-policy.json`, `preview-cache/`, and `library-search-sessions-v1/` outside the Git repository and outside `/Users/yusuf/Movies/ballet-samples`.
  - `vip_fvs.bridge` requires `--collections-db` to be a regular non-symlink file inside `--index-root`, and re-reads `--source-playback-policy` (`expected_egress_manifest_digest` and `decisions`) on each playback request.
  - `VIPDesktop` does not embed media; original playback seeks the immutable source only when allowed by `source-playback-policy.json`.
- **Offline enforcement:**
  - `makeBridgeLaunchConfiguration` injects `PYTHONNOUSERSITE=1`, `HF_HUB_OFFLINE=1`, and `TRANSFORMERS_OFFLINE=1`.
  - `load_controlled_local_eg2_runtime` fails closed (`EG2_OFFLINE_ENV_REQUIRED`) unless both `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1` are set, and constructs `SentenceTransformer(..., local_files_only=True)`.
  - Pass `PYTHONDONTWRITEBYTECODE=1` for engineering invocations so worktrees stay clean.
- **Safe rollback & recovery:**
  1. Stop running `VIPDesktop`, `vip_fvs.mcp_server`, and `vip_fvs.bridge` processes (send EOF to stdio servers first so session descriptors close cleanly).
  2. Never touch `/Users/yusuf/Movies/ballet-samples`, `/Users/yusuf/VIP-Workspace/runtime/`, or `/Users/yusuf/.cache/{uv,huggingface}`.
  3. Preserve operator `collections.sqlite3` if rolling back a `VIPDesktop.app` bundle or scratch build; swap only the out-of-tree `<bundle-dir>/VIPDesktop.app` or `<scratch>` directory.
  4. If resetting a synthetic test fixture, delete only that test's temporary `<index_root>`, `<state_root>`, or `$isolated_tmp` directory.

---

## 6. Current Authority Gates (Honest Scope)

| Scope | Current Status | Blocking Gate / Condition |
|---|---|---|
| Generated `--fake-embedder` (`VIPDesktop` + `vip_fvs.bridge` + `vip_fvs.mcp_server` + unit/integration suites) | **Verified within generated scope** | Synthetic fixtures and `--fake-embedder` only; does not establish real model weights, MPS inference, or real-media retrieval quality. |
| Real EG2 weights / MPS physical synthetic qualification (`B12`) | **CLOSED / PASSED (`VIP-RUL-370` `B12_OPERATIONAL_06_SYNTHETIC_QUALIFICATION_PASS` -> `VIP-RUL-371` `B12_RECEIPT_ACCEPTED`)** | Completed on C1-H target `d8cf5ab9849d2e6b8a0f0f616d303eb7babd52bb` (tree `1a8f3e77...`) under `b12-rul363-operational-06`: `direct-modality-v2`, MPS `bfloat16`, `constructor_entry_count=1`/`completion=1`, text `[1, 768]` & image `[2, 768]` finite unit-norm embeddings, Peak RSS `1.126 GiB` (< `4 GiB`), Peak MPS `2.482 GiB` (< `6 GiB`), `10.136 s` supervisor / `10.646 s` observer (`returncode=0`), `DETACHED_VERIFIED`, `0` survivors, all 4 IPv4/IPv6 probes `DENIED_BY_POLICY`; receipt formally accepted under `VIP-RUL-371` (`B12_RECEIPT_ACCEPTED`). |
| Deployment operational trust root (`BUILD`, `OUTPUT_ATTESTATION`, `RETRIEVAL`) & real-sample builds (`A22`/`B23`/`D24`/`F22`) | **Operational Trust INSTALLED & VERIFIED (`VIP-RUL-372` `TRUST_VERIFICATION_RECEIPT_ACCEPTED`); A22/B23 RELEASE PENDING** | `/Library/Application Support/Centaurioun/VIP/SourceAuthorityHelper`, `owner-key-pin.json`, root-owned `operational-trust.json` (`1153` B, `root:wheel` `0644`, SHA-256 `2bb3163f...`), and `operational-trust.sha256` (`65` B, `root:wheel` `0644`) are installed and verified live (`operational-trust-live-verification-receipt.json`, SHA-256 `090f6703...`, PASS in both `.venv` and `vip-eg2-v2-mcp-py313`, fresh C11 8/8 exact match). Under `VIP-RUL-372` Decision 2 (`PILOT_STRICT_AUTHORITY_SELECTED / A22_RELEASE_PENDING`), real-sample execution awaits compatibility/Batch-1/serving-seam design review -> A22 operational release -> Owner Batch 1 Secure Enclave signing. |
| Real EG2 over MCP (`E21`) | **GATED (`VIP-RUL-363-ENV-01` COMPLETE; awaiting `VIP-RUL-372` Decision 3 + TW3 `A22`/`B23`)** | `VIP-RUL-363-ENV-01` **COMPLETE & VERIFIED**: `/Users/yusuf/VIP-Workspace/environments/vip-eg2-v2-mcp-py313` (CPython `3.13.18` `arm64`, offline `0` network bytes, `65` packages = `49` EG2 v2 + `16` MCP-only, `uv pip check` PASS, model-free MCP stdio smoke PASS, `.venv` and protected EG2 runtime unchanged; manifest `fce1fe2e...`, lock `1615810a...`). TW2 (`B12`) is **CLOSED / PASSED** and Operational Trust is **INSTALLED & VERIFIED**; real-EG2 `E21` serving awaits `VIP-RUL-372` Decision 3 (`SERVING_SEAM_DESIGN_APPROVED / CODE_CHANGE_PENDING_DESIGN_REVIEW`) and TW3 (`VIP-RUL-372` compatibility/Batch-1 design review -> A22 operational release -> Owner Batch 1 Secure Enclave signing). |
| Comparative retrieval study & release acceptance (`C23` -> `C24` -> `F24`) | **`BLOCKED_HUMAN_EVIDENCE` (non-blocking for first usable local sample slice)** | Requires two independent qualified human judges (`C23`) before `C24` analysis and `F24` full acceptance decision. |
