# O16: EmbeddingGemma 2 Audio Semantic Retrieval — Bounded Feasibility Experiment Specification & Resource Proposal

**Date:** 2026-12-06  
**Work Package / Lane:** `WP-NT-4` Lane B (`O16` Audio Semantic Retrieval)  
**Document Status:** `DOCS_ONLY_PLANNING_SPEC` (Execution requires separate Owner bounded grant)  
**Active Planning Branch:** `independent_capability_frontier@92788977033515770c58444592dbcc65fde31ae6`  
**Prior Checkpoint Refs (Read-Only):** `embeddinggemma2_multimodal_research@38fb035e7646756b7d41593994852bee3f7256e5`, `dataset_workbench_research@ddc591f7e2179c1b5b81607f2c4796833615b686`

---

## 0. Scope, Authorization Boundary & Epistemic Invariants

### 0.1 Planning-Only & Non-Execution Boundary
This specification defines a bounded, offline, synthetic-audio feasibility experiment for EmbeddingGemma 2 (`google/embeddinggemma-2`) audio embeddings. This planning document authorizes **zero** execution:
- **Prohibited until separate Owner execution grant:** model loading, model inference (`torch` / `transformers` / `sentence_transformers`), dependency installation, real-media decoding, protected archive access, cloud/external AI calls, weight updates (`FT1`/`FT2`), or edits to `src/`, `experiments/`, `tests/`, `experiments/dataset_workbench/`, or `codex/vip07-*` (`src/vip_fvs/*`).
- **Non-duplication:** Does **not** reopen `WP-NT-1A/1B/1C` (`dataset_workbench_research@ddc591f7`), repeat `M0`/`M1`/`FT0`/`M2` Lane B/`P1`/`P2` (`38fb035e`), or duplicate `WP-NT-2` / `WP-NT-3`.

### 0.2 Mandatory Pre-Implementation Base-Branch Reconciliation
Because `independent_capability_frontier@92788977033515770c58444592dbcc65fde31ae6` matches canonical `main` and **does not yet contain** `experiments/eg2_research/` or `experiments/dataset_workbench/`, **no future `O16` Python runner or test implementation may be written directly on `92788977`**. Before writing any `O16` code under `experiments/eg2_research/` or `tests/eg2_research/`:
1. Reconcile the implementation branch cleanly onto `embeddinggemma2_multimodal_research@38fb035e7646756b7d41593994852bee3f7256e5` (or preferably onto `dataset_workbench_research@ddc591f7e2179c1b5b81607f2c4796833615b686`, which strictly contains `38fb035e`) plus the `docs/research/wp-nt-4-capability-frontier-2026-12-06/` commit.
2. Verify `git merge-base --is-ancestor 38fb035e HEAD` (and `ddc591f7` if basing on Workbench), verify a clean working tree, and enforce exclusive file ownership (zero edits to `experiments/dataset_workbench/*`, `src/vip_fvs/*`, `apps/`, or `codex/*`).

