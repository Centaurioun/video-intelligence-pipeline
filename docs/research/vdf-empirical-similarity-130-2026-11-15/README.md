# VDF empirical similarity experiment — 130 ballet videos

This private research package contains pseudonymized VDF JSON/CSV/text exports, scan/run manifests, pair coverage, comparison tables, path-free effective settings, independent FFmpeg context imagery, analysis, and small parser/sanitizer tests. Original videos, raw path-bearing VDF exports, local databases, AI model/runtime binaries and the original-path crosswalk remain local only.

Start with `EXECUTIVE_REPORT.md`; use `analysis/` for six-cycle findings and method limitations; use `data/complete-results.json` and `.csv` for full normalized match output. Every result is tagged by run/profile/threshold. `visuals/metadata/visual-index.json` maps sources and reported groups to contact sheets and observed FFmpeg PTS. Images are derived context frames, not VDF-native screenshots or proof of exact compared frames.

Run the included tests with `python3 -m unittest discover -s tests -v`. The pair ledger enumerates all 8,385 possible source pairs, while explicitly marking direct pair scores and decisions `NOT_REPORTED` by the CLI. Group co-membership must not be read as a pairwise match.

`data/exclusions.csv` records invalid-output attempts and configuration divergence without silently substituting corrected runs. Model/runtime download provenance is in `preflight/binary-identities.json`; no binary payloads are included.


**Access scope:** This package includes identifiable people in derived contact sheets and digest-derived source fingerprints. See [VISUAL_PRIVACY_AND_ACCESS.md](VISUAL_PRIVACY_AND_ACCESS.md); keep the repository private and do not redistribute these assets.
