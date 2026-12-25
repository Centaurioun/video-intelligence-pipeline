# Limitations and unobserved items

- VDF CLI did not expose an 8,385-entry pairwise score matrix. Pair coverage enumerates pairs and records eligibility/co-membership only. Pair scores and direct pair decisions are `NOT_REPORTED`.
- Group IDs are run-specific and unstable; group membership is not a complete edge list.
- VDF output did not include actual preview images in the CLI artifacts; FFmpeg context frames are independent.
- AI model/backend logs establish official model and ONNX Runtime readiness, but selected execution provider/backend was `NOT_OBSERVED`.
- AI partial pass showed 127 candidates in its progress counter after a 130-file base scan. Three candidates' identities/reasons were not emitted in an auditable exclusion list; exact exclusions are `NOT_OBSERVED`.
- No external provider inference, cloud, or source-video upload occurred.
- Manual visual inspection covered the nine overview pages and representative comparison sheets, not every source video/interval. No pair ground truth, precision, recall, or specificity is available.
- The current archive has no per-file public prior inventory crosswalk for one-to-one digest comparison; local SHA-256 inventory has 130 unique files and matches prior aggregate count/bytes/duration only.
- Runtime peak memory was not recorded. Disk availability is a preflight observation.
- PDF export was not produced because no local PDF engine (XeLaTeX, LuaLaTeX, or similar) is available; Markdown is the source report.
- A linear 400-hour runtime scenario is illustrative only and not measured.

- The recorded command output paths and normalized publication export paths may differ; the run registry labels this mapping explicitly.
