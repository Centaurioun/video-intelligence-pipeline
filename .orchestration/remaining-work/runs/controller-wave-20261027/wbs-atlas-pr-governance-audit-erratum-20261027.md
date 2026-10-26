# Lane D Evidence Erratum — #218 Git Blob Identity

**Status:** append-only correction to Lane D report; no historical evidence rewritten.
**Audit base:** `eb3478d18d6aecced486f492b6962ab8a4e7e2c9`.

The publication copy of Lane D report `wbs-atlas-pr-governance-audit-20261027.md` contains a Git blob identity transcription error in its table for the two #218 evidence files. It assigns both files the same blob `1d73e577e9193957264c225075c640ecc843ab6b`. The correct identities at the audited base are:

| Path | Correct Git blob | SHA-256 |
|---|---|---|
| `.orchestration/remaining-work/runs/controller-wave-20261026/c04-ancestry-claim-correction-20261027.md` | `c0d038f85e99a12a24199e02afcf35014a9ee131` | `5ab00232aea2c8a80ecacd67664731c2bbe7ab939b5d5038237bce8594f95cfa` |
| `.orchestration/remaining-work/runs/controller-wave-20261027/four-lane-contract-closure-report-20261027.md` | `1d73e577e9193957264c225075c640ecc843ab6b` | `d1d323fc8442ef770a2205fece33668a73fc35b0a9a615c23ec836624c7939ba` |

The report's two SHA-256 values were correct. The source Lane D report is preserved unchanged; this erratum supplements it and does not change its governance conclusions. The corrected Git object IDs were independently read from `HEAD:<path>` at the exact base above.
