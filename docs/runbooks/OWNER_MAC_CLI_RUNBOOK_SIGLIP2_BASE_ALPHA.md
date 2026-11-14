# SigLIP2 Base Single-Video Alpha: Owner Mac CLI Runbook

**Campaign ID:** `SIGLIP2_BASE_SINGLE_VIDEO_ALPHA_20261114`  
**Target Video:** `/Users/yusuf/Movies/kolaj-1-uzun.mp4` (SHA-256 `3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139`)  
**Target Model:** `google/siglip2-base-patch16-224` (Weights SHA-256 `612923381c76ec5a9bed335d1c48827e3f2e506ac31b044b63b2031fadee6a0b`)  
**Governing Authority:** `ODR-20261114-SIGLIP2-BASE-ALPHA-01`  
**Pilot Authorization:** `docs/authorizations/pilot-auth-siglip2-base-alpha-20261114-01.json` (Digest `93a526ac66d64021b77bff9c5d1928a905d4cb1d984ce94b019559002e94e8a8`)  
**Execution Environment:** Isolated `.venv` (Python 3.14.9, PyTorch MPS acceleration, offline only, no external network)  

---

## Step 0: Environment Activation & Baseline Verification

Open a Terminal on your Mac, navigate to the campaign worktree, and activate the isolated virtual environment:

```bash
cd /Users/yusuf/.gemini/antigravity/worktrees/video-intelligence-pipeline/siglip2_alpha_campaign
source .venv/bin/activate
export PYTHONPATH=.:src:experiments
```

Verify that the source video exists, is immutable, and matches the expected size and SHA-256 hash:

```bash
stat -f "%z bytes, %N" /Users/yusuf/Movies/kolaj-1-uzun.mp4 && shasum -a 256 /Users/yusuf/Movies/kolaj-1-uzun.mp4
```

**Expected Output:**
```
841521389 bytes, /Users/yusuf/Movies/kolaj-1-uzun.mp4
3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139  /Users/yusuf/Movies/kolaj-1-uzun.mp4
```

---

## Step 1: Offline Asset Verification

Verify that the local SigLIP2 Base model and its 6 processor assets (`tokenizer.model`, `config.json`, `preprocessor_config.json`, `special_tokens_map.json`, `tokenizer.json`, `tokenizer_config.json`) are complete, offline, and match their pinned cryptographic digests:

```bash
python3 -c "
from pathlib import Path
from persistent_local_index.model_space import SIGLIP2_BASE_PROCESSOR_ASSETS
from persistent_local_index.local_model import LocalModelSpec, validate_local_model

model_root = Path('/Users/yusuf/Library/Application Support/VideoIntelligencePipeline/models/siglip2-base-patch16-224/75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2')
spec = LocalModelSpec(
    model_root=model_root,
    weights_sha256='612923381c76ec5a9bed335d1c48827e3f2e506ac31b044b63b2031fadee6a0b',
    processor_digest='81f8419440703cf4e84d4a4e32079c8a3cc756c6ba9aeec1faa1fa4222b09011',
    frozen_revision='75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2',
    processor_assets=SIGLIP2_BASE_PROCESSOR_ASSETS,
)
res = validate_local_model(spec)
print('VALIDATION_SUCCESS:', res)
"
```

**Expected Output:**
```
VALIDATION_SUCCESS: ('612923381c76ec5a9bed335d1c48827e3f2e506ac31b044b63b2031fadee6a0b', '81f8419440703cf4e84d4a4e32079c8a3cc756c6ba9aeec1faa1fa4222b09011', '75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2')
```

Alternatively, run the offline asset and behavioral unit test suite:

```bash
pytest -v \
  experiments/persistent_local_index/tests/test_model_space.py \
  experiments/persistent_local_index/tests/test_local_model.py \
  -k "on_real_checkpoint"
```
**Expected Outcome:** `2 passed in ~0.6s`.

---

## Step 2: Cold Index Execution (`index-local`)

Execute cold indexing of the authorized video using authentic SigLIP2 Base on Apple Silicon `mps`:

```bash
python3 -m vip_fvs.cli index-local \
  --source /Users/yusuf/Movies/kolaj-1-uzun.mp4 \
  --pilot-authorization docs/authorizations/pilot-auth-siglip2-base-alpha-20261114-01.json \
  --model-root "/Users/yusuf/Library/Application Support/VideoIntelligencePipeline/models/siglip2-base-patch16-224/75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2" \
  --model-revision "75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2" \
  --weights-sha256 "612923381c76ec5a9bed335d1c48827e3f2e506ac31b044b63b2031fadee6a0b" \
  --index-root /Users/yusuf/.local/share/video-intelligence-pipeline/alpha/siglip2-base-kolaj-1-uzun/index \
  --output-root /Users/yusuf/.local/share/video-intelligence-pipeline/alpha/siglip2-base-kolaj-1-uzun/output \
  --source-snapshot-root /Users/yusuf/.local/share/video-intelligence-pipeline/alpha/siglip2-base-kolaj-1-uzun/snapshots \
  --max-source-bytes 1000000000 \
  --max-store-bytes 2000000000 \
  --device mps
```

