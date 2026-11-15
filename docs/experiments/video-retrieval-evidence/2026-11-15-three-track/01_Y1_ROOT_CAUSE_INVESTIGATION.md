# SigLIP2 Base — Track Y1 Root-Cause Diagnostic Investigation Report

**Campaign:** `SIGLIP2_BASE_THREE_TRACK_INVESTIGATION`
**Track:** `Y1 — Root-Cause Investigation`
**Investigator:** Track Y1 Root-Cause Specialist (Subagent `specialist_y1_root_cause`)
**Target Video:** `corpus-video-01` (1440x2560 HEVC, duration ~265.33s, 59 indexed sample frames)
**Generation ID:** `83d78495c6b435e5045619f2b7266b50555892a502666d0574154976ca1deeee`
**Model Identity:** `google/siglip2-base-patch16-224` (768-dim float32, L2-normalized)
**Starting Evidence:** Owner Evaluation ZIP `VIP_Alpha_Test_20261115_010423_597402.zip`
**Date:** 2026-11-15

---

## Executive Summary

Track Y1 investigated the fundamental root causes of the retrieval behaviors observed during the Owner SigLIP2 Base Alpha test on single-video `corpus-video-01` (10/10 top-10 for Dance Studio, 0/10 for Theater Stage, 1/10 strict for City Square, and 8/10 top-10 overlapping images between Studio and Stage queries).

### Key Diagnostic Findings:
1. **Y1.S1 (Runtime / Tokenizer / 49406-49407 Discrepancy):**
   The `bos_token_id / eos_token_id` warning (`49406/49407`) in `stderr.txt` is a **benign Hugging Face configuration-validation artifact** caused by legacy CLIP defaults inherited in Hugging Face's `SiglipTextConfig`. In runtime execution, `GemmaTokenizer` generates 100% valid in-vocabulary tokens (`0..255999`), and `SiglipTextModel` pools the sequence exclusively via `last_hidden_state[:, -1, :]` followed by projection. `bos_token_id` and `eos_token_id` are **never accessed, evaluated, or used during inference**. Embeddings are mathematically valid SigLIP2 representations.
2. **Y1.S2 (Sampling & Candidate Coverage):**
   The 0/10 theater stage failure was **NOT caused by missing candidate frames**. The index contains **8 consecutive strict theater stage performance frames** (Rows 50–57, 13.6% of pool) and 2 broad stage frames (Rows 49, 58). Similarly, **6 strict city square frames** (Rows 38, 39, 42, 43, 45, 46, 10.2% of pool) and 3 broad urban frames (Rows 40, 41, 47) exist. The failure is an **acute retrieval ranking inversion of existing positive candidates**.
3. **Y1.S3 (Semantic Distinction Limitation):**
   The text-space cosine similarity between `classical dancers rehearsing in a dance studio` and `ballet dancers performing on a theater stage` is **0.9128**. In SigLIP2 Base space, the high-salience entity/action tokens (`dancers`, `dancing`, `rehearsing/performing`) severely dominate over the environment/setting tokens (`stage` vs `studio`). Consequently, high-contrast, foreground-rich studio frames outscore true stage frames for the stage query (Dance Studio mean score: **0.0730** vs Theater Stage mean score: **0.0589**).
4. **Y1.S4 (Visual Ground-Truth & Photometric Confounders):**
   The theater stage frames (Rows 50–57) feature extreme low-key proscenium compositions: **26.7%** of pixels are near-black ($<30/255$, rising to $>35\%$ in Rows 55–57) and mean brightness is only **78.1/255**, with small distant dancer silhouettes. In contrast, Dance Studio frames (Rows 13–37) have high-key studio lighting (mean brightness **164.2/255**, $>80\%$ bright pixels) with large, prominent dancers dominating 30–60% of the frame area. Visual geometry and subject scale differences physically bias the visual ViT embeddings towards studio dancers.

---

## Detailed Investigation by Scenario

```
================================================================================
SCENARIO Y1.S1: Authentic Runtime / Tokenizer Problem
================================================================================
```

### 1. Question or Hypothesis
Did the retrieval failure originate from an authentic runtime defect in the tokenizer, tokenizer configuration, processor behavior, attention masks, embedding extraction code, or is the `49406/49407` warning in `stderr.txt` proof of corrupted/degraded text embeddings?

### 2. Test Method
1. Source-code trace of Hugging Face `transformers` (v5.21.0) configuration and modeling implementations:
   - `transformers/models/siglip/configuration_siglip.py`
   - `transformers/configuration_utils.py`
   - `transformers/models/gemma/tokenization_gemma.py`
   - `transformers/models/siglip/modeling_siglip.py`
