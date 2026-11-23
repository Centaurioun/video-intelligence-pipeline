# VIP authentic SigLIP2 pilot — review bundle

- **Run:** `20261123T193500+0300-siglip2-authentic`
- **Purpose:** archive and review an exploratory, locally executed SigLIP2 retrieval pilot.
- **Code revision recorded:** [`d1b4c0f54f5e70d2964d78c942396009f089daea`](https://github.com/Centaurioun/video-intelligence-pipeline/tree/d1b4c0f54f5e70d2964d78c942396009f089daea)
- **Model:** `google/siglip2-base-patch16-224`, revision `75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2`; weights SHA-256 `612923381c76ec5a9bed335d1c48827e3f2e506ac31b044b63b2031fadee6a0b`.
- **Index:** 15 selected sources, 139 sample frames; five exploratory queries; top-five results per query.
- **Status:** exploratory evidence only. Retrieval relevance is mixed; tokenizer/special-token contract remains unresolved; full collection expansion, Reels proposals and Premiere import were not observed.

## Immutable review links

- [Open pull request #325](https://github.com/Centaurioun/video-intelligence-pipeline/pull/325)
- [Evidence archive at signed commit `b6dfa719ea981ef0cc5902dc6b45d93ce249b497`](https://github.com/Centaurioun/video-intelligence-pipeline/tree/b6dfa719ea981ef0cc5902dc6b45d93ce249b497/docs/agent-runs/vip-authentic-pilot/runs/20261123T193500+0300-siglip2-authentic)
- [Gallery at the same immutable commit](https://github.com/Centaurioun/video-intelligence-pipeline/blob/b6dfa719ea981ef0cc5902dc6b45d93ce249b497/docs/agent-runs/vip-authentic-pilot/runs/20261123T193500+0300-siglip2-authentic/gallery.md)

## Start here

- [Run facts and missing fields](run.json)
- [Environment and model verification](environment.json)
- [Stages](stages.json), [events](events.jsonl), [timings](timings.json)
- [Queries](queries.csv), [ranked results](retrieval-results.jsonl)
- [Warnings and historical tokenizer analysis](warnings.md)
- [Visual review gallery](gallery.md)
- [Evidence allowlist and digests](evidence-manifest.json)
- [Publication safety audit](publication-audit.json)
- [Independent review dispositions](REVIEW.md)

## Visual evidence

The gallery contains 15 unique source stills at 1080×1080. Each was decoded after the original run from its recorded stream and integer PTS; FFmpeg `showinfo` matched the stored PTS and rational timebase for all 15. Published full-resolution stills are JPEG re-encodings of those decoded frames, so compression may alter pixels slightly; they are `POST_RUN_DERIVED` representations.

Paired 224×224 views were reconstructed by loading the pinned local `AutoProcessor` with `local_files_only=True` and `trust_remote_code=False`, preprocessing the re-decoded frame through configured resize/resample/rescale/normalize steps, then inverse-normalizing and quantizing to an RGB display image. They are `MODEL_INPUT_RECONSTRUCTED_VIEW`; the original run did not persist pixel tensors, so the bundle does not claim byte identity with the original inference tensor. No model weights were loaded and no inference ran for this archive step.

## Privacy and local-only material

The repository was verified private. The owner authorized selected stills from this pilot for this private repository. This bundle contains no raw video, full embedding database/vector file, absolute Mac paths, source-file SHA crosswalk, full source-path result files, credentials, model weights or PR #274 material. Exact local paths, source hashes and full local logs remain local.

The original run directory was not changed. Its full artifacts and source mappings remain local; archive-time frames/views are separately classified as `POST_RUN_DERIVED`.


An independent visual lane reported clear topical outliers: the empty-room/door view F02 ranks for multiple-dancer and high-intensity prompts, while piano-handbook stills F11 and F15 rank for the jump and high-intensity prompts. These are reviewer observations, not Owner ground-truth labels.