### 0.3 Epistemic Discipline & Mandatory Non-Claims
- Keep the five canonical VIP assertion evidence classes strictly distinct: `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, and `EDITORIAL_INFERENCE`.
- Keep `NOT_OBSERVED` strictly as an **availability/status condition**, never an evidence class. Until an authorized `O16` run executes, all EG2 runtime audio behaviors and retrieval metrics remain `NOT_OBSERVED`.
- **Mandatory Non-Claim (Synthetic Audio):** Deterministic synthetic tonal chords, formant-modulated buzzes, click trains, and Poisson burst-noise fixtures test **encoder sensitivity, separability, and runtime stability ONLY**. They **MUST NOT** be claimed to establish real-world music recognition, speech recognition/ASR, applause detection, or performing-arts retrieval accuracy.
- **Mandatory Non-Claim (Timestamps & Non-Editing Scope):** Semantic audio/video window timestamps are discovery candidates only (`CANDIDATE_NOT_EXACT_EVENT`) and are **NEVER** cut or edit boundaries.

---

## 1. Verified Local EG2 Audio Architecture & Selective Encoder Isolation

Verified statically against `<vip-eg2-spike-repo>/models/embeddinggemma-2/{config.json,processor_config.json,preprocessor_config.json,config_sentence_transformers.json,modules.json,README.md}` and installed `transformers 5.24.1` / `sentence_transformers 6.3.0` (`embedding_gemma2/{configuration,modeling,processing}_embedding_gemma2.py`, `gemma4/{configuration,feature_extraction}_gemma4.py`, `audio_utils.py`):

### 1.1 Audio Tower & Backbone Parameters (`config.json`)
| Component | Parameter / Field | Verified Local Value | Notes / Source |
|---|---|---|---|
| Model wrapper | `architectures` / `model_type` | `EmbeddingGemma2Model` / `embedding_gemma2` | `config.json` (total `740M`: `270M` text + `170M` vision + `300M` audio) |
| Audio encoder | `audio_config.model_type` | `gemma4_audio` (`300M` params) | `config.json`, `Gemma4AudioConfig` |
| Audio transformer depth/width | `num_hidden_layers` / `hidden_size` / `num_attention_heads` | `12` / `1024` / `8` | `config.json`; `hidden_act="silu"`, `rms_norm_eps=1e-06` |
| Audio projection & conv | `output_proj_dims` / `subsampling_conv_channels` / `conv_kernel_size` | `1536` / `[128, 32]` / `5` | `config.json`; `residual_weight=0.5`, `use_clipped_linears=true` |
| Chunked local attention | `attention_chunk_size` / `attention_context_left` / `attention_context_right` | `12` / `13` / `0` | Causal/left-context conformer blocks (`attention_logit_cap=50.0`, `attention_invalid_logits_value=-1e9`) |
| Audio special tokens | `boa_token_id` / `audio_token_id` / `eoa_token_index` | `256000` / `258881` / `258883` | `config.json` (contrast vision: `boi=255999`, `image=258880`, `eoi=258882`, `video=258884`) |
| Shared embedding output | `text_config.embedding_dim` / `dtype` | `768` / `bfloat16` | `modules.json`: `[0: Transformer, 1: Pooling, 2: Normalize]`; `float16` strictly forbidden |
| Prompt registry | `prompts["Retrieval-query"]` / `"Document"` | `"task: search result \| query: "` / `"title: none \| text: "` | `config_sentence_transformers.json`; audio items take **no** prompt prefix (`prompt_name=None`) |

### 1.2 Selective Encoder Loading & `SpaceBinding` Isolation
In `EmbeddingGemma2Model.__init__` (`modeling_embedding_gemma2.py:650-666`), `vision_tower` / `embed_vision` and `audio_tower` / `embed_audio` are instantiated conditionally on `config.vision_config is not None` and `config.audio_config is not None`:

| Loading Mode | `config_kwargs` | Nominal Footprint | Audio Support | Expected Fail-Closed / Isolation Behavior |
|---|---|---|---|---|
| Full multimodal | `{}` | `740M` | Enabled | Reference space for audio, text, image, and video |
| Text + Audio (no vision) | `{"vision_config": None}` | `570M` | Enabled | Drops `vision_tower` & `embed_vision` (`170M` saved); must match `740M` audio/text embeddings within `BF16` tolerance (`<= 1e-4` cosine delta) |
| Text + Vision (no audio) | `{"audio_config": None}` | `440M` | Disabled | `self.audio_tower = None`; calling `get_audio_features` raises `ValueError` (`modeling_embedding_gemma2.py:880-884`) |
| Text only | `{"vision_config": None, "audio_config": None}` | `270M` | Disabled | Drops both audio and vision encoders |

**Mandatory `SpaceBinding` Isolation Contract:**
- `experiments/eg2_research/provenance.py:build_eg2_space` and `eg2_local_inference.py:build_lane_b_space_binding` derive `space_id` via `semantic_space_id(SemanticSpace(...))`.
- Selective `570M` (`vision_config=None`) and full `740M` (`{}`) configurations **MUST NOT share a `space_id`** unless and until parity is verified, and even then should encode `encoder_selection_kwargs` inside `processor_digest` so provenance remains unambiguous.
- **Sequential Single-Model MPS Residency:** Because Apple Silicon uses Unified Memory, `client.release_model()` (triggering `gc.collect()` and `torch.mps.empty_cache()` via `_release_mps_memory()` in `eg2_local_inference.py`) **MUST** be executed before transitioning between `740M` (`{}`), `570M` (`{"vision_config": None}`), and `440M` (`{"audio_config": None}`) model instances so two models never reside concurrently in Unified Memory.
- Note that `<vip-eg2-spike-repo>/src/vip_embed_spike/model.py:load_model` currently calls `SentenceTransformer(str(model_path), device=device, model_kwargs={"torch_dtype": torch_dtype}, local_files_only=True)` without `config_kwargs`; therefore, the `O16` experiment harness (post-base-reconciliation) will instantiate selective loading directly via `SentenceTransformer(..., config_kwargs=..., local_files_only=True)` without modifying `<vip-eg2-spike-repo>`.

---

## 2. Verified Feature Extractor, Processor Length Tension & Package Traps

### 2.1 Critical Audio Duration / Token-Limit Tension (Static Code Audit)
Static inspection reveals **four competing limits** across model config, feature extractor, processor, and model card:

| Source File / Symbol | Configured / Coded Rule | Implied Max Duration (`16 kHz`) | Observed Tension / Risk |
|---|---|---|---|
| `Gemma4AudioFeatureExtractor` (`preprocessor_config.json`, `feature_extraction_gemma4.py:226-280`) | `sampling_rate=16000`, `feature_size=128` (`0..8000 Hz`, `htk`, `mel_floor=0.001`), `frame_length=320` (`20 ms`), `hop_length=160` (`10 ms`), `fft_length=512`, `pad_to_multiple_of=128`, **`max_length=480_000`**, `truncation=True` | **`30.0 s`** (`480_000` samples) | Silently truncates waveforms `> 30.0 s` to `480_000` samples before STFT (`feature_extraction_gemma4.py:273-280`). |
| `processor_config.json` | `audio_ms_per_token=40` (`25 tok/s`), **`audio_seq_length=280`** | **`11.2 s`** (`280 * 40 ms`) | Overrides `EmbeddingGemma2Processor.__init__` default `audio_seq_length=750` (`30.0 s`). |
| `EmbeddingGemma2Processor` (`processing_embedding_gemma2.py:297-300, 383-411`) | `_compute_audio_num_tokens` caps at `min(num_audio_tokens, self.audio_seq_length)` (`280`); **`replace_audio_token`** calls `self.compute_sscp(mask)` **without** clamping to `280` | **Split:** `11.2 s` (`_compute_audio_num_tokens`) vs `30.0 s` (`replace_audio_token` -> ~`750` tokens) | Because `OmniModalProcessorMixin._process_audio` calls `replace_audio_token`, clips `> 11.2 s` and `<= 30.0 s` may emit `> 280` `<|audio|>` tokens while `audio_tower` produces unclipped SSCP frames (`modeling_embedding_gemma2.py:844` checks exact `numel()` match). |
| `README.md` (Model Card line 238) | `25 tokens per second \| ~327 seconds` | **`~327 s`** (`8192 / 25`) | Assumes full `8,192`-token context window, contradicting both `max_length=480_000` (`30.0 s`) and `audio_seq_length=280` (`11.2 s`). |

**Required Empirical Resolution:** Lane B MUST execute an exact **7-point duration sweep** at `16 kHz`:
`{1.0 s (16_000), 5.0 s (80_000), 11.0 s (176_000), 11.2 s (179_200), 15.0 s (240_000), 30.0 s (480_000), 35.0 s (560_000)}`
recording:
1. `input_ids` length, `audio_token_id` (`258881`) count, `boa_token_id` (`256000`) & `eoa_token_index` (`258883`) presence;
2. `input_features.shape`, `input_features_mask.shape`, `int(input_features_mask.sum())`, `processor.compute_sscp(mask)`;
3. Whether `15.0 s` / `30.0 s` encode cleanly with `> 280` tokens (`~375` / `~750`) or raise/truncate at `280`, and whether `35.0 s` silently truncates to `30.0 s` (`480_000` samples) with identical `input_ids_sha256` to a `30.0 s` prefix.

### 2.2 Verified Audio Package Availability Trap (`transformers/audio_utils.py`)
Verified against `<vip-eg2-spike-repo>/.venv/lib/python3.14/site-packages/` and `transformers/audio_utils.py:160-315`:
- **Installed in spike `.venv`:** `soundfile 0.14.0`, `scipy 1.18.1`, `numpy 2.5.5`, `sentence_transformers 6.3.0`, `transformers 5.24.1` (plus stdlib `wave`).
- **ABSENT in spike `.venv`:** `torchcodec`, `soxr`, `librosa`, `torchaudio`, `av`.

Consequences verified from `audio_utils.py:196-304`:
1. **Container files fail closed:** Passing `.mp4`, `.mkv`, `.mov`, `.aac`, `.m4a`, `.webm`, etc. to `model.encode({"audio": path})` hits `TORCHCODEC_ONLY_FILETYPES` (`audio_utils.py:75-97, 269-272`) and raises `RuntimeError`.
2. **Non-`16 kHz` audio files fail closed:** `_load_audio_soundfile` (`audio_utils.py:205-208`) calls `soxr.resample(...)` whenever `src_sampling_rate != 16000`, which fails because `soxr` is absent.
3. **In-memory `np.ndarray` passthrough & silent-rate trap:** `load_audio` (`audio_utils.py:237-238`) returns `audio` immediately when `isinstance(audio, np.ndarray)` without checking or resampling sample rate. Consequently:
   - **Valid `O16` primary path:** Pass **in-memory 1-D contiguous `float32` `np.ndarray` already sampled at `16000 Hz`** (values in `[-1.0, 1.0]`), or **`16000 Hz` mono PCM WAV** files decoded via `soundfile` (`src_sampling_rate == 16000`, bypassing `soxr`).
   - **Silent `8 kHz` array trap:** Passing an `8000 Hz` `np.ndarray` directly via `{"audio": arr}` silently causes `Gemma4AudioFeatureExtractor` to interpret it as `16000 Hz`, halving apparent duration and doubling all frequencies (`2×` time/pitch warp) with **no warning or error**. An explicit probe input (`aud_sr_8khz_trap`) is included to document this failure mode and enforce a `sampling_rate == 16000` assertion in any future audio loader.
4. **Future real-archive container contract:** When future authorized work processes real media containers (`.mp4`/`.mov`/`.m4a`), audio extraction MUST run offline via `/opt/homebrew/bin/ffmpeg` (`9.0.2`, paired with `ffprobe`) using `-vn -acodec pcm_s16le -ar 16000 -ac 1` (or `pcm_f32le`) into a temporary `16000 Hz` mono PCM stream/WAV **before** invoking EG2, without installing `torchcodec` or `soxr`.

---

## 3. Deterministic Synthetic Audio Fixtures (`seed = 20261206`)

All fixtures are generated purely in CPU NumPy/SciPy (`seed = 20261206`, `sample_rate = 16000 Hz`, `1-D` mono `np.float32` bounded to `[-1.0, 1.0]`, zero disk audio bloat — optional single WAV roundtrip check written and cleaned or retained `< 2 MiB` inside output artifact dir). Every waveform is hashed over raw contiguous `float32` bytes (`sha256_digest`) and recorded in `audio_fixtures_manifest.json` alongside `duration_seconds`, `sample_count`, `rms_linear`, `rms_dbfs`, `peak_abs`, and synthesis parameters.

### 3.1 Fixture Inventory (`26` Synthetic Audio Clips + `2` Synthetic Video Clips = `28` Total Synthetic Assets)

| Class | Asset ID | Dur (s) | Exact Deterministic Synthesis Specification | Purpose & Defensibility Boundary |
|---|---|---|---|---|
| **Silence & Noise Floor** | `aud_silence_zero` | `4.0` | `np.zeros(64_000, dtype=np.float32)` (`RMS = 0.0`, `-inf dBFS`) | Tests silence collapse & spurious text similarity |
| | `aud_noise_low` | `4.0` | Zero-mean Gaussian noise scaled to `-60 dBFS` (`RMS = 1e-3`) | Tests near-silent noise floor vs hard zeros (`mel_floor=0.001` sensitivity) |
| | `aud_noise_white` | `4.0` | Zero-mean Gaussian white noise scaled to `-20 dBFS` (`RMS = 0.1`, clipped `[-1, 1]`) | Broadband unpitched non-tonal baseline |
| **Rhythm & Tempo** | `aud_rhythm_60bpm` | `4.0` | Deterministic `1.0 Hz` (`4` beats) Hann-windowed `1000 Hz` click impulses (`15 ms` burst, `RMS ~ 0.1`) | Slow pulse (`60 BPM`) |
| | `aud_rhythm_120bpm` | `4.0` | Deterministic `2.0 Hz` (`8` beats) Hann-windowed `1000 Hz` click impulses (`15 ms` burst) | Medium pulse (`120 BPM`) |
| | `aud_rhythm_120bpm_var` | `4.0` | `120 BPM` click train with `125 ms` phase offset & `0.7×` amplitude (`1100 Hz` carrier) | Audio-to-audio same-tempo reference retrieval |
| | `aud_rhythm_180bpm` | `4.0` | Deterministic `3.0 Hz` (`12` beats) Hann-windowed `1000 Hz` click impulses (`15 ms` burst) | Fast pulse (`180 BPM`) |
| | `aud_meter_3_4` | `4.0` | `120 BPM` (`0.5 s` beat) accented `3/4` pattern (`[1.0, 0.35, 0.35]` cycle) | Tests meter/accent pattern sensitivity (`3/4` vs `4/4`) |
| | `aud_meter_4_4` | `4.0` | `120 BPM` (`0.5 s` beat) accented `4/4` pattern (`[1.0, 0.35, 0.65, 0.35]` cycle) | Tests meter/accent pattern sensitivity (`4/4` vs `3/4`) |
| **Music-Like Tonal** | `aud_tonal_cmaj_sustained` | `4.0` | Additive harmonic triad `C4 (261.63 Hz) + E4 (329.63 Hz) + G4 (392.00 Hz)`, harmonics `1..5` (`1/h` rolloff), `50 ms` fade-in/out | Synthetic consonant major chord (sustained) |
| | `aud_tonal_cmaj_arpeggio` | `4.0` | Staccato `C4–E4–G4–C5` arpeggio (`250 ms` notes, `50 ms` exp decay, harmonics `1..5`) | Same harmonic family (`C major`), distinct temporal articulation |
| | `aud_tonal_amin_sustained` | `4.0` | Additive harmonic triad `A3 (220.00 Hz) + C4 (261.63 Hz) + E4 (329.63 Hz)`, harmonics `1..5` | Synthetic consonant minor chord |
| | `aud_tonal_dissonant` | `4.0` | Inharmonic/dissonant cluster `C4 (261.63 Hz) + C#4 (277.18 Hz) + D4 (293.66 Hz) + F#4 (369.99 Hz)` | Synthetic dissonant tonal contrast |
| **Speech-Like & Applause-Like Controls** | `aud_speech_env_140hz` | `4.0` | `F0 = 140 Hz` harmonic buzz (`1..12` harmonics) shaped by 3 parallel `scipy.signal.butter` bandpass formants (`500 / 1500 / 2500 Hz`) + `3.5 Hz` syllabic raised-cosine AM envelope | **Synthetic envelope control ONLY:** tests syllabic AM sensitivity vs steady drone; NOT real speech recognition |
| | `aud_speech_env_var` | `4.0` | `F0 = 155 Hz` harmonic buzz, same 3-formant filterbank, `3.8 Hz` syllabic AM envelope, shifted phase | Audio-to-audio same-class control |
| | `aud_drone_steady` | `4.0` | `F0 = 140 Hz` harmonic buzz through identical 3-formant filterbank **without** syllabic AM modulation (constant envelope) | Isolates syllabic envelope cue from static spectral envelope |
| | `aud_applause_bursts` | `4.0` | Poisson transient burst process (`30 bursts/s`, `2–8 ms` Hann-windowed broadband `500–6000 Hz` noise bursts, `seed=20261206`) | **Synthetic transient-burst control ONLY:** tests impulsive texture vs steady noise; NOT real applause accuracy |
| | `aud_applause_bursts_var` | `4.0` | Independent Poisson realization (`35 bursts/s`, `seed=20261207`) with identical broadband shaping | Audio-to-audio same-class control |
| **Duration & Sampling Probes** | `aud_dur_01_0s` | `1.0` | `1.0 s` (`16_000` samples) deterministic `120 BPM` click + `C4` tone | Minimum short-clip accounting |
| | `aud_dur_05_0s` | `5.0` | `5.0 s` (`80_000` samples) deterministic `120 BPM` click + `C4` tone (`ACTION` window parity) | `ACTION` duration parity |
| | `aud_dur_11_0s` | `11.0` | `11.0 s` (`176_000` samples) | Just below `audio_seq_length=280` (`11.2 s`) |
| | `aud_dur_11_2s` | `11.2` | `179_200` samples | Exact `280 * 40 ms` cap boundary |
| | `aud_dur_15_0s` | `15.0` | `240_000` samples | Tests whether `15.0 s` runs unclamped (`~375` tok) or clamps/errors at `280` |
| | `aud_dur_30_0s` | `30.0` | `480_000` samples | Exact `Gemma4AudioFeatureExtractor.max_length` boundary |
| | `aud_dur_35_0s` | `35.0` | `560_000` samples (prefix-identical to `aud_dur_30_0s` over `0..30 s`) | Verifies silent truncation at `480_000` (`30.0 s`) |
| **Sampling Trap Control** | `aud_sr_8khz_trap` | `4.0` (`2.0` perceived) | `32_000` samples synthesized for `8000 Hz` (`1000 Hz` tone at `8 kHz` -> sounds `2000 Hz`, `2.0 s` if fed raw as ndarray) | Verifies silent `2×` warp on unresampling raw ndarray + WAV `soxr` absence |

