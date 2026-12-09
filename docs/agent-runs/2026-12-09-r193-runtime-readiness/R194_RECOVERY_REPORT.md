# R194 — Historical Runtime Recovery

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`
**Assignment:** `VIP07-R194-HISTORICAL-RUNTIME-RECOVERY`
**Base:** `5e93c6f33426a6963ea83797e83bb08779c6e2cd`
**Disposition:** `BLOCKED_R194_EXISTING_RUNTIME_UNAVAILABLE`

## Result

The historical P1.3 qualification artifacts are recoverable as evidence, but the targeted local inspection did not find an available model checkpoint or a usable runtime in the exact R183 Python environment. Therefore the historical run cannot serve as a present-day runtime for a bounded Text → `VIDEO_WINDOW` preflight.

This is a bounded finding about the inspected evidence directory, the exact interpreter below, and the previously inspected Hugging Face cache entry. It is not a claim that no model copy exists anywhere on the machine.

## Historical P1.3 evidence

The local durable evidence directory is `/Users/yusuf/VIP-Workspace/evidence/vip07_p13_eg2_qual_run/`. Its qualification receipt matches the repository’s preserved receipt byte-for-byte by SHA-256 (`07dfac488b784dea3e96127171ae5dfa7dd372ee72347b17d41e12fea50c77f2`). The parsed canonical receipt digest is `bac1bfbbe40fe9706d4db079414d1e5773fa2155a6ac08e94e0302d4df199d7b`. The embedded 12-file inventory canonical digest is `2769fd6bf11808a068d036c5acc51a7a245a6dd6e77d00d7a0037960cc1f3e50`; the historical `VIDEO_WINDOW` profile fingerprint is `7839b623869d64ce1c73061b6ce92e99322494368129b298f7a6155d5922c66e`. All match the preserved P1.3 README commitments.

The receipt records `QUALIFIED_REAL_EG2`, one model load and six encoded inputs, with a video profile over a `synthetic_ordered_frame_sequence`. The P1.3 README explicitly limits the qualification to offline `LOCAL_MPS` (`bfloat16`), bounded embedding and provisional persistence/retrieval using synthetic fixtures. It does not establish upstream model authenticity, long-video scalability, or ballet/dance semantic effectiveness. The receipt’s artifact entries explicitly report `upstream_authenticity_established: false`; the receipt does not record a model root, model revision/identity, runtime interpreter, package versions, or a tokenizer identity. Its weight and processor-config file digests (`197a3296…d5553d79` and `168f6a08…bfbf69c`) are historical commitments, not evidence that those files remain available locally.

The durable evidence directory contains the receipt and provisional point/video index directories. This inspection did not open the colocated image or index contents, and did not hash those non-model artifacts. No checkpoint files were present in the previously inspected Hugging Face cache entry; that entry exposed only `refs/main` → `f9972ac22e696a105c482202646979e33e4b5a1e`, not a snapshot. Since the P1.3 receipt supplies no model root, there is no exact historical model directory against which to re-hash the twelve model inventory paths. Current checkpoint availability and current weight/tokenizer/processor file hashes are therefore `NOT_OBSERVED`.

## Exact R183 environment

The R183 receipt identifies the interpreter symlink:

`/Users/yusuf/.codex/worktrees/vip07-p5-101a-compatibility-closure/video-intelligence-pipeline/.venv/bin/python` → CPython `3.13.18` at `/Users/yusuf/.local/share/uv/python/cpython-3.13.18-macos-aarch64-none/bin/python3.13`.

Package metadata queried through that interpreter reports NumPy `2.5.4`; `torch`, `transformers`, `tokenizers`, `safetensors`, `huggingface-hub`, and `sentence-transformers` are not installed. No packages were imported for inference, and no model was loaded. The R183 receipt’s 26 passing tests are historical test evidence only; this recovery task ran no tests and made no environment changes.

## Corrections to A1 wording

1. The earlier A1 note that engineering advanced to `87e9d1df757d5fdbaa680968157812759e650c5d` queried a different branch, `antigravity/vip07-shared-product-retrieval-20261206`. The authorized recovery branch is `antigravity/vip07-shared-product-retrieval-recovery-20261206`, whose observed live head is `007c25186501ae9e0d047733686315e66c1deced`. These are distinct refs; no rollback or branch update is inferred.
2. The synthetic MCP `VIDEO_REFERENCE → VIDEO_WINDOW` guard does not establish Text → `VIDEO_WINDOW` feasibility. Static source inspection shows `search_admitted_video()` accepts a `CheckedRealEG2Runtime` under a matching `REAL_EG2` admission and `VIDEO_WINDOW` profile. This is a source-level route seam only, not runtime qualification, operational authority, or evidence of retrieval quality. The intended natural-language Text → `VIDEO_WINDOW` route remains unqualified.

## R191 blockers and smallest next step

R191’s blockers remain: pre-call binding of trusted model, processor, tokenizer and complete runtime identity; a verified natural-language query-to-primary-source crosswalk; ordered judgments and candidate-pool commitments; schema compatibility for accepted synthetic IDs; and independently established corpus rights/consent, lineage, group-disjoint pool, qualified review/adjudication, disclosure/retention/resource limits and separate run authority.

The immediate missing prerequisite for runtime preflight is a specifically identified and separately authorized source of the checkpoint plus a compatible runtime environment. This report requests no download, installation or inference. After the Architect adjudicates any exact acquisition authority, identities and commitments must be recorded before an authorized preflight. Separately, the permission-cleared pilot corpus and evaluation authority need concrete evidence; this recovery did not access or enumerate media.

## Scope

Read-only targeted inspection of the local P1.3 receipt, the exact R183 interpreter’s package metadata, preserved R183/P1.3 documentation, and route source contract. No image/frame or index data was opened; no real/protected media access, model download/load/inference, indexing, dependency installation, provider/cloud request, GUI/Bridge launch, production/Gate action, test run, or product-code integration occurred.