**Expected Output:**
```json
{
  "failed": 0,
  "generation_id": "83d78495c6b435e5045619f2b7266b50555892a502666d0574154976ca1deeee",
  "indexed": 1,
  "operation": "index-local",
  "reused": 0,
  "runtime": {
    "fake": false,
    "runtime_identity": "google/siglip2-base-patch16-224"
  },
  "runtime_mode": "real",
  "skipped": 0,
  "source_locator": "/Users/yusuf/Movies/kolaj-1-uzun.mp4",
  "space_id": "30d4979b100c6aca2251b37bca9e535bb854a1ab1cc586586f73b44f12e81cf3"
}
```

> **Note on Idempotency:** If `index-local` is executed again against an already populated generation directory, the pipeline detects the complete existing generation and safely reports `"indexed": 0, "skipped": 1` instead of `"indexed": 1, "skipped": 0`.

---

## Step 3: Process Exit Verification

Verify that the indexing process completely exited with return code 0, holds zero file locks, left no lingering daemons, and satisfies storage geometry:

```bash
# 1. Verify return code was 0
echo "Exit code: $?"

# 2. Confirm no CLI or model processes are running in background
pgrep -fl "vip_fvs.cli" || echo "NO_BACKGROUND_CLI_RUNNING"

# 3. Confirm writer lock was cleanly released
INDEX_GEN="/Users/yusuf/.local/share/video-intelligence-pipeline/alpha/siglip2-base-kolaj-1-uzun/index/generations/83d78495c6b435e5045619f2b7266b50555892a502666d0574154976ca1deeee"
lsof "$INDEX_GEN/writer.lock" || echo "WRITER_LOCK_IS_FREE"

# 4. Verify vector geometry and SQLite state
python3 -c "
import sqlite3, os
conn = sqlite3.connect('$INDEX_GEN/index.sqlite')
rows, bytes_count = conn.execute('SELECT committed_row_count, committed_vector_bytes FROM generation_state').fetchone()
file_size = os.path.getsize('$INDEX_GEN/vectors.f32')
assert rows == 59
assert bytes_count == 181248
assert file_size == 181248
assert bytes_count == rows * 768 * 4
print('STORAGE_AND_GEOMETRY_VERIFIED: rows=59 bytes=181248')
"
```

**Expected Output:**
```
NO_BACKGROUND_CLI_RUNNING
WRITER_LOCK_IS_FREE
STORAGE_AND_GEOMETRY_VERIFIED: rows=59 bytes=181248
```

---

## Step 4: Fresh-Process Query Execution (`query-local`)

Execute natural language queries from a completely fresh process without video decode or re-embedding:

```bash
python3 -m vip_fvs.cli query-local \
  --index-root /Users/yusuf/.local/share/video-intelligence-pipeline/alpha/siglip2-base-kolaj-1-uzun/index \
  --pilot-authorization docs/authorizations/pilot-auth-siglip2-base-alpha-20261114-01.json \
  --device mps \
  --query "a line of ballet students standing in a dance studio" \
  --top-k 5
```