*(Note: `aud_sr_8khz_trap` + `16 kHz` WAV roundtrip check on `aud_tonal_cmaj_sustained` add `2` encodings; `aud_dur_01_0s..35_0s` use deterministic `16 kHz` waveform prefixes so `aud_dur_30_0s` and `aud_dur_35_0s` directly reveal whether embeddings/token counts are identical after `max_length=480_000` truncation.)*

---

## 4. Evaluation Matrix, Measurement Methods & Exact Input Budget

### 4.1 Total `LOCAL_MPS` Input Budget (`46 / 48` Maximum Encodings)
Every `model.encode(...)` call is metered via `LaneBResourceGuard.reserve_inputs(...)` **before** forward execution, and model switches (`740M` -> `570M` -> `440M`) MUST invoke `client.release_model()` + MPS cache release so only one model resides in Unified Memory at a time:

| Phase / Experiment Check | Inputs Encoded | Details |
|---|---|---|
| `P_AUDIO_POOL` (Base synthetic audio pool) | `18` | `3` silence/noise + `6` rhythm/meter + `4` tonal + `5` speech-env/drone/applause-bursts |
| `P_TEXT_QUERIES` (Descriptive acoustic queries) | `8` | `6` queries with `prompt_name="Retrieval-query"` (`"complete silence"`, `"steady white noise static"`, `"fast rhythmic drum beat click train"`, `"piano harmonic major chord music"`, `"human speech talking voice"`, `"crowd applause clapping"`) + `2` `prompt_name=None` controls (`"complete silence"`, `"crowd applause clapping"`) |
| `P_DURATION_SWEEP` (Length & truncation probe) | `7` | `1.0 s`, `5.0 s`, `11.0 s`, `11.2 s`, `15.0 s`, `30.0 s`, `35.0 s` (`+` CPU processor-only inspection of `input_ids`, `input_features`, `mask`, `compute_sscp(mask)`) |
| `P_SAMPLING_CONTROLS` (Array trap + WAV path) | `2` | `aud_sr_8khz_trap` raw ndarray + `aud_tonal_cmaj_sustained` saved & loaded as `16 kHz` mono PCM WAV (`soundfile`) |
| `P_REPEATABILITY` (`3×` `BF16` determinism) | `4` | Re-encode `aud_tonal_cmaj_sustained` and `aud_applause_bursts` `2` extra times each (Pass 1 already in `P_AUDIO_POOL` -> `3` total passes) |
| `P_SELECTIVE_PARITY` (`vision_config=None`) | `4` | Release `740M` via `client.release_model()` + MPS cache flush; load `570M` (`{"vision_config": None}`) and re-encode `aud_tonal_cmaj_sustained`, `aud_speech_env_140hz`, `aud_silence_zero`, and `1` `"Retrieval-query"` text query |
| `P_CROSS_MODAL_VIDEO` (`audio`/`video`/`text` compat) | `2` | `2` deterministic synthetic `8`-frame RGB video clips (`vid_sync_120bpm_flash` & `vid_static_bar`) encoded under `740M` (prior to `release_model()`) to measure `768-D` cross-modal cosine distributions |
| `P_AUDIO_DISABLED_GUARD` (`audio_config=None`) | `1` (guard slot) | Release `570M` via `client.release_model()` + MPS cache flush; load `440M` (`{"audio_config": None}`), reserve `1` guard slot, and verify `get_audio_features` / `encode({"audio": ...})` fails closed with `ValueError` before any audio forward pass |
| **Total Planned / Hard Ceiling** | **`46 / 48`** | `45` active encodings + `1` fail-closed guard slot = `46`, leaving `2` contingency slots under the **`<= 48` cumulative MPS input ceiling** |