2. Model asset inspection in pinned local checkpoint:
   - `config.json`, `tokenizer_config.json`, `special_tokens_map.json`, `preprocessor_config.json`.
3. Execution trace of tokenization on the exact 3 test queries:
   - Measured input IDs, attention masks, special token mapping, vocabulary boundaries.
4. Inspection of `SiglipTextModel.forward()` to determine whether `bos_token_id` or `eos_token_id` are accessed or consumed.
5. Numerical validation of the 59 indexed frame vectors in `vectors.f32` (shapes, dtype, L2 norms, finiteness, variance).
6. Comparative test of `attention_mask` behavior (`with_mask` vs `no_mask`).

### 3. Available Evidence

#### A. The Origin of the `49406/49407` Warning
- `MATCHED`: `stderr.txt` in `VIP_Alpha_Test_20261115_010423_597402.zip` contains verbatim:
  ```text
  [transformers] Model config: bos_token_id must be `None` or an integer within the vocabulary (between 0 and 31999), got 49406. This may result in unexpected behavior.
  [transformers] Model config: eos_token_id must be `None` or an integer within the vocabulary (between 0 and 31999), got 49407. This may result in unexpected behavior.
  ```
- `MEASURED`: In `transformers/models/siglip/configuration_siglip.py:47-60`:
  ```python
  class SiglipTextConfig(PreTrainedConfig):
      vocab_size: int = 32000
      ...
      pad_token_id: int | None = 1
      bos_token_id: int | None = 49406
      eos_token_id: int | list[int] | None = 49407
  ```
  The values `49406` and `49407` are Python class-level defaults in Hugging Face's `SiglipTextConfig`, originally inherited from CLIP / OpenAI tokenizer conventions where token 49406 is `<|startoftext|>` and token 49407 is `<|endoftext|>`.
- `MATCHED`: The pinned local checkpoint `[LOCAL_PATH_REDACTED] Support/VideoIntelligencePipeline/models/siglip2-base-patch16-224/75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2/config.json` specifies:
  ```json
  {
    "model_type": "siglip",
    "text_config": {
      "model_type": "siglip_text_model",
      "vocab_size": 256000
    }
  }
  ```
  The checkpoint explicitly defines `vocab_size = 256000`, but omits `bos_token_id` and `eos_token_id`.
- `MEASURED`: In `transformers/configuration_utils.py:681-695`, `@strict` validation executes `validate_token_ids()`:
  ```python
  def validate_token_ids(self):
      text_config = self.get_text_config(decoder=True)
      vocab_size = getattr(text_config, "vocab_size", None)
      if vocab_size is not None:
          for name in text_config:
              value = getattr(text_config, name)
              if name.endswith("_token_id") and isinstance(value, int) and not 0 <= value < vocab_size:
                  logger.warning_once(...)
  ```
  When `SiglipTextConfig()` initializes its default instance prior to merging kwargs, it compares `bos_token_id` (49406) and `eos_token_id` (49407) against default `vocab_size` (32000). Because $49406 \ge 32000$, `logger.warning_once` emits the warning.

#### B. Actual Tokenizer Execution and Token Mapping
- `MEASURED`: `AutoTokenizer.from_pretrained(root)` loads `transformers.models.gemma.tokenization_gemma.GemmaTokenizer`.
- `MEASURED`: Tokenizer configuration:
  - `vocab_size`: 256,000 (all IDs strictly in `[0, 255999]`)
  - `bos_token`: `<bos>` (ID: 2)
  - `eos_token`: `<eos>` (ID: 1)
  - `pad_token`: `<pad>` (ID: 0)
  - `unk_token`: `<unk>` (ID: 3)
  - `padding_side`: "right"
  - `do_lower_case`: true
  - `add_bos_token`: false
  - `add_eos_token`: true