**Expected Output:**
```json
{
  "generation_id": "83d78495c6b435e5045619f2b7266b50555892a502666d0574154976ca1deeee",
  "hits": [
    {
      "pts": 124230,
      "query": "a line of ballet students standing in a dance studio",
      "rank": 1,
      "row_id": 46,
      "score": 0.06715881079435349,
      "source_path": "/Users/yusuf/.local/share/video-intelligence-pipeline/alpha/siglip2-base-kolaj-1-uzun/snapshots/snapshots/52ad2f764f374fa187760371ce6dea77/source.mp4",
      "source_sha256": "3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139",
      "stream_index": 0,
      "thumbnail_path": "thumbs/46.jpg",
      "thumbnail_status": "PRESENT",
      "timebase_den": 600,
      "timebase_num": 1,
      "timestamp_human": "00:03:27.050"
    },
    {
      "pts": 156630,
      "query": "a line of ballet students standing in a dance studio",
      "rank": 2,
      "row_id": 58,
      "score": 0.05603885278105736,
      "source_path": "/Users/yusuf/.local/share/video-intelligence-pipeline/alpha/siglip2-base-kolaj-1-uzun/snapshots/snapshots/52ad2f764f374fa187760371ce6dea77/source.mp4",
      "source_sha256": "3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139",
      "stream_index": 0,
      "thumbnail_path": "thumbs/58.jpg",
      "thumbnail_status": "PRESENT",
      "timebase_den": 600,
      "timebase_num": 1,
      "timestamp_human": "00:04:21.050"
    },
    {
      "pts": 116130,
      "query": "a line of ballet students standing in a dance studio",
      "rank": 3,
      "row_id": 43,
      "score": 0.05516322702169418,
      "source_path": "/Users/yusuf/.local/share/video-intelligence-pipeline/alpha/siglip2-base-kolaj-1-uzun/snapshots/snapshots/52ad2f764f374fa187760371ce6dea77/source.mp4",
      "source_sha256": "3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139",
      "stream_index": 0,
      "thumbnail_path": "thumbs/43.jpg",
      "thumbnail_status": "PRESENT",
      "timebase_den": 600,
      "timebase_num": 1,
      "timestamp_human": "00:03:13.550"
    },
    {
      "pts": 105330,
      "query": "a line of ballet students standing in a dance studio",
      "rank": 4,
      "row_id": 39,
      "score": 0.05271919071674347,
      "source_path": "/Users/yusuf/.local/share/video-intelligence-pipeline/alpha/siglip2-base-kolaj-1-uzun/snapshots/snapshots/52ad2f764f374fa187760371ce6dea77/source.mp4",
      "source_sha256": "3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139",
      "stream_index": 0,
      "thumbnail_path": "thumbs/39.jpg",
      "thumbnail_status": "PRESENT",
      "timebase_den": 600,
      "timebase_num": 1,
      "timestamp_human": "00:02:55.550"
    },
    {
      "pts": 153930,
      "query": "a line of ballet students standing in a dance studio",
      "rank": 5,
      "row_id": 57,
      "score": 0.051103733479976654,
      "source_path": "/Users/yusuf/.local/share/video-intelligence-pipeline/alpha/siglip2-base-kolaj-1-uzun/snapshots/snapshots/52ad2f764f374fa187760371ce6dea77/source.mp4",
      "source_sha256": "3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139",
      "stream_index": 0,
      "thumbnail_path": "thumbs/57.jpg",
      "thumbnail_status": "PRESENT",
      "timebase_den": 600,
      "timebase_num": 1,
      "timestamp_human": "00:04:16.550"
    }
  ],
  "operation": "query-local",
  "query_count": 1,
  "runtime": {
    "fake": false,
    "runtime_identity": "google/siglip2-base-patch16-224"
  },
  "runtime_mode": "real",
  "space_id": "30d4979b100c6aca2251b37bca9e535bb854a1ab1cc586586f73b44f12e81cf3"
}
```

### Query Latency & Integrity Verification Note

- **Cold Process Query Latency**: ~6.3s to 6.4s total elapsed time. This is due to defense-in-depth security passes where the 1.43GB weights file (`model.safetensors`) is SHA-256 hashed sequentially across model discovery, session open, and profile checks (totaling ~8.6GB of SHA-256 data hashed across the checks) to guarantee TOCTOU safety and fail-closed integrity offline.
- **Warm Model / Retrieval Latency**: Once loaded in memory, text embedding requires only 7–11ms, and exact vector dot-product ranking across all 59 samples takes < 0.05ms (total warm retrieval latency < 12ms).
- **Zero Video Decode / Re-embedding**: The query process touches only `vectors.f32` and SQLite; the source video `/Users/yusuf/Movies/kolaj-1-uzun.mp4` is never opened, decoded, or transcoded during search.

Query for classical dancers practicing at the barre:

```bash
python3 -m vip_fvs.cli query-local \
  --index-root /Users/yusuf/.local/share/video-intelligence-pipeline/alpha/siglip2-base-kolaj-1-uzun/index \
  --pilot-authorization docs/authorizations/pilot-auth-siglip2-base-alpha-20261114-01.json \
  --device mps \
  --query "close up of classical dancers practicing at the barre" \
  --top-k 5
```

Verify that the query executed without touching or decoding the source video:

```bash
shasum -a 256 /Users/yusuf/Movies/kolaj-1-uzun.mp4
# Confirms SHA-256 remains: 3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139
```

---

## Step 5: Generated Reports and Thumbnails Location

Inspect all persisted artifacts generated by the campaign:

```bash
INDEX_GEN="/Users/yusuf/.local/share/video-intelligence-pipeline/alpha/siglip2-base-kolaj-1-uzun/index/generations/83d78495c6b435e5045619f2b7266b50555892a502666d0574154976ca1deeee"

# 1. Keyframe thumbnails (0.jpg through 58.jpg)
ls -la "$INDEX_GEN/thumbs/"

# 2. SQLite metadata database
sqlite3 "$INDEX_GEN/index.sqlite" "SELECT row_id, pts, pts_time, timestamp_human, thumbnail_relpath FROM samples LIMIT 5;"

# 3. Flat binary vector file (181,248 bytes)
ls -la "$INDEX_GEN/vectors.f32"

# 4. Source snapshot evidence
ls -la /Users/yusuf/.local/share/video-intelligence-pipeline/alpha/siglip2-base-kolaj-1-uzun/snapshots/snapshots/52ad2f764f374fa187760371ce6dea77/

# 5. Milestone 5 Known Moment Receipt
cat docs/receipts/alpha-known-moment-receipt-20261114.json | grep -E "acceptance_verdict|committed_row_count|committed_vector_bytes"

# 6. Milestone 6 Whole-Candidate Acceptance Receipt
cat docs/receipts/alpha-candidate-acceptance-receipt-20261114.json | grep -E "acceptance_verdict|candidate_commit_sha"
```

---

## Step 6: Negative Refusal Verification (Fail-Closed Guarantees)

Demonstrate that unauthorized, expired, tampered, or mismatched requests fail closed with exit code 1 prior to model loading or media decoding:

### 1. Tampered Authorization (Record Digest Mismatch)
```bash
python3 -c "
import json, tempfile, subprocess, sys
with open('docs/authorizations/pilot-auth-siglip2-base-alpha-20261114-01.json') as f:
    d = json.load(f)
d['expires_at'] = '2099-01-01T00:00:00Z'
with tempfile.NamedTemporaryFile('w', suffix='.json') as tmp:
    json.dump(d, tmp)
    tmp.flush()
    res = subprocess.run([
        sys.executable, '-m', 'vip_fvs.cli', 'query-local',
        '--index-root', '/Users/yusuf/.local/share/video-intelligence-pipeline/alpha/siglip2-base-kolaj-1-uzun/index',
        '--pilot-authorization', tmp.name,
        '--query', 'ballet'
    ], capture_output=True, text=True)
    print('EXIT:', res.returncode)
    print('OUTPUT:', res.stdout.strip())
"
```
**Expected Output:**
```
EXIT: 1
OUTPUT: {"command": "query-local", "error": "INDEX_LOCAL_AUTHORIZATION_INVALID:PILOT_AUTHORIZATION_RECORD_DIGEST_MISMATCH", "error_code": "PRODUCT_COMMAND_FAILED", "error_type": "ValueError"}
```

### 2. Expired Authorization
```bash
python3 -c "
import json, tempfile, subprocess, sys, hashlib
with open('docs/authorizations/pilot-auth-siglip2-base-alpha-20261114-01.json') as f:
    d = json.load(f)
d['expires_at'] = '2020-01-01T00:00:00Z'
# Recalculate digest to isolate the expiration check (canonical compact separators required)
rec_str = json.dumps({k: v for k, v in d.items() if k != 'record_digest'}, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
d['record_digest'] = hashlib.sha256(rec_str.encode()).hexdigest()
with tempfile.NamedTemporaryFile('w', suffix='.json') as tmp:
    json.dump(d, tmp)
    tmp.flush()
    res = subprocess.run([
        sys.executable, '-m', 'vip_fvs.cli', 'query-local',
        '--index-root', '/Users/yusuf/.local/share/video-intelligence-pipeline/alpha/siglip2-base-kolaj-1-uzun/index',
        '--pilot-authorization', tmp.name,
        '--query', 'ballet'
    ], capture_output=True, text=True)
    print('EXIT:', res.returncode)
    print('OUTPUT:', res.stdout.strip())
"
```
**Expected Output:**
```
EXIT: 1
OUTPUT: {"command": "query-local", "error": "INDEX_LOCAL_AUTHORIZATION_INVALID:PILOT_AUTHORIZATION_EXPIRED", "error_code": "PRODUCT_COMMAND_FAILED", "error_type": "ValueError"}
```

### 3. Missing `tokenizer.model` Processor Asset
```bash
pytest -v experiments/persistent_local_index/tests/test_local_model.py -k "test_validate_local_model_missing_tokenizer_model_fails_closed"
```
**Expected Outcome:** `1 passed in ~0.5s` (validates that missing `tokenizer.model` raises `MODEL_PROCESSOR_ASSET_MISSING:tokenizer.model` fail-closed).

### 4. Automated Subprocess Refusal Test Suite
```bash
pytest -v tests/vip_fvs/integration/test_a05_known_moments_and_pts.py -k "test_query_local_refusals_fail_closed"
```
**Expected Outcome:** `1 passed in ~0.5s` (proves revoked auth, expired auth, missing query stage, and mismatched index root all exit 1 with structured JSON errors).