### 4.2 Exact Measurement Methods & Receipt Telemetry
1. **Text-to-Audio Retrieval:**
   - Compute cosine similarities between the `6` `Retrieval-query` text embeddings (and `2` `None`-prompt controls) and the `18` `P_AUDIO_POOL` embeddings.
   - Report full `6 × 18` similarity matrix, per-query `P@1`, `MRR`, and top-1 vs runner-up cosine margin, plus `Retrieval-query` vs `prompt_name=None` rank/score deltas.
   - **Strict framing:** Positive text-to-synthetic matches are reported only as **synthetic acoustic-cue alignment (`SYNTHETIC_ONLY`)**, never real-world semantic accuracy.
2. **Audio-to-Audio Reference Retrieval:**
   - Query with `aud_rhythm_120bpm_var` (target: `aud_rhythm_120bpm`), `aud_speech_env_var` (target: `aud_speech_env_140hz`), `aud_applause_bursts_var` (target: `aud_applause_bursts`), and `aud_tonal_cmaj_arpeggio` (target: `aud_tonal_cmaj_sustained`).
   - Measure `P@1`, `MRR`, intra-class vs inter-class cosine margin, and specific discriminability pairs:
     - `60 BPM` vs `120 BPM` vs `180 BPM`; `3/4` vs `4/4`;
     - `C major` vs `A minor` vs `dissonant cluster`;
     - `aud_speech_env_140hz` vs `aud_drone_steady` (syllabic modulation sensitivity);
     - `aud_applause_bursts` vs `aud_noise_white` (transient burst vs steady noise sensitivity).