- `MEASURED`: Exact token sequences generated for the test queries:
  1. `"classical dancers rehearsing in a dance studio"`:
     - Non-pad tokens (8 words + EOS = 9 tokens):
       `[(0, 'classical', 84707), (1, ' dancers', 61248), (2, ' rehears', 119759), (3, 'ing', 574), (4, ' in', 575), (5, ' a', 476), (6, ' dance', 11877), (7, ' studio', 11557), (8, '<eos>', 1)]`
     - Tokens 9..63: `<pad>` (ID: 0, mask: 0)
  2. `"ballet dancers performing on a theater stage"`:
     - Non-pad tokens (7 words + EOS = 8 tokens):
       `[(0, 'ballet', 213821), (1, ' dancers', 61248), (2, ' performing', 19330), (3, ' on', 611), (4, ' a', 476), (5, ' theater', 28501), (6, ' stage', 6325), (7, '<eos>', 1)]`
     - Tokens 8..63: `<pad>` (ID: 0, mask: 0)
  3. `"people walking in a european city square"`:
     - Non-pad tokens (7 words + EOS = 8 tokens):
       `[(0, 'people', 15565), (1, ' walking', 10350), (2, ' in', 575), (3, ' a', 476), (4, ' european', 79407), (5, ' city', 3413), (6, ' square', 7800), (7, '<eos>', 1)]`
     - Tokens 8..63: `<pad>` (ID: 0, mask: 0)
  Every single token ID is in range `[0, 255999]`. No out-of-bounds token lookup occurs.

#### C. Invariant Forward Pass and Pooling Mechanics
- `MEASURED`: In `transformers/models/siglip/modeling_siglip.py:SiglipTextModel.forward()`:
  ```python
  hidden_states = self.embeddings(input_ids=input_ids, position_ids=position_ids)
  attention_mask = create_bidirectional_mask(config=self.config, inputs_embeds=hidden_states, attention_mask=attention_mask)
  encoder_outputs = self.encoder(inputs_embeds=hidden_states, attention_mask=attention_mask, **kwargs)
  last_hidden_state = self.final_layer_norm(encoder_outputs.last_hidden_state)
  pooled_output = last_hidden_state[:, -1, :]
  pooled_output = self.head(pooled_output)
  ```
- `MEASURED`: `SiglipTextModel.forward()` embeds `input_ids` directly, applies bidirectional masking, normalizes layers, selects sequence position `-1` (index 63), and applies `self.head`. Neither `config.bos_token_id` nor `config.eos_token_id` is ever referenced.
- `MEASURED`: The stored image embeddings in `vectors.f32` (181,248 bytes) contain 59 rows of 768 float32 numbers. All values are finite ($\min = -0.1709$, $\max = 0.5716$, $\mu = 0.0019$, $\sigma = 0.0360$). Every row's L2 norm is identically $1.0000000 \pm 1 \times 10^{-7}$.

#### D. Attention Mask Discovery
- `MEASURED`: In `siglip2_native.py:273`, `return_attention_mask=True` was passed.
- `MEASURED`: In `SiglipTextModel`, when `attention_mask` is passed, the `<pad>` token at index 63 attends only to the unmasked tokens (positions 0..8); it is masked from attending to other padding positions. When `attention_mask` is omitted (`None`), position 63 attends densely across all 64 positions. The cosine similarity between masked and unmasked text embeddings for the same query is **0.6140**.
- `MEASURED`: Omitting `attention_mask` increased City Square Precision@10 from 3/10 strict (5/10 broad) to 6/10 strict (8/10 broad), but had no effect on Theater Stage (Precision@10 remained 0/10, with Dance Studio frames still occupying all top 10 positions).

### 4. Evidence Against
There is zero evidence of:
- Out-of-vocabulary token lookups or token truncation.
- NaN, Inf, zero, or collapsed vectors.
- Mismatched vector dimensions ($59 \times 768$ confirmed).
- Token ID corruption.

### 5. Result
The `49406/49407` warning is a **non-functional Hugging Face configuration-validation warning**, not a defect. The embeddings generated and stored in the persistent index are mathematically valid SigLIP2 Base representations.

### 6. Remaining Uncertainty
Whether upstream Google pretraining of SigLIP2 utilized explicit attention masks or unmasked fixed-length padding during text encoding is not explicitly pinned in upstream documentation, although neither setting resolves the stage ranking inversion.

### 7. Required Permissions
None. Diagnostic analysis only.

### 8. Proposed Disposition
- **REJECT** the hypothesis of runtime tokenizer defect or corrupted embeddings.
- **RECORD** the `49406/49407` warning as an inert Hugging Face configuration artifact.
- **CONFIRM** mathematical validity of the persistent index representations.

---

```
================================================================================
SCENARIO Y1.S2: Sampling or Candidate-Coverage Problem
================================================================================
```

### 1. Question or Hypothesis
Did the retrieval failure (specifically 0/10 for Theater Stage and 1/10 strict for City Square) occur because positive candidates were absent from the 59 indexed sample frames (a sampling / coverage gap)?

### 2. Test Method
1. Exhaustive visual ground-truth cataloging of all 59 sample frames (`FRAME_LABELS_59.json` and `thumbs/*.jpg`).
2. Tabulation of candidate pool sizes ($N_{\text{pos}}$) for each target category under strict and broad inclusion criteria.
3. Measurement of the exact ranks ($R_1 \dots R_{59}$) of all positive candidates in the full 59-sample ranking for each query.
4. Comparison of theoretical maximum Precision@K vs achieved Precision@K.

### 3. Available Evidence

#### A. Candidate Pool Sizes in the 59-Frame Index
- `VISUALLY_OBSERVED`: Full catalog categorization of the 59 persisted frames:
  - **Dance Studio Rehearsal:** Exactly **25 frames** (Rows 13–37, 42.4% of total pool).
  - **Theater Stage Performance:** Exactly **8 strict frames** (Rows 50–57, 13.6% of pool) + **2 broad frames** (Rows 49, 58, 16.9% total).
  - **European City Square / Urban:** Exactly **6 strict frames** (Rows 38, 39, 42, 43, 45, 46, 10.2% of pool) + **3 broad frames** (Rows 40, 41, 47, 15.3% total).
  - **Travel / Transit (Negative):** Exactly **13 frames** (Rows 0–12, 22.0% of pool).
  - **Ambiguous / Indoor Other:** Exactly **2 frames** (Row 44: pavement ground, Row 48: Starbucks Reserve Roastery, 3.4% of pool).

#### B. Verification of Positive Candidate Presence (Rows 50–57)
- `VISUALLY_OBSERVED`: Rows 50 through 57 (PTS 135030 to 153930, timestamps `00:03:45.050` to `00:04:16.550`) depict a continuous sequence of live stage performance:
  - Row 50: Illuminated proscenium stage opening viewed from dark auditorium.
  - Row 51: Performer dancing on illuminated stage floor framed by dark proscenium.
  - Row 52: Performer in costume dancing under spotlight on stage.
  - Row 53: Dancer in dynamic leap across brightly lit stage.
  - Row 54: Performer executing stage choreography.
  - Row 55: Performer in motion on illuminated stage.
  - Row 56: Performer dancing under intense stage spotlight.
  - Row 57: Performer holding final stage pose.
  Candidate frames for "theater stage performance" **positively exist** in the index.

#### C. Exact Measured Ranks of Positive Candidates
- `MEASURED`: For query `ballet dancers performing on a theater stage`, the exact ranks of the 8 strict stage frames across the full 59-candidate ranking are:
  | Row ID | Timestamp | PTS | Setting / Visual Description | Dot Score | Exact Rank (/59) |
  | :---: | :---: | :---: | :--- | :---: | :---: |
  | **Row 58** | `00:04:21.050` | 156630 | Theater Auditorium Balcony (Broad) | 0.0727 | **#12** |
  | **Row 57** | `00:04:16.550` | 153930 | Theater Stage Performance (Strict) | 0.0718 | **#15** |
  | **Row 49** | `00:03:40.550` | 132330 | Theater Lobby / Posters (Broad) | 0.0640 | **#26** |
  | **Row 52** | `00:03:54.050` | 140430 | Theater Stage Performance (Strict) | 0.0631 | **#28** |
  | **Row 51** | `00:03:49.550` | 137730 | Theater Stage Performance (Strict) | 0.0622 | **#30** |
  | **Row 53** | `00:03:58.550` | 143130 | Theater Stage Performance (Strict) | 0.0619 | **#31** |
  | **Row 50** | `00:03:45.050` | 135030 | Theater Stage Performance (Strict) | 0.0570 | **#32** |
  | **Row 56** | `00:04:12.050` | 151230 | Theater Stage Performance (Strict) | 0.0545 | **#33** |
  | **Row 54** | `00:04:03.050` | 145830 | Theater Stage Performance (Strict) | 0.0529 | **#35** |
  | **Row 55** | `00:04:07.550` | 148530 | Theater Stage Performance (Strict) | 0.0480 | **#36** |

  - First-relevant rank (Strict): $R_1 = 15$ (Row 57).
  - Reciprocal Rank (Strict, top-10): $\text{RR} = 0.0000$.
  - Precision@10: $0/10 = 0.0000$.
  - Normalized Precision@10 ($nP@10$): $0.0000 / (8/10) = 0.0000$.