3. **Silence Collapse & Refusal Control:**
   - Inspect `pre_norm_l2` and finite norm of `aud_silence_zero` and `aud_noise_low`; compute pairwise cosines `cos(aud_silence_zero, aud_noise_low)`, `cos(aud_silence_zero, aud_noise_white)`, and `max_q cos(q_text, aud_silence_zero)`.
   - Define and calibrate a deterministic **pre-encoding RMS / silence energy gate** (e.g., reject/mark `AUDIO_SILENCE_GATED` when `rms_dbfs < -70.0 dBFS` or `peak_abs == 0.0` before calling EG2) so dead silence never enters a future retrieval index as a spurious high-norm match.
4. **Processor Receipt & Duration / Sampling Limits:**
   - Extend `EG2LocalInferenceClient` receipt capture (`_collect_preprocess_receipt` in `eg2_local_inference.py`, post-base-reconciliation) to record: `audio_soft_token_count` (`sum(tid == 258881)`), `boa_present` (`256000 in input_ids`), `eoa_present` (`258883 in input_ids`), `input_features_shape`, `input_features_mask_sum`, `compute_sscp_mask_tokens`, `audio_duration_seconds`, and `rms_dbfs`.
   - Compare `aud_tonal_cmaj_sustained` raw `ndarray` vs `16 kHz` mono WAV via `repeatability_summary` (`max_cosine_distance <= 1e-6` expected since `soundfile` reads exact float32 samples).
   - Compare `aud_sr_8khz_trap` (`32_000` samples fed raw as `ndarray`) against `4.0 s` `16 kHz` `2000 Hz` / `2.0 s` expectations and verify non-`16 kHz` WAV triggers `soxr` absence error as predicted.
5. **Repeatability, Latency & MPS Memory (`eg2_local_inference.py`):**
   - Run `repeatability_summary` (`bitwise_equal`, `max_coordinate_delta`, `max_l2_distance`, `max_cosine_distance`) across 3 passes on `BF16` `LOCAL_MPS`.
   - Record per-clip `wall_clock_seconds` across `1.0 s..35.0 s`, `process_rss_bytes`, `mps_allocated_bytes`, and `mps_driver_bytes`, plus model load time and RSS/MPS footprint delta between `740M` (`{}`) and `570M` (`{"vision_config": None}`).
6. **Selective Encoder Parity & Cross-Modal `768-D` Compatibility:**
   - Measure `repeatability_summary` between `740M` and `570M` (`vision_config=None`) on identical audio & text inputs (`max_cosine_distance <= 1e-4` target).
   - Inspect cosine distribution across `audio-audio`, `audio-text`, `audio-video`, and `video-text` in the `768-D` space (verifying shared `768-D` geometry without claiming cross-modal semantic parity).

---

## 5. Future `SOURCE_PTS` Alignment & `provenance.py` Contract Gap

Before any future real-archive container audio indexing (`O16` Track 2), the following `SOURCE_PTS` and provenance invariants are mandatory:

1. **Exact Rational Stream Alignment (`Fraction` Only):**
   - Audio stream `a:0` (typical timebase `1/48000` or `1/44100`) and video stream `v:0` (typical timebase `1/30`, `1001/30000`, or `1/90000`) have **independent** integer PTS counters and timebases.
   - Alignment between an audio window `[a_start_pts, a_end_pts_exclusive)` and a video window `[v_start_pts, v_end_pts_exclusive)` MUST occur strictly in **exact rational seconds** via `Fraction(pts * timebase_num, timebase_den)` (using `persistent_local_index/search.py:pts_instant` or `src/gate3/rational.py:TimeBase`).
   - **Forbidden:** **NEVER** copy `v:0` integer PTS onto `a:0` or convert timestamps through lossy `float` seconds (`seconds * fps`).