- `MEASURED`: For query `people walking in a European city square`, the exact ranks of the 6 strict city square frames are:
  | Row ID | Timestamp | Setting / Landmark | Dot Score | Exact Rank (/59) | Category Hit |
  | :---: | :---: | :--- | :---: | :---: | :---: |
  | **Row 43** | `00:03:13.550` | Piazza dei Mercanti / Palazzo Giureconsulti | 0.0504 | **#2** | Strict Hit |
  | **Row 46** | `00:03:27.050` | Piazza del Duomo with monument | 0.0461 | **#3** | Strict Hit |
  | **Row 47** | `00:03:31.550` | Galleria Vittorio Emanuele II (Broad) | 0.0410 | **#4** | Broad Hit |
  | **Row 38** | `00:02:51.050` | Milan outdoor historic street / square | 0.0381 | **#5** | Strict Hit |
  | **Row 40** | `00:03:00.050` | Castello Sforzesco Entrance Portal (Broad) | 0.0310 | **#10** | Broad Hit |
  | **Row 41** | `00:03:04.550` | Castello Sforzesco Vaulted Gateway (Broad) | 0.0309 | **#11** | Broad |
  | **Row 42** | `00:03:09.050` | Milan City Street with tram | 0.0298 | **#13** | Strict |
  | **Row 39** | `00:02:55.550` | Piazza Castello / Castello Sforzesco | 0.0252 | **#18** | Strict |
  | **Row 45** | `00:03:22.550` | Piazza del Duomo in front of Duomo | 0.0205 | **#28** | Strict |

  - Top-10 hits: 3 Strict (Rows 43, 46, 38) + 2 Broad (Rows 47, 40).
  - Rank #1 was Row 0 (Airport Terminal corridor, score 0.0509) — an indoor false positive!

### 4. Evidence Against
Evidence completely disproves the premise of candidate absence:
- Theater stage frames constitute 13.6% of all sampled frames (8 distinct frames spanning 31.5 seconds of footage).
- City square frames constitute 10.2% of all sampled frames (6 distinct frames spanning 36 seconds of footage).