2. **Preserve Visual-Only `SpaceBinding` Invariance:**
   - Keep `load_audio_from_video=False` in all existing visual `CONTEXT`/`ACTION`/`FINE` video encoders (`vip_embed_spike/model.py` & `eg2_local_inference.py:encode_video`). Enabling `load_audio_from_video=True` interleaves `mm:ss` timestamps and `<|audio|>` tokens (`processing_embedding_gemma2.py:423-474`), mutating the visual embedding space and breaking compatibility with existing visual indexes.
   - Any future `O16` audio arm MUST live in its own audio `SpaceBinding` / generation (`audio_stream_selector="a:0"`) and fuse with visual arms only via late/rank/calibrated fusion.
3. **Explicit Missing/Silent Stream States:**
   - Real video containers frequently lack an audio track or contain silent segments. Missing audio streams MUST resolve explicitly to status **`NO_AUDIO_STREAM` / `AUDIO_NOT_PRESENT`** (mapped to `NOT_OBSERVED` in evidence records, never synthesized as zero vectors or confused with `0`-score negatives).
   - Valid `a:0` audio assertions carry `AUDIO_OBSERVED` / `MEASURED` only when directly observed; semantic audio similarity remains `MATCHED` and candidate intervals remain **`CANDIDATE_NOT_EXACT_EVENT`** (never edit/cut boundaries).
4. **Verified Contract Gap in `experiments/eg2_research/provenance.py`:**
   - Inspection of `experiments/eg2_research/provenance.py` confirms two video-only assumptions:
     - `TemporalCoordinate` (`provenance.py:70-126`) requires `selected_frame_pts: tuple[int, ...]` (frame presentation PTS), which is undefined for continuous PCM sample windows.
     - `validate_pts_manifest` (`provenance.py:361-435`) hard-requires `manifest.get("video_stream_selector") == "v:0"`, positive `width`/`height`, and non-empty `frame_records`.
   - **Required Extension (Before Real Audio Indexing):** Add a backward-compatible companion frozen dataclass `AudioStreamCoordinate` (`stream_selector="a:0"`, `stream_index`, `timebase_num`, `timebase_den`, `start_pts`, `end_pts_exclusive`, `sample_rate_hz`, `channel_count`, `sample_count`, `audio_status`, `time_domain="SOURCE_PTS"`, plus `pts_rational_start()` / `pts_rational_end()`) and `validate_audio_pts_manifest` (checking `audio_stream_selector == "a:0"`, rational `time_base` / `duration` / `coverage_seconds`, and `NO_AUDIO_STREAM` status) in `experiments/eg2_research/provenance.py`. In Track 1 synthetic feasibility, `SampleRecord(modality="audio", temporal=None)` in `experiments/eg2_research/contracts.py` already works unchanged (since `TemporalCoordinate` is required only when `modality == "video"`), keeping `contracts.py` `DIRECT_REUSE` unmodified in Track 1 while `AudioStreamCoordinate` lives in `provenance.py` without loosening `TemporalCoordinate` strictness for video.

---

## 6. Hard Ceilings, Acceptance Criteria, Failure Conditions & Stopping Rules