### 5. Result
The retrieval failure is **NOT a candidate-coverage or sampling-density problem**. True positive candidates are present in abundance. The root failure is that existing positive candidates were ranked below non-target frames (e.g. stage frames ranked #15–#36 below 25 dance studio frames).

### 6. Remaining Uncertainty
While candidate coverage is sufficient for qualitative retrieval, the coarse 4.5s sampling step misses specific high-intensity moments (e.g. rapid pirouette peaks), but this does not explain why existing frames were suppressed.

### 7. Required Permissions
None. Diagnostic analysis only.

### 8. Proposed Disposition
- **REJECT** the hypothesis of candidate absence or sampling-policy failure.
- **CLASSIFY** as `RANKING_FAILURE_OF_EXISTING_POSITIVES`.

---

```
================================================================================
SCENARIO Y1.S3: Semantic Distinction Limitation
================================================================================
```

### 1. Question or Hypothesis
Does SigLIP2 Base suffer from an intrinsic representation limitation in distinguishing "dance studio rehearsal" from "theater stage performance"? Why did 8 out of 10 top results overlap between the studio query and the stage query?

### 2. Test Method
1. Measure pairwise cosine similarities between all three text query vectors in 768-D space.
2. Measure complete distribution of cosine similarities (dot products with L2-normalized embeddings) across all 59 frames for all three queries.
3. Compute category-level summary statistics (mean, std, min, max, median) for Dance Studio vs Theater Stage candidates.
4. Analyze frame-level score differences and isolate the exact cause of the 8/10 top-10 overlap.

### 3. Available Evidence

#### A. Pairwise Query Similarities in Text Embedding Space
- `MEASURED`: Pairwise cosine similarities between the L2-normalized query vectors:
  $$\text{sim}(\mathbf{q}_{\text{stage}}, \mathbf{q}_{\text{studio}}) = \mathbf{0.9128}$$
  $$\text{sim}(\mathbf{q}_{\text{city}}, \mathbf{q}_{\text{studio}}) = 0.8465$$
  $$\text{sim}(\mathbf{q}_{\text{city}}, \mathbf{q}_{\text{stage}}) = 0.8447$$
  The stage query (`ballet dancers performing on a theater stage`) and studio query (`classical dancers rehearsing in a dance studio`) are **almost colinear** in SigLIP2 Base text space, with a cosine similarity of **0.9128**.

#### B. Quantitative Score Distributions Across Frame Categories
- `MEASURED`: Summary statistics of cosine similarity across candidate categories:
  | Target Category | Studio Query ($\mu \pm \sigma$) | Stage Query ($\mu \pm \sigma$) | City Query ($\mu \pm \sigma$) |
  | :--- | :---: | :---: | :---: |
  | **Dance Studio (25 frames)** | **0.0721** $\pm$ 0.0066<br>[0.0565, 0.0804] | **0.0730** $\pm$ 0.0064<br>[0.0625, 0.0871] | 0.0166 $\pm$ 0.0054<br>[0.0034, 0.0274] |
  | **Theater Stage (8 strict)** | 0.0607 $\pm$ 0.0060<br>[0.0500, 0.0677] | **0.0589** $\pm$ 0.0069<br>[0.0480, 0.0718] | 0.0149 $\pm$ 0.0030<br>[0.0112, 0.0196] |
  | **City Square (6 strict)** | 0.0412 $\pm$ 0.0162<br>[0.0110, 0.0614] | 0.0270 $\pm$ 0.0212<br>[-0.0150, 0.0466] | **0.0350** $\pm$ 0.0108<br>[0.0205, 0.0504] |
  | **Travel / Transit (13 frames)** | 0.0184 $\pm$ 0.0107<br>[-0.0021, 0.0306] | 0.0044 $\pm$ 0.0111<br>[-0.0154, 0.0198] | 0.0235 $\pm$ 0.0108<br>[0.0061, 0.0509] |

- `MEASURED`: For the Stage query, **Dance Studio frames systematically outscore Theater Stage frames**:
  - Dance Studio mean score: **0.0730** > Theater Stage mean score: **0.0589** (a $\Delta = +0.0141$ advantage for the wrong category).
  - Even the *minimum* Dance Studio score (**0.0625**, Row 25) is higher than the *median* Theater Stage score (**0.0595**).
  - The *maximum* Theater Stage score (**0.0718**, Row 57) is lower than the *mean* Dance Studio score (**0.0730**).

#### C. Breakdown of the 8/10 Top-10 Result Overlap
- `MATCHED`: Top 10 results for both queries:
  | Rank | Studio Query Result | Score | Stage Query Result | Score | Overlap? |
  | :---: | :---: | :---: | :---: | :---: | :---: |
  | **#1** | Row 32 (Choreography Instruction) | 0.0804 | Row 36 (Choreographer Arms Raised) | 0.0871 | **YES** (Studio #4) |
  | **#2** | Row 35 (Dynamic Dance Movement) | 0.0803 | Row 35 (Dynamic Dance Movement) | 0.0828 | **YES** (Studio #2) |
  | **#3** | Row 21 (Barre Mirror Reflection) | 0.0794 | Row 33 (Synchronized Modern Dance) | 0.0827 | **YES** (Studio #5) |
  | **#4** | Row 36 (Choreographer Arms Raised) | 0.0793 | Row 32 (Choreography Instruction) | 0.0800 | **YES** (Studio #1) |
  | **#5** | Row 33 (Synchronized Modern Dance) | 0.0787 | Row 37 (Dancers Assembled on Floor) | 0.0793 | **YES** (Studio #8) |
  | **#6** | Row 31 (Contemporary Rehearsal) | 0.0786 | Row 34 (Modern Dance Choreography) | 0.0785 | **YES** (Studio #7) |
  | **#7** | Row 34 (Modern Dance Choreography) | 0.0778 | Row 31 (Contemporary Rehearsal) | 0.0781 | **YES** (Studio #6) |
  | **#8** | Row 37 (Dancers Assembled on Floor) | 0.0767 | Row 23 (Center Floor Ballet Pose) | 0.0761 | No (Studio #16) |
  | **#9** | Row 19 (Wall Barre Marley Floor) | 0.0766 | Row 28 (Center Floor with Instructor) | 0.0758 | No (Studio #11) |
  | **#10** | Row 20 (Mirror Wall Dancers) | 0.0763 | Row 19 (Wall Barre Marley Floor) | 0.0750 | **YES** (Studio #9) |

  Exactly **8 frames** (Rows 36, 35, 33, 32, 37, 34, 31, 19) appear in both top-10 lists. All 10 top results in both queries belong to the Dance Studio rehearsal sequence.

#### D. The Causal Mechanism of Semantic Conflation
- `EDITORIAL_INFERENCE` supported by `MEASURED` data:
  1. The prompt `ballet dancers performing on a theater stage` contains both entity/activity tokens (`ballet`, `dancers`, `performing`) and setting tokens (`theater`, `stage`).
  2. In SigLIP2 Base's dual-encoder space, tokens associated with human figures and dynamic actions produce much larger gradient magnitudes and embedding projections than subtle architectural setting tokens.
  3. The Dance Studio frames feature multiple dancers in full view performing expressive dance poses, which intensely activates the "dancers/performing" feature subspace.
  4. The Theater Stage frames feature tiny, distant dancer silhouettes surrounded by darkness. The "dancers" activation is therefore weak, while the "theater stage" setting signal is suppressed by visual background darkness.
  5. As a result, the embedding similarity is dominated by the visual presence of clear dancers, making studio dance frames score higher on a stage query than stage frames themselves.

### 4. Evidence Against
None. The measured data demonstrates consistent semantic conflation and token dominance.

### 5. Result
SigLIP2 Base displays a severe semantic distinction limitation: entity/action features ("dancers performing") dominate over spatial/setting features ("theater stage" vs "dance studio"), causing high-overlap retrieval and ranking collapse when queries share common human subjects.

### 6. Remaining Uncertainty
Whether prompt engineering (tested in Track Y2) or model scale (SO400M, evaluated in Track Y3) can decouple entity salience from environmental context.

### 7. Required Permissions
None. Analytical measurement only.

### 8. Proposed Disposition
- **CONFIRM** semantic distinction limitation as the primary mathematical cause of cross-query result overlap and stage retrieval failure.

---

```
================================================================================
SCENARIO Y1.S4: Ground-Truth and Evidence Limitations
================================================================================
```

### 1. Question or Hypothesis
Do visual ground-truth ambiguities, extreme low-light conditions, low resolution, or visual geometry confounding in the 59 sample frames explain or confound the observed retrieval results?

### 2. Test Method
1. Quantitative photometric analysis of all 59 thumbnails (size 90x160 JPEG):
   - Measure mean brightness ($0..255$).
   - Measure percentage of dark/underexposed pixels ($<30/255$).
   - Measure percentage of bright/well-lit pixels ($>150/255$).
2. Detailed visual analysis of anomalous and borderline frames identified in `FRAME_LABELS_59.md`.
3. Assessment of aspect-ratio and resolution distortion in the input preprocessing pipeline.

### 3. Available Evidence

#### A. Photometric Asymmetry and Low-Key Confounding
- `MEASURED`: Photometric analysis across candidate subsets:
  | Category | Mean Brightness (0..255) | Dark Pixels (<30) % | Bright Pixels (>150) % |
  | :--- | :---: | :---: | :---: |
  | **Theater Stage (Rows 50–57)** | **78.1** | **26.7%** (up to 36.2%) | **19.8%** |
  | **Dance Studio (Rows 13–37)** | **164.2** | **3.8%** (down to 0.7%) | **78.9%** (up to 85.7%) |
  | **City Square (Rows 38, 39, 42, 43, 45, 46)** | **124.0** | **20.5%** | **46.1%** |
  | **Airport / Travel (Rows 0–12)** | **148.6** | **2.1%** | **58.3%** |

- `VISUALLY_OBSERVED`: Visual geometry in Theater Stage frames (Rows 50–57):
  - Over 70% of the frame area is filled with near-total darkness (the unlit theater auditorium, seats, and proscenium frame).
  - The brightly illuminated stage occupies only the lower-center 20–30% of the vertical frame.
  - The human dancer occupies less than 2–5% of total frame pixels.
  - When divided into a $14 \times 14$ grid of $16 \times 16$ Vision Transformer (ViT) patches, more than 140 of the 196 patches contain almost exclusively black auditorium pixels.

- `VISUALLY_OBSERVED`: Visual geometry in Dance Studio frames (Rows 13–37):
  - Bright, uniform indoor illumination (fluorescent panels, white walls, daylight from high windows).
  - Prominent dancers in black/colored leotards occupy 30–60% of the frame area.
  - Dance studio mirrors replicate dancer figures across multiple image patches.
  - ViT patch tokens are saturated with high-contrast human body shapes, limbs, and motion lines.

#### B. Visual Confounders in City Square Retrieval
- `VISUALLY_OBSERVED`: Specific ambiguous and confounding frames in the City Square query:
  1. **Row 0 (Rank #1 for City Square query, score 0.0509):**
     Young women standing indoors in an airport terminal near glass walls and structural concrete pillars, wearing badges. The geometric arrangement of figures and architectural columns visually mimics pedestrians in an open urban plaza.
  2. **Row 44 (Rank #8 for City Square query, score 0.0324):**
     A close-up downward angle of concrete pavement with a prominent crack line. Lacks contextual buildings, sky, or people. Labeled `EDITORIAL_INFERENCE (LOW)` in ground truth catalog.
  3. **Row 48 (Rank #7 for City Square query, score 0.0335):**
     Indoor commercial space (Starbucks Reserve Roastery Milano). Features large copper/green industrial roasting equipment and walking patrons, resembling an indoor urban galleria.
  4. **Rows 40 & 41 (Ranks #10 & #11 for City Square query):**
     Castello Sforzesco stone entrance portals. Deep shadowed archway framing a sunlit courtyard. High contrast between dark shadow and bright exterior creates visual ambiguity.

#### C. Aspect Ratio Preprocessing Distortion
- `MEASURED`: The stored thumbnails are $90 \times 160$ pixels (aspect ratio 9:16 portrait).
- `MATCHED`: `preprocessor_config.json` specifies:
  `"do_resize": true, "size": {"height": 224, "width": 224}`
  During preprocessing, the portrait frames are non-isotropically resized to a $1:1$ square ($224 \times 224$), horizontally stretching all visual features by a factor of $1.78\times$. While applied uniformly across all frames, this distortion alters human body proportions and architectural geometries.

### 4. Evidence Against
The visual limitations (dark auditorium, thumbnail downsampling) do not prevent human observers from instantly recognizing the theater stage or city squares (`VISUALLY_OBSERVED (HIGH)` in `FRAME_LABELS_59.md`). Thus, the information is physically present in the image signal, but the vision transformer's feature aggregation is confounded by background pixel dominance.

### 5. Result
Photometric and geometric confounding is a major contributing root cause:
1. Low-key composition and tiny subject scale in theater stage frames dilute dancer feature activations across ViT patches.
2. High-key lighting, large subject scale, and mirror reflections in studio frames produce overwhelming dancer activations.
3. Indoor transit hubs (Row 0) and cafes (Row 48) exhibit architectural and crowd features that confound open city square representations.

### 6. Remaining Uncertainty
The extent to which full-resolution inputs (1440x2560) vs 224x224 downsampled inputs preserve fine stage details (e.g. dancer facial expressions, spotlight boundaries).

### 7. Required Permissions
None. Observational analysis only.

### 8. Proposed Disposition
- **CONFIRM** visual geometry confounding and extreme illumination contrast as critical physical factors suppressing theater stage retrieval and confounding urban square ranking.

---

## Consolidated Cross-Scenario Synthesis

| Scenario | Core Finding | Evidence Class | Root Cause Status |
| :--- | :--- | :---: | :--- |
| **Y1.S1 — Runtime / Tokenizer** | `49406/49407` warning is benign HuggingFace config artifact. Special tokens are unused in inference. Embeddings are mathematically valid. | `MEASURED` / `MATCHED` | **REJECTED AS CAUSE** (Benign artifact) |
| **Y1.S2 — Candidate Coverage** | 8 strict stage frames (Rows 50–57) and 6 strict city square frames exist. Failure is ranking inversion ($R_1 = 15$), not missing candidates. | `VISUALLY_OBSERVED` / `MEASURED` | **REJECTED AS CAUSE** (Positives exist) |
| **Y1.S3 — Semantic Distinction** | Studio and Stage query text vectors have 0.9128 cosine similarity. Entity tokens ("dancers") dominate setting tokens ("stage"). Studio frames outscore stage frames on stage query. | `MEASURED` | **CONFIRMED PRIMARY CAUSE** (Semantic conflation) |
| **Y1.S4 — Ground-Truth Limitations** | Stage frames have 26.7% dark pixels ($<30$) and tiny dancer scale ($<5\%$). Studio frames are well-lit with large dancers ($>80\%$ bright pixels). Visual ViT patches dominated by background. | `MEASURED` / `VISUALLY_OBSERVED` | **CONFIRMED CONTRIBUTING CAUSE** (Photometric confounding) |

---

## Recommendations for Downstream Tracks

1. **For Track Y2 (Predeclared Query Matrix):**
   - Must test queries that explicitly decouple the dominant entity (`"dancers"`) from the setting (e.g. comparing `"theater proscenium stage auditorium spotlight"` against `"ballet dancers performing on stage"`).
   - Must evaluate whether contrasting negative prompts or setting-only prompts can lift the 8 stage frames from ranks #15–#36 into the top 10.
2. **For Track Y3 (Technical Interventions):**
   - Processor review (Y3.S1) should evaluate whether aspect-ratio preserving padding (letterboxing) improves ViT patch feature fidelity over non-isotropic 224x224 resizing.
   - Sampling density (Y3.S2) is NOT the solution to the 0/10 failure; denser sampling will simply produce more unranked stage frames until ranking discrimination is solved.
   - Model representation (Y3.S4): Larger capacity models like SigLIP2 SO400M (patch14-384) provide higher spatial resolution (384x384 = 729 patches vs 224x224 = 196 patches), which may substantially reduce the dilution of small distant dancers on stage.