### 6.1 Hard Resource & Safety Ceilings (Fail-Closed via `LaneBResourceGuard`)
| Resource / Constraint | Hard Ceiling | Enforcement Mechanism |
|---|---|---|
| Cumulative `LOCAL_MPS` encoded inputs | **`<= 48` inputs** | `LaneBResourceGuard(max_encoded_inputs=48)` (planned: `46` = `45` active + `1` `P_AUDIO_DISABLED_GUARD` slot; `2` contingency) |
| Cumulative `LOCAL_MPS` wall-clock | **`<= 180.0 s`** | `LaneBResourceGuard(max_mps_seconds=180.0)` |
| Single-resident Unified Memory lifecycle | **1 loaded model max** | Mandatory `client.release_model()` + `_release_mps_memory()` (`gc.collect()` + `torch.mps.empty_cache()`) between `740M`, `570M`, and `440M` loads |
| Total artifact & manifest disk footprint | **`<= 256 MiB`** | `LaneBResourceGuard(max_artifact_bytes=256 * 1024 * 1024)` |
| Precision & Device | `LOCAL_MPS`, `bfloat16` ONLY (`float16` forbidden) | Fail closed if MPS unavailable (`STOP_MPS_UNAVAILABLE_NO_CPU_FALLBACK`) or `dtype == "float16"` |
| Offline & Weight Integrity | `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, **`0` weight updates** | `verify_model_snapshot_fingerprints` pre- & post-run SHA-256 check on `model.safetensors` |
| Synthetic Assets & Real Media | `<= 32` synthetic audio/video assets (`28` planned); **`0` real media files** | `LaneBResourceGuard(max_assets=32)`, deterministic `seed=20261206` NumPy/SciPy synthesis only |

### 6.2 Acceptance Criteria (Technical Feasibility)
`O16` establishes **technical feasibility of offline EG2 audio encoding** (NOT real-world performing-arts accuracy) iff all of the following hold:
1. **Numerical Repeatability & Integrity:** `BF16` 3× repeat `max_cosine_distance <= 1e-4`, `0` NaN/Inf or unexpected zero-norm vectors, and `model.safetensors` SHA-256 unchanged pre/post run.
2. **Exact Token & Length Accounting:** Every duration in `{1.0 s, 5.0 s, 11.0 s, 11.2 s, 15.0 s, 30.0 s, 35.0 s}` has measured `input_ids`, `audio_token_id` (`258881`) count, `input_features.shape`, `input_features_mask.sum()`, and `compute_sscp(mask)` logged, resolving the `280` (`11.2 s`) vs `480_000` (`30.0 s`) vs `~327 s` tension.
3. **Selective Encoder Parity & Fail-Closed Guard:** `{"vision_config": None}` (`570M`) matches full `740M` within `max_cosine_distance <= 1e-4` on audio and text controls; `{"audio_config": None}` (`440M`) fails closed with `ValueError` on audio input.
4. **Signal-vs-Silence Separability:** `cos(signal_A, signal_A_var) > cos(signal_A, aud_silence_zero)` across reference pairs, OR any silence-collapse/spurious-similarity pathology is explicitly documented with a calibrated pre-encoding RMS threshold (`AUDIO_SILENCE_GATED`).
5. **Package & Sampling Safety Documented:** `16 kHz` mono `float32` `np.ndarray` and `16 kHz` mono WAV (`soundfile`) match (`<= 1e-6`), and `8 kHz` array-warp / non-`16 kHz` `soxr` failures are verified/documented.

### 6.3 Failure Conditions & Stopping Rules
Halt execution immediately and emit a structured `O16_STOP_RECEIPT` if any of the following occur:
- **Hard Stop 1 (Integrity / Offline / Ceiling):** `model.safetensors` SHA-256 mismatch, MPS unavailable, any ceiling breach (`> 48` inputs, `> 180.0 s` MPS, `> 256 MiB` disk), or any `HF_HUB_OFFLINE` violation.
- **Hard Stop 2 (Numerical / Determinism Failure):** Any NaN/Inf embedding or `BF16` repeatability `max_cosine_distance > 1e-4`.
- **Hard Stop 3 (Unhandled Audio Backend Crash):** Unhandled `torchcodec` or `soxr` crash on the primary `16 kHz` `float32` `np.ndarray` / `16 kHz` mono WAV path.
- **Duration Clamp Rule (`> 11.2 s` Fallback):** If `audio_seq_length=280` causes truncation, token-feature mismatch (`modeling_embedding_gemma2.py:844`), or `ValueError` above `11.2 s` (`179_200` samples), immediately **lock a chunked `<= 10.0 s` audio window contract** (aligning directly with the visual `CONTEXT` `10.0 s` window) and halt any raw single-call encodings `> 10.0 s`.

---

## 7. Six-Cycle Iterative Refinement Summary

1. **Cycle 1 (Authority & Scope):** Anchored `O16` strictly to `WP-NT-4` docs-only planning on `independent_capability_frontier@92788977`, mandating §0.2 base-branch reconciliation onto `38fb035e`/`ddc591f7` before any future Python implementation and protecting `WP-NT-1`/`2`/`3` and `codex/vip07-*`.
2. **Cycle 2 (Technical Config & API Truth):** Inspected `<vip-eg2-spike-repo>/models/embeddinggemma-2/{config,processor_config,preprocessor_config}.json` and `transformers 5.24.1` source (`processing_embedding_gemma2.py`, `modeling_embedding_gemma2.py`, `feature_extraction_gemma4.py`, `audio_utils.py`), uncovering the `280` (`11.2 s`) vs `480_000` (`30.0 s`) vs `replace_audio_token` unclamped `compute_sscp(mask)` discrepancy and the missing `torchcodec`/`soxr` trap.
3. **Cycle 3 (Experimental Validity & Confounders):** Added `aud_drone_steady` (isolating syllabic AM from static formant spectra), `aud_noise_low` (`-60 dBFS` vs hard-zero `mel_floor=0.001`), `prompt_name=None` controls alongside `Retrieval-query`, and the `aud_sr_8khz_trap` sampling-rate warp check.
4. **Cycle 4 (Systems Scaling & Ceilings):** Engineered an exact `46 / 48` input ledger (`45` active + `1` `P_AUDIO_DISABLED_GUARD` slot, `2` contingency) under `LaneBResourceGuard` (`<= 180.0 s` MPS, `<= 256 MiB` disk), mandatory `client.release_model()` + MPS cache flush between `740M`/`570M`/`440M` loads, selective `570M` (`vision_config=None`) parity + `SpaceBinding` isolation, and a `<= 10.0 s` chunked `CONTEXT`-aligned fallback if `audio_seq_length=280` clamps/fails `> 11.2 s`.
5. **Cycle 5 (Epistemic & Legal/Data Blockers):** Enforced zero real media, zero `torchcodec`/`soxr` installs, explicit `NOT_OBSERVED` status for unexecuted metrics, `CANDIDATE_NOT_EXACT_EVENT` non-edit timestamps, and explicit non-claims preventing synthetic tones/AM/bursts from being cited as music, speech, or applause recognition proof.
6. **Cycle 6 (Cross-Deliverable Convergence):** Documented exact `AudioStreamCoordinate` / `a:0` rational `Fraction` alignment gaps in `experiments/eg2_research/provenance.py` (for convergence with `04_EXISTING_CODE_REUSE_MATRIX.md`), synchronized `48` inputs / `180.0 s` / `256 MiB` ceilings with `05_DEPENDENCY_AWARE_PLAN.md` and `07_CONSOLIDATED_AUTHORIZATION_REQUEST.md`, and enforced portable repo-relative / `<vip-eg2-spike-repo>` path hygiene.
